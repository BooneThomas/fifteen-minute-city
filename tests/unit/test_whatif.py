"""Tests for the what-if analysis module."""

from __future__ import annotations

from fifteen.whatif import what_if_fixture


def test_whatif_fixture_runs() -> None:
    """What-if on fixture returns expected structure."""
    result = what_if_fixture()
    assert "total_hexagons" in result
    assert "improved_hexagons" in result
    assert result["total_hexagons"] > 0
    assert result["category"] == "education"


def test_whatif_fixture_nearest_node() -> None:
    """What-if identifies a nearest node."""
    result = what_if_fixture()
    assert "nearest_node" in result
    assert result["nearest_node"] is not None
