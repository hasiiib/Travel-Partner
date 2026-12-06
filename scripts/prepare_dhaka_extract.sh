#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
OSM_DIR="$ROOT_DIR/data/osm"
SOURCE_URL="https://download.geofabrik.de/asia/bangladesh-latest.osm.pbf"
SOURCE_FILE="$OSM_DIR/bangladesh-latest.osm.pbf"
OUTPUT_FILE="$OSM_DIR/dhaka-buffer.osm.pbf"
BOUNDS="90.05,23.45,90.70,24.20"

if ! command -v osmium >/dev/null 2>&1; then
  echo "Install osmium-tool first (Ubuntu: sudo apt install osmium-tool; macOS: brew install osmium-tool)." >&2
  exit 1
fi
if ! command -v curl >/dev/null 2>&1; then
  echo "curl is required." >&2
  exit 1
fi

mkdir -p "$OSM_DIR"
echo "Downloading the Bangladesh source extract from Geofabrik…"
curl -fL --retry 3 --output "$SOURCE_FILE" "$SOURCE_URL"

echo "Extracting the bounded Dhaka area with complete ways…"
osmium extract --bbox="$BOUNDS" --strategy=complete_ways --output="$OUTPUT_FILE" "$SOURCE_FILE"
rm -f "$SOURCE_FILE"

if command -v sha256sum >/dev/null 2>&1; then
  CHECKSUM="$(sha256sum "$OUTPUT_FILE" | awk '{print $1}')"
else
  CHECKSUM="$(shasum -a 256 "$OUTPUT_FILE" | awk '{print $1}')"
fi
cat > "$OSM_DIR/DATA_INFO.txt" <<EOF
Source: $SOURCE_URL
Extracted at (UTC): $(date -u +%Y-%m-%dT%H:%M:%SZ)
Bounding box (west,south,east,north): $BOUNDS
Extraction strategy: complete_ways
SHA-256: $CHECKSUM
License: OpenStreetMap ODbL; attribution required.
EOF

echo "Created $OUTPUT_FILE"
echo "Metadata and checksum saved to $OSM_DIR/DATA_INFO.txt"
