# Build Log

## Phase 0: Setup and environment

### Decisions at the Start
- Python 3.12 installed via uv (the VM default is 3.9, which is too old for the type hints and libraries used).
- Exact version pins chosen as the newest versions that install together on Python 3.12 (see ADR-001).
- Test strategy: four layers (unit, fixture, interface, data); fixture and unit tests run in CI, data tests require downloaded OSM data (see ADR-002).

### What Was Built
- Project structure with `src/fifteen/` layout, editable install.
- Configuration system: three YAML files (`cities.yaml`, `categories.yaml`, `parameters.yaml`) loaded and validated by `config.py`.
- CLI skeleton: `python -m fifteen` with subcommands `download`, `inspect`, `run`, `analyse`, `export-site`.
- CI workflow: ruff check, ruff format, mypy, pytest (no network).
- `.gitignore` covering data, venv, caches, IDE files, `.claude/`.
- Doc templates and this build log.

### How It Works
The CLI uses argparse with subcommands. Each subcommand maps to a function in the appropriate module. `--help` works immediately; the actual pipeline functions are stubs that will be implemented in later phases.

Configuration is loaded from YAML files in `config/`. The `load_config()` function validates all required fields and returns typed dataclasses. This keeps magic numbers out of the code and makes the analysis reproducible: change a parameter in YAML, rerun the pipeline.

### Key Files
- `pyproject.toml` — package definition, exact pins, tool config
- `src/fifteen/__main__.py` — CLI entry point
- `src/fifteen/config.py` — config loading and validation
- `config/*.yaml` — all parameters, cities, categories
- `.github/workflows/ci.yml` — CI pipeline
- `tests/unit/test_config.py` — config validation tests
- `tests/unit/test_cli.py` — CLI tests

### Code Explained
- **Why YAML and not code for config?** Categories and parameters change during exploration (Phase 1 adjusts tags); YAML diffs are readable in git; the same file drives the pipeline and the docs.
- **Why typed dataclasses?** Catch missing fields at load time, not deep in the pipeline. Frozen dataclasses prevent accidental mutation.
- **Why `from __future__ import annotations`?** Deferred evaluation lets us use `X | Y` syntax on Python 3.12 without issues and keeps the import overhead low.

### Results
```
$ python -m fifteen --help
# prints all subcommands (see output above)

$ pytest -m "not data" -x -q
12 passed in 0.17s

$ ruff check . && ruff format --check . && mypy src
All checks passed!
24 files already formatted
Success: no issues found in 13 source files
```

### Deviations From the Plan
None.

### Problems Met and Solutions
- `overpass.kumi.systems` and `overpass.private.coffee` returned 500 at check time. Only `overpass-api.de` is available. Recorded in `docs/ENVIRONMENT.md`.
- mypy required `types-PyYAML` stubs; added to dev dependencies.

### Not Verified Here
- CI has not been run on GitHub (requires a push; this is the first commit).
- The Overpass endpoints may change status; recorded at 03:12 CET.

### Found and NOT Removed
None.

### How to Run / Test
```bash
# Install
uv venv --python 3.12 .venv
source .venv/bin/activate
pip install -e ".[dev]"

# Check
ruff check . && ruff format --check . && mypy src
pytest -m "not data" -x -q
```

### Owner Check — 5 Questions

**1. Why are categories and parameters in YAML files instead of in the code?**
So that the analysis is reproducible and transparent. Changing a walking speed or adding a tag does not require touching Python code. YAML diffs are readable in git, and the same config file drives the pipeline and the documentation. The seven categories and their OSM tags, the walking speed (4.8 km/h), and the sensitivity grid are all in `config/`.

**2. Why does CI never touch the network, and how are real-data tests skipped?**
CI runs `pytest -m "not data"`. Tests that need downloaded OSM data are marked `@pytest.mark.data`; they are excluded in CI where no network access is available. This keeps CI fast and deterministic. Real-data tests run locally after downloading.

**3. Which Overpass endpoints are reachable, and what happens if none is?**
At 03:12 CET, only `overpass-api.de` returned 200. The other two (`kumi.systems`, `private.coffee`) returned 500. The pipeline tries all three in order with retries and backoff. If none works, the fallback procedure from §4.4 applies: build and test everything on the hand-made fixture, label data as fixture data everywhere, and leave exact steps for the owner to run real data later.

**4. Why was Python 3.12 installed instead of using the VM's 3.9?**
Python 3.9 is end-of-life and misses features the project needs: `X | Y` type syntax, `match` statements, and several library versions require ≥3.10. The plan specifies 3.12. It was installed via `uv python install 3.12`.

**5. What does the coverage threshold protect against?**
The 80% threshold in `pyproject.toml` means the test suite must exercise at least 80% of the lines in `src/fifteen/`. This catches untested code paths early — a new function without tests will lower coverage and fail the check. It does not guarantee correctness, but it prevents large blind spots.
