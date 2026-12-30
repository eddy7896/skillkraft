# ADR-0007: Data, deployment and delivery

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0001
- **Origin:** Proposed by the assistant

## Context
One VPS holds learner records. Legal points are unverified and need counsel.

## Decision
1. Store user IDs, password hashes, submissions, scores and admin actions. No real names or emails.
2. Secrets live only in environment files on the server; the repo has `.env.example`.
3. Daily database backup, copied off the VPS, with a tested restore.
4. Private GitHub repo; changes by pull request with passing checks; the owner merges and deploys.
5. No deployment during a session.
6. Tests: unit, integration against real PostgreSQL, a browser journey, hostile-submission tests, load test.
7. Structured logs with request and job IDs, and a health page.

## Alternatives considered
- **Edit directly on the server:** no record and no way back.
- **VPS snapshots as the only backup:** lost with the account or provider.

## Consequences
- The owner must set up the backup destination and GitHub branch protection.

## Enforcement
| Rule | Check |
|---|---|
| No secrets in git | secret scan in CI |
| Restore works | restore drill before release 1 |

## Open decisions
| ID | Question | Options | Recommended |
|---|---|---|---|
| D1 | Backup destination | cloud drive; second server | before release 1 |
| D2 | Retention after the course | delete after 6 months; keep | delete after 6 months |

## Status of the work
Not built.
