#!/usr/bin/env bash
set -euo pipefail

PROJECT="travel-companion-e2e"
OVERRIDE_FILE="$(mktemp)"
cat > "$OVERRIDE_FILE" <<'YAML'
services:
  web:
    volumes: []
YAML
export COMPOSE_FILE="$PWD/compose.yaml:$OVERRIDE_FILE"
export FLASK_SECRET_KEY="ci-browser-smoke-secret-key-not-for-production"
export MYSQL_ROOT_PASSWORD="ci_browser_root_password"
export MYSQL_APP_PASSWORD="ci_browser_app_password"
export APP_PORT_PUBLISHED="5510"
export MYSQL_PORT_PUBLISHED="13306"
export MAP_PROVIDER="geoapify"
export GEOAPIFY_API_KEY=""

compose() {
  docker compose -p "$PROJECT" "$@"
}

cleanup() {
  compose down -v --remove-orphans
  rm -f "$OVERRIDE_FILE"
}
trap cleanup EXIT

compose up -d db redis

for attempt in $(seq 1 90); do
  if compose exec -T db sh -lc 'mysqladmin ping -h 127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" --silent' >/dev/null 2>&1; then
    break
  fi
  if [ "$attempt" -eq 90 ]; then
    compose logs db
    echo "MySQL did not become healthy in time" >&2
    exit 1
  fi
  sleep 2
done

# The consolidated init schema already contains the 20261206/07 location and
# route-geometry structures. Apply only later additive feature migrations,
# matching the order used by the MySQL CI job.
for migration in database/migrations/20261208_*.sql database/migrations/20261209_*.sql database/migrations/20261210_*.sql database/migrations/20261211_*.sql database/migrations/20261212_*.sql database/migrations/20261213_*.sql database/migrations/20261214_*.sql; do
  echo "Applying $migration"
  compose exec -T db sh -lc 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" travel_companion' < "$migration"
done

compose up -d --build web

ready=0
for attempt in $(seq 1 90); do
  if curl --fail --silent http://127.0.0.1:5510/health/db >/dev/null; then
    ready=1
    break
  fi
  sleep 2
done
if [ "$ready" -ne 1 ]; then
  compose logs web db redis
  echo "Travel Companion did not become ready" >&2
  exit 1
fi

docker run --rm --network host \
  -e BASE_URL="http://127.0.0.1:5510" \
  -v "$PWD:/workspace" \
  -w /workspace/e2e \
  mcr.microsoft.com/playwright:v1.58.0-noble \
  bash -lc 'npm install --no-save --package-lock=false && npm test'
