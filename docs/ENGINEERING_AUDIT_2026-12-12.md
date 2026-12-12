# Engineering Audit — 2026-12-12

Repository: `hasiiib/Travel-Partner`  
Audited branch: `main`  
Audit baseline: `b5b075dcd84bc1cb8bf225b2459dd5ba3706a832`  
Scope: repository structure, application/security code, database and migrations, mapping, CI, tests, project status and open pull requests.

This is a source/configuration audit, not a production penetration test or live browser acceptance. Findings are separated from work that requires a local environment, authoritative geographic data, or a GitHub repository setting.

## Executive summary

The project has a substantial and coherent local-first foundation: Flask, MySQL 8.4, Docker Compose, server-side mapping adapters, road-geometry matching, participant/request lifecycle handling, private profiles, saved places, trip expiry and public-trip replacement. Database integrity, authorization, CSRF and transactional seat handling are covered by a meaningful integration suite.

No evidence from this review supports describing the project as production-ready. The most important remaining risks are geographic boundary accuracy, manual/live acceptance, production rate-limit storage, and repository branch protection.

## Verified fixes merged during this audit

### PR #55 — replacement cancellation outcome coverage

Merged to `main` as `d079442e72428d27a0d4f37489b699fa1fe00d6e`.

Added coverage for the all-passengers-opt-out and no-compatible-volunteer-route outcomes, including cancellation state, closed request/passenger records and notifications. Both Python and MySQL CI checks passed on the PR head.

### PR #56 — saved-place API and CI hardening

Merged to `main` as `b5b075dcd84bc1cb8bf225b2459dd5ba3706a832`.

- Saved-place create, rename and delete endpoints now have a 12-per-minute per-client/IP limit.
- Saved-place deletion now rolls back on a missing row, commits only a successful deletion, and returns a safe 503 on database errors.
- Added an integration assertion for the write limit.
- Changed the MySQL service to a dynamically assigned host port. The old fixed 3307 port collided with a process already using that port on the `meme` runner; this caused a CI failure unrelated to application code.
- Updated the security baseline.

Latest PR #56 validation: Python tests SUCCESS; MySQL 8.4 clean database build and integration suite SUCCESS, including the saved-place API integration test.

## Strengths verified in source

- Passwords use Werkzeug scrypt; Flask-Login sessions and Flask-WTF CSRF protection are enabled.
- Login and registration have route-specific rate limits.
- Database access uses parameterized queries and a restricted application role rather than MySQL root.
- Trip/request actions check ownership and participant roles; seat acceptance is transactional and locks the trip row.
- Bidirectional user blocks are applied to matching and request workflows.
- Sensitive profile fields and uploaded profile images are owner-protected; images use generated names, signature checks and a size limit.
- Mapping credentials stay server-side; mapping endpoints validate Dhaka coordinates and are rate-limited.
- Saved places are scoped to the signed-in user.
- Listing expiry is checked by database time in eligibility paths; a worker deactivates expired listings without deleting history.
- Route matching uses persisted directed road geometry rather than straight-line distance alone.
- MySQL CI rebuilds the schema, tests migrations for repeatability, verifies triggers/views/roles and rebuilds the consolidated SQL submission.

## Findings and priority

### P1 — protect the default branch

**Verified:** GitHub reports `main` as unprotected; branch protection is disabled and there are no required status checks.

**Risk:** A direct push or merge can reach `main` without passing Python/MySQL CI. The project currently relies on manual discipline.

**Action:** In GitHub repository Settings, configure a ruleset/branch protection for `main`: require pull requests, require both `Python tests (meme self-hosted)` and `MySQL 8.4 clean database build`, dismiss stale approvals where appropriate, and block force-push/deletion. This account integration exposes repository code/PR operations but not branch-protection settings, so this setting still requires an owner action.

### P1 — replace the provisional Dhaka envelope

**Verified in project documentation:** Current `is_dhaka_point` validation uses a versioned bounding envelope. It is explicitly not an authoritative DNCC+DSCC administrative polygon.

**Risk:** Points in the rectangle but outside the intended service area can be accepted; some legitimate boundary areas may also be excluded. A bounding rectangle is not a legal/operational service boundary.

**Action:** Source authoritative DNCC and DSCC polygons with licensing/provenance, normalize them to a versioned geometry, and use point-in-polygon checks in every server-side location, geocode, reverse-geocode, route and saved-place path. Add boundary, hole, island and out-of-scope tests. Do not substitute an approximate hand-drawn polygon.

### P1 — complete live mapping acceptance

**Verified in project documentation:** Live Geoapify Dhaka geocoding/routing/tile coverage, Bangla/English result quality, quota/terms recheck and real-road edge cases remain unaccepted.

**Risk:** Source-level integration and mocked/unit tests do not prove actual Dhaka coverage or correct route matching across rivers, bridges, parallel roads, one-way streets and direction changes.

**Action:** Run authenticated two-account acceptance with real provider credentials. Test Natun Bazar → Badda against Natun Bazar → Rampura, including a road route that bypasses Badda. Record the provider, language, route, match explanation and result. Recheck current pricing, quotas and attribution before public use.

### P1 — finish manual browser and lifecycle acceptance

**Verified in project documentation:** Mobile/desktop browser acceptance, keyboard-only/reduced-motion review, saved-place multi-user flows, listing expiry/reactivation, replacement-owner selection and two-account fare-split acceptance remain incomplete.

**Risk:** Automated CI does not validate layout, focus behavior, browser timing, user-visible errors or real multi-account workflows.

**Action:** Complete the Ubuntu browser checklist at phone and desktop widths. Exercise create/edit/browse/request/accept/decline/block/cancel/history flows, listing expiry and reactivation, all replacement outcomes, private-vehicle cancellation, saved places, image upload and profile privacy. Capture evidence and update the project status only after the pass.

### P1 — use shared rate-limit storage before scaling

**Verified:** Default `RATELIMIT_STORAGE_URI` is `memory://`.

**Risk:** Limits reset on process restart and are not shared across multiple workers or replicas. This is acceptable for the current single-process local demo, not for a multi-worker public deployment.

**Action:** For public deployment, configure an authenticated TLS Redis-compatible service through secrets and test limits across two workers before scaling. Compose now provides private Redis for local multi-worker testing.

### P2 — improve dependency and image reproducibility

**Verified:** Python requirements use broad version ranges and are not yet fully hash-locked. The frontend now has an integrity-checked npm lockfile and Docker uses `npm ci`. The offline Compose profile still references mutable `latest` image tags for OSRM and TileServer GL.

**Risk:** Rebuilds can resolve different dependency/image versions, complicating incident response and introducing supply-chain drift.

**Action:** Generate and commit a tested Python lock/constraints file with hashes, and pin container image versions (prefer digests for release deployments). The frontend lockfile and `npm ci` have now been added. Update pins through a scheduled dependency review with CI.

### P2 — add browser-level regression tests

**Verified:** CI runs Python unit tests, MySQL integration tests, Python compilation and JavaScript syntax checks. It does not run a browser automation suite.

**Risk:** Syntax checks cannot catch broken selectors, interaction regressions, focus issues or responsive layout failures.

**Action:** Add a small Playwright smoke suite for registration/login, trip creation, map search/selection, Browse matching, saved places and cancellation/replacement. Run it against the Compose app with deterministic mapping fixtures; keep live-provider tests separate.

### P2 — reconcile project documentation

**Verified:** Some status/journal snapshots still refer to PR #53 as the latest merge or describe already-merged features as pending/branch-only. The journal also has a merge rule that says not to merge without explicit user approval; the user has now explicitly authorized autonomous commits and merges in this project conversation.

**Risk:** Contributors can repeat completed work or miss current acceptance gates.

**Action:** Update the journal/status after each accepted change. Keep implemented, CI-verified and manually accepted as separate states. Preserve the explicit decision not to merge PR #54's keyboard-suggestion enhancement unless priorities change.

## Intentionally not merged or not changed

- PR #54's location-suggestion keyboard navigation was explicitly closed by the project's product-priority decision. It remains an optional future accessibility enhancement, not an unreviewed code omission.
- Old closed feature branches were not merged or deleted automatically. Some are superseded implementation attempts; deleting them requires confirming no unique work is needed.
- No destructive database reset, production data deletion or secret rotation was performed.
- OTP/phone verification, public hosting, payments, email/push delivery and admin moderation remain outside the currently verified release scope.

## Recommended next sequence

1. Configure required PR checks and branch protection for `main`.
2. Replace the provisional Dhaka envelope with authoritative DNCC+DSCC polygons.
3. Complete live Dhaka provider and two-account route acceptance.
4. Complete manual browser acceptance for lifecycle, privacy, saved places and responsive behavior.
5. Add Playwright smoke tests and reproducible dependency/image locks.
6. Revisit shared rate-limit storage only when moving beyond the single-process local deployment.



## Follow-up implementation — nearby pickup radius and auth contrast

On 2026-12-12, the user requested a radius-based starting point instead of exact origin matching and a fix for the Create Account text contrast issue.

Implemented on `feature/radius-origin-matching-ui-fixes`:
- Added `ORIGIN_MATCH_RADIUS_M` (default 1,000 metres) to Flask configuration and `.env.example`.
- Extended the pure route matcher to accept different origin IDs only when both coordinates are present and their haversine distance is within the configured radius.
- Applied the same pickup radius to Browse, trip-specific Matches and the hard connection-request eligibility check. Destination-on-directed-road-route corridor checks remain independent.
- Added unit coverage for within-radius, outside-radius and missing-coordinate cases.
- Fixed the navigation Create Account CTA contrast: the previous `.nav-cta { color: var(--accent) !important; }` overrode the dark foreground on the pale gradient button. Added explicit dark foreground and text-fill colors, plus explicit auth-card title/intro contrast.
- Updated trip creation, Browse, Matches and mapping documentation to explain the 1 km pickup-area default.

Pending verification: GitHub Actions on the feature PR must pass before merge. Live browser visual acceptance and Dhaka route/pickup usability testing still require a running app and representative real journeys.


## Follow-up infrastructure — shared rate-limit store

Docker Compose now starts a private Redis 7.4 service, waits for its health check before starting the web container, and defaults `RATELIMIT_STORAGE_URI` to `redis://redis:6379/0`. The setting is also documented in `.env.example` and `docs/SECURITY.md`. Direct non-Compose Flask runs retain the `memory://` fallback; public deployment still needs authenticated TLS Redis credentials and operational monitoring.


## Geographic-boundary source investigation (2026-12-12)

The DNCC official location/area page publishes the corporation's broad extent and ward/area descriptions, but not a downloadable polygon. The Bangladesh NSDI catalog lists Dhaka Guide Map (North) and Dhaka Guide Map (South) from the Survey of Bangladesh, in MXD/PDF/hard-copy formats, without a directly downloadable GeoJSON boundary in the catalog listing. DNCC/DSCC administrative map PDFs show the existing and 2017 extended jurisdictions but are not machine-readable boundary geometry.

A current UN OCHA COD-AB dataset sourced from the Bangladesh Bureau of Statistics includes city corporations at administrative level 3 and is a useful independent cross-check, but its published source dates and boundary purpose do not by themselves establish a legally authoritative current DNCC+DSCC service polygon. Do not silently convert a map image or rough coordinate extent into a production geofence. Obtain and validate the authoritative GIS polygon from DNCC/DSCC or Survey of Bangladesh, record its licence/version/provenance, and only then replace the provisional envelope.

Sources:
- DNCC official location and area: https://dncc.gov.bd/pages/static-pages/6922ded3933eb65569e1da8e
- Bangladesh NSDI catalogue: https://new.nsdi.gov.bd/datacatalog/
- UN OCHA/BBS COD-AB metadata: https://data.humdata.org/dataset/cod-ab-bgd
- DNCC/DSCC area map (JICA project report): https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/office-dscc/2024/12/cfda1edb78ef4c8e8bff78764f2aea4c.pdf


## Follow-up build reproducibility — frontend

Added `frontend/package-lock.json` with the Leaflet 1.9.4 tarball integrity hash, named the frontend package, and changed the Docker build stage from non-locking `npm install --package-lock=false` to `npm ci --omit=dev`. The Docker build in CI now validates the lockfile as part of the normal image build. Python dependency hashing and immutable OSRM/TileServer image pins remain outstanding.
