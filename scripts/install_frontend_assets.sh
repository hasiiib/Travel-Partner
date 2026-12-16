#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

command -v npm >/dev/null 2>&1 || { echo "Node.js and npm are required." >&2; exit 1; }
npm --prefix frontend install --omit=dev --package-lock=false
mkdir -p app/static/vendor/leaflet
cp -R frontend/node_modules/leaflet/dist/. app/static/vendor/leaflet/
cp frontend/node_modules/leaflet/LICENSE app/static/vendor/leaflet/LICENSE
echo "Leaflet assets installed under app/static/vendor/leaflet."
