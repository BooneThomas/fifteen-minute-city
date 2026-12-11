"""Extra analysis tests: load_hex_df, run_analysis, sensitivity_grid."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from fifteen.analysis import (
    city_summary,
    desert_clusters,
    gini,
    load_hex_df,
    morans_i,
    near_miss_analysis,
    priority_areas,
    score_stability,
    sensitivity_grid,
)


def test_gini_perfect_equality() -> None:
    """All equal values → Gini = 0."""
    import numpy as np

    assert gini(np.array([5.0, 5.0, 5.0, 5.0])) == pytest.approx(0.0, abs=0.001)


def test_gini_known_value() -> None:
    """Known distribution: [1, 2, 3, 4] → Gini = 0.25."""
    import numpy as np

    assert gini(np.array([1.0, 2.0, 3.0, 4.0])) == pytest.approx(0.25, abs=0.001)


def test_gini_empty() -> None:
    """Empty array → Gini = 0."""
    import numpy as np

    assert gini(np.array([])) == 0.0


def test_city_summary_empty_df() -> None:
    """city_summary returns n_hex=0 for empty DataFrame."""
    df = pd.DataFrame(columns=["score"])
    result = city_summary(df, ["groceries"], 4.8, 15.0)
    assert result == {"n_hex": 0}


def test_city_summary_with_population() -> None:
    """city_summary computes population-weighted stats when columns present."""
    df = pd.DataFrame(
        [
            {
                "score": 1,
                "weight_residential": 0.5,
                "weight_population": 0.8,
                "population": 5000,
                "min_groceries": 5.0,
            },
            {
                "score": 0,
                "weight_residential": 0.3,
                "weight_population": 0.2,
                "population": 1000,
                "min_groceries": 20.0,
            },
        ]
    )
    result = city_summary(df, ["groceries"], 4.8, 15.0)
    assert result["n_hex"] == 2
    assert "pop_weighted_mean_score" in result
    assert "pop_weighted_share_max_score" in result
    assert result["total_population"] == 6000
    # Pop-weighted mean: (1*0.8 + 0*0.2) / (0.8+0.2) = 0.8
    assert result["pop_weighted_mean_score"] == 0.8
    # Pop-weighted share_max (score==1): (1*0.8 + 0*0.2) / 1.0 = 0.8
    assert result["pop_weighted_share_max_score"] == 0.8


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


def test_cmd_stats_prints_summary(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_stats should print city summaries when results exist."""
    from fifteen.analysis import cmd_stats

    summary = tmp_path / "results" / "summary.csv"
    summary.parent.mkdir(parents=True, exist_ok=True)
    summary.write_text(
        "n_hex,speed_kmh,threshold_min,share_max_score,"
        "share_score_gte_6,mean_score,weighted_mean_score,"
        "weighted_share_max_score,pop_weighted_mean_score,"
        "pop_weighted_share_max_score,total_population,city,city_key\n"
        "100,4.8,15.0,0.5,0.6,5.0,5.0,0.5,,,,"
        "TestCity,test\n"
    )
    import fifteen.analysis as mod

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = tmp_path / "results"
    try:
        ret = cmd_stats()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "TestCity" in out
    assert "50.0%" in out


def test_cmd_stats_population_and_bottleneck(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_stats should print pop-weighted scores and bottleneck categories."""
    from fifteen.analysis import cmd_stats

    results = tmp_path / "results"
    results.mkdir(parents=True, exist_ok=True)

    summary = results / "summary.csv"
    summary.write_text(
        "n_hex,speed_kmh,threshold_min,share_max_score,"
        "share_score_gte_6,mean_score,weighted_mean_score,"
        "weighted_share_max_score,pop_weighted_mean_score,"
        "pop_weighted_share_max_score,total_population,city,city_key\n"
        "100,4.8,15.0,0.5,0.6,5.0,5.0,0.5,6.74,0.84,50000,"
        "TestCity,test\n"
    )

    cat_csv = results / "category_access.csv"
    cat_csv.write_text(
        "city,city_key,category,share_reachable,median_min\n"
        "TestCity,test,groceries,0.90,8.5\n"
        "TestCity,test,healthcare,0.57,12.3\n"
        "TestCity,test,education,0.80,9.1\n"
    )

    import fifteen.analysis as mod

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = results
    try:
        ret = cmd_stats()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "Pop-weighted" in out
    assert "6.74" in out
    assert "84.0%" in out
    assert "Bottleneck" in out
    assert "healthcare" in out
    assert "57.0%" in out


def test_cmd_stats_gini_desert_gap(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_stats should show Gini, desert share, and gap analysis."""
    from fifteen.analysis import cmd_stats

    results = tmp_path / "results"
    results.mkdir(parents=True, exist_ok=True)

    summary = results / "summary.csv"
    summary.write_text(
        "n_hex,mean_score,share_max_score,gini_score,share_desert,city,city_key\n"
        "100,4.85,0.429,0.262,0.197,Ghent,gent\n"
    )

    base_props = {
        "weight_area": 0.5,
        "weight_residential": 0.3,
        "min_groceries": 5.0,
        "min_healthcare": 20.0,
        "min_education": 3.0,
        "min_green_space": 2.0,
        "min_public_transport": 4.0,
        "min_culture": None,
        "min_sport": 6.0,
    }
    features = []
    for i, (s, n) in enumerate([(7, 50), (6, 40), (3, 5), (2, 3)]):
        props = dict(base_props, h3=f"891f1d4817{i}ffff", score=s, n_nodes=n)
        features.append(
            {
                "type": "Feature",
                "properties": props,
                "geometry": {"type": "Point", "coordinates": [3.72 + i * 0.01, 51.05]},
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))

    import fifteen.analysis as mod

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = results
    try:
        ret = cmd_stats()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "Gini 0.262" in out
    assert "desert 19.7%" in out
    assert "Gap analysis" in out
    assert "Centre vs periphery" in out


def test_city_summary_gap_counts() -> None:
    """city_summary includes gap_counts for non-full-score hexagons."""
    df = pd.DataFrame(
        [
            {"score": 1, "weight_residential": 1.0, "min_groceries": 5.0, "min_healthcare": 20.0},
            {"score": 0, "weight_residential": 0.5, "min_groceries": 25.0, "min_healthcare": 25.0},
            {"score": 2, "weight_residential": 1.0, "min_groceries": 3.0, "min_healthcare": 3.0},
        ]
    )
    result = city_summary(df, ["groceries", "healthcare"], 4.8, 15.0)
    gaps = result["gap_counts"]
    assert gaps["healthcare"] == 2
    assert gaps["groceries"] == 1


def test_city_summary_walkability_index() -> None:
    """city_summary computes a walkability index between 0 and 100."""
    df = pd.DataFrame(
        [
            {"score": 7, "weight_residential": 1.0},
            {"score": 7, "weight_residential": 1.0},
            {"score": 5, "weight_residential": 0.5},
            {"score": 3, "weight_residential": 0.3},
        ]
    )
    cats = [
        "groceries",
        "healthcare",
        "education",
        "green_space",
        "public_transport",
        "culture",
        "sport",
    ]
    result = city_summary(df, cats, 4.8, 15.0)
    wi = result["walkability_index"]
    assert 0 <= wi <= 100
    assert isinstance(wi, float)


def test_city_summary_centre_periphery() -> None:
    """city_summary includes inner/outer mean scores when n_nodes present."""
    df = pd.DataFrame(
        [
            {"score": 7, "n_nodes": 50, "weight_residential": 1.0},
            {"score": 7, "n_nodes": 40, "weight_residential": 1.0},
            {"score": 3, "n_nodes": 5, "weight_residential": 0.5},
            {"score": 2, "n_nodes": 3, "weight_residential": 0.3},
        ]
    )
    result = city_summary(df, ["groceries"], 4.8, 15.0)
    assert "inner_mean_score" in result
    assert "outer_mean_score" in result
    assert result["inner_mean_score"] > result["outer_mean_score"]


def test_cmd_validate_passes(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_validate returns 0 when all checks pass."""
    from fifteen.analysis import cmd_validate

    results = tmp_path / "results"
    results.mkdir(parents=True, exist_ok=True)

    geojson = {
        "type": "FeatureCollection",
        "attribution": "OSM",
        "features": [
            {
                "type": "Feature",
                "properties": {"h3": "abc", "score": 5, "n_nodes": 3, "min_groceries": 5.0},
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    summary_csv = (
        "city,city_key,n_hex,mean_score,share_max_score\n"
        "Ghent,gent,1,5.0,0.0\n"
        "Eindhoven,eindhoven,1,5.0,0.0\n"
        "Leuven,leuven,1,5.0,0.0\n"
    )
    (results / "summary.csv").write_text(summary_csv)

    import fifteen.analysis as mod

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = results
    try:
        ret = cmd_validate()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "10 passed" in out
    assert "0 failed" in out


def test_cmd_validate_no_data(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_validate returns 0 when no data files exist (all skipped)."""
    import fifteen.analysis as mod
    from fifteen.analysis import cmd_validate

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = tmp_path / "empty"
    try:
        ret = cmd_validate()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "0 passed" in out


def test_cmd_validate_failures(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_validate catches bad scores, negative times, missing attribution."""
    import fifteen.analysis as mod
    from fifteen.analysis import cmd_validate

    results = tmp_path / "results"
    results.mkdir(parents=True, exist_ok=True)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"h3": "abc", "score": 10, "min_groceries": -5.0},
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
        ],
    }
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))
    summary_csv = "city,city_key,n_hex\nGhent,gent,1\nX,eindhoven,1\n"
    (results / "summary.csv").write_text(summary_csv)

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = results
    try:
        ret = cmd_validate()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 1
    out = capsys.readouterr().out
    assert "FAIL" in out
    assert "score 10 out of range" in out


def test_priority_areas(tmp_path: Path, monkeypatch: object) -> None:
    """priority_areas returns underserved hexagons sorted by score ascending."""
    import fifteen.analysis as mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "h3": "hex_full",
                    "score": 2,
                    "min_groceries": 5.0,
                    "min_healthcare": 5.0,
                },
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
            {
                "type": "Feature",
                "properties": {
                    "h3": "hex_desert",
                    "score": 0,
                    "min_groceries": 25.0,
                    "min_healthcare": None,
                },
                "geometry": {"type": "Point", "coordinates": [3.73, 51.06]},
            },
            {
                "type": "Feature",
                "properties": {
                    "h3": "hex_mid",
                    "score": 1,
                    "min_groceries": 10.0,
                    "min_healthcare": 20.0,
                },
                "geometry": {"type": "Point", "coordinates": [3.74, 51.07]},
            },
        ],
    }
    (results / "test_hex.geojson").write_text(json.dumps(geojson))

    areas = priority_areas("test", ["groceries", "healthcare"], threshold_min=15.0, top_n=5)
    assert len(areas) == 2
    assert areas[0]["h3"] == "hex_desert"
    assert areas[0]["score"] == 0
    assert areas[0]["missing_count"] == 2
    assert areas[1]["h3"] == "hex_mid"
    assert areas[1]["score"] == 1


def test_priority_areas_excludes_full_score(tmp_path: Path, monkeypatch: object) -> None:
    """priority_areas excludes hexagons with full score."""
    import fifteen.analysis as mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "h3": "hex_full",
                    "score": 2,
                    "min_groceries": 5.0,
                    "min_healthcare": 5.0,
                },
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            },
        ],
    }
    (results / "test_hex.geojson").write_text(json.dumps(geojson))

    areas = priority_areas("test", ["groceries", "healthcare"], threshold_min=15.0)
    assert len(areas) == 0


def test_cmd_stats_no_results(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_stats should return 1 when no results exist."""
    import fifteen.analysis as mod
    from fifteen.analysis import cmd_stats

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = tmp_path / "empty"
    try:
        ret = cmd_stats()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 1
    out = capsys.readouterr().out
    assert "No results" in out


def test_morans_i_clustered() -> None:
    """Moran's I should be positive for spatially clustered scores."""
    import h3

    centre = h3.latlng_to_cell(51.05, 3.72, 9)
    ring1 = list(h3.grid_ring(centre, 1))
    ring2 = list(h3.grid_ring(centre, 2))

    rows = []
    rows.append({"h3": centre, "score": 7})
    for cell in ring1:
        rows.append({"h3": cell, "score": 7})
    for cell in ring2:
        rows.append({"h3": cell, "score": 1})

    df = pd.DataFrame(rows)
    mi = morans_i(df)
    assert mi is not None
    assert mi > 0


def test_morans_i_too_few() -> None:
    """Moran's I returns None for fewer than 4 hexagons."""
    df = pd.DataFrame(
        [
            {"h3": "abc", "score": 5},
            {"h3": "def", "score": 3},
        ]
    )
    assert morans_i(df) is None


def test_morans_i_no_h3_column() -> None:
    """Moran's I returns None when h3 column is missing."""
    df = pd.DataFrame([{"score": 5}, {"score": 3}, {"score": 7}, {"score": 1}])
    assert morans_i(df) is None


def test_near_miss_analysis() -> None:
    """near_miss_analysis counts hexagons just outside the threshold."""
    df = pd.DataFrame(
        [
            {"score": 1, "min_groceries": 10.0, "min_healthcare": 16.0},
            {"score": 2, "min_groceries": 5.0, "min_healthcare": 8.0},
            {"score": 1, "min_groceries": 14.0, "min_healthcare": 16.5},
        ]
    )
    result = near_miss_analysis(
        df, ["groceries", "healthcare"], threshold_min=15.0, margin_min=2.0
    )
    assert result["total_near_miss"] == 2
    assert result["per_category"]["healthcare"] == 2
    assert result["per_category"]["groceries"] == 0


def test_near_miss_empty() -> None:
    """near_miss_analysis handles empty DataFrame."""
    df = pd.DataFrame(columns=["score", "min_groceries"])
    result = near_miss_analysis(df, ["groceries"], threshold_min=15.0)
    assert result["total_near_miss"] == 0


def test_near_miss_missing_column() -> None:
    """near_miss_analysis skips categories with no min_ column."""
    df = pd.DataFrame([{"score": 1}])
    result = near_miss_analysis(df, ["groceries"], threshold_min=15.0)
    assert result["total_near_miss"] == 0


def test_access_profile_empty() -> None:
    """access_profile returns empty list for empty DataFrame."""
    from fifteen.analysis import access_profile

    df = pd.DataFrame(columns=["score", "min_groceries"])
    result = access_profile(df, ["groceries"])
    assert result == []


def test_priority_areas_empty(tmp_path: Path, monkeypatch: object) -> None:
    """priority_areas returns empty list for empty DataFrame."""
    import fifteen.analysis as mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(mod, "RESULTS_DIR", results)

    geojson = {"type": "FeatureCollection", "features": []}
    (results / "test_hex.geojson").write_text(json.dumps(geojson))

    areas = priority_areas("test", ["groceries"], threshold_min=15.0)
    assert areas == []


def test_cmd_stats_wi_morans_nearmiss(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    """cmd_stats displays walkability index, Moran's I, and near-miss counts."""
    import h3

    from fifteen.analysis import cmd_stats

    results = tmp_path / "results"
    results.mkdir(parents=True, exist_ok=True)

    summary = results / "summary.csv"
    summary.write_text(
        "n_hex,mean_score,share_max_score,gini_score,share_desert,"
        "walkability_index,city,city_key\n"
        "20,4.85,0.429,0.262,0.197,72.9,Ghent,gent\n"
    )

    centre = h3.latlng_to_cell(51.05, 3.72, 9)
    ring1 = list(h3.grid_ring(centre, 1))
    ring2 = list(h3.grid_ring(centre, 2))

    features = []
    for cell in [centre] + ring1:
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "h3": cell,
                    "score": 1,
                    "n_nodes": 10,
                    "min_groceries": 5.0,
                    "min_healthcare": 16.0,
                },
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            }
        )
    for cell in ring2:
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "h3": cell,
                    "score": 0,
                    "n_nodes": 2,
                    "min_groceries": 25.0,
                    "min_healthcare": None,
                },
                "geometry": {"type": "Point", "coordinates": [3.73, 51.06]},
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))

    import fifteen.analysis as mod

    orig = mod.RESULTS_DIR
    mod.RESULTS_DIR = results
    try:
        ret = cmd_stats()
    finally:
        mod.RESULTS_DIR = orig

    assert ret == 0
    out = capsys.readouterr().out
    assert "WI 72.9/100" in out
    assert "Moran" in out
    assert "Near misses" in out
    assert "healthcare" in out


def test_desert_clusters_adjacent() -> None:
    """Adjacent desert hexagons form one cluster."""
    import h3

    centre = h3.latlng_to_cell(51.05, 3.72, 9)
    ring1 = list(h3.grid_ring(centre, 1))

    rows = [{"h3": centre, "score": 1}]
    for cell in ring1[:3]:
        rows.append({"h3": cell, "score": 2})
    for cell in ring1[3:]:
        rows.append({"h3": cell, "score": 7})

    df = pd.DataFrame(rows)
    clusters = desert_clusters(df, desert_threshold=2)
    assert len(clusters) >= 1
    total = sum(c["size"] for c in clusters)
    assert total == 4


def test_desert_clusters_no_desert() -> None:
    """No desert hexagons returns empty list."""
    df = pd.DataFrame([{"h3": "abc", "score": 7}])
    assert desert_clusters(df) == []


def test_desert_clusters_no_h3_column() -> None:
    """Missing h3 column returns empty list."""
    df = pd.DataFrame([{"score": 1}])
    assert desert_clusters(df) == []


def test_score_stability_all_stable() -> None:
    """All hexagons stable when scores are far from threshold."""
    df = pd.DataFrame(
        [
            {"min_groceries": 5.0, "min_healthcare": 5.0},
            {"min_groceries": 3.0, "min_healthcare": 3.0},
        ]
    )
    result = score_stability(df, ["groceries", "healthcare"], threshold_min=15.0)
    assert result["stable_share"] == 1.0
    assert result["n_stable"] == 2


def test_score_stability_some_unstable() -> None:
    """Hexagon near threshold boundary is unstable."""
    df = pd.DataFrame(
        [
            {"min_groceries": 5.0, "min_healthcare": 15.5},
            {"min_groceries": 3.0, "min_healthcare": 3.0},
        ]
    )
    result = score_stability(df, ["groceries", "healthcare"], threshold_min=15.0)
    assert result["n_stable"] == 1
    assert result["stable_share"] == 0.5


def test_score_stability_empty() -> None:
    """Empty DataFrame returns zero."""
    df = pd.DataFrame(columns=["min_groceries"])
    result = score_stability(df, ["groceries"], threshold_min=15.0)
    assert result["n_total"] == 0
