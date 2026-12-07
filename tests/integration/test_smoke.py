import shutil
import subprocess
import sys
import sysconfig
from pathlib import Path

from mlinfra import __version__


def test_installed_cli(tmp_path: Path):
    scripts = Path(sysconfig.get_path("scripts"))
    executable = shutil.which("mlinfra", path=str(scripts))
    assert executable is not None, "Install mlinfra before running the CLI smoke test"

    version = subprocess.run(
        [executable, "--version"], cwd=tmp_path, capture_output=True, text=True, timeout=15
    )
    assert version.returncode == 0, version.stderr
    assert version.stdout.strip() == f"mlinfra {__version__}"

    configs = tmp_path / "configs"
    configs.mkdir()
    config = configs / "test.yaml"
    config.write_text("smoke: true\n", encoding="utf-8")
    validation = subprocess.run(
        [executable, "config", "validate", "--config", str(config)],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert validation.returncode == 0, validation.stderr
    assert "Valid configuration" in validation.stdout

    # Exercise python -m from a directory with no checkout or PYTHONPATH adjustments.
    default = subprocess.run(
        [sys.executable, "-m", "mlinfra.cli", "config", "validate"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert default.returncode == 0, default.stderr
    assert "default configuration" in default.stdout
