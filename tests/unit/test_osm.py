"""Tests for OSM data processing: tag matching, geometry rules, deduplication."""

from __future__ import annotations

import geopandas as gpd
import numpy as np
from shapely.geometry import Point, Polygon

from fifteen.config import CategoryConfig, GeometryConfig, TagFilter
from fifteen.osm import _build_tag_query, dedupe_destinations, process_destinations

GEOM_CONFIG = GeometryConfig(
    large_polygon_ha=1.0,
    boundary_sample_m=50.0,
    snap_flag_m=200.0,
    dedupe_m=30.0,
)


def test_build_tag_query_single_key() -> None:
    cat = CategoryConfig(
        key="groceries",
        name="Groceries",
        tags=[TagFilter(key="shop", values=["supermarket", "convenience"])],
    )
    result = _build_tag_query(cat)
    assert result == {"shop": ["supermarket", "convenience"]}


def test_build_tag_query_multiple_keys() -> None:
    cat = CategoryConfig(
        key="healthcare",
        name="Healthcare",
        tags=[
            TagFilter(key="amenity", values=["doctors", "clinic"]),
            TagFilter(key="healthcare", values=["doctor", "clinic"]),
        ],
    )
    result = _build_tag_query(cat)
    assert result == {
        "amenity": ["doctors", "clinic"],
        "healthcare": ["doctor", "clinic"],
    }


def test_build_tag_query_merges_same_key() -> None:
    """When two filters use the same key, values are merged."""
    cat = CategoryConfig(
        key="pt",
        name="PT",
        tags=[
            TagFilter(key="railway", values=["station"]),
            TagFilter(key="railway", values=["halt"]),
        ],
    )
    result = _build_tag_query(cat)
    assert result == {"railway": ["station", "halt"]}


def test_process_destinations_point() -> None:
    """Points stay points."""
    gdf = gpd.GeoDataFrame(
        {"name": ["A"]},
        geometry=[Point(3.7, 51.0)],
        crs="EPSG:4326",
    )
    result = process_destinations(gdf, "groceries", GEOM_CONFIG)
    assert len(result) == 1
    assert result.iloc[0]["source_type"] == "point"


def test_process_destinations_small_polygon_becomes_centroid() -> None:
    """A polygon smaller than 1 ha becomes its centroid.

    A 0.5 ha square at 51°N:
    At 51°N, 1° lon ≈ 70 km, 1° lat ≈ 111 km.
    0.5 ha = 5000 m². Side ≈ 70.7 m.
    In degrees: ~0.001° lon, ~0.0006° lat.
    """
    # ~50m x 100m ≈ 0.5 ha at 51°N
    cx, cy = 3.72, 51.05
    dx, dy = 0.0007, 0.00045
    poly = Polygon(
        [
            (cx - dx, cy - dy),
            (cx + dx, cy - dy),
            (cx + dx, cy + dy),
            (cx - dx, cy + dy),
        ]
    )
    gdf = gpd.GeoDataFrame(geometry=[poly], crs="EPSG:4326")
    result = process_destinations(gdf, "green_space", GEOM_CONFIG)
    assert len(result) == 1
    assert result.iloc[0]["source_type"] == "centroid"


def test_process_destinations_large_polygon_gets_boundary_samples() -> None:
    """A polygon >= 1 ha gets boundary samples.

    A 4 ha square at 51°N:
    4 ha = 40000 m². Side = 200 m. Perimeter = 800 m.
    At 50 m sampling interval → 16 samples.
    """
    cx, cy = 3.72, 51.05
    # ~200m x 200m ≈ 4 ha at 51°N
    dx = 200 / (111320 * np.cos(np.radians(cy))) / 2
    dy = 200 / 110540 / 2
    poly = Polygon(
        [
            (cx - dx, cy - dy),
            (cx + dx, cy - dy),
            (cx + dx, cy + dy),
            (cx - dx, cy + dy),
        ]
    )
    gdf = gpd.GeoDataFrame(geometry=[poly], crs="EPSG:4326")
    result = process_destinations(gdf, "green_space", GEOM_CONFIG)
    # Perimeter ≈ 800 m, sample every 50 m → ~16 samples
    assert len(result) >= 12  # allow some tolerance from coordinate approximation
    assert len(result) <= 20
    assert all(r["source_type"] == "boundary_sample" for _, r in result.iterrows())


def test_process_destinations_empty() -> None:
    gdf = gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")
    result = process_destinations(gdf, "groceries", GEOM_CONFIG)
    assert len(result) == 0


def test_dedupe_destinations() -> None:
    """Points within 30 m of each other are deduplicated."""
    gdf = gpd.GeoDataFrame(
        {"category": ["pt", "pt", "pt"]},
        geometry=[
            Point(3.72, 51.05),
            Point(3.72001, 51.05),  # ~7 m away at 51°N
            Point(3.725, 51.05),  # ~350 m away
        ],
        crs="EPSG:4326",
    )
    result = dedupe_destinations(gdf, dedupe_m=30.0, crs="EPSG:32631")
    assert len(result) == 2
