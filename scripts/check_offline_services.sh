#!/usr/bin/env bash
set -euo pipefail

COMPOSE=(docker compose -f compose.yaml -f compose.offline.yaml)

echo "Checking local Nominatim…"
"${COMPOSE[@]}" exec -T web python -c 'import json,urllib.request; u="http://nominatim:8080/search?q=Dhaka&format=jsonv2&limit=1&countrycodes=bd"; r=json.load(urllib.request.urlopen(u, timeout=25)); assert r, "Nominatim returned no Dhaka result"'

echo "Checking local OSRM…"
"${COMPOSE[@]}" exec -T web python -c 'import json,urllib.request; u="http://osrm:5000/route/v1/driving/90.4070,23.7806;90.4300,23.7800?overview=false"; r=json.load(urllib.request.urlopen(u, timeout=25)); assert r.get("routes"), "OSRM returned no route"'

echo "Checking local TileServer GL…"
curl -fsS http://127.0.0.1:8080/styles.json >/dev/null

echo "Offline geocoder, router and tile server responded successfully."
