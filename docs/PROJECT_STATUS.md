# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** SQL query, view and role pack

## Confirmed direction

- [x] Current deliverable is a web app, not Android.
- [x] Flask + MySQL 8.4 container runtime.
- [x] No external DB, cloud backend, OTP, external maps or public deployment in current DBMS phase.
- [x] Same origin; candidate destination can be a stored stop along another trip's route.
- [x] GitHub is source of truth.
- [x] Codespaces and Docker Compose are the two supported run paths.
- [x] Windows/macOS/Linux portability policy, UTF-8/LF normalization and configurable host ports documented.

## Completed artifacts

- [x] Initial Flask UI and health endpoint.
- [x] Python smoke tests and GitHub Actions workflow.
- [x] Codespaces dev-container and Docker Compose services.
- [x] Initial ERD and normalization notes.
- [x] Initial MySQL schema: 8 related tables with PK/FK, UNIQUE, CHECK, DEFAULT and indexes.
- [x] Deterministic fictional seed script: 15 users, 15 locations, 15 trips, 39 route stops, 15 preferences, 15 connection requests, 15 blocks and 130 activity logs.
- [x] Foundation CI passed on Windows, macOS, Ubuntu and MySQL 8.4.
- [x] Privacy/security baseline merged to main; its Windows, macOS, Ubuntu and MySQL 8.4 checks passed.
- [x] Flask secret key is environment-backed with a random local fallback; Docker debug mode is disabled by default.
- [x] Baseline HTTP security headers, cookie settings, request-size limit and unit tests.
- [x] Database integrity PR #5 merged after all CI jobs passed.
- [x] Route-completeness PR #6 merged; all 17 negative SQL tests passed in MySQL 8.4 CI.
- [x] MySQL triggers enforce trip endpoint validity, route-stop order/completeness, connection-request ownership and no self-block.

## Current database design work

- [x] Remove duplicated connection-request recipient; derive recipient from trip owner.
- [x] Draft data dictionary and functional dependencies.
- [x] Connection-request normalization and seed data passed MySQL 8.4 CI.
- [ ] Finalize 3NF proof and dictionary against exact assignment handout.
- [x] Draft 17-query SQL pack, 3 privacy-aware views and 2 least-privilege roles; CI verification pending.

## Not yet verified or implemented

- [ ] Exact original DBMS assignment handout review; current checklist is provisional.
- [ ] Rewrite existing commit history to remove personal author metadata (requires explicit approval because it rewrites repository history).
- [ ] Create/open a real Codespace and confirm automatic port forwarding.
- [ ] Run Docker Compose manually on physical Windows, macOS and Linux hosts.
- [ ] Flask-MySQL connection and application workflows.
- [ ] Authentication, password hashing, CSRF and authorization.
- [ ] Required queries, views, roles, indexes/EXPLAIN evidence and final report.

## Implementation status

| Component | Status |
|---|---|
| Flask starter UI | Implemented |
| Cross-platform Python CI | Passed |
| Initial MySQL schema and seed | Passed MySQL 8.4 CI |
| Security/privacy baseline | Merged; all CI jobs passed |
| Database integrity and route completeness | Merged; all 17 negative SQL tests passed |
| Connection request normalization | Merged; schema, seed and 17 integrity tests passed MySQL 8.4 CI |
| ERD / 3NF | Draft functional dependencies and data dictionary added; final rubric review pending |
| Codespaces / Docker Compose | Configured; runtime not yet physically verified |
| Flask-MySQL integration | Pending |
| Trips / matching / requests | Pending |
| SQL query/view/role pack | Implemented on feature branch; CI pending |
| Indexes / EXPLAIN / triggers | Initial indexes and domain triggers exist; assignment-specific evidence pending |
| PDF report / demo / viva | Pending |

## Next actions

1. Pass CI for the query/view/role pack and merge it.
2. Confirm the original assignment rubric and finalize the DBMS acceptance checklist.
3. Complete index/EXPLAIN evidence and the consolidated SQL package.
4. Integrate Flask with MySQL and implement secure application workflows.

## Progress policy

A requirement is complete only after its executable artifact and verification evidence exist. Do not claim physical-host verification from CI alone. Do not commit credentials or real personal data.
