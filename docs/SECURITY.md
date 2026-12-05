# Security and Privacy Baseline

**Status:** Initial development safeguards; not a production security certification.

## Configuration and secrets

- Flask reads `FLASK_SECRET_KEY` from the environment.
- If no key is supplied, local development gets a temporary random key. Sessions will not survive an app restart in that mode.
- Set a long, random, private `FLASK_SECRET_KEY` in a local `.env` file for repeatable local sessions. Never commit it.
- `.env` and environment-specific files are ignored by Git and excluded from the Docker build context. `.env.example` contains placeholders only.
- Compose fallback database passwords are for isolated local development only. Do not reuse them on a network-accessible or production system.
- Do not store real user data, personal contact details, passwords or usable credentials in seed files or screenshots.

## Flask defaults

- Debug mode is disabled in Docker Compose by default.
- Session cookies are HTTP-only and use SameSite=Lax.
- Secure cookies can be enabled with `SESSION_COOKIE_SECURE=1` when serving over HTTPS.
- Responses include baseline content-type, clickjacking, referrer and Content Security Policy headers.
- Request bodies are capped at 1 MiB by Flask configuration.

## Database rules for upcoming backend work

- The web application uses the restricted `travel_app` account with the `travel_app_role`; direct database-wide bootstrap grants are revoked. Never use MySQL root from Flask.
- The app role can read password hashes for authentication but the backend must never expose them in responses or logs.
- Use parameterized SQL for all user-controlled values.
- Hash passwords with a purpose-built password hashing algorithm; never encrypt or store plaintext passwords.
- Enforce ownership checks and authorization in server-side code, not only in the UI.
- Add CSRF protection before introducing state-changing browser forms.
- Avoid returning stack traces, SQL errors or secrets to users.
- Keep audit logs free of passwords, tokens and unnecessary personal data.

## Git history privacy finding

The existing repository history contains a personal commit-author email address. New commits should use the account's GitHub-provided noreply address. Removing an address from existing commits requires rewriting Git history and force-updating the repository; that operation can disrupt existing clones and references. It has not been performed as part of this baseline change.

## Verification limits

These controls are an initial baseline. Authentication, authorization, CSRF, database permissions, dependency auditing and deployment hardening remain future gates. Passing unit tests does not prove the application is fully secure.
