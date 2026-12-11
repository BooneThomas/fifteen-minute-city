"""Tests for the logging utilities."""

from __future__ import annotations

import logging

from fifteen.logs import kv, setup, timed


def test_kv_format() -> None:
    result = kv(action="test", count=5)
    assert result == "action=test count=5"


def test_kv_empty() -> None:
    assert kv() == ""


def test_setup_returns_logger() -> None:
    logger = setup()
    assert logger.name == "fifteen"
    assert logger.level == logging.INFO


def test_setup_idempotent() -> None:
    l1 = setup()
    n_handlers = len(l1.handlers)
    l2 = setup()
    assert len(l2.handlers) == n_handlers


def test_timed_context_manager(caplog: object) -> None:
    with timed("test_step"):
        _ = 1 + 1
    # Just verify it doesn't raise — the step logs are written
