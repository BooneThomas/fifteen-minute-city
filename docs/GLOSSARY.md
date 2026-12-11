# Glossary

Terms used in this project, with examples from the codebase.

**15-minute city** — An urban-planning concept: everyday needs (groceries, healthcare, schools, parks, transit, culture, sport) should be reachable within a 15-minute walk from home. This project measures that for Ghent and Eindhoven.

**CRS (Coordinate Reference System)** — A system that maps coordinates to locations on Earth. This project uses EPSG:4326 (WGS84, latitude/longitude in degrees) for input/output and EPSG:32631 (UTM zone 31N, metres) for distance calculations.

**H3** — Uber's hierarchical hexagonal grid system. At resolution 9 (used here), each hexagon covers about 0.1 km². H3 cells are identified by a 64-bit integer. Used in `hexes.py`.

**ODbL (Open Database License)** — The licence of OpenStreetMap data. Requires attribution: "© OpenStreetMap contributors". The project uses ODbL-licensed data throughout.

**OSM (OpenStreetMap)** — A collaborative, open-data map of the world. All geographic data in this project comes from OSM via the Overpass API.

**Overpass API** — A read-only API to query OpenStreetMap data. Used via osmnx to download walking networks and destination features. Three endpoints are configured as fallbacks.

**UTM (Universal Transverse Mercator)** — A map projection that divides the world into 60 zones. Zone 31N covers both Ghent and Eindhoven (0°–6° E). Working in UTM gives distances in metres, which is essential for routing and buffer calculations.
