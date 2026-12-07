"""Configure console and optional file logging for an mlinfra process."""

import logging
from pathlib import Path

from .utils.paths import ensure_directory, resolve_project_path

_OWNER_ATTRIBUTE = "_mlinfra_handler"
_LOG_FORMAT = "%(asctime)s %(levelname)s %(name)s: %(message)s"


def setup_logging(level: str | int = "INFO", log_file: str | Path | None = None) -> None:
    """Set up root logging at startup, replacing only handlers owned by mlinfra."""
    if isinstance(level, str):
        numeric_level = logging.getLevelNamesMapping().get(level.upper())
    else:
        numeric_level = level
    if not isinstance(numeric_level, int):
        raise ValueError(f"Invalid logging level: {level!r}")

    logger = logging.getLogger()
    handlers: list[logging.Handler] = [logging.StreamHandler()]
    if log_file is not None:
        path = resolve_project_path(log_file)
        ensure_directory(path.parent)
        handlers.append(logging.FileHandler(path, encoding="utf-8"))

    formatter = logging.Formatter(_LOG_FORMAT)
    for handler in handlers:
        setattr(handler, _OWNER_ATTRIBUTE, True)
        handler.setFormatter(formatter)
        handler.setLevel(numeric_level)

    for handler in logger.handlers[:]:
        if getattr(handler, _OWNER_ATTRIBUTE, False):
            logger.removeHandler(handler)
            handler.close()
    logger.setLevel(numeric_level)
    for handler in handlers:
        logger.addHandler(handler)
