# Product Specification

**Status:** Draft baseline  
**Updated:** 2026-11-27

## 1. Product summary

Travel Partner is a mobile application that helps a traveler discover another traveler whose journey is compatible with theirs. The distinguishing idea is route-aware matching: two people do not necessarily need the same final destination. A person's destination may be a point along the other person's route.

## 2. Problem

People may want company, shared travel experience, or a companion for part/all of a journey, but finding someone whose travel plans genuinely overlap can be difficult. A simple destination-only search misses people traveling along the same corridor.

## 3. Target users

Initial target: adults planning trips within Bangladesh. The launch geography and eligibility policy must be confirmed before public release. The app should not encourage unsafe meetups or expose precise live locations by default.

## 4. Core user journey

1. User opens the app and creates an account using the authentication method selected for MVP.
2. User creates a trip with origin, destination, travel date/time, and optional preferences.
3. The app resolves the trip locations and obtains a route from the selected routing provider.
4. The app discovers trips that satisfy the matching rules.
5. User reviews limited profile and trip information, then sends or responds to a connection request.
6. Once both users consent, they can communicate using the approved in-app or external contact flow.
7. Users can block/report another user and cancel or mark a trip complete.

## 5. Core matching rule — current product decision

- The starting point should be the same (subject to a future, explicitly approved tolerance for nearby pickup points).
- The other traveler's destination does **not** have to equal the searching user's destination.
- A destination that falls along the searching user's route can be considered a match.
- The system must evaluate actual route geometry / route progression, not merely compare two place names or straight-line distance.
- Matching should also consider compatible travel date/time and available capacity/preferences once those fields are finalized.
- The app must explain why a result matched (for example: same origin and destination lies along the route).

### Matching questions still open

- Does "same starting point" mean exact selected place, same station/terminal, or a configurable distance radius?
- Is the destination required to be on the route line, within a corridor, or near a route stop?
- Can a match travel in the opposite direction? Initial assumption: no; validate.
- How much date/time difference is acceptable?
- Should route direction and travel mode be required to match?

## 6. MVP feature scope

### Must-have for first usable release

- Account registration and sign-in (phone OTP intentionally excluded initially).
- Basic profile: display name, profile photo optional, and only necessary trust information.
- Create, edit, cancel, and view a trip.
- Origin and destination search / selection.
- Route retrieval and route-aware matching.
- Search results with clear match reason and trip details.
- Connection request and accept/decline flow.
- Basic chat or a deliberately chosen safe contact mechanism (decision required before launch).
- Block and report.
- Basic moderation/admin process.
- Privacy controls, consent, and account deletion path.
- Error, loading, empty, and network-offline states.

### Not in MVP unless explicitly approved

- Phone-number OTP / SMS verification.
- Paid subscriptions, ads, or payment collection.
- Complex social feed, stories, or public posting.
- Live location tracking.
- AI recommendations.
- Multi-stop itinerary builder.
- International launch.
- Custom domain (not required for an app-only launch).
- Web application.

## 7. Trust, safety, and privacy requirements

- Do not reveal a user's precise live location to strangers.
- Show only the minimum profile/trip data needed before mutual consent.
- Provide block and report actions from relevant user surfaces.
- Define moderation response ownership and escalation before public launch.
- Validate age/eligibility policy and local legal obligations.
- Provide clear community rules and safety guidance.
- Protect private data with server-side authorization; never trust client-only checks.
- Provide account deletion and data-retention policy.
- Do not store passwords or secrets in source control.

## 8. Success measures

For a small beta, track:
- Successful trip creation rate.
- Percentage of trips that return at least one relevant match.
- Connection-request acceptance rate.
- Match-to-conversation conversion.
- Reports/blocks per active user and time to review.
- Crash-free sessions and API error rate.

Use privacy-conscious, minimal analytics. Do not collect sensitive location history without a clear need and consent.

## 9. MVP acceptance criteria

The MVP is not launch-ready until:
- A user can register, sign in, and delete their account.
- A trip can be created, edited, cancelled, and retrieved securely.
- Matching tests cover same-origin and destination-along-route cases, including false-positive and reverse-direction cases.
- Users cannot read or alter another user's private records without authorization.
- Connection requests require the intended consent flow.
- Block/report works and is documented.
- API keys and privileged credentials are not embedded in the app.
- Privacy policy, terms/community rules, support contact, and store listing materials are ready.
- A closed beta has been tested on real devices and critical issues are resolved.

## 10. Product principles

Safety before growth. Explainable matching before sophisticated ranking. Small MVP before feature expansion. Provider choices must be reversible where practical.
