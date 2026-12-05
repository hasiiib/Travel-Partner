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


## Additional integrity rules

The schema and trigger layer also enforce the following rules:

- A trip cannot have the same origin and destination; trip triggers enforce this because MySQL 8.4 does not accept the relevant cross-column check alongside its foreign-key referential actions.
- An open trip must have at least one available seat, enforced by a declarative CHECK constraint and trip triggers.
- A trip's origin stop must be the first ordered stop and match `trips.origin_location_id`.
- A trip's destination stop must match `trips.destination_location_id`; only one origin and one destination stop are allowed.
- Intermediate stops cannot repeat either endpoint.
- A connection request cannot target the requester themselves.
- The recipient of a connection request must own the referenced trip.
- A user cannot block themselves.

These relationship checks are enforced by BEFORE INSERT/UPDATE triggers rather than CHECK constraints on foreign-key columns.

The endpoint and ownership rules are implemented in `database/init/03_integrity_triggers.sql`; negative tests are in `database/tests/01_integrity_negative_tests.sql`. The route design still requires application-level logic to ensure a complete route has both endpoints and that arrival times are chronologically sensible.
