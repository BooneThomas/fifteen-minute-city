"""Extra OSM tests: _try_endpoints, save_snapshot, _configure_osmnx, _resolve_cities."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

from fifteen.config import AppConfig, load_config
from fifteen.osm import _configure_osmnx, _sha256, _try_endpoints, save_snapshot


@pytest.fixture
def config() -> AppConfig:
    return load_config()


class TestConfigureOsmnx:
    def test_sets_endpoint(self) -> None:
        import osmnx as ox

        _configure_osmnx("https://overpass-api.de/api")
        assert ox.settings.overpass_url == "https://overpass-api.de/api"

    def test_sets_cache(self) -> None:
        import osmnx as ox

        _configure_osmnx("https://example.com/api")
        assert "cache" in ox.settings.cache_folder


class TestSha256:
    def test_known_hash(self, tmp_path: Path) -> None:
        f = tmp_path / "test.txt"
        f.write_text("hello")
        h = _sha256(f)
        assert len(h) == 64
        assert h == "2cf24dba5fb0a30e26e83b2ac5b9e29e1b161e5c1fa7425e73043362938b9824"


class TestTryEndpoints:
    def test_success_first_try(self, config: AppConfig) -> None:
        func = MagicMock(return_value="ok")
        result = _try_endpoints(config, func, "arg1")
        assert result == "ok"
        func.assert_called_once_with("arg1")

    def test_retries_on_failure(self, config: AppConfig) -> None:
        func = MagicMock(side_effect=[Exception("fail"), "ok"])
        result = _try_endpoints(config, func, "arg1")
        assert result == "ok"
        assert func.call_count == 2

    @patch("fifteen.osm.time.sleep")
    def test_all_endpoints_fail_raises(self, mock_sleep: MagicMock, config: AppConfig) -> None:
        func = MagicMock(side_effect=Exception("always fails"))
        with pytest.raises(RuntimeError, match="All Overpass endpoints failed"):
            _try_endpoints(config, func)
        n_endpoints = len(config.parameters.overpass_endpoints)
        assert func.call_count == n_endpoints * 3


class TestSaveSnapshot:
    def test_snapshot_structure(self, tmp_path: Path) -> None:
        boundary = tmp_path / "boundary.gpkg"
        boundary.write_bytes(b"fake boundary data")
        network = tmp_path / "network.graphml"
        network.write_bytes(b"fake network data")
        dest = tmp_path / "dest_groceries.gpkg"
        dest.write_bytes(b"fake dest data")

        with patch("fifteen.osm.PROJECT_ROOT", tmp_path):
            snap = save_snapshot(
                "test",
                boundary,
                network,
                {"groceries": dest},
                "https://overpass-api.de/api",
                100,
                200,
                {"groceries": 50},
            )

        assert snap["city"] == "test"
        assert snap["node_count"] == 100
        assert snap["edge_count"] == 200
        assert "boundary" in snap["files"]
        assert "network" in snap["files"]
        assert "destinations_groceries" in snap["files"]
        assert len(snap["files"]["boundary"]["sha256"]) == 64


class TestResolveCities:
    def test_all_returns_all(self, config: AppConfig) -> None:
        from fifteen.osm import _resolve_cities

        cities = _resolve_cities("all", config)
        assert len(cities) == len(config.cities)

    def test_specific_city(self, config: AppConfig) -> None:
        from fifteen.osm import _resolve_cities

        key = list(config.cities.keys())[0]
        cities = _resolve_cities(key, config)
        assert len(cities) == 1
        assert cities[0].key == key

    def test_unknown_city_exits(self, config: AppConfig) -> None:
        from fifteen.osm import _resolve_cities

        with pytest.raises(SystemExit):
            _resolve_cities("nonexistent_city_xyz", config)
