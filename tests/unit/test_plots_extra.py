"""Extra plot tests: with actual data files."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from fifteen.plots import (
    generate_all_plots,
    plot_category_access,
    plot_score_histogram,
    plot_sensitivity_table,
)


def test_category_access_with_data(tmp_path: Path) -> None:
    csv = tmp_path / "category_access.csv"
    df = pd.DataFrame(
        {
            "city_key": ["gent", "gent", "eindhoven", "eindhoven"],
            "category": ["groceries", "healthcare", "groceries", "healthcare"],
            "share_reachable": [0.85, 0.72, 0.9, 0.65],
        }
    )
    df.to_csv(csv, index=False)
    out = tmp_path / "cat.png"
    plot_category_access(csv, out)
    assert out.exists()
    assert out.stat().st_size > 100


def test_sensitivity_table_with_data(tmp_path: Path) -> None:
    csv = tmp_path / "sensitivity.csv"
    rows = []
    for city in ["gent", "eindhoven"]:
        for speed in [4.0, 4.8, 5.0]:
            for threshold in [10, 15, 20]:
                rows.append(
                    {
                        "city_key": city,
                        "speed_kmh": speed,
                        "threshold_min": threshold,
                        "mean_score": 4.5,
                        "share_max_score": 0.3,
                    }
                )
    pd.DataFrame(rows).to_csv(csv, index=False)
    out = tmp_path / "sens.png"
    plot_sensitivity_table(csv, out)
    assert out.exists()
    assert out.stat().st_size > 100


def test_score_histogram_with_geojson(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)

    for city_key in ["gent", "eindhoven"]:
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {"score": s},
                    "geometry": {"type": "Point", "coordinates": [0, 0]},
                }
                for s in [0, 1, 2, 3, 4, 5, 6, 7, 5, 5, 3, 2]
            ],
        }
        (results / f"{city_key}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "hist.png"
    plot_score_histogram(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_city_comparison_with_data(tmp_path: Path) -> None:
    from fifteen.plots import plot_city_comparison

    summary = tmp_path / "summary.csv"
    summary.write_text(
        "n_hex,speed_kmh,threshold_min,share_max_score,share_score_gte_6,"
        "mean_score,gini_score,city,city_key\n"
        "100,4.8,15.0,0.5,0.6,5.0,0.20,Ghent,gent\n"
        "80,4.8,15.0,0.4,0.5,4.8,0.25,Eindhoven,eindhoven\n"
    )
    out = tmp_path / "comparison.png"
    plot_city_comparison(summary, out)
    assert out.exists()
    assert out.stat().st_size > 1000


def test_city_comparison_without_gini(tmp_path: Path) -> None:
    """When gini_score column is absent, only 2 metrics are plotted (single-axes path)."""
    from fifteen.plots import plot_city_comparison

    summary = tmp_path / "summary.csv"
    summary.write_text("n_hex,mean_score,share_max_score,city,city_key\n100,5.0,0.5,Ghent,gent\n")
    out = tmp_path / "comparison_no_gini.png"
    plot_city_comparison(summary, out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_gap_heatmap_with_data(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "score": 5,
                    "min_groceries": 5.0,
                    "min_healthcare": 20.0,
                    "min_education": 3.0,
                    "min_green_space": 2.0,
                    "min_public_transport": 4.0,
                    "min_culture": None,
                    "min_sport": 6.0,
                },
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "gap.png"

    from fifteen.plots import plot_gap_heatmap

    plot_gap_heatmap(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_walking_times_boxplot(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "score": 5,
                    "min_groceries": 5.0,
                    "min_healthcare": 12.0,
                    "min_education": 8.0,
                    "min_green_space": 2.0,
                    "min_public_transport": 4.0,
                    "min_culture": 15.0,
                    "min_sport": 6.0,
                },
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "boxplot.png"

    from fifteen.plots import plot_walking_times_boxplot

    plot_walking_times_boxplot(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_category_radar(tmp_path: Path) -> None:
    from fifteen.plots import plot_category_radar

    csv = tmp_path / "category_access.csv"
    df = pd.DataFrame(
        {
            "city_key": ["gent", "gent", "eindhoven", "eindhoven"],
            "category": ["groceries", "healthcare", "groceries", "healthcare"],
            "share_reachable": [0.85, 0.72, 0.9, 0.65],
        }
    )
    df.to_csv(csv, index=False)
    out = tmp_path / "radar.png"
    plot_category_radar(csv, out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_density_correlation(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"score": s, "n_nodes": n},
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
            for s, n in [(5, 20), (3, 5), (7, 50), (1, 2), (6, 30)]
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "density.png"

    from fifteen.plots import plot_density_correlation

    plot_density_correlation(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_access_profile(tmp_path: Path, monkeypatch: object) -> None:
    """access_profile returns share_full at each threshold."""
    import fifteen.analysis as mod
    from fifteen.analysis import access_profile

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "score": 2,
                    "min_groceries": 5.0,
                    "min_healthcare": 12.0,
                },
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            },
            {
                "type": "Feature",
                "properties": {
                    "score": 1,
                    "min_groceries": 8.0,
                    "min_healthcare": 25.0,
                },
                "geometry": {"type": "Point", "coordinates": [0.01, 0]},
            },
        ],
    }
    (results / "test_hex.geojson").write_text(json.dumps(geojson))

    df = pd.DataFrame(
        [
            {"score": 2, "min_groceries": 5.0, "min_healthcare": 12.0},
            {"score": 1, "min_groceries": 8.0, "min_healthcare": 25.0},
        ]
    )
    profile = access_profile(df, ["groceries", "healthcare"], thresholds=[10, 15, 20])
    assert len(profile) == 3
    assert profile[0]["threshold_min"] == 10
    assert profile[1]["share_full"] == 0.5
    assert profile[2]["share_full"] == 0.5


def test_access_profile_plot(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.analysis as analysis_mod
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {
                    "score": 2,
                    "min_groceries": 5.0,
                    "min_healthcare": 12.0,
                    "min_education": 8.0,
                    "min_green_space": 2.0,
                    "min_public_transport": 4.0,
                    "min_culture": 15.0,
                    "min_sport": 6.0,
                },
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "access.png"

    from fifteen.plots import plot_access_profile

    plot_access_profile(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_equity_curve(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)

    geojson = {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"score": s},
                "geometry": {"type": "Point", "coordinates": [0, 0]},
            }
            for s in [0, 2, 4, 5, 7, 7, 3, 1]
        ],
    }
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "equity.png"

    from fifteen.plots import plot_equity_curve

    plot_equity_curve(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_desert_clusters_plot(tmp_path: Path, monkeypatch: object) -> None:
    import h3

    import fifteen.analysis as analysis_mod
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", results)

    centre = h3.latlng_to_cell(51.05, 3.72, 9)
    ring1 = list(h3.grid_ring(centre, 1))

    features = []
    for cell in [centre] + ring1[:3]:
        features.append(
            {
                "type": "Feature",
                "properties": {"h3": cell, "score": 1},
                "geometry": {"type": "Point", "coordinates": [3.72, 51.05]},
            }
        )
    for cell in ring1[3:]:
        features.append(
            {
                "type": "Feature",
                "properties": {"h3": cell, "score": 7},
                "geometry": {"type": "Point", "coordinates": [3.73, 51.06]},
            }
        )
    geojson = {"type": "FeatureCollection", "features": features}
    for city in ["gent", "eindhoven", "leuven"]:
        (results / f"{city}_hex.geojson").write_text(json.dumps(geojson))

    out = tmp_path / "clusters.png"

    from fifteen.plots import plot_desert_clusters

    plot_desert_clusters(out)
    assert out.exists()
    assert out.stat().st_size > 500


def test_generate_all_plots_smoke(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.plots as plots_mod

    results = tmp_path / "results"
    results.mkdir()
    plots = results / "plots"
    monkeypatch.setattr(plots_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(plots_mod, "PLOTS_DIR", plots)

    ret = generate_all_plots()
    assert ret == 0
    assert plots.exists()
