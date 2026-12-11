# Glossary

Terms used in this project, with examples from the codebase.

**15-minute city** — An urban-planning concept: everyday needs (groceries, healthcare, schools, parks, transit, culture, sport) should be reachable within a 15-minute walk from home. This project measures that for Ghent, Eindhoven and Leuven.

**CRS (Coordinate Reference System)** — A system that maps coordinates to locations on Earth. This project uses EPSG:4326 (WGS84, latitude/longitude in degrees) for input/output and EPSG:32631 (UTM zone 31N, metres) for distance calculations.

**H3** — Uber's hierarchical hexagonal grid system. At resolution 9 (used here), each hexagon covers about 0.1 km². H3 cells are identified by a 64-bit integer. Used in `hexes.py`.

**ODbL (Open Database License)** — The licence of OpenStreetMap data. Requires attribution: "© OpenStreetMap contributors". The project uses ODbL-licensed data throughout.

**OSM (OpenStreetMap)** — A collaborative, open-data map of the world. All geographic data in this project comes from OSM via the Overpass API.

**Overpass API** — A read-only API to query OpenStreetMap data. Used via osmnx to download walking networks and destination features. Three endpoints are configured as fallbacks.

**UTM (Universal Transverse Mercator)** — A map projection that divides the world into 60 zones. Zone 31N covers Ghent, Eindhoven and Leuven (0°–6° E). Working in UTM gives distances in metres, which is essential for routing and buffer calculations.

**Connected component** — A set of nodes in a graph where every node can be reached from every other. The walking network may have disconnected islands; the pipeline keeps only the largest weakly connected component to avoid unreachable pockets.

**Cutoff** — Maximum distance (in metres) for the Dijkstra search. Nodes beyond the cutoff get distance `inf`. Set to 2,000 m in this project (25 minutes at 4.8 km/h), which is well above the 15-minute threshold.

**Dijkstra's algorithm** — A shortest-path algorithm for graphs with non-negative edge weights. The multi-source variant starts from all source nodes at once and finds, for every other node, the distance to the nearest source. Used in `access.py`.

**Desert share** — The fraction of hexagons with a score of 2 or below. These are areas where residents can walk to at most 2 of the 7 essential categories within 15 minutes. Leuven: 8.8%, Eindhoven: 15.0%, Ghent: 19.7%.

**Edge effect** — Destinations just outside the study area boundary can be closer than the nearest destination inside it. The 1,500 m buffer around the boundary mitigates this.

**Gap analysis** — For each city, counts how many non-full-score hexagons are missing each category. Identifies the highest-impact targets for new facilities: culture (687 hex) in Ghent, healthcare (386) in Eindhoven, groceries (159) in Leuven.

**Gini coefficient** — A measure of inequality ranging from 0 (perfectly equal) to 1 (maximum inequality). Applied to the score distribution across hexagons: Leuven 0.168, Eindhoven 0.214, Ghent 0.262. Smaller, more compact cities distribute access more evenly.

**Hexagon** — The spatial unit for reporting results. Each H3 cell at resolution 9 covers about 0.1 km² and contains a varying number of street-network nodes. The score of a hexagon is the median of its nodes' scores.

**Median** — The middle value when sorted. Used instead of the mean to aggregate per-node distances within a hexagon, because it is robust to outlier nodes near the hexagon boundary.

**Multi-source shortest path** — A Dijkstra run seeded from multiple source nodes simultaneously. Returns, for each node in the graph, the distance to the nearest source. This is how "distance to the nearest supermarket" is computed for all nodes at once.

**Node (network)** — An intersection or end point in the walking network graph. The OSM walking network for a city typically has 10,000–50,000 nodes.

**OSM tag** — A key=value pair describing a feature in OpenStreetMap. For example, `shop=supermarket` marks a supermarket. Tags are the basis for filtering destinations into the seven categories.

**Projection** — The mathematical transformation from a curved surface (the Earth) to a flat plane (the map). Different projections preserve different properties; UTM preserves distances locally, which is why it is used for routing.

**Proxy (residential)** — An approximation used in place of real population data. This project uses the number of network nodes per hexagon as a proxy for residential density, since areas with more streets tend to have more homes.

**Resolution (H3)** — The level of detail in the H3 grid. Higher resolution means smaller cells. Resolution 9 (≈ 0.1 km²) is a good balance between detail and noise for a city-level analysis.

**Sensitivity analysis** — Testing how the result changes when input assumptions are varied. This project varies walking speed (4.0, 4.8, 5.0 km/h), time threshold (10, 15, 20 min), and border buffer (0, 1500 m).

**Snap distance** — The straight-line distance from a destination's true location to the nearest network node. Large snap distances (> 200 m) usually indicate a destination in an area with few mapped streets.

**Way** — An ordered list of nodes in OpenStreetMap, used to represent streets, paths, and building outlines. The walking network is built from ways tagged as walkable.

**Relation** — A grouping of nodes and ways in OpenStreetMap. Used for complex features like multipolygon buildings or public transport routes.

**GeoJSON** — A JSON-based format for encoding geographic features. The project exports hexagon results as GeoJSON files (`results/<city>_hex.geojson`) for use in the Leaflet map.

**Fixture** — A hand-made test dataset (8 nodes, 7 edges) used when real OSM data is unavailable. All fixture results are labelled prominently throughout the project.

**What-if analysis** — A scenario tool: add a hypothetical destination at given coordinates and measure how many hexagons would gain access to that category. Implemented in `whatif.py`.

**Leaflet** — An open-source JavaScript library for interactive maps. The project vendors Leaflet 1.9.4 (BSD-2-Clause) in `site/vendor/leaflet/` to avoid CDN dependencies.

**ADR (Architecture Decision Record)** — A short document recording a design decision, its context, alternatives considered, and the rationale for the choice. This project has 11 ADRs in `docs/decisions/`.

**CBS (Centraal Bureau voor de Statistiek)** — The national statistics office of the Netherlands. The project uses the CBS 100 m population grid (Vierkantstatistieken 2022, CC-BY 4.0) for population-weighted accessibility scores in Eindhoven.

**PDOK (Publieke Dienstverlening Op de Kaart)** — A Dutch government platform providing geographic web services. The project downloads CBS population data via the PDOK WFS endpoint.

**WFS (Web Feature Service)** — An OGC standard for requesting geographic features over HTTP. Used to download CBS population grid cells programmatically.

**Statbel** — The Belgian federal statistical office. Publishes population grids, but the web portal requires manual download (not machine-accessible). Belgian cities use the residential proxy until Statbel data is provided.

**Area weighting** — Giving each hexagon equal weight, regardless of population or network density. The simplest aggregation method: mean score = sum of all hexagon scores / number of hexagons. Reported alongside population-weighted and proxy-weighted results for comparison.

**Population weighting** — Weighting hexagon scores by the number of inhabitants rather than by area or network node count. Gives a fairer picture of how many people benefit from walkability. Implemented in `population.py`.

**Centre–periphery gradient** — The difference in mean score between inner hexagons (above-median node density) and outer hexagons (below-median). Measures how sharply access declines at the edge of the city. Ghent has the steepest gradient (2.48 points).

**Validate** — The `python -m fifteen validate` command that checks result integrity: score ranges, non-negative walking times, attribution presence, and CSV–GeoJSON consistency.

**Walkability index** — A composite score (0–100) combining coverage (50%, mean score / max), equity (30%, 1 − Gini), and inclusion (20%, 1 − desert share). Leuven scores highest (82.9), followed by Eindhoven (78.3) and Ghent (72.9).

**Near miss** — A hexagon where at least one category's walking time exceeds the threshold by at most 2 minutes (the `margin_min` parameter). These represent low-hanging fruit for policy interventions. See `analysis.near_miss_analysis()`.

**Moran's I** — A measure of spatial autocorrelation: +1 means similar values cluster together, 0 means random, −1 means dissimilar values are adjacent. All three cities have I > 0.7, confirming that scores cluster spatially. Computed using H3 ring-1 neighbours as the weight matrix. See `analysis.morans_i()`.

**Priority areas** — The most underserved hexagons ranked by ascending score and descending missing-category count. Useful for urban planners to identify where new facilities would have the greatest impact. See `python -m fifteen priorities --city gent`.

**Score stability** — The fraction of hexagons whose score stays the same when the walking-time threshold changes by ±1 minute (e.g. 14–16 min instead of 15 min). About 75% of hexagons are stable across all three cities, confirming that results are robust to small threshold changes. See `analysis.score_stability()`.

**Desert cluster** — A connected group of desert hexagons (score ≤ 2) found by graph traversal over H3 adjacency. Ghent has 50 clusters (largest 47 hex), Eindhoven 24 (largest 78 hex), Leuven 10 (largest 12 hex). Large clusters represent concentrated underserved areas where a single new facility could have outsized impact. See `analysis.desert_clusters()`.
