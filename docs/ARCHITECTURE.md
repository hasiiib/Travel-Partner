# Technical Architecture — GitHub-First Development

**Status:** Active architecture  
**Updated:** 2026-12-06

## Execution modes

### Browser-first: GitHub Codespaces
GitHub stores source and documentation. Codespaces supplies a browser-based development container. Docker Compose starts a Flask web container and MySQL 8.4 database container. Port 5000 is forwarded to the browser.

This avoids installing Python/MySQL on the user's computer, but compute runs in GitHub-hosted Codespaces, not on the normal repository page or the user's physical machine.

### Instructor portable mode: Docker Compose
A downloaded ZIP/clone runs with docker compose up --build on a computer with Docker. Python and MySQL run in containers; the instructor does not separately install those runtimes. Docker itself is required.

## Component diagram

~~~text
Browser
  | port 5000
  v
Flask application (Python 3.12)
  | private Compose network; DB_HOST=db
  v
MySQL 8.4 container
  | named persistent volume
  v
travel_companion_mysql_data
~~~

## Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, vanilla JavaScript |
| Backend | Python 3.12 + Flask |
| Database | MySQL 8.4 (MySQL 8.0+ target) |
| Container orchestration | Docker Compose |
| Browser development | GitHub Codespaces |
| CI | GitHub Actions |
| Tests | Python unittest; MySQL integration tests to be added |

## Database model direction

Expected entities: users, locations, routes, route_stops, trips, travel_preferences (if justified), connection_requests, blocks, reports and activity_logs. Final table list is decided by ERD and assignment needs.

Route matching:
1. Same origin location ID.
2. Candidate destination occurs among ordered stops on the searcher's route.
3. Candidate trip is active and date/time compatible.
4. Exclude same user and blocked users.
5. Return a clear match reason and matched stop sequence.

The academic version uses stored stops rather than external road routing.

## Configuration and safety

- Use environment variables for database connection.
- Compose credentials are development-only placeholders.
- Never use MySQL root from Flask.
- Store password hashes only.
- Use parameterized SQL.
- Keep secrets out of Git.
- Create least-privilege database users for GRANT/REVOKE demonstration.

## Deferred

Mobile client, public production hosting, managed cloud database, OTP, live GPS, map tiles, external geocoding/routing, payments and push notifications.
