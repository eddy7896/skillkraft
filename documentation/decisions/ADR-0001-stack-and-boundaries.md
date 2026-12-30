# ADR-0001: Stack and boundaries

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** none
- **Origin:** Proposed by the assistant

## Context
One builder, one VPS, at most 30 learners, and reliability during calls matters most. The course is taught in Python and JavaScript.

## Decision
1. One web app in Python (FastAPI) with server-rendered pages (Jinja, HTMX) and the CodeMirror editor.
2. PostgreSQL stores data and holds the run queue. There is no separate queue service.
3. A separate runner process takes jobs from the queue. Web requests never execute learner code (BE-10).
4. Caddy is the only public entry point and terminates HTTPS. Everything runs with Docker Compose.
5. Routes call services; only repositories query the database (BE-1).
6. Pages are server-rendered; the few JSON endpoints are described by the generated OpenAPI file (API-1).
7. Migrations use Alembic and are backward compatible (CI-5).

## Alternatives considered
- **React app with a Node API:** two codebases and a client contract to keep in step.
- **SQLite for the platform:** weaker with concurrent writers and as a queue.
- **Redis queue:** one more service to run for about 30 users.

## System
```mermaid
flowchart LR
  L[Learner browser] --> C[Caddy HTTPS]
  A[Admin browser] --> C
  T[Postman, JMeter, Selenium on laptops] --> C
  C --> W[Web app]
  C --> H[Shared practice apps]
  W --> DB[(PostgreSQL: data and queue)]
  R[Runner] --> DB
  R --> S[Throwaway sandbox containers]
  S --> P[Private practice-app copy]
```

## Main request
```mermaid
sequenceDiagram
  Learner->>Web: submit tests
  Web->>DB: save submission and job
  Web-->>Learner: queued, with position
  Runner->>DB: take job
  Runner->>Sandbox: run on correct and each bugged version
  Runner->>DB: save score
  Learner->>Web: poll status
  Web-->>Learner: score and feedback
```

## Data model sketch
`user` has many `submission`, which has many `run`. `exercise` has many `variant`. `score` is the best per user and exercise. Also `job`, `session`, `audit_event`.

## Consequences
- One server language and less to operate. Rich browser interactions are harder.

## Enforcement
| Rule | Check |
|---|---|
| Layer separation | import rule in the drift check |
| The web app never executes submissions | test and review |

## Status of the work
Not built.
