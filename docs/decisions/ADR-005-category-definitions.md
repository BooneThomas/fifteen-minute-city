# ADR-005: Category Definitions and Geometry Rules

**Status:** Accepted (Phase 1). Proposed by the builder; owner review pending.

## Context

The 15-minute city concept requires choosing which destination categories to measure. OSM features come as points, lines, and polygons of varying size. A large park (polygon) is not a single point destination — it can be entered from multiple places along its boundary.

## Options Considered

### Option A: Seven broad categories with geometry rules
- Pros: Covers the standard 15-minute city dimensions; geometry rules handle the point-vs-polygon problem consistently.
- Cons: Some categories may have sparse OSM coverage in one country (culture, sport).

### Option B: Fewer, safer categories (groceries, healthcare, transport only)
- Pros: Higher confidence in completeness.
- Cons: Misses the multi-dimensional nature of the concept.

### Option C: Fine-grained subcategories (supermarket vs convenience, GP vs hospital)
- Pros: More precise.
- Cons: Multiplies the analysis; sparse subcategories create noise; harder to compare across countries.

## Decision

**Seven categories** as defined in `config/categories.yaml`:

| Category | Key OSM tags | What counts |
|---|---|---|
| Groceries | `shop=supermarket`, `shop=convenience` | Food retail |
| Healthcare | `amenity=pharmacy`, `amenity=doctors`, `amenity=clinic`, `amenity=hospital` | Primary care access |
| Education | `amenity=school`, `amenity=kindergarten` | Pre-school and primary/secondary |
| Green space | `leisure=park`, `leisure=garden`, `landuse=recreation_ground` | Public green areas |
| Public transport | `highway=bus_stop`, `railway=tram_stop`, `public_transport=stop_position` | Stops, not stations |
| Culture | `amenity=library`, `amenity=community_centre`, `amenity=theatre`, `amenity=cinema` | Cultural facilities |
| Sport | `leisure=sports_centre`, `leisure=pitch`, `leisure=swimming_pool` | Sports facilities |

**Geometry rules** (applied in `process_destinations()`):

1. **Points** stay as points.
2. **Small polygons** (area < 1 ha in projected CRS): replaced by their centroid.
3. **Large polygons** (area >= 1 ha): replaced by sample points every 50 m along the boundary.

This means a 10 ha park generates ~60 entry points, so nodes near any edge of the park get a short distance.

**Deduplication:** public transport stops within 25 m of each other (in projected CRS) are merged to avoid double-counting co-located bus/tram stops.

## Consequences

- **Positive:** Consistent treatment across categories; large parks are reachable from all sides; deduplication reduces noise.
- **Negative:** OSM completeness varies between Belgium and the Netherlands; this is flagged per category in the analysis.
- **Risks:** Tag conventions differ between countries; some features may be missed by the chosen tags.

## When I Would Choose Differently

With more time, I would validate tag coverage against an authoritative dataset (e.g. VDAB for Ghent schools) and add subcategory breakdowns as an optional extension.
