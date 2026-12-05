# Technical Architecture — Local First

**Status:** Active local architecture  
**Updated:** 2026-12-06

## 1. Architecture overview

```
Browser (localhost)
    |
    | HTTP
    v
Python Flask application
    |
    | parameterized SQL
    v
MySQL 8.0+ (local machine)
    |
    +-- users and profiles
    +-- locations, routes and ordered route stops
    +-- trips and preferences
    +-- connection requests
    +-- blocks and reports
    +-- conversations/messages (only if included in final scope)
    +-- activity/audit log
```

No cloud service or external database is involved in the current milestone.

## 2. Technology choices

| Layer | Current choice | Reason |
|---|---|---|
| Backend | Python 3 + Flask | Lightweight, understandable local web framework |
| Database | MySQL 8.0+ | Explicit assignment requirement |
| Database driver | mysql-connector-python | Direct MySQL connectivity from Python |
| Frontend | HTML templates, CSS, vanilla JavaScript | Simple local stack with no frontend build service |
| UI | Custom responsive CSS | Avoid dependency on hosted UI assets during demo |
| Testing | Python unittest + MySQL integration checks | Reproducible verification |
| Automation | GitHub Actions | Run automated checks on pushes and pull requests |
| Local environment | venv + local MySQL | No cloud account required |

## 3. Proposed relational model

The final ERD and schema will be committed before feature implementation. Target entities:

- **users** — account identity, password hash, role/status and timestamps.
- **locations** — reusable origin/destination/stop reference data.
- **routes** — named route with origin and final destination.
- **route_stops** — ordered locations belonging to a route.
- **trips** — user journey, route, date/time, capacity and status.
- **travel_preferences** — optional preferences associated with a user/trip.
- **connection_requests** — requester, recipient/trip and request status.
- **blocks** — directional user block relationship.
- **reports** — user-submitted safety/moderation reports.
- **conversations/messages** — only if messaging is retained in the final academic scope.
- **activity_logs** — audit events; target at least 120 seeded rows.

The exact table count and relationship details will be finalized in the ERD. Avoid storing repeated location or user descriptions in transaction tables when a foreign key can represent the relationship.

## 4. Route-aware matching

For the local DBMS prototype:
1. Load the searching trip and its route.
2. Confirm the candidate trip is active and belongs to a different, non-blocked user.
3. Compare origin IDs (same origin in the initial rule).
4. Find whether the candidate destination location occurs in the searching route's ordered route_stops.
5. Apply date/time compatibility.
6. Return the matching route-stop order and a clear explanation.

The SQL implementation should support the required multi-table joins and be explainable in the report. Unit/integration tests must include same-origin match, destination not on route, reverse/invalid ordering, same-user exclusion, blocked-user exclusion and inactive-trip exclusion.

## 5. Database quality and security

- Use InnoDB and utf8mb4.
- Use PK/FK constraints and suitable ON DELETE behavior.
- Apply NOT NULL, UNIQUE, CHECK and DEFAULT constraints where appropriate.
- Use DECIMAL for exact numeric values if any cost fields are introduced.
- Store password hashes only.
- Use parameterized queries and server-side validation.
- Keep database accounts least-privileged; do not connect the web app as root.
- Use views to restrict sensitive data.
- Demonstrate GRANT and REVOKE with dedicated MySQL users/roles.
- Use triggers for validated data rules and audit logging; avoid hidden business logic that is not documented.
- Add indexes only for actual query patterns and capture EXPLAIN evidence.

## 6. Local configuration

The app will read local configuration from environment variables or an ignored `.env` file. A safe `.env.example` will document variable names without real credentials. The local MySQL database name and setup instructions will be documented in `docs/LOCAL_DEVELOPMENT.md`.

## 7. Future architecture (deferred)

Possible later components: cloud backend, hosted relational database, external routing/geocoding provider, map renderer, OTP, push notifications, public deployment and Android client. Do not add these dependencies to the current local implementation.
