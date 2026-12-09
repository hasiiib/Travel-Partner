# Product Specification — Local DBMS Web Application

**Status:** Active scope baseline  
**Updated:** 2026-12-06

## 1. Product summary

Travel Companion is a route-aware travel companion discovery system. For the current university DBMS mini project, it is a local-first web application using Flask and MySQL 8.0+. The first mapping geography is Dhaka, Bangladesh. The design should remain portable to a later hosted product.

## 2. Problem and core concept

A traveler may want company for all or part of a journey. Destination-only matching misses travelers whose journeys overlap.

**Accepted core rule:** travelers share the same starting point. Their final destinations do not have to be identical. A traveler's destination may be an intermediate point along another traveler's actual road route.

Example:
- Traveler A: Natun Bazar → Badda.
- Traveler B: Natun Bazar → Rampura.
- If B's selected road route passes through or sufficiently close to A's Badda destination, A and B can match. A leaves at Badda while B continues to Rampura.
- If B's selected road route bypasses Badda, the pair must not match just because the places are geographically close.

The rule is symmetric: check whether A's destination lies along B's route and whether B's destination lies along A's route. A match identifies the traveler who can join and the point where that traveler can leave.

## 3. Users and roles

- **Traveler:** manages a profile, creates trips, discovers compatible trips and sends/responds to connection requests.
- **Administrator:** reviews reports and manages basic reference data / moderation status.
- **Database roles:** separate least-privilege application/read access and administrator/maintenance access, demonstrated through MySQL GRANT and REVOKE.

The web app's own roles and MySQL database accounts are separate concepts and must not be confused.

## 4. Core user journeys

1. Open the local web application.
2. Register or sign in using the locally implemented authentication flow.
3. View and update a basic profile and private travel preferences.
4. Create a trip by searching for an address/place name or selecting the point on a map.
5. Confirm origin, destination, travel date/time and optional ordered waypoints.
6. View the calculated road route on a map before saving.
7. Browse available trips.
8. Search for compatible trips using same-origin and destination-along-road-route matching.
9. See why each result matched, including the shared origin and proposed join/leave point.
10. Send, accept, decline or cancel a connection request.
11. View personal trips and request status.
12. Block or unblock a traveler.

## 5. Current feature scope

### Required for the local project
- Local registration/sign-in and session handling.
- User profile and travel preference management.
- Location reference data.
- Routes with ordered stops/waypoints.
- Trip create, list, detail and cancel. Owners may edit departure, available seats and notes only while no companion has been accepted; route endpoints and ordered stops are fixed after creation.
- Each traveler may own only one active trip (`open` or `full`) at a time. The My Trips page shows owned trips and lifecycle state; My Requests shows outgoing and incoming requests.
- A trip with no remaining seats becomes `full` and is removed from Browse Trips, but is not marked `completed`; completion is a separate participant-confirmation state.
- Owners may permanently delete a trip only before any passenger has confirmed. Once passengers join, cancellation must preserve shared trip and participant history.
- Route-aware matching using the documented same-origin and destination-on-road-route rule.
- Match explanation and proposed join/leave point.
- Connection request workflow.
- Block/unblock controls and bidirectional exclusion from matching and connection acceptance.
- User reports and administrator moderation remain deferred pending assignment-handout verification and a defined admin provisioning policy.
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

Travel-style, luggage-size and preferred-contact fields are stored as private profile preferences. They are not currently used to rank or filter matches; any such matching policy needs a separate product decision.

## 6. Mapping and location experience

- Initial geographic coverage: Dhaka, Bangladesh.
- Users enter human-readable addresses/place names or select a point on the map. Users do not manually enter latitude/longitude.
- Backend resolves addresses to canonical places and coordinates. Coordinates are stored and used internally for routing and matching.
- Map displays selected origin, destination, ordered waypoints and calculated road route.
- Target services are self-hosted/open-source: Leaflet for the browser map, OpenStreetMap data, Nominatim for geocoding, OSRM for road routing, and a self-hosted tile server for Dhaka map tiles.
- Public demo endpoints are not production dependencies. No Google Maps API or paid hosted routing/geocoding API is required by the target architecture.
- OSM attribution and data/tile licensing requirements must be followed.

See docs/MAPPING_AND_ROUTE_MATCHING.md for service choices, algorithm, data model and implementation phases.

## 7. Matching rules

1. Searching and candidate trips must have the same canonical origin location.
2. Both trips must have a valid directed road route from their common origin through ordered waypoints to destination.
3. Check both directions: either traveler's destination may lie along the other traveler's route.
4. A destination is on-route only when its road-snapped point falls within a configurable corridor of the route and is between the shared origin and route destination in the correct direction.
5. A nearby destination on a different/parallel road or beyond the route endpoint is not automatically a match.
6. Candidate trip must be active and date/time compatible according to the finalized rule.
7. Exclude the same user, blocked users and trips that are not available.
8. Results include a readable match reason and proposed join/leave point.

The application now calculates and stores Geoapify road geometry for new trips when configured, then checks both destinations against the other directed route using a configurable corridor. Real Dhaka road coverage and corridor tuning remain acceptance tasks.

## 8. Privacy and safety baseline

- Store only fictional/sample data in the academic demo; do not use real people's private travel details.
- Hash passwords; never store plaintext passwords.
- Do not expose password hashes in pages or views.
- Validate ownership before modifying trips or requests.
- Provide block records and owner-controlled unblock. Report records and administrator review are not implemented in the current verified scope.
- Use parameterized SQL queries.
- Keep database credentials in local environment configuration, not Git.
- Do not track live GPS or continuously collect user location. Only planned trip places/waypoints are required.
- Send only location query/coordinates needed to the configured local geocoder/router; never send personal profile data.
- The academic prototype is not a public safety-vetted service.

## 9. Acceptance criteria

The local project is considered academically complete only when:
- App starts locally and connects to MySQL 8.0+.
- Core user/trip/matching/request flows work using seeded data.
- Same-origin route-overlap matching returns correct positive and negative cases, including the Natun Bazar example.
- Complete SQL script runs on a clean MySQL database.
- All numeric DBMS assignment thresholds are met and evidenced.
- ERD and normalization explanation are included.
- PDF report and 10-minute demo/viva plan are ready.
- Automated tests and manual acceptance checklist pass.

The mapping milestone additionally requires self-hosted Dhaka geocoding, routing and map tiles to run reproducibly, with resource measurements, attribution and road-edge-case tests.

## 10. Future product direction

After DBMS submission, the project may evolve into a deployed web app and later an Android app. Cloud database, OTP, live GPS, production hosting, payments and public-scale operations remain separate future decisions.


## 11. Dhaka-only ride-sharing and vehicle offers

The initial release geography is Dhaka, Bangladesh only. This scope applies to origin, destination, ordered waypoints, map pin selection, geocoding results and browse/search. Enforce the boundary on the server, not only by hiding map controls. A point outside the configured Dhaka service boundary must be rejected with a clear message. Store the boundary as versioned configuration/data so it can be reviewed and updated.

### Map-first place selection

Users can search a place in Bangla or English and choose a suggestion, or place/move a pin on the map. The UI should show a reverse-geocoded readable label and let the user confirm it. Latitude/longitude remain internal. Suggestions should include all relevant place categories available in the configured Dhaka dataset, such as neighborhoods, roads, institutions, universities, hospitals, markets and landmarks. Search completeness depends on source data and provider coverage; do not claim that every possible place is indexed. Keep provider selection explicit and do not silently send queries to another provider.

### Transport modes and ownership

Supported modes: rickshaw, auto-rickshaw, car, bus and bike. Separate the transport mode from the offer/ownership model. A traveler using a rickshaw or bus is a passenger and must not be asked to claim ownership of that vehicle. For modes where a personal vehicle offer is supported, ask whether the user is offering seats in their own vehicle. Do not assume every trip creator is a driver.

### Free rides and fare sharing

A trip may be offered free or with a fare offer in Bangladeshi taka (BDT). For paid shared rides, the owner specifies their percentage of the total fare; the remaining percentage is divided equally among the passengers. Example: owner 60%, two passengers 20% each. Percentages must be numeric, bounded 0–100, and sum to exactly 100% after passenger allocation. Define deterministic BDT rounding and ensure displayed shares sum to the total. A free ride has zero fare and no fare split. Do not process payments in this project scope.

### Browse Trips eligibility

Browse Trips must not become a generic list of all active trips. A result must first satisfy the existing hard route rule: same canonical starting point and at least one destination lying along/near the other trip's directed road route, checked symmetrically. Then apply compatible vehicle mode, departure window, seat availability, active account, self-exclusion and bidirectional block rules. A vehicle or time match must never compensate for a route mismatch. Display the join/leave point and a concise match explanation.

## 12. Expanded profile and privacy

Add editable profile sections for:
- Basic: profile photo, full name, date of birth (optional), gender (optional), email and phone.
- Address: present and permanent address (optional).
- Education/work: university or institution, department, student ID (optional), batch/graduation year and occupation (optional).
- Emergency: blood group, emergency contact name, relationship and phone.
- About/preferences: short bio and existing travel preferences.

Phone number is contact information only; phone OTP/verification remains disabled unless separately approved. Do not imply an unverified number is verified. All additional fields are optional unless a field is technically required for a specific workflow.

Blood group, emergency contact, phone, precise addresses and student identifiers are sensitive. Keep them private by default; provide per-field visibility/consent only where there is a clear product need. Never expose emergency details in browse cards or public profile pages. Restrict access server-side and test authorization. Profile photos require file size/type validation, safe generated filenames, storage outside executable/static paths where feasible, and upload authorization.

## 13. Input normalization and validation

Apply normalization consistently on both client and server; server-side validation is authoritative. Safe deterministic normalization may include trimming surrounding whitespace, collapsing repeated spaces in names/addresses, lowercasing email addresses, and normalizing accepted Bangladesh phone formats to a single canonical representation. Preserve the user's display form where useful.

Validate email and phone syntax, dates/times, positive or zero BDT fare as applicable, integer seat counts, percentages, image MIME/type/size and Dhaka geographic bounds. Reject malformed, ambiguous or semantically invalid input with field-specific messages. Never silently invent missing information, change a location to a different place, or auto-correct an ambiguous value. Use parameterized SQL and database constraints for critical invariants. Add tests for client bypass and direct API/form submissions.

## Trip completion, history and account deletion
- Each organiser and accepted passenger is a trip participant. A trip becomes completed only after all participants individually confirm after scheduled departure.
- Completed trips disappear from active Browse Trips and remain in each participant's travel history.
- Users may bulk-delete their own history entries; shared trip and other participants' records remain.
- Profile deletion removes private profile/photo/preferences and anonymises the account identity as “Deleted Profile”. A minimal account tombstone remains to satisfy historical foreign keys; active trips are cancelled.

## Listing lifecycle and owner replacement
- A newly created trip listing is active for one hour. Expiry is independent of trip completion and does not delete the trip, participants, or history. Owners may reactivate an expired future trip only when it remains open with seats available and they have no other active listing.
- If an owner cancels a public/non-owner-provided vehicle trip with confirmed passengers, each confirmed passenger receives an in-app opt-in/out decision. Private owner-provided vehicle trips cancel outright and notify confirmed passengers without replacement search.
- After all confirmed passengers respond, the system randomly selects among opt-in volunteers whose own active route has the same canonical origin and vehicle mode, is within the departure window, has enough capacity, and contains every other opted-in passenger's destination along the directed road geometry. Blocks between group members disqualify a volunteer.
- The selected volunteer becomes owner; their ordered route and road geometry replace the cancelled trip route, their former listing is closed, and other opted-in passengers remain booked. A route that cannot carry all opted-in passengers is never forced: the trip remains cancelled and everyone is notified.
- Replacement/cancellation notices in this release are in-app on Connection Requests; email and push are not part of this release.
