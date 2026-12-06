# Relational design and 3NF proof

This proof is based on the current MySQL schema in `database/init/01_schema.sql`. Cross-check the exact relation/attribute requirements in the original DBMS assignment handout before final submission.

## 1. Relations and candidate keys

| Relation | Primary key | Additional candidate/alternate keys |
|---|---|---|
| `users` | `user_id` | `email` |
| `user_profiles` | `user_id` | — (one-to-one extension of `users`) |
| `locations` | `location_id` | `(city, region, country)` when `region` is non-NULL; `(provider, provider_place_id)` when both provider fields are non-NULL |
| `trips` | `trip_id` | — |
| `trip_stops` | `trip_stop_id` | `(trip_id, stop_order)`; `(trip_id, location_id)` |
| `trip_route_geometry` | `trip_id` | — |
| `travel_preferences` | `preference_id` | `user_id` |
| `connection_requests` | `request_id` | `(trip_id, requester_user_id)` |
| `user_blocks` | `block_id` | `(blocker_user_id, blocked_user_id)` |
| `activity_logs` | `log_id` | — |

A nullable MySQL UNIQUE key permits multiple rows containing NULL. Therefore the city/region/country alternate key applies only when `region` is non-NULL, and the provider/place alternate key applies only to provider-backed rows where both values are present.

## 2. Functional dependencies

The declared keys imply these principal dependencies. Each listed key determines every non-key attribute in its relation.

- **users:** `user_id → full_name, email, password_hash, account_status, created_at`; `email → user_id, full_name, password_hash, account_status, created_at`.
- **user_profiles:** `user_id → phone, date_of_birth, gender, present_address, permanent_address, institution, department, student_id, batch_year, occupation, blood_group, emergency_contact_name, emergency_contact_phone, emergency_contact_relationship, bio, profile_photo_path, updated_at`.
- **locations:** `location_id → city, region, country, display_name, latitude, longitude, provider, provider_place_id, created_at`; `(city, region, country)` with non-NULL `region` determines the remaining location attributes; a non-NULL `(provider, provider_place_id)` also identifies one canonical provider place.
- **trips:** `trip_id → owner_user_id, origin_location_id, destination_location_id, departure_at, seats_available, trip_status, notes, created_at`.
- **trip_stops:** `trip_stop_id → trip_id, location_id, stop_order, stop_type, estimated_arrival`; `(trip_id, stop_order)` and `(trip_id, location_id)` each identify one stop row.
- **trip_route_geometry:** `trip_id → provider, profile, geometry_json, distance_m, duration_s, calculated_at`.
- **travel_preferences:** `preference_id → user_id, travel_style, luggage_size, preferred_contact, updated_at`; `user_id` is also unique and determines the preference row.
- **connection_requests:** `request_id → trip_id, requester_user_id, request_status, message, created_at, responded_at`; `(trip_id, requester_user_id)` identifies one request per traveler/trip pair.
- **user_blocks:** `block_id → blocker_user_id, blocked_user_id, reason, created_at`; `(blocker_user_id, blocked_user_id)` identifies one directed block.
- **activity_logs:** `log_id → actor_user_id, event_type, entity_type, entity_id, details, created_at`.

## 3. First normal form (1NF)

The relational design avoids repeating groups and multi-column stop slots:

- A trip's origin and final destination are foreign keys in `trips`.
- Each intermediate/ordered route stop is a separate `trip_stops` row with an integer `stop_order`; there are no `stop_1`, `stop_2`, etc. columns.
- Each connection request, block and audit event is stored as its own row.
- Scalar attributes have one value per row; ENUMs constrain status/preference domains.

**JSON note for the viva:** `trip_route_geometry.geometry_json` stores one GeoJSON document and `activity_logs.details` stores one audit payload. The application treats each JSON document as an opaque value, not as a relational key or join determinant. MySQL stores each in one JSON column. If the assignment applies the strictest textbook interpretation that nested JSON is non-atomic, these two payloads must be decomposed into child relations (for example, ordered route-point rows and activity-log key/value rows) before claiming strict 1NF. Do not hide this assumption.

## 4. Second normal form (2NF)

All relations with a single-column primary key satisfy 2NF because no non-key attribute can depend on only part of a one-column key.

For relations with composite alternate keys:

- In `trip_stops`, a trip alone has many stops and a location can appear in many trips; the stop's order/type/arrival are properties of the complete stop identity, not of only `trip_id` or only `location_id`.
- In `connection_requests`, a trip can have many requesters and a requester can request many trips; status/message/timestamps belong to the complete `(trip_id, requester_user_id)` pair.
- In `user_blocks`, the directed block is identified by the complete blocker/blocked pair.
- In `locations`, city, region and country together identify a named place when region is supplied; no subset is assumed to uniquely identify a place.

There are no declared partial dependencies of non-key attributes on a proper subset of these composite candidate keys.

## 5. Third normal form (3NF)

For the declared functional dependencies, each non-trivial determinant is a candidate key. Therefore every non-key attribute depends on a key, the whole key, and nothing but a key.

The schema also avoids common transitive dependencies by separating entities:

- User name/email/password data live in `users`; private optional profile attributes live in the one-to-one `user_profiles` relation; `trips` stores only `owner_user_id`.
- City/address/provider metadata live in `locations`; `trips` and `trip_stops` store location foreign keys.
- Ordered stop facts live in `trip_stops`, not as repeated columns in `trips`.
- Route provider/profile/geometry/metrics live in the one-to-one `trip_route_geometry` relation.
- One user's preferences live in `travel_preferences`, not repeated in every trip.
- Requester/trip workflow facts live in `connection_requests`.
- Directed blocks live in `user_blocks`.
- Audit facts live in `activity_logs`.

No non-key attribute in one of these relations is used as a determinant for another non-key attribute in the same relation under the declared business rules.

## 6. Integrity mechanisms supporting the design

- Primary keys and alternate UNIQUE constraints prevent duplicate entity identities and duplicate trip-stop/request/block pairs.
- Foreign keys prevent orphan trips, stops, requests, preferences, route geometry and audit actors.
- CHECK constraints validate coordinate pairing, seat counts, fare consistency/limits, vehicle ownership semantics, route distance/duration and stop order/type.
- Indexes support origin/departure/status matching, owner trip listing, stop lookup, request workflow and audit retrieval.
- Cascading rules remove dependent route geometry/stops/requests when their parent trip is deleted, while user/location references are restricted where history or trip references must remain valid.

## 7. What to say if asked “is the whole schema in 3NF?”

The relational attributes and declared functional dependencies are designed to satisfy 3NF. The two JSON document columns are intentionally opaque application payloads. If the evaluator interprets JSON internals as repeating/non-atomic groups, present that as a deliberate denormalized payload boundary and propose route-point and audit-detail child relations for strict textbook 1NF. The final claim must follow the lecturer's definition and the assignment handout.
