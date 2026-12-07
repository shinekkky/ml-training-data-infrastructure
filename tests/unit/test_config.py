from pathlib import Path

import pytest
import yaml

from mlinfra.config import ConfigError, load_config, load_default_config


def test_load_valid_yaml_from_project_root(checkout: Path, monkeypatch: pytest.MonkeyPatch):
    configs = checkout / "configs"
    configs.mkdir()
    (configs / "sample.yaml").write_text(
        "logging:\n  level: DEBUG\nitems: [1, 2]\n", encoding="utf-8"
    )
    monkeypatch.chdir(configs)
    assert load_config(Path("configs/sample.yaml")) == {
        "logging": {"level": "DEBUG"},
        "items": [1, 2],
    }


def test_missing_file(tmp_path: Path):
    missing = tmp_path / "missing.yaml"
    with pytest.raises(FileNotFoundError) as error:
        load_config(missing)
    assert Path(error.value.filename) == missing


@pytest.mark.parametrize("text", ["items: [1, 2", "!!python/name:builtins.print"])
def test_invalid_or_unsafe_yaml(tmp_path: Path, text: str):
    config = tmp_path / "invalid.yaml"
    config.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="Invalid YAML") as error:
        load_config(config)
    assert isinstance(error.value.__cause__, yaml.YAMLError)


@pytest.mark.parametrize("text", ["[1, 2]", "a scalar", "# comment only", "{}", "null"])
def test_invalid_root(tmp_path: Path, text: str):
    config = tmp_path / "invalid-root.yaml"
    config.write_text(text, encoding="utf-8")
    with pytest.raises(ConfigError, match="non-empty YAML mapping"):
        load_config(config)


def test_default_from_checkout(checkout: Path, monkeypatch: pytest.MonkeyPatch):
    configs = checkout / "configs"
    configs.mkdir()
    (configs / "default.yaml").write_text("logging: {level: WARNING}", encoding="utf-8")
    monkeypatch.chdir(checkout)
    assert load_default_config() == {"logging": {"level": "WARNING"}}


def test_default_falls_back_to_package_resource(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = Path(__file__).resolve().parents[2]
    monkeypatch.setattr("mlinfra.config.get_project_root", lambda: tmp_path)
    assert load_default_config() == load_config(root / "configs" / "default.yaml")
