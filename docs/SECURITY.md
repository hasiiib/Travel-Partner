# Security Baseline and Implementation Status

## Implemented

- Flask secret key is environment-backed with a random local fallback.
- Session cookies are HttpOnly and SameSite=Lax; Secure can be enabled with SESSION_COOKIE_SECURE=1 behind HTTPS.
- Flask-Login manages authenticated sessions; login/register clear the prior session before establishing a new identity.
- Passwords are stored using Werkzeug scrypt hashes, never plaintext.
- Registration validates name, email and password length; duplicate email is protected by the database UNIQUE constraint.
- Login uses a generic invalid-credentials message and rejects inactive accounts.
- Flask-WTF CSRF protection covers POST forms, including sign-out.
- SQL statements use parameter placeholders for user-supplied values.
- Flask connects as travel_app with the least-privilege travel_app_role; it does not use MySQL root.
- Error responses do not expose raw database exception details.
- Baseline response headers and request-size limit are enabled.

## Remaining security work

- Add login/register rate limiting and account-abuse controls.
- Implement per-user authorization for trips, route stops, preferences, connection requests and blocks.
- Add security tests for ownership boundaries and state transitions.
- Set SESSION_COOKIE_SECURE=1 for HTTPS deployments; local HTTP development keeps it disabled.
- Review dependency advisories and perform a final security review before public deployment.

## Scope limitations

No OTP/phone verification, public hosting or external identity provider is included in this local DBMS phase. This is not a production security certification.
