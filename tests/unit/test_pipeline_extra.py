"""Extra pipeline tests: _resolve_cities, _build_fixture_graph."""

from __future__ import annotations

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
