# ADR-0020: Tool work in evaluations, feedback, mock competitions and results

- **Status:** Proposed (2026-12-31): the owner chose the four features and the screen rule for tool work
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0004, ADR-0013
- **Origin:** Owner asked how to improve the evaluation system

## Context
Evaluations examined only Python test-writing and multiple choice, one module at a time, and showed a percentage.

## Decision
1. Sealed Postman, Selenium and JMeter tasks with their own planted faults live in `content/evaluation-uploads/`.
2. An evaluation that holds a tool task has no screen rules: no full screen, no flags, copy and paste allowed. The trainer watches the shared screen. Python-only evaluations are unchanged.
3. After release, a learner who sat it sees which questions they missed with the explanation, and the clues for faults their tasks missed. The correct option is not marked. Nothing is shown while another evaluation is open.
4. A mock competition is one evaluation over several modules. Every question and task counts the same. The ranking is shown to the trainer only.
5. The trainer gets the most-missed questions, scores over time and a CSV.

## Alternatives considered
- **Recording window switches during tool work:** counts that mean nothing.
- **Two sittings:** a mock competition would become two evaluations.

## Consequences
Explanations largely reveal answers once released (rule 5 then holds only until release), so a released paper is weaker if reused. In a long paper one tool task carries little weight. Migration 0007 adds one column. The sealed content is only secret while the repository is private, so while it is public the sealed tasks are not committed and evaluations offer no tool tasks.
