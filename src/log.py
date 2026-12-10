from __future__ import annotations

import logging

__all__ = ["get_logger", "log", "setup_logging"]

_DEFAULT_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"

_logging_configured = False


def setup_logging(level: int = logging.INFO) -> None:
    global _logging_configured
    if not _logging_configured:
        logging.basicConfig(level=level, format=_DEFAULT_FORMAT)
        _logging_configured = True
    else:
        logging.getLogger().setLevel(level)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


log = get_logger(__name__)
