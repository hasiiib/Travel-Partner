#!/usr/bin/env bash
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

fail() { printf '\nERROR: %s\n' "$*" >&2; exit 1; }

command -v docker >/dev/null 2>&1 || fail "Docker is required. Install Docker Desktop (macOS/Windows) or Docker Engine + Compose v2 (Linux), then rerun this script."
docker compose version >/dev/null 2>&1 || fail "Docker Compose v2 is required. Update Docker Desktop / install the Compose plugin."
command -v python3 >/dev/null 2>&1 || fail "Python 3 is required only to generate local secrets and wait for the health check."

if [[ ! -f .env ]]; then
  cp .env.example .env
fi

printf 'Travel Companion first-time setup\n'
printf 'Geoapify key is stored only in your local .env file (not uploaded to GitHub).\n'
EXISTING_GEOAPIFY_KEY="$(sed -n 's/^GEOAPIFY_API_KEY=//p' .env | tail -n 1)"
read -r -s -p "Paste Geoapify key (Enter keeps the saved key): " ENTERED_GEOAPIFY_KEY
printf '\n'
GEOAPIFY_API_KEY="${ENTERED_GEOAPIFY_KEY:-$EXISTING_GEOAPIFY_KEY}"
export GEOAPIFY_API_KEY

# Generate unique local-only passwords and a persistent Flask session secret.
# Pick free host ports so an existing local MySQL/app does not block startup.
python3 - <<'PY'
import os, re, secrets, socket
from pathlib import Path

path = Path(".env")
content = path.read_text(encoding="utf-8")
values = {
    "MYSQL_ROOT_PASSWORD": secrets.token_hex(24),
    "MYSQL_APP_PASSWORD": secrets.token_hex(24),
    "FLASK_SECRET_KEY": secrets.token_hex(32),
    "GEOAPIFY_API_KEY": os.environ.get("GEOAPIFY_API_KEY", ""),
}
def free_port(start, end):
    for port in range(start, end + 1):
        with socket.socket() as sock:
            try:
                sock.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    raise SystemExit(f"No free host port found in {start}-{end}; edit .env manually.")
values["APP_PORT_PUBLISHED"] = str(free_port(5000, 5099))
values["MYSQL_PORT_PUBLISHED"] = str(free_port(3306, 3399))
for key, value in values.items():
    pattern = rf"(?m)^{re.escape(key)}=(.*)$"
    match = re.search(pattern, content)
    if match:
        existing = match.group(1)
        if existing and key != "GEOAPIFY_API_KEY":
            value = existing
        content = re.sub(pattern, lambda _: f"{key}={value}", content)
    else:
        content += f"\n{key}={value}\n"
path.write_text(content, encoding="utf-8")
path.chmod(0o600)
print(f"Local .env configured (app port {values['APP_PORT_PUBLISHED']}, database port {values['MYSQL_PORT_PUBLISHED']}).")
PY

if [[ -z "$GEOAPIFY_API_KEY" ]]; then
  printf 'WARNING: no Geoapify key supplied; app starts, but new road routes and geometry matching need a key.\n'
fi

printf '\nBuilding and starting Travel Companion...\n'
docker compose up --build -d || {
  docker compose logs --tail=80 web db || true
  fail "Docker Compose could not start. Review the logs above."
}

APP_PORT="$(sed -n 's/^APP_PORT_PUBLISHED=//p' .env | tail -n 1)"
APP_PORT="${APP_PORT:-5000}"
printf 'Waiting for Flask + MySQL health check'
if ! python3 - "$APP_PORT" <<'PY'
import sys, time, urllib.request
url = f"http://127.0.0.1:{sys.argv[1]}/health/db"
for _ in range(90):
    try:
        with urllib.request.urlopen(url, timeout=2) as response:
            if response.status == 200:
                print("\nDatabase connection: healthy")
                raise SystemExit(0)
    except Exception:
        time.sleep(2)
print("\nHealth check timed out.")
raise SystemExit(1)
PY
then
  docker compose ps
  docker compose logs --tail=100 web db || true
  fail "The app did not become healthy. Logs are shown above; do not delete the database volume."
fi

printf '\nApplying safe additive database migration...\n'
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261208_dhaka_rides_and_profiles.sql
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261209_trip_history_account_lifecycle.sql
docker compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261210_saved_locations.sql

printf '\nTravel Companion is running.\n'
printf 'Open: http://localhost:%s\n' "$APP_PORT"
printf 'Register: http://localhost:%s/auth/register\n' "$APP_PORT"
printf 'Health: http://localhost:%s/health/db\n' "$APP_PORT"
printf 'Stop later with: docker compose down  (keeps your database data)\n'
