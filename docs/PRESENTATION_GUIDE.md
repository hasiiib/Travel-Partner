# Presentation and live demo guide

This guide is the repeatable 6–8 minute walkthrough for the Travel Companion DBMS project.

## 1. What the project solves

Travel Companion helps travelers who share a starting point find other travelers whose actual ordered road route passes near the other traveler's final destination.

The matching rule is route-based, not straight-line distance-based:

- Both trips must use the same canonical starting location ID.
- Either final destination may lie on or near the other trip's directed road geometry.
- Intermediate waypoints are passed through in their selected order.
- The app keeps the departure window, available-seat, active-account, self-match and bidirectional block filters.
- The match card explains which destination is near which road route and displays both routes on a map.

## 2. Start the demo

### Fresh installation

1. Install Docker Desktop and start Docker.
2. Copy `.env.example` to `.env`.
3. Set a private `FLASK_SECRET_KEY`, strong local MySQL passwords and your Geoapify key in `.env`.
4. Keep `.env` local. It is ignored by Git; never paste the key into source files or commit it.
5. Start the app:

```bash
docker compose up --build -d
docker compose ps
```

6. Open [http://localhost:5000](http://localhost:5000).
7. Before the demo, run `bash scripts/check_geoapify.sh` to verify that the configured key can geocode two Dhaka places and calculate a driving route. The script prints route metrics only; it never prints the key.

### Existing database

If the database volume was created before route geometry and geocoded-place support, start the database and apply both migrations in this order:

```bash
docker compose up -d db
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < database/migrations/20261206_add_trip_route_geometry.sql
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < database/migrations/20261207_add_geocoded_locations.sql
docker compose up --build -d
```

Do not delete the database volume to apply migrations. A fresh database receives the latest schema automatically.

## 3. Live demo scenario

Use two separate browser profiles so two accounts can act as two travelers.

### Traveler A: short route

1. Register account A.
2. Create a trip with starting point **Dhaka** and final destination **Chattogram**.
3. Choose a departure time.

### Traveler B: longer route

1. Register account B in another browser profile.
2. Create a trip with the same searched starting place **Dhaka**.
3. Add **Cumilla** and **Chattogram** as ordered intermediate stops.
4. Set **Cox's Bazar** as the final destination.
5. Preview the driving route and save the trip.

The same searched Dhaka place is deduplicated by the Geoapify place ID, so both trips use the same canonical origin record. If the place search returns different provider results, check the displayed place label and select the same saved canonical origin for both trips.

### Show route-based matching

1. In account A, open the Dhaka → Chattogram trip and choose **Find route matches**.
2. Account B's road route passes through Chattogram, so A's destination is on/near B's route.
3. Open the match card: it explains the direction and shows both road routes plus the destination marker.
4. In account B, open the longer trip's matches. The same relationship is described from the opposite traveler's perspective.
5. Send a join request from one account and accept it from the other account to demonstrate the connection workflow.

If a real provider route differs from the expected corridor, inspect the actual map rather than claiming a match. The route corridor is configurable through `ROUTE_MATCH_CORRIDOR_M` and the default 250 m value still needs Dhaka acceptance tuning.

## 4. What to point out to the DBMS evaluator

Use [the table-by-table 3NF proof](3NF_PROOF.md) to explain candidate keys, functional dependencies, 1NF/2NF/3NF and the JSON payload caveat.

- **Relational model:** users, locations, trips, ordered trip stops, saved trip route geometry, preferences, connection requests, blocks and activity logs.
- **Canonical place identity:** `locations.provider + provider_place_id` deduplicates searched/map-selected places; coordinates are stored internally.
- **Ordered route:** `trip_stops.stop_order` preserves intermediate-stop order.
- **Route geometry:** `trip_route_geometry` stores provider, profile, GeoJSON, distance, duration and calculation time, one row per trip.
- **Integrity:** foreign keys, uniqueness, check constraints and cascading trip-route cleanup.
- **Security:** authenticated mapping endpoints, CSRF protection, rate limits, backend-only Geoapify key and least-privilege application role.
- **Matching:** same canonical origin, symmetric directed-geometry corridor check and existing account/departure/seat/block filters.
- **Performance and governance:** indexes, views, triggers, role grants and the consolidated SQL submission.

Useful read-only SQL for the demonstration:

```sql
SELECT location_id, display_name, latitude, longitude, provider, provider_place_id
FROM locations
WHERE provider = 'geoapify'
ORDER BY location_id DESC;

SELECT trip_id, provider, profile, distance_m, duration_s, calculated_at,
       JSON_TYPE(geometry_json) AS geometry_type
FROM trip_route_geometry
ORDER BY trip_id DESC;

SHOW FULL TABLES;
SHOW TRIGGERS FROM travel_companion;
```

## 5. Validation commands

Run Python tests:

```bash
python -m unittest discover -s tests -v
```

Run the full Docker app:

```bash
docker compose up --build
```

GitHub Actions also validates Python on Ubuntu, Windows and macOS, MySQL 8.4 clean schema/consolidated SQL/integration tests, database migrations and browser JavaScript syntax.

## 6. Current boundaries to state honestly

- The first address/map-selection release is Bangladesh-focused.
- The online demo uses Geoapify for geocoding/routing and OpenStreetMap tiles with attribution.
- No live Dhaka-wide route-coverage acceptance has been completed; parallel roads, bridges, one-way streets and corridor distance still need field testing.
- The default 250 m matching corridor is a prototype setting, not a proven universal threshold.
- The OSM public tile endpoint is for a small demo and must be used under its published usage policy.
- A bounded Dhaka offline profile is implemented with Nominatim, OSRM, Planetiler, TileServer GL and bundled Leaflet assets. It still requires the local data-preparation pipeline to be run and hardware/coverage acceptance; do not claim it has been validated until those checks are complete.
- OTP/phone verification, payments and public production hosting are not part of this presentation build.
- Existing trips created before route geometry was saved need a route recalculation before they can participate in geometry matching.

## 7. Shut down safely

```bash
docker compose down
```

This stops containers and preserves the database volume. Avoid `docker compose down -v` unless you intentionally want to delete the local database.
