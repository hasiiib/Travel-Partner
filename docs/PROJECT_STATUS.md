# Project Status

**Last updated:** 2026-12-06  
**Overall status:** Active development — local DBMS web app  
**Current phase:** Week 1 — scope and foundation

## Confirmed project direction

- [x] Preserve the Travel Companion route-overlap product concept.
- [x] Current deliverable is a local web application, not an Android app.
- [x] Python Flask + MySQL 8.0+ selected as initial implementation stack.
- [x] No cloud database, Supabase, Firebase or hosted backend in current phase.
- [x] No OTP/SMS, online maps, external geocoding/routing or deployment in current phase.
- [x] Route matching will use explicit local route-stop records.
- [x] Assignment requirements transcribed into a traceable checklist.

## Completed in this setup pass

- [x] Reviewed the supplied DBMS Mini Project Assignments document.
- [x] Inspected the existing repository planning documents.
- [x] Created development branch `feature/local-dbms-web-app`.
- [x] Updated project scope and roadmap for the DBMS web-app deliverable.
- [x] Added initial Flask application scaffold.
- [x] Added automated Python test workflow.
- [x] Verify workflow run on GitHub Actions (first run passed).
- [ ] Run application locally on developer machine.

## Current implementation status

| Component | Status | Evidence / next action |
|---|---|---|
| Flask starter app | Scaffolded; CI smoke tests pass | Run on developer machine and verify routes |
| MySQL connection layer | Not started | Add after local MySQL setup |
| ERD and 3NF | Not started | Week 2 |
| Schema and constraints | Not started | Week 3 |
| Seed data | Not started | Week 3 |
| Route matching | Not started | Week 6 |
| Required SQL queries | Not started | Week 8 |
| Views and privileges | Not started | Week 9 |
| Indexes and EXPLAIN | Not started | Week 10 |
| Triggers | Not started | Week 10 |
| PDF report and demo | Not started | Weeks 11–12 |

## Immediate next steps

1. Finalize ERD and 3NF table design.
2. Build the MySQL schema script.
3. Prepare deterministic sample data meeting the minimum row counts.
4. Connect Flask to the local MySQL database.
5. Implement profile, trip and matching workflows.

## Progress rules

- Update this file whenever a task changes state.
- Update the roadmap and requirement checklist together.
- Do not claim a requirement is complete without a runnable SQL/test artifact.
- Record important scope or design changes in `DECISIONS.md`.
- Do not commit secrets or actual personal data.
