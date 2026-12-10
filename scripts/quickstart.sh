#!/usr/bin/env bash
set -Eeuo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"
fail() { printf '\nERROR: %s\n' "$*" >&2; exit 1; }
info() { printf '\n[Travel Companion] %s\n' "$*"; }

# Bootstrap missing prerequisites automatically on Ubuntu/Debian.
missing_packages=()
command -v python3 >/dev/null 2>&1 || missing_packages+=(python3)
command -v docker >/dev/null 2>&1 || missing_packages+=(docker.io docker-compose-v2)
if command -v docker >/dev/null 2>&1 && ! docker compose version >/dev/null 2>&1; then missing_packages+=(docker-compose-v2); fi
if (("${#missing_packages[@]}")); then
  if command -v apt-get >/dev/null 2>&1 && [[ -r /etc/os-release ]]; then
    mapfile -t missing_packages < <(printf '%s\n' "${missing_packages[@]}" | sort -u)
    info "Installing missing prerequisites: ${missing_packages[*]}"
    if [[ "$EUID" -eq 0 ]]; then
      apt-get update
      DEBIAN_FRONTEND=noninteractive apt-get install -y "${missing_packages[@]}"
    elif command -v sudo >/dev/null 2>&1; then
      sudo apt-get update
      sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y "${missing_packages[@]}"
    else
      fail "Missing ${missing_packages[*]}. Install them with your system package manager, then rerun."
    fi
  else
    fail "Missing ${missing_packages[*]}. Automatic installation is supported on Ubuntu/Debian; install Docker Desktop on macOS/Windows."
  fi
fi
command -v docker >/dev/null 2>&1 || fail "Docker installation did not provide the docker command."
command -v python3 >/dev/null 2>&1 || fail "Python 3 installation did not provide python3."

# Start Docker automatically and handle Ubuntu socket permissions.
DOCKER_USE_SUDO=0
if ! docker info >/dev/null 2>&1; then
  if [[ "$EUID" -eq 0 ]]; then
    if command -v systemctl >/dev/null 2>&1; then systemctl enable --now docker || true; fi
  elif command -v sudo >/dev/null 2>&1; then
    sudo systemctl enable --now docker >/dev/null 2>&1 || sudo service docker start >/dev/null 2>&1 || true
    if sudo docker info >/dev/null 2>&1; then DOCKER_USE_SUDO=1; fi
  fi
fi
docker_cmd() { if [[ "$DOCKER_USE_SUDO" -eq 1 ]]; then sudo docker "$@"; else docker "$@"; fi; }
docker_cmd info >/dev/null 2>&1 || fail "Docker daemon is unavailable or permission was denied. Check: sudo systemctl status docker"
docker_cmd compose version >/dev/null 2>&1 || fail "Docker Compose v2 is unavailable. Install docker-compose-v2 and rerun."

if ! command -v xdg-open >/dev/null 2>&1 && command -v apt-get >/dev/null 2>&1; then
  if [[ "$EUID" -eq 0 ]]; then DEBIAN_FRONTEND=noninteractive apt-get install -y xdg-utils >/dev/null
  elif command -v sudo >/dev/null 2>&1; then sudo env DEBIAN_FRONTEND=noninteractive apt-get install -y xdg-utils >/dev/null || true
  fi
fi

[[ -f .env ]] || cp .env.example .env
printf 'Travel Companion setup\n'
printf 'Geoapify key stays in your local .env file and is never uploaded to GitHub.\n'
EXISTING_GEOAPIFY_KEY="$(sed -n 's/^GEOAPIFY_API_KEY=//p' .env | tail -n 1)"
GEOAPIFY_API_KEY="$EXISTING_GEOAPIFY_KEY"
if [[ -z "$GEOAPIFY_API_KEY" && -t 0 ]]; then
  read -r -s -p "Geoapify key (leave blank to configure it later): " GEOAPIFY_API_KEY
  printf '\n'
fi
export GEOAPIFY_API_KEY

# Generate local-only secrets once; preserve existing credentials and ports.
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
        if existing and key != "GEOAPIFY_API_KEY": value = existing
        content = re.sub(pattern, lambda _: f"{key}={value}", content)
    else:
        content += f"\n{key}={value}\n"
path.write_text(content, encoding="utf-8")
path.chmod(0o600)
print(f"Local .env configured (app port {values['APP_PORT_PUBLISHED']}, database port {values['MYSQL_PORT_PUBLISHED']}).")
PY

if [[ -z "$GEOAPIFY_API_KEY" ]]; then
  printf 'WARNING: no Geoapify key configured. Live road routing and geometry matching need a key.\n'
fi

info "Building and starting the app..."
docker_cmd compose up --build -d || {
  docker_cmd compose logs --tail=80 web db || true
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
  docker_cmd compose ps
  docker_cmd compose logs --tail=100 web db || true
  fail "The app did not become healthy. Logs are shown above; do not delete the database volume."
fi

info "Applying safe, repeatable database migrations..."
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261208_dhaka_rides_and_profiles.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261209_trip_history_account_lifecycle.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261210_saved_locations.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261211_trip_delete_privilege.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261212_trip_listing_ttl.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261213_public_trip_replacement.sql
docker_cmd compose exec -T db sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < database/migrations/20261214_atomic_trip_route_replacement.sql

APP_URL="http://localhost:${APP_PORT}"
printf '\nTravel Companion is running.\n'
printf 'App: %s\nRegister: %s/auth/register\nHealth: %s/health/db\n' "$APP_URL" "$APP_URL" "$APP_URL"
printf 'Stop later with: docker compose down  (keeps your database data)\n'

# Open after health checks and migrations succeed; never block the terminal.
open_app() {
  if command -v xdg-open >/dev/null 2>&1; then (xdg-open "$APP_URL" >/dev/null 2>&1 &) || true
  elif command -v gio >/dev/null 2>&1; then (gio open "$APP_URL" >/dev/null 2>&1 &) || true
  elif command -v open >/dev/null 2>&1; then (open "$APP_URL" >/dev/null 2>&1 &) || true
  elif command -v cmd.exe >/dev/null 2>&1; then (cmd.exe /c start "" "$APP_URL" >/dev/null 2>&1 &) || true
  else printf 'Open this URL manually: %s\n' "$APP_URL"; return
  fi
  printf 'Opening the app in your default browser...\n'
}
open_app
