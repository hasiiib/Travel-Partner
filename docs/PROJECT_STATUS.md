# Project Status

**Last updated:** 2026-12-06  
**Mode:** ASAP delivery, single developer  
**Current gate:** Performance evidence and DBMS submission package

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
- [x] Draft 17-query pack, 3 privacy-aware views and 2 least-privilege roles merged; CI verified.

## Current database engineering work

- [x] Add AFTER INSERT/UPDATE audit triggers for connection requests.
- [x] Add positive tests for audit-trigger behavior.
- [x] Add composite activity-log index for actor/date lookups.
- [x] Capture EXPLAIN before/after index creation and upload CI evidence.
- [ ] Verify audit/index changes in CI and merge.

## Not yet verified or implemented

- [ ] Exact original DBMS assignment handout review; current checklist remains provisional.
- [ ] Rewrite existing commit history to remove personal author metadata (requires explicit approval because it rewrites repository history).
- [ ] Create/open a real Codespace and confirm automatic port forwarding.
- [ ] Run Docker Compose manually on physical Windows, macOS and Linux hosts.
- [ ] Flask-MySQL connection and application workflows.
- [ ] Authentication, password hashing, CSRF and authorization.
- [ ] Final 3NF report, final SQL package, EXPLAIN interpretation and PDF/demo/viva evidence.

## Implementation status

| Component | Status |
|---|---|
| Flask starter UI | Implemented |
| Cross-platform Python CI | Passed |
| MySQL schema, seed and integrity triggers | Passed MySQL 8.4 CI |
| Security/privacy baseline | Merged; all CI jobs passed |
| 17 core SQL queries | Merged; clean MySQL CI execution passed |
| 3 views and 2 roles | Merged; masking and grants verified in CI |
| Audit triggers and performance index | Implemented on feature branch; CI pending |
| ERD / data dictionary | Drafted; assignment rubric review pending |
| Codespaces / Docker Compose | Configured; runtime not physically verified |
| Flask-MySQL integration | Pending |
| Trips / matching / requests UI | Pending |
| Final SQL/report/demo/viva | Pending |

## Next actions

1. Pass CI for audit triggers and index evidence; merge.
2. Confirm the original assignment rubric and close any remaining required items.
3. Build the consolidated SQL submission and final report/evidence.
4. Integrate Flask with MySQL and implement secure application workflows.

## Progress policy

A requirement is complete only after its executable artifact and verification evidence exist. Do not claim physical-host verification from CI alone. Do not commit credentials or real personal data.
