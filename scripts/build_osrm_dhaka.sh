#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OSM_DIR="$ROOT_DIR/data/osm"
PBF_FILE="$OSM_DIR/dhaka-buffer.osm.pbf"
OSRM_BASE="$OSM_DIR/dhaka-buffer.osrm"
IMAGE="ghcr.io/project-osrm/osrm-backend:latest"

if [[ ! -f "$PBF_FILE" ]]; then
  echo "Missing $PBF_FILE. Run bash scripts/prepare_dhaka_extract.sh first." >&2
  exit 1
fi
command -v docker >/dev/null 2>&1 || { echo "Docker is required." >&2; exit 1; }

echo "Extracting the road graph with OSRM's car profile…"
docker run --rm -t -v "$OSM_DIR:/data" "$IMAGE" osrm-extract -p /opt/car.lua /data/dhaka-buffer.osm.pbf
echo "Partitioning the road graph (MLD)…"
docker run --rm -t -v "$OSM_DIR:/data" "$IMAGE" osrm-partition "$OSRM_BASE"
echo "Customizing the road graph…"
docker run --rm -t -v "$OSM_DIR:/data" "$IMAGE" osrm-customize "$OSRM_BASE"
echo "OSRM data is ready in $OSM_DIR"
