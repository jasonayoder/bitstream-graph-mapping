"""Configuration (YAML + pydantic): ``load_config(path, overrides)``, ``RunConfig``."""

from bgm.config.schema import RunConfig, dump_config, load_config

__all__ = ["RunConfig", "dump_config", "load_config"]
