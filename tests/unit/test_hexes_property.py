"""Hypothesis property tests for hexes.py: score bounds and consistency."""

from __future__ import annotations

import math

import pandas as pd
from hypothesis import given, settings
from hypothesis import strategies as st

from fifteen.hexes import compute_scores

CATEGORIES = [
    "groceries",
    "healthcare",
    "education",
    "green_space",
    "public_transport",
    "culture",
    "sport",
]


@st.composite
def random_hex_df(draw: st.DrawFn) -> pd.DataFrame:
    """Generate a random hexagon DataFrame with plausible median distances."""
    n_rows = draw(st.integers(min_value=1, max_value=10))
    data: dict[str, list[float]] = {"h3": [f"hex_{i}" for i in range(n_rows)]}
    for cat in CATEGORIES:
        col = f"median_m_{cat}"
        vals = []
        for _ in range(n_rows):
            if draw(st.booleans()):
                vals.append(draw(st.floats(min_value=0.0, max_value=5000.0, allow_nan=False)))
            else:
                vals.append(math.inf)
        data[col] = vals
    return pd.DataFrame(data)


@given(
    hex_df=random_hex_df(),
    speed=st.sampled_from([4.0, 4.8, 5.0]),
    threshold=st.sampled_from([10, 15, 20]),
)
@settings(max_examples=50, deadline=2000)
def test_score_bounds_and_consistency(hex_df: pd.DataFrame, speed: float, threshold: int) -> None:
    """Score is always 0..7 and equals the count of reachable categories."""
    result = compute_scores(hex_df, CATEGORIES, speed, float(threshold))

    for _, row in result.iterrows():
        assert 0 <= row["score"] <= len(CATEGORIES)

        expected_score = 0
        for cat in CATEGORIES:
            min_col = f"min_{cat}"
            val = row[min_col]
            if val is not None and val <= threshold:
                expected_score += 1
        assert row["score"] == expected_score
