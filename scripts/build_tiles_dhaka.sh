#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OSM_DIR="$ROOT_DIR/data/osm"
TILE_DIR="$ROOT_DIR/data/tiles"
PBF_FILE="$OSM_DIR/dhaka-buffer.osm.pbf"
MEMORY="${PLANETILER_MEMORY:-3g}"

if [[ ! -f "$PBF_FILE" ]]; then
  echo "Missing $PBF_FILE. Run bash scripts/prepare_dhaka_extract.sh first." >&2
  exit 1
fi
command -v docker >/dev/null 2>&1 || { echo "Docker is required." >&2; exit 1; }
mkdir -p "$TILE_DIR"

echo "Building local vector MBTiles with Planetiler (heap: $MEMORY)…"
docker run --rm \
  -v "$OSM_DIR:/input:ro" \
  -v "$TILE_DIR:/output" \
  ghcr.io/onthegomap/planetiler:latest \
  --memory="$MEMORY" \
  --download \
  --osm-path=/input/dhaka-buffer.osm.pbf \
  --output=/output/dhaka.mbtiles

echo "Created $TILE_DIR/dhaka.mbtiles"
