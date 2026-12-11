"""Download OSM data: boundaries, walking networks, and destinations.

Uses osmnx for network and feature downloads. Implements endpoint fallback,
caching, and snapshot metadata as specified in §4.4 of the plan.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import geopandas as gpd
import numpy as np
import osmnx as ox
import shapely
from shapely.geometry import Point

from fifteen.config import AppConfig, CategoryConfig, CityConfig, GeometryConfig, load_config
from fifteen.logs import kv, setup, timed

logger = logging.getLogger("fifteen")

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RESULTS_DIR = PROJECT_ROOT / "results"

USER_AGENT = "fifteen-minute-city/0.1.0 (portfolio project; https://github.com/BooneThomas/fifteen-minute-city)"


def _configure_osmnx(endpoint: str) -> None:
    """Set osmnx settings for downloads."""
    ox.settings.use_cache = True
    ox.settings.cache_folder = str(DATA_DIR / "cache")
    ox.settings.overpass_url = endpoint
    ox.settings.nominatim_url = "https://nominatim.openstreetmap.org/"
    ox.settings.http_user_agent = USER_AGENT
    ox.settings.requests_timeout = 180


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _try_endpoints(
    config: AppConfig,
    func: Any,
    *args: Any,
    **kwargs: Any,
) -> Any:
    """Try each Overpass endpoint with retries and backoff."""
    endpoints = config.parameters.overpass_endpoints
    last_error: Exception | None = None

    for endpoint in endpoints:
        _configure_osmnx(endpoint)
        for attempt in range(3):
            try:
                logger.info(kv(action="try_endpoint", endpoint=endpoint, attempt=attempt + 1))
                result = func(*args, **kwargs)
                logger.info(kv(action="endpoint_success", endpoint=endpoint))
                return result
            except Exception as e:
                last_error = e
                logger.warning(kv(action="endpoint_error", endpoint=endpoint, error=str(e)[:200]))
                if attempt < 2:
                    wait = 2 ** (attempt + 1)
                    time.sleep(wait)

    raise RuntimeError(f"All Overpass endpoints failed. Last error: {last_error}")


def download_boundary(city: CityConfig, config: AppConfig) -> gpd.GeoDataFrame:
    """Download the municipal boundary for a city."""
    with timed(f"boundary_{city.key}"):
        gdf = _try_endpoints(
            config,
            ox.geocode_to_gdf,
            city.osm_query,
        )
    return gdf


def download_network(city: CityConfig, boundary: gpd.GeoDataFrame, config: AppConfig) -> Any:
    """Download the walking network within the buffered boundary."""
    # Buffer the boundary in the projected CRS
    boundary_proj = boundary.to_crs(city.crs)
    buffered_proj = boundary_proj.geometry.buffer(city.buffer_m)
    buffered_wgs84 = gpd.GeoSeries(buffered_proj, crs=city.crs).to_crs("EPSG:4326")
    polygon = buffered_wgs84.union_all()

    with timed(f"network_{city.key}"):
        graph = _try_endpoints(
            config,
            ox.graph_from_polygon,
            polygon,
            network_type=config.parameters.network_type,
            simplify=True,
        )
    return graph


def _build_tag_query(cat: CategoryConfig) -> dict[str, list[str] | str | bool]:
    """Build an osmnx features_from_polygon tag query for a category.

    osmnx.features_from_polygon expects a dict like {"amenity": ["doctors", "clinic"]}
    or {"amenity": True} for all values. We combine tag filters per key.
    """
    combined: dict[str, list[str]] = {}
    for tf in cat.tags:
        if tf.key in combined:
            combined[tf.key].extend(tf.values)
        else:
            combined[tf.key] = list(tf.values)
    # osmnx wants the values as a list (or True for all)
    return {k: v for k, v in combined.items()}


def download_destinations(
    city: CityConfig,
    boundary: gpd.GeoDataFrame,
    config: AppConfig,
) -> dict[str, gpd.GeoDataFrame]:
    """Download destinations for all categories within the buffered boundary."""
    boundary_proj = boundary.to_crs(city.crs)
    buffered_proj = boundary_proj.geometry.buffer(city.buffer_m)
    buffered_wgs84 = gpd.GeoSeries(buffered_proj, crs=city.crs).to_crs("EPSG:4326")
    polygon = buffered_wgs84.union_all()

    results: dict[str, gpd.GeoDataFrame] = {}
    for cat_key in config.category_order:
        cat = config.categories[cat_key]
        tags = _build_tag_query(cat)
        logger.info(
            kv(
                action="download_destinations",
                city=city.key,
                category=cat_key,
            )
        )

        try:
            with timed(f"destinations_{city.key}_{cat_key}"):
                gdf = _try_endpoints(config, ox.features_from_polygon, polygon, tags)
            results[cat_key] = gdf
            logger.info(
                kv(
                    action="destinations_count",
                    city=city.key,
                    category=cat_key,
                    count=len(gdf),
                )
            )
        except Exception as e:
            logger.warning(
                kv(
                    action="destinations_empty",
                    city=city.key,
                    category=cat_key,
                    error=str(e)[:200],
                )
            )
            results[cat_key] = gpd.GeoDataFrame(geometry=[], crs="EPSG:4326")

    return results


def process_destinations(
    raw: gpd.GeoDataFrame,
    cat_key: str,
    geom_config: GeometryConfig,
) -> gpd.GeoDataFrame:
    """Convert raw OSM features to destination points following §4.3 geometry rules.

    - Points stay points.
    - Polygons < large_polygon_ha → centroid.
    - Polygons >= large_polygon_ha → boundary samples every boundary_sample_m.
    """
    if len(raw) == 0:
        return gpd.GeoDataFrame(
            {"category": [], "geometry": [], "source_type": []},
            crs="EPSG:4326",
        )

    points: list[dict[str, Any]] = []
    large_threshold_m2 = geom_config.large_polygon_ha * 10000  # ha to m²

    for _, row in raw.iterrows():
        geom = row.geometry
        if geom is None or not hasattr(geom, "is_empty") or geom.is_empty:
            continue

        if isinstance(geom, Point):
            points.append({"category": cat_key, "geometry": geom, "source_type": "point"})
        elif isinstance(geom, (shapely.geometry.Polygon, shapely.geometry.MultiPolygon)):
            # Compute area in a projected CRS for accurate measurement
            # Use a simple mercator approximation via the centroid latitude
            polys = list(geom.geoms) if isinstance(geom, shapely.geometry.MultiPolygon) else [geom]

            for poly in polys:
                centroid = poly.centroid
                # Rough area in m² using UTM-like scaling
                lat_rad = np.radians(centroid.y)
                m_per_deg_lon = 111320 * np.cos(lat_rad)
                m_per_deg_lat = 110540.0
                # Scale the polygon coords to approximate metres
                coords = np.array(poly.exterior.coords)
                xs = (coords[:, 0] - centroid.x) * m_per_deg_lon
                ys = (coords[:, 1] - centroid.y) * m_per_deg_lat
                area_m2 = abs(float(shapely.geometry.Polygon(zip(xs, ys, strict=False)).area))

                if area_m2 < large_threshold_m2:
                    points.append(
                        {
                            "category": cat_key,
                            "geometry": centroid,
                            "source_type": "centroid",
                        }
                    )
                else:
                    # Sample points along the exterior ring
                    ring = poly.exterior
                    # Convert ring to approximate metres for sampling
                    ring_coords = np.array(ring.coords)
                    ring_m_x = (ring_coords[:, 0] - centroid.x) * m_per_deg_lon
                    ring_m_y = (ring_coords[:, 1] - centroid.y) * m_per_deg_lat
                    ring_m = shapely.geometry.LineString(zip(ring_m_x, ring_m_y, strict=False))
                    length = ring_m.length
                    n_samples = max(1, int(length / geom_config.boundary_sample_m))
                    for i in range(n_samples):
                        frac = i / n_samples
                        pt_m = ring_m.interpolate(frac, normalized=True)
                        # Convert back to WGS84
                        lon = centroid.x + pt_m.x / m_per_deg_lon
                        lat = centroid.y + pt_m.y / m_per_deg_lat
                        points.append(
                            {
                                "category": cat_key,
                                "geometry": Point(lon, lat),
                                "source_type": "boundary_sample",
                            }
                        )
        elif isinstance(geom, shapely.geometry.LineString):
            # Rare; use centroid
            points.append(
                {
                    "category": cat_key,
                    "geometry": geom.centroid,
                    "source_type": "line_centroid",
                }
            )
        # Skip other geometry types

    if not points:
        return gpd.GeoDataFrame(
            {"category": [], "geometry": [], "source_type": []},
            crs="EPSG:4326",
        )

    return gpd.GeoDataFrame(points, crs="EPSG:4326")


def dedupe_destinations(
    gdf: gpd.GeoDataFrame,
    dedupe_m: float,
    crs: str,
) -> gpd.GeoDataFrame:
    """Remove duplicate destinations within dedupe_m of each other."""
    if len(gdf) <= 1:
        return gdf

    projected = gdf.to_crs(crs)
    keep = [True] * len(projected)
    coords = np.array([(g.x, g.y) for g in projected.geometry])

    for i in range(len(coords)):
        if not keep[i]:
            continue
        for j in range(i + 1, len(coords)):
            if not keep[j]:
                continue
            dist = np.sqrt((coords[i][0] - coords[j][0]) ** 2 + (coords[i][1] - coords[j][1]) ** 2)
            if dist < dedupe_m:
                keep[j] = False

    return gdf.loc[gdf.index[keep]].reset_index(drop=True)


def save_snapshot(
    city_key: str,
    boundary_path: Path,
    network_path: Path,
    dest_paths: dict[str, Path],
    endpoint_used: str,
    node_count: int,
    edge_count: int,
    dest_counts: dict[str, int],
) -> dict[str, Any]:
    """Create snapshot metadata for a city download."""
    snapshot: dict[str, Any] = {
        "city": city_key,
        "download_time_utc": datetime.now(UTC).isoformat(),
        "overpass_endpoint": endpoint_used,
        "osmnx_version": ox.__version__,
        "node_count": node_count,
        "edge_count": edge_count,
        "dest_counts": dict(sorted(dest_counts.items())),
        "files": {},
    }

    for label, path in [("boundary", boundary_path), ("network", network_path)]:
        if path.exists():
            snapshot["files"][label] = {
                "path": str(path.relative_to(PROJECT_ROOT)),
                "sha256": _sha256(path),
            }
    for cat_key, path in sorted(dest_paths.items()):
        if path.exists():
            snapshot["files"][f"destinations_{cat_key}"] = {
                "path": str(path.relative_to(PROJECT_ROOT)),
                "sha256": _sha256(path),
            }

    return snapshot


def cmd_download(city_arg: str) -> int:
    """Download OSM data for one or all cities."""
    setup()
    config = load_config()
    cities = _resolve_cities(city_arg, config)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    all_snapshots: list[dict[str, Any]] = []

    for city in cities:
        logger.info(kv(action="download_start", city=city.key))

        # Download boundary
        boundary = download_boundary(city, config)
        boundary_path = DATA_DIR / f"{city.key}_boundary.gpkg"
        boundary.to_file(boundary_path, driver="GPKG")
        logger.info(kv(action="boundary_saved", path=str(boundary_path)))

        # Download network
        graph = download_network(city, boundary, config)
        network_path = DATA_DIR / f"{city.key}_network.graphml"
        ox.save_graphml(graph, network_path)
        node_count = graph.number_of_nodes()
        edge_count = graph.number_of_edges()
        logger.info(kv(action="network_saved", nodes=node_count, edges=edge_count))

        # Download destinations
        raw_dests = download_destinations(city, boundary, config)
        dest_paths: dict[str, Path] = {}
        dest_counts: dict[str, int] = {}
        for cat_key, gdf in raw_dests.items():
            path = DATA_DIR / f"{city.key}_dest_{cat_key}.gpkg"
            if len(gdf) > 0:
                bad_cols = [c for c in gdf.columns if ":" in c and c != "geometry"]
                if bad_cols:
                    gdf = gdf.drop(columns=bad_cols)
                gdf.to_file(path, driver="GPKG")
            dest_paths[cat_key] = path
            dest_counts[cat_key] = len(gdf)

        # Determine which endpoint was used (the last one configured)
        endpoint_used = ox.settings.overpass_url.replace("/interpreter", "")

        snapshot = save_snapshot(
            city.key,
            boundary_path,
            network_path,
            dest_paths,
            endpoint_used,
            node_count,
            edge_count,
            dest_counts,
        )
        all_snapshots.append(snapshot)
        logger.info(kv(action="download_done", city=city.key))

    # Save combined snapshot
    combined = {"snapshots": all_snapshots}
    snapshot_path = DATA_DIR / "snapshot.json"
    snapshot_path.write_text(json.dumps(combined, indent=2, sort_keys=True) + "\n")

    results_snapshot = RESULTS_DIR / "snapshot.json"
    results_snapshot.write_text(json.dumps(combined, indent=2, sort_keys=True) + "\n")

    logger.info(kv(action="snapshot_saved", path=str(snapshot_path)))
    return 0


def cmd_inspect(city_arg: str) -> int:
    """Print data card numbers for one or all cities."""
    setup()
    config = load_config()
    cities = _resolve_cities(city_arg, config)

    for city in cities:
        _inspect_city(city, config)

    return 0


def _resolve_cities(city_arg: str, config: AppConfig) -> list[CityConfig]:
    if city_arg == "all":
        return list(config.cities.values())
    if city_arg not in config.cities:
        available = list(config.cities.keys())
        print(f"Error: unknown city '{city_arg}'. Available: {available}", file=sys.stderr)
        sys.exit(1)
    return [config.cities[city_arg]]


def _inspect_city(city: CityConfig, config: AppConfig) -> None:
    """Print data card numbers for a single city."""
    boundary_path = DATA_DIR / f"{city.key}_boundary.gpkg"
    network_path = DATA_DIR / f"{city.key}_network.graphml"

    if not boundary_path.exists():
        print(f"Error: boundary not found for {city.key}. Run download first.", file=sys.stderr)
        return

    # Boundary area
    boundary = gpd.read_file(boundary_path)
    boundary_proj = boundary.to_crs(city.crs)
    area_km2 = float(boundary_proj.geometry.area.sum()) / 1e6

    print(f"\n=== {city.name} ({city.key}) ===")
    print(f"Boundary area: {area_km2:.2f} km²")

    # Network stats
    if network_path.exists():
        graph = ox.load_graphml(network_path)
        n_nodes = graph.number_of_nodes()
        n_edges = graph.number_of_edges()
        # Total network length
        total_length_km = (
            sum(float(d.get("length", 0)) for _, _, d in graph.edges(data=True)) / 1000
        )
        print(f"Network nodes: {n_nodes}")
        print(f"Network edges: {n_edges}")
        print(f"Total network length: {total_length_km:.1f} km")

    # Destinations per category
    print("\nDestination counts:")
    for cat_key in config.category_order:
        cat = config.categories[cat_key]
        path = DATA_DIR / f"{city.key}_dest_{cat_key}.gpkg"
        if path.exists():
            gdf = gpd.read_file(path)
            count = len(gdf)
            density = count / area_km2 if area_km2 > 0 else 0
            # Geometry type breakdown
            geom_types = gdf.geometry.geom_type.value_counts()
            type_str = ", ".join(f"{t}: {c}" for t, c in sorted(geom_types.items()))
            print(f"  {cat.name} ({cat_key}): {count} features ({density:.1f}/km²) [{type_str}]")
        else:
            print(f"  {cat.name} ({cat_key}): no data file")

    print()
