"""Tests for the analysis module."""

from __future__ import annotations

import pandas as pd

from fifteen.analysis import city_summary, sensitivity_grid


def test_city_summary_fixture() -> None:
    """Summary of a fixture-like DataFrame with known scores."""
    df = pd.DataFrame(
        {
            "score": [2, 2, 1, 1, 0],
            "min_groceries": [2.0, 3.0, 5.0, 10.0, None],
            "min_healthcare": [1.0, 2.0, 3.0, None, None],
            "weight_residential": [0.2, 0.2, 0.2, 0.2, 0.2],
        }
    )
    categories = ["groceries", "healthcare"]

    result = city_summary(df, categories, speed_kmh=4.8, threshold_min=15)
    assert result["n_hex"] == 5
    assert result["share_max_score"] == 0.4  # 2/5 have score=2 (max for 2 cats)
    assert result["mean_score"] == 1.2


def test_city_summary_empty() -> None:
    """Empty DataFrame returns n_hex=0."""
    df = pd.DataFrame()
    result = city_summary(df, ["groceries"], speed_kmh=4.8, threshold_min=15)
    assert result["n_hex"] == 0


def test_sensitivity_grid_shape() -> None:
    """Grid has correct number of rows."""
    df = pd.DataFrame(
        {
            "min_groceries": [5.0, 10.0, 20.0],
            "min_healthcare": [3.0, None, 8.0],
        }
    )
    speeds = [4.0, 4.8, 5.0]
    thresholds = [10, 15, 20]
    categories = ["groceries", "healthcare"]

    grid = sensitivity_grid(df, categories, speeds, thresholds)
    assert len(grid) == 9  # 3 speeds × 3 thresholds
    for row in grid:
        assert "speed_kmh" in row
        assert "threshold_min" in row
        assert "mean_score" in row
        assert "share_max_score" in row


def test_sensitivity_stricter_threshold_lowers_score() -> None:
    """With a stricter threshold, the mean score should not increase."""
    df = pd.DataFrame(
        {
            "min_groceries": [5.0, 12.0, 18.0],
            "min_healthcare": [3.0, 8.0, 22.0],
        }
    )
    categories = ["groceries", "healthcare"]
    grid = sensitivity_grid(df, categories, [4.8], [10, 15, 20])

    scores = {r["threshold_min"]: r["mean_score"] for r in grid}
    assert scores[10] <= scores[15] <= scores[20]
