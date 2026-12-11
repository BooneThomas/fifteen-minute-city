"""Tests for network preparation: projection, largest component, stats."""

from __future__ import annotations

import networkx as nx
import pytest

from fifteen.config import CityConfig


@pytest.fixture
def city() -> CityConfig:
    return CityConfig(
        key="test",
        name="Test City",
        osm_query="Test, Country",
        country="XX",
        crs="EPSG:32631",
        buffer_m=1500,
    )


@pytest.fixture
def simple_digraph() -> nx.MultiDiGraph:
    """A small MultiDiGraph that mimics osmnx output."""
    g = nx.MultiDiGraph(crs="EPSG:4326")
    nodes = {
        1: {"x": 3.72, "y": 51.05},
        2: {"x": 3.721, "y": 51.05},
        3: {"x": 3.722, "y": 51.05},
        # Disconnected node (will be dropped)
        4: {"x": 3.73, "y": 51.06},
    }
    for nid, attrs in nodes.items():
        g.add_node(nid, **attrs)
    g.add_edge(1, 2, 0, length=80.0)
    g.add_edge(2, 1, 0, length=80.0)
    g.add_edge(2, 3, 0, length=160.0)
    g.add_edge(3, 2, 0, length=160.0)
    return g


def test_prepare_network_keeps_largest_component(
    city: CityConfig,
    simple_digraph: nx.MultiDiGraph,
) -> None:
    from fifteen.network import prepare_network

    graph, stats = prepare_network(simple_digraph, city)
    assert stats["nodes_total"] == 4
    assert stats["nodes_largest_component"] == 3
    assert stats["nodes_dropped"] == 1
    assert stats["components_count"] == 2


def test_prepare_network_returns_undirected(
    city: CityConfig,
    simple_digraph: nx.MultiDiGraph,
) -> None:
    from fifteen.network import prepare_network

    graph, stats = prepare_network(simple_digraph, city)
    assert not graph.is_directed()
    assert stats["edges"] > 0


def test_prepare_network_fills_missing_length(city: CityConfig) -> None:
    from fifteen.network import prepare_network

    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=3.72, y=51.05)
    g.add_node(2, x=3.721, y=51.05)
    g.add_edge(1, 2, 0)  # no length attribute
    g.add_edge(2, 1, 0)

    graph, stats = prepare_network(g, city)
    lengths = [d.get("length", None) for _, _, d in graph.edges(data=True)]
    assert all(v is not None for v in lengths)


def test_prepare_network_total_length_km(
    city: CityConfig,
    simple_digraph: nx.MultiDiGraph,
) -> None:
    from fifteen.network import prepare_network

    graph, stats = prepare_network(simple_digraph, city)
    assert "total_length_km" in stats
    assert stats["total_length_km"] >= 0


def test_prepare_network_preserves_wgs84_coords(
    city: CityConfig,
    simple_digraph: nx.MultiDiGraph,
) -> None:
    """After projection, nodes retain lat/lon in WGS84 for H3 assignment."""
    from fifteen.network import prepare_network

    graph, _stats = prepare_network(simple_digraph, city)
    for node_id in graph.nodes():
        data = graph.nodes[node_id]
        assert "lat" in data, f"Node {node_id} missing 'lat'"
        assert "lon" in data, f"Node {node_id} missing 'lon'"
        # lat/lon should be WGS84 (not UTM metres)
        assert 40 < data["lat"] < 60, f"Node {node_id} lat looks like UTM: {data['lat']}"
        assert 0 < data["lon"] < 10, f"Node {node_id} lon looks like UTM: {data['lon']}"
