# Decision Log

This file preserves important project decisions and their reasons. New decisions must be appended; do not silently rewrite accepted decisions.

## Accepted decisions

### D-001 — Route-aware destination matching
- **Date:** 2026-11-27
- **Status:** Accepted
- **Decision:** The starting point is the same for the initial matching concept. The destination does not need to be identical; a destination that lies along the route can qualify.
- **Reason:** Matching should reflect overlapping journeys rather than identical endpoints.
- **Implication:** Route geometry/ordered route progression is needed; destination equality alone is insufficient.

### D-002 — No phone OTP in the initial MVP
- **Date:** 2026-11-27
- **Status:** Accepted for MVP
- **Decision:** Do not implement phone verification or SMS OTP initially.
- **Reason:** Avoid early SMS expense and setup complexity.
- **Revisit:** Only if trust, abuse or safety evidence justifies it.

### D-003 — No custom domain for initial app launch
- **Date:** 2026-11-27
- **Status:** Accepted for initial app release
- **Decision:** A custom domain is not required merely to publish a mobile app.
- **Caveat:** A public privacy/support URL may be needed in a later public release.

### D-004 — Google Play developer payment excluded from operating-cost estimate
- **Date:** 2026-11-27
- **Status:** Accepted for budgeting scope
- **Decision:** Keep Play developer registration/payment outside the initial operating-cost estimate.
- **Caveat:** This does not mean store publishing has no registration requirements or fees.

### D-005 — Prefer low-cost/free-tier infrastructure, verify limits
- **Date:** 2026-11-27
- **Status:** Accepted as future guiding principle
- **Decision:** Evaluate free tiers and open alternatives before paid providers.
- **Caveat:** Not relevant to the current local-only implementation; no cloud provider is required now.

### D-006 — Local web application is the current deliverable
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Build a web application locally for the university DBMS mini project; do not build the Android app now.
- **Reason:** The immediate deliverable is a MySQL-backed DBMS project and local demonstration.
- **Implication:** Mobile app work is deferred; current roadmap follows the 12-week assignment.

### D-007 — Flask and MySQL 8.0+ for the local stack
- **Date:** 2026-12-06
- **Status:** Accepted as initial stack
- **Decision:** Use Python Flask, HTML/CSS/vanilla JavaScript and MySQL 8.0+.
- **Reason:** Lightweight local setup and direct alignment with the required DBMS.
- **Revisit:** If local environment compatibility or group constraints require a change.

### D-008 — No external services in the current phase
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** No cloud database, hosted backend, OTP, online map, geocoding/routing API or public deployment is required for the current deliverable.
- **Reason:** Keep the project locally runnable and focused on DBMS requirements.
- **Implication:** Route matching uses locally stored route-stop data.

### D-009 — Deterministic route-stop matching for academic prototype
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Represent routes as ordered locations in MySQL and match a candidate destination when it appears along the searching trip's route after the shared origin.
- **Reason:** Makes the original route-overlap idea testable without an external routing provider.
- **Limitation:** This is not live road-route computation; real routing is deferred.

## Open decisions

| ID | Topic | Decision needed | Target |
|---|---|---|---|
| O-001 | Matching time tolerance | Same date only or configurable time window | Week 2 |
| O-002 | Trip capacity | Whether available seats are required | Week 2 |
| O-003 | User roles | Final traveler/admin permission matrix | Week 2 |
| O-004 | Messaging | Include basic conversation/messages or stop at accepted requests | Week 2 |
| O-005 | Group workflow | Confirm all 3 group members and division of work | Week 1 |
| O-006 | Local environment | Confirm Windows/macOS/Linux and MySQL installation method | Week 1 |

## Change process

For each significant decision, add an ID, date, status, decision, reason, consequences and revisit trigger. Mark superseded decisions explicitly rather than deleting history.


### D-010 — ASAP delivery instead of a fixed 12-week schedule
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Use dependency-based delivery gates and prioritize the fastest complete, tested DBMS submission. The 12-week plan is no longer the execution schedule.
- **Reason:** The project is being completed by one student with implementation support from the assistant.
- **Implication:** Keep all assignment requirements; reduce optional polish and avoid artificial week boundaries.

### D-011 — GitHub Codespaces for browser-based execution
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Provide a Codespaces dev-container configuration with Flask and MySQL Compose services so the app can be run from the repository without installing the project stack locally.
- **Reason:** The user wants to work from GitHub in a browser without downloading the repository.
- **Caveat:** Codespaces uses GitHub-hosted compute; the normal GitHub repository page does not execute a Flask backend. Availability and billing depend on the user's GitHub account/plan.

### D-012 — Docker Compose for instructor handoff
- **Date:** 2026-12-06
- **Status:** Accepted
- **Decision:** Include Dockerfile and Compose configuration so a downloaded repository can start Flask and MySQL together with one command.
- **Reason:** The instructor should not need separate Python or MySQL installation.
- **Caveat:** Docker Desktop or Docker Engine + Compose is still required on the presentation computer.
