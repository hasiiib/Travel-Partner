> **Current status note (2026-12-11):** This file contains historical snapshots that may predate later merges and workflow changes. For the live PR/CI state, latest decisions, known errors and next actions, consult [PROJECT_JOURNAL.md](PROJECT_JOURNAL.md). Current CI target is Ubuntu only on the `meme` self-hosted runner; Windows/macOS work is deferred.

# Project Status

## Current verified snapshot (2026-12-12)

**Repository:** `hasiiib/Travel-Partner`  
**Latest main commit:** `b5b075dcd84bc1cb8bf225b2459dd5ba3706a832`  
**Latest verified CI:** PR #56 head `41c9642c44e3ddab60c8d9e133d3458648509634` — Python and MySQL 8.4 jobs SUCCESS.

- **Implemented and merged:** Flask/MySQL foundation, secure auth and CSRF, trip creation/editing, directed road-route matching, connection requests, blocks, private preferences/profile, saved places, Dhaka location validation, BDT fare sharing, participant history/account anonymisation, one-hour listing expiry and public-trip replacement-owner workflow.
- **Latest hardening merged:** Saved-place mutations are rate-limited and delete failures roll back safely. CI now uses a dynamically assigned MySQL host port to avoid collisions on the self-hosted runner.
- **CI-verified:** Python unit tests, JavaScript syntax checks, Docker image build, MySQL 8.4 clean schema and consolidated SQL rebuild, repeatable migrations, DBMS triggers/views/roles, and the existing MySQL integration suite including saved-place API rate-limit coverage.
- **Not yet manually accepted:** Live Geoapify Bangla/English coverage and quota/terms, real Dhaka road edge cases, mobile/desktop browser behavior, keyboard/reduced-motion review, multi-account expiry/replacement/history flows, saved-place UX and two-account fare-split behavior.
- **Important geographic limitation:** The current Dhaka service area is a provisional bounding envelope, not an authoritative DNCC+DSCC polygon.
- **Important deployment limitation:** Docker Compose now uses a private shared Redis service for rate limiting; public deployments must configure authenticated TLS Redis. This project is not production-certified.
- **Repository setting:** `main` is currently unprotected with no required status checks. Configure a ruleset in GitHub Settings to require PR review and both CI jobs.
- **Prioritized audit:** See [ENGINEERING_AUDIT_2026-12-12.md](ENGINEERING_AUDIT_2026-12-12.md) for the complete findings and remediation sequence.

---

**Last updated:** 2026-12-11  
**Current gate:** Final authorization review, live Dhaka acceptance and presentation validation  
**Mapping status:** Geoapify and local Nominatim/OSRM adapters, canonical address/map-point selection, persisted route geometry, trip/match maps and Dhaka offline data pipeline implemented; live Dhaka acceptance and offline hardware validation pending

## Completed

- [x] Flask/MySQL connection through the restricted application role.
- [x] Password-hashed registration/login, Flask-Login sessions, CSRF protection and authenticated profile.
- [x] Login POST rate limit: 5 attempts/minute/IP; registration POST rate limit: 3 attempts/hour/IP; friendly 429 page.
- [x] MySQL 8.4 schema, deterministic fictional seed, route integrity and audit triggers.
- [x] 17 SQL queries, 3 privacy-aware views, roles, indexes and EXPLAIN before/after scripts.
- [x] Consolidated SQL submission passes a clean MySQL rebuild in CI.
- [x] Trip list/detail/create, ordered route stops, owner-only cancellation and trip-detail editing.
- [x] Symmetric road-geometry matching: same canonical origin, either destination on the other directed route, ±180-minute window, available trips, active owners, self-match exclusion and bidirectional block exclusion.
- [x] Connection request send/re-send, owner accept/decline and requester cancellation; accepting reserves a seat atomically.
- [x] Trip cancellation cancels pending and accepted requests in the same transaction.
- [x] Block/unblock UI from trip details and personal blocked-users list; blocks prevent new requests and matching and are checked before acceptance.
- [x] Private travel preferences page for travel style, luggage size and preferred contact channel.
- [x] Python CI passes on Windows, macOS and Ubuntu; MySQL 8.4 integration suite passes for authentication, trip creation/editing, route matching, canonical location selection, connection requests, block management and preferences.

## Current application work

- [x] One active trip per user: creation checks for an existing open/full trip and locks the user row to serialize concurrent create submissions.
- [x] My Trips page lists owned trips, booked seats, remaining seats, pending requests and lifecycle state; profile links directly to My Trips and My Requests.
- [x] Grouped Start/Destination panel with per-location dropdown actions for saved places, map pinning and saving a selected place; profile/trip dropdown colors and focus states normalized.
- [x] Premium visual refresh, responsive navigation, page/card/route feedback and reduced-motion support merged in PR #53.
- [x] Profile gender and blood-group dropdowns receive consistent visual treatment; MySQL integration verifies valid saves and invalid-value rejection.
- [ ] Live browser visual acceptance on Ubuntu at mobile/desktop widths, keyboard-only and reduced-motion settings.
- [ ] Cancellation replacement notifications and replacement-user workflow need the product decision on who becomes the replacement trip owner.

- [x] Trip edits update departure, available seats and notes; route endpoints/stops remain fixed.
- [x] Accepted companions lock trip editing; departure changes or marking a trip full cancel pending requests.
- [x] Pass trip-edit integration CI and merge.
- [ ] Review all trip/request/block/preference state transitions and authorization boundaries.
- [ ] Complete report/administrator moderation workflows if required by the verified assignment handout.

## Mapping decision and status

- [x] Dhaka is the initial geographic scope.
- [x] Users choose readable saved locations; map geocoding and route coordinates stay internal.
- [x] Allow Bangladesh address search and map-point selection with canonical location persistence.
- [x] Hybrid direction documented: optional hosted APIs behind adapters plus local offline OSM/Nominatim/OSRM/Planetiler/TileServer GL.
- [x] Geoapify selected as the hosted demo provider after published pricing, API documentation and attribution review; live Dhaka coverage and launch-time quota/terms recheck remain pending.
- [x] Matching is symmetric: with the same origin, either destination may be a point along the other traveler's directed road route. Natun Bazar → Badda can match Natun Bazar → Rampura only if that selected road route passes through/near Badda.
- [x] Added a pure-Python Dhaka-scale directed polyline projection helper and symmetric same-origin overlap function, with unit tests for corridor, route direction, endpoints and invalid geometry. Merged after Windows/macOS/Ubuntu and MySQL CI passed.
- [x] Implement a bounded Dhaka data-preparation pipeline and local Nominatim/OSRM/TileServer GL profile.
- [ ] Run the offline data import and measure resource usage on the target 8 GB/24 GB machines.
- [x] Review published Geoapify pricing, attribution and API documentation; select Geoapify for the hosted demo.
- [ ] Run live Dhaka geocoding/routing/tile coverage acceptance and recheck current quota/terms before any public launch.
- [x] Add configurable local Leaflet map and Geoapify/local route preview to trip creation; browser does not receive the Geoapify server key.
- [x] Show saved route geometry on trip details and compare both road routes plus destination point on match cards.
- [x] Persist selected-provider road geometry/profile/distance/duration for new trips and use the geometry matcher in live trip search.
- [x] Add Bangladesh address search and confirmed Leaflet map-point selection; persist reusable canonical place IDs and coordinates.

Geoapify online and local Nominatim/OSRM geocoding/routing endpoints and a configurable Leaflet map preview are integrated. New trips persist provider-returned GeoJSON geometry and routing metadata when the selected provider is configured and available. Live search checks both destinations against the other directed route while preserving the same-origin, departure, seat, account and block filters. Older trips without saved geometry are not eligible for geometry matching. The trip form supports both seeded locations and newly searched/map-selected canonical places. The first release restricts geocoding and map picks to Bangladesh. The offline Nominatim/OSRM/Planetiler/TileServer GL profile and preparation scripts are implemented; data import, target-hardware validation and real Dhaka road acceptance remain pending.

## Remaining submission work

- [x] Draft a table-by-table 3NF proof and functional-dependency summary.
- [ ] Cross-check the exact original DBMS assignment handout and finalize the 3NF/JSON atomicity position.
- [ ] Interpret actual EXPLAIN output and prepare final report/screenshots.
- [x] Prepare a repeatable live demo guide, 3NF proof draft and 13-slide presentation deck.
- [ ] Run the app manually in Docker on the target Mac/Ubuntu machine and complete browser acceptance.
- [ ] Complete the final privacy/dependency and authorization review; repository history metadata review remains separate from new commits.


## Newly accepted product requirements — implementation pending

- Dhaka-only geography for trip endpoints, intermediate stops and map pins (server-side enforcement required).
- Map-first pickup/drop-off selection, with searchable Bangla/English suggestions for the Dhaka places available in the selected geocoding dataset. Coverage is data-dependent; no provider can guarantee every place/institution.
- Vehicle options: rickshaw, auto-rickshaw, car, bus and bike. Only applicable privately owned vehicle modes can be offered as a user's own vehicle; rickshaw/bus must not be represented as user-owned by default.
- Free ride or paid fare offer in BDT.
- Optional fare split: owner percentage plus equal division of the remainder among passengers; strict 0–100 validation and exact rounding.
- Browse Trips must show route-compatible candidates only; existing same-origin, symmetric directed-road-route matching remains the hard eligibility rule.
- Expanded profile: phone, present/permanent address, university/institution, department, student ID/batch (optional), occupation, blood group, emergency contact and profile photo.
- Sensitive profile fields private by default, with explicit visibility controls and authorization tests.
- Centralized input normalization and server-side validation; deterministic formatting fixes only, otherwise clear validation errors.
- These are planned requirements, not implemented/verified features yet.


## Implementation branch update (2026-12-06)
Implemented in the current feature branch:
- Additive/idempotent migration adds private one-to-one profile storage and vehicle/fare columns without dropping existing rows or tables.
- Private profile editing includes name, optional date of birth/gender, phone, present/permanent address, institution, department, student ID, batch year, occupation, blood group, emergency contact, bio and profile photo. Sensitive fields are owner-only; OTP is still off.
- Profile photo files use generated filenames, signature checks, a 2 MB cap and storage outside the public static directory.
- Trip creation supports rickshaw, auto-rickshaw, car, bus and bike; rickshaw/bus cannot be marked as a user's own vehicle. Free/paid BDT offers and owner-share percentages are validated server-side.
- Fare shares are calculated in integer paisa with deterministic remainder distribution.
- Map search, reverse geocoding, canonical saved locations, route preview and trip location choices are restricted to a versioned Dhaka service-area envelope.
- Browse Trips now returns only same-origin, symmetric directed-road-route matches, with mode, time, seats, account and bidirectional block filters.

Not yet certified: the v1 geofence is a bounding envelope derived from a GIS layer extent, not an authoritative DNCC+DSCC polygon; live Geoapify Bangla/English coverage, real Dhaka road edge cases, manual browser acceptance, and two-account end-to-end fare-split testing still require local verification. CI results must pass before merging this implementation.

## Account lifecycle and history update (2026-12-09)
Implementation is in a feature branch pending CI: per-participant completion confirmations, participant-scoped history rows, bulk personal history deletion, account anonymisation with private profile/photo removal, profile-photo replacement cleanup, and UI polish/animations. Account rows are retained as minimal anonymised tombstones because trips and requests reference them; this preserves historical integrity while showing “Deleted Profile”. A user's history deletion removes only that user's history rows, never shared trip data or other participants' history.


## Saved places and map picker (2026-12-10)
- [x] Private reusable saved places: one Home, University and Office shortcut per user, plus multiple uniquely named custom places.
- [x] Save a selected place directly from trip location fields or manage saved places from the private profile page.
- [x] Reuse saved locations in start, destination and optional stoppage selectors; all saved places remain user-private and Dhaka-geofenced.
- [x] Rename and remove custom saved places; update the existing Home/University/Office shortcut by saving a replacement.
- [x] Hide the map by default; expose it only after the user chooses “Pin from map”. Search and saved-place selection work without opening the map.
- [ ] Complete live browser acceptance for saved-place shortcuts and map pinning on Ubuntu, including multiple users and custom labels.


## One-hour active listing lifecycle (2026-12-10)
Implemented on a feature branch: additive/repeatable migration adds persisted listing-active and expiry fields; new listings receive a one-hour TTL; a dedicated Compose worker deactivates expired listings; Browse Trips, route eligibility, edit and request acceptance use database-clock expiry checks; owners can reactivate a future open trip with seats available. Expiry never deletes trip/history data. CI and local browser acceptance are pending.


## Public-trip replacement owner workflow (2026-12-10)
Implemented on a feature branch: accepted passengers retain the source trip route used to qualify for the shared trip. Public-vehicle owner cancellation creates per-passenger in-app opt-in/out offers. After every passenger responds, the system randomly selects among volunteers whose active source route has the same canonical origin and contains every other opted-in passenger's destination on its directed road geometry. The selected route replaces the shared trip route; the source listing is closed and remaining opted-in passengers retain accepted seats. If no route fits all volunteers, the trip remains cancelled and accepted requests are closed. Private-vehicle cancellation sends an in-app cancellation notice and never starts replacement ownership. CI and manual browser acceptance are pending.


## Latest changes awaiting CI (2026-12-12)

- PR #58 adds configurable radius-based pickup matching (`ORIGIN_MATCH_RADIUS_M=1000` metres by default) across Browse, trip matches and connection eligibility. Exact same location IDs still match; different location IDs require valid coordinates within the radius.
- MySQL `ST_Distance_Sphere` prefilters candidates before Python road-route geometry matching.
- Trip creation, Browse and Matches UI explain the pickup radius.
- Create Account navigation CTA contrast is fixed by overriding the earlier important mint text color with a dark foreground on the light gradient.
- Docker Compose starts a private Redis service and uses it as shared rate-limit storage. Public Redis must use authentication and TLS.
- Added unit tests for within/outside radius and missing origin coordinates, plus a MySQL integration scenario using different nearby origin IDs.
- PR #58 CI is pending. Do not mark these changes CI-verified until the latest PR head passes both Python and MySQL jobs.
