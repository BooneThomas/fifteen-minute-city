"""Tests for the map site: no forbidden URLs, valid structure."""

from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
SITE_DIR = PROJECT_ROOT / "site"


def test_no_absolute_urls_except_allowed() -> None:
    """No absolute URLs in site files except OSM tiles and attribution."""
    allowed = {
        "https://tile.openstreetmap.org",
        "https://www.openstreetmap.org/copyright",
        "https://github.com/BooneThomas/fifteen-minute-city",
    }

    url_pattern = re.compile(r'https?://[^\s"\'<>]+')

    for path in SITE_DIR.rglob("*"):
        if path.is_dir() or path.suffix in (".js", ".css", ".png", ".ico"):
            if path.suffix == ".js" and path.name not in ("leaflet.js",):
                pass  # check .js files except vendored leaflet
            elif path.suffix == ".js":
                continue
            else:
                continue

        if path.name == "leaflet.css":
            continue

        if path.suffix in (".geojson", ".json", ".svg"):
            continue

        text = path.read_text(errors="ignore")
        for match in url_pattern.finditer(text):
            url = match.group()
            if not any(url.startswith(a) for a in allowed):
                raise AssertionError(f"Forbidden URL in {path.name}: {url}")


def test_site_html_loads_vendored_leaflet() -> None:
    """index.html references local vendored leaflet, not a CDN."""
    html = (SITE_DIR / "index.html").read_text()
    assert "vendor/leaflet/leaflet.js" in html
    assert "vendor/leaflet/leaflet.css" in html
    assert "cdn" not in html.lower()


def test_site_html_has_attribution() -> None:
    """The site includes OSM attribution."""
    html = (SITE_DIR / "index.html").read_text()
    assert "OpenStreetMap" in html
    assert "ODbL" in html


def test_site_html_has_limitations() -> None:
    """The limitations box is in the page (always visible per plan)."""
    html = (SITE_DIR / "index.html").read_text()
    assert "Limitations" in html
    assert "missing destinations" in html.lower() or "Missing destinations" in html
