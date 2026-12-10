# Travel Companion

A Dhaka-focused ride-sharing companion. Travelers share the same starting point; a trip can match another trip when its destination lies along the other traveler's actual road route.

## Run the app

**Ubuntu / Debian — first-time setup:** open a terminal and copy-paste:

```bash
git clone https://github.com/hasiiib/Travel-Partner.git && cd Travel-Partner && bash scripts/quickstart.sh
```

The setup script checks for required software, installs missing Docker/Python packages on Ubuntu/Debian, starts the app and database, applies safe migrations, waits for the health check, and opens the app in your browser.

**Geoapify API key:** the script checks your local `.env` first. If a key is already saved, it reuses it without prompting. If no key is found, it asks you to enter one (input is hidden). You may leave it blank and configure it later in `.env`. Your key stays on your computer and is never uploaded to GitHub.

**Windows / macOS:** install and start Docker Desktop first, then run the same command in Git Bash (Windows) or Terminal (macOS).

## Upgrade an existing installation

When a newer version is available, run this from your existing project folder:

```bash
cd ~/Travel-Partner && git switch main && git pull --ff-only origin main && bash scripts/quickstart.sh
```

This updates your local code to the latest `main` branch, rebuilds/restarts the app, checks the database, applies any new migrations, and opens the updated app in your browser. Your existing local `.env` file (including the Geoapify key), generated secrets, and Docker database volume are preserved.

If Git refuses to switch or pull because you have uncommitted changes, commit or stash those changes first, then rerun the upgrade command. Do not use `docker compose down -v` during an upgrade; that permanently deletes the database volume and its data.

## Stop the app

To stop the app without deleting your data:

```bash
cd ~/Travel-Partner && docker compose down
```

> Never use `docker compose down -v` unless you intentionally want to permanently delete the database and all its data.

## What it does

- Create trips with a shared starting point and different destinations.
- Match trips using directed road-route geometry, not straight-line distance.
- Search Dhaka locations, select map pins, and reuse private saved places.
- Manage profiles, trip requests, seats, blocks and trip history.

## Technology

Python / Flask · MySQL 8.4 · Docker Compose · Leaflet · Geoapify (optional hosted geocoding/routing)

## Project information

- [Product scope and roadmap](docs/PRODUCT_SPEC.md)
- [Current implementation status](docs/PROJECT_STATUS.md)
- [Project journal, decisions, progress and error log](docs/PROJECT_JOURNAL.md)
- [Architecture and database design](docs/ARCHITECTURE.md)
- [Mapping, API quotas, caching and route matching](docs/MAPPING_AND_ROUTE_MATCHING.md)
- [Local setup and troubleshooting](docs/LOCAL_DEVELOPMENT.md)
- [Security and privacy](docs/SECURITY.md)
- [Development guidelines](docs/DEVELOPMENT_GUIDELINES.md)

## License

The Travel Companion project code and its accompanying documentation are licensed under the [MIT License](LICENSE). You may use, modify and distribute them subject to the license terms.

This license does not replace or change the terms of third-party software, map data, tiles or services used by the project. In particular, OpenStreetMap data is subject to the Open Database License (ODbL) and requires appropriate attribution; Geoapify and other providers remain subject to their own terms. See the relevant provider and data-source notices before redistributing data or deploying the application.

## Important

This is a local development/academic project, not a public hosted service. The initial service area is Dhaka and uses a versioned geographic boundary envelope; it is not an authoritative DNCC/DSCC boundary. Verify live mapping coverage, current provider quotas and terms before public launch.
