"""
Testes da proveniência da carga (EDGV Topo 2.0 1.0.0), que substituiu o bloco
`quality_metadata`. Antes, o conversor gravava colunas de qualidade em cada
feição (`fontes`, `status_ciclo_vida`, `validacao`...), colunas que a Topo 2.0
1.0.0 não tem mais. Agora o último estágio declara `proveniencia`, e o
escritor grava uma linha em edgv.carga_fonte e uma em edgv.proveniencia_feicao
por feição gravada.

Cada teste reprova o estado anterior: `quality_metadata` era aceito e
`proveniencia` recusado pelo schema; `_build_output_gdfs` não dava geocodigo
nem linha de proveniência; o escritor não conhecia as duas tabelas.

Nenhum teste toca banco: o que fala com o PostGIS é dublado.

Rodar:
    cd conversao_modelagens
    pytest conversor/tests/test_proveniencia.py
"""
import json
import os
import uuid

import geopandas as gpd
import numpy as np
import pytest
from shapely.geometry import Point

from conversor.config import load_config
from conversor.dryrun import montar_plano
from conversor.main import _build_output_gdfs, _carga_da_proveniencia
from conversor.writers import postgis as w

MAPA = os.path.normpath(os.path.join(
    os.path.dirname(__file__), "..", "..", "arquivos_mapeamento",
    "conversao_pg-edgv-300_pg-edgv-300topo14.json",
))

PROV = {"fonte": "IBGE BC250", "data_referencia": "2025-01-01",
        "escala_denominador": 250000, "acuracia_planimetrica": 125.0,
        "validacao": 1, "confirmacao_geometria": 1, "confirmacao_atributos": 1,
        "prefixo_id_externo": "IBGE:"}


def _pg():
    # banco inexistente: o dry-run tenta ler, falha e registra (como no exemplo)
    return {"type": "postgis", "host": "localhost", "port": 5432, "database": "d",
            "user": "u", "password": "p", "schema": "edgv", "srid": 4674}


def _cfg(tmp_path, **extra):
    base = {"source": _pg(), "destination": _pg(),
            "mapping_file": MAPA, "direction": "A=>B"}
    base.update(extra)
    p = tmp_path / "cfg.json"
    p.write_text(json.dumps(base), encoding="utf-8")
    return str(p)


# --- Config ------------------------------------------------------------------

def test_quality_metadata_e_recusado_com_o_caminho(tmp_path):
    with pytest.raises(ValueError) as exc:
        load_config(_cfg(tmp_path, quality_metadata={"fonte": "x"}))
    msg = str(exc.value)
    assert "quality_metadata" in msg and "proveniencia" in msg


def test_quality_metadata_em_estagio_tambem_e_recusado(tmp_path):
    cfg = _cfg(tmp_path)
    d = json.loads(open(cfg, encoding="utf-8").read())
    d.pop("mapping_file"), d.pop("direction")
    d["stages"] = [{"mapping_file": MAPA, "direction": "A=>B",
                    "quality_metadata": {"fonte": "x"}}]
    open(cfg, "w", encoding="utf-8").write(json.dumps(d))
    with pytest.raises(ValueError) as exc:
        load_config(cfg)
    assert "estágio 0" in str(exc.value)


def test_proveniencia_valida_e_aparece_no_dry_run(tmp_path):
    cfg = load_config(_cfg(tmp_path, proveniencia=PROV))
    assert cfg["stages"][-1]["proveniencia"]["fonte"] == "IBGE BC250"
    plano = montar_plano(cfg, "cfg.json", "abortar")
    assert plano["estagios"][-1]["proveniencia"] == "IBGE BC250"


def test_proveniencia_fora_do_ultimo_estagio_e_recusada(tmp_path):
    cfg = _cfg(tmp_path)
    d = json.loads(open(cfg, encoding="utf-8").read())
    d.pop("mapping_file"), d.pop("direction")
    d["stages"] = [{"mapping_file": MAPA, "direction": "A=>B", "proveniencia": PROV},
                   {"mapping_file": MAPA, "direction": "A=>B"}]
    open(cfg, "w", encoding="utf-8").write(json.dumps(d))
    with pytest.raises(ValueError) as exc:
        load_config(cfg)
    assert "último estágio" in str(exc.value)


def test_proveniencia_exige_destino_postgis(tmp_path):
    dest = {"type": "shapefile", "path": str(tmp_path)}
    with pytest.raises(ValueError) as exc:
        load_config(_cfg(tmp_path, destination=dest, proveniencia=PROV))
    assert "postgis" in str(exc.value)


def test_proveniencia_sem_fonte_e_recusada(tmp_path):
    with pytest.raises(ValueError) as exc:
        load_config(_cfg(tmp_path, proveniencia={"validacao": 1}))
    assert "exige 'fonte'" in str(exc.value)


# --- Montagem das linhas -----------------------------------------------------

def _feat(fid, x, aggregate=False, geocodigo=None):
    attrs = {"id": fid, "nome": "Rio"}
    if geocodigo:
        attrs["geocodigo"] = geocodigo
    return {"attrs": attrs, "geometry": Point(x, 0), "aggregate": aggregate,
            "geom_type": "Point",
            "prov": {"tabela_origem": "hid_trecho_drenagem_l", "id": fid,
                     "atributos": {"id": fid, "nomeabrev": "R."}, "prefixo": "IBGE:"}}


def test_pedacos_da_mesma_feicao_ganham_geocodigos_distintos():
    """Feição segmentada por moldura vira duas no destino: cada uma precisa do
    seu geocodigo e da sua linha, com o mesmo id_externo."""
    sink = {}
    gdfs = _build_output_gdfs({"edgv.rio_l": [_feat(7, 0), _feat(7, 1)]}, 4674, None, sink)
    geos = list(gdfs["edgv.rio_l"]["geocodigo"])
    assert len(set(geos)) == 2
    linhas = sink["edgv.rio_l"]
    assert [l["geocodigo"] for l in linhas] == geos
    assert {l["id_externo"] for l in linhas} == {"IBGE:hid_trecho_drenagem_l:7"}
    assert linhas[0]["atributos_originais"] == {"id": 7, "nomeabrev": "R."}


def test_geocodigo_da_origem_e_preservado_no_primeiro_pedaco():
    g = str(uuid.uuid4())
    sink = {}
    gdfs = _build_output_gdfs({"t": [_feat(1, 0, geocodigo=g), _feat(1, 1, geocodigo=g)]},
                              4674, None, sink)
    geos = list(gdfs["t"]["geocodigo"])
    assert geos[0] == g and geos[1] != g


def test_agregadas_viram_uma_linha_com_todas_as_origens():
    sink = {}
    feats = [_feat(1, 0, aggregate=True), _feat(2, 1, aggregate=True)]
    for f in feats:
        f["attrs"].pop("id")  # mesma chave de agregação
    gdfs = _build_output_gdfs({"t": feats}, 4674, None, sink)
    assert len(gdfs["t"]) == 1
    (linha,) = sink["t"]
    assert linha["geocodigo"] == gdfs["t"]["geocodigo"].iloc[0]
    assert linha["id_externo"] == "IBGE:hid_trecho_drenagem_l:1;IBGE:hid_trecho_drenagem_l:2"
    assert len(linha["atributos_originais"]) == 2


def test_sem_proveniencia_nada_muda():
    gdfs = _build_output_gdfs({"t": [_feat(1, 0)]}, 4674, None)
    assert "geocodigo" not in gdfs["t"].columns


def test_carga_tem_id_uuid_e_nome_padrao():
    carga = _carga_da_proveniencia(PROV, {"mapping_file": MAPA, "direction": "A=>B"})
    uuid.UUID(carga["id"])
    assert carga["fonte"] == "IBGE BC250" and "IBGE BC250" in carga["nome"]
    assert carga["escala_denominador"] == 250000
    assert "prefixo_id_externo" not in carga


def test_jsonavel_converte_escalar_numpy():
    assert w._jsonavel({"a": np.int64(3), "b": [np.float32(1.5)]}) == {"a": 3, "b": [1.5]}


# --- Escritor ----------------------------------------------------------------

@pytest.fixture
def pg_dublado(monkeypatch):
    registro = {"escritas": [], "esvaziadas": [], "contagens": {}, "prov": [],
                "apagada": [], "tabelas": {"carga_fonte", "proveniencia_feicao"}}

    class _Engine:
        def dispose(self):
            pass

    class _Insp:
        def get_table_names(self, schema=None):
            return sorted(registro["tabelas"] | {"casa"})

    monkeypatch.setattr(w, "create_engine", lambda url: _Engine())
    monkeypatch.setattr(w, "inspect", lambda engine: _Insp())
    monkeypatch.setattr(w, "_get_dest_columns", lambda engine, schema, tabela: None)
    monkeypatch.setattr(w, "_get_notnull_cols", lambda engine, schema, tabela: [])
    monkeypatch.setattr(w, "_dimensao_destino", lambda *a, **k: None)
    monkeypatch.setattr(w, "_contar_linhas_existentes",
                        lambda engine, schema, tabelas: dict(registro["contagens"]))
    monkeypatch.setattr(w, "_esvaziar_tabelas",
                        lambda engine, schema, tabelas: registro["esvaziadas"].extend(tabelas))
    monkeypatch.setattr(w, "_apagar_proveniencia",
                        lambda engine, schema, classes: registro["apagada"].extend(classes))
    monkeypatch.setattr(
        w, "_write_gdf",
        lambda gdf, tabela, engine, schema: registro["escritas"].append(tabela) or len(gdf))
    monkeypatch.setattr(
        w, "_gravar_proveniencia",
        lambda engine, schema, carga, linhas, report=None: registro["prov"].append(
            (list(registro["escritas"]), carga, linhas)))
    return registro


def _gdf():
    return gpd.GeoDataFrame({"geocodigo": [str(uuid.uuid4())]},
                            geometry=[Point(0, 0)], crs="EPSG:4674")


def _prov(gdf):
    return {"carga": {"id": str(uuid.uuid4()), "fonte": "F"},
            "linhas": {"edgv.casa": [{"geocodigo": gdf["geocodigo"].iloc[0],
                                      "id_externo": "x:1", "atributos_originais": {}}]}}


def test_proveniencia_gravada_depois_das_feicoes(pg_dublado):
    g = _gdf()
    w.write_postgis({"edgv.casa": g}, _pg(), proveniencia=_prov(g))
    ((escritas_antes, carga, linhas),) = pg_dublado["prov"]
    assert escritas_antes == ["casa"], "proveniência gravada antes da feição"
    assert list(linhas) == ["casa"], "classe deve ir sem o schema"


def test_destino_sem_extensao_aborta_antes_de_gravar(pg_dublado):
    pg_dublado["tabelas"] = set()
    g = _gdf()
    with pytest.raises(ValueError) as exc:
        w.write_postgis({"edgv.casa": g}, _pg(), proveniencia=_prov(g))
    assert "carga_fonte" in str(exc.value)
    assert pg_dublado["escritas"] == [] and pg_dublado["prov"] == []


def test_replace_apaga_a_proveniencia_das_classes_esvaziadas(pg_dublado):
    pg_dublado["contagens"] = {"casa": 3}
    g = _gdf()
    w.write_postgis({"edgv.casa": g}, _pg(), se_existir="replace", proveniencia=_prov(g))
    assert pg_dublado["esvaziadas"] == ["casa"]
    assert pg_dublado["apagada"] == ["casa"]


def test_sem_proveniencia_o_escritor_nao_toca_nas_tabelas(pg_dublado):
    pg_dublado["contagens"] = {"casa": 3}
    w.write_postgis({"edgv.casa": _gdf()}, _pg(), se_existir="replace")
    assert pg_dublado["apagada"] == [] and pg_dublado["prov"] == []
