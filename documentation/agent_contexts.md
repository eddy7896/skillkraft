# Agent contexts
Purpose: rules for each area of the repository.
Status: draft for Gate 3, 2026-12-30.

| Area | Folders (planned) | Goal | Key ideas | Strict rule |
|---|---|---|---|---|
| Web engineer | `apps/web` | Clear, fast pages | server rendering, roles | Never execute or evaluate submitted content |
| Runner engineer | `apps/runner` | Safe, fair runs | queue, sandbox, limits | Never give a sandbox network, secrets or host folders |
| Exercise author | `content`, `practice-apps` | Good practice tasks | correct and bugged versions | Never publish an exercise whose reference solution does not score 100 |
| Operator | `deploy` | A reliable server | backups, restore, logs | Never deploy during a session |
