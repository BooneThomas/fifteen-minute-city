"""Extra pipeline tests: _resolve_cities, _build_fixture_graph, _run_fixture."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import patch

import pytest

from fifteen.config import load_config


def test_pipeline_resolve_cities_all() -> None:
    from fifteen.pipeline import _resolve_cities

    config = load_config()
    cities = _resolve_cities("all", config)
    assert len(cities) == len(config.cities)


def test_pipeline_resolve_cities_specific() -> None:
    from fifteen.pipeline import _resolve_cities

    config = load_config()
    key = list(config.cities.keys())[0]
    cities = _resolve_cities(key, config)
    assert len(cities) == 1
    assert cities[0].key == key


def test_pipeline_resolve_cities_unknown() -> None:
    from fifteen.pipeline import _resolve_cities

    config = load_config()
    with pytest.raises(SystemExit):
        _resolve_cities("nonexistent_xyz", config)


def test_build_fixture_graph() -> None:
    from fifteen.pipeline import _build_fixture_graph

    graph = _build_fixture_graph()
    assert graph.number_of_nodes() > 0
    assert graph.number_of_edges() > 0
    # Should be undirected
    assert not graph.is_directed()
    # Nodes should have lat/lon
    for _, data in graph.nodes(data=True):
        assert "lat" in data or "y" in data


class TestRunFixture:
    def test_run_fixture_produces_geojson(self, tmp_path: Path) -> None:
        """_run_fixture builds fixture graph, runs Dijkstra, and exports GeoJSON."""
        from fifteen.pipeline import _run_fixture

        config = load_config()
        with patch("fifteen.pipeline.RESULTS_DIR", tmp_path):
            result = _run_fixture(config)

        assert result == 0
        for city_key in config.cities:
            path = tmp_path / f"{city_key}_hex.geojson"
            assert path.exists(), f"Missing {path.name}"
            import json

            data = json.loads(path.read_text())
            assert data["type"] == "FeatureCollection"
            assert data["fixture"] is True
            assert len(data["features"]) > 0
            props = data["features"][0]["properties"]
            assert "score" in props
            assert "h3" in props

    def test_cmd_run_fixture_path(self, tmp_path: Path) -> None:
        """cmd_run with fixture=True delegates to _run_fixture."""
        from fifteen.pipeline import cmd_run

        with patch("fifteen.pipeline.RESULTS_DIR", tmp_path):
            result = cmd_run(city="gent", offline=False, fixture=True)

        assert result == 0
