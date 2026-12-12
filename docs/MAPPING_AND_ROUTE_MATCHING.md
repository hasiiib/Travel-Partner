# Dhaka Mapping and Road-Route Matching Plan

**Status:** Geoapify and local Nominatim/OSRM adapters, canonical address/map-point selection, persisted route geometry, trip/match maps and Dhaka offline preparation pipeline implemented; live Dhaka acceptance and offline hardware validation pending  
**Updated:** 2026-12-12  
**Initial coverage:** Dhaka, Bangladesh

## 1. Product decision

Travelers may choose different saved starting places inside a configurable pickup radius (default 1,000 metres). They meet in that nearby pickup area, but their final destinations may differ. A traveler may join another traveler near the common pickup area and leave at their own destination if that destination lies along the other traveler's actual road route.

Example:
- Traveler A: Natun Bazar → Badda
- Traveler B: Natun Bazar → Rampura
- If B's selected road route passes through or sufficiently close to A's Badda destination, A and B are a match. A leaves at Badda while B continues to Rampura.
- If B's selected route bypasses Badda, they are not a match merely because the places are geographically nearby.

The rule is symmetric: check whether A's destination lies along B's route, and whether B's destination lies along A's route. A result must identify the traveler who can join and the proposed leave point. The pickup points must be within the configured radius; exact canonical location-ID equality is not required.

## 2. Address versus coordinates

Users do not need to know, enter or understand latitude/longitude.

User experience:
1. Search for an address/place name, or select a point directly on the map.
2. Review the selected place and map pin.
3. Save the location.

Internal behavior:
- A geocoder resolves a typed address into a canonical place and coordinates.
- A map click already provides coordinates; reverse geocoding can provide a readable address.
- Store the canonical location reference, display name/address, latitude and longitude.
- Use coordinates internally for road routing, map geometry, snapping and route-corridor checks.
- Show readable addresses/place names in forms and results. Raw coordinates are not normal user-facing content.

An address alone is not enough for a routing engine: the system needs a machine-readable point. Coordinates are an internal implementation detail, not a user data-entry requirement.

## 3. Hybrid online/offline mapping architecture

The product must support both hosted APIs and a fully local Dhaka fallback. A hosted provider is optional and must never become a hard-coded dependency.

| Need | Online option | Offline/local option | Responsibility |
|---|---|---|---|
| Interactive map | Geoapify/OpenStreetMap hosted tiles for demo | Leaflet + local TileServer GL tiles | Browser map, pins, route line and stops |
| Address search / reverse geocoding | Geoapify hosted geocoding (demo default) | Local Nominatim | Resolve addresses and map-selected points |
| Road routing | Geoapify hosted routing (demo default; live coverage acceptance pending) | Local OSRM | Road route geometry, distance and duration |
| Road/place source | Provider data / OpenStreetMap-derived data | Dhaka-area OpenStreetMap extract | Underlying geographic data |
| Route matching | Travel Companion Python service | Same Python service | Decide whether either destination lies along the other directed road route |

Leaflet remains the browser map library. Python owns matching regardless of which provider supplies the route geometry. Provider-specific request/response formats must be isolated behind adapters.

### Hosted-provider selection rules

Geoapify is selected as the hosted demo default after reviewing its published pricing, API documentation and attribution requirements. Its free plan is best-effort and has no uptime SLA. Re-check current quotas, terms and actual Dhaka address/route coverage before any public launch; the live smoke-check script is provided, but no real provider call has been made in CI.

MapTiler may be evaluated for map tiles, but its published free plan is for testing, personal or non-commercial use and must not be assumed suitable for a public commercial launch. LocationIQ is another candidate to evaluate, subject to its current rate limits, backlink/attribution and commercial-use conditions. No provider is approved solely because it advertises a free tier.

Selection gates:
- Test address quality and autocomplete behavior for Dhaka localities, landmarks and Bangla/English spellings.
- Test road-routing geometry on representative Dhaka journeys, including river crossings, one-way streets and parallel roads.
- Record request quotas, per-request credit cost, rate limits, attribution, data retention/cache rules, privacy terms, uptime/SLA and account/key restrictions.
- Add rate limiting, retry/backoff, bounded timeouts and usage monitoring. Do not retry indefinitely.
- Keep keys in environment configuration; never commit real keys. Browser-visible tile keys must be domain/referrer restricted where supported.
- Do not silently send a user's location query to another provider after a failure. Any provider switch must be explicit in configuration and documented.
- Cache only where the provider's terms permit it. Persist only the location/route data needed by the application and permitted by the provider's licence/terms.

### Offline fallback and local data

The implemented offline profile uses a bounded Dhaka dataset: 
- OpenStreetMap PBF extract clipped to Dhaka plus a practical buffer.
- Nominatim database for local address search and reverse geocoding.
- OSRM road graph for local route calculation.
- Planetiler-generated Dhaka vector MBTiles served by TileServer GL for Leaflet-compatible tiles.

Use the same documented OSM snapshot for router and tile generation where practical. Record data date, source URL, processing steps, checksum and licence/attribution. Do not download or bundle a full-planet dataset. The initial extract boundary is recorded in data/README.md (west 90.05, south 23.45, east 90.70, north 24.20); validate or adjust it after real route-coverage testing.

**Important distinction:** Running the local fallback on a laptop is local development/offline execution, not public hosting. When the laptop is off, other people cannot access that local instance over the internet. A public multi-user deployment would require a separately reachable server or hosted service.

## 4. Data and licensing

OpenStreetMap data is available under the ODbL with attribution and share-alike obligations where applicable. Hosted providers may combine OSM with other data and impose separate API, caching, attribution and retention conditions. Keep a provider/data-source field on location and route records so provenance is auditable. Do not assume that a hosted provider's response can be bulk-downloaded and retained indefinitely.

Public OSM tile servers, public Nominatim and public OSRM demo endpoints are not unlimited free production services. They are not fallback endpoints for an app with recurring user traffic.

## 5. Route creation and persistence

1. User enters/selects origin, destination and optional ordered waypoints using address search or the map.
2. Backend resolves and validates each point.
3. The selected routing adapter (Geoapify online or OSRM local) calculates the road route through the ordered points; the local OSRM profile currently supports driving only.
4. Save route geometry and routing metadata, not just a straight line between endpoints.
5. Display returned road geometry on Leaflet with origin, destination and waypoint markers.

Persist enough information to reproduce/audit a route:
- ordered location/waypoint references and coordinates;
- route geometry (encoded polyline or GeoJSON);
- routing provider/engine and profile;
- distance and estimated duration;
- OSM extract/build identifier or provider dataset/version where available;
- calculation timestamp.

Cache identical route calculations where safe and permitted. Recalculate when a user changes a route point or when an explicit map-data refresh requires it. Do not call routing on every page render.

## 6. Route-overlap matching algorithm

1. Candidate trips must start within `ORIGIN_MATCH_RADIUS_M` metres of one another (default 1,000 m). Canonical identical location IDs remain compatible; different IDs require valid origin coordinates and a haversine distance within the radius.
2. Calculate/store a directed road route for each trip from origin through ordered waypoints to destination.
3. Project each traveler's destination onto the other traveler's route geometry.
4. A destination is on the other route only when its road-snapped point is within a configurable route-corridor distance and its projected position is between the shared origin and the other trip's destination.
5. Check both directions:
   - A's destination lies along B's route → A may travel with B until A's destination.
   - B's destination lies along A's route → B may travel with A until B's destination.
6. Use route direction/progress from each selected origin; the road routes need not share the exact first coordinate, but the selected pickup points must be within the configured radius. Proximity to an opposite-direction route or a point beyond the route endpoint is not a match.
7. Apply existing filters: active trip/account, departure-time window, available seats, no self-match and bidirectional block exclusion.
8. Return a readable reason and proposed join/leave point.

Start with a configurable corridor threshold (initial test candidate: 250 metres) and tune it against Dhaka road cases. This is a test parameter, not a permanent truth. Straight-line distance must not replace road-route matching: rivers, flyovers, one-way roads and limited crossings make it misleading.

Exact saved waypoint matches should remain a clear positive case. A destination near a road but on an inaccessible parallel road must not be accepted solely because its coordinate is close.

### Implemented hosted and local mapping adapters

The backend now has environment-configured Geoapify and local Nominatim/OSRM adapters (`app/mapping_service.py`) and authenticated endpoints:
- `GET /api/map/geocode?q=...` searches Bangladesh addresses and returns readable labels with internal latitude/longitude.
- `POST /api/map/route` accepts 2–5 ordered `{lat, lon}` points and returns GeoJSON route geometry plus distance/duration summary.
- Geoapify uses backend-only API-key configuration; local mode calls private Compose-network Nominatim/OSRM services without a hosted key. Both modes use bounded timeouts, input validation and per-user rate limits. The server key is never embedded in browser code.
- Geoapify supports `drive`, `walk` and `bicycle`; local OSRM currently supports driving only. Trip creation uses driving routes. Geoapify intermediate points use `pass_through` so route direction remains continuous.
- The API adapter has unit tests for input validation and provider response handling. Real provider calls and Dhaka coverage have not yet been verified in this environment.

The authenticated POST route endpoint requires a CSRF token. When the selected provider is configured, trip creation uses stored coordinates for custom canonical places and geocodes legacy saved locations as needed, calculates the ordered driving route before opening the database transaction, and atomically saves its GeoJSON geometry and provider/profile/distance/duration metadata in `trip_route_geometry` with the trip.

### Mapping API credit protection

Successful provider responses are cached in a bounded, process-local TTL cache (`app/mapping_cache.py`):
- Forward geocoding: 24 hours per normalized query and provider configuration.
- Reverse geocoding: 7 days per coordinate input.
- Identical ordered route requests: 6 hours.
- Cache entries are bounded (2,048 maximum), expired entries are replaced, and returned values are copied so callers cannot mutate cached data.
- Provider errors and failed lookups are never cached. Existing per-user endpoint rate limits remain in place.

This reduces repeated Geoapify credit consumption for identical lookups/routes, including requests from different users handled by the same Flask process. The cache is process-local: it resets on restart and is not shared across multiple workers or replicas. A shared Redis cache is the next step before scaling to multiple app workers. Provider caching terms must be checked before public launch; reduce TTLs or disable caching if required by the active provider terms.

### Implemented Leaflet trip route preview

The trip creation page renders a Leaflet map with a configurable tile source and attribution. Leaflet assets are bundled locally in the Docker image; online mode uses OpenStreetMap tiles and offline mode uses local TileServer GL tiles. Users can choose saved places, search Bangladesh addresses, or click and confirm a map point. Custom places are forward/reverse geocoded on the backend and stored once by provider place ID with readable label and internal coordinates. The browser never receives the Geoapify server key. The map preview draws the ordered driving route and displays provider distance/time. The public OSM tile service is suitable only for a small demo and must follow its usage policy.

### Implemented geometry matching integration

The repository now contains app/route_matching.py and tests/test_route_matching.py. The pure-Python helper:
- accepts ordered (latitude, longitude) points and a candidate destination;
- projects the destination onto route segments using a local metre-based approximation suitable for Dhaka-scale geometry;
- enforces a configurable corridor and directed progress, rejecting points behind the origin or beyond the final route endpoint;
- checks both travelers' destinations against the other route and requires pickup coordinates to be within the configured origin radius;
- has unit coverage for positive, negative, endpoint, direction and invalid-input cases.

`app/route_matching_service.py` converts stored GeoJSON into the matcher's ordered latitude/longitude polyline and safely rejects disconnected MultiLineString fragments. Live trip search now requires a saved route for both trips, enforces the configurable pickup radius and existing eligibility/block filters, checks both directions, and explains which destination lies near which route. The initial 250 m corridor is configurable and remains a prototype value; it must be tuned against real Dhaka roads. Older trips without route geometry are not matched until routes are recalculated.

## 7. Initial travel mode

Start with car/road routing for the Dhaka prototype. Keep the routing adapter profile-aware so bus, bicycle or walking can be added only after suitable OSM tags, profile behavior and product rules are tested. Do not label a car route as a bus route.

## 8. Proposed data model impact

The `locations` table preserves existing IDs and now supports `display_name`, latitude/longitude, provider and provider place ID. `database/migrations/20261207_add_geocoded_locations.sql` adds these fields to existing installations.
- canonical/display name and address fields;
- latitude and longitude;
- optional OSM place identifier and source/provider metadata;
- selected-point validation and uniqueness/normalization rules.

A one-to-one route-geometry record linked to a trip stores GeoJSON, routing provider/profile, distance, duration and calculated-at timestamp. Keep ordered waypoints in the existing route-stop concept where possible. Avoid duplicate coordinate copies without a clear ownership rule.

Do not store users' live location or continuously track them. Only planned trip endpoints/waypoints are required.

## 9. Service boundaries and privacy

- Flask calls configured geocoder/router adapters through backend service classes.
- Browser map tiles come from the configured online tile provider or local tile service. Browser code must not send private form data directly to a third-party geocoder.
- Never send names, phone numbers, account identifiers, chat content or other personal data to mapping services. Only the location query/coordinates needed for the operation may be sent to the configured provider.
- Validate and limit address-query length and request frequency.
- Keep provider keys in environment variables and out of Git. Restrict browser-visible keys by domain/referrer when supported.
- Keep service URLs/configuration outside application code.
- Provide a clear configured mode: online provider or offline local services. Do not silently fall back and leak search queries.
- Keep local services on a private Docker network; expose only the web app port during local demo.
- Provide OpenStreetMap and provider attribution; comply with ODbL and provider tile/style/API licences.

## 10. Delivery phases

### Phase M0 — Architecture and documentation
- [x] Record Dhaka-first scope and address/map selection flow.
- [x] Record hybrid hosted-online and local-offline architecture.
- [x] Define symmetric destination-along-road-route matching with the Natun Bazar example.
- [x] Review published Geoapify pricing/attribution/API docs and select it as the hosted demo default behind a replaceable adapter; live Dhaka acceptance remains pending.
- [x] Add reproducible bounded Dhaka PBF, OSRM and Planetiler preparation scripts with checksum/licence metadata.
- [ ] Run the extract/import and measure resource/disk usage on the target 8 GB/24 GB machines.

### Phase M1 — Provider and data feasibility
- [x] Integrate Geoapify geocoding, road routing and Leaflet map preview behind backend endpoints.
- [ ] Run live Dhaka coverage, latency and launch-time quota/terms acceptance.
- [ ] Evaluate an alternative hosted provider before any production-scale launch; Geoapify remains replaceable behind an adapter.
- [x] Add a bounded Dhaka-area OSM extract script with buffer, metadata, checksum and attribution.
- [x] Add self-hosted Nominatim Compose import/search/reverse lookup adapter.
- [x] Add self-hosted OSRM MLD route generation and route geometry adapter.
- [x] Add Planetiler MBTiles generation and TileServer GL Compose service with local Leaflet assets.
- [ ] Measure Docker memory, disk, startup time and geocode/route latency on target hardware.
- [x] Document reproducible data-build commands, source snapshot/checksum and ODbL attribution.

### Phase M2 — Database and backend
- [x] Add a one-to-one trip route-geometry table and migration, plus canonical geocoded location fields and migration.
- [x] Add route geometry and routing metadata persistence, plus a migration for existing databases.
- [x] Add Geoapify and local Nominatim/OSRM geocoding/routing adapters and authenticated JSON endpoints; keep provider-specific logic out of trip/matching views.
- [x] Implement ordered Geoapify/local driving route calculation, geometry validation and persistence; route caching remains pending.
- [x] Implement pure-Python directed polyline projection and symmetric nearby-origin overlap helper with unit tests.
- [x] Integrate stored GeoJSON with the symmetric matcher and live trip search; return match direction and approximate route offset.
- [x] Add GeoJSON conversion, symmetric/bypassed-road tests and MySQL matching/block integration tests; Dhaka-specific parallel-road/one-way acceptance remains pending.

### Phase M3 — User interface
- [x] Add Leaflet map and configurable Geoapify/local road-route preview for saved and custom locations.
- [x] Add Bangladesh address search and map-point selection with canonical location persistence.
- [x] Support selecting and confirming a point on the map.
- [x] Show saved road route, origin, destination and ordered waypoints on trip details.
- [x] Compare both road routes and highlight the matched destination point on match cards.
- [x] Explain which destination matches which route and show approximate route offset.
- [ ] Show the road-snapped join/leave point on the map.
- [ ] Improve explicit setup/error guidance when the selected provider is unavailable or offline data has not yet been imported.

### Phase M4 — Dhaka acceptance and later expansion
- [ ] Test representative Dhaka routes, including river crossings and one-way/parallel roads.
- [ ] Tune corridor threshold and document false-positive/false-negative trade-offs.
- [ ] Verify attribution, privacy, service health and resource limits.
- [ ] Only then consider expanding coverage or adding travel modes.

## 11. References

- Leaflet: https://leafletjs.com/
- OpenStreetMap copyright and attribution: https://www.openstreetmap.org/copyright
- OSM tile usage policy: https://operations.osmfoundation.org/policies/tiles/
- OSM Nominatim usage policy: https://operations.osmfoundation.org/policies/nominatim/
- Nominatim installation: https://nominatim.org/release-docs/latest/admin/Installation/
- OSRM API: https://project-osrm.org/docs/
- OSRM source: https://github.com/Project-OSRM/osrm-backend
- Planetiler: https://github.com/onthegomap/planetiler
- TileServer GL: https://github.com/maptiler/tileserver-gl
- OSM Bangladesh extract: https://download.geofabrik.de/asia/bangladesh.html
- Geofabrik data/licensing notes: https://www.geofabrik.de/en/data/download.html
- ODbL: https://opendatacommons.org/licenses/odbl/
- Geoapify pricing and limits: https://www.geoapify.com/pricing/
- MapTiler Cloud pricing and terms: https://www.maptiler.com/cloud/pricing/ and https://www.maptiler.com/terms/cloud/
- LocationIQ pricing: https://www.locationiq.com/pricing/


## 8. Nearby pickup radius (implemented 2026-12-12)

A trip's selected starting point is now a pickup-area anchor rather than an exact canonical-ID requirement. The default `ORIGIN_MATCH_RADIUS_M=1000` means two different saved places can be considered a shared pickup area when their coordinates are within one kilometre. Set the environment variable to tune this for a deployment; values are metres.

- Browse, a trip owner's match page, and the hard connection-request eligibility check all use the same radius-aware matcher.
- Existing identical canonical location IDs continue to match without needing a coordinate fallback.
- Different location IDs require both origin coordinates and a valid haversine distance no greater than the configured radius.
- Destination-to-directed-road-route corridor matching remains a separate rule and is not relaxed by the pickup radius.
- The trip creation page and match/browse pages explain the one-kilometre default.
- Unit tests cover nearby distinct origins, origins outside the radius, and missing origin coordinates.

This radius represents an acceptable pickup-area distance, not a promise that the road-network travel distance between two points is the same as their straight-line distance. A later UX improvement can show both pickup pins and let participants agree on a practical meeting point.
