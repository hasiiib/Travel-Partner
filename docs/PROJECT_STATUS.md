# Project Status

**Last updated:** 2026-12-06  
**Current gate:** Block management and remaining authorization

## Completed

- [x] Flask/MySQL connection through the restricted application role.
- [x] Password-hashed registration/login, Flask-Login sessions, CSRF protection and authenticated profile.
- [x] Login POST rate limit: 5 attempts/minute/IP; registration POST rate limit: 3 attempts/hour/IP; friendly 429 page.
- [x] MySQL 8.4 schema, deterministic fictional seed, route integrity and audit triggers.
- [x] 17 SQL queries, 3 privacy-aware views, roles, indexes and EXPLAIN before/after scripts.
- [x] Consolidated SQL submission passes a clean MySQL rebuild in CI.
- [x] Trip list/detail/create, ordered route stops and owner-only cancellation.
- [x] Route-aware matching: same origin, candidate final destination on the searching user's ordered route, ±180-minute window, available trips, active owners, self-match exclusion and bidirectional block exclusion.
- [x] Connection request send/re-send, owner accept/decline and requester cancellation.
- [x] Accepting a request reserves one seat atomically; trip cancellation cancels pending requests in the same transaction.
- [x] Python CI passes on Windows, macOS and Ubuntu; MySQL 8.4 integration suite passes for authentication, trips, matching and connection requests.

## Current application work

- [x] Block/unblock UI from trip details and a personal blocked-users page implemented.
- [x] Blocking prevents new requests and matching; request acceptance is rechecked against blocks.
- [ ] Pass block-management CI and merge.
- [ ] Review all trip/request/block state transitions and authorization boundaries.
- [ ] Complete preferences management and any remaining account privacy controls.

## Remaining submission work

- [ ] Verify the exact original DBMS assignment handout and finalize 3NF proof.
- [ ] Interpret actual EXPLAIN output and prepare report, screenshots, demo and viva notes.
- [ ] Verify Codespaces and physical Docker runs on available host platforms.
- [ ] Final privacy and dependency review; repository history metadata review remains separate from new commits.
