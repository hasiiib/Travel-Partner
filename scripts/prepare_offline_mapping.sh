#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

bash scripts/prepare_dhaka_extract.sh
bash scripts/build_osrm_dhaka.sh
bash scripts/build_tiles_dhaka.sh

echo
echo "Offline map data is prepared."
echo "Start the app with:"
echo "docker compose -f compose.yaml -f compose.offline.yaml up --build -d"
