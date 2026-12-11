"""Extra export tests: category_access.csv loading branch."""

from __future__ import annotations

import json
from pathlib import Path


def test_export_with_category_access(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.export as export_mod

    results = tmp_path / "results"
    results.mkdir()
    site_data = tmp_path / "site" / "data"

    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site_data)

    geojson = {"type": "FeatureCollection", "features": []}
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))

    summary_csv = (
        "city,city_key,n_hex,mean_score,share_max_score,weighted_mean_score\n"
        "Ghent,gent,5,4.2,0.6,4.5\n"
    )
    (results / "summary.csv").write_text(summary_csv)

    category_csv = (
        "city,city_key,category,share_reachable,median_min\n"
        "Ghent,gent,groceries,0.85,5.2\n"
        "Ghent,gent,healthcare,0.72,8.1\n"
    )
    (results / "category_access.csv").write_text(category_csv)

    ret = export_mod.cmd_export_site()
    assert ret == 0

    summary = json.loads((site_data / "summary.json").read_text())
    assert "categories" in summary["cities"]["gent"]
    cats = summary["cities"]["gent"]["categories"]
    assert "groceries" in cats
    assert cats["groceries"]["share_reachable"] == 0.85
    assert cats["groceries"]["median_min"] == 5.2
    assert summary["cities"]["gent"]["weighted_mean_score"] == 4.5


def test_export_with_snapshot(tmp_path: Path, monkeypatch: object) -> None:
    import fifteen.export as export_mod

    results = tmp_path / "results"
    results.mkdir()
    site_data = tmp_path / "site" / "data"

    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site_data)

    summary_csv = "city,city_key,n_hex,mean_score,share_max_score\nGhent,gent,5,7.0,1.0\n"
    (results / "summary.csv").write_text(summary_csv)

    snapshot = {"snapshots": [{"city": "gent", "node_count": 100}]}
    (results / "snapshot.json").write_text(json.dumps(snapshot))

    ret = export_mod.cmd_export_site()
    assert ret == 0
    summary = json.loads((site_data / "summary.json").read_text())
    assert "snapshot" in summary
    assert summary["snapshot"]["snapshots"][0]["city"] == "gent"


def test_export_with_gini_and_population(tmp_path: Path, monkeypatch: object) -> None:
    """Export includes gini_score and population columns when present."""
    import fifteen.export as export_mod

    results = tmp_path / "results"
    results.mkdir()
    site_data = tmp_path / "site" / "data"

    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)
    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site_data)

    summary_csv = (
        "city,city_key,n_hex,mean_score,share_max_score,"
        "gini_score,median_score,share_desert,p10_score,p25_score,p75_score,p90_score,"
        "pop_weighted_mean_score,pop_weighted_share_max_score,total_population\n"
        "Ghent,gent,100,4.85,0.429,0.262,6.0,0.197,1.0,3.0,7.0,7.0,5.1,0.55,250000\n"
    )
    (results / "summary.csv").write_text(summary_csv)

    ret = export_mod.cmd_export_site()
    assert ret == 0

    summary = json.loads((site_data / "summary.json").read_text())
    gent = summary["cities"]["gent"]
    assert gent["gini_score"] == 0.262
    assert gent["pop_weighted_mean_score"] == 5.1
    assert gent["pop_weighted_share_max_score"] == 0.55
    assert gent["total_population"] == 250000
    assert gent["median_score"] == 6.0
    assert gent["share_desert"] == 0.197
    assert gent["p10_score"] == 1.0
    assert gent["p90_score"] == 7.0
