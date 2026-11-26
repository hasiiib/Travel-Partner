# Cost Plan — Bangladesh

**Status:** Planning estimate; verify provider pricing and terms before launch  
**Updated:** 2026-11-27

## 1. Cost objective

Keep the first prototype and controlled MVP as close to zero recurring infrastructure cost as practical. This is a cost-control strategy, not a guarantee that a public production app can operate indefinitely for free.

## 2. Initial cost assumptions

- Android-first mobile app.
- No phone OTP/SMS verification at launch.
- No custom domain for the mobile app itself.
- Use free tiers/open-source software where their terms and quotas allow.
- Google Play developer registration/payment is excluded from this operating-cost estimate as requested.
- No paid ads, paid subscriptions, or payment gateway in the MVP.
- No production scale or traffic volume has been established; actual cost cannot be responsibly forecast yet.

## 3. Cost categories

| Item | MVP approach | Expected initial cash cost | Watch-outs |
|---|---|---:|---|
| Mobile framework | Flutter / React Native (choose after prototype) | $0 software license | Developer time and build environment still cost time/resources |
| Backend/database | Evaluate Supabase / Firebase / Appwrite free tiers | Potentially $0 within quota | Database size, bandwidth, auth limits, backups, inactivity/pause policies, overage |
| Authentication | Email/password or supported low-cost method; no phone OTP initially | Potentially $0 within quota | Email delivery limits, abuse prevention, account recovery |
| SMS OTP | Disabled for MVP | $0 | Revisit only with a clear trust/abuse requirement |
| Map display | Open data and an appropriate provider/free tier | Potentially $0 at prototype scale | Tile policy, attribution, caching, request limits; public OSM tile servers are not unlimited hosting |
| Geocoding | Test a compliant free tier or self-hosted option | Potentially $0 at low volume | Public Nominatim has strict usage policy; do not build high-volume production dependence on it |
| Routing | Test OSRM/GraphHopper/Valhalla or hosted free tier | Potentially $0 at prototype scale | Public demo servers are not guaranteed production services; quotas and terms vary |
| Push notifications | Firebase Cloud Messaging or equivalent | Often $0 for basic delivery | Other backend services may still incur costs |
| Custom domain | Not required for app-only launch | $0 | A public privacy-policy/support page may still need a stable hosting URL |
| Privacy policy / support page | GitHub Pages or another suitable static host, subject to terms | Potentially $0 | Must remain accessible and accurate |
| Monitoring | Free tier / minimal logging | Potentially $0 | Retention, event volume, and privacy settings |
| Google Play developer account | Excluded from this estimate | Not included | Registration/payment must be checked separately at launch time |

## 4. What can make the bill increase?

1. More monthly active users and more database/API requests.
2. Large profile photos or chat media increasing storage and bandwidth.
3. Frequent route calculations and geocoding.
4. High map tile usage.
5. Email/SMS verification, transactional email, or push-related backend usage.
6. Production backups, point-in-time recovery, uptime needs, and monitoring retention.
7. Moderation/support tools and human operating time.

## 5. Free-tier rules

- Read current official pricing and acceptable-use policies before integrating a provider.
- Record quota limits and billing triggers in the decision log.
- Add usage monitoring and budget alerts wherever supported.
- Cache only when provider terms allow it.
- Avoid calling geocoding/routing APIs repeatedly for the same unchanged trip.
- Do not scrape or overload public demo endpoints.
- Keep a migration path if a free tier becomes unsuitable.
- Never promise users that the app will be free forever based only on today's free tiers.

## 6. Pre-launch cost checklist

- [ ] Estimate monthly active users and trips per user.
- [ ] Estimate route/geocoding requests per trip and cache hit rate.
- [ ] Estimate map sessions and tile usage.
- [ ] Estimate database rows, photo storage, and bandwidth.
- [ ] Check current official pricing, quotas, overage, inactivity, and commercial-use terms.
- [ ] Confirm whether a privacy-policy/support URL can be hosted at no cost.
- [ ] Set alerts and a monthly spend ceiling.
- [ ] Recalculate after private beta usage data exists.

## 7. Budget conclusion

A prototype can likely be built with no mandatory recurring infrastructure spend if it stays within suitable free tiers and uses compliant services. A public launch may still require paid infrastructure as usage, reliability, safety, and backup requirements grow. No exact monthly BDT figure is claimed until the stack and expected usage are known.
