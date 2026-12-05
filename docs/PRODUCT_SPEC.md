# Product Specification — Local DBMS Web Application

**Status:** Active scope baseline  
**Updated:** 2026-12-06

## 1. Product summary

Travel Companion is a route-aware travel companion discovery system. For the current university DBMS mini project, it will be implemented as a local web application using Flask and MySQL 8.0+. It will run on the developer's computer and will not require a cloud database or external APIs.

## 2. Problem and core concept

A traveler may want company for all or part of a journey. Destination-only matching misses travelers whose journeys overlap.

**Accepted core rule:** the travelers share the same starting point. Their final destinations do not have to be identical. A candidate's destination can be an intermediate stop along the searching traveler's route.

For the academic prototype, route paths are represented by ordered route-stop records in MySQL. This makes matching deterministic, demonstrable and independent of online map services.

## 3. Users and roles

- **Traveler:** manages a profile, creates trips, discovers compatible trips and sends/responds to connection requests.
- **Administrator:** reviews reports and manages basic reference data / moderation status.
- **Database roles:** separate least-privilege application/read access and administrator/maintenance access, demonstrated through MySQL GRANT and REVOKE.

The web app's own roles and MySQL database accounts are separate concepts and must not be confused.

## 4. Core user journeys

1. Open the local web application.
2. Register or sign in using the locally implemented authentication flow.
3. View and update a basic profile and private travel preferences.
4. Create a trip by selecting a stored origin, destination, travel date/time and route.
5. Browse available trips.
6. Search for compatible trips using the same-origin and destination-on-route rule.
7. See why each result matched, including the shared origin and matched route stop.
8. Send, accept, decline or cancel a connection request.
9. View personal trips and request status.
10. Block or unblock a traveler. User reports and administrator review remain deferred until the original assignment handout and admin provisioning policy are verified.

## 5. Current feature scope

### Required for the local project
- Local registration/sign-in and session handling.
- User profile and travel preference management.
- Location reference data.
- Routes with ordered stops.
- Trip create, list, detail and cancel. Owners may edit departure, available seats and notes only while no companion has been accepted; route endpoints and ordered stops are fixed after creation.
- Route-aware matching using stored route-stop records.
- Match explanation.
- Connection request workflow.
- Block/unblock controls and bidirectional exclusion from matching and connection acceptance.
- User reports and administrator moderation are deferred pending assignment-handout verification and a defined admin provisioning policy.
- Admin report list/status update.
- Input validation, error messages and empty states.
- Responsive, understandable interface suitable for a live class demo.

### Academic DBMS deliverables
- At least 7 normalized tables (target: 10+ meaningful tables).
- Primary/foreign keys and applicable NOT NULL, UNIQUE, CHECK and DEFAULT constraints.
- Realistic sample data: at least 15 rows in each main table and at least 120 rows in the largest transaction/log table.
- At least 12 SQL queries meeting the exact join, subquery, aggregate, HAVING and ORDER BY breakdown.
- At least 3 views, including one that hides sensitive columns or rows.
- At least 2 MySQL users/roles with GRANT and REVOKE demonstrated.
- At least 3 indexes, including a composite index, with EXPLAIN evidence before and after.
- At least 4 triggers, including BEFORE validation with SIGNAL and AFTER logging/synchronization.
- ER diagram, 3NF explanation, one runnable SQL script, PDF report, and 10-minute demo/viva.

Travel-style, luggage-size and preferred-contact fields are stored as private profile preferences. They are not currently used to rank or filter matches; any such matching policy needs a separate product decision.\n\n## 6. Out of scope for this phase

- Android/mobile application and Play Store release.
- Cloud hosting or external/managed database.
- Supabase, Firebase, Appwrite or hosted backend.
- Phone OTP/SMS verification.
- Google Maps, live GPS, external geocoding or routing APIs.
- Real-time chat, push notifications, payment, subscriptions or ads.
- Public deployment, custom domain and production-scale operations.

These remain possible future product phases and are not required to complete the current local DBMS project.

## 7. Matching rules for the academic prototype

1. The searching trip and candidate trip must have the same origin location record.
2. The candidate destination must appear as a stop on the searching trip's ordered route, after the origin and before or at the final destination.
3. The candidate trip must be active and have a compatible travel date/time according to the finalized rule.
4. The system must exclude the same user, blocked users and trips that are not available.
5. Results must include a human-readable match reason.
6. The rule must be implemented and tested in SQL/application logic, not merely described in the report.

**Important limitation:** this local version matches against explicitly stored stops. It does not calculate real road routes or infer whether an arbitrary coordinate lies on a road. That is intentionally deferred until an external routing service is approved.

## 8. Privacy and safety baseline

- Store only sample/demo data; do not use real people's private travel details.
- Hash passwords; never store plaintext passwords.
- Do not expose password hashes in pages or views.
- Validate ownership before modifying trips or requests.
- Provide block records and owner-controlled unblock. Report records and administrator review are not implemented in the current verified scope.
- Use parameterized SQL queries.
- Keep database credentials in local environment configuration, not Git.
- The academic prototype is not a public safety-vetted service.

## 9. Acceptance criteria

The local project is considered academically complete only when:
- The app starts locally and connects to MySQL 8.0+.
- Core user/trip/matching/request flows work using seeded data.
- The route-overlap rule returns correct positive and negative cases.
- The complete SQL script runs on a clean MySQL database.
- All numeric DBMS assignment thresholds are met and evidenced.
- ERD and normalization explanation are included.
- PDF report and 10-minute demo/viva plan are ready.
- Automated tests and a manual acceptance checklist pass.

## 10. Future product direction

After the DBMS submission, the project may evolve into a deployed web app and later an Android app. Cloud database, OTP, map display, geocoding, routing and production security decisions must be revisited separately; none are dependencies for the current local milestone.
