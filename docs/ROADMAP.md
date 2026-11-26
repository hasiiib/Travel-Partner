# Development Roadmap

**Status:** Planning baseline — no implementation milestone is marked complete.  
**Updated:** 2026-11-27

This roadmap is milestone-based, not date-based. A milestone is complete only when its exit criteria are met and the project status is updated.

## Phase 0 — Product definition

**Status:** In progress

- [x] Create project repository.
- [x] Document the initial product concept and route-aware matching direction.
- [x] Record early constraints: no phone OTP initially, no custom domain planned, keep initial infrastructure cost low.
- [ ] Confirm target launch area and eligible user policy.
- [ ] Finalize the meaning of same origin and route corridor.
- [ ] Decide travel date/time compatibility and travel modes.
- [ ] Decide the post-match communication method.
- [ ] Define moderation ownership, privacy policy, and community rules.

**Exit criteria:** Product specification approved; unresolved questions have explicit decisions or test plans.

## Phase 1 — Technical proof of concept

**Status:** Not started

- [ ] Compare Flutter vs React Native (or another chosen mobile framework) using a small prototype.
- [ ] Compare Supabase, Firebase, and self-hostable/open alternatives against authentication, database, security rules, developer effort, and free-tier limits.
- [ ] Compare map display, geocoding, and routing providers; verify attribution, caching, commercial-use terms, quotas, and reliability.
- [ ] Implement a small route geometry experiment for the same-origin / destination-on-route rule.
- [ ] Test route direction, route corridor tolerance, and false positives with representative Bangladesh routes.
- [ ] Record final technology choices in the decision log.

**Exit criteria:** A tested technical stack and a demonstrable matching prototype; no provider selected solely because its free tier sounds unlimited.

## Phase 2 — UX and data design

**Status:** Not started

- [ ] Draw user flows and low-fidelity wireframes.
- [ ] Define profile, trip, connection-request, block, report, and moderation data.
- [ ] Define authorization rules and threat model.
- [ ] Design onboarding, trip creation, match results, requests, and safety screens.
- [ ] Define empty, loading, error, and offline states.

**Exit criteria:** Reviewed screen flows, schema draft, and access-control plan.

## Phase 3 — MVP implementation

**Status:** Not started

- [ ] Set up source repository structure, environments, linting, and basic CI.
- [ ] Implement authentication without phone OTP.
- [ ] Implement profile management.
- [ ] Implement trip CRUD and location selection.
- [ ] Integrate map display, geocoding, and route retrieval.
- [ ] Implement route-aware matching and automated tests.
- [ ] Implement connection requests and mutual-consent communication flow.
- [ ] Implement block/report and basic moderation workflow.
- [ ] Add privacy settings and account deletion.
- [ ] Add minimal, privacy-conscious error monitoring/analytics.

**Exit criteria:** End-to-end MVP works in a test environment and all critical acceptance criteria pass.

## Phase 4 — Private beta and hardening

**Status:** Not started

- [ ] Invite a small, controlled group of testers.
- [ ] Test real routes, matching relevance, and edge cases.
- [ ] Test security rules and authorization boundaries.
- [ ] Test poor network, low-end devices, and app lifecycle behavior.
- [ ] Review abuse reports and safety feedback.
- [ ] Measure provider usage against free-tier quotas.
- [ ] Fix critical/high-severity issues and document known limitations.

**Exit criteria:** Beta feedback reviewed; no known critical security, privacy, or safety blockers.

## Phase 5 — Play Store launch preparation

**Status:** Not started

- [ ] Prepare app name, icon, screenshots, descriptions, and support contact.
- [ ] Publish privacy policy and terms/community guidelines at an accessible URL.
- [ ] Complete Play Console app content, data safety, and testing requirements.
- [ ] Verify signing, release build, crash reporting, and backup/rollback plan.
- [ ] Recheck third-party provider terms and projected usage costs.
- [ ] Complete closed/open testing requirements applicable at release time.
- [ ] Submit production release when ready.

**Exit criteria:** Store submission accepted and production support process ready. Google Play developer registration/payment is tracked separately and excluded from the operating-cost estimate by project request.

## Phase 6 — Post-launch

**Status:** Not started

- [ ] Monitor crashes, API errors, provider quotas, and support requests.
- [ ] Review safety reports promptly.
- [ ] Gather user feedback and prioritize fixes.
- [ ] Reassess OTP/verification only if abuse, trust, or operational evidence justifies it.
- [ ] Add features only after validating demand and cost.

## Definition of done

A task is done only when implementation, relevant tests, security/privacy review, documentation, and status updates are complete. Update this file and `PROJECT_STATUS.md` together.
