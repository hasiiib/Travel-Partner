# Dhaka Mapping and Road-Route Matching Plan

**Status:** Architecture accepted; pure geometry helper merged; service/UI integration pending  
**Updated:** 2026-12-06  
**Initial coverage:** Dhaka, Bangladesh

## 1. Product decision

Travelers must share the same starting point, but their final destinations may differ. A traveler may join another traveler at the common origin and leave at their own destination if that destination lies along the other traveler's actual road route.

Example:
- Traveler A: Natun Bazar → Badda
- Traveler B: Natun Bazar → Rampura
- If B's selected road route passes through or sufficiently close to A's Badda destination, A and B are a match. A leaves at Badda while B continues to Rampura.
- If B's selected route bypasses Badda, they are not a match merely because the places are geographically nearby.

The rule is symmetric: check whether A's destination lies along B's route, and whether B's destination lies along A's route. A result must identify the traveler who can join and the proposed leave point. Same-origin remains mandatory.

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

## 3. Selected open-source, self-hostable stack

| Need | Direction | Responsibility |
|---|---|---|
| Interactive map | Leaflet | Browser map, place pins, route line and stop markers |
| Road/place data | OpenStreetMap (OSM) | Open geographic data used to build map and road graph |
| Address search / reverse geocoding | Self-hosted Nominatim | Convert address to coordinates and map-selected coordinates to readable place details |
| Road routing | Self-hosted OSRM | Calculate road routes and return route geometry/distance/duration |
| Route matching | Travel Companion Python service | Decide whether either destination lies along the other traveler's route |
| Map tiles | Planetiler + TileServer GL + Dhaka-area MBTiles | Build vector tiles from OSM data and serve Leaflet-compatible raster tiles locally |

All core components are open source and can be operated under our control. No Google Maps key, paid directions API or mandatory third-party hosted geocoding/routing service is part of the target architecture.

### Important operational distinction

OpenStreetMap data is free to use under its licence conditions; public OSM tile servers are not an unlimited free tile-hosting service. The target is to serve our own Dhaka map tiles and operate our own geocoder/router. This gives us control over availability and quotas, but transfers storage, memory, CPU, updates, backups and hosting responsibility to us. Self-hosting is not the same as zero operating cost.

For the tile pipeline, Planetiler will build a bounded Dhaka vector MBTiles package from the OSM PBF extract; TileServer GL will serve map tiles locally. TileServer GL supports both vector and server-rendered raster tiles and supports Leaflet clients. We use its raster endpoint with Leaflet to keep the first UI simple.\n\nKeep service URLs/configuration outside application code. Do not silently fall back to an external provider in a way that leaks a user's searched address.

## 4. Dhaka-first geographic data

- Start with an OSM extract covering Dhaka and a practical surrounding buffer so routes near the boundary are not cut off.
- A Bangladesh regional extract can be the source and clipped to the agreed Dhaka service area during data preparation.
- Keep extract date, source URL, licence/attribution text and processing steps documented.
- Rebuild geocoder, router and tile data from the same documented OSM snapshot where practical.
- Do not download or bundle a full-planet OSM dataset.
- Expand beyond Dhaka only after route accuracy, resource use and tests are acceptable.

The exact Dhaka service boundary and buffer must be recorded before generating production-like extracts.

## 5. Route creation and persistence

1. User enters/selects origin, destination and optional ordered waypoints using address search or the map.
2. Backend resolves and validates each point.
3. OSRM calculates the road route through the ordered points using the initial travel profile.
4. Save route geometry and routing metadata, not just a straight line between endpoints.
5. Display returned road geometry on Leaflet with origin, destination and waypoint markers.

Persist enough information to reproduce/audit a route:
- ordered location/waypoint references and coordinates;
- route geometry (encoded polyline or GeoJSON);
- routing engine and profile;
- distance and estimated duration;
- OSM extract/build identifier;
- calculation timestamp.

Cache identical route calculations where safe. Recalculate when a user changes a route point or when an explicit map-data refresh requires it. Do not call routing on every page render.

## 6. Route-overlap matching algorithm

1. Candidate trips must have the same canonical starting location (same-origin is mandatory).
2. Calculate/store a directed road route for each trip from origin through ordered waypoints to destination.
3. Project each traveler's destination onto the other traveler's route geometry.
4. A destination is on the other route only when its road-snapped point is within a configurable route-corridor distance and its projected position is between the shared origin and the other trip's destination.
5. Check both directions:
   - A's destination lies along B's route → A may travel with B until A's destination.
   - B's destination lies along A's route → B may travel with A until B's destination.
6. Use route direction/progress from the common origin; proximity to an opposite-direction route or a point beyond the route endpoint is not a match.
7. Apply existing filters: active trip/account, departure-time window, available seats, no self-match and bidirectional block exclusion.
8. Return a readable reason and proposed join/leave point.

Start with a configurable corridor threshold (initial test candidate: 250 metres) and tune it against Dhaka road cases. This is a test parameter, not a permanent truth. Straight-line distance must not replace road-route matching: rivers, flyovers, one-way roads and limited crossings make it misleading.

Exact saved waypoint matches should remain a clear positive case. A destination near a road but on an inaccessible parallel road must not be accepted solely because its coordinate is close.

### Implemented geometry foundation (not yet wired into trip search)

The repository now contains app/route_matching.py and tests/test_route_matching.py. The pure-Python helper:
- accepts ordered (latitude, longitude) points and a candidate destination;
- projects the destination onto route segments using a local metre-based approximation suitable for Dhaka-scale geometry;
- enforces a configurable corridor and directed progress, rejecting points behind the origin or beyond the final route endpoint;
- checks both travelers' destinations against the other route and requires identical canonical origin IDs;
- has unit coverage for positive, negative, endpoint, direction and invalid-input cases.

This helper does not geocode addresses, snap destinations to the OSM road graph, call OSRM, store route geometry or alter the live trip-search query. Those integrations remain pending. The initial 250 m corridor is only a test default and must be tuned against real Dhaka road cases.

## 7. Initial travel mode

Start with car/road routing for the Dhaka prototype. Keep the routing adapter profile-aware so bus, bicycle or walking can be added only after suitable OSM tags, profile behavior and product rules are tested. Do not label a car route as a bus route.

## 8. Proposed data model impact

The existing locations reference table stores human-readable place fields. Extend it through a reviewed migration rather than replacing existing location IDs:
- canonical/display name and address fields;
- latitude and longitude;
- optional OSM place identifier and source/provider metadata;
- selected-point validation and uniqueness/normalization rules.

Add a route record or route-geometry record linked to a trip, with geometry, routing profile, engine/build metadata, distance, duration and calculated-at timestamp. Keep ordered waypoints in the existing route-stop concept where possible. Avoid duplicate coordinate copies without a clear ownership rule.

Do not store users' live location or continuously track them. Only planned trip endpoints/waypoints are required.

## 9. Service boundaries and privacy

- Flask calls internal geocoder/router/tile services through configurable base URLs.
- Browser map tiles come from the configured tile server; browser code should not send private form data directly to a third-party geocoder.
- Never send names, phone numbers, account identifiers, chat content or other personal data to mapping services. Only the location query/coordinates needed for the operation may be sent to the configured local service.
- Validate and limit address-query length and request frequency.
- Cache geocoding and route results with a documented refresh strategy.
- Keep services on the private Docker network; expose only the web app port during local demo.
- Provide OpenStreetMap attribution and comply with ODbL and tile-data/style licences.

## 10. Delivery phases

### Phase M0 — Architecture and documentation
- [x] Record Dhaka-first scope and address/map selection flow.
- [x] Record self-hosted open-source stack and service responsibilities.
- [x] Define symmetric destination-along-road-route matching with the Natun Bazar example.
- [ ] Confirm host resource budget and exact Dhaka extract boundary.

### Phase M1 — Data and service feasibility
- [ ] Prepare a small Dhaka-area OSM extract with buffer and attribution.
- [ ] Prototype self-hosted Nominatim import/search/reverse lookup.
- [ ] Prototype self-hosted OSRM route generation and route geometry.
- [ ] Generate Dhaka vector MBTiles from OSM PBF with Planetiler and serve Leaflet-compatible raster tiles through TileServer GL.
- [ ] Measure Docker memory, disk, startup time and geocode/route latency.
- [ ] Document reproducible data-build commands and licences.

### Phase M2 — Database and backend
- [ ] Design migration for canonical locations and coordinates.
- [ ] Add route geometry and routing metadata persistence.
- [ ] Add provider adapters; keep provider-specific logic out of trip/matching views.
- [ ] Implement route calculation, caching and validation.
- [x] Implement pure-Python directed polyline projection and symmetric same-origin overlap helper with unit tests.
- [ ] Integrate the helper with OSRM route geometry and road-snapped destination coordinates; connect it to trip search and return a match explanation.
- [ ] Add positive, negative, boundary, parallel-road, one-way and blocked-user tests.

### Phase M3 — User interface
- [ ] Add Leaflet map and address search.
- [ ] Support selecting and confirming a point on the map.
- [ ] Show road route, origin, destination and ordered waypoints.
- [ ] Show exact join/leave point and a clear match explanation.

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
- Planetiler: https://github.com/onthegomap/planetiler\n- TileServer GL: https://github.com/maptiler/tileserver-gl\n- OSM Bangladesh extract: https://download.geofabrik.de/asia/bangladesh.html
- Geofabrik data/licensing notes: https://www.geofabrik.de/en/data/download.html
- ODbL: https://opendatacommons.org/licenses/odbl/
