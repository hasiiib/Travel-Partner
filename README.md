# Travel Companion

Route-aware travel companion discovery: travelers with the same starting point can find others whose destination lies along their planned route.

**Current deliverable:** Fast, solo-built DBMS mini project  
**Stack:** Python Flask + MySQL 8.4 + HTML/CSS/JavaScript  
**Primary run mode:** GitHub Codespaces  
**Portable demo mode:** Docker Compose on Windows, macOS and Linux

## Run from GitHub in your browser

1. Open this repository on GitHub and select branch `main`.
2. Select Code → Codespaces → Create codespace.
3. Wait for the environment to build. Docker Compose starts Flask and MySQL; schema and seed data initialize on the first database-volume creation.
4. Open forwarded port 5000, labelled Travel Companion Web App.

This uses GitHub-hosted Codespaces compute. The normal GitHub file-view page does not execute Flask or MySQL. Codespaces availability and usage limits depend on your account and plan.

## Run a downloaded copy (Windows / macOS / Linux)

Install Docker first:
- Windows 10/11: Docker Desktop (WSL 2 backend recommended).
- macOS: Docker Desktop matching Apple Silicon or Intel.
- Linux: Docker Engine and Docker Compose v2 plugin.

Then extract/clone the repository, open a terminal in the project folder and run the same command on all three systems:

    docker compose up --build

Open http://localhost:5000. Stop with Ctrl+C. Database connectivity can be checked at http://localhost:5000/health/db. Register at /auth/register or sign in at /auth/login. The instructor does not need Python or MySQL installed separately. Docker is required.

If ports 5000 or 3306 are already in use, copy .env.example to .env and change APP_PORT_PUBLISHED and/or MYSQL_PORT_PUBLISHED. Compose reads .env automatically. Never commit a real .env file.

## Database initialization

On the first run, MySQL automatically executes the SQL files in database/init/:
- 01_schema.sql — initial relational schema (8 tables).
- 02_seed_data.sql — deterministic fictional sample data (130 activity-log rows).
- 03_integrity_triggers.sql — trip, route-stop, request and block validation triggers.
- 04_views.sql — privacy-aware public profile, trip and request views.
- 05_roles_and_grants.sql — least-privilege MySQL roles and GRANT/REVOKE demonstration.
- 06_performance_indexes.sql — additional composite index for activity-log lookups.

MySQL initialization scripts run only when its data directory is empty. After intentionally changing the initial schema/seed, rebuild the local volume with docker compose down -v followed by docker compose up --build. Warning: down -v permanently deletes the database volume and its data.

## Project concept

Travelers share the same starting point; final destinations do not need to be identical. A candidate destination can be an intermediate stop along another traveler's route. The academic prototype uses ordered route-stop records in MySQL and does not depend on online map/routing APIs.

## Security and privacy

See docs/SECURITY.md. The project uses local development credentials only. Do not commit .env files, real personal data or usable credentials. Docker Compose disables Flask debug mode by default. The app supports password-hashed registration/login, CSRF-protected forms, Flask sessions, trip creation with ordered route stops and owner-only trip cancellation. Route-aware matching now finds trips with the same origin whose final destination appears along the current user's route; block relationships are excluded. Connection requests can be sent, accepted, declined or cancelled; accepting reserves a seat transactionally. Travelers can manage private travel preferences and block/unblock other users. Login and registration POSTs have per-IP rate limits.

## Cross-platform policy

See docs/PLATFORM_SUPPORT.md. GitHub Actions tests the Python app on Windows, macOS and Linux and tests a clean MySQL 8.4 schema build on Linux. Automated tests are not a claim of manual testing on every host/Docker Desktop version.

## Key documents

- docs/PRODUCT_SPEC.md — scope and features
- docs/ROADMAP.md — ASAP delivery gates
- docs/ARCHITECTURE.md — execution and technical design
- docs/LOCAL_DEVELOPMENT.md — Codespaces and downloaded-copy instructions
- docs/PLATFORM_SUPPORT.md — OS support policy and portability rules
- docs/ERD.md — initial ERD and normalization notes
- docs/DATA_DICTIONARY.md — draft data dictionary, functional dependencies and 3NF review
- docs/DBMS_REQUIREMENTS_CHECKLIST.md — provisional assignment acceptance checklist
- docs/SQL_CATALOG.md — query, view, role and performance catalogue
- docs/SUBMISSION_SQL.md — clean-run instructions for the consolidated SQL package
- docs/SECURITY.md — security and privacy baseline
- database/README.md — schema, seed and trigger initialization
- docs/DECISIONS.md — accepted product decisions
- docs/PROJECT_STATUS.md — current progress

## Working rules

- GitHub is the source of truth for source, SQL, docs and progress.
- Codespaces is the no-local-download browser option; it is cloud compute.
- Docker Compose is the portable downloaded-repository option.
- MySQL is the required DBMS; no external database/API is required now.
- Never commit secrets, real personal data or usable sample passwords.
- Do not mark assignment requirements complete without executable artifacts and evidence.
