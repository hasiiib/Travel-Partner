# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** Security/privacy baseline and database engineering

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
- [x] MySQL 8.4 clean-build CI and Python CI matrix passed on the foundation commit (Windows, macOS and Ubuntu).
- [x] Initial privacy/security review of ignore rules and environment configuration.
- [x] Flask secret key moved to environment-backed configuration with random local fallback.
- [x] Docker Compose debug mode disabled by default.
- [x] Baseline HTTP security headers, cookie settings and request-size limit added.
- [x] Security baseline unit tests added.

## Not yet verified or implemented

- [ ] Security-baseline branch CI and review.
- [ ] Exact original DBMS assignment handout review; current checklist is provisional.
- [ ] Rewrite existing commit history to remove the personal author email (requires explicit approval because it rewrites repository history).
- [ ] Create/open a real Codespace and confirm automatic port forwarding.
- [ ] Run Docker Compose manually on physical Windows, macOS and Linux hosts.
- [ ] Finalize functional dependencies and data dictionary against the exact assignment handout.
- [ ] Flask-MySQL connection and application workflows.
- [ ] Authentication, password hashing, CSRF and authorization.
- [ ] Required queries, views, roles, indexes/EXPLAIN evidence, triggers and final report.

## Implementation status

| Component | Status |
|---|---|
| Flask starter UI | Implemented |
| Initial cross-platform Python CI | Passed on foundation commit |
| MySQL schema and seed | Passed clean-build CI on foundation commit |
| Security/privacy baseline | Implemented on feature branch; CI pending |
| ERD / 3NF | Initial draft; final review pending |
| Codespaces / Docker Compose | Configured; runtime not yet verified by user |
| Flask-MySQL integration | Pending |
| Trips / matching / requests | Pending |
| Required queries / views / roles | Pending |
| Indexes / EXPLAIN / triggers | Initial indexes in schema; full evidence pending |
| PDF report / demo / viva | Pending |

## Next actions

1. Pass CI for the security/privacy baseline and merge it.
2. Confirm the original assignment rubric.
3. Complete database design review and DBMS deliverables.
4. Integrate Flask with MySQL and implement secure application workflows.

## Progress policy

A requirement is complete only after its executable artifact and verification evidence exist. Do not claim physical-host verification from CI alone. Do not commit credentials or real personal data.
