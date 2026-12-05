# DBMS Assignment — Traceable Requirements Checklist

**DBMS target:** MySQL 8.0+ (project container: MySQL 8.4)  
**Source note:** Reopen and verify the exact original assignment handout before treating this inferred checklist as authoritative.  
**Submission target:** One SQL script, PDF report and live demo (verify wording against handout).

This is a provisional acceptance ledger. Checkboxes require executable artifacts and saved evidence.

## A. Database design

- [x] Initial ERD included in repository.
- [x] At least 7 meaningful tables (initial schema has 8).
- [ ] Final 3NF proof with functional dependencies and decomposition (draft is in docs/DATA_DICTIONARY.md).
- [x] Primary keys and foreign keys defined.
- [x] NOT NULL, UNIQUE, CHECK and DEFAULT constraints used.
- [ ] Final data dictionary (draft is in docs/DATA_DICTIONARY.md; rubric review pending).

## B. Implementation and sample data

- [x] Modular schema and seed SQL files created.
- [x] Deterministic fictional seed data drafted.
- [x] Initial seed counts: users 15, locations 15, trips 15, route stops 39, preferences 15, requests 15, blocks 15, activity logs 130.
- [x] Clean MySQL 8.4 schema, seed, trigger installation and integrity tests verified in CI.
- [x] Consolidated single runnable SQL submission file created; clean rebuild CI pending.

## C. Queries

- [x] Draft 17-query pack implemented; exact required count/categories still need confirmation against handout.
- [x] 4+ table joins, INNER JOIN and LEFT JOIN included in the draft pack.
- [x] Correlated, IN and EXISTS/NOT EXISTS subqueries included in the draft pack.
- [x] GROUP BY, aggregates, HAVING and ORDER BY included in the draft pack.
- [x] Query purposes documented in docs/SQL_CATALOG.md; sample output evidence pending.

## D. Views and access control

- [x] Three privacy-aware views drafted, including active profile masking; CI verification pending.
- [x] Two MySQL roles drafted; exact assignment requirement may specify users rather than roles.
- [x] GRANT and REVOKE statements drafted; CI verification pending.

## E. Indexing

- [x] Initial query-oriented and composite indexes included.
- [x] More than 3 query-oriented/composite indexes exist; new actor/date composite index added (CI pending).
- [x] EXPLAIN before/after scripts and CI artifact capture added; interpretation pending actual CI output.

## F. Triggers

- [ ] Confirm exact trigger count and requirements from handout.
- [x] Domain validation triggers using SIGNAL implemented and tested; exact rubric requirements still need confirmation.
- [x] AFTER INSERT/UPDATE audit triggers implemented and positive-tested; exact rubric requirements still need confirmation.
- [x] Seventeen negative integrity tests saved and passed; positive audit-trigger tests added (CI pending).

## G. Report and demo

- [ ] Problem statement, objectives, scope and assumptions.
- [ ] ERD, data dictionary and 3NF explanation.
- [ ] Schema, constraints and sample data summary.
- [ ] Query outputs, views, permissions, indexes and trigger evidence.
- [ ] App screenshots, limitations, future work, conclusion and references.
- [ ] Final PDF, live-demo flow and viva notes.

## Portability

- [x] Docker Compose-based same launch command documented for Windows/macOS/Linux.
- [x] GitHub Actions matrix configured for Windows/macOS/Linux Python tests.
- [x] CI results verified for Windows, macOS, Ubuntu and MySQL 8.4.
- [ ] Physical Docker runs verified on each host OS where available.

## Evidence paths

- database/init/01_schema.sql
- database/init/02_seed_data.sql
- database/init/03_integrity_triggers.sql
- database/tests/01_integrity_negative_tests.sql
- docs/ERD.md
- docs/DATA_DICTIONARY.md
- docs/PLATFORM_SUPPORT.md
- docs/PROJECT_STATUS.md
