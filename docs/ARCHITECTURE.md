# Technical Architecture — GitHub-First Development

**Status:** Active architecture  
**Updated:** 2026-12-06

## Execution modes

### Browser-first: GitHub Codespaces
GitHub stores source and documentation. Codespaces supplies a browser-based development container. Docker Compose starts Flask and MySQL 8.4. Port 5000 is forwarded to the browser.

This avoids installing Python/MySQL on the user's computer, but compute runs in GitHub-hosted Codespaces, not on the normal repository page or the user's physical machine.

### Instructor portable mode: Docker Compose
A downloaded ZIP/clone runs with docker compose up --build on a computer with Docker. Python and MySQL run in containers; the instructor does not separately install those runtimes. Docker itself is required.

## Current application stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python 3.12 + Flask |
| Database | MySQL 8.4 (MySQL 8.0+ target) |
| Container orchestration | Docker Compose |
| Browser development | GitHub Codespaces |
| CI | GitHub Actions |
| Tests | Python unittest and MySQL integration tests |

## Planned Dhaka mapping stack

| Layer | Technology | Role |
|---|---|---|
| Browser map | Leaflet | Map, search-result pins, route line and waypoints |
| Geographic source | OpenStreetMap | Road network and place data |
| Geocoder | Self-hosted Nominatim | Address search and reverse lookup |
| Road router | Self-hosted OSRM | Directed road route and geometry |
| Map tiles | Planetiler + TileServer GL + Dhaka MBTiles | Build and serve local Leaflet-compatible map tiles |
| Matching | Python application service | Same-origin, symmetric destination-on-route corridor test |
| Storage | MySQL migration + route metadata | Canonical places, internal coordinates and route calculation records |

This is planned architecture, not a claim that services are already integrated. Public OSM tile, Nominatim and OSRM demo servers are not production dependencies. OpenStreetMap data is openly available under licence conditions, but self-hosting requires storage, memory, CPU and data maintenance.

## Mapping request flow

~~~text
User enters address or selects a point on Leaflet
        |
        v
Flask backend -> internal Nominatim (resolve address / reverse lookup)
        |
        v
Canonical location + internal coordinates
        |
        v
Flask backend -> internal OSRM (ordered road route)
        |
        v
Persist route geometry + engine/profile/data version + distance/duration
        |
        v
Leaflet displays route from our configured tile service
        |
        v
Python matching checks both destinations against the other directed route
~~~

Forms use readable place names/addresses. Coordinates are necessary internally but are not manually entered by the user. No live GPS tracking is part of this design.

## Route matching direction

- Require the same canonical origin.
- Calculate a road route from origin through each trip's ordered waypoints to destination.
- Check whether A's destination lies within the directed corridor of B's route, and whether B's destination lies within A's route.
- A valid match identifies the traveler who can leave at the matched destination.
- Use road snapping, distance-to-polyline and along-route progress; do not use straight-line distance alone.
- Retain existing trip status, time-window, seat, self-match and bidirectional block filters.

Detailed algorithm, Dhaka data preparation, service setup phases and test cases are maintained in docs/MAPPING_AND_ROUTE_MATCHING.md.

## Database model direction

Existing entities include users, locations, routes/route_stops, trips, travel_preferences, connection_requests, blocks and activity_logs. Any mapping migration must preserve current location IDs and ordered route stops. Proposed additions include canonical place metadata, latitude/longitude, route geometry and routing-engine metadata. Migration design and normalization review are required before schema changes.

## Configuration and safety

- Use environment variables for database and internal service connection settings.
- Compose credentials are development-only placeholders.
- Never use MySQL root from Flask.
- Store password hashes only.
- Use parameterized SQL.
- Keep secrets out of Git.
- Create least-privilege database users for GRANT/REVOKE demonstration.
- Keep geocoder/router/tile services on the private Docker network; expose only the web app port in the local demo.
- Do not send names, phone numbers or profile data to mapping services.
- Keep OSM attribution and comply with ODbL plus tile/style licences.

## Deferred

Mobile client, public production hosting, managed cloud database, OTP, live GPS, payments and push notifications.
