# SkillKraft
A browser playground with automatic scoring that trains beginners in software testing towards the WorldSkills modules. Parts: web app, runner, practice apps, PostgreSQL. Scoring and access logic live on the server.

## Read order (highest wins)
1. Accepted ADRs in `documentation/decisions/`
2. [Guardrails](documentation/guardrails.md), [hallucination checks](documentation/hallucination_checks.md)
3. [Architecture](documentation/system_architecture.md), [product rules](documentation/SSOT.md), [context](documentation/system_context.md)
4. [Design system](documentation/design-system/design-system.md)
5. [Implementation plan](documentation/implementation_plan.md), [phase plan](documentation/phase1_plan.md), [modules](documentation/modules/README.md)
6. Code

Also: [brief](documentation/project_brief.md), [code rules](documentation/code_rules.md), [eval plan](documentation/eval_plan.md), [agent contexts](documentation/agent_contexts.md), [glossary](documentation/glossary.md), [environment](documentation/environment.md), [living documents](documentation/live_documents.md), [memory](documentation/system_memory.md).

If code and documents disagree, stop and say so.

## Current reality
| Exists | Planned (do not assume it exists) |
|---|---|
| Documents, design system, Project Hub (`hub/`, run locally), `tools/checks`, `evals`, git repository, CI workflow, release 1 in `apps/` (`core`, `web`, `runner`), browser and laptop modules for 30 sessions in `content`, `practice-apps/drive` (with its Android app), `deploy`, `tests`, `Literature/` (not in git). Deployed to the VPS: the web app and the Python, Newman, Selenium and JMeter runners | HR and AI platform practice apps, JavaScript modules, mobile scoring |

## Commands
- Open the Project Hub: `python3 -m http.server 8765 -d hub`, then visit http://localhost:8765

- All checks: `npm run check`
- Documents match the repository: `npm run check:drift`
- Design tokens: `npm run check:design`
- Code rule scan: `npm run check:unslop`
- Tests of the checks: `npm test`
- Rule evals and grader: `npm run eval`
- Regenerate design tokens: `node tools/checks/design-check.mjs build`
- Grade golden-set answers: `node evals/grade-answers.mjs evals/hallucination-golden.json evals/golden-ideal.json`

- Product tests (need Docker and a PostgreSQL on port 55432): `uv run pytest`
- Test database: `docker run -d --name skillkraft-test-db -p 127.0.0.1:55432:5432 -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=skillkraft_test postgres:17-alpine`
- Sandbox image: `docker build -t skillkraft-sandbox-python apps/runner/sandbox`
- Tool images: `docker build -t skillkraft-tool-newman -f apps/runner/tools/newman.Dockerfile apps/runner/tools` (and the same for `selenium`, `jmeter`)
- Lint and types: `uv run ruff check apps tests deploy`, `uv run mypy`
- Local stack (fill `.env` from `.env.example`): `docker compose --env-file .env -f deploy/compose.yml up -d --build`

## Non-negotiable rules
1. Learner code runs only in a throwaway, limited, offline sandbox (E-SBX-1, E-SBX-2).
2. The web app never executes submissions (review only).
3. Deny by default; the user comes from the login session (E-AUTH-1).
4. A learner sees only their own work (E-AUTH-2).
5. Bugged versions and answers never reach a browser (E-SCR-2).
6. Only the runner sets scores (E-SCR-1).
7. No secrets in git or logs (secret scan).
8. No real names or real data (review only).
9. Load tests only against local or sandbox copies (E-TGT-1).
10. No deployment during a session (review only).
11. Stack per ADR-0001; no unapproved services (drift check).
12. The interface uses design tokens and meets WCAG 2.1 AA (E-DS).

## Branching
`feat|fix|chore/<topic>` to `staging` to `main`, by pull request. Hotfix branches start from `main`. The owner merges and deploys. See ADR-0008. Branch protection is not switched on: the rules are enforced by checks and habit.

## Anti-hallucination
Open, grep or run before citing a path, version or API; otherwise write "unverified". Report commands and results. Never fill a missing requirement; ask.

## Definition of done
Drift check clean; evals written first and passing; access tests for new routes; documents and hub updated; code rules followed; summary says what ran and what was not verified; pull request with evidence.

## Cadence
Every pull request: checks. Monthly: golden set. Each release: load test and restore drill.
