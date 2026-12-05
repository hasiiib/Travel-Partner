# Database setup

Compose MySQL executes SQL files in database/init/ only when its data volume is first created. Files are applied in numeric order:

- 01_schema.sql creates the relational schema and declarative constraints.
- 02_seed_data.sql inserts deterministic fictional assessment data.
- 03_integrity_triggers.sql installs trip, route-stop, request and block validation triggers.
- Connection-request recipients are derived from the referenced trip owner; recipient IDs are not duplicated in the request table.
- 04_views.sql creates three privacy-aware views.
- 05_roles_and_grants.sql creates readonly and trip-manager roles with least-privilege grants and a REVOKE demonstration.
- The initial model contains 8 related tables.
- activity_logs is seeded with 130 records.

The CI workflow creates an empty MySQL 8.4 database, applies the schema and seed files, installs triggers, runs negative integrity tests, creates views and roles, verifies their privileges, and executes the core SQL query pack.

After changing init SQL, deliberately rebuild an empty database volume:

    docker compose down -v
    docker compose up --build

The down -v command permanently deletes the local database volume and its data. Do not use it when you need to preserve data.

Seed account names and emails are fictional; their password_hash values are deliberately not valid login credentials. Authentication must create real password hashes through the application.
