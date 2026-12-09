# Trip and Connection Workflows

## Trip management

- A traveler may have only one active owned trip at a time. Active means `open` or `full`; the server locks the user's account row before checking and inserting so concurrent submissions cannot create duplicate active trips.
- The personal My Trips page shows owned trips and their status, booked seats, available seats and pending requests. The My Requests page shows outgoing and incoming connection requests.
- A trip with zero remaining seats changes to `full` and is excluded from Browse Trips. `full` is not the same as `completed`; completion remains a separate participant-confirmation lifecycle.

- Authenticated users can browse open trips and view trip details.
- A trip owner can create a trip with a starting point, final destination and up to three ordered intermediate stops.
- Trip and all route-stop rows are inserted in one database transaction.
- Route locations cannot repeat; origin and destination must differ.
- Departure must be in the future; new trips have 1–20 available seats; notes are limited to 500 characters.
- The owner is taken from the authenticated session, never from form input.
- Owners can edit departure, available seats (including zero to mark full) and notes while a trip is open and has no accepted companions.
- Route endpoints and ordered stops are fixed after creation. To change a route, cancel the old trip and create a new one.
- If departure changes or available seats are set to zero, pending connection requests are cancelled in the same transaction.
- Once a request is accepted, trip editing is locked to protect the accepted travel commitment.
- Only the owner can cancel a trip. Cancelling a trip changes its pending and accepted connection requests to cancelled in the same transaction.
- An owner may permanently delete a trip only while no confirmed passenger has joined. Once passengers have joined, the trip must be cancelled rather than deleted so shared participant history is not destroyed.

## Route matching

- The searching trip is the reference route.
- Candidate trips must share its origin.
- A candidate's final destination must occur as an intermediate or destination stop on the searching user's ordered route.
- Both trips must be open and have available seats; candidate owners must be active and cannot be the searching user.
- Departures must be within ±180 minutes.
- Blocks in either direction exclude a match.
- The page explains the matched stop; it does not calculate real roads or arbitrary geographic overlap.

## Connection requests

- A traveler can send a request from an open trip detail page or a route-match result.
- The request message is optional and limited to 500 characters.
- A traveler cannot request their own trip; full/cancelled trips and either-direction blocks are rejected.
- The requester can cancel a pending request; only the trip owner can accept or decline it.
- Re-sending is allowed after a prior request was declined or cancelled; accepted requests cannot be duplicated.
- Accepting locks the trip row, verifies the request and seat availability, changes the request to accepted and reserves exactly one seat in one transaction.
- The trip becomes full when its final available seat is reserved.
- Request status changes are audited by MySQL triggers.

## Current limitations

- Estimated arrival times are not entered yet.
- Route endpoints/stops cannot be edited after trip creation.
- Notifications, chat and payment are out of scope for this local DBMS phase.


## Active listing expiry
- Each newly created trip listing remains active for one hour, independently of departure time and trip completion.
- The expiry timestamp is persisted in MySQL. A Compose worker marks expired listings inactive; Browse Trips and server-side request/match checks also compare the timestamp with the database clock so a delayed worker cannot expose an expired listing.
- Expiry does not cancel the trip, delete the trip, or remove participant/history records.
- An owner may reactivate an expired listing only while departure is still in the future, the trip is open with seats available, and the owner has no other active listing. Reactivation starts a new one-hour window.


## Owner cancellation and replacement
- An owner-provided private vehicle (`offering_own_vehicle=1`) is cancelled outright. Confirmed passengers receive an in-app cancellation notice; no replacement owner is offered.
- For a public/non-owner-provided vehicle, each confirmed passenger receives an in-app offer to opt in or out of replacement search.
- The system waits until every confirmed passenger has responded. Only opt-in passengers are considered for the replacement group.
- A volunteer is eligible only if their own active trip is public/non-owner-provided, shares the exact canonical origin and vehicle mode, is within the departure window, has enough seats for every other opted-in passenger, and its directed road route contains every other opted-in passenger's destination within the configured corridor. Blocks between any members make that volunteer ineligible.
- The system randomly selects among eligible volunteers. Their ordered stops and road geometry replace the cancelled trip route; their old listing is cancelled to preserve the one-active-owned-trip rule. The selected user becomes owner and every other opted-in passenger remains an accepted, seat-counted passenger.
- Opt-out passengers are not included in the replacement trip. If no volunteer route fits all opted-in passengers, the trip stays cancelled and participants are notified; the system never silently removes a passenger to force a match.
- Notifications in this phase are in-app on the Connection Requests page; email and push delivery are not included.
