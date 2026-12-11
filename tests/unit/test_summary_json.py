"""Tests for the site summary.json format and content."""

from __future__ import annotations

import json
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SITE_DATA = PROJECT_ROOT / "site" / "data" / "summary.json"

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


def test_summary_json_exists() -> None:
    assert SITE_DATA.exists()


def test_summary_json_valid() -> None:
    data = json.loads(SITE_DATA.read_text())
    assert "cities" in data
    assert "attribution" in data


def test_all_cities_present() -> None:
    data = json.loads(SITE_DATA.read_text())
    for city in CITIES:
        assert city in data["cities"], f"Missing city: {city}"


def test_city_fields() -> None:
    data = json.loads(SITE_DATA.read_text())
    for city in CITIES:
        c = data["cities"][city]
        assert "n_hex" in c
        assert "mean_score" in c
        assert "share_max_score" in c
        assert isinstance(c["n_hex"], int)
        assert 0 < c["mean_score"] <= 7
        assert 0 < c["share_max_score"] <= 1


def test_categories_present() -> None:
    data = json.loads(SITE_DATA.read_text())
    for city in CITIES:
        c = data["cities"][city]
        assert "categories" in c
        for cat in CATEGORIES:
            assert cat in c["categories"], f"Missing {cat} in {city}"
            assert "share_reachable" in c["categories"][cat]


def test_eindhoven_has_population_data() -> None:
    data = json.loads(SITE_DATA.read_text())
    ehv = data["cities"]["eindhoven"]
    assert "pop_weighted_mean_score" in ehv
    assert ehv["pop_weighted_mean_score"] > 0
