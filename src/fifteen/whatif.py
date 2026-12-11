"""What-if analysis: add a hypothetical destination and measure impact.

Given coordinates and a category, computes how many hexagons would improve
their score if a new destination of that category were placed there.
"""

from __future__ import annotations

import json
import logging
import math
from pathlib import Path
from typing import Any

from fifteen.access import nearest_distance_m
from fifteen.logs import kv

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
RESULTS_DIR = PROJECT_ROOT / "results"


def find_nearest_node(graph: Any, lat: float, lng: float) -> int | None:
    """Find the graph node closest to (lat, lng) in WGS84."""
    best_node = None
    best_dist = float("inf")
    for node_id, node_data in graph.nodes(data=True):
        node_lat = float(node_data.get("lat") or node_data["y"])
        node_lng = float(node_data.get("lon") or node_data["x"])
        d = math.sqrt((node_lat - lat) ** 2 + (node_lng - lng) ** 2)
        if d < best_dist:
            best_dist = d
            best_node = int(node_id)
    return best_node


def what_if(
    geojson_path: Path,
    graph: Any,
    category: str,
    lat: float,
    lng: float,
    speed_kmh: float,
    threshold_min: float,
    h3_resolution: int = 9,
) -> dict[str, Any]:
    """Measure the impact of adding a destination at (lat, lng).

    Runs Dijkstra from the new destination, converts to minutes,
    and checks each hexagon: if the category was not reachable before
    and the new distance puts it within threshold, the hexagon improves.
    """
    from fifteen.hexes import assign_h3

    with open(geojson_path) as f:
        data = json.load(f)

    features = data["features"]
    if not features:
        return {"improved_hexagons": 0, "total_hexagons": 0}

    nearest_node = find_nearest_node(graph, lat, lng)
    if nearest_node is None:
        return {"improved_hexagons": 0, "total_hexagons": 0}

    # Dijkstra from the new destination
    new_dists = nearest_distance_m(graph, {nearest_node}, cutoff_m=2000.0)

    # Map nodes to H3 cells
    node_h3 = assign_h3(graph, h3_resolution)

    # Compute per-hexagon minimum new distance (in minutes)
    cell_new_min: dict[str, float] = {}
    for node_id, cell in node_h3.items():
        d = new_dists.get(node_id, math.inf)
        if not math.isinf(d):
            minutes = d / (speed_kmh * 1000 / 60)
            if cell not in cell_new_min or minutes < cell_new_min[cell]:
                cell_new_min[cell] = minutes

    # Check each hexagon
    min_col = f"min_{category}"
    improved = 0
    old_access = 0
    new_access = 0

    for feat in features:
        props = feat["properties"]
        h3_id = props.get("h3", "")
        old_min = props.get(min_col)
        old_reachable = old_min is not None and old_min <= threshold_min

        if old_reachable:
            old_access += 1

        new_min = cell_new_min.get(h3_id)
        new_reachable = old_reachable or (new_min is not None and new_min <= threshold_min)

        if new_reachable:
            new_access += 1

        if new_reachable and not old_reachable:
            improved += 1

    old_scores = [feat["properties"].get("score", 0) for feat in features]
    old_mean = sum(old_scores) / len(old_scores) if old_scores else 0.0

    new_scores = []
    for feat in features:
        props = feat["properties"]
        h3_id = props.get("h3", "")
        old_min = props.get(min_col)
        old_reachable = old_min is not None and old_min <= threshold_min
        new_min = cell_new_min.get(h3_id)
        gained = (not old_reachable) and (
            new_min is not None and new_min <= threshold_min
        )
        new_scores.append(props.get("score", 0) + (1 if gained else 0))
    new_mean = sum(new_scores) / len(new_scores) if new_scores else 0.0

    result = {
        "improved_hexagons": improved,
        "total_hexagons": len(features),
        "old_category_access": old_access,
        "new_category_access": new_access,
        "old_mean_score": round(old_mean, 2),
        "new_mean_score": round(new_mean, 2),
        "delta_mean_score": round(new_mean - old_mean, 3),
        "category": category,
        "location": {"lat": lat, "lng": lng},
        "nearest_node": nearest_node,
    }
    logger.info(kv(action="what_if_done", improved=improved, total=len(features)))
    return result


def cmd_whatif(
    city_key: str,
    category: str,
    lat: float,
    lng: float,
    speed_kmh: float = 4.8,
    threshold_min: float = 15.0,
) -> dict[str, Any]:
    """Run what-if on real city data."""
    import osmnx as ox

    from fifteen.config import load_config

    config = load_config()
    if city_key not in config.cities:
        return {"error": f"Unknown city: {city_key}"}

    data_dir = PROJECT_ROOT / "data"
    network_path = data_dir / f"{city_key}_network.graphml"
    geojson_path = RESULTS_DIR / f"{city_key}_hex.geojson"

    if not network_path.exists():
        logger.warning(f"No network data for {city_key}. Run download first.")
        return {"error": f"No network data for {city_key}"}
    if not geojson_path.exists():
        logger.warning(f"No results for {city_key}. Run pipeline first.")
        return {"error": f"No results for {city_key}"}

    graph = ox.load_graphml(network_path)
    graph_undir = graph.to_undirected()

    return what_if(geojson_path, graph_undir, category, lat, lng, speed_kmh, threshold_min)


def what_if_fixture(
    category: str = "education",
    lat: float = 51.0489,
    lng: float = 3.7250,
    speed_kmh: float = 4.8,
    threshold_min: float = 15.0,
) -> dict[str, Any]:
    """Run what-if on the fixture graph with a specified new destination."""
    from fifteen.pipeline import _build_fixture_graph

    graph = _build_fixture_graph()
    geojson_path = RESULTS_DIR / "gent_hex.geojson"

    if not geojson_path.exists():
        logger.warning("No GeoJSON found. Run the fixture pipeline first.")
        return {"error": "No data"}

    return what_if(geojson_path, graph, category, lat, lng, speed_kmh, threshold_min)
