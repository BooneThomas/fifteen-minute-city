# ADR-002: Test Strategy

**Status:** Accepted (Phase 0). Proposed by the builder; owner review pending.

## Context

The project has four kinds of code to test: configuration, pure functions (distance calculations, scoring), the CLI interface, and integration with real OSM data. CI must run without network access.

## Options Considered

### Option A: Four test layers with a `data` marker
- **Unit tests** (`tests/unit/`): config validation, tag matching, geometry rules, speed conversion, scoring. Fast, no I/O.
- **Fixture tests** (`tests/fixture/`): a hand-made graph with 8 nodes and known distances. Verifies correctness against hand-computed answers.
- **Interface tests** (`tests/interface/`): CLI on the fixture — end-to-end without real data.
- **Data tests** (`tests/data/`): checks on real downloaded data. Marked `@pytest.mark.data`, skipped in CI.
- Pros: CI is fast and deterministic; real-data tests catch OSM-specific issues locally.
- Cons: Data tests are not automated in CI.

### Option B: All tests require network or cached data
- Pros: Tests the real pipeline.
- Cons: CI needs Overpass access or cached data in the repo (large); flaky when endpoints are down.

## Decision

Option A. CI runs `pytest -m "not data"`. Coverage threshold is 80% on `src/fifteen/`.

The fixture graph is designed so that every expected distance and score can be computed by hand and written in the test docstring. This makes the correctness argument independent of the library.

## Consequences

- **Positive:** CI is fast (~1 s), deterministic, and never touches the network.
- **Negative:** Data-specific bugs (unexpected OSM tags, projection issues) are only caught locally.
- **Risks:** The fixture may not cover all edge cases in real data. Mitigated by the data tests and the brute-force check in Phase 2.

## When I Would Choose Differently

If the project had CI runners with pre-cached data or a mock Overpass server, running data tests in CI would be better.
