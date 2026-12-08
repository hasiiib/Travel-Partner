# Run Travel Companion — GitHub Browser or Windows/macOS/Linux

The project uses the same Docker Compose services on every host. The downloaded-copy workflow does not require Python or MySQL to be installed directly on the host.

## Option A — GitHub Codespaces (no local project download)

1. Open the repository on GitHub and switch to main.
2. Click Code → Codespaces → Create codespace.
3. Wait for the dev container to build. It includes Python and starts MySQL 8.4 through Compose.
4. Flask listens on port 5000. Open the forwarded Travel Companion Web App port in the Ports tab/browser.
5. The app reaches MySQL at host db, port 3306.

This runs on GitHub-hosted Codespaces compute, not on the normal repository page and not on your physical computer. Usage limits and billing depend on your GitHub account/plan. Stop/delete the Codespace when finished.

## Option B — Windows 10/11

1. Install Docker Desktop and enable its recommended WSL 2 backend.
2. Start Docker Desktop and wait until its engine is running.
3. Download/extract the repository ZIP or clone it.
4. Open PowerShell or Windows Terminal in the project directory.
5. Run:

       docker compose up --build

6. Open http://localhost:5000.
7. Stop with Ctrl+C. To stop/remove containers later, run docker compose down.

## Option C — macOS (Intel or Apple Silicon)

1. Install the Docker Desktop build matching your Mac CPU.
2. Start Docker Desktop.
3. Open Terminal in the extracted/cloned project directory.
4. Run:

       docker compose up --build

5. Open http://localhost:5000. Stop with Ctrl+C.

## Option D — Ubuntu/Debian (recommended one-command setup)

1. Clone the repository and enter its directory.
2. Run:

       bash scripts/quickstart.sh

The quickstart detects and installs missing Docker Engine, Docker Compose v2 and Python 3 packages using apt, starts the Docker service, and uses sudo for Docker only when the current account lacks socket access. It creates or preserves the local .env, reuses an existing Geoapify key without prompting, starts the containers, waits for the database health check, applies safe repeatable migrations and opens the app in the default browser. The operating system may request your sudo password for installation/service authorization.

If a Geoapify key is not already configured, the script offers one optional hidden-input prompt. You can instead leave it blank and edit .env manually later. Rerunning the same command after changing .env applies the new key without losing the database.

To stop the app later, run docker compose down. This keeps the database volume and its data. Never use docker compose down -v unless you intentionally want to permanently erase the database volume.

## Windows/macOS note

Install and start Docker Desktop once using its official installer. The quickstart can use the existing Docker Desktop engine, but does not attempt a silent installation of the desktop application.

## Configuration and data

- Flask binds to 0.0.0.0:5000 inside the container.
- MySQL host inside the Compose network: db, port 3306.
- Database name: travel_companion.
- App account: travel_app (restricted by travel_app_role).
- Database connectivity check: http://localhost:5000/health/db.
- Defaults are development-only and not for public deployment.
- Copy .env.example to .env to change published ports/passwords. Do not commit .env.
- MySQL schema and seed files are under database/init/ and run automatically only on the first empty database volume.
- If reusing a database created before road-route persistence, apply `database/migrations/20261206_add_trip_route_geometry.sql` and then `database/migrations/20261207_add_geocoded_locations.sql` once as a MySQL administrator. Fresh installs already include the table; do not delete the database volume just for this migration.
- Data persists in the named Docker volume travel_companion_mysql_data.
- To intentionally delete the database volume and all its data, run docker compose down -v. This is destructive.

## Troubleshooting

- Docker command not found on Ubuntu/Debian: rerun bash scripts/quickstart.sh; it attempts to install Docker Engine and Compose v2 automatically.
- Docker daemon unavailable: the quickstart attempts to start the Linux Docker service; on Windows/macOS, open Docker Desktop and wait for its engine to start.
- Browser did not open: visit the App URL printed by the quickstart (normally http://localhost:5000).
- Port 5000 or 3306 is busy: set APP_PORT_PUBLISHED or MYSQL_PORT_PUBLISHED in .env.
- MySQL is still starting: wait for its health check; the web service depends on it.
- SQL changes do not appear: init scripts run only on an empty volume. Back up important data, then deliberately rebuild the volume if appropriate.
- Windows path contains spaces: run commands from Windows Terminal/PowerShell; Compose handles mounted project paths.
- Codespaces does not open the app automatically: use the Ports tab and visit port 5000.

## Optional Dhaka offline mapping profile

The app can explicitly switch from Geoapify to local Nominatim + OSRM + TileServer GL. No silent fallback occurs.

1. Install `osmium-tool` (Ubuntu: `sudo apt install osmium-tool`; macOS: `brew install osmium-tool`).
2. Prepare the bounded Dhaka extract, OSRM graph and vector MBTiles:

```bash
bash scripts/prepare_offline_mapping.sh
```

3. Start the app with the offline Compose override:

```bash
docker compose -f compose.yaml -f compose.offline.yaml up --build -d
```

4. Wait for the Nominatim import to complete before testing address search. The app and local tile server are bound to loopback; Nominatim and OSRM stay on the private Compose network.

For a direct local Python run rather than Docker, install the pinned Leaflet distribution first with `bash scripts/install_frontend_assets.sh`. The Dockerfile builds and bundles these assets automatically.

See [data/README.md](../data/README.md) for the source extract, bounding box, checksums, resource starting points and cleanup details. The offline profile has not yet been measured on the target 8 GB/24 GB machines; run acceptance tests before relying on it.
