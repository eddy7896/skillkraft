# ADR-0018: Daily tracking and an activity log for the trainer

- **Status:** Proposed (2026-12-31): the owner asked for the dashboard and logs; the time zone is chosen by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0002, ADR-0010
- **Origin:** Owner asked for the admin panel as a tracking dashboard with daily tracking and logs

## Context
Time on the platform was stored only as a running total, and successful sign-ins were not recorded.

## Decision
1. A new table keeps the time on lessons for each learner and day.
2. Successful sign-ins are recorded with the failed ones.
3. The admin panel opens on a daily view (who came, time, runs, last 14 days), with an activity log built from existing records.
4. A day is counted in India time (Asia/Kolkata).

## Alternatives considered
- **An analytics service:** another service and learner data leaving the server, against ADR-0001.
- **A log file:** hard to search and read for a trainer.

## Consequences
- Daily time starts on the day this reaches the server; earlier days show none.
- Time spent in laptop tools is not counted, so a learner working in Postman may look idle.
- Learners should be told their activity is recorded.

## Enforcement
| Rule | Check |
|---|---|
| Only an admin sees tracking; days are counted in India time | `tests/test_tracking.py`, `tests/test_access.py` |

## Status of the work
Built. Not yet on the server.
