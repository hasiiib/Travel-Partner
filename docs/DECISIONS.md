### D-013 — One container runtime across host operating systems
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Use the same Docker Compose services and containerized Python/MySQL versions on Windows, macOS and Linux. Codespaces uses the same Compose definition.
- **Reason:** Avoid OS-specific dependency drift and late-stage environment failures.
- **Implication:** Provide configurable host ports, UTF-8/LF repository rules, portable paths and cross-platform CI. Docker is a prerequisite for downloaded-copy execution.
- **Verification:** CI matrix and manual host checks are tracked separately; never claim a physical OS test from CI alone.

### D-014 — Dhaka-first, self-hostable mapping and road-route matching
- **Date:** 2026-12-06
- **Status:** Accepted architecture; implementation pending feasibility validation
- **Decision:** Start with Dhaka, Bangladesh. Use Leaflet for the browser map, OpenStreetMap data, self-hosted Nominatim for address/reverse geocoding, self-hosted OSRM for road routing, and Planetiler + TileServer GL to build and serve Dhaka-area MBTiles for the Leaflet map. Keep matching logic inside the Python application.
- **Reason:** Prefer open-source components and operational control; avoid mandatory paid map APIs, API keys and external hosted routing/geocoding dependencies.
- **User experience:** Travelers search/select readable addresses or pick points on a map. Latitude/longitude is stored and used internally; users do not need to enter coordinates.
- **Matching rule:** Trips must share the same canonical origin. Test both directions: either destination may qualify if it lies along the other traveler's directed road route within a configurable corridor and before that route's endpoint. A match explains who can leave at which destination. Natun Bazar → Badda may match Natun Bazar → Rampura only when the selected Rampura road route actually passes through/near Badda.
- **Implications:** Prepare a bounded Dhaka OSM extract with buffer; build vector MBTiles using Planetiler and serve Leaflet-compatible raster tiles through TileServer GL; document data date, attribution and ODbL obligations; measure Docker disk/RAM/CPU before service sizing; preserve provider configuration and cache route/geocoder results. Public OSM demo endpoints are not production dependencies.
- **Trade-off:** Self-hosting gives control but requires us to maintain data, services, backups and compute. Open geographic data does not mean unlimited free tile hosting.
- **Verification:** See docs/MAPPING_AND_ROUTE_MATCHING.md; no mapping service is implemented yet. Validate resource feasibility and representative Dhaka routes before merging application code.
