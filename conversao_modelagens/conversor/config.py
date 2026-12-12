import copy
import json
import os
import logging

from .schema import validate_against_schema

logger = logging.getLogger(__name__)

VALID_DIRECTIONS = {"A=>B", "B=>A"}
VALID_SOURCE_TYPES = {"postgis", "shapefile"}

VALID_SE_EXISTIR = ("abortar", "append", "replace")

DEFAULT_OPTIONS = {
    "clip_geometry": None,
    "clip_file": None,
    "reproject_to": None,
    "log_file": None,
    "error_action": "skip",
}


def load_config(config_path: str) -> dict:
    config_path = os.path.abspath(config_path)
    if not os.path.isfile(config_path):
        raise FileNotFoundError(f"Arquivo de configuração não encontrado: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)

    config_dir = os.path.dirname(config_path)

    # O schema descreve o arquivo COMO ESCRITO. `_validate_config` normaliza a
    # config (injeta 'stages') e `_apply_defaults` preenche campos, então a
    # cópia precisa ser tirada antes, ou o schema julgaria algo que o usuário
    # nunca escreveu.
    raw = copy.deepcopy(config)

    # Imperativo primeiro: ele tem as mensagens boas do caminho comum.
    _validate_config(config, config_dir)

    # Schema depois, como camada adicional: pega o que o imperativo não vê,
    # tipicamente campo com nome errado que passaria despercebido e seria
    # ignorado em silêncio na execução.
    erros = validate_against_schema(raw)
    if erros:
        raise ValueError(
            "Config não bate com config_schema.json:\n  " + "\n  ".join(erros)
        )

    _resolve_paths(config, config_dir)
    _apply_defaults(config)

    return config


def _validate_config(config: dict, config_dir: str):
    for key in ("source", "destination"):
        if key not in config:
            raise ValueError(f"Campo obrigatório ausente no config: '{key}'")

    for endpoint_key in ("source", "destination"):
        endpoint = config[endpoint_key]
        if "type" not in endpoint:
            raise ValueError(f"Campo 'type' ausente em '{endpoint_key}'")
        if endpoint["type"] not in VALID_SOURCE_TYPES:
            raise ValueError(
                f"Tipo inválido em '{endpoint_key}': '{endpoint['type']}'. "
                f"Valores válidos: {VALID_SOURCE_TYPES}"
            )

    stages = _normalize_stages(config)
    _validate_stages(stages, config, config_dir)

    for clip_key in ("batch_clip", "segment_clip"):
        if clip_key in config:
            _validate_clip_source(config[clip_key], clip_key)

    if "batch_clip" in config and "folder_attribute" not in config["batch_clip"]:
        raise ValueError("Campo 'folder_attribute' ausente em 'batch_clip'")


def _normalize_stages(config: dict) -> list:
    """Normaliza a config para sempre expor uma lista `stages`.

    Aceita dois formatos:
    - Encadeado: `stages: [{mapping_file, direction, proveniencia?}, ...]`.
    - Legado (um estágio): `mapping_file` + `direction` no topo, que vira
      `stages` de um item. Mantém retrocompatibilidade total.

    Em qualquer caso, `source` é a entrada do pipeline e `destination`,
    `batch_clip`/`segment_clip` e `options.reproject_to` valem só na escrita
    final (último estágio). Estágios intermediários transformam em memória.
    """
    _recusar_quality_metadata(config)
    if "stages" in config:
        if config.get("proveniencia") is not None:
            raise ValueError(
                "Com 'stages', declare 'proveniencia' no último estágio, não no topo"
            )
        if config.get("mapping_file") is not None or config.get("direction") is not None:
            raise ValueError(
                "Use 'stages' OU 'mapping_file'+'direction' no topo, não os dois"
            )
        stages = config["stages"]
        if not isinstance(stages, list) or not stages:
            raise ValueError("'stages' deve ser uma lista não vazia")
    else:
        stages = [{
            "mapping_file": config.get("mapping_file"),
            "direction": config.get("direction"),
            "proveniencia": config.get("proveniencia"),
        }]

    config["stages"] = stages
    return stages


def _recusar_quality_metadata(config: dict):
    """`quality_metadata` gravava colunas de qualidade em cada feição, e a EDGV
    Topo 2.0 1.0.0 não as tem mais. Ignorá-lo em silêncio perderia a
    proveniência da carga; por isso a recusa explícita, com o caminho."""
    onde = []
    if "quality_metadata" in config:
        onde.append("topo")
    for i, stage in enumerate(config.get("stages") or []):
        if isinstance(stage, dict) and "quality_metadata" in stage:
            onde.append(f"estágio {i}")
    if onde:
        raise ValueError(
            "'quality_metadata' saiu na EDGV Topo 2.0 1.0.0 (a feição não guarda "
            f"mais qualidade), e aparece em: {', '.join(onde)}. Troque por "
            "'proveniencia' no último estágio: a carga vai para edgv.carga_fonte "
            "(fonte, data_referencia, escala_denominador, acuracia_planimetrica, "
            "validacao, confirmacao_geometria, confirmacao_atributos, licenca) e "
            "cada feição para edgv.proveniencia_feicao. Veja o README do conversor."
        )


def _validate_stages(stages: list, config: dict, config_dir: str):
    for i, stage in enumerate(stages):
        if not isinstance(stage, dict):
            raise ValueError(f"Estágio {i} deve ser um objeto JSON")

        if stage.get("proveniencia") is not None:
            if i != len(stages) - 1:
                raise ValueError(
                    f"'proveniencia' no estágio {i}: só o último estágio escreve no "
                    "destino, então só ele pode declarar a carga"
                )
            if config["destination"]["type"] != "postgis":
                raise ValueError(
                    "'proveniencia' exige destino postgis com a extensão da EDGV "
                    "Topo 2.0 (tabelas edgv.carga_fonte e edgv.proveniencia_feicao)"
                )
            if "batch_clip" in config:
                raise ValueError("'proveniencia' não vale no modo batch_clip (destino shapefile)")
            if not stage["proveniencia"].get("fonte"):
                raise ValueError("'proveniencia' exige 'fonte'")
            if not stage.get("mapping_file"):
                raise ValueError("'proveniencia' exige estágio com 'mapping_file' (passthrough não a grava)")

        mapping_file = stage.get("mapping_file")
        if mapping_file:
            mapping_path = mapping_file
            if not os.path.isabs(mapping_path):
                mapping_path = os.path.join(config_dir, mapping_path)
            if not os.path.isfile(mapping_path):
                raise FileNotFoundError(
                    f"Arquivo de mapeamento não encontrado (estágio {i}): {mapping_path}"
                )
            if stage.get("direction") not in VALID_DIRECTIONS:
                raise ValueError(
                    f"Direção inválida no estágio {i}: '{stage.get('direction')}'. "
                    f"Valores válidos: {VALID_DIRECTIONS}"
                )
        else:
            # Passthrough (sem mapeamento) só faz sentido como estágio único
            # no modo segment_clip — preserva o comportamento legado.
            if len(stages) > 1:
                raise ValueError(
                    f"Estágio {i} sem 'mapping_file': passthrough só é permitido "
                    "com um único estágio"
                )
            if "segment_clip" not in config:
                raise ValueError(
                    "Campo 'mapping_file' é obrigatório (exceto no modo segment_clip "
                    "sem mapeamento)"
                )


def _validate_clip_source(clip_cfg: dict, section_name: str):
    if "type" not in clip_cfg:
        raise ValueError(f"Campo 'type' ausente em '{section_name}'")
    if clip_cfg["type"] not in VALID_SOURCE_TYPES:
        raise ValueError(
            f"Tipo inválido em '{section_name}': '{clip_cfg['type']}'. "
            f"Valores válidos: {VALID_SOURCE_TYPES}"
        )
    if clip_cfg["type"] == "postgis":
        for key in ("host", "database", "user", "password", "table"):
            if key not in clip_cfg:
                raise ValueError(f"Campo '{key}' ausente em '{section_name}' (tipo postgis)")
    elif clip_cfg["type"] == "shapefile":
        if "path" not in clip_cfg:
            raise ValueError(f"Campo 'path' ausente em '{section_name}' (tipo shapefile)")


def _resolve_relative(path: str, base_dir: str) -> str:
    if not os.path.isabs(path):
        return os.path.abspath(os.path.join(base_dir, path))
    return path


def _resolve_paths(config: dict, config_dir: str):
    for stage in config.get("stages", []):
        if stage.get("mapping_file"):
            stage["mapping_file"] = _resolve_relative(stage["mapping_file"], config_dir)

    for endpoint_key in ("source", "destination"):
        endpoint = config[endpoint_key]
        if endpoint["type"] == "shapefile" and "path" in endpoint:
            endpoint["path"] = _resolve_relative(endpoint["path"], config_dir)

    options = config.get("options", {})
    for opt_key in ("clip_file", "log_file"):
        if options.get(opt_key):
            options[opt_key] = _resolve_relative(options[opt_key], config_dir)

    for clip_key in ("batch_clip", "segment_clip"):
        if clip_key in config:
            cc = config[clip_key]
            if cc["type"] == "shapefile" and "path" in cc:
                cc["path"] = _resolve_relative(cc["path"], config_dir)


def _apply_defaults(config: dict):
    if "options" not in config:
        config["options"] = {}
    for key, default_val in DEFAULT_OPTIONS.items():
        config["options"].setdefault(key, default_val)

    source = config["source"]
    if source["type"] == "postgis":
        source.setdefault("port", 5432)
        source.setdefault("schema", "public")
        source.setdefault("tables", [])
        source.setdefault("srid", 4326)

    dest = config["destination"]
    if dest["type"] == "shapefile":
        dest.setdefault("encoding", "UTF-8")
        dest.setdefault("srid", 4326)
    if dest["type"] == "postgis":
        dest.setdefault("port", 5432)
        dest.setdefault("schema", "public")
        dest.setdefault("srid", 4326)

    for clip_key in ("batch_clip", "segment_clip"):
        if clip_key in config:
            cc = config[clip_key]
            if cc["type"] == "postgis":
                cc.setdefault("port", 5432)
                cc.setdefault("schema", "public")
                cc.setdefault("geom_column", "geom")


def load_mapping(mapping_path: str) -> dict:
    with open(mapping_path, "r", encoding="utf-8") as f:
        return json.load(f)
