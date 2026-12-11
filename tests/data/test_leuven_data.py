"""Data tests for Leuven — only run when real data exists."""

from __future__ import annotations

from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

pytestmark = pytest.mark.data


CATEGORIES = [
    "groceries",
    "healthcare",
    "education",
    "green_space",
    "public_transport",
    "culture",
    "sport",
]

_all_dests_exist = all(
    (DATA_DIR / f"leuven_dest_{c}.gpkg").exists() for c in CATEGORIES
)


@pytest.mark.skipif(
    not (DATA_DIR / "leuven_network.graphml").exists(),
    reason="Leuven network data not downloaded",
)
class TestLeuvenNetwork:
    def test_node_count(self) -> None:
        import osmnx as ox

        g = ox.load_graphml(DATA_DIR / "leuven_network.graphml")
        assert g.number_of_nodes() > 5000

    def test_edge_count(self) -> None:
        import osmnx as ox

        g = ox.load_graphml(DATA_DIR / "leuven_network.graphml")
        assert g.number_of_edges() > 10000


@pytest.mark.skipif(not _all_dests_exist, reason="Leuven destination data not downloaded")
class TestLeuvenDestinations:
    @pytest.mark.parametrize("category", CATEGORIES)
    def test_destination_count(self, category: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(DATA_DIR / f"leuven_dest_{category}.gpkg")
        assert len(gdf) > 0, f"No features for {category}"

    @pytest.mark.parametrize("category", CATEGORIES)
    def test_destination_crs(self, category: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(DATA_DIR / f"leuven_dest_{category}.gpkg")
        assert gdf.crs is not None
        assert gdf.crs.to_epsg() == 4326
