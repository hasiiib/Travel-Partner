# Trip Management Workflow

## Implemented

- Authenticated users can browse open trips and view trip details.
- A trip owner can create a trip with a starting point, final destination and up to three ordered intermediate stops.
- Trip and all route-stop rows are inserted in one database transaction.
- Route locations cannot repeat; origin and destination must differ.
- Departure must be in the future; seats must be 1–20; notes are limited to 500 characters.
- The owner is taken from the authenticated session, never from form input.
- Only the owner can cancel a trip. Other users receive a 404 response to avoid disclosing ownership/existence details.

## Route order

The form has explicit stop_1, stop_2 and stop_3 fields. The backend compacts the selected stops and inserts origin first, intermediate stops in field order, and destination last. MySQL triggers validate endpoint and stop-order invariants.

## Current limitations

- Estimated arrival times are not entered yet.
- Trip editing is not implemented; cancellation is the current lifecycle action.
- Companion matching and connection requests are the next application gate.
