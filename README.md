# Travel Companion

> A route-aware travel companion web application: travelers with the same starting point can discover others whose destination lies along their planned route.

**Current project mode:** Local web application for a university DBMS mini project  
**Repository:** `hasiiib/Travel-Partner`  
**Current stack:** Python Flask + MySQL 8.0+ + HTML/CSS/JavaScript  
**Deployment:** Localhost only — no cloud services or external database

## Project direction

The long-term Travel Companion idea is preserved, but the immediate deliverable is a local web application backed by a properly designed MySQL database. The application will demonstrate the original route-overlap concept using locally stored routes and stops, without depending on Google Maps, online routing APIs, Supabase, Firebase, OTP, or a hosted database.

**Core matching concept:** travelers share the same starting point. A potential companion does not need the same final destination; their destination may be a stop along the other traveler's route. The initial academic implementation will use explicit route-stop records stored in MySQL. Real-world map routing can be added in a later phase.

## Current scope

### Build now
- Local Flask web application.
- MySQL 8.0+ relational database.
- User/profile and trip management.
- Route and stop management using local sample data.
- Route-aware companion discovery and explainable match results.
- Connection requests and basic safety/reporting records.
- DBMS assignment evidence: 3NF, constraints, realistic seed data, SQL queries, views, GRANT/REVOKE, indexes with EXPLAIN, triggers, report and demo.

### Defer until a later phase
- Android / Play Store application.
- Cloud database or backend hosting.
- Supabase, Firebase, Appwrite or other hosted services.
- OTP / SMS phone verification.
- Live GPS, online map tiles, external geocoding/routing APIs.
- Public deployment, custom domain, payments and push notifications.

## Assignment constraints

The attached UIU DBMS assignment specifies MySQL 8.0+, a 12-week duration, a group of 3, one SQL script, a PDF report and a 10-minute demo/viva. It requires at least 7 tables in 3NF, appropriate keys/constraints, 15+ rows in each main table, 120+ rows in the largest transaction/log table, 12+ queries, 3 views, 2 database users/roles with GRANT and REVOKE, 3 indexes including a composite index with EXPLAIN evidence, and 4 triggers including BEFORE/SIGNAL and AFTER logging/synchronization.

See [DBMS Requirements Checklist](docs/DBMS_REQUIREMENTS_CHECKLIST.md) for the traceable checklist.

## Start here

1. [Project scope](docs/PRODUCT_SPEC.md)
2. [12-week roadmap](docs/ROADMAP.md)
3. [Local architecture](docs/ARCHITECTURE.md)
4. [Local setup guide](docs/LOCAL_DEVELOPMENT.md)
5. [DBMS requirements checklist](docs/DBMS_REQUIREMENTS_CHECKLIST.md)
6. [Decision log](docs/DECISIONS.md)
7. [Current status](docs/PROJECT_STATUS.md)

## Repository layout

```
Travel-Partner/
├── app/
│   ├── __init__.py
│   ├── templates/
│   └── static/
├── database/                 # MySQL schema, seed data, queries, evidence
├── docs/                     # scope, roadmap, ERD, report and DBMS checklist
├── tests/
├── .github/workflows/        # automated checks
├── requirements.txt
└── run.py
```

## Working rules

- MySQL is the source of truth for application data.
- Build and test locally before considering any cloud migration.
- Never commit passwords, API keys, private credentials, or real personal data.
- Do not mark a DBMS requirement complete until SQL and evidence have been tested on MySQL 8.0+.
- Update `docs/PROJECT_STATUS.md` and `docs/ROADMAP.md` with every meaningful milestone.
- Record scope or technology changes in `docs/DECISIONS.md`.
- Keep future mobile/cloud ideas documented as deferred, not mixed into the current milestone.

## Current status

Repository transition to the local DBMS web-app direction has started. The initial Flask scaffold and automated Python checks are being established. Database schema, seed data, full features and DBMS evidence are subsequent implementation milestones.
