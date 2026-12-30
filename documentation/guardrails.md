# Guardrails
Purpose: limits that protect the server, the learners and the sessions.
Status: draft for Gate 3, 2026-12-30.

Biggest fears: **the platform failing or queuing during a call**, then **learner code damaging the server**.

| # | Guardrail | Why | Enforced by | Verification |
|---|---|---|---|---|
| 1 | Parallel runs are capped, each run has a time limit, and the queue position is shown | A stalled call | Runner | load test with 30 submissions |
| 2 | No deployment during a session | A broken call | Owner release checklist | review only |
| 3 | Learner code runs only in a new sandbox: non-root, no internet, limited, removed | Server damage | Runner | hostile-submission tests |
| 4 | The web app never executes submitted content | Server damage | Layering | test, review |
| 5 | Every private route denies by default; the user comes from the login session | Reading others' work | Shared dependency | test over all routes |
| 6 | Bugged versions and answers are never sent to a browser | Cheating | Web app | test on pages and JSON |
| 7 | Scores are set only by the runner | Cheating | Data layer | test |
| 8 | No secrets in git, logs or documents | Takeover | `.gitignore`, secret scan | CI |
| 9 | Only user IDs; no real names, emails or real data | Privacy | Data model | schema review |
| 10 | The competition papers and the platform stay private | Copyright | Private repo, sign-in | review only |
| 11 | Load tests run only against local or sandbox copies | Harm to others and the server | Runner target allow-list | test |
| 12 | Daily backup with a tested restore | Lost progress | Deployment | restore drill |

Not applicable: tenancy (one organisation), money, offline sync, messaging.

Legal and copyright points are **unverified** and need counsel.
