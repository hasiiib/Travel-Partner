# 12-Week Development Roadmap

**Current target:** Local Travel Companion web application + MySQL DBMS submission  
**Updated:** 2026-12-06  
**Status:** Week 1 foundation in progress

The 12-week sequence follows the supplied assignment duration. Dates are intentionally not hard-coded; update weekly progress in `PROJECT_STATUS.md`. Each phase has exit criteria. The project must satisfy the assignment checklist, not merely reach the final week.

## Week 1 — Scope, repository and local environment

- [x] Review the supplied DBMS assignment.
- [x] Switch current scope from mobile app to local web application.
- [x] Choose Flask + MySQL 8.0+ as the initial stack.
- [x] Establish requirement checklist and roadmap.
- [x] Create Flask starter structure and automated Python checks.
- [ ] Install local Python environment and MySQL 8.0+ on developer machine.
- [ ] Verify app startup and local MySQL connection.

**Exit:** reproducible local setup guide and running starter application.

## Week 2 — ERD and 3NF database design

- [ ] Finalize entities, attributes, keys and relationships.
- [ ] Draw ER diagram.
- [ ] Explain functional dependencies and 1NF → 2NF → 3NF.
- [ ] Finalize constraints and delete/update behavior.
- [ ] Create data dictionary.

**Exit:** reviewed ERD and schema design meeting 3NF.

## Week 3 — MySQL schema and seed data

- [ ] Implement table creation script for MySQL 8.0+.
- [ ] Add PK, FK, NOT NULL, UNIQUE, CHECK and DEFAULT constraints where appropriate.
- [ ] Insert realistic deterministic sample data (15+ rows in each main table).
- [ ] Generate 120+ rows in the largest transaction/log table.
- [ ] Test clean database creation and referential integrity.

**Exit:** complete schema + seed script runs from a clean database.

## Week 4 — Flask integration and master data

- [ ] Add local configuration and MySQL connection layer.
- [ ] Add parameterized query helpers and error handling.
- [ ] Build navigation and dashboard.
- [ ] Implement profile and location reference-data screens.

**Exit:** Flask can read/write the local MySQL database safely.

## Week 5 — Trip management

- [ ] Implement trip create/list/detail/edit/cancel.
- [ ] Validate origin, route, destination, date/time and owner.
- [ ] Add route and ordered-stop management/read screens.

**Exit:** complete trip lifecycle works with database constraints.

## Week 6 — Route-aware companion matching

- [ ] Implement same-origin matching.
- [ ] Check candidate destination against ordered route stops.
- [ ] Apply active status, date/time, same-user and block filters.
- [ ] Show an explainable match reason.
- [ ] Test positive and negative edge cases.

**Exit:** matching behavior is correct and demonstrable without online maps.

## Week 7 — Requests and safety records

- [ ] Implement connection request send/accept/decline/cancel.
- [ ] Implement block and report actions.
- [ ] Add basic admin report review.
- [ ] Validate ownership and state transitions.

**Exit:** end-to-end companion request flow works.

## Week 8 — Required SQL query set

- [ ] Prepare at least 12 documented queries.
- [ ] Include 3 four-or-more-table joins (INNER and LEFT).
- [ ] Include 3 subqueries (correlated and IN/EXISTS).
- [ ] Include 3 GROUP BY aggregate queries, at least 2 with HAVING.
- [ ] Use ORDER BY meaningfully in at least 3 queries.
- [ ] Capture outputs and explain each query.

**Exit:** query checklist fully evidenced.

## Week 9 — Views and access control

- [ ] Create at least 3 views.
- [ ] Include a view that hides sensitive columns or rows.
- [ ] Create at least 2 MySQL users/roles.
- [ ] Demonstrate GRANT and REVOKE.
- [ ] Verify privileges using the intended accounts.

**Exit:** views and access-control evidence complete.

## Week 10 — Indexes and triggers

- [ ] Add at least 3 justified indexes including a composite index.
- [ ] Capture EXPLAIN before and after indexes.
- [ ] Implement at least 4 triggers.
- [ ] Include BEFORE trigger with SIGNAL and AFTER audit/synchronization trigger.
- [ ] Test valid and invalid operations.

**Exit:** indexing and trigger checklist fully evidenced.

## Week 11 — Testing and report

- [ ] Run complete SQL script on a clean MySQL instance.
- [ ] Run application and DB integration tests.
- [ ] Verify all assignment thresholds.
- [ ] Prepare ERD, data dictionary, screenshots and query outputs.
- [ ] Write PDF report and review for completeness.

**Exit:** report draft and test evidence complete.

## Week 12 — Demo and final submission

- [ ] Freeze schema and final SQL script.
- [ ] Finalize PDF report.
- [ ] Prepare a 10-minute demo.
- [ ] Prepare viva answers for normalization, joins, subqueries, views, privileges, indexes, EXPLAIN and triggers.
- [ ] Rehearse on the presentation computer/environment.
- [ ] Tag the final submission commit.

**Exit:** one SQL script, PDF report and 10-minute demo/viva package ready.

## Definition of done

A task is complete only when implementation exists, relevant tests pass, documentation is updated, and evidence is stored in the repository. Keep this roadmap, the DBMS checklist and `PROJECT_STATUS.md` synchronized.
