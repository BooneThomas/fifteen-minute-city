"""Test the --fixture pipeline end-to-end."""

from __future__ import annotations

import json
from pathlib import Path

from fifteen.pipeline import cmd_run


def test_fixture_run_produces_geojson(tmp_path: Path, monkeypatch: object) -> None:
    """Running with --fixture writes valid GeoJSON for each city."""
    import fifteen.pipeline as pipeline

    monkeypatch.setattr(pipeline, "RESULTS_DIR", tmp_path)  # type: ignore[attr-defined]
    result = cmd_run(city="all", offline=False, fixture=True)
    assert result == 0

    for city_key in ("gent", "eindhoven", "leuven"):
        path = tmp_path / f"{city_key}_hex.geojson"
        assert path.exists(), f"Missing {city_key}_hex.geojson"
        data = json.loads(path.read_text())
        assert data["type"] == "FeatureCollection"
        assert data["fixture"] is True
        assert len(data["features"]) > 0

        for feat in data["features"]:
            assert feat["type"] == "Feature"
            assert "score" in feat["properties"]
            assert "h3" in feat["properties"]
            coords = feat["geometry"]["coordinates"][0]
            assert len(coords) >= 4  # closed polygon
            assert coords[0] == coords[-1]


def test_fixture_run_deterministic(tmp_path: Path, monkeypatch: object) -> None:
    """Two fixture runs produce identical output."""
    import fifteen.pipeline as pipeline

    dir1 = tmp_path / "run1"
    dir2 = tmp_path / "run2"
    dir1.mkdir()
    dir2.mkdir()

    monkeypatch.setattr(pipeline, "RESULTS_DIR", dir1)  # type: ignore[attr-defined]
    cmd_run(city="all", offline=False, fixture=True)

    monkeypatch.setattr(pipeline, "RESULTS_DIR", dir2)  # type: ignore[attr-defined]
    cmd_run(city="all", offline=False, fixture=True)

    for name in ("gent_hex.geojson", "eindhoven_hex.geojson", "leuven_hex.geojson"):
        assert (dir1 / name).read_text() == (dir2 / name).read_text()


def test_fixture_scores_all_seven(tmp_path: Path, monkeypatch: object) -> None:
    """With the fixture's close destinations, all hexagons should reach 7/7."""
    import fifteen.pipeline as pipeline

    monkeypatch.setattr(pipeline, "RESULTS_DIR", tmp_path)  # type: ignore[attr-defined]
    result = cmd_run(city="all", offline=False, fixture=True)
    assert result == 0

    for city_key in ("gent", "eindhoven", "leuven"):
        path = tmp_path / f"{city_key}_hex.geojson"
        assert path.exists()
        data = json.loads(path.read_text())
        for feat in data["features"]:
            assert feat["properties"]["score"] == 7
