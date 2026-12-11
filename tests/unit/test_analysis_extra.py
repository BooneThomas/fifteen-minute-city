"""Extra analysis tests: load_hex_df, run_analysis, sensitivity_grid."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from fifteen.analysis import load_hex_df, sensitivity_grid


def test_load_hex_df_basic(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.analysis as analysis_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"h3": "891f1d48177ffff", "score": 5, "min_groceries": 3.0},
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
            {
                "type": "Feature",
                "properties": {"h3": "891f1d48173ffff", "score": 2, "min_groceries": 12.0},
                "geometry": {"type": "Point", "coordinates": [3.73, 51.06]},
            },
        ],
    }
    (results / "test_hex.geojson").write_text(json.dumps(geojson))

    df = load_hex_df("test")
    assert len(df) == 2
    assert "score" in df.columns
    assert df.iloc[0]["score"] == 5


def test_load_hex_df_missing_file(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.analysis as analysis_mod

    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", tmp_path)
    with pytest.raises(FileNotFoundError):
        load_hex_df("nonexistent")


def test_run_analysis_with_fixture_data(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.analysis as analysis_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "h3": "891f1d48177ffff",
                    "score": 2,
                    "n_nodes": 5,
                    "min_groceries": 3.0,
                    "min_healthcare": 5.0,
                    "reachable_groceries": True,
                    "reachable_healthcare": True,
                    "weight_residential": 0.5,
                    "weight_area": 1.0,
                },
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
        ],
    }
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))

    from fifteen.analysis import run_analysis
    from fifteen.config import load_config

    config = load_config()
    ret = run_analysis(config)
    assert ret == 0
    assert (results / "summary.csv").exists()


def test_sensitivity_grid_known_values() -> None:
    """Verify sensitivity grid with hand-computed values.

    Hexagon has min_groceries=5.0 min at 4.8 km/h (= 400 m).
    At 4.0 km/h: 400 / (4.0*1000/60) = 6.0 min.
    At 5.0 km/h: 400 / (5.0*1000/60) = 4.8 min.
    """
    df = pd.DataFrame(
        [
            {"h3": "abc", "score": 1, "min_groceries": 5.0, "min_healthcare": None},
            {"h3": "def", "score": 1, "min_groceries": 12.0, "min_healthcare": 8.0},
        ]
    )
    categories = ["groceries", "healthcare"]
    results = sensitivity_grid(df, categories, speeds=[4.0, 4.8, 5.0], thresholds=[10, 15])

    assert len(results) == 6  # 3 speeds × 2 thresholds

    # At 4.8 km/h, 10 min: hex1 groceries=5.0≤10→1, healthcare=None→0 → score 1
    # hex2: groceries=12.0>10→0, healthcare=8.0≤10→1 → score 1. Mean=1.0
    r = next(r for r in results if r["speed_kmh"] == 4.8 and r["threshold_min"] == 10)
    assert r["mean_score"] == 1.0

    # At 4.8 km/h, 15 min: hex1 score 1 (groceries 5≤15, healthcare None)
    # hex2: groceries=12≤15→1, healthcare=8≤15→1 → score 2. Mean=1.5
    r = next(r for r in results if r["speed_kmh"] == 4.8 and r["threshold_min"] == 15)
    assert r["mean_score"] == 1.5

    # At 4.0 km/h, 15 min: hex1 groceries at 5.0 min → 6.0 min (≤15) → 1
    # hex2: groceries at 12.0 → 14.4 (≤15) → 1, healthcare at 8.0 → 9.6 (≤15) → 1 → score 2
    r = next(r for r in results if r["speed_kmh"] == 4.0 and r["threshold_min"] == 15)
    assert r["mean_score"] == 1.5
