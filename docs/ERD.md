# Initial ERD and Relational Design

This executable relational model preserves the route-aware product rule: two travelers share an origin, and one traveler's destination may be an intermediate stop on the other's planned route. Exact time compatibility and match ranking belong in the matching query/service layer.

## Entity relationship diagram

~~~mermaid
erDiagram
    USERS ||--o{ TRIPS : owns
    USERS ||--o| TRAVEL_PREFERENCES : has
    LOCATIONS ||--o{ TRIPS : origin
    LOCATIONS ||--o{ TRIPS : destination
    TRIPS ||--|{ TRIP_STOPS : follows
    LOCATIONS ||--o{ TRIP_STOPS : stop
    TRIPS ||--o{ CONNECTION_REQUESTS : receives
    USERS ||--o{ CONNECTION_REQUESTS : sends
    USERS ||--o{ CONNECTION_REQUESTS : receives
    USERS ||--o{ USER_BLOCKS : blocks
    USERS ||--o{ USER_BLOCKS : blocked
    USERS o|--o{ ACTIVITY_LOGS : performs
~~~

## Tables

| Table | Purpose |
|---|---|
| users | Account identity and status |
| locations | Canonical city/location list |
| trips | Travel plan, owner, endpoints and departure |
| trip_stops | Ordered origin/intermediate/destination route |
| travel_preferences | One preference record per user |
| connection_requests | Request to connect around a trip |
| user_blocks | Directional block relationship |
| activity_logs | Application event history |

## Initial route-match conditions

1. Both trips have the same origin location.
2. The trips belong to different users.
3. The candidate trip destination appears among the other trip's ordered stops.
4. Both trips are open and departure dates are compatible.
5. Neither user has blocked the other.

The final query must make the host/candidate direction explicit and avoid duplicate pairs.

## 3NF notes

- Each table has a single-column primary key.
- User attributes depend on user_id; email is an alternate candidate key.
- Location attributes depend on location_id; city/region/country is also unique.
- Trip attributes depend on trip_id; owner and endpoints are references rather than duplicated names.
- A route position is identified by trip_id and stop_order. Unique constraints prevent duplicate order values and duplicate locations on one route.
- Preferences are separated as a one-to-one user extension.
- Requests, blocks and logs are separate relationship/event tables; names, emails and location names are not copied into them.

The final report must include functional-dependency notation and any decomposition explanation required by the instructor's original assignment handout. This design note is not a substitute for the final report.

## Database integrity rules

- Trip origin and destination must differ.
- An open trip must have at least one available seat.
- A trip's origin stop must be first and match `trips.origin_location_id`.
- A trip's destination stop must match `trips.destination_location_id`; only one origin and one destination stop are allowed.
- Intermediate stops must appear after the origin and before the destination, and cannot repeat either endpoint.
- Existing route endpoints cannot be deleted or retyped individually.
- Trip endpoints cannot be changed after route-stop rows exist; create a new trip if endpoints must change.
- A connection request cannot target the requester themselves; its recipient must own the referenced trip.
- A user cannot block themselves.

The route and request rules are enforced by BEFORE INSERT/UPDATE triggers; endpoint deletion is guarded by a BEFORE DELETE trigger. The MySQL 8.4 CI job installs these triggers and runs negative tests. Application logic must still create a complete route atomically and ensure estimated arrival times are chronologically sensible.
