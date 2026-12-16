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

## View the database (for demos)

**In the browser (Adminer):** with the app running, start the viewer and open <http://localhost:8081>:

```bash
docker compose --profile dbviewer up -d adminer
grep MYSQL_ROOT_PASSWORD .env      # the password to type in
```

Log in with System `MySQL`, Server `db`, Username `root`, the password above, Database `travel_companion`. Click a table, then **Select data**. Click a column such as `created_at` twice to sort newest first. Stop it with `docker compose stop adminer`. It listens on this computer only.

**In the terminal:** the newest 10 rows of every main table and the exact row count of each table:

```bash
docker compose exec -T db sh -c 'mysql -t -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/queries/02_show_latest_records.sql
```

## Publish online (Cloudflare Tunnel)

The server (a VPS or an always-on Linux PC) needs Docker and a domain added to Cloudflare. No router or firewall port has to be opened.

1. Cloudflare dashboard → Zero Trust → Networks → Tunnels → Create a tunnel (Cloudflared). Copy its token.
2. In the tunnel, add a Public Hostname: your domain (for example `travel.example.com`) → Service `HTTP` → URL `web:5000`.
3. On the server, after cloning, add to `.env`:

   ```bash
   COMPOSE_FILE=compose.yaml:compose.prod.yaml
   CLOUDFLARE_TUNNEL_TOKEN=<token from step 1>
   ```

4. Run `bash scripts/quickstart.sh`. It creates strong passwords and the secret key, starts the app with gunicorn and the tunnel, and applies migrations.

Check with `docker compose ps` and `docker compose logs -f cloudflared web`. Back up the database regularly, for example `docker compose exec -T db sh -c 'mysqldump -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' > backups/travel_companion_$(date +%F).sql` (run `mkdir -p backups` once; `backups/` is gitignored).

## What it does

- Create trips with a shared starting point and different destinations.
- Match trips using directed road-route geometry, not straight-line distance.
- Search Dhaka locations, select map pins, and reuse private saved places.
- Manage profiles, trip requests, seats, blocks and trip history.

## Technology

Python / Flask · MySQL 8.4 · Docker Compose · Leaflet · Geoapify (optional hosted geocoding/routing)

## Project layout

- `app/` Flask application (routes, templates, static files)
- `database/init/` schema, seed data, triggers, views, roles and indexes (loaded by Docker Compose)
- `database/migrations/` repeatable upgrades applied by `scripts/quickstart.sh`
- `database/queries/` queries Q01-Q17 and the latest-records viewer
- `database/tests/`, `database/performance/` SQL checks and EXPLAIN evidence used by CI
- `scripts/` setup and offline-mapping helpers
- `tests/` unit and integration tests

## License

The Travel Companion project code and its accompanying documentation are licensed under the [MIT License](LICENSE). You may use, modify and distribute them subject to the license terms.

This license does not replace or change the terms of third-party software, map data, tiles or services used by the project. In particular, OpenStreetMap data is subject to the Open Database License (ODbL) and requires appropriate attribution; Geoapify and other providers remain subject to their own terms. See the relevant provider and data-source notices before redistributing data or deploying the application.

## Important

This is a local development/academic project, not a public hosted service. The initial service area is Dhaka and uses a versioned geographic boundary envelope; it is not an authoritative DNCC/DSCC boundary. Verify live mapping coverage, current provider quotas and terms before public launch.
