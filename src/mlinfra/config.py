"""Read YAML configuration without interpreting application-specific settings."""

from importlib.resources import as_file, files
from pathlib import Path

import yaml

from .utils.paths import get_project_root, resolve_project_path

DEFAULT_CONFIG_PATH = Path("configs") / "default.yaml"


class ConfigError(ValueError):
    """Configuration content is not a readable, non-empty YAML mapping."""


def load_config(path: str | Path) -> dict:
    """Read a non-empty YAML mapping; a missing file raises FileNotFoundError."""
    config_path = resolve_project_path(path)
    try:
        config = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, ValueError) as exc:
        raise ConfigError(f"Invalid YAML in {config_path}: {exc}") from exc

    if not isinstance(config, dict) or not config:
        raise ConfigError(f"Expected a non-empty YAML mapping in {config_path}")
    return config


def load_default_config() -> dict:
    """Read the checkout default when available, otherwise the packaged default."""
    checkout_config = get_project_root() / DEFAULT_CONFIG_PATH
    if checkout_config.is_file():
        return load_config(checkout_config)
    with as_file(files("mlinfra").joinpath("default.yaml")) as packaged_config:
        return load_config(packaged_config)
