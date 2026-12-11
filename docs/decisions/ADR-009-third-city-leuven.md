# ADR-009: Third city — Leuven

**Status:** Accepted (Phase X3). Proposed by the builder; owner review pending.

## Context

The plan asks for a third city added through config only (X3), to demonstrate that the pipeline generalises beyond the original two cities.

## Options Considered

1. **Leuven** — Belgian university city between Ghent and Eindhoven; UTM 31N applies; similar size.
2. **Utrecht** — Dutch city; also in UTM 31N; would add a second NL comparison.

## Decision

Leuven. It is in the same CRS (EPSG:32631), close to the Eindhoven–Brainport region, and relevant to the owner's academic context (Fontys, Flanders–Brabant corridor). The only change needed was adding six lines to `config/cities.yaml` and a button in the map HTML — no Python code changes.

## Consequences

- The pipeline, map, and analysis all support Leuven with no code changes.
- When Overpass recovers, `python -m fifteen download --city leuven` downloads the data.
- The fixture pipeline generates identical data for all three cities (since they share the fixture graph).

## When I Would Choose Differently

If the goal were to compare Belgium and the Netherlands, Utrecht would add a second Dutch city. If the CRS needed changing, a city outside UTM 31N would need a config update.
