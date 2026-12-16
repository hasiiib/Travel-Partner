#!/usr/bin/env bash
set -euo pipefail

docker compose exec -T web python - <<'PY'
from app import create_app
from app.mapping_service import geocode_address, route_geojson

app = create_app()
with app.app_context():
    if app.config.get("MAP_PROVIDER") != "geoapify":
        raise SystemExit("Set MAP_PROVIDER=geoapify in .env and use the default compose.yaml profile.")
    start = geocode_address("Natun Bazar, Dhaka, Bangladesh", limit=1)
    end = geocode_address("Badda, Dhaka, Bangladesh", limit=1)
    if not start or not end:
        raise SystemExit("Geoapify did not resolve both Dhaka test locations.")
    route = route_geojson(
        [
            {"lat": start[0]["lat"], "lon": start[0]["lon"]},
            {"lat": end[0]["lat"], "lon": end[0]["lon"]},
        ],
        mode="drive",
    )
    summary = route.get("summary", {})
    print("Geoapify geocoding: OK")
    print("Geoapify driving route: OK")
    print(f"Distance: {summary.get('distance_m')} m")
    print(f"Duration: {summary.get('duration_s')} s")
PY
