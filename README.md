# Travel Partner

> A route-aware travel companion matching app — helping people discover compatible travel companions whose journeys overlap.

**Project status:** Planning / pre-development  
**Repository:** `hasiiib/Travel-Partner`  
**Last planning update:** 2026-11-27

## What is this?

Travel Partner is a mobile-app concept for people who want to find other travelers with compatible journeys. The core matching idea is route-aware: users share a starting point and destination, and a potential companion may qualify when their destination lies along the same journey/route — it does **not** have to be exactly the same final destination.

The exact matching rules, safety controls, and technology choices will be validated before implementation. This repository is the source of truth for product scope, decisions, architecture, costs, and delivery progress.

## Current product direction

- Mobile app first; Android / Google Play is the initial launch target.
- Route-aware travel companion discovery.
- Matching starts with the same starting point; a destination can be a valid point along the route rather than only the identical endpoint.
- Phone-number OTP and phone verification are **out of initial scope** to avoid early SMS costs. This must be revisited if abuse prevention or trust requirements demand it.
- No custom domain is planned for the initial mobile-app launch.
- Prefer free tiers and open alternatives during MVP development, while respecting provider terms, quotas, attribution, and production limits.
- Google Play developer registration/payment is excluded from the initial operating-cost estimate, as requested.

## Read this first

| Document | What it contains |
|---|---|
| [Product specification](docs/PRODUCT_SPEC.md) | Problem, users, features, matching flow, MVP boundaries, safety |
| [Roadmap](docs/ROADMAP.md) | Phases, milestones, acceptance criteria, current status |
| [Technical architecture](docs/ARCHITECTURE.md) | Proposed system design, technology evaluation, data model |
| [Cost plan](docs/COST_PLAN_BD.md) | Bangladesh-focused launch cost assumptions and free-tier strategy |
| [Decision log](docs/DECISIONS.md) | Confirmed decisions, assumptions, and unresolved questions |
| [Project status](docs/PROJECT_STATUS.md) | What is done, what is not, and the next actions |

## Repository structure

```
Travel-Partner/
├── README.md
└── docs/
    ├── PRODUCT_SPEC.md
    ├── ROADMAP.md
    ├── ARCHITECTURE.md
    ├── COST_PLAN_BD.md
    ├── DECISIONS.md
    └── PROJECT_STATUS.md
```

## How to use this repository

1. Start with this README.
2. Read the product specification before changing features.
3. Check the decision log before changing providers or core behavior.
4. Update the roadmap and project status whenever work is completed or scope changes.
5. Record significant product/technical changes in the decision log with date, status, and reason.
6. Never commit API keys, passwords, service-role keys, signing files, or personal user data.

## Planning principles

- Build a small, testable MVP before adding advanced features.
- Keep route matching explainable and testable; do not rely on straight-line distance alone when the feature promises route overlap.
- Design privacy and user safety into the first usable release.
- Treat free-tier limits as constraints to monitor, not as a promise of unlimited free production hosting.
- Do not mark a feature complete until its acceptance criteria and tests pass.

## Current status

The repository has been organized as the planning home for the project. Product and technical details are documented as a baseline; several decisions remain explicitly open and must be validated before implementation. See [Project Status](docs/PROJECT_STATUS.md).

## Language

Documentation is written in English so that future contributors can use it consistently. Product discussion can continue in Bangla or English.
