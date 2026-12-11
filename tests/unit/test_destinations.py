"""Tests for destination snapping and source node extraction."""

from __future__ import annotations

import geopandas as gpd
import networkx as nx
from shapely.geometry import Point

from fifteen.config import CityConfig, GeometryConfig
from fifteen.destinations import get_source_nodes, snap_to_network

CITY = CityConfig(
    key="test",
    name="Test City",
    osm_query="Test, Country",
    country="XX",
    crs="EPSG:32631",
    buffer_m=1500,
)

GEOM_CONFIG = GeometryConfig(
    large_polygon_ha=1.0,
    boundary_sample_m=50.0,
    snap_flag_m=200.0,
    dedupe_m=30.0,
)


def _make_graph() -> nx.Graph:
    """Graph with projected coords (EPSG:32631-like)."""
    g = nx.Graph()
    g.add_node(1, x=569000.0, y=5655000.0)
    g.add_node(2, x=569100.0, y=5655000.0)
    g.add_node(3, x=569200.0, y=5655000.0)
    g.add_edge(1, 2, length=100.0)
    g.add_edge(2, 3, length=100.0)
    return g


def test_snap_to_network_basic() -> None:
    graph = _make_graph()
    # Points near node 1 and node 3 (WGS84 coords near Ghent)
    dests = gpd.GeoDataFrame(
        {"category": ["groceries", "groceries"]},
        geometry=[Point(3.72, 51.05), Point(3.723, 51.05)],
        crs="EPSG:4326",
    )
    result, stats = snap_to_network(dests, graph, CITY, GEOM_CONFIG, "groceries")
    assert "nearest_node" in result.columns
    assert "snap_distance_m" in result.columns
    assert stats["count"] == 2
    assert stats["median_snap_m"] >= 0
    assert stats["p95_snap_m"] >= 0


def test_snap_to_network_empty() -> None:
    graph = _make_graph()
    dests = gpd.GeoDataFrame(
        {"category": []},
        geometry=[],
        crs="EPSG:4326",
    )
    result, stats = snap_to_network(dests, graph, CITY, GEOM_CONFIG, "groceries")
    assert len(result) == 0
    assert stats["count"] == 0


def test_snap_flags_above_threshold() -> None:
    graph = _make_graph()
    # Point far from any node
    dests = gpd.GeoDataFrame(
        {"category": ["groceries"]},
        geometry=[Point(4.0, 52.0)],
        crs="EPSG:4326",
    )
    result, stats = snap_to_network(dests, graph, CITY, GEOM_CONFIG, "groceries")
    assert stats["above_flag_m"] >= 1


def test_get_source_nodes_basic() -> None:

    df = gpd.GeoDataFrame(
        {"nearest_node": [1, 2, 1, 3]},
        geometry=[Point(0, 0)] * 4,
    )
    nodes = get_source_nodes(df)
    assert nodes == {1, 2, 3}


def test_get_source_nodes_empty() -> None:
    df = gpd.GeoDataFrame({"nearest_node": []}, geometry=[])
    assert get_source_nodes(df) == set()
