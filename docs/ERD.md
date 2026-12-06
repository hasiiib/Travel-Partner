# Initial ERD and Relational Design

The model supports travelers with the same starting point where one traveler's destination may be a stop along another's planned route.

## Entity relationship diagram

~~~mermaid
erDiagram
    USERS ||--o{ TRIPS : owns
    USERS ||--o| TRAVEL_PREFERENCES : has
    LOCATIONS ||--o{ TRIPS : origin
    LOCATIONS ||--o{ TRIPS : destination
    TRIPS ||--|{ TRIP_STOPS : follows
    TRIPS ||--o| TRIP_ROUTE_GEOMETRY : stores
    LOCATIONS ||--o{ TRIP_STOPS : stop
    TRIPS ||--o{ CONNECTION_REQUESTS : receives
    USERS ||--o{ CONNECTION_REQUESTS : sends
    USERS ||--o{ USER_BLOCKS : blocks
    USERS ||--o{ USER_BLOCKS : blocked
    USERS o|--o{ ACTIVITY_LOGS : performs
~~~

## Tables

| Table | Purpose |
|---|---|
| users | Account identity and status |
| locations | Canonical city/address points with optional geocoded coordinates and provider identity |
| trips | Travel plan, owner, endpoints and departure |
| trip_stops | Ordered origin/intermediate/destination route |
| trip_route_geometry | One provider-calculated ordered road geometry and metadata per trip |
| travel_preferences | One preference record per user |
| connection_requests | Request to connect around a trip |
| user_blocks | Directional block relationship |
| activity_logs | Application event history |

## Route-match conditions

1. Both trips have the same origin location.
2. The trips belong to different users.
3. Both trips have saved ordered road geometry; either final destination may lie on or near the other directed road route.
4. Both trips are open and departure dates are compatible.
5. Neither user has blocked the other.

The live matching service checks both directions against GeoJSON geometry, uses the same canonical origin ID, applies a configurable route corridor and reports which destination is near which route. The current default corridor is 250 m and requires Dhaka acceptance tuning.

## Normalization notes

- Each table has a declared primary key.
- User attributes are stored only in users; other relations refer to user IDs.
- Location descriptions are stored in locations; trips and route stops refer to location IDs.
- Preferences are a one-to-one extension of users.
- Connection requests store the trip and requester only. The recipient is derived from trips.owner_user_id through trip_id; it is not redundantly stored.
- Route stops, blocks, requests and activity events are separate relationship/event relations.

See docs/DATA_DICTIONARY.md for the draft data dictionary, functional dependencies and 3NF review. Final decomposition evidence must follow the original assignment handout.

## Database integrity rules

- Trip origin and destination must differ; open trips must have at least one available seat.
- A trip's origin stop must be first and match trips.origin_location_id.
- A trip's destination stop must match trips.destination_location_id; only one origin and destination stop are allowed.
- Intermediate stops must be after the origin and before the destination, and cannot repeat either endpoint.
- Existing route endpoints cannot be deleted or retyped individually.
- Trip endpoints cannot change after route-stop rows exist.
- A connection requester cannot be the trip owner; the trip owner is the derived recipient.
- A user cannot block themselves.

The MySQL 8.4 CI job installs validation triggers and runs negative tests. The application must still create each trip and its complete route atomically and validate chronological arrival times.
