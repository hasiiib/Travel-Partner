# Data Dictionary and Functional Dependencies (Draft)

**Database:** `travel_companion` · **DBMS:** MySQL 8.4  
**Status:** Draft derived from the current schema; verify assignment-specific formatting against the original handout.

## Table dictionary

### users

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| user_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Account identifier |
| full_name | VARCHAR(100) | No | | Display name |
| email | VARCHAR(190) | No | UNIQUE | Email; demo seed uses reserved example.test domain |
| password_hash | VARCHAR(255) | No | | Password hash only; seed values are unusable |
| account_status | ENUM(active, suspended, closed) | No | DEFAULT active | Account state |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Creation time |

### locations

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| location_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Location identifier |
| city | VARCHAR(100) | No | | City/locality |
| region | VARCHAR(100) | Yes | | Administrative region |
| country | VARCHAR(100) | No | DEFAULT Bangladesh | Country |
| display_name | VARCHAR(255) | Yes | | Full formatted address or readable place name |
| latitude | DECIMAL(10,7) | Yes | Paired with longitude | Internal geocoded latitude |
| longitude | DECIMAL(10,7) | Yes | Paired with latitude | Internal geocoded longitude |
| provider | VARCHAR(30) | Yes | | Geocoding provider, when known |
| provider_place_id | VARCHAR(128) | Yes | UNIQUE with provider | Provider canonical place identifier |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Creation time |

Unique indexes: `(city, region, country)` and `(provider, provider_place_id)`. Provider metadata is nullable for legacy seeded locations. Coordinates must either both be NULL or both be present. User-selected Geoapify places are deduplicated by provider/place ID.

### trips

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| trip_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Trip identifier |
| owner_user_id | BIGINT UNSIGNED | No | FK → users.user_id | Trip owner |
| origin_location_id | BIGINT UNSIGNED | No | FK → locations.location_id | Starting location |
| destination_location_id | BIGINT UNSIGNED | No | FK → locations.location_id | Final destination |
| departure_at | DATETIME | No | | Planned departure |
| seats_available | TINYINT UNSIGNED | No | DEFAULT 1; CHECK <= 20; open trip requires > 0 | Available seats |
| trip_status | ENUM(open, full, cancelled, completed) | No | DEFAULT open | Trip state |
| notes | VARCHAR(500) | Yes | | Optional description |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Creation time |

Indexes: `(origin_location_id, departure_at, trip_status)`, `(owner_user_id, departure_at)`. Triggers prevent equal endpoints and endpoint changes after route stops exist.

### trip_stops

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| trip_stop_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Route-stop identifier |
| trip_id | BIGINT UNSIGNED | No | FK → trips.trip_id; ON DELETE CASCADE | Parent trip |
| location_id | BIGINT UNSIGNED | No | FK → locations.location_id | Stop location |
| stop_order | SMALLINT UNSIGNED | No | UNIQUE with trip_id; CHECK >= 1 | Route position |
| stop_type | ENUM(origin, intermediate, destination) | No | CHECK consistent with stop_order | Stop role |
| estimated_arrival | DATETIME | Yes | | Estimated arrival |

Unique constraints: `(trip_id, stop_order)`, `(trip_id, location_id)`. Index: `(location_id, trip_id)`. Triggers validate endpoint locations, ordering and endpoint preservation.

### trip_route_geometry

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| trip_id | BIGINT UNSIGNED | No | PK; FK → trips.trip_id; ON DELETE CASCADE | One saved road route per trip |
| provider | VARCHAR(30) | No | | Routing engine/provider identifier |
| profile | VARCHAR(20) | No | DEFAULT drive | Route profile used for calculation |
| geometry_json | JSON | No | | Ordered GeoJSON road geometry |
| distance_m | DECIMAL(12,2) | Yes | CHECK >= 0 when present | Provider route distance in metres |
| duration_s | DECIMAL(12,2) | Yes | CHECK >= 0 when present | Estimated route duration in seconds |
| calculated_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Route calculation time |

This one-to-one extension keeps provider-specific geometry and metadata out of trips and avoids duplicating route data for every route stop. Deleting a trip cascades to its saved geometry.

### travel_preferences

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| preference_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Preference identifier |
| user_id | BIGINT UNSIGNED | No | UNIQUE; FK → users.user_id; ON DELETE CASCADE | Preference owner |
| travel_style | ENUM(quiet, social, flexible) | No | DEFAULT flexible | Travel style |
| luggage_size | ENUM(small, medium, large) | No | DEFAULT medium | Luggage category |
| preferred_contact | ENUM(in_app, email) | No | DEFAULT in_app | Contact preference |
| updated_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP; ON UPDATE CURRENT_TIMESTAMP | Last update |

### connection_requests

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| request_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Request identifier |
| trip_id | BIGINT UNSIGNED | No | FK → trips.trip_id; ON DELETE CASCADE | Requested trip |
| requester_user_id | BIGINT UNSIGNED | No | FK → users.user_id | User sending request |
| request_status | ENUM(pending, accepted, declined, cancelled) | No | DEFAULT pending | Request state |
| message | VARCHAR(500) | Yes | | Optional message |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Creation time |
| responded_at | DATETIME | Yes | | Response time |

Unique constraint: `(trip_id, requester_user_id)`. Indexes: `(trip_id, request_status, created_at)`, `(requester_user_id, request_status, created_at)`.

The recipient is derived from trips.owner_user_id by joining through trip_id. It is not duplicated in this table. A trigger prevents the trip owner from requesting to join their own trip.

### user_blocks

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| block_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Block identifier |
| blocker_user_id | BIGINT UNSIGNED | No | FK → users.user_id; ON DELETE CASCADE | User creating block |
| blocked_user_id | BIGINT UNSIGNED | No | FK → users.user_id; ON DELETE CASCADE | User blocked |
| reason | VARCHAR(255) | Yes | | Optional reason |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Creation time |

Unique constraint: `(blocker_user_id, blocked_user_id)`. Triggers reject self-blocks.

### activity_logs

| Column | Type | Null | Key / rule | Meaning |
|---|---|---:|---|---|
| log_id | BIGINT UNSIGNED AUTO_INCREMENT | No | PK | Event identifier |
| actor_user_id | BIGINT UNSIGNED | Yes | FK → users.user_id; ON DELETE SET NULL | Actor, if known |
| event_type | VARCHAR(60) | No | | Event category |
| entity_type | VARCHAR(60) | No | | Related entity category |
| entity_id | BIGINT UNSIGNED | Yes | | Related record identifier |
| details | JSON | Yes | | Structured non-secret details |
| created_at | TIMESTAMP | No | DEFAULT CURRENT_TIMESTAMP | Event time |

Indexes: `(created_at, event_type)`, `(entity_type, entity_id)`.

## Functional dependencies

- users: `user_id → full_name, email, password_hash, account_status, created_at`; email is also unique.
- locations: `location_id → city, region, country, display_name, latitude, longitude, provider, provider_place_id, created_at`; `(provider, provider_place_id)` is also unique when present.
- trips: `trip_id → owner_user_id, origin_location_id, destination_location_id, departure_at, seats_available, trip_status, notes, created_at`.
- trip_stops: `trip_stop_id → trip_id, location_id, stop_order, stop_type, estimated_arrival`; also `(trip_id, stop_order) → location_id, stop_type, estimated_arrival`.
- travel_preferences: `preference_id → user_id, travel_style, luggage_size, preferred_contact, updated_at`; user_id is unique.
- connection_requests: `request_id → trip_id, requester_user_id, request_status, message, created_at, responded_at`; also `(trip_id, requester_user_id) → request_status, message, created_at, responded_at`.
- user_blocks: `block_id → blocker_user_id, blocked_user_id, reason, created_at`; also `(blocker_user_id, blocked_user_id) → reason, created_at`.
- activity_logs: `log_id → actor_user_id, event_type, entity_type, entity_id, details, created_at`.
- trip_route_geometry: `trip_id → provider, profile, geometry_json, distance_m, duration_s, calculated_at`; trip_id is the one-to-one key and foreign key to trips.

## 3NF review (draft)

- Each relation has a declared primary key.
- Account details live in users; other relations refer to user IDs rather than copying names or emails.
- Location descriptions live in locations; trips and route stops refer to location IDs.
- Preferences are separated as a one-to-one extension of users.
- Connection-request recipient identity is derived from the trip owner rather than duplicated in connection_requests.
- Route stops, blocks, requests and activity events are separate relationship/event relations.
- No non-key descriptive attribute is intentionally used to determine another non-key descriptive attribute within its table.

The final submission must include any decomposition/table-by-table proof specifically requested by the instructor's original handout.
