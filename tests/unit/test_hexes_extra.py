"""Extra hexes tests: filter_boundary, add_residential_weight with building counts."""

from __future__ import annotations

import geopandas as gpd
import h3
import pandas as pd
from shapely.geometry import box

from fifteen.hexes import add_residential_weight, filter_boundary


def test_filter_boundary_keeps_inside() -> None:
    # Boundary around central Ghent
    boundary = gpd.GeoDataFrame(
        geometry=[box(3.70, 51.04, 3.75, 51.06)],
        crs="EPSG:4326",
    )
    # Hex inside the box
    cell_inside = h3.latlng_to_cell(51.05, 3.72, 9)
    # Hex outside
    cell_outside = h3.latlng_to_cell(52.0, 5.0, 9)
    df = pd.DataFrame({"h3": [cell_inside, cell_outside], "score": [5, 3]})

    result, excluded = filter_boundary(df, boundary)
    assert excluded == 1
    assert len(result) == 1
    assert result.iloc[0]["h3"] == cell_inside


def test_filter_boundary_all_inside() -> None:
    boundary = gpd.GeoDataFrame(
        geometry=[box(3.70, 51.04, 3.75, 51.06)],
        crs="EPSG:4326",
    )
    cell = h3.latlng_to_cell(51.05, 3.72, 9)
    df = pd.DataFrame({"h3": [cell], "score": [5]})
    result, excluded = filter_boundary(df, boundary)
    assert excluded == 0
    assert len(result) == 1


def test_add_residential_weight_with_building_counts() -> None:
    cell_a = "891f1d48177ffff"
    cell_b = "891f1d48173ffff"
    df = pd.DataFrame({"h3": [cell_a, cell_b], "score": [5, 3]})

    building_counts = {cell_a: 10, cell_b: 30}
    result = add_residential_weight(df, building_counts)
    assert result.iloc[0]["weight_residential"] == 0.25  # 10/40
    assert result.iloc[1]["weight_residential"] == 0.75  # 30/40
    assert result["weight_area"].iloc[0] == 1.0


def test_add_residential_weight_no_counts() -> None:
    df = pd.DataFrame({"h3": ["abc", "def"], "score": [1, 2]})
    result = add_residential_weight(df, None)
    assert abs(result["weight_residential"].iloc[0] - 0.5) < 1e-9


def test_add_residential_weight_zero_counts() -> None:
    df = pd.DataFrame({"h3": ["abc", "def"], "score": [1, 2]})
    result = add_residential_weight(df, {"abc": 0, "def": 0})
    assert abs(result["weight_residential"].iloc[0] - 0.5) < 1e-9


def test_add_residential_weight_empty_df() -> None:
    df = pd.DataFrame({"h3": [], "score": []})
    result = add_residential_weight(df, None)
    assert len(result) == 0
