from pathlib import Path

import pytest

from mlinfra import __version__, cli


@pytest.mark.parametrize(
    ("argument", "expected"),
    [("--help", "usage: mlinfra"), ("--version", f"mlinfra {__version__}")],
)
def test_help_and_version(argument: str, expected: str, capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main([argument])
    assert exit_info.value.code == 0
    assert expected in capsys.readouterr().out


def test_config_validation(checkout: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    configs = checkout / "configs"
    configs.mkdir()
    config = configs / "default.yaml"
    config.write_text("logging: {level: INFO}", encoding="utf-8")
    monkeypatch.chdir(checkout / "src")
    assert cli.main(["config", "validate", "--config", "configs/default.yaml"]) == 0
    assert str(config) in capsys.readouterr().out
    assert cli.main(["config", "validate"]) == 0
    assert "default configuration" in capsys.readouterr().out


def test_config_errors(tmp_path: Path, capsys):
    config = tmp_path / "input.yaml"
    args = ["config", "validate", "--config", str(config)]
    assert cli.main(args) == 1
    assert "Could not read configuration" in capsys.readouterr().err
    config.write_text("invalid: [", encoding="utf-8")
    assert cli.main(args) == 1
    assert "Invalid YAML" in capsys.readouterr().err


def test_invalid_cli_syntax(capsys):
    with pytest.raises(SystemExit) as exit_info:
        cli.main(["config"])
    assert exit_info.value.code == 2
    assert "required" in capsys.readouterr().err


def test_env_dispatch(monkeypatch: pytest.MonkeyPatch, capsys):
    def fake_main():
        print("diagnostics dispatched")
        return 0

    monkeypatch.setattr(cli.environment, "main", fake_main)
    assert cli.main(["env"]) == 0
    assert "diagnostics dispatched" in capsys.readouterr().out
