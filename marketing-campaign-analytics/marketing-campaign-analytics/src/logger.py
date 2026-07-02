"""Centralised logging configuration.

Every module obtains its logger via :func:`get_logger`, which guarantees a
single consistent setup: coloured-free console output plus a rotating file
handler under ``logs/``.
"""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_CONFIGURED = False


def setup_logging(
    level: str = "INFO",
    log_file: Path | str = "logs/pipeline.log",
    fmt: str = _DEFAULT_FORMAT,
) -> None:
    """Configure the root logger exactly once.

    Args:
        level: Minimum log level (e.g. ``"INFO"``, ``"DEBUG"``).
        log_file: Destination file for persistent logs.
        fmt: Log record format string.
    """
    global _CONFIGURED
    if _CONFIGURED:
        return

    log_file = Path(log_file)
    log_file.parent.mkdir(parents=True, exist_ok=True)

    formatter = logging.Formatter(fmt)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    file_handler = RotatingFileHandler(
        log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(level.upper())
    root.addHandler(console_handler)
    root.addHandler(file_handler)

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a named logger, ensuring logging has been configured.

    Args:
        name: Logger name, typically ``__name__`` of the calling module.

    Returns:
        A configured :class:`logging.Logger` instance.
    """
    if not _CONFIGURED:
        setup_logging()
    return logging.getLogger(name)
