"""Load and validate YAML configuration files."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent.parent / "config"


@dataclass(frozen=True)
class CityConfig:
    key: str
    name: str
    osm_query: str
    country: str
    crs: str
    buffer_m: int


@dataclass(frozen=True)
class TagFilter:
    key: str
    values: list[str]


@dataclass(frozen=True)
class CategoryConfig:
    key: str
    name: str
    tags: list[TagFilter]


@dataclass(frozen=True)
class SensitivityConfig:
    speeds_kmh: list[float]
    thresholds_min: list[int]
    buffers_m: list[int]


@dataclass(frozen=True)
class GeometryConfig:
    large_polygon_ha: float
    boundary_sample_m: float
    snap_flag_m: float
    dedupe_m: float


@dataclass(frozen=True)
class Parameters:
    walking_speed_kmh: float
    time_threshold_min: int
    buffer_m: int
    h3_resolution: int
    network_type: str
    cutoff_m: int
    sensitivity: SensitivityConfig
    geometry: GeometryConfig
    overpass_endpoints: list[str]


@dataclass(frozen=True)
class AppConfig:
    cities: dict[str, CityConfig]
    categories: dict[str, CategoryConfig]
    parameters: Parameters
    # Ordered list of category keys for deterministic iteration
    category_order: list[str] = field(default_factory=list)


def _load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    with open(path) as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"Config file must be a YAML mapping: {path}")
    return data


def _validate_city(key: str, raw: dict[str, Any]) -> CityConfig:
    required = {"name", "osm_query", "country", "crs", "buffer_m"}
    missing = required - set(raw.keys())
    if missing:
        raise ValueError(f"City '{key}' missing keys: {sorted(missing)}")
    return CityConfig(
        key=key,
        name=str(raw["name"]),
        osm_query=str(raw["osm_query"]),
        country=str(raw["country"]),
        crs=str(raw["crs"]),
        buffer_m=int(raw["buffer_m"]),
    )


def _validate_category(key: str, raw: dict[str, Any]) -> CategoryConfig:
    if "name" not in raw:
        raise ValueError(f"Category '{key}' missing 'name'")
    if "tags" not in raw or not raw["tags"]:
        raise ValueError(f"Category '{key}' missing 'tags'")
    tags = []
    for t in raw["tags"]:
        if "key" not in t or "values" not in t:
            raise ValueError(f"Category '{key}' has a tag filter missing 'key' or 'values'")
        tags.append(TagFilter(key=str(t["key"]), values=[str(v) for v in t["values"]]))
    return CategoryConfig(key=key, name=str(raw["name"]), tags=tags)


def _validate_parameters(raw: dict[str, Any]) -> Parameters:
    required = {
        "walking_speed_kmh",
        "time_threshold_min",
        "buffer_m",
        "h3_resolution",
        "network_type",
        "cutoff_m",
        "sensitivity",
        "geometry",
        "overpass_endpoints",
    }
    missing = required - set(raw.keys())
    if missing:
        raise ValueError(f"Parameters missing keys: {sorted(missing)}")

    sens = raw["sensitivity"]
    geom = raw["geometry"]

    return Parameters(
        walking_speed_kmh=float(raw["walking_speed_kmh"]),
        time_threshold_min=int(raw["time_threshold_min"]),
        buffer_m=int(raw["buffer_m"]),
        h3_resolution=int(raw["h3_resolution"]),
        network_type=str(raw["network_type"]),
        cutoff_m=int(raw["cutoff_m"]),
        sensitivity=SensitivityConfig(
            speeds_kmh=[float(s) for s in sens["speeds_kmh"]],
            thresholds_min=[int(t) for t in sens["thresholds_min"]],
            buffers_m=[int(b) for b in sens["buffers_m"]],
        ),
        geometry=GeometryConfig(
            large_polygon_ha=float(geom["large_polygon_ha"]),
            boundary_sample_m=float(geom["boundary_sample_m"]),
            snap_flag_m=float(geom["snap_flag_m"]),
            dedupe_m=float(geom["dedupe_m"]),
        ),
        overpass_endpoints=[str(e) for e in raw["overpass_endpoints"]],
    )


def load_config(config_dir: Path | None = None) -> AppConfig:
    """Load and validate all configuration files."""
    d = config_dir or CONFIG_DIR

    cities_raw = _load_yaml(d / "cities.yaml")
    categories_raw = _load_yaml(d / "categories.yaml")
    parameters_raw = _load_yaml(d / "parameters.yaml")

    if "cities" not in cities_raw:
        raise ValueError("cities.yaml must have a 'cities' key")
    if "categories" not in categories_raw:
        raise ValueError("categories.yaml must have a 'categories' key")

    cities = {k: _validate_city(k, v) for k, v in cities_raw["cities"].items()}
    categories = {k: _validate_category(k, v) for k, v in categories_raw["categories"].items()}
    parameters = _validate_parameters(parameters_raw)

    # Stable ordering from YAML file order
    category_order = list(categories_raw["categories"].keys())

    return AppConfig(
        cities=cities,
        categories=categories,
        parameters=parameters,
        category_order=category_order,
    )
