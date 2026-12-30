# ADR-0017: Beginner help and a friendlier design

- **Status:** Proposed (2026-12-31): the owner chose the features and the look; the boards are not yet reviewed
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0006, ADR-0010, ADR-0011
- **Origin:** Owner asked for a design that helps beginners understand the concepts and the code

## Context
Learners are new to both coding and testing. Examples showed code without saying what each line does, run results were raw pytest output, and concepts were text only.

## Decision
1. Every example and laptop code block has a plain-words note for each line, opened by tapping the line.
2. Every finished run has a summary above the output: what happened, what was expected, what to try next. It is built only from what the learner is already shown (E-SCR-2). Sealed evaluation runs have none.
3. Every module has at least one concept picture: steps, a number line, a decision table or a state machine. It reads as text without JavaScript.
4. Larger text (body 18px), larger card corners and padding, and an encouraging progress marker.

## Alternatives considered
- **An AI tutor that explains code and errors:** a new outside service, which ADR-0001 does not approve, and it could be wrong or give answers away.
- **Explanations made at run time from the code:** generic and often unhelpful; written notes can be checked.
- **A diagram library:** another dependency for four small pictures.

## Consequences
- Content authors must write a note for every new code line; a test fails otherwise.
- The notes describe the original example, not the learner's edits.
- Result summaries recognise common pytest messages; anything else gets a general hint.
- Taller buttons and labels were not used: the design rules cap them.

## Enforcement
| Rule | Check |
|---|---|
| A note for every code line; a sound picture for every module; summaries silent on sealed runs | `tests/test_beginner.py` |
| Token limits and contrast | `npm run check:design` |

## Status of the work
Built. Not yet on the server.
