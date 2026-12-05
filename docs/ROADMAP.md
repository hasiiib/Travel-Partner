# Fast-Track Delivery Roadmap

**Updated:** 2026-12-06 · **Mode:** ASAP, single developer

## Database and environment

- [x] Cross-platform Docker/CI foundation.
- [x] Eight-table MySQL schema, fictional seed, constraints and ERD.
- [x] Route validation, audit triggers and negative/positive tests.
- [x] 17 core queries, 3 views, roles and composite indexes.
- [x] EXPLAIN before/after artifact and consolidated SQL clean rebuild.
- [ ] Final 3NF/rubric alignment against original handout.

## Application

- [x] Flask/MySQL connection with restricted travel_app_role.
- [x] Registration, login, password hashing, CSRF, sessions and profile.
- [x] Trip list/detail/create and ordered route stops (CI pending).
- [x] Owner-only cancellation with integration test (CI pending).
- [ ] Pass trip-management CI and merge.
- [x] Route-aware matching page with same origin, candidate destination on the current user's route, 180-minute window and bidirectional block exclusion (CI pending).
- [ ] Pass matching CI and merge.
- [ ] Connection request create/respond/cancel.
- [ ] Block-aware matching and ownership authorization tests.
- [ ] Login rate limiting and abuse controls.

## Submission

- [ ] Final 3NF/data dictionary and exact rubric checklist.
- [ ] Final EXPLAIN interpretation and PDF report.
- [ ] Screenshots, demo flow and viva notes.
- [ ] Codespaces/physical Docker verification and final privacy/history review.

## Scope rules

Preserve same-origin and destination-along-route matching. Keep local-first, cross-platform. No OTP, external maps, payments, cloud DB or Android app in this DBMS phase. Mark complete only after CI and evidence pass.
