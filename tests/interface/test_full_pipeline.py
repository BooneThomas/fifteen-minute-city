"""End-to-end test: fixture run → analyse → export-site → verify consistency."""

from __future__ import annotations

import json
from pathlib import Path


def test_full_fixture_pipeline_consistency(tmp_path: Path, monkeypatch: object) -> None:
    """Run the full fixture pipeline and verify results/site consistency."""
    import fifteen.export as export_mod
    import fifteen.pipeline as pipeline_mod

    results = tmp_path / "results"
    results.mkdir()
    site_data = tmp_path / "site" / "data"

    monkeypatch.setattr(pipeline_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]
    monkeypatch.setattr(export_mod, "RESULTS_DIR", results)  # type: ignore[attr-defined]
    monkeypatch.setattr(export_mod, "SITE_DATA_DIR", site_data)  # type: ignore[attr-defined]

    # Step 1: Run fixture pipeline
    ret = pipeline_mod.cmd_run(city="all", offline=False, fixture=True)
    assert ret == 0

    # Step 2: Verify GeoJSON files for all 3 cities
    for city in ("gent", "eindhoven", "leuven"):
        path = results / f"{city}_hex.geojson"
        assert path.exists(), f"Missing {city}_hex.geojson"
        data = json.loads(path.read_text())
        assert data["type"] == "FeatureCollection"
        assert data["fixture"] is True
        assert len(data["features"]) > 0

        # Verify required properties
        for feat in data["features"]:
            props = feat["properties"]
            assert "h3" in props
            assert "score" in props
            assert "weight_area" in props
            assert "weight_residential" in props
            for cat in (
                "groceries",
                "healthcare",
                "education",
                "green_space",
                "public_transport",
                "culture",
                "sport",
            ):
                assert f"min_{cat}" in props

    # Step 3: All 3 cities have identical fixture data
    gent = json.loads((results / "gent_hex.geojson").read_text())
    eindhoven = json.loads((results / "eindhoven_hex.geojson").read_text())
    leuven = json.loads((results / "leuven_hex.geojson").read_text())
    assert gent == eindhoven == leuven

    # Step 4: Export to site
    # First need summary.csv for export (analyse step)
    # We'll run analyse with the fixture results
    from fifteen.analysis import run_analysis
    from fifteen.config import load_config

    analysis_results = tmp_path / "results"
    import fifteen.analysis as analysis_mod

    monkeypatch.setattr(analysis_mod, "RESULTS_DIR", analysis_results)  # type: ignore[attr-defined]
    config = load_config()
    ret = run_analysis(config)
    assert ret == 0

    # Verify analysis outputs
    assert (results / "summary.csv").exists()
    assert (results / "sensitivity.csv").exists()
    assert (results / "category_access.csv").exists()

    # Step 5: Export site
    ret = export_mod.cmd_export_site()
    assert ret == 0

    # Step 6: Verify site data matches results
    for city in ("gent", "eindhoven", "leuven"):
        result_geojson = (results / f"{city}_hex.geojson").read_text()
        site_geojson = (site_data / f"{city}_hex.geojson").read_text()
        assert result_geojson == site_geojson, f"{city} GeoJSON mismatch"

    # Step 7: Verify summary.json
    summary = json.loads((site_data / "summary.json").read_text())
    assert "cities" in summary
    for city in ("gent", "eindhoven", "leuven"):
        assert city in summary["cities"]
        city_summary = summary["cities"][city]
        assert "n_hex" in city_summary
        assert "mean_score" in city_summary
        assert city_summary["mean_score"] == 7.0  # fixture: all categories reachable
