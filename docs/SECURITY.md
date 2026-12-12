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
- Saved-place create, rename and delete operations are limited to 12 attempts per minute per client/IP; database failures roll back and return a generic service-unavailable response.
- Error responses do not expose raw database exception details.
- Baseline response headers and request-size limit are enabled.

## Mapping-provider secret handling

- Geoapify credentials are read only from environment variables (`GEOAPIFY_API_KEY`) and passed into Flask configuration; they are not stored in source files, SQL, templates or public health responses.
- The checked-in `.env.example` contains an empty placeholder only. Local `.env` is ignored by Git and excluded from the Docker build context.
- Docker Compose explicitly passes mapping configuration into the web container. The mapping provider is selected with `MAP_PROVIDER` (`geoapify` or `local`); unsupported values fail application configuration rather than silently switching providers.
- Keep the server-side geocoding/routing key secret. If a browser-visible tile key is later required, create a separate restricted key and expose only that restricted key. Do not reuse a server key in browser JavaScript.
- Any key pasted into chat, committed, or exposed in a URL should be considered compromised and rotated in the Geoapify dashboard. Do not put keys in query-string examples, logs, screenshots or issue reports.
- Geoapify geocoding, reverse geocoding and routing are called only by authenticated backend endpoints. Browser code never receives the server API key.
- Address and map-point save endpoints require CSRF, are rate-limited, accept Bangladesh coordinates only and store only place labels/coordinates/provider IDs needed for planned trips.
- Do not send account names, email addresses, phone numbers or chat content to mapping providers. Only the address query or selected coordinates are transmitted.
- The offline Compose override binds the app, database and tile-server host ports to loopback; Nominatim and OSRM are private Compose-network services. Do not change these bindings to public interfaces without a separate deployment/security review.

## Remaining security work

- The Flask code fallback is memory:// when run directly without environment configuration. Docker Compose now starts a private Redis service and defaults the web container to redis://redis:6379/0 so limits are shared across app workers in that Compose deployment. Public deployments must configure an authenticated, TLS-protected Redis-compatible service through deployment secrets; the bundled unauthenticated Redis service is intended only for the private local Compose network.
- Preferences are private to the authenticated user; review all authorization boundaries and any future administrative actions.
- Add/maintain integration tests for blocked users, invalid transitions and concurrent seat reservation.
- Set SESSION_COOKIE_SECURE=1 for HTTPS deployments; local HTTP development keeps it disabled.
- Review dependency advisories and perform a final security review before any public deployment.

## Scope limitations

No OTP/phone verification, public hosting or external identity provider is included in this local DBMS phase. This is not a production security certification.


## Private profile and upload handling
Expanded profile fields are stored in the one-to-one `user_profiles` table and are fetched only for the signed-in account. Phone, present/permanent address, student ID, blood group and emergency contact are private; public trip cards and public profile views must not select or expose them. Phone numbers are normalized but are not verified; OTP remains disabled. Profile photos are signature-checked as JPG/PNG/WEBP, limited to 2 MB, assigned random filenames and stored under the Flask instance's private upload directory rather than the static web root. The photo endpoint requires authentication and serves only the current user's own image. Keep the instance directory excluded from source control and backups access-controlled.

## Trip cancellation and replacement safeguards
- Replacement decisions are authorized only for the passenger identified by the offer row; every decision is CSRF-protected and transactionally serialized on the shared trip.
- Only accepted passengers are offered replacement decisions. Pending connection requests are cancelled when the owner cancels.
- A volunteer must own the retained source route, have an active account/listing, have no pending or accepted bookings on that source trip, and have enough spare capacity for all other opt-in passengers plus at least one Browse seat.
- Every opted-in passenger destination must project onto the selected owner's directed road route within the configured corridor, with the same canonical origin and vehicle mode. Pairwise blocks disqualify the candidate.
- If no volunteer satisfies all constraints, accepted requests are closed and the trip remains cancelled. No passenger is silently removed to make a route fit.
- Notification delivery is currently in-app only; no external email/push provider is configured.


## Controlled route endpoint replacement
The route-integrity triggers continue to reject ordinary endpoint changes and individual endpoint-stop deletion. The replacement-owner transaction temporarily sets a connection-scoped MySQL flag only while deleting the old route stops, updating trip endpoints, and inserting the selected owner's validated ordered stops; it resets the flag before commit. The application connection is closed on request teardown. No user form value controls this flag.
