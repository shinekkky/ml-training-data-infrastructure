from pathlib import Path

import pytest

from mlinfra.utils import paths
from mlinfra.utils.paths import ensure_directory, get_project_root, resolve_project_path


def test_root_is_nearest_checkout(checkout: Path, monkeypatch: pytest.MonkeyPatch):
    nested = checkout / "src" / "mlinfra"
    (nested / "pyproject.toml").touch()  # A pyproject alone is not enough.
    monkeypatch.chdir(nested)
    assert get_project_root() == checkout


def test_root_uses_editable_source_outside_checkout(
    checkout: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(paths, "__file__", str(checkout / "src/mlinfra/utils/paths.py"))
    assert get_project_root() == checkout


def test_wheel_falls_back_to_working_directory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(paths, "__file__", str(tmp_path / "site-packages/mlinfra/utils/paths.py"))
    assert get_project_root() == tmp_path


def test_resolve_relative_and_absolute(
    checkout: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    monkeypatch.chdir(checkout / "src")
    assert (
        resolve_project_path("configs/../inputs/samples.yaml") == checkout / "inputs/samples.yaml"
    )
    assert resolve_project_path(tmp_path / "outside.yaml") == tmp_path / "outside.yaml"


def test_directory_creation_is_idempotent(checkout: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.chdir(checkout)
    directory = ensure_directory("logs/nested")
    assert directory == checkout / "logs/nested"
    assert directory.is_dir()
    assert ensure_directory(directory) == directory


def test_directory_cannot_replace_file(tmp_path: Path):
    path = tmp_path / "existing.txt"
    path.write_text("keep this", encoding="utf-8")
    with pytest.raises(FileExistsError):
        ensure_directory(path)
    assert path.read_text(encoding="utf-8") == "keep this"


@pytest.mark.skipif(Path("C:local.yaml").anchor == "", reason="Windows path semantics")
@pytest.mark.parametrize("path", ["C:local.yaml", "\\local.yaml"])
def test_partially_anchored_windows_paths_are_rejected(path: str):
    with pytest.raises(ValueError, match="fully absolute or project-relative"):
        resolve_project_path(path)
