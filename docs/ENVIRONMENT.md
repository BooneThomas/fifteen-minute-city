# Environment

Recorded during Phase 0 on 2026-12-11.

## Hardware

| Property | Value |
|---|---|
| CPU cores | 2 |
| Architecture | aarch64 |
| RAM | 7.6 GiB |
| Disk total | 100 GB |
| Disk available | ~92 GB |
| Shared with | Another build on the same VM |

## Software

| Property | Value |
|---|---|
| OS | Amazon Linux 2023 |
| Python | 3.12.16 (installed via uv) |
| Package manager | uv (for venv and installs) |
| Default Python | 3.9.25 (too old; not used) |

## Endpoint Reachability (2026-12-11 03:12 CET)

| Endpoint | Status | Response time |
|---|---|---|
| `https://overpass-api.de/api/status` | 200 | 0.38 s |
| `https://overpass.kumi.systems/api/status` | 500 | 0.66 s |
| `https://overpass.private.coffee/api/status` | 500 | 0.32 s |
| `https://nominatim.openstreetmap.org/status` | 200 | 0.06 s |

At session start, `overpass-api.de` returned HTTP 200 for status checks but all three endpoints failed on actual Overpass queries (connection refused or HTTP 500). The outage persisted throughout the entire build session (02:39–05:00+ CET). At 04:34, `overpass.kumi.systems` status check returned 200 briefly, but actual queries continued to fail on all endpoints — kumi and private.coffee returned HTML error pages with "open64: 2 No such file or directory" (server-side database errors), and overpass-api.de timed out completely.

A retry script ran throughout the session (120s intervals), testing each endpoint with actual queries before attempting downloads. As of 05:50 CET (22+ attempts), no endpoint was able to serve data. At 05:55 CET, `overpass.kumi.systems` briefly returned valid query results (boundary download succeeded), but by 06:00 CET it was back to 500 errors. The window was too short and coincided with a lock wait, so no full download completed. At 06:04 CET, kumi and private.coffee returned HTTP 200 status codes but served HTML error pages instead of JSON. At ~06:15 CET, `overpass-api.de` recovered briefly — boundary download for Gent succeeded (135 KB), but the endpoint dropped again during the network download (connection refused). The download script tried all 3 endpoints × 3 attempts each (9 total) and failed at 06:25 CET with "RuntimeError: All Overpass endpoints failed." The root cause is server-side: `open64: 2 No such file or directory /opt/osm/db//osm3s_osm_base` — the Overpass database files are missing or inaccessible on all mirrors.

A second download attempt (`--city all`) ran at 06:28–06:37 CET after the lock was released. The boundary for Gent was served from cache (already on disk), but the network download failed again: `overpass-api.de` connection refused (3 attempts), `kumi.systems` returned HTML error pages (3 attempts), `private.coffee` returned the same `open64` database error (3 attempts). Total: 9 attempts, all failed.

A third download attempt started at ~06:38 CET. At ~06:49 CET, `overpass.kumi.systems` recovered and served the full Gent walking network (37,222 nodes, 96,490 edges) in 405 seconds. The download is now attempting destination queries. `overpass-api.de` remains connection-refused; kumi is intermittently serving data.

At ~06:52 CET, a fourth endpoint was discovered: `maps.mail.ru/osm/tools/overpass/api` (8 slots available, data timestamp 2026-12-11T05:48:21Z). Test queries confirmed it serves both count and geometry data for the Gent study area. It was added as the first endpoint in `config/parameters.yaml` (ADR-011). A grocery destination test returned 473 features via osmnx's polygon query. Download of all cities queued behind the shared lock.

The fallback order in `config/parameters.yaml` lists all four endpoints; the pipeline tries them in order with retries and backoff.

**Final download status (07:30 CET):** All three cities successfully downloaded via the Mail.ru mirror:
- Ghent: 38,691 nodes, 96,610 edges, 7 categories (06:05 UTC)
- Eindhoven: 39,769 nodes, 109,430 edges, 7 categories (06:18 UTC)
- Leuven: 16,369 nodes, 44,168 edges, 7 categories (06:26 UTC)
