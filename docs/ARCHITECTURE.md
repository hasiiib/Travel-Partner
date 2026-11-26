# Technical Architecture

**Status:** Proposed; final stack not selected  
**Updated:** 2026-11-27

## 1. Architecture goals

- Deliver an Android-first mobile app with a maintainable path to other platforms.
- Keep the MVP inexpensive without assuming free tiers are unlimited.
- Keep privileged operations and secrets off the client.
- Make route matching testable and provider-independent where practical.
- Enforce privacy and authorization at the backend.

## 2. Proposed logical components

```
Mobile application
  ├── Authentication / profile screens
  ├── Trip creation and management
  ├── Map and location selection
  ├── Match discovery and connection requests
  └── Safety controls (block / report)
           |
           v
Backend API / managed backend
  ├── Authentication and authorization
  ├── Profile and trip data
  ├── Matching service
  ├── Connection-request workflow
  └── Moderation/report records
           |
           +---- Database
           +---- Geocoding provider
           +---- Routing provider
           +---- Map tile/display provider
```

This is a logical design, not a commitment to a specific vendor or framework.

## 3. Technology options to evaluate

| Layer | Candidates | Evaluation points |
|---|---|---|
| Mobile app | Flutter; React Native | Beginner learning curve, Android quality, ecosystem, build/release workflow |
| Backend/database | Supabase; Firebase; Appwrite | Free limits, relational queries, auth, authorization, backups, operational effort |
| Map display | OpenStreetMap-based renderer/provider | Attribution, tile usage policy, caching restrictions, production suitability |
| Geocoding | Nominatim or a hosted provider | Public service usage policy, rate limits, commercial terms, coverage |
| Routing | OSRM, GraphHopper, Valhalla, hosted routing APIs | Route quality, quotas, route geometry, usage terms, uptime |
| Notifications | Firebase Cloud Messaging or platform option | Delivery reliability, token handling, privacy |
| Monitoring | Sentry or a suitable free-tier alternative | Free quota, data retention, privacy, crash coverage |

No public community endpoint should be treated as a free unlimited production API. For example, OpenStreetMap data is open, but individual tile/geocoding/routing services have their own usage policies and capacity limits.

## 4. Route-aware matching design

1. Geocode the origin and destination to stable place identifiers/coordinates.
2. Ask the selected routing engine for route geometry and route metadata.
3. Normalize geometry into a consistent coordinate representation.
4. For candidate trips, verify origin compatibility.
5. Check route direction and whether the candidate destination projects onto an acceptable portion/corridor of the main route.
6. Apply travel-date/time and travel-mode compatibility.
7. Return a match explanation and relevant route segment.

Do not use only straight-line distance to claim that a destination is along a route. The matching algorithm needs a documented corridor tolerance, route-progress rule, and tests. The initial product rule is same starting point with a destination that may be along the route; exact tolerances remain open.

## 5. Initial data model (draft)

- **profiles**: user_id, display_name, avatar_path (optional), created_at, profile_visibility.
- **trips**: id, owner_id, origin_place_id/label/coordinates, destination_place_id/label/coordinates, travel_datetime, travel_mode, route_geometry/reference, status, created_at, updated_at.
- **connection_requests**: id, requester_id, recipient_id, trip_id, status, created_at, updated_at.
- **blocks**: blocker_id, blocked_id, created_at.
- **reports**: id, reporter_id, reported_user_id, category, description, status, created_at.
- **messages** (only if in-app chat is selected): id, conversation_id, sender_id, body, created_at, moderation metadata as legally/operationally appropriate.

Schema is conceptual. Final fields, indexes, retention, and row-level authorization must be designed before implementation.

## 6. Security baseline

- Enforce ownership and access rules on the server/database, not only in the UI.
- Use public/client keys only where the provider explicitly intends them to be public.
- Never ship database service-role keys, admin tokens, or private API secrets in the mobile app.
- Validate every trip, request, and profile mutation server-side.
- Apply rate limits to account creation, requests, search, and reports.
- Prevent users from contacting or viewing blocked users through alternate API paths.
- Keep precise location private unless the user explicitly consents to sharing it.
- Use environment-specific secrets and rotate any exposed credentials.
- Provide a deletion and retention process.

## 7. Environments and delivery

Recommended environments: local development, test/staging, production. Keep separate backend projects/keys where possible. Use Git branches and pull requests for meaningful changes. Add automated tests for matching and authorization before public beta.

## 8. Decisions not yet made

Mobile framework, backend provider, map renderer, geocoder, routing provider, chat approach, analytics, and deployment setup remain open. See [Decision Log](DECISIONS.md).
