# Security Baseline and Implementation Status

## Implemented

- Flask secret key is environment-backed with a random local fallback.
- Session cookies are HttpOnly and SameSite=Lax; Secure can be enabled with SESSION_COOKIE_SECURE=1 behind HTTPS.
- Flask-Login manages authenticated sessions; login/register clear the prior session before establishing a new identity.
- Passwords are stored using Werkzeug scrypt hashes, never plaintext.
- Registration validates name, email and password length; duplicate email is protected by the database UNIQUE constraint.
- Login uses a generic invalid-credentials message and rejects inactive accounts.
- Login POSTs are limited to 5 attempts per minute per remote IP; registration POSTs are limited to 3 attempts per hour per remote IP.
- Flask-Limiter returns HTTP 429 with a user-friendly response when a limit is exceeded. GET form views are not counted against these POST limits.
- Flask-WTF CSRF protection covers POST forms, including sign-out, trip cancellation, connection requests and block/unblock actions.
- SQL statements use parameter placeholders for user-supplied values.
- Flask connects as travel_app with the least-privilege travel_app_role; it does not use MySQL root.
- Trip creation/edit/cancellation, request creation/responses, block/unblock and seat reservation enforce authenticated ownership/requester checks. Trip edits lock the trip row and are disabled after an accepted request.
- Connection request creation and acceptance use transactions and lock the trip row to prevent oversubscribing seats under concurrent accepts.
- Requests are rejected when either participant has blocked the other; matching applies the same bidirectional block rule.
- Users can view and remove blocks they created; self-blocking and blocking inactive/nonexistent accounts are rejected.
- Error responses do not expose raw database exception details.
- Baseline response headers and request-size limit are enabled.

## Remaining security work

- The default rate-limit backend is memory:// and is suitable only for this single-process local demo. It resets when the process restarts and is not shared across workers. Configure a shared Redis-compatible storage before multi-worker/public deployment.
- Preferences are private to the authenticated user; review all authorization boundaries and any future administrative actions.
- Add/maintain integration tests for blocked users, invalid transitions and concurrent seat reservation.
- Set SESSION_COOKIE_SECURE=1 for HTTPS deployments; local HTTP development keeps it disabled.
- Review dependency advisories and perform a final security review before any public deployment.

## Scope limitations

No OTP/phone verification, public hosting or external identity provider is included in this local DBMS phase. This is not a production security certification.
