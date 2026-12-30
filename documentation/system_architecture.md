# System architecture
Purpose: apps, boundaries and deployment.
Status: draft for Gate 3, 2026-12-30.

Decisions: [ADR-0001](decisions/ADR-0001-stack-and-boundaries.md), [ADR-0003](decisions/ADR-0003-sandbox-for-learner-code.md), [ADR-0005](decisions/ADR-0005-practice-apps-and-laptop-tools.md). The web app, runner, exercises and deployment files exist for release 1; practice apps are **planned**. Shared code is in `apps/core` ([ADR-0009](decisions/ADR-0009-release-1-build-choices.md)).

| Part | Planned folder | Purpose | Called by |
|---|---|---|---|
| Web app | `apps/web` | Pages, accounts, submissions, progress, admin | Browsers |
| Runner | `apps/runner` | Takes jobs, runs sandboxes, records scores | The queue |
| Practice apps | `practice-apps` | HR system, file drive, AI platform | Learners, sandboxes |
| Exercises | `content` | Lessons, starter files, correct and bugged versions | Web app, runner |
| Deployment | `deploy` | Docker Compose and Caddy configuration | Owner |

```mermaid
flowchart LR
  B[Browser] --> C[Caddy] --> W[Web app] --> DB[(PostgreSQL)]
  R[Runner] --> DB
  R --> S[Sandbox containers]
  C --> H[Shared practice apps]
```

## Boundaries
1. Browsers reach only Caddy. The database is not exposed.
2. The web app never executes learner code.
3. Sandboxes have no internet, secrets or database access.
4. Bugged versions and answers stay on the server.
5. Routes call services; only repositories query the database.

## Deployment
One Hostinger VPS with Docker Compose. Rootless Docker for the runner is **unverified** on this VPS.
