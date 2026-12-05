# Fast-Track Delivery Roadmap

**Mode:** ASAP, single developer  
**Updated:** 2026-12-06  
**Schedule:** No fixed 12-week timeline. Work proceeds by dependency and verified deliverables.

## Gate 1 — Runnable environment and scope

- [x] Confirm local web-app deliverable, not Android app.
- [x] Choose Flask + MySQL 8.0+.
- [x] Create branch and baseline project docs.
- [x] Add Flask starter application and smoke tests.
- [x] Add GitHub Actions checks.
- [x] Add Codespaces dev-container and Docker Compose web + MySQL setup.
- [ ] Verify Codespaces startup end-to-end.
- [ ] Verify downloaded ZIP + Docker Compose startup.

**Exit:** browser-based GitHub run path and portable instructor demo path both verified.

## Gate 2 — ERD and 3NF design

- [ ] Finalize entities, attributes, primary/foreign keys and cardinalities.
- [ ] Create ER diagram and data dictionary.
- [ ] Document functional dependencies and 3NF reasoning.
- [ ] Confirm at least 7 meaningful tables.
- [ ] Review schema against every assignment requirement.

**Exit:** complete, reviewed database design.

## Gate 3 — Complete MySQL database

- [ ] Create ordered schema SQL with PK/FK and suitable NOT NULL, UNIQUE, CHECK and DEFAULT constraints.
- [ ] Add deterministic sample data with 15+ rows in each main table.
- [ ] Add 120+ rows to the largest transaction/log table.
- [ ] Implement route-stop data supporting same-origin and destination-on-route matching.
- [ ] Add a clean database reset/rebuild path.
- [ ] Test scripts on MySQL 8.0+.
- [ ] Consolidate development SQL into one final submission script.

**Exit:** one repeatable database build with assignment-compliant data.

## Gate 4 — Working web application

- [ ] Dashboard and local authentication/session flow.
- [ ] Profile view/edit.
- [ ] Create/list/view/update/cancel trips.
- [ ] View route stops.
- [ ] Search compatible companions and explain each match.
- [ ] Send/respond to connection requests.
- [ ] Block/report and basic admin review if retained in final ERD.
- [ ] Validate ownership, inputs and state transitions.
- [ ] Add automated route-matching and application integration tests.

**Exit:** a user can create a trip, discover a valid companion, and complete a connection-request flow.

## Gate 5 — Required DBMS evidence

- [ ] At least 12 SQL queries meeting the exact assignment breakdown.
- [ ] At least 3 views, including one that hides sensitive columns/rows.
- [ ] At least 2 MySQL users/roles with GRANT and REVOKE.
- [ ] At least 3 indexes including a composite index.
- [ ] EXPLAIN evidence before and after indexes.
- [ ] At least 4 triggers, including BEFORE validation with SIGNAL and AFTER audit/synchronization.
- [ ] Positive/negative tests for constraints and triggers.

**Exit:** every technical requirement has executable SQL and saved evidence.

## Gate 6 — Submission package

- [ ] Final consolidated SQL script runs on a clean MySQL 8.0+ database.
- [ ] PDF report includes ERD, 3NF, schema, data, query outputs, views, permissions, indexes, triggers and app screenshots.
- [ ] README and setup instructions are instructor-friendly.
- [ ] 10-minute demo sequence and viva notes are ready.
- [ ] Final verification checklist passes.
- [ ] Tag final submission commit.

**Exit:** downloaded repository runs with Docker Compose and all assignment deliverables are present.

## Priority rules

1. Assignment requirements outrank optional visual polish.
2. Preserve same-origin / destination-along-route matching.
3. Prefer a working simple screen over unfinished complexity.
4. Do not add cloud integrations, OTP, maps or mobile app work to this phase.
5. A task is complete only when implemented, tested and documented.
6. Update this roadmap, DBMS_REQUIREMENTS_CHECKLIST.md and PROJECT_STATUS.md at each gate.
