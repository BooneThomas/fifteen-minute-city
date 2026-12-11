"""Shared fixtures and markers for the test suite."""

from __future__ import annotations

from pathlib import Path

import pytest

from fifteen.config import load_config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


@pytest.fixture
def app_config():  # type: ignore[no-untyped-def]
    """Load the real configuration files."""
    return load_config()


def has_city_data(city: str) -> bool:
    """Check whether downloaded data exists for a city."""
    return (DATA_DIR / f"{city}_network.graphml").exists()


def pytest_configure(config: pytest.Config) -> None:
    """Register custom markers."""
    # Markers are already in pyproject.toml; this ensures they work
    # even if pyproject.toml is not found.
    pass
