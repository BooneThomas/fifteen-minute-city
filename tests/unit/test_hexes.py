"""Tests for hexagon aggregation, scoring, and weights."""

from __future__ import annotations

import math

import pandas as pd

from fifteen.access import metres_to_minutes
from fifteen.hexes import aggregate_distances, compute_scores


def test_metres_to_minutes_conversion() -> None:
    """1200 m at 4.8 km/h = exactly 15.0 minutes."""
    assert metres_to_minutes(1200.0, 4.8) == 15.0


def test_score_with_all_reachable() -> None:
    """A hexagon with all categories within threshold gets maximum score."""
    df = pd.DataFrame(
        [
            {
                "h3": "891f1d48177ffff",
                "n_nodes": 10,
                "median_m_groceries": 400.0,
                "median_m_healthcare": 800.0,
            }
        ]
    )
    # 400 m at 4.8 km/h = 5.0 min < 15; 800 m = 10.0 min < 15
    result = compute_scores(df, ["groceries", "healthcare"], speed_kmh=4.8, threshold_min=15)
    assert result.iloc[0]["score"] == 2


def test_score_with_inf() -> None:
    """A hexagon with an unreachable category gets a lower score."""
    df = pd.DataFrame(
        [
            {
                "h3": "891f1d48177ffff",
                "n_nodes": 5,
                "median_m_groceries": 400.0,
                "median_m_healthcare": math.inf,
            }
        ]
    )
    result = compute_scores(df, ["groceries", "healthcare"], speed_kmh=4.8, threshold_min=15)
    assert result.iloc[0]["score"] == 1
    assert result.iloc[0]["min_healthcare"] is None


def test_score_with_above_threshold() -> None:
    """A category beyond the threshold does not count."""
    df = pd.DataFrame(
        [
            {
                "h3": "891f1d48177ffff",
                "n_nodes": 5,
                "median_m_groceries": 1300.0,  # 16.25 min > 15
                "median_m_healthcare": 800.0,  # 10.0 min <= 15
            }
        ]
    )
    result = compute_scores(df, ["groceries", "healthcare"], speed_kmh=4.8, threshold_min=15)
    assert result.iloc[0]["score"] == 1
    assert not result.iloc[0]["reachable_groceries"]
    assert result.iloc[0]["reachable_healthcare"]


def test_aggregate_distances_median() -> None:
    """The median distance is taken per hexagon."""
    # Two nodes in the same hex: distances 100 and 300 → median 200
    node_h3 = {1: "891f1d48177ffff", 2: "891f1d48177ffff"}
    distances = {"groceries": {1: 100.0, 2: 300.0}}
    df = aggregate_distances(node_h3, distances, ["groceries"])
    assert len(df) == 1
    assert df.iloc[0]["median_m_groceries"] == 200.0
    assert df.iloc[0]["n_nodes"] == 2


def test_aggregate_distances_inf_nodes() -> None:
    """When all nodes have inf, the median is also inf."""
    node_h3 = {1: "891f1d48177ffff"}
    distances = {"groceries": {1: math.inf}}
    df = aggregate_distances(node_h3, distances, ["groceries"])
    assert math.isinf(df.iloc[0]["median_m_groceries"])
