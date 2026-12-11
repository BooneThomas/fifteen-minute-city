# ADR-001: Language, Stack and Version Pins

**Status:** Accepted (Phase 0). Proposed by the builder; owner review pending.

## Context

The project needs a reproducible Python environment for geospatial analysis. The VM default Python is 3.9.25 (EOL), but the plan specifies 3.12. We need exact version pins so that results are reproducible.

## Options Considered

### Option A: Python 3.12 with exact pins
- Pros: Modern type hints (`X | Y`), latest library features, full plan compliance, all libraries support 3.12 well.
- Cons: Requires installing Python 3.12 via uv (trivial on this VM).

### Option B: Python 3.9 with compatible pins
- Pros: No installation needed.
- Cons: EOL, missing modern syntax, some library versions don't support 3.9 anymore, would need to adjust type hints throughout.

## Decision

Python 3.12.16 installed via `uv python install 3.12`. Exact pins chosen as the newest versions that install together on 2026-12-11:

| Package | Version |
|---|---|
| osmnx | 2.2.0 |
| networkx | 3.7 |
| geopandas | 1.2.1 |
| shapely | 2.2.0 |
| pyproj | 3.8.0 |
| scipy | 1.18.1 |
| h3 | 4.5.1 |
| pandas | 3.1.2 |
| numpy | 2.5.5 |
| pyyaml | 6.0.4 |
| matplotlib | 3.11.2 |
| pytest | 9.2.0 |
| pytest-cov | 7.1.0 |
| hypothesis | 6.170.42 |
| ruff | 0.17.7 |
| mypy | 2.4.1 |
| types-PyYAML | 6.0.12.20261206 |

## Consequences

- **Positive:** Reproducible environment; modern Python features; all tools pass cleanly.
- **Negative:** Requires uv to set up the venv (documented in README).
- **Risks:** A future security patch might not match these exact pins. For a portfolio project this is acceptable.

## When I Would Choose Differently

If the project needed to run on a system where only 3.9 is available and uv/pyenv cannot be used, I would use 3.9 with older pins and `typing_extensions`.
