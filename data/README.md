# Local Dhaka map data

Generated OpenStreetMap extracts, OSRM graph files and MBTiles are intentionally not committed to Git.

## Prepare the data

Requirements:

- Docker Engine/Desktop with enough memory allocated to Docker
- Free SSD space for the PBF, OSRM graph and generated MBTiles; budget at least 1 GB plus roughly 5–10× the PBF size for Planetiler output and temporary files; Planetiler also downloads about 1 GB of Natural Earth and ocean-water support data on the first build
- `curl`
- `osmium-tool` (`sudo apt install osmium-tool` on Ubuntu; `brew install osmium-tool` on macOS)

From the repository root:

```bash
bash scripts/prepare_offline_mapping.sh
```

The preparation script downloads the Bangladesh Geofabrik PBF, extracts only a Dhaka-area bounding box (west 90.05, south 23.45, east 90.70, north 24.20) using complete ways, and deletes the larger source file after extraction. It then builds an OSRM MLD driving graph and a local vector MBTiles file with Planetiler. Planetiler's `--download` flag fetches the basemap support datasets needed for a complete style; this is a one-time internet download.

The PBF source, extraction date, bounds and SHA-256 checksum are recorded in `data/osm/DATA_INFO.txt`. OSM data is licensed under ODbL and requires attribution.

## Start local/offline services

After the data preparation completes:

```bash
docker compose -f compose.yaml -f compose.offline.yaml up --build -d
docker compose ps
```

The application uses:

- Nominatim for local forward and reverse geocoding
- OSRM for local driving routes
- TileServer GL for local raster map tiles rendered from `data/tiles/dhaka.mbtiles`

Open the application on the same computer at `http://localhost:5000`. The local tile endpoint is exposed at `http://localhost:8080`; the application backend reaches Nominatim and OSRM through the private Compose network.

Wait for the Nominatim import to finish before using address search. The app can start while Nominatim is importing, but geocoding requests will be unavailable until its API is ready. After startup, run `bash scripts/check_offline_services.sh` to smoke-test Nominatim, OSRM and TileServer GL from the app's network.

## Resource starting points

These are conservative starting settings, not measured guarantees. Nominatim's Docker image supports PBF_PATH, PostgreSQL memory tuning and persistent PostgreSQL storage; the Compose override configures those settings for a bounded import.

- 8 GB Ubuntu machine: Nominatim 2 threads, 512 MB shared buffers, 1 GB maintenance work memory, Planetiler 3 GB heap. Avoid running other heavy applications during import.
- 24 GB Mac: increase `NOMINATIM_THREADS`, PostgreSQL memory and `PLANETILER_MEMORY` gradually if Docker has enough memory allocated.

A Dhaka-only extract is deliberately used instead of a planet-wide import. If the import is killed for memory or disk pressure, reduce Nominatim threads/memory settings or shrink the extract; do not switch to a full-planet dataset.

## Refresh and cleanup

Re-run `bash scripts/prepare_offline_mapping.sh` to rebuild from the latest Geofabrik extract. Stop the stack with:

```bash
docker compose -f compose.yaml -f compose.offline.yaml down
```

The `nominatim_data` volume persists the imported geocoder database. To force a clean re-import, intentionally remove that volume with `docker compose -f compose.yaml -f compose.offline.yaml down -v`; this deletes both the local Nominatim database and the Travel Companion MySQL database volume.

The app image bundles Leaflet locally, so the browser does not need a CDN at runtime. Once the PBF, OSRM graph, MBTiles and Docker images are prepared/pulled, the offline profile can run without Geoapify or public tile services. This offline profile is Dhaka-bounded. Places and routes outside the downloaded bounding box may not geocode or route. Check the map tiles and route coverage in the target area before relying on this mode.
