import logging
from collections.abc import Iterator
from pathlib import Path

import pytest

from mlinfra.logging import setup_logging


@pytest.fixture(autouse=True)
def restore_root_logging() -> Iterator[None]:
    root = logging.getLogger()
    level, original_handlers = root.level, root.handlers[:]
    yield
    for handler in root.handlers[:]:
        if handler not in original_handlers:
            root.removeHandler(handler)
            handler.close()
    root.setLevel(level)


def test_console_and_file_logging(checkout: Path, monkeypatch: pytest.MonkeyPatch, capsys):
    monkeypatch.chdir(checkout / "src")
    setup_logging("warning", "logs/run/output.log")
    logger = logging.getLogger("mlinfra.tests")
    logger.info("below threshold")
    try:
        raise RuntimeError("original exception")
    except RuntimeError:
        logger.exception("operation failed")

    console = capsys.readouterr().err
    log_file = (checkout / "logs/run/output.log").read_text(encoding="utf-8")
    assert console == log_file
    assert console[:4].isdigit()
    assert "ERROR mlinfra.tests: operation failed" in console
    assert "Traceback (most recent call last):" in console
    assert "RuntimeError: original exception" in console
    assert "below threshold" not in console


def test_reinitialization_does_not_duplicate_handlers(tmp_path: Path, capsys):
    root = logging.getLogger()
    existing = root.handlers[:]
    log_file = tmp_path / "output.log"
    setup_logging(log_file=log_file)
    first_file_handler = next(
        handler
        for handler in root.handlers
        if handler not in existing and isinstance(handler, logging.FileHandler)
    )
    setup_logging(log_file=log_file)
    assert all(handler in root.handlers for handler in existing)
    assert len(root.handlers) == len(existing) + 2
    assert first_file_handler.stream is None
    logging.getLogger("mlinfra.tests").info("unique message")
    assert capsys.readouterr().err.count("unique message") == 1
    assert log_file.read_text(encoding="utf-8").count("unique message") == 1
    setup_logging(logging.DEBUG)
    assert len(root.handlers) == len(existing) + 1
    assert root.level == logging.DEBUG


def test_invalid_level():
    with pytest.raises(ValueError, match="Invalid logging level"):
        setup_logging("VERBOSE")
