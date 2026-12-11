"""Tests for the export module."""

from __future__ import annotations

import json
from pathlib import Path


def test_export_site_creates_files(tmp_path: Path, monkeypatch: object) -> None:
    """export-site copies GeoJSON and writes summary.json."""
    import fifteen.export as export_mod

    results = tmp_path / "results"
    results.mkdir()
    site_data = tmp_path / "site" / "data"

    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]
    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site_data)  # type: ignore[attr-defined]

    # Write a minimal GeoJSON and summary CSV
    geojson = {"type": "FeatureCollection", "features": []}
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))

    summary_csv = "city,city_key,n_hex,mean_score,share_max_score\nGhent,gent,5,7.0,1.0\n"
    (results / "summary.csv").write_text(summary_csv)

    ret = export_mod.cmd_export_site()
    assert ret == 0
    assert (site_data / "gent_hex.geojson").exists()
    assert (site_data / "summary.json").exists()

    summary = json.loads((site_data / "summary.json").read_text())
    assert "cities" in summary
    assert summary["cities"]["gent"]["n_hex"] == 5


def test_export_deterministic(tmp_path: Path, monkeypatch: object) -> None:
    """Two exports produce identical summary.json."""
    import fifteen.export as export_mod

    results = tmp_path / "results"
    results.mkdir()
    site1 = tmp_path / "site1" / "data"
    site2 = tmp_path / "site2" / "data"

    geojson = {"type": "FeatureCollection", "features": []}
    (results / "gent_hex.geojson").write_text(json.dumps(geojson))
    summary_csv = "city,city_key,n_hex,mean_score,share_max_score\nGhent,gent,5,7.0,1.0\n"
    (results / "summary.csv").write_text(summary_csv)

    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]

    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site1)  # type: ignore[attr-defined]
    export_mod.cmd_export_site()

    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site2)  # type: ignore[attr-defined]
    export_mod.cmd_export_site()

    assert (site1 / "summary.json").read_text() == (site2 / "summary.json").read_text()
