"""Tests for configuration loading and validation."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
import yaml

from fifteen.config import load_config

if TYPE_CHECKING:
    from pathlib import Path


def test_load_config_succeeds(app_config):  # type: ignore[no-untyped-def]
    """The real config files load without errors."""
    assert len(app_config.cities) >= 2
    assert "gent" in app_config.cities
    assert "eindhoven" in app_config.cities
    assert "leuven" in app_config.cities


def test_config_cities_have_required_fields(app_config):  # type: ignore[no-untyped-def]
    for city in app_config.cities.values():
        assert city.name
        assert city.osm_query
        assert city.country in ("BE", "NL")
        assert city.crs == "EPSG:32631"
        assert city.buffer_m > 0


def test_config_has_seven_categories(app_config):  # type: ignore[no-untyped-def]
    assert len(app_config.categories) == 7
    expected = {
        "groceries",
        "healthcare",
        "education",
        "green_space",
        "public_transport",
        "culture",
        "sport",
    }
    assert set(app_config.categories.keys()) == expected


def test_config_categories_have_tags(app_config):  # type: ignore[no-untyped-def]
    for cat in app_config.categories.values():
        assert cat.tags, f"Category {cat.key} has no tags"
        for tf in cat.tags:
            assert tf.key
            assert tf.values


def test_config_parameters(app_config):  # type: ignore[no-untyped-def]
    p = app_config.parameters
    assert p.walking_speed_kmh == 4.8
    assert p.time_threshold_min == 15
    assert p.buffer_m == 1500
    assert p.h3_resolution == 9
    assert p.network_type == "walk"
    assert p.cutoff_m == 2000


def test_config_sensitivity_grid(app_config):  # type: ignore[no-untyped-def]
    s = app_config.parameters.sensitivity
    assert s.speeds_kmh == [4.0, 4.8, 5.0]
    assert s.thresholds_min == [10, 15, 20]
    assert s.buffers_m == [0, 1500]


def test_config_category_order(app_config):  # type: ignore[no-untyped-def]
    assert app_config.category_order == [
        "groceries",
        "healthcare",
        "education",
        "green_space",
        "public_transport",
        "culture",
        "sport",
    ]


def test_load_config_missing_file(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path)


def test_load_config_missing_cities_key(tmp_path: Path) -> None:
    (tmp_path / "cities.yaml").write_text(yaml.dump({"not_cities": {}}))
    (tmp_path / "categories.yaml").write_text(yaml.dump({"categories": {}}))
    (tmp_path / "parameters.yaml").write_text(
        yaml.dump(
            {
                "walking_speed_kmh": 4.8,
                "time_threshold_min": 15,
                "buffer_m": 1500,
                "h3_resolution": 9,
                "network_type": "walk",
                "cutoff_m": 2000,
                "sensitivity": {"speeds_kmh": [4.8], "thresholds_min": [15], "buffers_m": [1500]},
                "geometry": {
                    "large_polygon_ha": 1,
                    "boundary_sample_m": 50,
                    "snap_flag_m": 200,
                    "dedupe_m": 30,
                },
                "overpass_endpoints": ["https://overpass-api.de/api"],
            }
        )
    )
    with pytest.raises(ValueError, match="cities"):
        load_config(tmp_path)
