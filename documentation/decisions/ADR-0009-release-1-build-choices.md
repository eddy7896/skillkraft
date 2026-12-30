# ADR-0009: Build choices for release 1

- **Status:** Proposed
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0001, ADR-0003, ADR-0004
- **Origin:** Proposed by the assistant while building

## Context
Building release 1 needed choices the earlier decisions do not cover.

## Decision
1. Code used by both the web app and the runner lives in `apps/core`. Only its repository module queries the database.
2. The submission row is also the queue job. The best score is computed, so there is no score table.
3. Exercises are files under `content/`, not database rows. Bugged versions are read only by the runner's scoring, never rendered.
4. The web database role can insert a submission but cannot set its status or score.
5. The editor is CodeMirror 5 and htmx, both stored in the repository, so there is no front-end build step.
6. Files enter a sandbox on standard input; no host folder is mounted.
7. Learners see an exercise only after the trainer releases its session (SSOT C4). Session 2 starts released. The trainer sees everything.
8. New passwords can be copied or downloaded from the page that shows them; the server does not keep them.
9. Generated learner IDs are a word and a number; passwords are two words and a number. The trainer account gets a long random password on reset.

## Alternatives considered
- **CodeMirror 6:** current version, but needs a bundling step.
- **A separate job table:** a second record to keep in step.

## Consequences
- CodeMirror 5 is the older line and will need replacing if it stops being maintained.
- A learner can inspect the one version inside their own sandbox and could write tests that react to it (ADR-0004).
- Learner passwords are guessable by far more attempts than the lock allows (over a million combinations, ten tries per 15 minutes), but are weaker than random characters.
- Ten wrong passwords lock a user ID for 15 minutes, so someone who knows an ID can lock it.

## Enforcement
| Rule | Check |
|---|---|
| Web role cannot score | `test_the_web_role_cannot_set_a_score` |
| Bugged versions stay hidden | `test_submit_run_and_show_the_score_without_leaking_bugs` |

## Status of the work
Built; runs locally.
