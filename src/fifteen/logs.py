"""Structured key=value logging."""

import logging
import sys
import time
from collections.abc import Generator
from contextlib import contextmanager


def setup(level: int = logging.INFO) -> logging.Logger:
    """Configure and return the package logger with key=value format."""
    logger = logging.getLogger("fifteen")
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setFormatter(logging.Formatter("%(message)s"))
        logger.addHandler(handler)
    logger.setLevel(level)
    return logger


def kv(**kwargs: object) -> str:
    """Format keyword arguments as key=value pairs."""
    return " ".join(f"{k}={v}" for k, v in kwargs.items())


@contextmanager
def timed(step: str) -> Generator[None, None, None]:
    """Log the duration of a step."""
    logger = logging.getLogger("fifteen")
    logger.info("step=start %s", step)
    t0 = time.monotonic()
    yield
    elapsed = time.monotonic() - t0
    logger.info("step=done %s elapsed_s=%.1f", step, elapsed)
