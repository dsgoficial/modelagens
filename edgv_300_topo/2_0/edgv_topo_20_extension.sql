--================================================================
-- EDGV Topo 2.0 — Extension Script
-- Aplicar APÓS edgv_topo_20.sql
--
-- Seções:
--   1. Função explode_geom() + triggers
--   2. Qualidade fora da feição (rev 1.0.0): o que saiu e para onde foi
--   3. Coluna geocodigo (todas as tabelas edgv com geometria)
--   4. Autoria e datas de edição: histórico do DSG Versioning (rev 0.19.0)
--   5. Trigger preserva_geocodigo()
--   6. Tabela de estilos (layer_styles)
--   7. Tabelas auxiliares SAP / revisão / track
--   8. Proveniência da carga de fonte externa e completude por subfase
--
-- Rev 0.19.0: esta extensão não mantém mais autoria, datas de edição,
-- linhagem nem depreciação. Numa base versionada pelo DSG Versioning
-- (1cgeo/dsg_versioning, decisão D019), esses fatos são eventos do histórico.
-- Trigger que altera a linha com usuário ou relógio divergiria entre clones e
-- gravaria o integrador como autor; por isso os triggers restantes só usam a
-- própria linha.
--
-- Rev 1.0.0: a feição tem só geometria, atributos temáticos e geocodigo. O
-- metadado de qualidade (validação, confirmações, acurácia, idade, fontes,
-- confiabilidade, escala máxima) mora no SAP 3.0, ligado à feição pelo
-- geocodigo. Desta extensão sai para o SAP só o que a carga de fonte externa
-- sabe e o SAP não: a carga (edgv.carga_fonte) e a proveniência de cada
-- feição (edgv.proveniencia_feicao), que o SAP lê na importação.
--================================================================

--########################################################
-- 1. Função explodir multi geometrias
--    Adaptada para EDGV Topo 2.0
--########################################################

CREATE EXTENSION IF NOT EXISTS hstore;

CREATE OR REPLACE FUNCTION public.explode_geom()
  RETURNS trigger AS
$BODY$
    DECLARE querytext1 text;
    DECLARE querytext2 text;
    DECLARE r record;
    BEGIN

	IF ST_NumGeometries(NEW.geom) > 1 THEN

		querytext1 := 'INSERT INTO ' || quote_ident(TG_TABLE_SCHEMA) || '.' || quote_ident(TG_TABLE_NAME) || '(';
		querytext2 := 'geom) SELECT ';

		FOR r IN SELECT (each(hstore(NEW))).*
		LOOP
			IF r.key <> 'geom' AND r.key <> 'id' AND r.key <> 'geocodigo' THEN
				querytext1 := querytext1 || quote_ident(r.key) || ',';
				IF r.value IS NOT NULL AND r.value <> '' THEN
					querytext2 := querytext2 || quote_literal(r.value) || ',';
				ELSE
					querytext2 := querytext2 || 'NULL' || ',';
				END IF;
			END IF;
		END LOOP;

		IF TG_OP = 'UPDATE' THEN
			EXECUTE 'DELETE FROM ' || quote_ident(TG_TABLE_SCHEMA) || '.' || quote_ident(TG_TABLE_NAME) || ' WHERE id = ' || quote_literal(OLD.id);
		END IF;

		querytext1 := querytext1  || querytext2;
		EXECUTE querytext1 || 'ST_Multi((ST_Dump(' || quote_literal(NEW.geom::text) || '::geometry)).geom);';
		RETURN NULL;
	ELSE
		RETURN NEW;
	END IF;
    END;
$BODY$
  LANGUAGE plpgsql VOLATILE
  COST 100;
ALTER FUNCTION public.explode_geom()
  OWNER TO postgres;

GRANT EXECUTE ON FUNCTION public.explode_geom() TO PUBLIC;

-- Cria trigger de explodir multi geometrias

DO $$DECLARE r record;
BEGIN
	FOR r in select f_table_schema, f_table_name from public.geometry_columns
    LOOP
	IF r.f_table_schema = 'edgv' THEN
		EXECUTE 'DROP TRIGGER IF EXISTS a_explode_geom ON edgv.' || quote_ident(r.f_table_name);
		EXECUTE 'CREATE TRIGGER a_explode_geom BEFORE INSERT OR UPDATE ON edgv.' || quote_ident(r.f_table_name) || ' FOR EACH ROW EXECUTE PROCEDURE public.explode_geom()';
	END IF;
    END LOOP;
END$$;

--########################################################
-- 2. Qualidade fora da feição (rev 1.0.0)
--    Saíram desta extensão as colunas de qualidade da feição, os domínios
--    delas (status de ciclo de vida, validação, confirmação de geometria e
--    de atributos, método de aquisição, confiabilidade) e as funções de
--    cálculo na leitura. Os domínios e as funções migraram para o schema
--    `qualidade` do banco do SAP 3.0 (1cgeo/controle_acervo), que guarda os
--    eventos de qualidade de cada feição pelo geocodigo e calcula o estado.
--    A tabela de completude virou a classe aux_completude_subfase_a do
--    master. O changelog (seção 1.10) dá a lista completa e o incremento.
--########################################################

--########################################################
-- 3. Coluna geocodigo
--    Adicionada a todas as tabelas edgv com geometria. É a identidade da
--    feição no DSG Versioning e a chave com que o SAP 3.0 liga a ela os
--    eventos e o estado de qualidade. Única por tabela.
--########################################################

DO $$DECLARE r record; t text;
BEGIN
    FOR r in select f_table_name from public.geometry_columns
              WHERE f_table_schema = 'edgv'
    LOOP
        t := r.f_table_name;
        -- IF NOT EXISTS para idempotência
        EXECUTE 'ALTER TABLE edgv.' || quote_ident(t)
            || ' ADD COLUMN IF NOT EXISTS geocodigo UUID NOT NULL DEFAULT uuid_generate_v4() UNIQUE;';
    END LOOP;
END$$;

--########################################################
-- 4. Autoria e datas de edição (rev 0.19.0)
--    As colunas operador_criacao, data_criacao, operador_atualizacao e
--    data_atualizacao saíram do modelo: quem editou e quando são eventos do
--    histórico do DSG Versioning, que separa autor, responsável pela
--    resolução e integrador. O produto que precisar delas as projeta do
--    histórico.
--########################################################

--########################################################
-- 5. Trigger preserva_geocodigo()
--    Preserva geocodigo em UPDATE (impede alteração acidental)
--    Garante geocodigo em INSERT (fallback para DEFAULT)
--    Usa só a própria linha, sem usuário nem relógio.
--########################################################

CREATE OR REPLACE FUNCTION public.preserva_geocodigo()
  RETURNS trigger AS
$BODY$
    BEGIN

		IF TG_OP = 'UPDATE' THEN
			-- Preserva geocodigo: impede alteração acidental
			NEW.geocodigo = OLD.geocodigo;
		ELSIF TG_OP = 'INSERT' THEN
			-- Garante geocodigo se NULL (fallback para o DEFAULT)
			IF NEW.geocodigo IS NULL THEN
				NEW.geocodigo = uuid_generate_v4();
			END IF;
		END IF;

		RETURN NEW;
	END;
$BODY$
  LANGUAGE plpgsql VOLATILE
  COST 100;
ALTER FUNCTION public.preserva_geocodigo()
  OWNER TO postgres;

GRANT EXECUTE ON FUNCTION public.preserva_geocodigo() TO PUBLIC;

-- Cria o trigger em todas as tabelas edgv e remove os da 0.18.0
-- (b_preenche_metadado, c_computa_qualidade), para que reaplicar esta
-- extensão atualize um banco existente.

DO $$DECLARE r record;
BEGIN
	FOR r in select f_table_schema, f_table_name from public.geometry_columns
    LOOP
	IF r.f_table_schema = 'edgv' THEN
		EXECUTE 'DROP TRIGGER IF EXISTS b_preenche_metadado ON edgv.' || quote_ident(r.f_table_name);
		EXECUTE 'DROP TRIGGER IF EXISTS c_computa_qualidade ON edgv.' || quote_ident(r.f_table_name);
		EXECUTE 'DROP TRIGGER IF EXISTS b_preserva_geocodigo ON edgv.' || quote_ident(r.f_table_name);
		EXECUTE 'CREATE TRIGGER b_preserva_geocodigo BEFORE INSERT OR UPDATE ON edgv.' || quote_ident(r.f_table_name) || ' FOR EACH ROW EXECUTE PROCEDURE public.preserva_geocodigo()';
	END IF;
    END LOOP;
END$$;

DROP FUNCTION IF EXISTS public.preenche_metadado();

--########################################################
-- 6. Tabela de estilos (layer_styles)
--########################################################

CREATE TABLE IF NOT EXISTS public.layer_styles
(
  id serial NOT NULL PRIMARY KEY,
  f_table_catalog character varying,
  f_table_schema character varying,
  f_table_name character varying,
  f_geometry_column character varying,
  grupo_estilo_id INTEGER,
  stylename character varying(255),
  styleqml text,
  stylesld text,
  useasdefault boolean,
  description text,
  owner character varying(30),
  ui text,
  update_time timestamp without time zone DEFAULT now(),
  type character varying,
  CONSTRAINT unique_styles UNIQUE (f_table_schema,f_table_name,stylename)
)
WITH (
  OIDS=FALSE
);
ALTER TABLE public.layer_styles OWNER TO postgres;

GRANT ALL ON TABLE public.layer_styles TO public;

-- Função que atualiza o nome do banco na tabela de estilos

CREATE OR REPLACE FUNCTION public.estilo()
  RETURNS integer AS
$BODY$
    UPDATE public.layer_styles
        SET f_table_catalog = (select current_catalog);
    SELECT 1;
$BODY$
  LANGUAGE sql VOLATILE
  COST 100;
ALTER FUNCTION public.estilo()
  OWNER TO postgres;

GRANT EXECUTE ON FUNCTION public.estilo() TO PUBLIC;

--########################################################
-- 7. Tabelas auxiliares SAP / revisão / track
--########################################################

-- 7.1 sap_local

CREATE TABLE IF NOT EXISTS public.sap_local(
	id INTEGER NOT NULL PRIMARY KEY DEFAULT 1,
  atividade_id INTEGER NOT NULL,
  json_atividade TEXT NOT NULL,
	data_inicio timestamp with time zone,
	data_fim timestamp with time zone,
  nome_usuario VARCHAR(255),
  usuario_uuid UUID,
  geom geometry(POLYGON, 4326) NOT NULL,
  CONSTRAINT chk_single_row CHECK (id = 1)
);

ALTER TABLE public.sap_local
    OWNER to postgres;

GRANT ALL ON TABLE public.sap_local TO PUBLIC;

-- 7.2 aux_grid_revisao_a

CREATE TABLE IF NOT EXISTS public.aux_grid_revisao_a(
	 id uuid NOT NULL DEFAULT uuid_generate_v4(),
	 rank integer,
	 visited boolean,
	 atividade_id integer,
   unidade_trabalho_id integer,
	 etapa_id integer,
   data_atualizacao timestamp without time zone,
	 geom geometry(MultiPolygon, 4674),
	 CONSTRAINT aux_grid_revisao_a_pk PRIMARY KEY (id)
	 WITH (FILLFACTOR = 80)
);
CREATE INDEX IF NOT EXISTS aux_grid_revisao_a_geom ON public.aux_grid_revisao_a USING gist (geom);

ALTER TABLE public.aux_grid_revisao_a OWNER TO postgres;

GRANT ALL ON TABLE public.aux_grid_revisao_a TO public;

-- 7.3 aux_track_p + aux_track_l (materialized view)

CREATE TABLE IF NOT EXISTS public.aux_track_p(
    id uuid NOT NULL DEFAULT uuid_generate_v4(),
    operador text,
    data_track date,
    x_ll real,
    y_ll real,
    track_id text,
    track_segment integer,
    track_segment_point_index integer,
    elevation real,
    creation_time timestamp with time zone,
    geom geometry(Point,4674),
    data_importacao timestamp(6) without time zone,
    vtr text,
    CONSTRAINT aux_track_p_pk PRIMARY KEY (id)
    WITH (FILLFACTOR = 80)
);

CREATE INDEX IF NOT EXISTS aux_track_p_geom ON public.aux_track_p USING gist (geom);

ALTER TABLE public.aux_track_p OWNER to postgres;

GRANT SELECT ON TABLE public.aux_track_p TO public;

DO $$ BEGIN
IF NOT EXISTS (SELECT 1 FROM pg_matviews WHERE schemaname = 'public' AND matviewname = 'aux_track_l') THEN
    EXECUTE $mat$
    CREATE MATERIALIZED VIEW public.aux_track_l
    AS
     SELECT row_number() OVER () AS id,
        a.data_track,
        a.track_id,
        a.operador,
        a.vtr,
        min(a.creation_time) AS min_t,
        max(a.creation_time) AS max_t,
        st_makeline(st_setsrid(st_makepointm(st_x(a.geom), st_y(a.geom), date_part('epoch'::text, a.creation_time)), 4674) ORDER BY a.creation_time)::geometry(LineStringM,4674) AS geom
       FROM public.aux_track_p AS a
      GROUP BY a.data_track, a.track_id, a.operador, a.vtr
    WITH DATA
    $mat$;
END IF;
END $$;

ALTER TABLE public.aux_track_l OWNER TO postgres;

GRANT SELECT ON TABLE public.aux_track_l TO public;

--########################################################
-- 8. Proveniência da carga de fonte externa e completude por subfase
--    As duas tabelas de proveniência não têm geometria nem geocodigo: não
--    são classe da base versionada. O SAP 3.0 as lê na importação de uma
--    carga e passa o conteúdo aos eventos de qualidade (evento "fonte da
--    carga") de cada feição.
--########################################################

-- 8.1 edgv.carga_fonte: uma linha por carga de fonte externa (OSM, Overture,
--     IBGE, Natural Earth, ...), com o que vale para a carga inteira: a
--     fonte (organização e produto), a data de referência, a escala, a
--     acurácia e os níveis de validação e de confirmação que a fonte já
--     traz. Os níveis são os códigos dos domínios do SAP 3.0 (schema
--     qualidade), aqui SMALLINT sem chave estrangeira; nulo quer dizer que a
--     carga não afirma aquela dimensão. O id é UUID, gerado por quem carrega
--     ou pelo DEFAULT, para que cargas de bancos diferentes não colidam ao
--     chegar à mesma base do SAP.
CREATE TABLE IF NOT EXISTS edgv.carga_fonte (
    id UUID NOT NULL DEFAULT uuid_generate_v4(),
    nome TEXT NOT NULL,
    fonte TEXT NOT NULL,
    data_referencia DATE,
    escala_denominador INTEGER,
    acuracia_planimetrica REAL,
    acuracia_altimetrica REAL,
    validacao SMALLINT,
    confirmacao_geometria SMALLINT,
    confirmacao_atributos SMALLINT,
    licenca TEXT,
    CONSTRAINT carga_fonte_pk PRIMARY KEY (id)
);
ALTER TABLE edgv.carga_fonte OWNER TO postgres;
GRANT ALL ON TABLE edgv.carga_fonte TO public;

-- 8.2 edgv.proveniencia_feicao: uma linha por feição carregada, com o id que
--     ela tem na origem e o registro de origem inteiro (atributos_originais),
--     onde sobrevive o atributo que não tem coluna no modelo. classe é o nome
--     da tabela sem o schema (ex.: infra_via_deslocamento_l). É estática: a
--     edição da feição não a altera. A chave estrangeira só é conferida no
--     fim da transação, porque o FME pode gravar a carga e as feições em
--     lotes de tabelas diferentes.
CREATE TABLE IF NOT EXISTS edgv.proveniencia_feicao (
    classe TEXT NOT NULL,
    geocodigo UUID NOT NULL,
    carga_id UUID NOT NULL,
    id_externo TEXT,
    atributos_originais JSONB,
    CONSTRAINT proveniencia_feicao_pk PRIMARY KEY (classe, geocodigo, carga_id),
    CONSTRAINT proveniencia_feicao_carga_fk FOREIGN KEY (carga_id)
        REFERENCES edgv.carga_fonte (id) ON DELETE CASCADE
        DEFERRABLE INITIALLY DEFERRED
);
CREATE INDEX IF NOT EXISTS proveniencia_feicao_externo_idx
    ON edgv.proveniencia_feicao (carga_id, id_externo);
ALTER TABLE edgv.proveniencia_feicao OWNER TO postgres;
GRANT ALL ON TABLE edgv.proveniencia_feicao TO public;

-- 8.3 Completude por subfase (Apêndice F.2.3 do RT 08/2026). É a classe
--     edgv.aux_completude_subfase_a, gerada do master: a moldura da MI
--     1:25.000, mi_25k, subfase e nivel_completude (cumulativo: 2 Ausência
--     confirmada vale para toda escala, 3 a 6 = verificada até 1:250.000,
--     1:100.000, 1:50.000, 1:25.000). Ganha o geocodigo pelo laço da seção 3,
--     como toda classe. O master não gera unicidade composta, e uma MI tem um
--     só nível por subfase: a restrição fica aqui.
DO $$BEGIN
    IF to_regclass('edgv.aux_completude_subfase_a') IS NOT NULL THEN
        BEGIN
            ALTER TABLE edgv.aux_completude_subfase_a
                ADD CONSTRAINT aux_completude_subfase_a_uk UNIQUE (mi_25k, subfase);
        EXCEPTION WHEN duplicate_object OR duplicate_table THEN NULL;
        END;
    END IF;
END$$;

-- 8.4 Remoção dos objetos da 0.18.0 que gravavam valores derivados
--     (os triggers c_computa_qualidade já foram removidos na seção 5).
DROP FUNCTION IF EXISTS public.computa_qualidade();
DROP FUNCTION IF EXISTS public.recomputa_escala_idade();

-- 8.5 Linhagem (Apêndices C.7 e G.4): desde a rev 0.19.0 a relação entre
--     predecessores e sucessores na divisão, na fusão, na migração e na
--     reclassificação é registrada pelo DSG Versioning no mesmo evento da
--     operação, com a depreciação do original.
