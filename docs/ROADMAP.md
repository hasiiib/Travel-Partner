# Fast-Track Delivery Roadmap

**Mode:** ASAP, single developer  
**Updated:** 2026-12-06  
**Schedule:** Dependency-based; preserve all confirmed assignment requirements.

## Gate 1 — Runnable environment and portability

- [x] Flask starter and smoke tests.
- [x] Codespaces dev-container and Docker Compose services.
- [x] Document Windows/macOS/Linux prerequisites and identical launch command.
- [x] Add UTF-8/LF rules, configurable ports and first-run SQL initialization.
- [ ] Verify CI on Windows, macOS and Linux.
- [ ] Verify MySQL clean build in CI.
- [ ] Verify real Codespaces and physical-host Docker runs.

## Gate 2 — ERD and 3NF design

- [x] Initial 8-table relational model and ERD.
- [x] Primary/foreign keys, uniqueness and check constraints.
- [ ] Finalize functional dependencies and data dictionary against the exact handout.
- [ ] Review every relationship and referential action.

## Gate 3 — Complete MySQL database

- [x] Initial ordered schema and seed scripts.
- [x] At least 15 rows in core entity tables and 130 activity-log rows in seed design.
- [x] Ordered route-stop representation for destination-on-route matching.
- [ ] Validate scripts on MySQL 8.4.
- [ ] Add assignment-specific query, view, role, index/EXPLAIN and trigger scripts.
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

- [ ] Confirm exact assignment rubric from the original handout.
- [ ] Implement and test every required SQL query/view/permission/index/trigger.
- [ ] Save EXPLAIN and trigger-test evidence.
- [ ] Generate final PDF report and screenshots.
- [ ] Prepare 10-minute demo and viva notes.
- [ ] Tag final submission commit.

## Priority rules

1. Confirmed assignment requirements outrank optional visual polish.
2. Preserve same-origin / destination-along-route matching.
3. Keep one Docker-based runtime for Windows, macOS and Linux.
4. Do not mark an item complete until it is implemented, tested and documented.
5. No cloud integrations, OTP, external maps or mobile app work in this phase.
