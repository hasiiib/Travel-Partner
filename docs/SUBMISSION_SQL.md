# Consolidated SQL Submission

**File:** `database/submission/travel_companion_submission.sql`  
**Target:** MySQL 8.4  
**Purpose:** One executable SQL file containing the current database deliverables.

## Included sections

1. Database and eight-table schema, constraints and initial indexes.
2. Fictional deterministic seed data.
3. BEFORE validation and AFTER audit triggers.
4. Three privacy-aware views.
5. Readonly and trip-manager roles with GRANT/REVOKE.
6. Actor/date composite activity-log index.

## Run on a clean database

The script is intended for a clean MySQL instance. It does not drop an existing database. Do not run it over an already initialized copy because triggers and the performance index are created without duplicate-object guards. The `travel_app` account must exist before the script runs; Docker Compose creates it from MYSQL_USER/MYSQL_PASSWORD.

With MySQL installed on the host:

```bash
mysql -u root -p < database/submission/travel_companion_submission.sql
```

Using the project's Docker Compose database container:

```bash
docker compose up -d db
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD"' < database/submission/travel_companion_submission.sql
```

## Verification scripts

After the submission script succeeds, the following scripts test the database:

- `database/tests/01_integrity_negative_tests.sql` — invalid writes must be rejected.
- `database/tests/03_trigger_positive_tests.sql` — request audit triggers must write expected log rows.
- `database/tests/02_dbms_feature_tests.sql` — views, masked columns and role grants.
- `database/queries/01_core_queries.sql` — 17 documented query examples.
- `database/tests/03_performance_index_test.sql` — actor/date composite index structure.

The GitHub Actions workflow performs these checks and also rebuilds a clean database from the consolidated file.

## Important notes

- The seed users are fictional; seed password_hash values are not login credentials.
- Database roles are not login users. Assign roles only to appropriately authenticated DB accounts.
- Views hide selected columns but do not provide row-level security.
- The exact assignment handout was not available during this draft; verify required SQL categories and report formatting before final submission.
