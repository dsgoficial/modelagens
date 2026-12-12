"""
Escritor PostGIS — escreve GeoDataFrames em tabelas PostGIS.

Introspects destination table columns and drops any source columns
that don't exist in the target, avoiding "column does not exist" errors.
Also casts numeric types to match target column types.
"""
import logging
import uuid

import geopandas as gpd
import pandas as pd
from sqlalchemy import create_engine, inspect, text

from ..errors import (
    ConversionError,
    DestinoNaoVazioError,
    TabelaDestinoAusenteError,
)
from ..geometry import ensure_crs, force_2d, tem_z
from ..readers.postgis import _build_postgis_url

logger = logging.getLogger(__name__)

RETRY_CHUNK_SIZE = 100

# EDGV sentinel para atributo de dominio "desconhecido"
_EDGV_UNKNOWN = 9999


def _get_notnull_cols(engine, schema, table_name):
    """Return list of (column_name, data_type) for NOT NULL columns of the table."""
    try:
        q = text("""SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema=:s AND table_name=:t AND is_nullable='NO'""")
        with engine.connect() as con:
            return [(r[0], r[1]) for r in con.execute(q, {"s": schema, "t": table_name}).fetchall()]
    except Exception as e:
        logger.warning("Falha ao ler NOT NULL de %s.%s: %s", schema, table_name, e)
        return []


def _fill_required_nulls(gdf, notnull_cols, table_name):
    """Fill nulls in NOT NULL destination columns with the EDGV domain default
    (boolean -> False, numeric -> 9999). Prevents silent row drops on write
    when the mapping emits an explicit NULL for a required domain attribute."""
    geom_col = gdf.geometry.name
    filled = []
    for cn, dt in notnull_cols:
        if cn == geom_col or cn not in gdf.columns:
            continue
        # uuid antes do atalho de "não há nulo": a origem legada traz `id`
        # inteiro e cheio, que não é nulo e não é uuid. Mantê-lo faz o COPY
        # inteiro falhar. Descartar deixa o default do banco agir.
        if dt == "uuid" and not _parece_uuid(gdf[cn]):
            gdf = gdf.drop(columns=[cn])
            logger.info(
                "  %s: coluna %s descartada (destino é uuid e a origem não traz "
                "uuid); o default do banco vai gerar o valor.", table_name, cn,
            )
            continue
        if not gdf[cn].isna().any():
            continue
        if dt == "boolean":
            gdf[cn] = gdf[cn].fillna(False)
            filled.append(cn)
        elif dt in ("smallint", "integer", "bigint", "numeric", "double precision", "real"):
            gdf[cn] = gdf[cn].fillna(_EDGV_UNKNOWN)
            filled.append(cn)
    if filled:
        logger.info("  %s: null-fill em coluna(s) NOT NULL: %s", table_name, ", ".join(sorted(filled)))
    return gdf


def _parece_uuid(serie) -> bool:
    """Diz se a coluna traz uuid de verdade.

    Coluna toda nula conta como uuid (o writer a descarta e o default do banco
    gera o valor). Um só valor que não parseia como uuid reprova a coluna
    inteira: basta ele para o COPY do lote falhar.
    """
    validos = serie.dropna()
    if validos.empty:
        return False
    for valor in validos:
        try:
            uuid.UUID(str(valor))
        except (ValueError, AttributeError, TypeError):
            return False
    return True


def _strip_schema(name: str) -> str:
    return name.split(".", 1)[1] if "." in name else name


def _tabelas_ausentes(engine, schema: str, data) -> dict:
    """Devolve {tabela: n_feicoes} das classes de saída que o destino NÃO tem.

    A checagem roda ANTES de qualquer escrita, para o abort não deixar o
    destino meio gravado, e usa a mesma introspecção do resto do writer.
    """
    try:
        existentes = set(inspect(engine).get_table_names(schema=schema))
    except Exception as e:
        # Sem introspecção não dá para afirmar que a tabela falta. Avisar e
        # seguir é melhor do que abortar uma conversão boa por isso.
        logger.warning("Falha ao listar tabelas de %s: %s", schema, e)
        return {}

    ausentes = {}
    for feature_type, gdf in data.items():
        if gdf.empty:
            continue
        tabela = _strip_schema(feature_type)
        if tabela not in existentes:
            ausentes[tabela] = len(gdf)
    return ausentes


def _contar_linhas_existentes(engine, schema: str, table_names) -> dict:
    """Conta as feições já presentes em cada tabela de destino, para as tabelas
    que já existem. Devolve só as não vazias.

    Contagem exata, não estimativa de `reltuples`: uma tabela recém-carregada e
    nunca analisada reporta 0 em `reltuples`, e um falso "está vazia" aqui
    liberaria justamente a duplicação que esta checagem existe para impedir.
    """
    try:
        existentes = set(inspect(engine).get_table_names(schema=schema))
    except Exception as e:
        # Sem introspecção não dá para afirmar que o destino está vazio.
        # Avisar e seguir é melhor do que travar a conversão por isso.
        logger.warning("Falha ao listar tabelas de %s: %s", schema, e)
        return {}

    contagens = {}
    with engine.connect() as conn:
        for tabela in table_names:
            if tabela not in existentes:
                continue
            n = conn.execute(
                text(f'SELECT count(*) FROM "{schema}"."{tabela}"')
            ).scalar()
            if n:
                contagens[tabela] = int(n)
    return contagens


def _esvaziar_tabelas(engine, schema: str, tabelas):
    """Esvazia as tabelas com DELETE, numa transação só.

    DELETE e não `to_postgis(if_exists='replace')`: o replace do geopandas
    DERRUBA a tabela e a recria a partir do GeoDataFrame, perdendo chave
    primária, domínios, constraints e triggers do DDL EDGV. O banco continuaria
    de pé, mas deixaria de ser EDGV.
    """
    with engine.begin() as conn:
        for tabela in tabelas:
            conn.execute(text(f'DELETE FROM "{schema}"."{tabela}"'))
    logger.info(
        "Esvaziadas %d tabela(s) de %s antes de gravar (--se-existir replace)",
        len(tabelas), schema,
    )


def _get_dest_columns(engine, schema, table_name):
    """Return dict of {column_name: column_type} for the destination table."""
    try:
        insp = inspect(engine)
        cols = insp.get_columns(table_name, schema=schema)
        return {c["name"]: c["type"] for c in cols}
    except Exception as e:
        logger.warning("Falha ao introspect %s.%s: %s", schema, table_name, e)
        return None



def _dimensao_destino(engine, schema, table_name, geom_col="geom"):
    """Devolve a dimensão de coordenada declarada na coluna de geometria do
    destino (2 ou 3), ou None quando não dá para ler.

    Lê `geometry_columns`, que é a declaração viva da coluna, e não o DDL:
    o que importa é o que o banco aceita AGORA.
    """
    try:
        q = text("""SELECT coord_dimension FROM geometry_columns
                    WHERE f_table_schema=:s AND f_table_name=:t
                      AND f_geometry_column=:g""")
        with engine.connect() as con:
            r = con.execute(q, {"s": schema, "t": table_name, "g": geom_col}).scalar()
        return int(r) if r is not None else None
    except Exception as e:
        logger.warning("Falha ao ler dimensão de %s.%s: %s", schema, table_name, e)
        return None


def _achatar_se_destino_2d(gdf, engine, schema, table_name):
    """Achata a geometria quando ela traz Z e a coluna de destino é 2D.

    Sem isto, o destino recusa TODAS as linhas ("Geometry has Z dimension but
    column does not") e a classe sai vazia. Só achata quando o destino é mesmo
    2D: se um dia houver coluna 3D, o Z passa intacto.
    """
    if not tem_z(gdf):
        return gdf
    dim = _dimensao_destino(engine, schema, table_name, gdf.geometry.name)
    if dim is not None and dim > 2:
        return gdf
    logger.info(
        "  %s: origem tem Z e a coluna de destino é 2D; achatando %d feição(ões).",
        table_name, len(gdf),
    )
    return force_2d(gdf)

def _align_gdf_to_dest(gdf, dest_cols, table_name):
    """Drop columns not in destination, cast types where needed."""
    geom_col = gdf.geometry.name
    to_drop = [c for c in gdf.columns if c != geom_col and c not in dest_cols]
    if to_drop:
        logger.info("  %s: descartando %d colunas ausentes no destino: %s",
                     table_name, len(to_drop), ", ".join(sorted(to_drop)))
        gdf = gdf.drop(columns=to_drop)

    # Cast float→int for integer columns (e.g., populacao 334620.0 → 334620)
    for col in gdf.columns:
        if col == geom_col or col not in dest_cols:
            continue
        dest_type = str(dest_cols[col]).upper()
        if "INT" in dest_type and gdf[col].dtype in ("float64", "float32"):
            gdf[col] = gdf[col].astype("Int64")

    return gdf


def _write_gdf(gdf, table_name, engine, schema):
    """Write a GeoDataFrame to PostGIS. Returns number of rows written."""
    gdf.to_postgis(
        name=table_name,
        con=engine,
        schema=schema,
        if_exists="append",
        index=False,
    )
    return len(gdf)


def _write_with_chunked_retry(gdf, table_name, engine, schema):
    """Retry failed bulk insert in chunks, then row-by-row for failed chunks.

    Devolve `(ok, falhas)`, em que `falhas` é a lista de `(indice, mensagem)`
    das linhas que o destino recusou. Quem chama PRECISA registrar essas
    falhas no relatório: linha recusada pelo destino é perda de dado, e
    reportá-la só no log deixa o resumo dizer "Erros: 0" sobre uma escrita
    incompleta.
    """
    ok = 0
    falhas = []
    for start in range(0, len(gdf), RETRY_CHUNK_SIZE):
        chunk = gdf.iloc[start:start + RETRY_CHUNK_SIZE]
        try:
            _write_gdf(chunk, table_name, engine, schema)
            ok += len(chunk)
        except Exception:
            # Chunk failed — retry row by row within this chunk
            for i in range(len(chunk)):
                try:
                    _write_gdf(chunk.iloc[[i]], table_name, engine, schema)
                    ok += 1
                except Exception as row_err:
                    falhas.append((start + i, str(row_err)))
    logger.info("Retry %s.%s: %d ok, %d falhas", schema, table_name, ok, len(falhas))
    return ok, falhas


def write_postgis(
    data: dict[str, gpd.GeoDataFrame],
    dest_config: dict,
    se_existir: str = "abortar",
    report=None,
    proveniencia: dict | None = None,
):
    """Escreve as classes convertidas no destino PostGIS.

    `se_existir` decide o que fazer quando a tabela de destino já tem feições:
    'abortar' (padrão, não escreve nada), 'replace' (esvazia antes) ou
    'append' (acrescenta, duplicando). A checagem roda ANTES de qualquer
    escrita, para o abort não deixar o destino meio gravado.

    `proveniencia` ({carga, linhas}, montado pelo main a partir do bloco
    `proveniencia` do último estágio) grava, depois das feições, uma linha em
    edgv.carga_fonte e uma em edgv.proveniencia_feicao por feição gravada.
    """
    schema = dest_config.get("schema", "public")
    srid = dest_config.get("srid", 4326)

    engine = create_engine(_build_postgis_url(dest_config))

    alvos = [_strip_schema(ft) for ft, gdf in data.items() if not gdf.empty]

    # Antes de qualquer escrita: toda classe de saída tem de existir no destino.
    # O to_postgis criaria a que falta, crua e sem nada do DDL EDGV.
    ausentes = _tabelas_ausentes(engine, schema, data)
    if ausentes:
        engine.dispose()
        raise TabelaDestinoAusenteError(schema, ausentes)
    if proveniencia:
        try:
            _exigir_tabelas_proveniencia(engine, schema)
        except ValueError:
            engine.dispose()
            raise

    ocupadas = _contar_linhas_existentes(engine, schema, alvos)
    if ocupadas:
        if se_existir == "abortar":
            engine.dispose()
            raise DestinoNaoVazioError(schema, ocupadas)
        if se_existir == "replace":
            _esvaziar_tabelas(engine, schema, sorted(ocupadas))
            if proveniencia:
                _apagar_proveniencia(engine, schema, sorted(ocupadas))
        else:
            logger.warning(
                "--se-existir append: %d tabela(s) de destino já tinham feições "
                "(%d no total). As novas serão ACRESCENTADAS, não substituídas.",
                len(ocupadas), sum(ocupadas.values()),
            )

    for feature_type, gdf in data.items():
        if gdf.empty:
            logger.info("Pulando %s (vazio)", feature_type)
            continue

        table_name = _strip_schema(feature_type)
        gdf = ensure_crs(gdf, srid)

        # Rename geometry column to match destination table (typically "geom")
        if gdf.geometry.name != "geom":
            gdf = gdf.rename_geometry("geom")

        # Achata Z antes de qualquer coisa: coluna 2D recusa a linha inteira.
        gdf = _achatar_se_destino_2d(gdf, engine, schema, table_name)

        # Introspect destination and align columns
        dest_cols = _get_dest_columns(engine, schema, table_name)
        if dest_cols:
            gdf = _align_gdf_to_dest(gdf, dest_cols, table_name)

        # Preenche colunas NOT NULL que o mapa deixou nulas (evita descarte silencioso)
        notnull_cols = _get_notnull_cols(engine, schema, table_name)
        if notnull_cols:
            gdf = _fill_required_nulls(gdf, notnull_cols, table_name)

        try:
            _write_gdf(gdf, table_name, engine, schema)
            logger.info("Escrita tabela %s.%s: %d feições", schema, table_name, len(gdf))
            if report is not None:
                report.written_features += len(gdf)
                report.registrar_escrita(f"{schema}.{table_name}", len(gdf), len(gdf))
        except Exception as e:
            logger.warning("Bulk insert falhou para %s.%s (%s). Retry em chunks...",
                           schema, table_name, e)
            ok, falhas = _write_with_chunked_retry(gdf, table_name, engine, schema)
            if report is not None:
                report.written_features += ok
                # A contagem do que ENTROU contra o que se pretendia gravar. O
                # retry linha a linha transforma recusa do banco em log, e uma
                # classe pode sair com ZERO feicao sem nada no resumo. Medido em
                # 2026-09-03: llp_limite_legal_l gravou 0 de 10 e a conversao
                # terminou dizendo que estava tudo certo.
                report.registrar_escrita(f"{schema}.{table_name}", len(gdf), ok)
                for idx, msg in falhas:
                    report.add_error(ConversionError(
                        source_table=f"{schema}.{table_name}",
                        feature_index=idx,
                        error_type="WRITE_ERROR",
                        message=msg,
                    ))
            elif falhas:
                logger.error(
                    "%s.%s: %d feição(ões) RECUSADAS pelo destino e não "
                    "registradas no relatório (writer chamado sem report).",
                    schema, table_name, len(falhas),
                )

    if proveniencia:
        linhas = {_strip_schema(k): v for k, v in proveniencia["linhas"].items()}
        _gravar_proveniencia(engine, schema, proveniencia["carga"], linhas, report)

    engine.dispose()


# --------------------------------------------------------------------------
# Proveniência da carga (EDGV Topo 2.0 1.0.0)
# --------------------------------------------------------------------------

TABELAS_PROVENIENCIA = ("carga_fonte", "proveniencia_feicao")

CAMPOS_CARGA = (
    "id", "nome", "fonte", "data_referencia", "escala_denominador",
    "acuracia_planimetrica", "acuracia_altimetrica", "validacao",
    "confirmacao_geometria", "confirmacao_atributos", "licenca",
)


def _jsonavel(valor):
    """Valor de atributo de origem em forma que o json aceita: escalar numpy
    vira Python, data e afins viram texto."""
    if valor is None:
        return None
    item = getattr(valor, "item", None)
    if callable(item):
        try:
            return item()
        except (ValueError, TypeError):
            pass
    if isinstance(valor, (str, int, float, bool)):
        return valor
    if isinstance(valor, dict):
        return {str(k): _jsonavel(v) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_jsonavel(v) for v in valor]
    return str(valor)


def _exigir_tabelas_proveniencia(engine, schema: str):
    """A proveniência só tem onde ir se o destino tem a extensão 1.0.0."""
    try:
        existentes = set(inspect(engine).get_table_names(schema=schema))
    except Exception as e:
        raise ValueError(f"Não deu para conferir as tabelas de proveniência em {schema}: {e}")
    faltam = [t for t in TABELAS_PROVENIENCIA if t not in existentes]
    if faltam:
        raise ValueError(
            f"'proveniencia' declarada, mas o destino não tem {schema}."
            f"{', '.join(faltam)}: aplique a extensão da EDGV Topo 2.0 1.0.0 "
            "(edgv_topo_20_extension.sql, seção 8) antes de converter"
        )


def _apagar_proveniencia(engine, schema: str, classes):
    """--se-existir replace: some a feição, some a proveniência dela, e a carga
    que ficou sem feição nenhuma."""
    with engine.begin() as conn:
        conn.execute(
            text(f'DELETE FROM "{schema}".proveniencia_feicao WHERE classe = ANY(:c)'),
            {"c": list(classes)},
        )
        conn.execute(text(
            f'DELETE FROM "{schema}".carga_fonte c WHERE NOT EXISTS '
            f'(SELECT 1 FROM "{schema}".proveniencia_feicao p WHERE p.carga_id = c.id)'
        ))


def _gravar_proveniencia(engine, schema: str, carga: dict, linhas: dict, report=None):
    """Grava a carga e as linhas de proveniência das feições que EXISTEM no
    destino (a que o banco recusou não ganha linha). Devolve
    {classe: (pretendidas, gravadas)}.

    Feição que o gatilho explode_geom dividiu (geometria multiparte, como a
    agregada) ganhou geocodigo novo em cada parte: a linha de proveniência dela
    não acha feição e conta como não gravada, com aviso no relatório.
    """
    import json

    resultado = {}
    with engine.begin() as conn:
        conn.execute(
            text(f'INSERT INTO "{schema}".carga_fonte ({", ".join(CAMPOS_CARGA)}) '
                 f'VALUES (CAST(:id AS uuid), {", ".join(":" + c for c in CAMPOS_CARGA[1:])})'),
            {c: carga.get(c) for c in CAMPOS_CARGA},
        )
        conn.execute(text(
            "CREATE TEMP TABLE _prov_stage (classe text, geocodigo uuid, "
            "id_externo text, atributos_originais jsonb) ON COMMIT DROP"
        ))
        for classe, lista in linhas.items():
            if not lista:
                continue
            conn.execute(
                text("INSERT INTO _prov_stage VALUES (:classe, CAST(:geocodigo AS uuid), "
                     ":id_externo, CAST(:atributos AS jsonb))"),
                [{"classe": classe, "geocodigo": x["geocodigo"],
                  "id_externo": x.get("id_externo"),
                  "atributos": json.dumps(_jsonavel(x.get("atributos_originais")),
                                          ensure_ascii=False)}
                 for x in lista],
            )
            gravadas = conn.execute(
                text(f'INSERT INTO "{schema}".proveniencia_feicao '
                     "(classe, geocodigo, carga_id, id_externo, atributos_originais) "
                     "SELECT s.classe, s.geocodigo, CAST(:carga AS uuid), s.id_externo, "
                     "s.atributos_originais FROM _prov_stage s "
                     f'WHERE s.classe = :classe AND EXISTS (SELECT 1 FROM "{schema}"."{classe}" f '
                     "WHERE f.geocodigo = s.geocodigo)"),
                {"carga": carga["id"], "classe": classe},
            ).rowcount
            resultado[classe] = (len(lista), gravadas)
            if gravadas != len(lista):
                msg = (f"{schema}.{classe}: {len(lista) - gravadas} de {len(lista)} "
                       "linha(s) de proveniência sem feição no destino (recusada pelo "
                       "banco, ou dividida pelo explode_geom)")
                logger.warning(msg)
                if report is not None:
                    report.add_error(ConversionError(
                        source_table=f"{schema}.{classe}", feature_index=-1,
                        error_type="PROVENIENCIA_SEM_FEICAO", message=msg,
                    ))
    logger.info("Carga %s gravada em %s.carga_fonte; proveniência: %d de %d feição(ões)",
                carga["id"], schema, sum(g for _, g in resultado.values()),
                sum(n for n, _ in resultado.values()))
    return resultado
