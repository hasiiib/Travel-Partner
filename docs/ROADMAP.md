# Fast-Track Delivery Roadmap

**Updated:** 2026-12-06 · **Mode:** ASAP, single developer

## Database and environment

- [x] Cross-platform Docker/CI foundation and Windows/macOS/Linux Python CI.
- [x] Eight-table MySQL schema, fictional seed, constraints and ERD.
- [x] Route validation, audit triggers and positive/negative integrity tests.
- [x] 17 core queries, 3 views, roles/grants and composite indexes.
- [x] EXPLAIN before/after scripts and consolidated SQL clean rebuild verified in CI.
- [ ] Final 3NF/rubric alignment against the original assignment handout.

## Application

- [x] Flask/MySQL connection with restricted application role.
- [x] Registration, login, password hashing, CSRF, sessions and profile.
- [x] Login/register POST rate limits with user-friendly 429 handling and unit coverage.
- [x] Trip list/detail/create, ordered route stops, owner-only cancellation and edit of departure/seats/notes.
- [x] Route-aware matching with same origin, candidate destination on the reference route, departure window, availability, active account and bidirectional block filtering.
- [x] Connection request send/re-send, owner accept/decline and requester cancel; seat reservation is transactional.
- [x] Block/unblock controls from trip details and personal blocked-users list.
- [x] Private travel preference editing for travel style, luggage size and preferred contact channel.
- [ ] Pass trip-edit integration CI and merge.
- [ ] Review authorization and lifecycle edge cases; complete any assignment-required admin/report workflows.
- [ ] Final responsive/accessibility and manual acceptance pass.

## Mapping and real road-route matching — Dhaka-first

**Accepted direction:** hybrid hosted-online and local-offline. Users search/select readable addresses; coordinates remain internal. Provider selection is configurable and must not be hard-coded.

- [x] Documented target architecture: Leaflet, provider adapters, optional hosted geocoding/routing/tiles, and local offline OSM + Nominatim + OSRM + Planetiler/TileServer GL.
- [x] Selected Geoapify as the primary online demo provider for tiles, geocoding and routing; Dhaka quality/latency acceptance remains pending.
- [x] Documented symmetric matching: with the same origin, either destination can qualify when it lies along the other traveler's directed road route.
- [x] Added and cross-platform tested a pure-Python directed polyline projection helper with symmetric same-origin checks; it is a geometry foundation, not yet connected to trip search or routing providers.
- [ ] Integrate Geoapify Dhaka geocoding, route geometry and raster map tiles; verify coverage, current free quota/credit cost, attribution, privacy, rate limits and latency.
- [ ] Keep a documented provider replacement path; compare an alternative only if Geoapify fails acceptance tests.
- [ ] Confirm Dhaka offline extract boundary/buffer and developer machine Docker memory/disk budget.
- [ ] Build Dhaka-area OSM extract and verify OSM/ODbL attribution and data-refresh process.
- [ ] Prototype local Nominatim, OSRM and map-tile serving; record resource usage.
- [ ] Design backward-compatible MySQL migration for canonical addresses, internal coordinates and route geometry/provider metadata.
- [ ] Implement provider adapters, route calculation/caching and online/offline configuration.
- [ ] Integrate the geometry matcher with hosted/local route geometry and road-snapped destination coordinates; explain the proposed join/leave point.
- [ ] Test Natun Bazar → Badda against Natun Bazar → Rampura, including a route that bypasses Badda.
- [ ] Add Dhaka road edge-case tests: river crossings, parallel roads, one-way roads, route direction and corridor threshold.
- [ ] Complete manual map/matching acceptance before expanding beyond Dhaka.

See [MAPPING_AND_ROUTE_MATCHING.md](MAPPING_AND_ROUTE_MATCHING.md) for architecture, provider evaluation, data model, algorithm, service boundaries, phases and references.

## Submission

- [ ] Final 3NF/data dictionary and exact rubric checklist.
- [ ] Final EXPLAIN interpretation and PDF report.
- [ ] Screenshots, demo flow and viva notes.
- [ ] Codespaces/physical Docker verification and final privacy/dependency review.

## Scope rules

Preserve same-origin and destination-along-route matching. Keep local-first and cross-platform. No OTP, external paid map APIs without approval, payments, cloud DB, public hosting or Android app in this DBMS phase. Geoapify is the selected online demo default, but live Dhaka acceptance is still a release gate. Hosted mapping must stay within documented quota, coverage, privacy, attribution and terms; local offline Dhaka data remains a supported target. Mark work complete only after CI and evidence pass.
