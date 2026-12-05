# DBMS Assignment — Traceable Requirements Checklist

**Source:** `DBMS Mini Project Assignments.docx` supplied for this project  
**DBMS:** MySQL 8.0 or later  
**Submission:** One SQL script, PDF report, 10-minute demo with viva  
**Group size:** 3 students  
**Duration:** 12 weeks

This checklist is the acceptance ledger. A checkbox may be marked complete only after the relevant SQL has been run on MySQL 8.0+ and the evidence is saved in the repository.

## A. Database design — 5 marks

- [ ] ER diagram included in report and repository.
- [ ] At least 7 tables.
- [ ] Tables normalized to 3NF; explain functional dependencies and decomposition.
- [ ] Primary keys defined.
- [ ] Foreign keys defined with justified referential actions.
- [ ] NOT NULL constraints used where appropriate.
- [ ] UNIQUE constraints used where appropriate.
- [ ] CHECK constraints used where appropriate.
- [ ] DEFAULT constraints used where appropriate.
- [ ] Data dictionary included.

## B. Implementation and sample data — 2 marks

- [ ] One complete, ordered SQL script builds the database from a clean state. Development may use modular SQL files, but the final submission must also include one consolidated, runnable `.sql` file.
- [ ] Realistic sample data in every main table: minimum 15 rows per main table.
- [ ] Largest transaction or log table contains at least 120 rows.
- [ ] Seed data is deterministic and does not contain real personal data.
- [ ] Script tested on MySQL 8.0+.

## C. Queries — 6 marks

At least 12 queries total.

- [ ] At least 3 queries join 4 or more tables.
- [ ] INNER JOIN demonstrated.
- [ ] At least one LEFT JOIN demonstrated.
- [ ] At least 3 subqueries.
- [ ] At least one correlated subquery.
- [ ] At least one subquery using IN or EXISTS.
- [ ] At least 3 GROUP BY queries with aggregate functions.
- [ ] At least 2 aggregate queries use HAVING.
- [ ] ORDER BY used meaningfully in at least 3 queries.
- [ ] Query purpose and expected output documented.

## D. Views and access control — 4 marks

- [ ] At least 3 views.
- [ ] At least one view hides sensitive columns or rows.
- [ ] At least 2 MySQL users or roles.
- [ ] GRANT demonstrated for required permissions.
- [ ] REVOKE demonstrated and verified.
- [ ] Evidence shows what each account can and cannot access.

## E. Indexing — 4 marks

- [ ] At least 3 indexes.
- [ ] At least one composite index.
- [ ] Indexes justified by real application/query patterns.
- [ ] EXPLAIN output captured before index creation.
- [ ] EXPLAIN output captured after index creation.
- [ ] Before/after comparison documented; do not claim improvement if optimizer output does not show it.

## F. Triggers — 4 marks

- [ ] At least 4 triggers.
- [ ] At least one BEFORE trigger rejects invalid data using SIGNAL.
- [ ] At least one AFTER trigger logs an event or synchronizes another table.
- [ ] Trigger purpose, timing and test case documented.
- [ ] Positive and negative trigger tests captured.

## G. Report — 10 marks

- [ ] Problem statement and objectives.
- [ ] Scope and assumptions.
- [ ] ER diagram and data dictionary.
- [ ] 3NF explanation.
- [ ] Table creation and constraints.
- [ ] Sample data summary.
- [ ] Required SQL queries with outputs.
- [ ] Views and GRANT/REVOKE evidence.
- [ ] Index rationale and EXPLAIN comparison.
- [ ] Trigger definitions and test evidence.
- [ ] Application screenshots and user flow.
- [ ] Limitations and future work.
- [ ] Conclusion and references.

## Submission and demo

- [ ] One runnable `.sql` script.
- [ ] PDF report.
- [ ] 10-minute demo flow rehearsed.
- [ ] Viva preparation notes and explanation of design choices.
- [ ] All group members understand the schema, queries, triggers, views and indexes.

## Marking scheme (35 marks)

| Area | Marks |
|---|---:|
| Database design: ERD, 3NF, keys and constraints | 5 |
| Implementation and sample data | 2 |
| Queries | 6 |
| Views and access control | 4 |
| Indexing with EXPLAIN | 4 |
| Triggers | 4 |
| Report | 10 |
| **Total** | **35** |

## Evidence locations (planned)

- `database/01_schema.sql`
- `database/02_seed_data.sql`
- `database/03_views_roles_triggers.sql`
- `database/04_required_queries.sql`
- `database/05_explain_evidence.md`
- `docs/ERD.md`
- `docs/report/`
