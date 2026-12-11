"""Tests for the what-if analysis module."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

from fifteen.whatif import cmd_whatif, what_if_fixture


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


def test_cmd_whatif_missing_network(tmp_path: Path) -> None:
    """cmd_whatif returns error when network file is missing."""
    with patch("fifteen.whatif.PROJECT_ROOT", tmp_path):
        result = cmd_whatif("gent", "culture", 51.05, 3.72)
    assert "error" in result


def test_cmd_whatif_missing_results(tmp_path: Path) -> None:
    """cmd_whatif returns error when results file is missing."""
    import networkx as nx
    import osmnx as ox

    data_dir = tmp_path / "data"
    data_dir.mkdir()
    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=3.72, y=51.05)
    ox.save_graphml(g, data_dir / "gent_network.graphml")
    results_dir = tmp_path / "results"
    results_dir.mkdir()
    with (
        patch("fifteen.whatif.PROJECT_ROOT", tmp_path),
        patch("fifteen.whatif.RESULTS_DIR", results_dir),
    ):
        result = cmd_whatif("gent", "culture", 51.05, 3.72)
    assert "error" in result


def test_cmd_whatif_unknown_city() -> None:
    """cmd_whatif returns error for unknown city."""
    result = cmd_whatif("atlantis", "culture", 51.05, 3.72)
    assert "error" in result
