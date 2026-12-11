"""Extra tests for what-if edge cases and access.py uncovered paths."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import networkx as nx

from fifteen.access import nearest_distance_m
from fifteen.whatif import what_if, what_if_fixture


def _fixture_graph() -> nx.Graph:
    g = nx.Graph()
    g.add_node(1, x=0, y=0, lat=51.05, lon=3.72)
    g.add_node(2, x=80, y=0, lat=51.05, lon=3.7211)
    g.add_edge(1, 2, length=80)
    return g


class TestNearestDistanceEdge:
    def test_sources_not_in_graph(self) -> None:
        g = _fixture_graph()
        result = nearest_distance_m(g, {999, 998}, cutoff_m=2000.0)
        assert all(v == float("inf") for v in result.values())


class TestWhatIfEdgeCases:
    def test_empty_features(self, tmp_path: Path) -> None:
        geojson = {"type": "FeatureCollection", "features": []}
        path = tmp_path / "test.geojson"
        path.write_text(json.dumps(geojson))
        g = _fixture_graph()
        result = what_if(path, g, "education", 51.05, 3.72, 4.8, 15.0)
        assert result["improved_hexagons"] == 0
        assert result["total_hexagons"] == 0

    def test_no_nearest_node(self, tmp_path: Path) -> None:
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [0, 0],
                                [1, 0],
                                [1, 1],
                                [0, 1],
                                [0, 0],
                            ]
                        ],
                    },
                    "properties": {"h3": "abc", "score": 7, "min_education": 5.0},
                }
            ],
        }
        path = tmp_path / "test.geojson"
        path.write_text(json.dumps(geojson))
        g = _fixture_graph()
        with patch("fifteen.whatif.find_nearest_node", return_value=None):
            result = what_if(path, g, "education", 51.05, 3.72, 4.8, 15.0)
        assert result["improved_hexagons"] == 0

    def test_missing_geojson_file(self) -> None:
        with patch("fifteen.whatif.RESULTS_DIR", Path("/nonexistent")):
            result = what_if_fixture()
        assert "error" in result

    def test_hexagon_improvement(self, tmp_path: Path) -> None:
        """A hexagon with null min_education gains access from the new destination."""
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [3.72, 51.05],
                                [3.721, 51.05],
                                [3.721, 51.051],
                                [3.72, 51.051],
                                [3.72, 51.05],
                            ]
                        ],
                    },
                    "properties": {
                        "h3": "abc123",
                        "score": 6,
                        "min_education": None,
                    },
                }
            ],
        }
        path = tmp_path / "test.geojson"
        path.write_text(json.dumps(geojson))
        g = _fixture_graph()
        with patch("fifteen.hexes.assign_h3", return_value={1: "abc123", 2: "abc123"}):
            result = what_if(path, g, "education", 51.05, 3.72, 4.8, 15.0)
        assert result["improved_hexagons"] == 1
        assert result["new_category_access"] == 1
        assert result["old_category_access"] == 0
