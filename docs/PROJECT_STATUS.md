# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** Flask/MySQL integration and secure authentication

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
- [x] Initial ERD, draft data dictionary and functional dependencies.
- [x] Initial MySQL schema: 8 related tables with PK/FK, UNIQUE, CHECK, DEFAULT and indexes.
- [x] Fictional seed data: 15 users, 15 locations, 15 trips, 39 route stops, 15 preferences, 15 requests, 15 blocks and 130 activity logs.
- [x] Security/privacy baseline merged; all Windows, macOS, Ubuntu and MySQL 8.4 checks passed.
- [x] Database integrity and route completeness merged; 17 negative SQL tests passed.
- [x] Connection-request normalization merged; schema, seed and integrity tests passed.
- [x] 17 SQL queries, 3 privacy-aware views and 2 least-privilege roles merged and CI-verified.
- [x] AFTER INSERT/UPDATE request audit triggers merged and positive-tested.
- [x] Composite actor/date index merged; EXPLAIN before/after evidence artifact generated in GitHub Actions.

## Current database submission work

- [x] Build one consolidated SQL script from schema, seed, triggers, views, roles and indexes.
- [x] Extend CI to drop/rebuild a clean database from the consolidated script and rerun tests.
- [x] Add restricted travel_app_role and revoke broad direct privileges from travel_app.
- [ ] Verify consolidated-submission branch in CI and merge.
- [ ] Confirm the original assignment handout and finalize the provisional rubric checklist.

## Not yet verified or implemented

- [ ] Rewrite existing commit history to remove personal author metadata (requires explicit approval because it rewrites repository history).
- [ ] Create/open a real Codespace and confirm automatic port forwarding.
- [ ] Run Docker Compose manually on physical Windows, macOS and Linux hosts.
- [x] Flask/MySQL connection module and /health/db endpoint implemented; integration test pending.
- [ ] Authentication, password hashing, CSRF and authorization.
- [ ] Final 3NF report, EXPLAIN interpretation, PDF/demo/viva evidence.

## Implementation status

| Component | Status |
|---|---|
| Flask starter UI | Implemented |
| Cross-platform Python CI | Passed |
| MySQL schema, seed and integrity triggers | Passed MySQL 8.4 CI |
| Security/privacy baseline | Merged; all CI jobs passed |
| 17 core SQL queries | Merged; clean MySQL CI execution passed |
| 3 views and 2 roles | Merged; masking and grants verified in CI |
| Audit triggers | Merged; positive and negative trigger tests passed |
| Actor/date composite index | Merged; EXPLAIN evidence artifact generated |
| Consolidated SQL submission | Merged; clean rebuild CI passed |
| ERD / data dictionary | Drafted; assignment rubric review pending |
| Codespaces / Docker Compose | Configured; runtime not physically verified |
| Flask-MySQL connection | Implemented on feature branch; CI pending |
| Trips / matching / requests UI | Pending |
| Final report/demo/viva | Pending |

## Next actions

1. Pass CI for restricted app-role connectivity and merge it.
2. Implement secure registration/login, CSRF and authorization workflows.
3. Confirm the original assignment rubric and finish final report/evidence.
4. Verify Docker Compose and Codespaces on real runtimes.

## Progress policy

A requirement is complete only after its executable artifact and verification evidence exist. Do not claim physical-host verification from CI alone. Do not commit credentials or real personal data.
