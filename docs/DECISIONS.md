# Decision Log

This file records product and technical decisions so future contributors do not unknowingly reverse them.

## Confirmed decisions

### D-001 — Route-aware destination matching

- **Date:** 2026-11-27
- **Status:** Accepted
- **Decision:** Keep the starting point the same for the initial matching concept. The destination does not need to be identical; a destination that lies along the route can qualify.
- **Reason:** Matching should reflect overlapping journeys rather than only identical endpoints.
- **Implication:** Route geometry and route-progress logic are required; simple destination equality or straight-line distance is insufficient.
- **Open detail:** Define exact origin tolerance, route corridor, direction, and time compatibility before implementation.

### D-002 — No phone OTP in the initial MVP

- **Date:** 2026-11-27
- **Status:** Accepted for MVP
- **Decision:** Do not implement phone-number verification / SMS OTP initially.
- **Reason:** Avoid early SMS expense and reduce setup complexity.
- **Risk:** Weaker phone-based trust and potentially more abuse.
- **Revisit when:** Beta evidence, abuse rates, or safety requirements justify verification.

### D-003 — No custom domain for the app launch

- **Date:** 2026-11-27
- **Status:** Accepted for initial app release
- **Decision:** A custom domain is not required merely to publish a mobile app.
- **Caveat:** The project may still need a stable public privacy-policy, terms, or support URL. A free static hosting option may be sufficient initially.

### D-004 — Exclude Google Play developer payment from operating-cost plan

- **Date:** 2026-11-27
- **Status:** Accepted for budgeting scope
- **Decision:** Keep Google Play developer registration/payment outside the initial operating-cost estimate.
- **Caveat:** This is a budgeting exclusion, not a claim that store publishing has no registration requirements or fees.

### D-005 — Prefer low-cost/free-tier infrastructure, but verify limits

- **Date:** 2026-11-27
- **Status:** Accepted as a guiding principle
- **Decision:** Evaluate free tiers and open alternatives before paid providers.
- **Caveat:** Free tiers have quotas, policies, availability limits, and may change. No public demo endpoint is assumed to be production-grade.

## Open decisions

| ID | Topic | Decision needed | Target phase |
|---|---|---|---|
| O-001 | App framework | Flutter vs React Native vs alternative | Technical proof of concept |
| O-002 | Backend | Supabase vs Firebase vs Appwrite / other | Technical proof of concept |
| O-003 | Map display | Map renderer/provider and tile source | Technical proof of concept |
| O-004 | Geocoding | Place search provider and acceptable usage | Technical proof of concept |
| O-005 | Routing | Routing engine/provider and production plan | Technical proof of concept |
| O-006 | Origin equality | Exact same place vs terminal vs radius | Product definition |
| O-007 | Route match | Corridor tolerance and route progress rule | Product definition / prototype |
| O-008 | Trip compatibility | Date/time, direction, travel mode | Product definition |
| O-009 | Communication | In-app chat vs another consent-based method | Product definition |
| O-010 | Trust model | Age eligibility, verification, moderation process | Before beta |
| O-011 | Launch scope | Bangladesh-only or wider | Product definition |

## Change process

For each significant decision, add: ID, date, status (Proposed / Accepted / Superseded), decision, reason, consequences, and revisit trigger. Do not silently overwrite an accepted decision; mark it superseded and explain why.
