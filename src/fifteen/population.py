"""Population weighting from official grid data.

Downloads CBS 100 m grid (Netherlands) via PDOK WFS and assigns population
counts to H3 hexagons. Belgian grids (Statbel) are supported when the data
files are available locally but cannot be downloaded programmatically due to
access restrictions.
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

import h3 as h3mod
import pandas as pd

from fifteen.logs import kv

logger = logging.getLogger("fifteen")

CBS_WFS_URL = "https://service.pdok.nl/cbs/vierkantstatistieken100m/2022/wfs/v1_0"
CBS_LAYER = "vierkantstatistieken100m:vierkant_100m"
CBS_LICENCE = "CC-BY 4.0 — Centraal Bureau voor de Statistiek (CBS)"
CBS_CRS = "EPSG:28992"

# Eindhoven approximate bounding box in RD New (EPSG:28992)
CITY_BBOX_RD: dict[str, tuple[float, float, float, float]] = {
    "eindhoven": (155000, 378000, 167000, 390000),
}


def _wfs_get_features(
    bbox: tuple[float, float, float, float],
    page_size: int = 1000,
) -> list[dict[str, Any]]:
    """Fetch CBS grid features from PDOK WFS within a bounding box.

    Paginates automatically since PDOK caps responses at 1000 features.
    """
    import urllib.request

    all_features: list[dict[str, Any]] = []
    start_index = 0

    while True:
        params = (
            f"service=WFS&version=2.0.0&request=GetFeature"
            f"&typeName={CBS_LAYER}"
            f"&outputFormat=application/json"
            f"&srsName={CBS_CRS}"
            f"&bbox={bbox[0]},{bbox[1]},{bbox[2]},{bbox[3]},{CBS_CRS}"
            f"&count={page_size}&startIndex={start_index}"
        )
        url = f"{CBS_WFS_URL}?{params}"

        req = urllib.request.Request(url, headers={"User-Agent": "fifteen-minute-city/0.1"})
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        features: list[dict[str, Any]] = data.get("features", [])
        all_features.extend(features)

        if len(features) < page_size:
            break
        start_index += page_size

    logger.info(kv(action="cbs_wfs_fetched", count=len(all_features), bbox=str(bbox)))
    return all_features


def _rd_to_wgs84(x: float, y: float) -> tuple[float, float]:
    """Convert RD New (EPSG:28992) coordinates to WGS84 lat/lon."""
    from pyproj import Transformer

    transformer = Transformer.from_crs("EPSG:28992", "EPSG:4326", always_xy=True)
    lon, lat = transformer.transform(x, y)
    return lat, lon


def download_cbs_population(city_key: str, out_path: Path) -> int:
    """Download CBS 100m population grid for a Dutch city.

    Returns the number of grid cells saved. Writes a JSON file with
    cell centre coordinates and population counts.
    """
    bbox = CITY_BBOX_RD.get(city_key)
    if bbox is None:
        logger.info(kv(action="cbs_skip", city=city_key, reason="no bbox defined"))
        return 0

    features = _wfs_get_features(bbox)

    rows: list[dict[str, Any]] = []
    for feat in features:
        props = feat.get("properties", {})
        pop = props.get("aantalInwoners", -99997)
        if pop is None or pop < 0:
            continue

        grid_id = props.get("crs28992res100m", "")
        # Parse grid ID: format is E<x/100>N<y/100>
        if grid_id.startswith("E") and "N" in grid_id:
            parts = grid_id[1:].split("N")
            x_rd = float(parts[0]) * 100 + 50
            y_rd = float(parts[1]) * 100 + 50
        else:
            continue

        lat, lon = _rd_to_wgs84(x_rd, y_rd)
        rows.append(
            {
                "grid_id": grid_id,
                "x_rd": x_rd,
                "y_rd": y_rd,
                "lat": lat,
                "lon": lon,
                "population": int(pop),
            }
        )

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(rows, separators=(",", ":")) + "\n")
    logger.info(kv(action="cbs_saved", city=city_key, cells=len(rows), path=str(out_path)))
    return len(rows)


def load_population_grid(path: Path) -> list[dict[str, Any]]:
    """Load a saved population grid JSON file."""
    if not path.exists():
        return []
    result: list[dict[str, Any]] = json.loads(path.read_text())
    return result


def assign_population_to_h3(
    grid: list[dict[str, Any]],
    resolution: int,
) -> dict[str, int]:
    """Assign population counts from grid cells to H3 hexagons.

    Each grid cell's population is assigned to the H3 cell containing
    its centre point. Multiple grid cells mapping to the same H3 cell
    have their populations summed.

    Returns {h3_index: total_population}.
    """
    h3_pop: dict[str, int] = {}
    for cell in grid:
        lat = cell["lat"]
        lon = cell["lon"]
        pop = cell["population"]
        h3_cell = h3mod.latlng_to_cell(lat, lon, resolution)
        h3_pop[h3_cell] = h3_pop.get(h3_cell, 0) + pop

    return h3_pop


def add_population_weight(
    hex_df: pd.DataFrame,
    h3_population: dict[str, int],
) -> pd.DataFrame:
    """Add a population-based weight column to the hexagon DataFrame.

    The weight_population column is normalised to sum to 1.0.
    Hexagons with no population data get weight 0.
    """
    df = hex_df.copy()
    df["population"] = df["h3"].map(h3_population).fillna(0).astype(int)
    total = df["population"].sum()
    if total > 0:
        df["weight_population"] = df["population"].astype(float) / total
    else:
        df["weight_population"] = 1.0 / len(df) if len(df) > 0 else 0.0
    return df


def population_weighted_mean(
    hex_df: pd.DataFrame,
    column: str,
) -> float:
    """Compute population-weighted mean of a column."""
    if "weight_population" not in hex_df.columns:
        return float("nan")
    weights = hex_df["weight_population"]
    values = hex_df[column]
    valid = values.notna() & weights.notna()
    if valid.sum() == 0:
        return float("nan")
    return float((values[valid] * weights[valid]).sum() / weights[valid].sum())


def population_weighted_share(
    hex_df: pd.DataFrame,
    column: str,
    value: Any,
) -> float:
    """Compute population-weighted share of hexagons where column == value."""
    if "weight_population" not in hex_df.columns:
        return float("nan")
    mask = hex_df[column] == value
    weights = hex_df["weight_population"]
    total = weights.sum()
    if total == 0 or math.isnan(total):
        return float("nan")
    return float(weights[mask].sum() / total)


def cmd_download_population(city_arg: str) -> int:
    """CLI entry point for downloading population grids."""
    from fifteen.config import load_config
    from fifteen.logs import setup

    setup()
    config = load_config()
    project_root = Path(__file__).resolve().parent.parent.parent
    data_dir = project_root / "data" / "population"

    if city_arg == "all":
        city_keys = sorted(config.cities.keys())
    elif city_arg in config.cities:
        city_keys = [city_arg]
    else:
        logger.error(kv(action="unknown_city", city=city_arg))
        return 1

    total = 0
    for city_key in city_keys:
        out_path = data_dir / f"{city_key}_population.json"
        n = download_cbs_population(city_key, out_path)
        total += n
        if n == 0:
            logger.info(
                kv(
                    action="population_skip",
                    city=city_key,
                    reason="no CBS grid available (Belgian cities need manual Statbel download)",
                )
            )

    logger.info(kv(action="population_download_done", total_cells=total))
    return 0
