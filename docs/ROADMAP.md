# Fast-Track Delivery Roadmap

**Mode:** ASAP, single developer · **Updated:** 2026-12-06

## Gate 0 — Security and environment

- [x] Cross-platform Docker/CI foundation.
- [x] Environment-backed Flask secret and secure response defaults.
- [x] Restricted MySQL application role.
- [x] Request-scoped Flask/MySQL connection verified in CI.
- [x] Password-hashed registration/login and CSRF-protected forms (CI pending).
- [ ] Add login rate limiting and abuse controls.
- [ ] Verify real Codespaces and physical Docker runs.

## Gate 1 — Database and DBMS evidence

- [x] Eight-table schema, fictional seed data and ERD.
- [x] Ordered route stops and route integrity triggers.
- [x] 17 negative SQL integrity tests.
- [x] 17 core queries, 3 views and 2 academic roles.
- [x] Request audit triggers and composite index; EXPLAIN artifact captured.
- [x] Consolidated SQL script passes clean MySQL 8.4 rebuild.
- [ ] Confirm exact assignment handout and finalize 3NF/report requirements.

## Gate 2 — Core application

- [x] Account registration/login/session/logout/profile implemented (CI pending).
- [x] CSRF protection on POST forms.
- [ ] Pass end-to-end authentication CI and merge.
- [ ] Per-user authorization for every protected operation.
- [ ] Create, list, update and cancel trips.
- [ ] Manage ordered route stops.
- [ ] Route-aware companion search with explainable match reasons.
- [ ] Send/respond/cancel connection requests.
- [ ] Block users and prevent blocked matches.
- [ ] Integration and security tests.

## Gate 3 — Submission

- [ ] Final 3NF proof and data dictionary against handout.
- [ ] Final EXPLAIN interpretation and SQL evidence.
- [ ] PDF report, screenshots, demo flow and viva notes.
- [ ] Final repository privacy/history review and release tag.

## Scope rules

- Preserve same-origin and destination-along-route matching.
- Keep the project local-first and cross-platform.
- No OTP, external maps, payments, cloud DB or Android app in this DBMS phase.
- Do not mark a feature complete until tests and evidence pass.
