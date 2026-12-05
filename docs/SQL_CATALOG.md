# SQL Query, View and Role Catalogue

**Target:** MySQL 8.4  
**Status:** First working DBMS feature pack; assignment-specific counts and wording remain provisional until the original handout is checked.

## Core query pack

Run `database/queries/01_core_queries.sql` after schema, seed and view initialization. The file contains 17 labelled queries:

| Query | Purpose | SQL concepts |
|---|---|---|
| Q01 | Find travelers with the same origin whose destination is a stop along the selected trip | 5-table joins, NOT EXISTS, route-aware matching, ORDER BY |
| Q02 | List open trips using the summary view | View, ORDER BY |
| Q03 | Show one trip's ordered route | INNER JOIN, ORDER BY |
| Q04 | Show pending requests for trips owned by a user | 3-table join, WHERE |
| Q05 | Show outgoing request history | INNER JOIN, ORDER BY |
| Q06 | List active profiles with optional preferences | LEFT JOIN |
| Q07 | Filter open trips by origin and date range | Multi-table joins, range filtering |
| Q08 | Find active users with no trips | NOT EXISTS |
| Q09 | Find trips with multiple requests | GROUP BY, COUNT, HAVING |
| Q10 | Count requests by status | GROUP BY, aggregate |
| Q11 | Count route stops and estimated arrivals per trip | LEFT JOIN, GROUP BY |
| Q12 | Show recent activity for one actor | WHERE, ORDER BY, LIMIT |
| Q13 | Show blocks involving one user | Multi-table joins, OR |
| Q14 | Rank common trip origins | GROUP BY, COUNT, ORDER BY |
| Q15 | Count trips per active user | Correlated subquery |
| Q16 | Filter trips by active owners | IN subquery |
| Q17 | Include users with zero trips | LEFT JOIN, GROUP BY |

The query pack sets demo variables at the top. Change those values to test other records. Q01 uses the selected trip as the host route, requires a shared origin, matches the other trip's destination to an intermediate/destination stop, applies a departure-time window and excludes either-direction blocks.

## Views

- `v_public_active_profiles`: active user identifiers and display names only; excludes email and password_hash.
- `v_open_trip_summary`: open trips with owner display name, origin/destination cities and stop count.
- `v_connection_request_summary`: request details with requester and trip-owner display names; recipient is derived from trip ownership.

## Database roles

- `travel_readonly`: SELECT access to the three views only.
- `travel_trip_manager`: SELECT/INSERT/UPDATE on trips, route stops and connection requests, plus the masked public profile view. Direct SELECT on users is explicitly revoked.

These are database roles, not application login accounts. The application must assign them to appropriately authenticated database users and enforce per-user row authorization in its backend. The views do not provide row-level security by themselves.

## Evidence

- View/role assertions: `database/tests/02_dbms_feature_tests.sql`
- MySQL 8.4 clean-build CI: `.github/workflows/ci.yml`
- Exact assignment handout still needs to confirm required query categories, view count, role/user count and GRANT/REVOKE wording.


## Audit and performance

- `trg_connection_requests_audit_ai` writes a creation event after a valid request is inserted.
- `trg_connection_requests_audit_au` writes a status-change event after a request status changes. The actor is NULL because the trigger has no trusted application actor context.
- `idx_activity_actor_created` supports the actor/date lookup used by Q12.
- Before/after plan scripts: `database/performance/00_before_index.sql` and `01_after_index.sql`.
- Positive audit test: `database/tests/03_trigger_positive_tests.sql`.
- Index verification: `database/tests/03_performance_index_test.sql`.


## Consolidated submission

The complete clean-run SQL package is `database/submission/travel_companion_submission.sql`. It includes schema, fictional seed data, validation/audit triggers, views, roles/grants and indexes in execution order. See `docs/SUBMISSION_SQL.md` before running it.


## Application route matching

The Flask matching page follows Q01: the current user's trip is the reference route; a candidate must share its origin, and the candidate's final destination must occur as an intermediate or destination stop on the current user's ordered route. It filters non-open/full trips, inactive owners, self-matches, departures outside ±180 minutes and blocks in either direction.
