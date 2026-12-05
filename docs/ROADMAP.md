# Fast-Track Delivery Roadmap

**Updated:** 2026-12-06 · **Mode:** ASAP, single developer

## Database and environment

- [x] Cross-platform Docker/CI foundation and Windows/macOS/Linux Python CI.
- [x] Eight-table MySQL schema, fictional seed, constraints and ERD.
- [x] Route validation, audit triggers and positive/negative integrity tests.
- [x] 17 core queries, 3 views, roles/grants and composite indexes.
- [x] EXPLAIN before/after scripts and consolidated SQL clean rebuild verified in CI.
- [ ] Final 3NF/rubric alignment against the original assignment handout.

## Application

- [x] Flask/MySQL connection with restricted application role.
- [x] Registration, login, password hashing, CSRF, sessions and profile.
- [x] Login/register POST rate limits with user-friendly 429 handling and unit coverage.
- [x] Trip list/detail/create, ordered route stops, owner-only cancellation and edit of departure/seats/notes.
- [x] Route-aware matching with same origin, candidate destination on the reference route, departure window, availability, active account and bidirectional block filtering.
- [x] Connection request send/re-send, owner accept/decline and requester cancel; seat reservation is transactional.
- [x] Block/unblock controls from trip details and personal blocked-users list.
- [x] Private travel preference editing for travel style, luggage size and preferred contact channel.
- [ ] Pass trip-edit integration CI and merge.
- [ ] Review authorization and lifecycle edge cases; complete any assignment-required admin/report workflows.
- [ ] Final responsive/accessibility and manual acceptance pass.

## Submission

- [ ] Final 3NF/data dictionary and exact rubric checklist.
- [ ] Final EXPLAIN interpretation and PDF report.
- [ ] Screenshots, demo flow and viva notes.
- [ ] Codespaces/physical Docker verification and final privacy/dependency review.

## Scope rules

Preserve same-origin and destination-along-route matching. Keep local-first and cross-platform. No OTP, external maps, payments, cloud DB, public hosting or Android app in this DBMS phase. Mark work complete only after CI and evidence pass.
