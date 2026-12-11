"""Config validation error path tests."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from fifteen.config import load_config

if TYPE_CHECKING:
    from pathlib import Path


def _base_params() -> dict:
    return {
        "walking_speed_kmh": 4.8,
        "time_threshold_min": 15,
        "buffer_m": 1500,
        "h3_resolution": 9,
        "network_type": "walk",
        "cutoff_m": 2000,
        "sensitivity": {
            "speeds_kmh": [4.8],
            "thresholds_min": [15],
            "buffers_m": [1500],
        },
        "geometry": {
            "large_polygon_ha": 1,
            "boundary_sample_m": 50,
            "snap_flag_m": 200,
            "dedupe_m": 30,
        },
        "overpass_endpoints": ["https://overpass-api.de/api"],
    }


def _write_configs(
    tmp_path: Path,
    cities: dict | None = None,
    categories: dict | None = None,
    parameters: dict | None = None,
) -> None:
    if cities is None:
        cities = {
            "test": {
                "name": "Test",
                "osm_query": "Test",
                "country": "BE",
                "crs": "EPSG:32631",
                "buffer_m": 1500,
            }
        }
    if categories is None:
        categories = {
            "groceries": {
                "name": "Groceries",
                "tags": [{"key": "shop", "values": ["supermarket"]}],
            }
        }
    if parameters is None:
        parameters = _base_params()

    (tmp_path / "cities.yaml").write_text(yaml.dump({"cities": cities}))
    (tmp_path / "categories.yaml").write_text(yaml.dump({"categories": categories}))
    (tmp_path / "parameters.yaml").write_text(yaml.dump(parameters))


def test_city_missing_required_field(tmp_path: Path) -> None:
    _write_configs(
        tmp_path,
        cities={"test": {"name": "Test"}},
    )
    with pytest.raises(ValueError, match="missing keys"):
        load_config(tmp_path)


def test_category_missing_name(tmp_path: Path) -> None:
    _write_configs(
        tmp_path,
        categories={
            "groceries": {
                "tags": [{"key": "shop", "values": ["supermarket"]}],
            }
        },
    )
    with pytest.raises(ValueError, match="missing 'name'"):
        load_config(tmp_path)


def test_category_missing_tags(tmp_path: Path) -> None:
    _write_configs(
        tmp_path,
        categories={"groceries": {"name": "Groceries", "tags": []}},
    )
    with pytest.raises(ValueError, match="missing 'tags'"):
        load_config(tmp_path)


def test_category_tag_missing_key(tmp_path: Path) -> None:
    _write_configs(
        tmp_path,
        categories={
            "groceries": {
                "name": "Groceries",
                "tags": [{"values": ["supermarket"]}],
            }
        },
    )
    with pytest.raises(ValueError, match="missing 'key' or 'values'"):
        load_config(tmp_path)


def test_config_not_yaml_mapping(tmp_path: Path) -> None:
    (tmp_path / "cities.yaml").write_text("just a string")
    (tmp_path / "categories.yaml").write_text(yaml.dump({}))
    (tmp_path / "parameters.yaml").write_text(yaml.dump(_base_params()))
    with pytest.raises(ValueError, match="YAML mapping"):
        load_config(tmp_path)


def test_parameters_missing_keys(tmp_path: Path) -> None:
    incomplete_params = {"walking_speed_kmh": 4.8}
    _write_configs(tmp_path, parameters=incomplete_params)
    with pytest.raises(ValueError, match="Parameters missing keys"):
        load_config(tmp_path)


def test_categories_yaml_missing_top_key(tmp_path: Path) -> None:
    (tmp_path / "cities.yaml").write_text(
        yaml.dump(
            {
                "cities": {
                    "test": {
                        "name": "Test",
                        "osm_query": "Test",
                        "country": "BE",
                        "crs": "EPSG:32631",
                        "buffer_m": 1500,
                    }
                }
            }
        )
    )
    (tmp_path / "categories.yaml").write_text(yaml.dump({"groceries": {"name": "Groceries"}}))
    (tmp_path / "parameters.yaml").write_text(yaml.dump(_base_params()))
    with pytest.raises(ValueError, match="'categories' key"):
        load_config(tmp_path)
