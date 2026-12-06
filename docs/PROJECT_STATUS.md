# Project Status

**Last updated:** 2026-12-06  
**Current gate:** Trip-edit verification and remaining authorization review  
**Mapping status:** Hybrid architecture documented; pure geometry matcher merged; hosted/local mapping services and application integration pending

## Completed

- [x] Flask/MySQL connection through the restricted application role.
- [x] Password-hashed registration/login, Flask-Login sessions, CSRF protection and authenticated profile.
- [x] Login POST rate limit: 5 attempts/minute/IP; registration POST rate limit: 3 attempts/hour/IP; friendly 429 page.
- [x] MySQL 8.4 schema, deterministic fictional seed, route integrity and audit triggers.
- [x] 17 SQL queries, 3 privacy-aware views, roles, indexes and EXPLAIN before/after scripts.
- [x] Consolidated SQL submission passes a clean MySQL rebuild in CI.
- [x] Trip list/detail/create, ordered route stops, owner-only cancellation and trip-detail editing.
- [x] Route-aware matching: same origin, candidate final destination on the searching user's ordered route, ±180-minute window, available trips, active owners, self-match exclusion and bidirectional block exclusion.
- [x] Connection request send/re-send, owner accept/decline and requester cancellation; accepting reserves a seat atomically.
- [x] Trip cancellation cancels pending and accepted requests in the same transaction.
- [x] Block/unblock UI from trip details and personal blocked-users list; blocks prevent new requests and matching and are checked before acceptance.
- [x] Private travel preferences page for travel style, luggage size and preferred contact channel.
- [x] Python CI passes on Windows, macOS and Ubuntu; MySQL 8.4 integration suite passes for authentication, trips, matching, connection requests, block management and preferences.

## Current application work

- [x] Trip edits update departure, available seats and notes; route endpoints/stops remain fixed.
- [x] Accepted companions lock trip editing; departure changes or marking a trip full cancel pending requests.
- [ ] Pass trip-edit integration CI and merge.
- [ ] Review all trip/request/block/preference state transitions and authorization boundaries.
- [ ] Complete report/administrator moderation workflows if required by the verified assignment handout.

## Mapping decision and status

- [x] Dhaka is the initial geographic scope.
- [x] Users work with addresses/place names and map selection; coordinates are stored and used internally, not manually entered.
- [x] Hybrid direction documented: optional hosted APIs behind adapters plus local offline OSM/Nominatim/OSRM/Planetiler/TileServer GL.
- [x] Geoapify identified as the first hosted prototype candidate; current free quota, Dhaka coverage, attribution, privacy and terms still require verification.
- [x] Matching is symmetric: with the same origin, either destination may be a point along the other traveler's directed road route. Natun Bazar → Badda can match Natun Bazar → Rampura only if that selected road route passes through/near Badda.
- [x] Added a pure-Python Dhaka-scale directed polyline projection helper and symmetric same-origin overlap function, with unit tests for corridor, route direction, endpoints and invalid geometry. Merged after Windows/macOS/Ubuntu and MySQL CI passed.
- [ ] Verify Dhaka offline extract boundary, Docker resource budget and local service feasibility.
- [ ] Test hosted geocoding/routing/tile coverage and select provider only after quota/terms/quality checks.
- [x] Add Leaflet map and Geoapify route preview to trip creation; browser does not receive the server API key.
- [ ] Integrate the geometry helper with persisted hosted/local route geometry, road-snapped destinations and live trip search.
- [ ] Support arbitrary address/map-point selection and persist canonical places; current preview uses the existing saved location list.

Geoapify geocoding/routing endpoints and a Leaflet/OpenStreetMap map preview are integrated in the app. The trip preview currently geocodes the existing saved-location list; route geometry is not yet persisted. The current trip-search query still uses stored ordered route-stop records. The pure geometry helper is merged but is not yet used by live trips.

## Remaining submission work

- [ ] Verify the exact original DBMS assignment handout and finalize 3NF proof.
- [ ] Interpret actual EXPLAIN output and prepare report, screenshots, demo and viva notes.
- [ ] Verify Codespaces and physical Docker runs on available host platforms.
- [ ] Final privacy and dependency review; repository history metadata review remains separate from new commits.
