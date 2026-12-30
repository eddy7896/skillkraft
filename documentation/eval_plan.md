# Evaluation plan
Purpose: what proves the rules hold.
Status: draft for Gate 3, 2026-12-30.

| Layer | What | From |
|---|---|---|
| Drift check | documents agree with the repository | Gate 4 |
| Invariant evals | access, sandbox and scoring rules | Gate 4 onwards |
| Agent golden set | grounding questions | Gate 4 |
| Tests | unit, integration on real PostgreSQL and Docker, browser journey, load | each release |

| ID | Proves | From |
|---|---|---|
| E-AUTH-1 | every private route rejects no login and the wrong role | release 1 |
| E-AUTH-2 | a learner cannot read another's work | release 1 |
| E-SBX-1 | a sandbox has no network, is non-root and is limited | release 1 |
| E-SBX-2 | infinite loops, memory and process bombs end cleanly | release 1 |
| E-SCR-1 | each reference solution scores 100 and an empty test scores 0 | release 1 |
| E-SCR-2 | bugged versions never appear in any response | release 1 |
| E-LOAD-1 | 30 submissions at once all finish within a target set after the first measurement | release 1 |
| E-TGT-1 | load jobs cannot target the shared copy or outside hosts | release 5 |
| E-DS | design tokens meet the design rules | Gate 4 |
| E-HAL | the golden-set grader works | Gate 4 |
| E-DOC | the hub lists the planned tasks | Gate 4 |
| E-BRANCH-1 | only allowed merges and branch names | Gate 5 |

Never loosen an eval without an ADR. Every check is first shown failing on a bad input. Run on every pull request; golden set monthly; restore drill before release 1.
