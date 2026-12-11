"""Data tests for Gent — only run when real data exists."""

from __future__ import annotations

from pathlib import Path

import pytest

DATA_DIR = Path(__file__).resolve().parent.parent.parent / "data"

pytestmark = pytest.mark.data


@pytest.mark.skipif(
    not (DATA_DIR / "gent_network.graphml").exists(),
    reason="Gent network data not downloaded",
)
class TestGentNetwork:
    def test_node_count(self) -> None:
        import osmnx as ox

        g = ox.load_graphml(DATA_DIR / "gent_network.graphml")
        assert g.number_of_nodes() > 20000

    def test_edge_count(self) -> None:
        import osmnx as ox

        g = ox.load_graphml(DATA_DIR / "gent_network.graphml")
        assert g.number_of_edges() > 50000

    def test_all_edges_have_length(self) -> None:
        import osmnx as ox

        g = ox.load_graphml(DATA_DIR / "gent_network.graphml")
        for _, _, d in g.edges(data=True):
            assert "length" in d


@pytest.mark.skipif(
    not (DATA_DIR / "gent_boundary.gpkg").exists(),
    reason="Gent boundary data not downloaded",
)
class TestGentBoundary:
    def test_boundary_area(self) -> None:
        import geopandas as gpd

        b = gpd.read_file(DATA_DIR / "gent_boundary.gpkg")
        bp = b.to_crs("EPSG:32631")
        area_km2 = float(bp.geometry.area.sum()) / 1e6
        assert 100 < area_km2 < 250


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
    (DATA_DIR / f"gent_dest_{c}.gpkg").exists() for c in CATEGORIES
)


@pytest.mark.skipif(not _all_dests_exist, reason="Gent destination data not downloaded")
class TestGentDestinations:
    @pytest.mark.parametrize("category", CATEGORIES)
    def test_destination_count(self, category: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(DATA_DIR / f"gent_dest_{category}.gpkg")
        assert len(gdf) > 0, f"No features for {category}"

    @pytest.mark.parametrize("category", CATEGORIES)
    def test_destination_crs(self, category: str) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(DATA_DIR / f"gent_dest_{category}.gpkg")
        assert gdf.crs is not None
        assert gdf.crs.to_epsg() == 4326

    def test_groceries_minimum(self) -> None:
        import geopandas as gpd

        gdf = gpd.read_file(DATA_DIR / "gent_dest_groceries.gpkg")
        assert len(gdf) > 100
