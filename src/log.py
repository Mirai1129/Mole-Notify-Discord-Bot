"""Logging setup.

Importing this module has no side effects. Call :func:`setup_logging`
once at startup (``src.main.main`` does this); :func:`get_logger` is
the preferred way to obtain a module logger.
"""

from __future__ import annotations

import logging

__all__ = ["get_logger", "log", "setup_logging"]

_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

_logging_configured = False


def setup_logging(level: int = logging.INFO) -> None:
    """Configure root logging once; later calls only adjust the level."""
    global _logging_configured
    if not _logging_configured:
        logging.basicConfig(level=level, format=_DEFAULT_FORMAT)
        _logging_configured = True
    else:
        logging.getLogger().setLevel(level)


def get_logger(name: str) -> logging.Logger:
    """Return a logger for ``name``."""
    return logging.getLogger(name)


# Kept for backward compatibility; prefer get_logger(__name__) in new code.
log = get_logger(__name__)
