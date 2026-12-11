"""Tests for pipeline.py: _save_distances, _export_city_geojson, cmd_analyse."""

from __future__ import annotations

import json
import math
from pathlib import Path
from unittest.mock import patch

import networkx as nx
import pandas as pd
import pytest

from fifteen.config import CityConfig, load_config
from fifteen.pipeline import (
    _build_fixture_graph,
    _export_city_geojson,
    _load_city_data,
    _save_distances,
)


def _make_fixture_graph() -> nx.Graph:
    return _build_fixture_graph()


class TestSaveDistances:
    def test_builds_dataframe(self) -> None:
        g = nx.Graph()
        g.add_node(1, x=0, y=0)
        g.add_node(2, x=100, y=0)
        g.add_edge(1, 2, length=100)

        city = CityConfig(
            key="test",
            name="Test",
            osm_query="Test",
            country="BE",
            crs="EPSG:32631",
            buffer_m=1500,
        )
        distances = {
            "groceries": {1: 0.0, 2: 100.0},
            "healthcare": {1: 200.0},
        }

        saved_df = None

        def capture_to_parquet(self: pd.DataFrame, path: Path, **kwargs: object) -> None:
            nonlocal saved_df
            saved_df = self

        with (
            patch("fifteen.pipeline.DATA_DIR", Path("/tmp/test_pipeline_cov")),
            patch.object(pd.DataFrame, "to_parquet", capture_to_parquet),
        ):
            _save_distances(city, distances, g)

        assert saved_df is not None
        assert len(saved_df) == 2
        assert "distance_m_groceries" in saved_df.columns
        assert "distance_m_healthcare" in saved_df.columns
        row2 = saved_df.loc[saved_df["node_id"] == 2.0]
        assert row2["distance_m_healthcare"].iloc[0] == math.inf


class TestExportCityGeojson:
    def test_writes_geojson(self, tmp_path: Path) -> None:
        config = load_config()
        city = CityConfig(
            key="test",
            name="Test",
            osm_query="Test",
            country="BE",
            crs="EPSG:32631",
            buffer_m=1500,
        )

        hex_df = pd.DataFrame(
            {
                "h3": ["891f1d48177ffff"],
                "score": [5],
                "n_nodes": [3],
                "weight_area": [0.5],
                "weight_residential": [0.3],
                "min_groceries": [5.2],
                "min_healthcare": [8.1],
                "min_education": [float("nan")],
                "min_green_space": [None],
                "min_public_transport": [3.0],
                "min_culture": [12.5],
                "min_sport": [7.0],
            }
        )

        with (
            patch("fifteen.pipeline.RESULTS_DIR", tmp_path),
            patch("fifteen.pipeline.DATA_DIR", tmp_path),
        ):
            _export_city_geojson(city, hex_df, config)

        path = tmp_path / "test_hex.geojson"
        assert path.exists()
        data = json.loads(path.read_text())
        assert data["type"] == "FeatureCollection"
        assert len(data["features"]) == 1
        props = data["features"][0]["properties"]
        assert props["score"] == 5
        assert props["min_groceries"] == 5.2
        assert props["min_education"] is None
        assert props["min_green_space"] is None

    def test_includes_snapshot_when_present(self, tmp_path: Path) -> None:
        config = load_config()
        city = CityConfig(
            key="test",
            name="Test",
            osm_query="Test",
            country="BE",
            crs="EPSG:32631",
            buffer_m=1500,
        )

        hex_df = pd.DataFrame(
            {
                "h3": ["891f1d48177ffff"],
                "score": [7],
                "n_nodes": [3],
                "weight_area": [0.5],
                "weight_residential": [0.3],
                "min_groceries": [5.2],
                "min_healthcare": [8.1],
                "min_education": [4.0],
                "min_green_space": [2.0],
                "min_public_transport": [3.0],
                "min_culture": [6.5],
                "min_sport": [7.0],
            }
        )

        snapshot = {"timestamp": "2026-12-11T03:00:00Z", "endpoint": "overpass-api.de"}
        (tmp_path / "snapshot.json").write_text(json.dumps(snapshot))

        with (
            patch("fifteen.pipeline.RESULTS_DIR", tmp_path),
            patch("fifteen.pipeline.DATA_DIR", tmp_path),
        ):
            _export_city_geojson(city, hex_df, config)

        data = json.loads((tmp_path / "test_hex.geojson").read_text())
        assert data["snapshot"] == snapshot


class TestExportFixtureGeojsonMissingColumn:
    def test_missing_category_column_becomes_none(self, tmp_path: Path) -> None:
        """When a category column is absent, the property is set to None."""
        import h3

        from fifteen.pipeline import _export_fixture_geojson

        config = load_config()

        hex_df = pd.DataFrame(
            {
                "h3": ["891f1d48177ffff"],
                "score": [5],
                "n_nodes": [3],
                "weight_area": [0.5],
                "weight_residential": [0.3],
                "min_groceries": [5.2],
                "min_healthcare": [8.1],
                "min_education": [4.0],
                "min_green_space": [2.0],
                "min_public_transport": [3.0],
                "min_culture": [6.5],
                # min_sport deliberately missing
            }
        )

        with patch("fifteen.pipeline.RESULTS_DIR", tmp_path):
            _export_fixture_geojson(hex_df, config, h3)

        data = json.loads((tmp_path / "gent_hex.geojson").read_text())
        props = data["features"][0]["properties"]
        assert props["min_sport"] is None
        assert props["min_groceries"] == 5.2


class TestBuildFixtureGraph:
    def test_structure(self) -> None:
        g = _build_fixture_graph()
        assert g.number_of_nodes() == 8
        assert g.number_of_edges() == 7
        # All nodes have lat/lon
        for _, data in g.nodes(data=True):
            assert "lat" in data
            assert "lon" in data
            assert "x" in data
            assert "y" in data
        # All edges have length
        for _, _, data in g.edges(data=True):
            assert "length" in data
            assert data["length"] > 0
        # Total length matches documentation (1040 m)
        total = sum(d["length"] for _, _, d in g.edges(data=True))
        assert total == 1040

    def test_connected(self) -> None:
        g = _build_fixture_graph()
        assert nx.is_connected(g)


class TestLoadCityDataMissing:
    def test_exits_when_data_missing(self, tmp_path: Path) -> None:
        config = load_config()
        city = CityConfig(
            key="test",
            name="Test",
            osm_query="Test",
            country="BE",
            crs="EPSG:32631",
            buffer_m=1500,
        )
        with patch("fifteen.pipeline.DATA_DIR", tmp_path), pytest.raises(SystemExit):
            _load_city_data(city, config)


class TestLoadCityDataSuccess:
    def test_loads_boundary_network_and_dests(self, tmp_path: Path) -> None:
        import geopandas as gpd
        import osmnx as ox
        from shapely.geometry import Point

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

        with patch("fifteen.pipeline.DATA_DIR", tmp_path):
            graph, bnd, dests = _load_city_data(city, config)

        assert graph.number_of_nodes() == 2
        assert len(bnd) == 1
        assert len(dests["groceries"]) == 1
        assert len(dests["healthcare"]) == 0


class TestRunCity:
    def test_run_city_with_mini_graph(self, tmp_path: Path) -> None:
        import geopandas as gpd
        from shapely.geometry import Point

        from fifteen.pipeline import run_city

        config = load_config()
        city = CityConfig(
            key="test",
            name="Test",
            osm_query="Test",
            country="BE",
            crs="EPSG:32631",
            buffer_m=1500,
        )

        g = nx.MultiDiGraph(crs="EPSG:4326")
        g.add_node(1, x=3.720, y=51.050)
        g.add_node(2, x=3.721, y=51.051)
        g.add_node(3, x=3.722, y=51.052)
        g.add_edge(1, 2, length=120.0)
        g.add_edge(2, 1, length=120.0)
        g.add_edge(2, 3, length=150.0)
        g.add_edge(3, 2, length=150.0)

        boundary = gpd.GeoDataFrame(
            geometry=[Point(3.721, 51.051).buffer(0.01)],
            crs="EPSG:4326",
        )

        raw_dests: dict[str, gpd.GeoDataFrame] = {}
        for cat_key in config.category_order:
            raw_dests[cat_key] = gpd.GeoDataFrame(
                geometry=[Point(3.720, 51.050)],
                crs="EPSG:4326",
            )

        with (
            patch("fifteen.pipeline.RESULTS_DIR", tmp_path),
            patch("fifteen.pipeline._save_distances"),
        ):
            hex_df = run_city(city, config, g, boundary, raw_dests)

        assert len(hex_df) > 0
        assert "score" in hex_df.columns


class TestCmdRunRealPath:
    def test_cmd_run_calls_pipeline_for_city(self, tmp_path: Path) -> None:
        from fifteen.pipeline import cmd_run

        mock_hex = pd.DataFrame({"h3": ["abc"], "score": [5]})
        with (
            patch("fifteen.pipeline._load_city_data") as mock_load,
            patch("fifteen.pipeline.run_city", return_value=mock_hex),
            patch("fifteen.pipeline._export_city_geojson"),
            patch("fifteen.pipeline.RESULTS_DIR", tmp_path),
        ):
            mock_load.return_value = (None, None, {})
            result = cmd_run(city="gent", offline=False, fixture=False)

        assert result == 0
        mock_load.assert_called_once()


class TestCmdAnalyse:
    def test_cmd_analyse_runs(self, tmp_path: Path, monkeypatch: object) -> None:
        import shutil

        import fifteen.analysis as analysis_mod
        import fifteen.pipeline as pipeline_mod

        results = tmp_path / "results"
        results.mkdir()

        src = Path(__file__).resolve().parent.parent.parent / "results"
        for f in src.glob("*.geojson"):
            shutil.copy(f, results / f.name)

        monkeypatch.setattr(pipeline_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]
        monkeypatch.setattr(analysis_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]

        from fifteen.pipeline import cmd_analyse

        result = cmd_analyse()
        assert result == 0
