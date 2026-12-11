# ADR-011: Add Mail.ru Overpass Endpoint

**Status:** Accepted (Phase X — runtime). Proposed by the builder; owner review pending.

## Context

All three primary Overpass endpoints (overpass-api.de, kumi.systems, private.coffee) suffered a prolonged outage during the build (02:39–07:00+ CET on 2026-12-11). The server-side error "open64: 2 No such file or directory" suggests database files are missing or corrupt on the main Overpass infrastructure. A fourth public mirror at maps.mail.ru was discovered to be operational with 8 available slots and fresh data (timestamp 2026-12-11T05:48:21Z).

## Options Considered

### Option A: Add maps.mail.ru as first endpoint
- Pros: immediately unblocks all downloads; endpoint has spare capacity; data is current
- Cons: adds a dependency on a Russian-operated service; may have stricter proxy timeouts

### Option B: Wait for primary endpoints to recover
- Pros: no additional endpoint dependency
- Cons: outage has lasted 4+ hours with no sign of recovery; risks completing the project without real data

### Option C: Download via raw Overpass queries and curl
- Pros: full control over query format
- Cons: would bypass osmnx's polygon handling, geometry processing, and caching; significant rework

## Decision

Add `https://maps.mail.ru/osm/tools/overpass/api` as the first endpoint in `config/parameters.yaml`. The existing endpoint fallback logic tries each in order with 3 retries, so if Mail.ru fails, the pipeline falls through to the other three endpoints. No code changes required beyond the config file.

## Consequences

- **Positive:** Unblocks downloading real OSM data for all three cities during the build window.
- **Negative:** Adds a fourth endpoint to the fallback list; Mail.ru's proxy may time out on very large queries.
- **Risks:** The endpoint may become unavailable or rate-limited. Mitigated by keeping the other three endpoints as fallbacks.

## When I Would Choose Differently

If the primary Overpass endpoints were operational, there would be no reason to add this mirror.
