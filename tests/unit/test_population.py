"""Tests for the population weighting module."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock, patch

import pandas as pd

from fifteen.population import (
    _rd_to_wgs84,
    _wfs_get_features,
    add_population_weight,
    assign_population_to_h3,
    cmd_download_population,
    download_cbs_population,
    load_population_grid,
    population_weighted_mean,
    population_weighted_share,
)


class TestRdToWgs84:
    def test_amersfoort_origin(self) -> None:
        lat, lon = _rd_to_wgs84(155000, 463000)
        assert abs(lat - 52.1552) < 0.01
        assert abs(lon - 5.3872) < 0.01

    def test_eindhoven_approximate(self) -> None:
        lat, lon = _rd_to_wgs84(160000, 383000)
        assert 51.3 < lat < 51.6
        assert 5.3 < lon < 5.6


class TestAssignPopulationToH3:
    def test_single_cell(self) -> None:
        grid = [{"lat": 51.44, "lon": 5.47, "population": 100}]
        result = assign_population_to_h3(grid, resolution=9)
        assert len(result) == 1
        assert list(result.values())[0] == 100

    def test_two_cells_same_hex(self) -> None:
        grid = [
            {"lat": 51.44, "lon": 5.47, "population": 100},
            {"lat": 51.44, "lon": 5.47, "population": 50},
        ]
        result = assign_population_to_h3(grid, resolution=9)
        assert len(result) == 1
        assert list(result.values())[0] == 150

    def test_empty_grid(self) -> None:
        result = assign_population_to_h3([], resolution=9)
        assert result == {}

    def test_multiple_hexagons(self) -> None:
        grid = [
            {"lat": 51.44, "lon": 5.47, "population": 100},
            {"lat": 51.50, "lon": 5.50, "population": 200},
        ]
        result = assign_population_to_h3(grid, resolution=9)
        assert len(result) == 2
        total = sum(result.values())
        assert total == 300


class TestAddPopulationWeight:
    def test_with_population(self) -> None:
        hex_df = pd.DataFrame({"h3": ["abc", "def"], "score": [5, 7]})
        h3_pop = {"abc": 100, "def": 300}
        result = add_population_weight(hex_df, h3_pop)
        assert "weight_population" in result.columns
        assert "population" in result.columns
        assert result.loc[0, "population"] == 100
        assert result.loc[1, "population"] == 300
        assert abs(result["weight_population"].sum() - 1.0) < 1e-10

    def test_with_zero_population(self) -> None:
        hex_df = pd.DataFrame({"h3": ["abc", "def"], "score": [5, 7]})
        h3_pop: dict[str, int] = {}
        result = add_population_weight(hex_df, h3_pop)
        assert result.loc[0, "population"] == 0
        assert abs(result["weight_population"].sum() - 1.0) < 1e-10

    def test_empty_dataframe(self) -> None:
        hex_df = pd.DataFrame({"h3": [], "score": []})
        result = add_population_weight(hex_df, {})
        assert len(result) == 0


class TestPopulationWeightedMean:
    def test_basic(self) -> None:
        df = pd.DataFrame(
            {
                "score": [5, 7],
                "weight_population": [0.25, 0.75],
            }
        )
        result = population_weighted_mean(df, "score")
        expected = 5 * 0.25 + 7 * 0.75
        assert abs(result - expected) < 1e-10

    def test_no_weight_column(self) -> None:
        df = pd.DataFrame({"score": [5, 7]})
        result = population_weighted_mean(df, "score")
        assert math.isnan(result)

    def test_all_nan_weights(self) -> None:
        df = pd.DataFrame(
            {
                "score": [5, 7],
                "weight_population": [float("nan"), float("nan")],
            }
        )
        result = population_weighted_mean(df, "score")
        assert math.isnan(result)


class TestPopulationWeightedShare:
    def test_basic(self) -> None:
        df = pd.DataFrame(
            {
                "score": [7, 7, 5],
                "weight_population": [0.4, 0.3, 0.3],
            }
        )
        result = population_weighted_share(df, "score", 7)
        assert abs(result - 0.7) < 1e-10

    def test_no_weight_column(self) -> None:
        df = pd.DataFrame({"score": [7, 5]})
        result = population_weighted_share(df, "score", 7)
        assert math.isnan(result)

    def test_zero_weights(self) -> None:
        df = pd.DataFrame(
            {
                "score": [7, 5],
                "weight_population": [0.0, 0.0],
            }
        )
        result = population_weighted_share(df, "score", 7)
        assert math.isnan(result)


class TestLoadPopulationGrid:
    def test_load_existing(self, tmp_path: Path) -> None:
        data = [{"lat": 51.44, "lon": 5.47, "population": 100}]
        path = tmp_path / "pop.json"
        path.write_text(json.dumps(data))
        result = load_population_grid(path)
        assert len(result) == 1
        assert result[0]["population"] == 100

    def test_load_missing(self, tmp_path: Path) -> None:
        result = load_population_grid(tmp_path / "missing.json")
        assert result == []


class TestDownloadCbsPopulation:
    def test_unknown_city(self, tmp_path: Path) -> None:
        result = download_cbs_population("gent", tmp_path / "out.json")
        assert result == 0
        assert not (tmp_path / "out.json").exists()

    @patch("fifteen.population._wfs_get_features")
    def test_eindhoven(self, mock_wfs: MagicMock, tmp_path: Path) -> None:
        mock_wfs.return_value = [
            {
                "properties": {
                    "crs28992res100m": "E1600N3830",
                    "aantalInwoners": 42,
                },
            },
            {
                "properties": {
                    "crs28992res100m": "E1601N3831",
                    "aantalInwoners": -99997,
                },
            },
        ]
        out = tmp_path / "pop.json"
        result = download_cbs_population("eindhoven", out)
        assert result == 1
        assert out.exists()
        data: list[dict[str, Any]] = json.loads(out.read_text())
        assert len(data) == 1
        assert data[0]["population"] == 42

    @patch("fifteen.population._wfs_get_features")
    def test_bad_grid_id_skipped(self, mock_wfs: MagicMock, tmp_path: Path) -> None:
        mock_wfs.return_value = [
            {
                "properties": {
                    "crs28992res100m": "BADID",
                    "aantalInwoners": 10,
                },
            },
            {
                "properties": {
                    "crs28992res100m": "E1600N3830",
                    "aantalInwoners": 20,
                },
            },
        ]
        out = tmp_path / "pop.json"
        result = download_cbs_population("eindhoven", out)
        assert result == 1

    @patch("fifteen.population._wfs_get_features")
    def test_null_population_skipped(self, mock_wfs: MagicMock, tmp_path: Path) -> None:
        mock_wfs.return_value = [
            {
                "properties": {
                    "crs28992res100m": "E1600N3830",
                    "aantalInwoners": None,
                },
            },
        ]
        out = tmp_path / "pop.json"
        result = download_cbs_population("eindhoven", out)
        assert result == 0


class TestWfsGetFeatures:
    @patch("urllib.request.urlopen")
    def test_single_page(self, mock_urlopen: MagicMock) -> None:
        response_data = json.dumps(
            {"features": [{"properties": {"crs28992res100m": "E1600N3830", "aantalInwoners": 42}}]}
        ).encode()
        mock_resp = MagicMock()
        mock_resp.read.return_value = response_data
        mock_resp.__enter__ = MagicMock(return_value=mock_resp)
        mock_resp.__exit__ = MagicMock(return_value=False)
        mock_urlopen.return_value = mock_resp

        result = _wfs_get_features((155000, 378000, 167000, 390000), page_size=1000)
        assert len(result) == 1

    @patch("urllib.request.urlopen")
    def test_pagination(self, mock_urlopen: MagicMock) -> None:
        page1 = json.dumps({"features": [{"id": i} for i in range(10)]}).encode()
        page2 = json.dumps({"features": [{"id": i} for i in range(5)]}).encode()

        mock_resp1 = MagicMock()
        mock_resp1.read.return_value = page1
        mock_resp1.__enter__ = MagicMock(return_value=mock_resp1)
        mock_resp1.__exit__ = MagicMock(return_value=False)

        mock_resp2 = MagicMock()
        mock_resp2.read.return_value = page2
        mock_resp2.__enter__ = MagicMock(return_value=mock_resp2)
        mock_resp2.__exit__ = MagicMock(return_value=False)

        mock_urlopen.side_effect = [mock_resp1, mock_resp2]
        result = _wfs_get_features((155000, 378000, 167000, 390000), page_size=10)
        assert len(result) == 15


class TestCmdDownloadPopulation:
    @patch("fifteen.population.download_cbs_population")
    def test_single_city(self, mock_dl: MagicMock) -> None:
        mock_dl.return_value = 50
        result = cmd_download_population("eindhoven")
        assert result == 0
        mock_dl.assert_called_once()

    @patch("fifteen.population.download_cbs_population")
    def test_all_cities(self, mock_dl: MagicMock) -> None:
        mock_dl.return_value = 0
        result = cmd_download_population("all")
        assert result == 0
        assert mock_dl.call_count == 3

    @patch("fifteen.population.download_cbs_population")
    def test_unknown_city(self, mock_dl: MagicMock) -> None:
        result = cmd_download_population("amsterdam")
        assert result == 1
        mock_dl.assert_not_called()
