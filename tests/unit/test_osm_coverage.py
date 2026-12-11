"""Tests targeting uncovered lines in osm.py: LineString, empty geom, download mocks."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import geopandas as gpd
from shapely.geometry import LineString, Point

from fifteen.config import GeometryConfig
from fifteen.osm import process_destinations

GEOM_CONFIG = GeometryConfig(
    large_polygon_ha=1.0,
    boundary_sample_m=50.0,
    snap_flag_m=200.0,
    dedupe_m=30.0,
)


def test_process_destinations_linestring() -> None:
    """LineStrings become centroids."""
    line = LineString([(3.72, 51.05), (3.73, 51.06)])
    gdf = gpd.GeoDataFrame(geometry=[line], crs="EPSG:4326")
    result = process_destinations(gdf, "sport", GEOM_CONFIG)
    assert len(result) == 1
    assert result.iloc[0]["source_type"] == "line_centroid"


def test_process_destinations_empty_geometry_skipped() -> None:
    """Rows with empty geometry are skipped."""
    from shapely.geometry import Polygon as ShapelyPolygon

    empty_poly = ShapelyPolygon()
    gdf = gpd.GeoDataFrame(
        {"name": ["A", "B"]},
        geometry=[Point(3.72, 51.05), empty_poly],
        crs="EPSG:4326",
    )
    result = process_destinations(gdf, "groceries", GEOM_CONFIG)
    assert len(result) == 1


@patch("fifteen.osm._try_endpoints")
def test_download_boundary_calls_try_endpoints(mock_try: MagicMock) -> None:
    from fifteen.config import CityConfig, load_config
    from fifteen.osm import download_boundary

    mock_gdf = gpd.GeoDataFrame(geometry=[Point(3.72, 51.05)], crs="EPSG:4326")
    mock_try.return_value = mock_gdf

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test, Belgium",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    result = download_boundary(city, config)
    assert mock_try.called
    assert len(result) == 1


@patch("fifteen.osm._try_endpoints")
def test_download_network_calls_try_endpoints(mock_try: MagicMock) -> None:
    import networkx as nx

    from fifteen.config import CityConfig, load_config
    from fifteen.osm import download_network

    g = nx.Graph()
    g.add_node(1, x=0, y=0)
    mock_try.return_value = g

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test, Belgium",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )
    result = download_network(city, boundary, config)
    assert mock_try.called
    assert result.number_of_nodes() == 1


@patch("fifteen.osm._try_endpoints")
def test_download_destinations_success(mock_try: MagicMock) -> None:
    from fifteen.config import CityConfig, load_config
    from fifteen.osm import download_destinations

    mock_gdf = gpd.GeoDataFrame(geometry=[Point(3.72, 51.05)], crs="EPSG:4326")
    mock_try.return_value = mock_gdf

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test, Belgium",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )
    result = download_destinations(city, boundary, config)
    assert len(result) == len(config.category_order)
    for gdf in result.values():
        assert len(gdf) >= 1


@patch("fifteen.osm._try_endpoints")
def test_download_destinations_handles_failure(mock_try: MagicMock) -> None:
    """When a category fails, it still returns an empty GeoDataFrame for it."""
    from fifteen.config import CityConfig, load_config
    from fifteen.osm import download_destinations

    mock_try.side_effect = RuntimeError("All endpoints failed")

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test, Belgium",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )
    result = download_destinations(city, boundary, config)
    assert len(result) == len(config.category_order)
    for gdf in result.values():
        assert len(gdf) == 0


def test_cmd_inspect_missing_boundary(tmp_path: Path) -> None:
    """_inspect_city handles missing boundary file gracefully."""

    from fifteen.config import CityConfig, load_config
    from fifteen.osm import _inspect_city

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    with patch("fifteen.osm.DATA_DIR", tmp_path):
        _inspect_city(city, config)


def test_inspect_city_with_boundary_and_network(tmp_path: Path) -> None:
    """_inspect_city prints stats when boundary and network files exist."""
    import networkx as nx
    import osmnx as ox

    from fifteen.config import CityConfig, load_config
    from fifteen.osm import _inspect_city

    config = load_config()
    city = CityConfig(
        key="test",
        name="Test",
        osm_query="Test",
        country="BE",
        crs="EPSG:32631",
        buffer_m=1500,
    )
    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )
    boundary.to_file(tmp_path / "test_boundary.gpkg", driver="GPKG")

    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=3.72, y=51.05)
    g.add_node(2, x=3.73, y=51.06)
    g.add_edge(1, 2, length=500.0)
    ox.save_graphml(g, tmp_path / "test_network.graphml")

    dest = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05)],
        crs="EPSG:4326",
    )
    dest.to_file(tmp_path / "test_dest_groceries.gpkg", driver="GPKG")

    with patch("fifteen.osm.DATA_DIR", tmp_path):
        _inspect_city(city, config)


def test_cmd_inspect_dispatches() -> None:
    """cmd_inspect calls _inspect_city for each city."""
    from fifteen.osm import cmd_inspect

    with patch("fifteen.osm._inspect_city") as mock_inspect:
        cmd_inspect("gent")
    mock_inspect.assert_called_once()


def test_cmd_download_orchestration(tmp_path: Path) -> None:
    """cmd_download orchestrates boundary, network, destination downloads."""
    import networkx as nx

    from fifteen.osm import cmd_download

    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )

    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=3.72, y=51.05)
    g.add_node(2, x=3.73, y=51.06)
    g.add_edge(1, 2, length=500.0)

    dests = {
        "groceries": gpd.GeoDataFrame(geometry=[Point(3.72, 51.05)], crs="EPSG:4326"),
    }

    with (
        patch("fifteen.osm.download_boundary", return_value=boundary),
        patch("fifteen.osm.download_network", return_value=g),
        patch("fifteen.osm.download_destinations", return_value=dests),
        patch("fifteen.osm.DATA_DIR", tmp_path),
        patch("fifteen.osm.RESULTS_DIR", tmp_path / "results"),
        patch("fifteen.osm.PROJECT_ROOT", tmp_path.parent),
    ):
        result = cmd_download("gent")

    assert result == 0
    assert (tmp_path / "gent_boundary.gpkg").exists()
    assert (tmp_path / "gent_network.graphml").exists()
    assert (tmp_path / "snapshot.json").exists()
    assert (tmp_path / "results" / "snapshot.json").exists()


def test_cmd_download_strips_colon_columns(tmp_path: Path) -> None:
    """Destination GeoDataFrames with colon-containing columns are saved without them."""
    import networkx as nx

    from fifteen.osm import cmd_download

    boundary = gpd.GeoDataFrame(
        geometry=[Point(3.72, 51.05).buffer(0.01)],
        crs="EPSG:4326",
    )

    g = nx.MultiDiGraph(crs="EPSG:4326")
    g.add_node(1, x=3.72, y=51.05)
    g.add_node(2, x=3.73, y=51.06)
    g.add_edge(1, 2, length=500.0)

    dests = {
        "groceries": gpd.GeoDataFrame(
            {"name": ["Shop"], "ref:apb": ["123"]},
            geometry=[Point(3.72, 51.05)],
            crs="EPSG:4326",
        ),
    }

    with (
        patch("fifteen.osm.download_boundary", return_value=boundary),
        patch("fifteen.osm.download_network", return_value=g),
        patch("fifteen.osm.download_destinations", return_value=dests),
        patch("fifteen.osm.DATA_DIR", tmp_path),
        patch("fifteen.osm.RESULTS_DIR", tmp_path / "results"),
        patch("fifteen.osm.PROJECT_ROOT", tmp_path.parent),
    ):
        result = cmd_download("gent")

    assert result == 0
    saved = gpd.read_file(tmp_path / "gent_dest_groceries.gpkg")
    assert "ref:apb" not in saved.columns
    assert "name" in saved.columns


def test_dedupe_single_item() -> None:
    """Single-item GeoDataFrame returns unchanged."""
    from fifteen.osm import dedupe_destinations

    gdf = gpd.GeoDataFrame(
        {"category": ["pt"]},
        geometry=[Point(3.72, 51.05)],
        crs="EPSG:4326",
    )
    result = dedupe_destinations(gdf, dedupe_m=30.0, crs="EPSG:32631")
    assert len(result) == 1


def test_dedupe_removes_close_points() -> None:
    """Points within dedupe_m of each other are removed; skip already-removed."""
    from fifteen.osm import dedupe_destinations

    gdf = gpd.GeoDataFrame(
        {"category": ["pt"] * 4},
        geometry=[
            Point(3.72, 51.05),
            Point(3.72001, 51.05),
            Point(3.75, 51.08),
            Point(3.72002, 51.05),
        ],
        crs="EPSG:4326",
    )
    result = dedupe_destinations(gdf, dedupe_m=30.0, crs="EPSG:32631")
    assert len(result) == 2


def test_process_destinations_all_unsupported_geometry() -> None:
    """GeoDataFrame with only unsupported geometry types returns empty."""
    from shapely.geometry import MultiPoint

    mp = MultiPoint([(3.72, 51.05), (3.73, 51.06)])
    gdf = gpd.GeoDataFrame(geometry=[mp], crs="EPSG:4326")
    result = process_destinations(gdf, "sport", GEOM_CONFIG)
    assert len(result) == 0
