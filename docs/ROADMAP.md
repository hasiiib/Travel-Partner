# Fast-Track Delivery Roadmap

**Mode:** ASAP, single developer  
**Updated:** 2026-12-06  
**Schedule:** Dependency-based; preserve all confirmed assignment requirements.

## Gate 0 — Privacy and security baseline

- [x] Review Git ignore and Docker build exclusions for local secrets.
- [x] Move Flask secret key out of source code.
- [x] Disable debug mode by default in Compose.
- [x] Add baseline response headers, safe cookie defaults and request-size limit.
- [x] Add unit tests for security defaults.
- [x] Pass CI on Windows, macOS, Ubuntu and MySQL 8.4; merge to main.
- [ ] Decide whether to rewrite historical commits containing personal author metadata.

## Gate 1 — Runnable environment and portability

- [x] Flask starter and smoke tests.
- [x] Codespaces dev-container and Docker Compose services.
- [x] Document Windows/macOS/Linux prerequisites and identical launch command.
- [x] Add UTF-8/LF rules, configurable ports and first-run SQL initialization.
- [x] Foundation CI passed on Windows, macOS and Linux; clean MySQL build passed.
- [ ] Verify real Codespaces and physical-host Docker runs.

## Gate 2 — ERD and 3NF design

- [x] Initial 8-table relational model and ERD.
- [x] Primary/foreign keys, uniqueness and check constraints.
- [x] Draft data dictionary and functional dependencies.
- [ ] Confirm exact original assignment handout and finalize normalization proof.
- [ ] Review every relationship and referential action.

## Gate 3 — Complete MySQL database

- [x] Initial ordered schema and seed scripts.
- [x] At least 15 rows in core entity tables and 130 activity-log rows in seed design.
- [x] Ordered route-stop representation for destination-on-route matching.
- [x] Trip, route-stop, request and block validation triggers merged and tested in MySQL 8.4.
- [x] Seventeen negative SQL integrity tests passed in CI.
- [x] Normalize connection requests by deriving the recipient from the trip owner; schema, seed and integrity tests passed MySQL 8.4 CI.
- [x] Draft 17 core SQL queries, 3 privacy-aware views and 2 least-privilege roles (CI pending).
- [ ] Verify the query/view/role pack in CI and merge it.
- [ ] Add assignment-specific index/EXPLAIN and remaining trigger evidence.
- [ ] Consolidate all SQL into one final submission script.

## Gate 4 — Working web application

- [ ] Flask/MySQL integration.
- [ ] Authentication and profile management.
- [ ] Create/list/update/cancel trips and manage route stops.
- [ ] Search route-compatible companions with match explanations.
- [ ] Send/respond to connection requests.
- [ ] Block/report and authorization validation.
- [ ] Integration tests.

## Gate 5 — DBMS evidence and submission

- [ ] Implement and test every required SQL query/view/permission/index/trigger.
- [ ] Save EXPLAIN and trigger-test evidence.
- [ ] Generate final PDF report and screenshots.
- [ ] Prepare demo and viva notes.
- [ ] Tag final submission commit.

## Priority rules

1. Confirmed assignment requirements outrank optional visual polish.
2. Preserve same-origin / destination-along-route matching.
3. Keep one Docker-based runtime for Windows, macOS and Linux.
4. Do not mark an item complete until it is implemented, tested and documented.
5. No cloud integrations, OTP, external maps or mobile app work in this phase.
