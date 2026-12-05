# Project Status

**Last updated:** 2026-12-06  
**Current gate:** Route-aware matching and connection-request workflows

## Completed

- [x] Flask/MySQL connection and restricted app role.
- [x] Password-hashed registration/login, Flask-Login sessions, CSRF and authenticated profile.
- [x] MySQL 8.4 schema, fictional seed, route integrity and audit triggers.
- [x] 17 SQL queries, 3 privacy-aware views, roles, indexes and EXPLAIN evidence.
- [x] Consolidated SQL submission passes clean MySQL rebuild.
- [x] Cross-platform Python CI passes on Windows, macOS and Ubuntu.

## Current application work

- [x] Trip listing and details.
- [x] Create trip and full ordered route atomically in one transaction.
- [x] Validate unique route locations, future departure, seats and notes.
- [x] Owner-only trip cancellation with non-disclosing 404 for other users.
- [x] MySQL integration tests for route order and cancellation authorization added; CI pending.
- [ ] Pass trip-management CI and merge.
- [ ] Route-aware companion matching UI.
- [ ] Connection request send/respond/cancel flows.
- [ ] Block-aware matching and per-user authorization tests.
- [ ] Login rate limiting and abuse controls.

## Remaining submission work

- [ ] Verify exact original DBMS assignment handout and finalize 3NF proof.
- [ ] Interpret EXPLAIN output and prepare report/screenshots/demo/viva.
- [ ] Verify Codespaces and physical Docker runs.
- [ ] Review repository history for personal author metadata; history rewrite needs approval.
