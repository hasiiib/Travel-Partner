# Database setup

Compose MySQL executes SQL files in database/init/ only when its data volume is first created.

- 01_schema.sql creates the normalized schema.
- 02_seed_data.sql inserts deterministic fictional assessment data.
- The initial model contains 8 related tables.
- activity_logs is seeded with 130 records.

After changing init SQL, deliberately rebuild an empty database volume:

    docker compose down -v
    docker compose up --build

The down -v command permanently deletes the local database volume and its data. Do not use it when you need to preserve data.

Seed account names and emails are fictional; their password_hash values are deliberately not valid login credentials. Authentication must create real password hashes through the application.
