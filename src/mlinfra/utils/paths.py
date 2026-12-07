"""Resolve paths consistently from source checkouts and installed packages."""

from pathlib import Path


def _is_checkout(path: Path) -> bool:
    return (path / "pyproject.toml").is_file() and (
        path / "src" / "mlinfra" / "__init__.py"
    ).is_file()


def get_project_root() -> Path:
    """Use the nearest checkout above cwd, then the source checkout, then cwd."""
    cwd = Path.cwd().resolve()
    for candidate in (cwd, *cwd.parents):
        if _is_checkout(candidate):
            return candidate

    module = Path(__file__).resolve()
    for candidate in module.parents:
        if _is_checkout(candidate) and candidate / "src" in module.parents:
            return candidate
    return cwd


def resolve_project_path(path: str | Path) -> Path:
    """Normalize an absolute path or anchor a relative path at the project root."""
    candidate = Path(path).expanduser()
    if candidate.is_absolute():
        return candidate.resolve()
    # On Windows, e.g. C:config.yaml or \config.yaml depends on a drive's cwd or root.
    if candidate.anchor:
        raise ValueError(f"Use a fully absolute or project-relative path: {path}")
    return (get_project_root() / candidate).resolve()


def ensure_directory(path: str | Path) -> Path:
    """Create the directory and parents if needed, and return the resolved path."""
    directory = resolve_project_path(path)
    directory.mkdir(parents=True, exist_ok=True)
    return directory
