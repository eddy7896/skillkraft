# ADR-0012: Laptop modules and one practice app

- **Status:** Accepted (2026-12-30, faheem) for guided laptop tasks checked by the trainer; the single practice app and the module shape are proposed by the assistant
- **Plan / module:** [course plan](../modules/course.md)
- **Builds on:** ADR-0005, ADR-0011
- **Origin:** Owner chose guided laptop tasks so all 30 sessions have practice before 28 January 2027

## Context
The platform scores only Python in the browser. Interface, web, performance and mobile sessions use tools on the learner's laptop.

## Decision
1. A laptop module has reading, guided tasks and, for teaching sessions, 7 practice and 10 evaluation questions. It has no code editor.
2. The trainer checks the tasks on the call. The platform records no completion or score for them.
3. One practice app, SkillKraft Drive (`practice-apps/drive`), serves interface, web, performance and mobile practice. It runs on the learner's laptop and has defects that the trainer can switch on. It keeps data in memory, not SQLite.
4. Timed practice, challenge and assessment sessions have tasks only.

## Alternatives considered
- **The three apps of ADR-0005:** more to build than the time allows.
- **Automatic scoring of uploads:** later sessions would risk not being ready.

## Consequences
- Learners need the app folder; the trainer sends it, since the repository is private.
- Anyone with the folder can read the planted defects in the source.
- The HR and AI platform apps are not built.

## Enforcement
| Rule | Check |
|---|---|
| Shape of laptop modules | `test_every_laptop_module_has_labs_and_either_a_full_quiz_or_none` |
| The app behaves as the tasks say | `tests/test_practice_app.py` |

## Status of the work
Built. JMeter, Appium and Newman steps have not been run.
