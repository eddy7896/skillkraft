# ADR-0004: Scoring

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0003
- **Origin:** Planted bugs decided by the owner; the rest proposed by the assistant

## Context
Scores must measure testing skill and follow the competition marking scheme where possible.

## Decision
1. Test-writing exercises: tests must pass on the correct version; the score is the share of bugged versions they fail on.
2. Competition tasks: automated checks modelled on the marking scheme (names, structure, assertions, run results).
3. The runner reads results from outside the sandbox. The browser never supplies a score.
4. Bugged versions and model answers are never sent to the browser.
5. Judgement items are marked by the trainer.
6. Mobile tasks: the server checks uploaded code and reports, and labels the score "not run on server".

## Alternatives considered
- **Pass and coverage only:** weak tests can score high.
- **AI marking:** costs money and is not repeatable.

## Consequences
- Every exercise needs a reference solution that scores full marks before it is published.
- A determined learner could inspect the one version inside their sandbox. The trainer can read all submissions.

## Enforcement
| Rule | Check |
|---|---|
| Reference solution scores full marks and an empty test scores zero | eval per exercise |

## Status of the work
Not built.
