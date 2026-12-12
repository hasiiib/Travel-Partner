# Project Journal — Plans, Progress, Decisions and Issues

**Last updated:** 2026-12-12 (Asia/Dhaka)  
**Repository:** `hasiiib/Travel-Partner`  
**Active development branch:** `docs/full-engineering-audit-2026-12-12`  
**Active pull request:** [#57 — full engineering audit](https://github.com/hasiiib/Travel-Partner/pull/57). Latest merged: [#56 — saved-place API and CI hardening](https://github.com/hasiiib/Travel-Partner/pull/56)

This file is the durable handover log. Update it whenever a feature is planned, started, changed, tested, blocked, fixed, merged or deferred. Keep the detailed product scope in [PRODUCT_SPEC.md](PRODUCT_SPEC.md), the ordered backlog in [ROADMAP.md](ROADMAP.md), the current implementation snapshot in [PROJECT_STATUS.md](PROJECT_STATUS.md), and technical rules in [DEVELOPMENT_GUIDELINES.md](DEVELOPMENT_GUIDELINES.md).

## 1. Current operating rules

- **Development and CI target: Ubuntu only.** The user's active GitHub Actions self-hosted runner is named `meme` and is registered with the `self-hosted` label. Jobs use `runs-on: self-hosted`.
- Windows/macOS compatibility is explicitly deferred to a later phase. Do not add Windows/macOS CI matrix jobs until the user asks to resume cross-platform work.
- Run work in dependency order: inspect and resolve existing CI/test failures first, then continue with new features.
- Do not mark a task complete until the relevant tests/evidence pass. Distinguish implemented, CI-verified, and manually accepted states.
- Never merge a PR unless the user explicitly asks.
- Preserve user data. Use additive/repeatable migrations; never delete the Docker database volume during upgrades.
- Keep API credentials out of Git. Local `.env` stays local.
- Preserve the core matching invariant: same canonical origin and destination-on-the-other-traveler's directed road route. Straight-line proximity alone is not enough.
- Initial product geography is Dhaka. The current versioned bounding envelope is not an authoritative DNCC+DSCC legal boundary; replace it before public launch.

## 2. Product decisions and accepted constraints

| Area | Current decision |
|---|---|
| Product | Dhaka-first shared-journey / ride companion |
| Matching | Same canonical starting point; a candidate destination may be an intermediate point along another traveler's ordered, directed road route |
| Eligibility | Route compatibility is a hard requirement; time, vehicle, seats, active account and bidirectional blocks are additional filters |
| Route data | Persist real road-route geometry; account for direction, road network, rivers, bridges and parallel roads |
| Map stack | Leaflet + OSM data; Geoapify is the optional hosted demo provider; local Nominatim/OSRM/Planetiler/TileServer GL architecture is documented |
| Mapping secrets | Server-side Geoapify key in local `.env`; never commit it or expose it to browser JavaScript |
| Geography | Dhaka-first; current bounding envelope is provisional, not official DNCC+DSCC polygon |
| Verification | No OTP for now; phone normalization only |
| Deployment | Local development/academic project; no public hosting or custom domain currently required |
| CI/host OS | Ubuntu self-hosted runner only for now; Windows/macOS later |
| Database | MySQL 8.4, Docker Compose, additive/repeatable migrations |
| Listing lifecycle | Active listing expires after one hour; trip and personal history are retained |
| Replacement | On public-trip cancellation, confirmed passengers choose opt-in/out; a compatible volunteer may take over the shared route; private owner-provided vehicle trips cancel without replacement search |
| Licensing | Project code/docs: MIT License; OSM data remains under ODbL and providers retain their own terms |

## 3. Completed and implemented work

The following items have been implemented in the repository history. Their latest CI/manual verification state is tracked separately below.

### Database and application foundation
- Flask application with MySQL 8.4 and Docker Compose.
- Restricted application database role, password hashing, authenticated sessions, CSRF protection and baseline security headers.
- Trip, ordered route-stop, request, block, preference and history data model.
- SQL schema, seed data, integrity/audit triggers, DBMS queries/views/roles/grants/indexes and consolidated SQL submission.
- Route geometry persistence and symmetric directed-route matching.
- Additive migrations and legacy-schema migration checks.

### User and trip experience
- Registration/login/profile and private travel preferences.
- Private profile details and profile-photo handling; OTP is not enabled.
- Vehicle modes, own-vehicle constraints, free/paid BDT fare and deterministic fare-share calculation.
- Dhaka service-area validation for geocoding, reverse geocoding, saved locations, route preview and trip locations.
- Saved private places (Home, University, Office and custom labels), map pinning and reuse in trip forms.
- Compact grouped Start/Destination selection UI.
- My Trips / My Requests navigation and one-active-owned-trip enforcement with account-row locking.
- Per-participant completion confirmation, participant-scoped trip history and privacy-preserving account anonymisation.
- Block/unblock and bidirectional block filtering.
- One-hour listing TTL, Compose expiry worker, database-clock eligibility checks and owner reactivation.
- Public-trip replacement opt-in/out, volunteer route eligibility, route transfer and in-app notifications.
- MIT License added at repository root and documented in README.

## 4. Pull request and merge ledger

| PR | Purpose | Last known state | Notes |
|---|---|---|---|
| [#39](https://github.com/hasiiib/Travel-Partner/pull/39) | Dhaka ride offers, private profiles, route matching/geofence work | Merged | Merge commit `4619f5f81b1c26fd3ac19068fd2f71ea4b81ee6d` |
| [#42](https://github.com/hasiiib/Travel-Partner/pull/42) | Saved places, map pinning and Ubuntu quickstart | Merged | Merge commit `5a0282805b6753af16eb1bfe2a01688db9c30966` |
| [#43](https://github.com/hasiiib/Travel-Partner/pull/43) | API caching, README and development guidelines | Merged | Merge commit `f990b6dbf003bd415f151547a13a43e96319866` |
| [#45](https://github.com/hasiiib/Travel-Partner/pull/45) | Grouped location selectors, My Trips and one active trip per user | Merged | Merge commit `bb207f4b7395835d11210fa61caaf0f3850aa527` |
| [#47](https://github.com/hasiiib/Travel-Partner/pull/47) | Self-hosted `meme` runner CI | Closed, not merged | Its self-hosted runner configuration was subsequently carried into the active development line; do not treat this PR as merged |
| [#52](https://github.com/hasiiib/Travel-Partner/pull/52) | One-hour listings and public trip replacement workflow | Open; not merged | Active branch: `feature/public-trip-replacement-owner`; current head at this journal update: `d3dbbde7dfaeb73c94759a5caa5292de2cae2f4b` |

PR #46 was a motion/UI polish branch stacked on PR #45. It must be rechecked against the current mainline before considering it integrated; do not assume it was merged.

## 5. Error and fix ledger

Record every CI failure, local runtime error, migration failure, test regression and user-reported bug here. The entries below preserve known incidents from the development history.

| Incident | Root cause / context | Fix applied | Current status |
|---|---|---|---|
| Self-hosted runner job failed while installing OS packages | Runner did not have sudo permission | Avoid OS package installation in CI; use a Docker-based MySQL client wrapper | Fixed in runner workflow |
| MySQL CI service failed due to port collision | Default MySQL host port conflicted with an existing service on the runner | Publish service container port as host `3307` → container `3306`; connect CI to 3307 | Fixed in runner workflow |
| Timezone-sensitive test failed on self-hosted runner | Test compared application clock assumptions against database time | Use the database clock for the relevant time-sensitive assertion | Fixed in test |
| Public cancellation integration expectation became invalid | New policy starts replacement workflow for public/non-owner-provided trips | Mark the specific test fixture as owner-provided/private where that is the behavior being tested; keep public cancellation tests aligned with replacement semantics | Test adjusted; full current PR CI still needs confirmation |
| Replacement route endpoint update conflicted with integrity triggers | Existing triggers correctly prevented ordinary route endpoint mutation, but controlled ownership replacement needs a narrowly scoped exception | Added migration `20261214_atomic_trip_route_replacement.sql` and a transaction-scoped session flag used only by replacement flow | Implemented; verify clean MySQL 8.4 CI on current head |
| Replacement response lock ordering risked deadlock | Offer row could be locked before its associated trip row | Lock trip row first, then offer row | Fixed in application code |
| Replacement source route could be incorrectly considered available | Candidate query did not account for pending connection requests | Count both pending and accepted requests when checking whether source route is clear | Fixed in application code |
| Replacement trip could be invisible in Browse | Candidate route capacity needed to reserve a remaining Browse seat | Require spare capacity for all opted-in passengers plus at least one visible seat | Fixed in application code and Browse assertion added |
| Passenger-name SQL alias mismatch | Query alias and consuming code used different names | Align SQL alias and consumer | Fixed in application code |
| Private/no-compatible-route cancellation could remove owner history | Participant withdrawal was too broad | Withdraw passenger participant rows only; preserve original owner history | Fixed in application code |
| Passenger opt-out / selected volunteer request could remain active | Connection-request rows were not all transitioned during replacement finalization | Cancel relevant pending/selected passenger request rows before ownership transfer | Fixed in application code |
| PR #52 CI was repeatedly queued/cancelled during rapid pushes | Several commits triggered overlapping runs | Added workflow concurrency group with `cancel-in-progress: true` | Implemented; monitor latest run |
| CI had Windows/macOS matrix jobs despite Ubuntu-only request | Earlier cross-platform setup conflicted with the current development constraint | Current workflow uses self-hosted runner only; Windows/macOS deferred | Current workflow needs continued audit to keep it Ubuntu-only |

**Important:** A fix being committed is not the same as a green CI result. For each row, update the status only after the current relevant tests pass. If an error recurs, add a new dated row rather than erasing the earlier incident.

## 6. Current pending work and acceptance gates

### Must finish before merging PR #52
- [ ] Run the current PR head through both Ubuntu self-hosted CI jobs: Python tests and MySQL 8.4 clean database build.
- [ ] Fix every failing check and rerun until both pass on the latest head.
- [ ] Review migration `20261214_atomic_trip_route_replacement.sql` and replacement transaction rollback/flag-reset behavior.
- [ ] Verify all replacement branches: all opt out, one or more volunteer candidates, no compatible candidate, private owner vehicle cancellation, selected volunteer request cancellation, and preservation of every participant's history.
- [ ] Verify one-hour expiry/reactivation does not alter journey completion/history.
- [ ] Manual Ubuntu browser acceptance with multiple accounts for trip creation, Browse matching, expiry/reactivation, cancellation, replacement decision and resulting Browse listing.
- [ ] Update DBMS checklist with actual latest MySQL CI evidence only after it passes.
- [ ] Do not merge until the user explicitly asks.

### Product and engineering backlog after current PR
- [ ] Replace provisional Dhaka bounding envelope with authoritative DNCC+DSCC polygons and tests.
- [ ] Live Geoapify Bangla/English search, routing and map coverage acceptance in Dhaka.
- [ ] Test real Dhaka route edge cases: river crossings, bridges, parallel roads, one-way streets, direction and corridor threshold.
- [ ] Run bounded Dhaka offline OSM import and measure memory/disk on target Ubuntu hardware.
- [ ] Complete authorization, privacy, dependency and responsive/accessibility review.
- [ ] Verify exact DBMS assignment handout/rubric, including JSON atomicity and required query/trigger counts.
- [ ] Produce final report, query-output evidence, screenshots, EXPLAIN interpretation, demo guide and viva notes.
- [ ] Windows/macOS compatibility and CI can be restored in a later phase when requested.
- [ ] Public launch, hosting, payments, OTP, Android app and paid mapping services remain out of current scope unless explicitly approved.

## 7. CI and evidence policy

- Workflow file: `.github/workflows/ci.yml`.
- Current jobs: `Python tests (meme self-hosted)` and `MySQL 8.4 clean database build`.
- Both jobs must run on `runs-on: self-hosted`; the only configured runner is `meme`.
- Keep the concurrency group so newer commits supersede stale queued runs for the same PR/ref.
- For every run, record date, commit SHA, run URL/ID, job names, final conclusions, and failure summary/fix.
- Never report “CI passed” for an older SHA when the branch head has changed.
- Save durable test evidence or generated reports under a clearly named `evidence/` path only when it is useful and contains no secrets or personal data.

## 8. How to resume work safely

1. Read this journal first.
2. Read [PROJECT_STATUS.md](PROJECT_STATUS.md) and [ROADMAP.md](ROADMAP.md) for the current feature state and backlog.
3. Check the live GitHub PR head and CI runs; this journal is a handover snapshot, not a substitute for live status.
4. Reproduce/fix existing failures before starting the next planned feature.
5. Implement one coherent change at a time; add tests and migration coverage.
6. Update the error ledger and current status immediately after each result.
7. Update the roadmap checkboxes only when evidence supports completion.
8. Commit/push to the intended branch and link the commit/PR in the journal. Never merge without authorization.

## 9. Update format for future entries

Append new entries below. Keep old entries for auditability.

### YYYY-MM-DD — short task title
- **Plan:** what was intended.
- **Changed:** files/features updated.
- **Tests:** exact command or CI run + commit SHA + result.
- **Errors:** exact symptom, root cause and fix, or “none observed”.
- **Remaining:** what is still blocked or unverified.
- **Next:** the next safe action.


### 2026-12-11 — Establish durable project journal
- **Plan:** Keep product decisions, roadmap progress, known CI/runtime errors, fixes, PR state and next actions in GitHub so development can resume without losing context.
- **Changed:** Added this journal and error ledger; linked it from README; added current Ubuntu-only development notes to ROADMAP and PROJECT_STATUS; documented MIT licensing separately in LICENSE and README.
- **Commits:** Journal `c418e5afa12c1f24f107991dd81019091dd3574f`; README journal link `e1f124e3d409c8c158887ee27bed6bec17e2d369`; roadmap note `38dbb556e7c621a23bbf389629a5740483b15c16`; status note `d9d6f87475e7b411bad835e317e9f48cb1cc5142`; license `5a4493358e64558560a420d86152c0c14720e797`; license README note `d3dbbde7dfaeb73c94759a5caa5292de2cae2f4b`.
- **Tests:** Documentation-only change. No application tests were run. At the time of checking, no workflow run was returned for the latest documentation head; do not claim CI passed.
- **Errors:** No new application error observed. Existing runner and replacement-flow incidents are preserved in the error ledger above with their known fixes and verification caveats.
- **Remaining:** Check the latest PR #52 CI on the current head; finish code review and Ubuntu browser acceptance before merge.
- **Next:** Continue from the PR #52 CI state, fix any existing failure first, and append a dated entry for each new change or failure.


### 2026-12-11 — Fix final CI failures and merge PR #52
- **Plan:** Resolve every failure on the Ubuntu self-hosted `meme` runner, verify the latest branch head, then merge only after both required jobs pass.
- **Changed:** Fixed the trip-edit locking query to select its listing state and changed the expiry guard to compare against MySQL `CURRENT_TIMESTAMP` rather than the runner's local clock. Updated the replacement-flow integration test to use the actual Browse Trips endpoint (`/trips`) instead of the stale `/trips/browse` URL.
- **Failure and fixes:**
  - Run 282: Trip Edit returned 404 because the locking query did not select listing expiry fields; the guard could not validate the active listing.
  - Run 283: Trip Edit still returned 404 because Python's local clock was compared with MySQL's listing expiry timestamp; changed the check to a DB-clock expression.
  - Run 284: Connection-request integration test used the obsolete `/trips/browse` URL, while the current Browse Trips endpoint is `/trips`; corrected the test to exercise the real endpoint.
- **Tests:** Final run [#285](https://github.com/hasiiib/Travel-Partner/actions/runs/48652154733), head `f6945904b06a02d93752bb4b7788bb73d8f2e506`: `Python tests (meme self-hosted)` SUCCESS; `MySQL 8.4 clean database build` SUCCESS. This run includes the trip-edit and connection-request integration tests, repeatable migration checks and consolidated SQL submission rebuild.
- **Merge:** PR #52 merged into `main` using squash merge. Merge commit: `1f8de9c3c497f7918c31a25999878b62ad00d724`.
- **Remaining:** Manual multi-account Ubuntu browser acceptance is still pending. Windows/macOS compatibility remains deferred. Dhaka's official DNCC+DSCC polygon replacement and public-launch review remain backlog items.
- **Next:** Start from the updated `main`; keep the existing Ubuntu-only CI policy and record the next task and its evidence here.


### 2026-12-11 — Complete premium interface implementation and profile dropdown regression coverage
- **Plan:** Carry the earlier premium UI work onto the post-PR #52 `main`, finish responsive and accessible styling, fix the profile dropdown presentation, add regression coverage, and merge only after Ubuntu CI passes.
- **Implemented:** Added the premium visual layer (subtle gradient/glass surfaces, navigation hover/focus feedback, card/button interaction states, page/notice/dropdown/route animations), responsive navigation spacing at tablet/mobile widths, and reduced-motion handling. Added a profile-specific native-select treatment with a clear chevron, consistent sizing, dark option palette, hover/focus states and mobile sizing.
- **Dropdown correctness:** Added `tests/test_profile_dropdowns_integration.py`. It verifies gender and blood-group options render, valid selections (including `non_binary` and `AB+`) persist and re-render selected, and invalid values are rejected without overwriting the saved values.
- **CI:** [Run #48672125594](https://github.com/hasiiib/Travel-Partner/actions/runs/48672125594) completed successfully on the `meme` self-hosted runner. Python tests, JavaScript syntax validation, Python compile, MySQL 8.4 clean schema build and profile dropdown integration all passed.
- **Merge:** [PR #53](https://github.com/hasiiib/Travel-Partner/pull/53) merged into `main` using squash. Merge commit: `044437592464d8ec34711bdf6d91b996d6a05fa0`.
- **Superseded work:** PR #50 was closed because its CSS-only work is included in PR #53. Earlier PR #46 remains closed unmerged; no stale stacked branch was merged.
- **Remaining acceptance:** Automated CI and responsive CSS implementation are complete. A live visual pass in an actual Ubuntu browser at phone and desktop widths, including keyboard-only and reduced-motion review, has not been performed in this session and remains the final manual acceptance gate.
- **Next:** Perform the manual browser pass before calling the interface visually accepted; keep the Ubuntu-only `meme` CI policy.


### 2026-12-11 — Drop low-priority location-search keyboard enhancement
- **Decision:** Product priority is core trip creation, same-origin directed-route matching, connection requests, listing lifecycle, replacement-owner correctness, Dhaka geographic validation and DBMS submission readiness. Do not spend current development time on keyboard navigation within location suggestions.
- **Changed:** Closed [PR #54](https://github.com/hasiiib/Travel-Partner/pull/54) without merging. Its changes are isolated on its feature branch and do not affect `main`. The PR CI run [#48673656375](https://github.com/hasiiib/Travel-Partner/actions/runs/48673656375) passed, but the enhancement was intentionally rejected as non-essential; CI success is not a reason to merge it.
- **Priority backlog:** (1) replace the provisional Dhaka bounding envelope with authoritative DNCC+DSCC polygons and server-side tests; (2) add/verify real Dhaka road-route edge cases for river crossings, bridges, parallel roads, one-way streets and direction; (3) strengthen automated coverage for listing expiry/reactivation and every replacement outcome (all opt out, no compatible route, selected volunteer, private-vehicle cancellation); (4) complete authorization/privacy and DBMS rubric/report evidence.
- **Validation boundary:** Manual browser review remains deferred until requested. Do not mark geographic coverage, real-provider behavior or multi-account browser flows complete based only on unit/CI success.
- **Next:** Work on the highest-impact core correctness gap (authoritative Dhaka boundary and route eligibility), not optional interface micro-interactions.


### 2026-12-12 — Full engineering audit and saved-place/CI hardening
- **Plan:** Review the live `main` tree, application/security modules, database/migrations, mapping adapters, CI and project handover docs. Fix verified issues without risking user data or merging intentionally rejected work.
- **Merged PR #55:** Added regression coverage for public-trip replacement when every passenger opts out and when no compatible volunteer route exists. Both Python and MySQL checks passed. Merge commit: `d079442e72428d27a0d4f37489b699fa1fe00d6e`.
- **Merged PR #56:** Added 12/minute per-client/IP limits to saved-place create/rename/delete; made delete rollback on missing rows and return a safe 503 on database failures; added an integration assertion. CI initially exposed a pre-existing fixed-port collision on the self-hosted runner (host port 3307 was already occupied). Changed the MySQL service to a dynamically assigned host port and wired the assigned port through all SQL and integration steps.
- **Validation:** Latest PR #56 head `41c9642c44e3ddab60c8d9e133d3458648509634`: Python tests SUCCESS; MySQL 8.4 clean schema, migration, Docker build, DBMS and integration checks SUCCESS. The saved-place integration test passed with the new rate-limit assertion. Merge commit: `b5b075dcd84bc1cb8bf225b2459dd5ba3706a832`.
- **Audit:** Added [ENGINEERING_AUDIT_2026-12-12.md](ENGINEERING_AUDIT_2026-12-12.md) with source-verified strengths, prioritized findings and the distinction between automated CI and manual/live acceptance.
- **Verified remaining gates:** `main` is not protected and has no required status checks; the current Dhaka boundary is a provisional envelope, not an authoritative DNCC+DSCC polygon; live Geoapify coverage and manual multi-account/browser acceptance remain unverified; rate limiting uses `memory://`; dependencies and offline image tags are not fully locked/pinned; no browser automation suite currently runs.
- **Explicit non-change:** PR #54's keyboard suggestion navigation remains intentionally unmerged per the recorded product-priority decision. Old feature branches were not deleted automatically.
- **Next:** Configure required checks/branch protection in GitHub Settings; source authoritative Dhaka polygons; complete live route/provider and manual browser acceptance; then add Playwright smoke coverage and lock dependencies/images.
