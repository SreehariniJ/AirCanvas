"""Structured logging for Air Canvas Pro."""

import logging
import sys

_LOG_FORMAT = "%(asctime)s | %(name)-20s | %(levelname)-7s | %(message)s"
_DATE_FORMAT = "%H:%M:%S"
_initialized = False


def _init_root() -> None:
    global _initialized
    if _initialized:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT))
    root = logging.getLogger("aircanvas")
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    root.propagate = False
    _initialized = True


def get_logger(name: str) -> logging.Logger:
    """Return a namespaced logger under the aircanvas hierarchy."""
    _init_root()
    return logging.getLogger(f"aircanvas.{name}")
