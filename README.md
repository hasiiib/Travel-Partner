# Travel Companion

Route-aware travel companion discovery: travelers with the same starting point can find others whose destination lies along their planned road route.

**Current deliverable:** Fast, solo-built DBMS mini project  
**Stack:** Python Flask + MySQL 8.4 + HTML/CSS/JavaScript  
**Primary run mode:** GitHub Codespaces  
**Portable demo mode:** Docker Compose on Windows, macOS and Linux  
**Mapping:** Dhaka-first Geoapify online mode plus optional Nominatim/OSRM/Planetiler/TileServer GL offline profile; local data preparation and acceptance still required

## Run from GitHub in your browser

1. Open this repository on GitHub and select branch main.
2. Select Code → Codespaces → Create codespace.
3. Wait for the environment to build. Docker Compose starts Flask and MySQL; schema and seed data initialize on the first database-volume creation.
4. Open forwarded port 5000, labelled Travel Companion Web App.

This uses GitHub-hosted Codespaces compute. The normal repository page does not execute Flask or MySQL. Codespaces availability and usage limits depend on your account and plan.

## Run a downloaded copy (Windows / macOS / Linux)

For Ubuntu/Debian, you do not need to pre-install Docker, Docker Compose or Python 3: the quickstart detects missing packages and installs them automatically. It starts the Docker service, handles the common Docker socket permission case, builds the containers, waits for the Flask+MySQL health check, applies repeatable additive migrations and opens the app in your default browser when ready. The operating system may request your sudo password to authorize package/service installation; no separate installer confirmation is required.

On Windows 10/11 and macOS, install and start Docker Desktop once (WSL 2 backend recommended on Windows; choose the build matching your Mac CPU). Then run this **single command** in Terminal (macOS/Linux) or Git Bash (Windows):

    git clone https://github.com/hasiiib/Travel-Partner.git && cd Travel-Partner && bash scripts/quickstart.sh

The quickstart creates a private local `.env` on first run and preserves existing credentials and ports on later runs. If a Geoapify key is already saved in `.env`, it is reused silently; if it is missing, the script offers one optional hidden-input prompt. You can change the key yourself at any time by editing `.env` and rerunning the command. Without a key, the app still starts, but live road routing and geometry-based matching need the key. You do not need to install Python or MySQL separately on the host.

The script never uploads your key. Never paste it into source code, a URL, screenshots or GitHub, and never commit `.env`; it is ignored by Git and excluded from the Docker build context. For an existing clone, run `bash scripts/quickstart.sh` from the repository directory.

If ports 5000 or 3306 are already in use, change APP_PORT_PUBLISHED and/or MYSQL_PORT_PUBLISHED in .env. Trip creation now previews a Geoapify road route on Leaflet and, when the key is configured, saves its geometry for route-based matching. The profile editor stores private optional details and serves profile photos only to the signed-in owner. Photos persist in the ignored local `instance/private_uploads` directory mounted into the web container; this folder is excluded from Git and Docker build context. Fare amounts are stored in paisa; the owner's percentage is applied first and the remainder is divided among accepted passengers. The browser never receives the server geocoding/routing key.

## Database initialization

On the first run, MySQL automatically executes the SQL files in database/init/:
- 01_schema.sql — initial relational schema (9 tables, including saved road-route geometry).
- 02_seed_data.sql — deterministic fictional sample data (130 activity-log rows).
- 03_integrity_triggers.sql — trip, route-stop, request and block validation triggers.
- 04_views.sql — privacy-aware public profile, trip and request views.
- 05_roles_and_grants.sql — least-privilege MySQL roles and GRANT/REVOKE demonstration.
- 06_performance_indexes.sql — additional composite index for activity-log lookups.

For an existing database created before route geometry was added, apply the required migration files once as a MySQL administrator: first `database/migrations/20261206_add_trip_route_geometry.sql`, then `database/migrations/20261207_add_geocoded_locations.sql`. The quickstart automatically applies the repeatable `database/migrations/20261208_dhaka_rides_and_profiles.sql` migration. Do not delete your database volume just to apply migrations. MySQL initialization scripts run only when its data directory is empty. After intentionally changing the initial schema/seed, rebuild the local volume with docker compose down -v followed by docker compose up --build. Warning: down -v permanently deletes the database volume and its data.

## Project concept

Travelers share the same starting point; final destinations do not need to be identical. Either traveler's destination can be an intermediate point along the other traveler's actual road route. Example: Natun Bazar → Badda can match Natun Bazar → Rampura only when the selected road route to Rampura passes through/near Badda. The app should explain the join/leave point.

## Mapping direction

Dhaka is the first geographic scope. The trip form supports readable saved locations, Bangladesh address search and confirmed map-point selection; users do not type coordinates. Geoapify resolves places internally and stores reusable canonical place IDs and coordinates.

We will support two configurable modes:
- **Online:** optional hosted map tiles, geocoding and routing APIs. Geoapify is the selected online demo provider because its published free plan lists 3,000 credits/day and up to 5 requests/second, but it has limited commercial use, attribution requirements and no stated free-plan SLA. Dhaka coverage, current terms and reliability must be tested before relying on it for a real multi-user launch.
- **Offline/local:** Leaflet + local Dhaka OSM data + Nominatim + OSRM + Planetiler/TileServer GL. Download the data and required software/images once; after setup, the local app can run without an internet connection.

Hosted API keys and service URLs will be configuration, never hard-coded or committed. Online and offline modes must be explicit; the app must not silently send address searches to an external provider. The Python matching algorithm remains our own and works with route geometry from either mode.

See docs/MAPPING_AND_ROUTE_MATCHING.md for provider evaluation, quotas, privacy, licensing, offline data preparation and route matching. Geoapify geocoding/routing and the Leaflet route preview support saved and custom canonical places. Route geometry is stored for new trips when the selected mapping provider is available, shown on trip details and compared on match cards. The matching query checks both directions against directed road geometry. Address search and confirmed map-point selection create reusable canonical location records. The local/offline provider and data-preparation pipeline are implemented; importing and validating the Dhaka data remains a setup/acceptance task.

## Security and privacy

See docs/SECURITY.md. The project uses local development credentials only. Do not commit .env files, real personal data or usable credentials. Docker Compose disables Flask debug mode by default. The app supports password-hashed registration/login, CSRF-protected forms, Flask sessions, trip creation with ordered route stops and owner-only trip cancellation. Road-route matching uses saved directed GeoJSON geometry when available; older trips without saved geometry are not eligible for geometry matches. Same-origin, departure window, available seats, active account and bidirectional block filters remain enforced. Connection requests can be sent, accepted, declined or cancelled; accepting reserves a seat transactionally. Travelers can manage private travel preferences and block/unblock other users. Login and registration POSTs have per-IP rate limits.

## Cross-platform policy

See docs/PLATFORM_SUPPORT.md. GitHub Actions tests the Python app on Windows, macOS and Linux and tests a clean MySQL 8.4 schema build on Linux. Automated tests are not a claim of manual testing on every host/Docker Desktop version.

## Key documents

- docs/PRODUCT_SPEC.md — scope and features
- docs/ROADMAP.md — delivery phases and gates
- docs/PROJECT_STATUS.md — current progress and implementation status
- docs/MAPPING_AND_ROUTE_MATCHING.md — mapping stack, address/coordinate behavior, route algorithm, Dhaka data and implementation plan
- docs/ARCHITECTURE.md — execution and technical design
- docs/DECISIONS.md — accepted product/technical decisions
- docs/LOCAL_DEVELOPMENT.md — Codespaces and downloaded-copy instructions
- docs/PLATFORM_SUPPORT.md — OS support policy and portability rules
- docs/ERD.md — initial ERD and normalization notes
- docs/DATA_DICTIONARY.md — draft data dictionary, functional dependencies and 3NF review
- docs/DBMS_REQUIREMENTS_CHECKLIST.md — provisional assignment acceptance checklist
- docs/SQL_CATALOG.md — query, view, role and performance catalogue
- docs/SUBMISSION_SQL.md — clean-run instructions for the consolidated SQL package
- docs/SECURITY.md — security and privacy baseline
- docs/PRESENTATION_GUIDE.md — setup, repeatable live demo, DBMS talking points and known limitations
- database/README.md — schema, seed and trigger initialization

## Working rules

- GitHub is the source of truth for source, SQL, docs and progress.
- Codespaces is the no-local-download browser option; it is cloud compute.
- Docker Compose is the portable downloaded-repository option.
- MySQL is the required DBMS; no external database/API is required for the current academic baseline.
- Never commit secrets, real personal data or usable sample passwords.
- Do not mark assignment requirements complete without executable artifacts and evidence.
