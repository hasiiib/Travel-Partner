> **Current development note (2026-12-11):** The active development target is Ubuntu only, using the `meme` self-hosted GitHub Actions runner. Windows/macOS compatibility is deferred. Read [the project journal](PROJECT_JOURNAL.md) before continuing work; it records decisions, completed work, open tasks, CI incidents and fixes.

# Fast-Track Delivery Roadmap

**Updated:** 2026-12-11 · **Mode:** ASAP, single developer

## Database and environment

- [x] Cross-platform Docker/CI foundation and Windows/macOS/Linux Python CI.
- [x] Nine-table MySQL schema, fictional seed, constraints and ERD.
- [x] Route validation, audit triggers and positive/negative integrity tests.
- [x] 17 core queries, 3 views, roles/grants and composite indexes.
- [x] EXPLAIN before/after scripts and consolidated SQL clean rebuild verified in CI.
- [x] Draft table-by-table functional dependencies and 3NF proof.
- [ ] Final 3NF/rubric alignment against the original assignment handout; confirm whether the evaluator treats JSON payloads as atomic.

## Application

- [x] Group start/destination in one compact selection panel with saved-place, map-pin and save actions in each location dropdown.
- [x] Improve profile dropdown contrast/focus behavior and add direct My Trips / My Requests navigation.
- [x] Add premium visual polish, responsive navigation, accessible focus feedback and reduced-motion behavior; merge after Ubuntu CI passed.
- [x] Add profile gender/blood-group dropdown regression coverage for rendering, valid persistence and invalid-value rejection.
- [ ] Complete live Ubuntu browser visual acceptance at phone and desktop widths, including keyboard-only and reduced-motion checks.
- [x] Add a personal My Trips page and enforce one active (open/full) trip per user with an account-row lock during creation.
- [ ] Add in-app cancellation notifications and participant-driven replacement search (waiting for the replacement-owner workflow decision).

- [x] Flask/MySQL connection with restricted application role.
- [x] Registration, login, password hashing, CSRF, sessions and profile.
- [x] Login/register POST rate limits with user-friendly 429 handling and unit coverage.
- [x] Trip list/detail/create, ordered route stops, owner-only cancellation and edit of departure/seats/notes.
- [x] Symmetric road-geometry matching with the same canonical origin, either destination on the other directed road route, departure window, availability, active account and bidirectional block filtering.
- [x] Connection request send/re-send, owner accept/decline and requester cancel; seat reservation is transactional.
- [x] Block/unblock controls from trip details and personal blocked-users list.
- [x] Private travel preference editing for travel style, luggage size and preferred contact channel.
- [x] Pass trip-edit integration CI and merge.
- [ ] Review authorization and lifecycle edge cases; complete any assignment-required admin/report workflows.
- [ ] Final responsive/accessibility and manual acceptance pass.

## Mapping and real road-route matching — Dhaka-first

**Accepted direction:** hybrid hosted-online and local-offline. Users search/select readable addresses; coordinates remain internal. Provider selection is configurable and must not be hard-coded.

- [x] Documented target architecture: Leaflet, provider adapters, optional hosted geocoding/routing/tiles, and local offline OSM + Nominatim + OSRM + Planetiler/TileServer GL.
- [x] Reviewed published Geoapify pricing/attribution/API docs and selected it as the hosted demo provider; live Dhaka quality and launch-time quota/terms checks remain pending.
- [x] Documented symmetric matching: with the same origin, either destination can qualify when it lies along the other traveler's directed road route.
- [x] Connected the cross-platform tested directed polyline projection helper to persisted trip geometry and symmetric live trip search.
- [x] Integrate Geoapify address search, road routing, route persistence and Leaflet maps; live Dhaka coverage and current quota/terms recheck remain pending.
- [x] Select Geoapify as the hosted demo default behind a replaceable adapter; no silent provider fallback.
- [ ] Run the bounded Dhaka extract/import and measure Docker memory/disk on target hardware.
- [x] Add a bounded Dhaka-area OSM extract script with ODbL attribution, data timestamp and checksum.
- [x] Implement local Nominatim, OSRM and TileServer GL adapters/services; target-hardware resource measurement remains pending.
- [x] Add backward-compatible trip-route geometry and geocoded-location migrations for existing databases; canonical place IDs and coordinates are stored.
- [x] Implement Geoapify geocoding/routing adapter and ordered route calculation; caching remains pending and the local Nominatim/OSRM adapter is implemented.
- [x] Integrate persisted hosted/local GeoJSON with symmetric destination-on-route matching in live trip search; return match direction and route offset.
- [ ] Test Natun Bazar → Badda against Natun Bazar → Rampura, including a route that bypasses Badda.
- [ ] Add Dhaka road edge-case tests: river crossings, parallel roads, one-way roads, route direction and corridor threshold.
- [ ] Complete manual map/matching acceptance before expanding beyond Dhaka.

See [MAPPING_AND_ROUTE_MATCHING.md](MAPPING_AND_ROUTE_MATCHING.md) for architecture, provider evaluation, data model, algorithm, service boundaries, phases and references.

## Submission

- [x] Draft 3NF proof and functional-dependency summary; data dictionary exists.
- [ ] Cross-check exact rubric/assignment handout and JSON atomicity requirement.
- [ ] Final EXPLAIN interpretation and PDF report.
- [x] Prepare repeatable demo flow, 3NF proof draft and 13-slide presentation deck.
- [ ] Capture final screenshots and complete report/viva notes.
- [ ] Run physical Docker/browser acceptance on target hardware and complete final privacy/dependency review.

## Scope rules

Preserve same-origin and destination-along-route matching. Keep local-first and cross-platform. No OTP, external paid map APIs without approval, payments, cloud DB, public hosting or Android app in this DBMS phase. Hosted free mapping APIs may be used only after documented quota, coverage, privacy, attribution and terms checks; local offline Dhaka data remains a supported target. Mark work complete only after CI and evidence pass.


## Dhaka-first ride-sharing product expansion (planned)

- [ ] Enforce Dhaka-only trip origins, destinations, waypoints and map pins; reject out-of-scope selections server-side.
- [ ] Add map-first pickup/drop-off selection with searchable Bangla and English place suggestions, including areas, roads, institutions, hospitals, markets and landmarks supported by the configured geocoder dataset. Do not promise exhaustive coverage beyond source data.
- [ ] Add vehicle modes: rickshaw, auto-rickshaw, car, bus and bike.
- [ ] Model ride ownership correctly: personal-vehicle/driver offers only for applicable vehicle types; rickshaw and bus are passenger/public-transport modes and must not imply the user owns the vehicle.
- [ ] Support free rides and paid fare offers, with explicit BDT amount and clear display.
- [ ] Add optional fare sharing: owner sets their own percentage; remaining percentage is divided equally among accepted/eligible passengers. Enforce 0–100 bounds and total 100% at the server/database boundary; define rounding so shares sum exactly to the total.
- [ ] Filter Browse Trips to route-related candidates only, preserving same canonical origin and symmetric destination-on-the-other-directed-road-route matching. Apply vehicle, time, availability and account filters without weakening route eligibility.
- [ ] Expand profile with optional contact, address, education and emergency details; profile photo upload with secure validation/storage.
- [ ] Add privacy controls: emergency contact, blood group, full address, phone and student identifiers private by default; explicitly choose what (if anything) appears to other travelers.
- [ ] Add shared server-side input normalization/validation for phone, email, names, dates, money, percentages, uploaded images and Dhaka location bounds. Auto-correct only deterministic formatting; reject ambiguous or semantically invalid values with actionable errors.
- [ ] Add migrations, constraints, authorization checks, unit/integration tests, responsive UI and manual acceptance evidence for each feature.
- [ ] Preserve existing data through additive migrations; never reset the user's local database during upgrade.

Fare-share rule accepted: if the ride owner's share is 60%, the remaining 40% is split equally among the passengers. For example, two passengers pay 20% each. The app must state whether percentages represent shares of the total fare and calculate BDT amounts with deterministic rounding.


## Implementation delivered in feature branch — pending CI/manual acceptance
- [x] Add additive/idempotent profile and ride-offer migration.
- [x] Add owner-only profile editing, private profile-photo upload and authenticated photo delivery.
- [x] Add Bangladesh phone normalization without OTP verification.
- [x] Add Dhaka service-area validation to geocoding, reverse geocoding, location saving, route preview and saved trip locations.
- [x] Add vehicle modes, own-vehicle flag, free/paid BDT fare and fare-share calculation.
- [x] Restrict Browse Trips to symmetric directed-route matches before vehicle/time/seat/account/block filters.
- [ ] Replace the temporary Dhaka GIS bounding envelope with authoritative DNCC+DSCC polygons.
- [ ] Pass CI and complete live Geoapify Bangla/English and two-account browser acceptance.

## Account lifecycle, trip completion and history (2026-12-09)
- [x] Track each trip participant independently and require every participant to confirm completion before a trip becomes completed.
- [x] Keep completed trips out of active Browse Trips while retaining each participant's personal history.
- [x] Allow users to remove one or many of their own history association rows without deleting another participant's history or the shared trip.
- [x] Anonymise deleted accounts and remove private profile/photo data while preserving foreign-key-safe historical records.
- [x] Replace old profile photo files after a successful photo update.
- [x] Add responsive history/profile UI and reduced-motion-aware micro-animations.
- [ ] Complete CI and manual multi-account lifecycle acceptance.


## One-hour active listing lifecycle (2026-12-10)
- [x] Persist listing expiry separately from trip completion; active trip listings expire after one hour without deleting trips or participant history.
- [x] Exclude expired listings from Browse Trips and all route/request eligibility checks, even if the background worker is delayed.
- [x] Add a Compose-managed expiry worker that deactivates expired listings every 30 seconds and restarts after transient DB errors.
- [x] Allow owners to reactivate an expired, still-future trip with seats remaining for a fresh one-hour window; enforce one active owned listing.
- [ ] Complete CI and local Ubuntu browser acceptance for expiry, reactivation, and worker restart.


## Public-trip replacement owner (planned implementation branch, 2026-12-10)
- [x] When a public-vehicle owner cancels a trip with confirmed passengers, create an in-app replacement decision for each confirmed passenger.
- [x] Let each confirmed passenger opt in or out; only opt-in passengers are considered for the replacement group.
- [x] Randomly choose among volunteers whose own active route can carry every other opted-in passenger's destination from the same canonical origin.
- [x] Copy the selected volunteer's ordered stops and road geometry to the original shared trip, close their former route listing, and reserve seats for the remaining opted-in passengers.
- [x] If no volunteer route fits everyone, keep the shared trip cancelled and notify participants rather than silently dropping passengers.
- [x] For owner-provided private vehicles, cancel outright and notify confirmed passengers without offering replacement ownership.
- [ ] Complete CI and manual multi-account browser acceptance for public replacement, no-compatible-route, and private cancellation paths.
