# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** Gate 2/3 — initial ERD and database foundation

## Confirmed direction

- [x] Current deliverable is a web app, not Android.
- [x] Flask + MySQL 8.4 container runtime.
- [x] No external DB, cloud backend, OTP, external maps or public deployment in current DBMS phase.
- [x] Same origin; candidate destination can be a stored stop along another trip's route.
- [x] GitHub is source of truth.
- [x] Codespaces and Docker Compose are the two supported run paths.
- [x] Windows/macOS/Linux portability policy, UTF-8/LF normalization and configurable host ports documented.

## Completed artifacts

- [x] Feature branch and baseline Flask UI/health endpoint.
- [x] Initial Python smoke tests and GitHub Actions workflow.
- [x] Fast-track roadmap and assignment checklist draft.
- [x] Codespaces dev-container and Docker Compose services.
- [x] Initial ERD and normalization notes.
- [x] Initial MySQL schema: 8 related tables with PK/FK, UNIQUE, CHECK, DEFAULT and indexes.
- [x] Deterministic seed script: 15 users, 15 locations, 15 trips, 39 route stops, 15 preferences, 15 connection requests, 15 blocks and 130 activity logs.
- [x] MySQL first-volume initialization wired into Compose.
- [x] Cross-platform CI matrix drafted for Windows, macOS and Linux; MySQL 8.4 clean-build job added.

## Not yet verified

- [ ] Run the updated GitHub Actions matrix and confirm all OS jobs pass.
- [ ] Confirm MySQL 8.4 accepts the schema and seed SQL in CI.
- [ ] Create/open a real Codespace and confirm automatic port forwarding.
- [ ] Run Docker Compose manually on physical Windows, macOS and Linux hosts.
- [ ] Finalize functional dependencies and data dictionary against the exact assignment handout.
- [ ] Flask-MySQL connection and application workflows.
- [ ] Required queries, views, roles, indexes/EXPLAIN evidence, triggers and final report.

## Implementation status

| Component | Status |
|---|---|
| Flask starter UI | Implemented; earlier smoke tests passed |
| Cross-platform Python CI | Added; new matrix run pending |
| MySQL schema and seed | Added; MySQL CI verification pending |
| ERD / 3NF | Initial draft; final review pending |
| Codespaces / Docker Compose | Configured; runtime not yet verified |
| Flask-MySQL integration | Pending |
| Trips / matching / requests | Pending |
| Required queries / views / roles | Pending |
| Indexes / EXPLAIN / triggers | Initial indexes in schema; full evidence pending |
| PDF report / demo / viva | Pending |

## Next actions

1. Verify the new cross-platform CI and clean MySQL build.
2. Fix any SQL/runtime issues found by CI.
3. Add Flask database connectivity and health reporting.
4. Implement trip creation and route-aware matching.
5. Add the full DBMS query/view/security/index/trigger deliverables.

## Progress policy

A requirement is complete only after its executable artifact and verification evidence exist. Do not claim physical-host verification from CI alone. Do not commit credentials or personal data.
