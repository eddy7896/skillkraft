# ADR-0010: Learning flow and official evaluations

- **Status:** Accepted (2026-12-30, faheem) for the monitoring, rule-break and content choices; the rest is proposed by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0002, ADR-0004
- **Origin:** Requested by the owner

## Context
The owner wants a learn, practise and evaluate pattern, time per step, and official evaluations on a restricted, monitored screen.

## Decision
1. The platform logs rule breaks in the browser. The trainer watches screens through the video call. No screen image is stored.
2. A rule break warns the learner and is recorded. The trainer decides what it means.
3. Evaluations use separate exercises. No hints or clues; scores are hidden until released. The last thing sent per task counts.
4. Time is reported by the browser every 15 seconds of activity; the server credits at most the time that has passed.

## Alternatives considered
- **Screen snapshots:** more to build, needs consent and storage, and can capture private things.
- **Locking after several breaks:** can stop an honest learner during a call.

## Consequences
- A web page cannot stop another program, a second screen or a phone. The restrictions deter; the call supervision is the control.
- A learner could fake or suppress browser reports with developer tools.
- Time shows activity on a page, not attention.
- Unseen exercises stay unseen only until they are used once.

## Enforcement
| Rule | Check |
|---|---|
| Practice closed, scores hidden, late work refused | `tests/test_evaluation.py` |
| Time cannot be inflated | `test_time_is_counted_by_the_server_and_cannot_be_inflated` |
| Clues hold no code | `test_every_bug_has_a_clue_and_an_explanation_that_give_no_code_away` |

## Status of the work
Built; not deployed.
