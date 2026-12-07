"""Shared fixtures for tests that must not depend on the real checkout."""

from pathlib import Path

import pytest


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    root = tmp_path / "checkout"
    package = root / "src" / "mlinfra"
    package.mkdir(parents=True)
    (root / "pyproject.toml").write_text('[project]\nname = "mlinfra"\n', encoding="utf-8")
    (package / "__init__.py").touch()
    return root
