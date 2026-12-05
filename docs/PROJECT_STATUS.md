# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** Secure account workflows and per-user authorization

## Completed

- [x] Flask starter UI, health endpoint and MySQL connection layer.
- [x] MySQL 8.4 schema, fictional seed data, constraints and ordered route stops.
- [x] Route integrity triggers and 17 negative SQL tests.
- [x] Normalized connection requests, 17 query examples, 3 views and 2 academic roles.
- [x] AFTER request audit triggers and actor/date composite index with EXPLAIN CI artifact.
- [x] Consolidated SQL submission; clean database rebuild from that file passes CI.
- [x] Restricted travel_app_role; direct bootstrap privileges revoked and role assignment verified.
- [x] Python CI passes on Windows, macOS and Ubuntu; MySQL 8.4 checks pass.

## Current application work

- [x] Password-hashed registration and login routes implemented.
- [x] Flask-Login session management and session clearing on authentication transitions.
- [x] CSRF protection on forms, including logout.
- [x] Authenticated profile route and responsive account templates.
- [x] Unit and MySQL end-to-end auth tests added; CI pending.
- [ ] Login rate limiting and abuse controls.
- [ ] Per-user authorization for trips, requests, blocks and preferences.
- [ ] Trip creation and route-aware matching UI.

## Not yet verified

- [ ] Exact original DBMS assignment handout review; checklist remains provisional.
- [ ] Real Codespaces and physical Windows/macOS/Linux Docker runs.
- [ ] Final 3NF proof, EXPLAIN interpretation, PDF report, screenshots and viva prep.
- [ ] No public deployment; no OTP, phone verification or external maps in current scope.

## Next actions

1. Pass authentication CI and merge.
2. Add rate limiting and test ownership/authorization boundaries.
3. Implement trip creation and route-aware search against MySQL.
4. Complete final DBMS report and demo evidence.
