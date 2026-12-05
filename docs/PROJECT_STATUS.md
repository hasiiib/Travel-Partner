# Project Status

**Last updated:** 2026-12-06  
**Current gate:** Connection-request lifecycle verification, then abuse controls and remaining authorization

## Completed

- [x] Flask/MySQL connection through the restricted application role.
- [x] Password-hashed registration/login, Flask-Login sessions, CSRF protection and authenticated profile.
- [x] MySQL 8.4 schema, deterministic fictional seed, route integrity and audit triggers.
- [x] 17 SQL queries, 3 privacy-aware views, roles, indexes and EXPLAIN before/after scripts.
- [x] Consolidated SQL submission passes a clean MySQL rebuild in CI.
- [x] Trip list/detail/create, ordered route stops and owner-only cancellation.
- [x] Route-aware matching: same origin, candidate final destination on the searching user's ordered route, ±180-minute window, available trips, active owners, self-match exclusion and bidirectional block exclusion.
- [x] Python CI passes on Windows, macOS and Ubuntu; MySQL 8.4 integration suite passes.

## Current application work

- [x] Connection request send, re-send after declined/cancelled, owner accept/decline and requester cancellation implemented.
- [x] Accepting a request reserves one seat atomically; trip becomes full at zero seats.
- [x] Cancelling a trip cancels all pending requests in the same transaction.
- [x] Ownership checks, block checks, CSRF forms and activity-log trigger coverage added.
- [ ] Pass connection-request CI and merge.
- [ ] Login/register rate limiting and account-abuse controls.
- [ ] Complete block management UI and privacy controls; matching/request checks already honor either block direction.
- [ ] Review all trip/request state transitions and authorization boundaries.

## Remaining submission work

- [ ] Verify the exact original DBMS assignment handout and finalize 3NF proof.
- [ ] Interpret actual EXPLAIN output and prepare report, screenshots, demo and viva notes.
- [ ] Verify Codespaces and physical Docker runs on available host platforms.
- [ ] Final privacy and dependency review; repository history metadata review remains separate from new commits.
