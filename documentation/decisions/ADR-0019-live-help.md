# ADR-0019: Live class board, raised hands and tutorial checklists

- **Status:** Proposed (2026-12-31): the owner chose the four features; the thresholds are chosen by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0001, ADR-0018
- **Origin:** Owner asked for a more interactive learner and admin interface

## Context
The trainer had to reload to see the class, could not tell what a learner was on, and a stuck learner had no signal other than the call.

## Decision
1. The daily view refreshes itself every 10 seconds (htmx polling; no new service).
2. The last lesson and stage a learner was active on is stored with the time beat, one value each, overwritten.
3. A learner can raise a hand, with the page they are on. Raising is logged; either side can lower it. It works during an evaluation.
4. Ticked tutorial steps are stored per learner. They are the learner's own claim and give no score.
5. A learner is flagged after 3 runs of one task without full marks, or 10 minutes without lesson activity.

## Alternatives considered
- **WebSockets:** more moving parts for one trainer watching at most 30 learners.
- **A chat:** the class already has a call.

## Consequences
Migration 0006 adds two tables and two columns. Learners should be told that the trainer sees what they are on. Time on tutorials and laptop tools is still not measured, so the quiet flag can be wrong for someone working there.
