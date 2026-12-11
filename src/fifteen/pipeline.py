"""Pipeline orchestration for the CLI commands.

Connects the modules: osm → network → destinations → access → hexes → export.
"""

from __future__ import annotations

import json
import logging
import math
import sys
from pathlib import Path
from typing import Any

import geopandas as gpd
import osmnx as ox
import pandas as pd

from fifteen.access import nearest_distance_m
from fifteen.config import AppConfig, CityConfig, load_config
from fifteen.destinations import get_source_nodes, snap_to_network
from fifteen.hexes import (
    add_residential_weight,
    aggregate_distances,
    assign_h3,
    compute_scores,
    filter_boundary,
)
from fifteen.logs import kv, setup, timed
from fifteen.network import prepare_network
from fifteen.osm import dedupe_destinations, process_destinations

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"


def _load_city_data(
    city: CityConfig, config: AppConfig
) -> tuple[Any, gpd.GeoDataFrame, dict[str, gpd.GeoDataFrame]]:
    """Load cached data for a city."""
    boundary_path = DATA_DIR / f"{city.key}_boundary.gpkg"
    network_path = DATA_DIR / f"{city.key}_network.graphml"

    if not boundary_path.exists() or not network_path.exists():
        print(f"Error: data not found for {city.key}. Run download first.", file=sys.stderr)
        sys.exit(1)

    boundary = gpd.read_file(boundary_path)
    graph = ox.load_graphml(network_path)

    dests: dict[str, gpd.GeoDataFrame] = {}
    for cat_key in config.category_order:
        path = DATA_DIR / f"{city.key}_dest_{cat_key}.gpkg"
        if path.exists():
            dests[cat_key] = gpd.read_file(path)
        else:
            dests[cat_key] = gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")

    return graph, boundary, dests


def run_city(
    city: CityConfig,
    config: AppConfig,
    graph: Any,
    boundary: gpd.GeoDataFrame,
    raw_dests: dict[str, gpd.GeoDataFrame],
) -> pd.DataFrame:
    """Run the full pipeline for one city. Returns the hexagon DataFrame."""
    params = config.parameters

    # Prepare network
    with timed(f"network_prep_{city.key}"):
        graph_prepared, net_stats = prepare_network(graph, city)

    # Process and snap destinations
    all_distances: dict[str, dict[int, float]] = {}
    snap_stats: dict[str, dict[str, Any]] = {}

    for cat_key in config.category_order:
        raw = raw_dests.get(cat_key, gpd.GeoDataFrame(geometry=[], crs="EPSG:4326"))

        # Process geometry rules
        processed = process_destinations(raw, cat_key, params.geometry)

        # Dedupe (mainly for public transport)
        if cat_key == "public_transport":
            processed = dedupe_destinations(processed, params.geometry.dedupe_m, city.crs)

        # Snap to network
        snapped, stats = snap_to_network(processed, graph_prepared, city, params.geometry, cat_key)
        snap_stats[cat_key] = stats
        source_nodes = get_source_nodes(snapped)

        # Dijkstra
        with timed(f"dijkstra_{city.key}_{cat_key}"):
            distances = nearest_distance_m(
                graph_prepared, source_nodes, cutoff_m=float(params.cutoff_m)
            )
        all_distances[cat_key] = distances

    # Save per-node distances
    _save_distances(city, all_distances, graph_prepared)

    # Assign H3 cells — need WGS84 coordinates
    # osmnx projected graphs still have lat/lon as node attributes
    node_h3 = assign_h3(graph_prepared, params.h3_resolution)

    # Aggregate to hexagons
    hex_df = aggregate_distances(node_h3, all_distances, config.category_order)

    # Score
    hex_df = compute_scores(
        hex_df,
        config.category_order,
        speed_kmh=params.walking_speed_kmh,
        threshold_min=float(params.time_threshold_min),
    )

    # Boundary filter
    hex_df, n_excluded = filter_boundary(hex_df, boundary)

    # Residential weight (simple version: use n_nodes as a proxy for now)
    # In Phase 3 this will be replaced with actual building counts
    hex_df = add_residential_weight(hex_df)

    logger.info(
        kv(
            action="city_done",
            city=city.key,
            hexagons=len(hex_df),
            excluded=n_excluded,
        )
    )

    return hex_df


def _save_distances(
    city: CityConfig,
    distances: dict[str, dict[int, float]],
    graph: Any,
) -> None:
    """Save per-node distances as a parquet file."""
    nodes = sorted(graph.nodes())
    data: dict[str, list[float]] = {"node_id": [float(n) for n in nodes]}
    for cat_key, dists in sorted(distances.items()):
        data[f"distance_m_{cat_key}"] = [dists.get(n, math.inf) for n in nodes]

    df = pd.DataFrame(data)
    path = DATA_DIR / f"{city.key}_distances.parquet"
    df.to_parquet(path, index=False)
    logger.info(kv(action="distances_saved", city=city.key, path=str(path)))


def cmd_run(city: str, offline: bool, fixture: bool) -> int:
    """Run the accessibility pipeline."""
    setup()
    config = load_config()

    if fixture:
        return _run_fixture(config)

    cities = _resolve_cities(city, config)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    for city_cfg in cities:
        logger.info(kv(action="run_start", city=city_cfg.key))
        graph, boundary, raw_dests = _load_city_data(city_cfg, config)
        hex_df = run_city(city_cfg, config, graph, boundary, raw_dests)
        _export_city_geojson(city_cfg, hex_df, config)

    return 0


def _run_fixture(config: AppConfig) -> int:
    """Run the pipeline on the hand-made fixture graph.

    Builds an 8-node graph with destinations at known positions, runs
    Dijkstra, aggregates to H3, scores, and writes GeoJSON labelled
    as fixture data. The output lets the map site work before real
    OSM data is available.
    """
    import h3 as h3mod

    logger.info("Running on fixture data")
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    graph = _build_fixture_graph()
    categories = config.category_order
    params = config.parameters

    # Destinations: place at least one per category at specific nodes
    dest_map: dict[str, set[int]] = {
        "groceries": {2},
        "healthcare": {4},
        "education": {6},
        "green_space": {1},
        "public_transport": {3, 5},
        "culture": {8},
        "sport": {7},
    }

    all_distances: dict[str, dict[int, float]] = {}
    for cat_key in categories:
        sources = dest_map.get(cat_key, set())
        distances = nearest_distance_m(graph, sources, cutoff_m=float(params.cutoff_m))
        all_distances[cat_key] = distances

    from fifteen.hexes import aggregate_distances, assign_h3, compute_scores

    node_h3 = assign_h3(graph, params.h3_resolution)
    hex_df = aggregate_distances(node_h3, all_distances, categories)
    hex_df = compute_scores(
        hex_df,
        categories,
        speed_kmh=params.walking_speed_kmh,
        threshold_min=float(params.time_threshold_min),
    )

    from fifteen.hexes import add_residential_weight

    hex_df = add_residential_weight(hex_df)

    # Export as GeoJSON for the "fixture" city
    _export_fixture_geojson(hex_df, config, h3mod)
    logger.info(kv(action="fixture_done", hexagons=len(hex_df)))
    return 0


def _build_fixture_graph() -> Any:
    """Build the 8-node hand-made fixture graph (same as tests)."""
    import networkx as nx

    g = nx.Graph()
    nodes = {
        1: {"x": 0, "y": 0, "lat": 51.0500, "lon": 3.7200},
        2: {"x": 80, "y": 0, "lat": 51.0500, "lon": 3.7211},
        3: {"x": 240, "y": 0, "lat": 51.0500, "lon": 3.7234},
        4: {"x": 480, "y": 0, "lat": 51.0500, "lon": 3.7268},
        5: {"x": 0, "y": -120, "lat": 51.0489, "lon": 3.7200},
        6: {"x": 160, "y": -120, "lat": 51.0489, "lon": 3.7223},
        7: {"x": 240, "y": -200, "lat": 51.0482, "lon": 3.7234},
        8: {"x": 320, "y": -200, "lat": 51.0482, "lon": 3.7246},
    }
    for nid, attrs in nodes.items():
        g.add_node(nid, **attrs)

    for u, v, length in [
        (1, 2, 80),
        (2, 3, 160),
        (3, 4, 240),
        (1, 5, 120),
        (5, 6, 160),
        (3, 7, 200),
        (7, 8, 80),
    ]:
        g.add_edge(u, v, length=length)
    return g


def _export_fixture_geojson(hex_df: pd.DataFrame, config: AppConfig, h3mod: Any) -> None:
    """Write fixture GeoJSON for each configured city key (labelled as fixture)."""
    features = []
    for _, row in hex_df.iterrows():
        boundary = h3mod.cell_to_boundary(row["h3"])
        coords = [(lng, lat) for lat, lng in boundary]
        coords.append(coords[0])

        props: dict[str, Any] = {
            "h3": row["h3"],
            "score": int(row["score"]),
            "n_nodes": int(row["n_nodes"]),
            "weight_area": round(float(row["weight_area"]), 6),
            "weight_residential": round(float(row["weight_residential"]), 6),
        }
        for cat_key in config.category_order:
            min_col = f"min_{cat_key}"
            if min_col in row and row[min_col] is not None:
                val = float(row[min_col])
                props[min_col] = round(val, 2) if not math.isnan(val) else None
            else:
                props[min_col] = None

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[(round(x, 5), round(y, 5)) for x, y in coords]],
            },
            "properties": props,
        }
        features.append(feature)

    features.sort(key=lambda f: str(f["properties"]["h3"]))  # type: ignore[index]

    geojson: dict[str, Any] = {
        "type": "FeatureCollection",
        "attribution": (
            "FIXTURE DATA — not a real city. Data: OpenStreetMap contributors (ODbL 1.0)"
        ),
        "fixture": True,
        "features": features,
    }

    # Write for all configured cities (so the map shows something for each tab)
    for city_key in sorted(config.cities.keys()):
        path = RESULTS_DIR / f"{city_key}_hex.geojson"
        path.write_text(json.dumps(geojson, separators=(",", ":"), sort_keys=False) + "\n")
        logger.info(kv(action="fixture_geojson_exported", city=city_key, hexagons=len(features)))


def _export_city_geojson(city: CityConfig, hex_df: pd.DataFrame, config: AppConfig) -> None:
    """Export hexagon results as GeoJSON."""
    import h3

    features = []
    for _, row in hex_df.iterrows():
        # Get hexagon boundary
        boundary = h3.cell_to_boundary(row["h3"])
        # h3 returns (lat, lng) pairs; GeoJSON needs (lng, lat)
        coords = [(lng, lat) for lat, lng in boundary]
        coords.append(coords[0])  # close the ring

        props: dict[str, Any] = {
            "h3": row["h3"],
            "score": int(row["score"]),
            "n_nodes": int(row["n_nodes"]),
            "weight_area": round(float(row["weight_area"]), 6),
            "weight_residential": round(float(row["weight_residential"]), 6),
        }
        for cat_key in config.category_order:
            min_col = f"min_{cat_key}"
            if (
                min_col in row
                and row[min_col] is not None
                and not (isinstance(row[min_col], float) and math.isnan(row[min_col]))
            ):
                props[min_col] = round(float(row[min_col]), 2)
            else:
                props[min_col] = None

        feature = {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[(round(x, 5), round(y, 5)) for x, y in coords]],
            },
            "properties": props,
        }
        features.append(feature)

    # Sort features by h3 index for deterministic output
    features.sort(key=lambda f: str(f["properties"]["h3"]))  # type: ignore[index]

    # Load snapshot if available
    snapshot_path = DATA_DIR / "snapshot.json"
    snapshot = {}
    if snapshot_path.exists():
        snapshot = json.loads(snapshot_path.read_text())

    geojson = {
        "type": "FeatureCollection",
        "attribution": "Data: OpenStreetMap contributors (ODbL 1.0)",
        "snapshot": snapshot,
        "features": features,
    }

    path = RESULTS_DIR / f"{city.key}_hex.geojson"
    path.write_text(json.dumps(geojson, separators=(",", ":"), sort_keys=False) + "\n")
    logger.info(kv(action="geojson_exported", city=city.key, hexagons=len(features)))


def _resolve_cities(city_arg: str, config: AppConfig) -> list[CityConfig]:
    if city_arg == "all":
        return list(config.cities.values())
    if city_arg not in config.cities:
        available = list(config.cities.keys())
        print(f"Error: unknown city '{city_arg}'. Available: {available}", file=sys.stderr)
        sys.exit(1)
    return [config.cities[city_arg]]


def cmd_analyse() -> int:
    """Compute summaries and sensitivity analysis."""
    setup()
    config = load_config()
    from fifteen.analysis import run_analysis

    return run_analysis(config)
