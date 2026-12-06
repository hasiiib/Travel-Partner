### D-013 — One container runtime across host operating systems
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Use the same Docker Compose services and containerized Python/MySQL versions on Windows, macOS and Linux. Codespaces uses the same Compose definition.
- **Reason:** Avoid OS-specific dependency drift and late-stage environment failures.
- **Implication:** Provide configurable host ports, UTF-8/LF repository rules, portable paths and cross-platform CI. Docker is a prerequisite for downloaded-copy execution.
- **Verification:** CI matrix and manual host checks are tracked separately; never claim a physical OS test from CI alone.

### D-014 — Dhaka-first hybrid online/offline mapping and road-route matching
- **Date:** 2026-12-06
- **Status:** Accepted architecture; provider and service implementation pending
- **Decision:** Start with Dhaka, Bangladesh. Use Leaflet for the browser map and keep all geocoding/routing/map-tile providers behind configurable adapters. When a suitable free hosted provider passes Dhaka coverage, quota, privacy, attribution and terms checks, it may serve online mode. Preserve a fully local offline mode using OSM data, Nominatim, OSRM, Planetiler and TileServer GL. Keep matching logic inside the Python application.
- **Reason:** The user is comfortable with hosted map APIs when they are free and sufficiently reliable, but also wants to download the complete project and location data for local/offline use without depending on a public host.
- **User experience:** Travelers search/select readable addresses or pick points on a map. Latitude/longitude is stored and used internally; users do not need to enter coordinates. Online/offline mode is explicit and configurable.
- **Hosted candidate:** Geoapify is the first prototype candidate, not a final approval. Its published free plan currently lists 3,000 credits/day and up to 5 requests/second, with limited commercial use and required attribution. The free plan has best-effort support; its published 99.5% SLA is for paid plans. Validate Dhaka geocoding/routing results and current terms before relying on it. See docs/MAPPING_AND_ROUTE_MATCHING.md.
- **Matching rule:** Trips must share the same canonical origin. Test both directions: either destination may qualify if it lies along the other traveler's directed road route within a configurable corridor and before that route's endpoint. A match explains who can leave at which destination. Natun Bazar → Badda may match Natun Bazar → Rampura only when the selected Rampura road route actually passes through/near Badda.
- **Implications:** Prepare a bounded Dhaka OSM extract with buffer for offline mode; build vector MBTiles using Planetiler and serve Leaflet-compatible raster tiles through TileServer GL; document data date, attribution and ODbL obligations; measure Docker disk/RAM/CPU before service sizing; preserve provider configuration and cache route/geocoder results only where terms permit. Keep API keys out of Git and avoid silent external fallback that could leak a searched address.
- **Trade-off:** Hosted free tiers may change, throttle or lack an uptime SLA. Offline mode requires local storage, compute, data updates and setup. Neither mode is guaranteed zero-effort or unlimited.
- **Verification:** See docs/MAPPING_AND_ROUTE_MATCHING.md; no geocoder, router or map tile service is currently integrated. Validate online Dhaka coverage and local resource feasibility before application integration.
