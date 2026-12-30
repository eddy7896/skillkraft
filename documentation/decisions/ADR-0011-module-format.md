# ADR-0011: Module format

- **Status:** Accepted (2026-12-30, faheem) for the shape and question counts; the split within practice is proposed by the assistant
- **Plan / module:** [modules](../modules/README.md)
- **Builds on:** ADR-0004, ADR-0010
- **Origin:** Requested by the owner

## Context
The owner wants each module to teach, practise and evaluate in a fixed shape.

## Decision
1. A module is one topic. There are six.
2. Learn: concepts and at least three examples that the learner can edit and run. Example runs are never scored.
3. Practise: 10 questions, 7 multiple choice and 3 test-writing tasks. Multiple choice shows the answer's explanation after each try.
4. Evaluate: 10 unseen questions, 8 multiple choice and 2 test-writing tasks, each worth the same. The trainer picks the module.
5. Content lives in `content/`. Only the chosen option is stored; whether it is right is worked out when read, so no score is set by the web app.

## Alternatives considered
- **Test-writing only:** ten tasks would take well over an hour.
- **Multiple choice only:** learners would write no code.

## Consequences
- The trainer has 90 multiple-choice questions and 30 tasks to review.
- Playground runs use the same queue, so examples add load during a call. The load test has not been repeated with them.

## Enforcement
| Rule | Check |
|---|---|
| Shape and counts | `test_every_module_has_the_agreed_shape` |
| Examples pass as shown | `test_every_example_passes_as_shown` |
| Playground is not scored | `test_an_example_can_be_edited_and_run_without_being_scored` |

## Status of the work
Built; not deployed.
