"""Extra analysis tests: load_hex_df, run_analysis."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from fifteen.analysis import load_hex_df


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
