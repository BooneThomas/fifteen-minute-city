"""Cross-city result validation: score ranges, boundaries, CSV consistency."""

from __future__ import annotations

from pathlib import Path

import pytest

RESULTS_DIR = Path(__file__).resolve().parent.parent.parent / "results"
DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

pytestmark = pytest.mark.data

CITIES = ["gent", "eindhoven", "leuven"]
CATEGORIES = [
    "groceries",
    "healthcare",
    "education",
    "green_space",
    "public_transport",
    "culture",
    "sport",
]

_results_exist = all((RESULTS_DIR / f"{c}_hex.geojson").exists() for c in CITIES)


@pytest.mark.skipif(not _results_exist, reason="Result GeoJSON files not present")
class TestResultScores:
    @pytest.mark.parametrize("city", CITIES)
    def test_scores_in_valid_range(self, city: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
        assert (gdf["score"] >= 0).all()
        assert (gdf["score"] <= 7).all()

    @pytest.mark.parametrize("city", CITIES)
    def test_minutes_non_negative(self, city: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
        for cat in CATEGORIES:
            col = f"min_{cat}"
            if col in gdf.columns:
                valid = gdf[col].dropna()
                assert (valid >= 0).all(), f"Negative minutes in {city} {col}"

    @pytest.mark.parametrize("city", CITIES)
    def test_n_nodes_positive(self, city: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
        assert (gdf["n_nodes"] >= 1).all()

    @pytest.mark.parametrize("city", CITIES)
    def test_score_consistent_with_category_minutes(self, city: str) -> None:
        """Score should be close to number of categories within 15 min.

        Exact equality is not expected because scores are computed from
        unrounded minute values, while the GeoJSON stores rounded minutes.
        A value of exactly 15.0 in the GeoJSON could have been 15.001
        pre-rounding (correctly scored as unreachable).
        """
        import geopandas as gpd

        gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
        mismatches = 0
        for _, row in gdf.iterrows():
            recomputed = sum(
                1
                for cat in CATEGORIES
                if row.get(f"min_{cat}") is not None
                and row[f"min_{cat}"] == row[f"min_{cat}"]
                and row[f"min_{cat}"] <= 15.0
            )
            if row["score"] != recomputed:
                assert abs(row["score"] - recomputed) == 1, (
                    f"{city}: score {row['score']} vs recomputed {recomputed} "
                    f"differs by more than 1 (rounding tolerance)"
                )
                mismatches += 1
        assert mismatches < len(gdf) * 0.01, (
            f"{city}: {mismatches} score mismatches (>{len(gdf) * 0.01:.0f} = 1%)"
        )


_boundaries_exist = all((DATA_DIR / f"{c}_boundary.gpkg").exists() for c in CITIES)


@pytest.mark.skipif(
    not (_results_exist and _boundaries_exist),
    reason="Result or boundary files not present",
)
class TestBoundaryContainment:
    @pytest.mark.parametrize("city", CITIES)
    def test_hex_centroids_within_boundary(self, city: str) -> None:
        """All result hex centroids should be within the city boundary."""
        import geopandas as gpd

        gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
        boundary = gpd.read_file(DATA_DIR / f"{city}_boundary.gpkg")
        crs_proj = "EPSG:32631"
        boundary_union = boundary.to_crs(crs_proj).union_all()
        centroids = gdf.to_crs(crs_proj).geometry.centroid
        within = centroids.within(boundary_union)
        pct = within.sum() / len(within) * 100
        assert pct > 95, f"Only {pct:.1f}% of {city} hex centroids within boundary"


_summary_exists = (RESULTS_DIR / "summary.csv").exists()
_category_exists = (RESULTS_DIR / "category_access.csv").exists()


@pytest.mark.skipif(
    not (_summary_exists and _category_exists and _results_exist),
    reason="Summary/category CSV or result files not present",
)
class TestCSVConsistency:
    def test_summary_hex_counts_match(self) -> None:
        import geopandas as gpd
        import pandas as pd

        summary = pd.read_csv(RESULTS_DIR / "summary.csv")
        for _, row in summary.iterrows():
            city = row["city_key"]
            gdf = gpd.read_file(RESULTS_DIR / f"{city}_hex.geojson")
            assert row["n_hex"] == len(gdf), (
                f"{city}: summary says {row['n_hex']} hex but GeoJSON has {len(gdf)}"
            )

    def test_category_access_all_cities_present(self) -> None:
        import pandas as pd

        cat = pd.read_csv(RESULTS_DIR / "category_access.csv")
        for city in CITIES:
            city_cats = cat[cat["city_key"] == city]
            assert len(city_cats) == 7, f"{city} has {len(city_cats)} categories, expected 7"

    def test_share_reachable_valid_range(self) -> None:
        import pandas as pd

        cat = pd.read_csv(RESULTS_DIR / "category_access.csv")
        assert (cat["share_reachable"] >= 0).all()
        assert (cat["share_reachable"] <= 1).all()

    def test_gini_scores_plausible(self) -> None:
        import pandas as pd

        summary = pd.read_csv(RESULTS_DIR / "summary.csv")
        assert "gini_score" in summary.columns
        for _, row in summary.iterrows():
            g = row["gini_score"]
            assert 0 <= g <= 1, f"{row['city_key']}: Gini {g} out of [0, 1]"
            assert g < 0.5, f"{row['city_key']}: Gini {g} unexpectedly high for city scores"

    def test_desert_and_percentiles_present(self) -> None:
        import pandas as pd

        summary = pd.read_csv(RESULTS_DIR / "summary.csv")
        expected = (
            "share_desert",
            "median_score",
            "p10_score",
            "p25_score",
            "p75_score",
            "p90_score",
        )
        for col in expected:
            assert col in summary.columns, f"Missing column: {col}"
        for _, row in summary.iterrows():
            assert 0 <= row["share_desert"] <= 1
            assert 0 <= row["median_score"] <= 7
            assert row["p10_score"] <= row["p25_score"] <= row["p75_score"] <= row["p90_score"]

    def test_all_plots_exist(self) -> None:
        plots_dir = RESULTS_DIR / "plots"
        expected = [
            "score_histogram.png",
            "category_access.png",
            "sensitivity.png",
            "city_comparison.png",
            "gap_heatmap.png",
            "walking_times.png",
            "density_correlation.png",
            "category_radar.png",
            "access_profile.png",
            "equity_curve.png",
            "desert_clusters.png",
        ]
        for name in expected:
            path = plots_dir / name
            assert path.exists(), f"Missing plot: {name}"
            assert path.stat().st_size > 1000, f"Plot too small: {name}"

    def test_site_summary_consistent_with_csv(self) -> None:
        """site/data/summary.json should match results/summary.csv."""
        import json

        import pandas as pd

        site_dir = RESULTS_DIR.parent / "site" / "data"
        summary_json_path = site_dir / "summary.json"
        if not summary_json_path.exists():
            pytest.skip("Site summary.json not present")

        df = pd.read_csv(RESULTS_DIR / "summary.csv")
        summary = json.loads(summary_json_path.read_text())

        for _, row in df.iterrows():
            city_key = row["city_key"]
            assert city_key in summary["cities"]
            site_city = summary["cities"][city_key]
            assert abs(site_city["mean_score"] - row["mean_score"]) < 0.01
            assert abs(site_city["n_hex"] - row["n_hex"]) < 1

    def test_geojson_structure(self) -> None:
        """GeoJSON files have valid FeatureCollection structure."""
        import json

        for city in CITIES:
            path = RESULTS_DIR / f"{city}_hex.geojson"
            data = json.loads(path.read_text())
            assert data["type"] == "FeatureCollection"
            assert "features" in data
            assert len(data["features"]) > 0
            assert "attribution" in data
            feat = data["features"][0]
            assert feat["type"] == "Feature"
            assert "geometry" in feat
            assert feat["geometry"]["type"] == "Polygon"
            assert "properties" in feat
            props = feat["properties"]
            assert "h3" in props
            assert "score" in props
            assert "weight_area" in props
