# Travel Companion

Route-aware travel companion discovery: travelers with the same starting point can find others whose destination lies along their planned route.

**Current deliverable:** Fast, solo-built DBMS mini project  
**Stack:** Python Flask + MySQL 8.0+ + HTML/CSS/JavaScript  
**Primary run mode:** GitHub Codespaces (browser-based; no local project download)  
**Portable demo mode:** Download/clone and run with Docker Compose

## Run from GitHub in your browser

1. Open this repository on GitHub and select branch feature/local-dbms-web-app.
2. Select Code → Codespaces → Create codespace.
3. Wait for the environment to build. Docker Compose starts Flask and MySQL.
4. Open forwarded port 5000, labelled Travel Companion Web App.

This uses GitHub-hosted Codespaces compute. The normal GitHub file-view page does not execute Flask or MySQL. Codespaces availability and usage limits depend on your account and plan.

## Run a downloaded copy for the instructor

Requires Docker Desktop (Windows/macOS) or Docker Engine + Compose (Linux). Extract or clone the repository, open a terminal in its folder, then run:

~~~bash
docker compose up --build
~~~

Open http://localhost:5000. Stop with Ctrl+C. The instructor does not need Python or MySQL installed separately, but Docker is required.

## Project concept

Travelers share the same starting point; final destinations do not need to be identical. A candidate destination can be an intermediate stop along another traveler's route. The academic prototype uses ordered route-stop records in MySQL and does not depend on online map/routing APIs.

## Fast delivery gates

1. ERD and 3NF database design.
2. MySQL schema, constraints and seed data.
3. Flask/MySQL integration and core product workflows.
4. Required queries, views, database roles, indexes, EXPLAIN and triggers.
5. Consolidated SQL script, PDF report, screenshots and demo/viva notes.

No fixed 12-week schedule. See docs/ROADMAP.md and docs/DBMS_REQUIREMENTS_CHECKLIST.md.

## Key documents

- docs/PRODUCT_SPEC.md — scope and features
- docs/ROADMAP.md — ASAP delivery gates
- docs/ARCHITECTURE.md — execution and technical design
- docs/LOCAL_DEVELOPMENT.md — Codespaces and downloaded-copy run instructions
- docs/DBMS_REQUIREMENTS_CHECKLIST.md — assignment acceptance checklist
- docs/DECISIONS.md — accepted product decisions
- docs/PROJECT_STATUS.md — current progress

## Working rules

- GitHub is the source of truth for source, SQL, docs and progress.
- Codespaces is the no-local-download browser option; it is cloud compute.
- Docker Compose is the portable downloaded-repository option.
- MySQL 8.0+ is the required DBMS; no external database/API is required now.
- Never commit secrets, real personal data or passwords.
- Do not mark assignment requirements complete without executable artifacts and evidence.
