# Database setup

Compose MySQL executes SQL files in database/init/ only when its data volume is first created. Files are applied in numeric order:

- 01_schema.sql creates the relational schema and declarative constraints.
- 02_seed_data.sql inserts deterministic fictional assessment data.
- 03_integrity_triggers.sql installs trip, route-stop, request and block validation triggers.
- Connection-request recipients are derived from the referenced trip owner; recipient IDs are not duplicated in the request table. The Flask app connects as `travel_app` using the default `travel_app_role`.
- 04_views.sql creates three privacy-aware views.
- 05_roles_and_grants.sql creates readonly, trip-manager and restricted application roles; it revokes broad bootstrap privileges from the Compose/CI `travel_app` account.
- 06_performance_indexes.sql adds the actor/date composite activity-log index.
- `database/migrations/20261206_add_trip_route_geometry.sql` upgrades an existing pre-route-geometry database; apply it once as a MySQL administrator. `database/migrations/20261207_add_geocoded_locations.sql` adds address labels, coordinates and provider place IDs to existing locations. Fresh databases already get both structures from 01_schema.sql.
- database/submission/travel_companion_submission.sql combines all six initialization scripts and the current Dhaka ride/profile, participant history, saved locations, trip deletion, one-hour listing lifecycle, public replacement, and controlled route endpoint replacement migrations into one clean-run submission file.
- `database/migrations/20261211_trip_delete_privilege.sql` grants the restricted application role the DELETE privilege needed for owner-authorized removal of trips before any passenger joins; quickstart applies it automatically to existing volumes.
- The relational model includes canonical geocoded locations, provider-calculated road geometry, participant/history records, private saved locations, replacement offers, and in-app notifications with foreign keys and query-oriented indexes.
- activity_logs is seeded with 130 records.

The CI workflow creates an empty MySQL 8.4 database, applies schema and seed files, installs validation/audit triggers, runs positive and negative trigger tests, creates views and roles, verifies their privileges, executes the core query pack, captures EXPLAIN evidence before/after the actor/date index, and rebuilds a clean database from the consolidated submission script.

After changing init SQL, deliberately rebuild an empty database volume:

    docker compose down -v
    docker compose up --build

The down -v command permanently deletes the local database volume and its data. Do not use it when you need to preserve data.

Seed account names and emails are fictional; their password_hash values are deliberately not valid login credentials. Authentication must create real password hashes through the application.


## Dhaka ride/profile migration
`migrations/20261208_dhaka_rides_and_profiles.sql` is additive and repeatable. It creates the private `user_profiles` extension table and adds vehicle/fare columns to existing trips. It does not delete or recreate existing data. The Ubuntu/macOS/Linux quickstart applies it automatically after the app/database health check. To apply manually, run it as a MySQL administrator against `travel_companion`. Back up the database first as with any schema change.


## Trip listing lifecycle and public replacement migrations
- `migrations/20261212_trip_listing_ttl.sql` adds persisted one-hour listing expiry fields. The quickstart applies it automatically to existing volumes; the trip-expiry worker deactivates expired listings without deleting history.
- `migrations/20261213_public_trip_replacement.sql` stores each accepted passenger's qualifying source route, replacement opt-in/out decisions and in-app notices. It is repeatable and applied by quickstart.
- Both migrations are included in the consolidated SQL submission file. The CI MySQL build applies each migration twice to verify repeatability.

- `migrations/20261214_atomic_trip_route_replacement.sql` updates route integrity triggers to permit endpoint-stop replacement only while the Flask transaction sets its scoped session flag. Quickstart applies it automatically; CI applies it twice and verifies the trigger set.

- `migrations/20261214_atomic_trip_route_replacement.sql` updates the endpoint/stop triggers so only the controlled replacement transaction can swap route endpoints; direct endpoint edits remain blocked.
