# Development Guidelines

These rules apply to all future changes to Travel Companion.

## Product invariants

- Every matched trip must have the same canonical starting location.
- A candidate destination may be an intermediate stop on the other traveler's ordered, directed road route.
- Route direction, geometry and progress matter. Straight-line distance alone must never establish a match.
- Preserve departure-window, seat, active-account, self-match and bidirectional block checks.
- Explain the proposed join and leave points to users.
- Dhaka-only location validation must happen on the server. The current v1 envelope is not an authoritative DNCC/DSCC polygon.

## Security and privacy

- Never commit API keys, passwords, session secrets, real personal data or `.env`.
- Keep hosted provider keys on the backend; never expose them to browser JavaScript.
- Require authentication and CSRF protection for state-changing user endpoints.
- Keep saved places and private profile data owner-scoped.
- Validate all coordinates and user input on the server.

## Database changes

- Prefer additive, repeatable, idempotent migrations.
- Preserve existing user data and database volumes.
- Never recommend `docker compose down -v` as a routine update or troubleshooting step.
- Update the consolidated SQL submission package when schema changes affect it.
- Test migrations against a clean MySQL 8.4 database and an existing database; apply migrations twice to verify idempotence.

## External API usage

- Minimize provider calls: debounce interactive search, reuse canonical locations, and cache successful identical lookups/routes where provider terms permit.
- Keep per-user rate limits, bounded network timeouts and finite retry behavior.
- Never retry indefinitely or silently switch a user's location query to another provider.
- Track provider attribution, quota, cache/retention terms and current free-tier limits before public launch.
- Do not treat public OSM demo services as unlimited production infrastructure.
- Prefer local/offline Dhaka data when a validated local deployment is available.

## Quality gates

- Add regression tests for bug fixes and new behavior.
- Run Python tests, JavaScript syntax checks and MySQL integration/migration checks.
- Do not merge while required CI checks are failing, cancelled or still running.
- Update the relevant product/technical documentation when behavior changes.
- Do not claim a feature is complete until its implementation and required acceptance tests are verified.
