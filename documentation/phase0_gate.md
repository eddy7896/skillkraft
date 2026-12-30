# Gate 4 record
Purpose: what was checked at Gate 4 and what is not proven.
Status: passed, 2026-12-30.

## What was run
`npm run check` on the development Mac, Node 20.20.2, no commit (not a git repository yet).

| Command | Result |
|---|---|
| `npm run check:drift` | 0 errors, 0 warnings |
| `npm run check:design` | all checked token rules met |
| `npm run check:unslop` | no findings |
| `npm test` | 29 passed |
| `npm run eval` | 5 passed, 6 todo (need product code) |

## Shown failing first
| Check | How |
|---|---|
| Drift | first run reported a bad path in the design system document; fixed |
| Code rule scan | first run reported three console logging lines in the grader; changed to standard output |
| Design, secrets, banned dependencies, grader | the evals feed each one a bad input |

## How code rules are enforced now
| Enforcement | Rules |
|---|---|
| Unslop scan | the rules marked "scan" in the kit, for code that exists (UI-6 switched off) |
| Design check | token rules (UI-1, UI-5 in part) |
| Drift check | CODE-4, stack bans, secrets |
| Review only for now | all other adopted rules in [code rules](code_rules.md) |

## Not proven
- No product rule about access, sandboxing or scoring is tested: there is no product code.
- Python lint, strict typing and tests are set up with the first code (task P0-1).
- No agent has been graded on the golden set; only the grader was tested.
- Nothing runs in CI until Gate 5.
- The scan is pattern matching and can miss violations.

## Owner actions
None for this gate.

## Gate 5 record
Status: waiting for the owner, 2026-12-30.

| Item | Result |
|---|---|
| Private repository `eddy7896/skillkraft` | created; `Literature/` not uploaded |
| [Pull request 1](https://github.com/eddy7896/skillkraft/pull/1) into `staging` | branch policy, checks, secret scan passed |
| First CI run | branch policy failed (needed a branch CI had not fetched); fixed with a test that failed first |
| Branch protection | not available on the current GitHub plan |

Not proven: nothing blocks a direct push or a merge with failing checks.

Owner actions: review and merge pull request 1; decide later whether to pay for branch protection.
