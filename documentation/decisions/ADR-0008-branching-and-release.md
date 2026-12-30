# ADR-0008: Branching and release

- **Status:** Accepted, 2026-12-30, faheem
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0007
- **Origin:** Proposed by the assistant

## Context
One builder and one approver. The separate branch per app of the full model adds steps without adding safety here.

## Decision
1. `main` is production and `staging` is pre-production. Nobody pushes to them directly after the first setup.
2. Work happens on `feat/`, `fix/` or `chore/` branches that merge into `staging`.
3. Releases merge `staging` into `main`. Hotfix branches merge into `main`, then `main` back into `staging`.
4. Each pull request runs the branch policy, all checks and a secret scan.
5. The owner merges and deploys.

## Alternatives considered
- **A long-lived branch per app:** more merges for one person.
- **Only `main`:** no place to try a release before learners use it.

## Consequences
- Branch protection is not available for this private repository on the current GitHub plan (API answered 403, 2026-12-30). The rules are enforced by checks and habit, not by GitHub.

## Enforcement
| Rule | Check |
|---|---|
| Allowed merges and names | E-BRANCH-1 and the branch-policy job |

## Status of the work
Running on [pull request 1](https://github.com/eddy7896/skillkraft/pull/1): branch policy, checks and secret scan passed on 2026-12-30.
