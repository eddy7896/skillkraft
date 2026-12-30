# ADR-0005: Practice apps and laptop tools

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0001
- **Origin:** Own small apps and hybrid practice decided by the owner; details proposed by the assistant

## Context
The competition applications are not available. Postman, JMeter and Android emulators run on laptops.

## Decision
1. Build three small apps of our own (HR system, file drive, AI platform), covering only what exercises need.
2. Each runs as plain Python with SQLite on a laptop, and in a container on the server.
3. A shared hosted copy serves interface and web practice; the admin can reset it.
4. Load tests target only a local copy or a private sandbox copy, never the shared one.
5. The AI service is simulated.

## Alternatives considered
- **Public demo sites:** change without notice and must not be load tested.
- **Full copies of the competition systems:** far more work than the exercises need.

## Consequences
- Building these apps is a large part of the work and is staged per module.

## Enforcement
| Rule | Check |
|---|---|
| No load test against the shared copy | runner target allow-list test |

## Open decisions
| ID | Question | Options | Recommended |
|---|---|---|---|
| M1 | Mobile target for Appium | small Android app wrapping the file drive; mobile web in the emulator; decide later | decide before that module |

## Status of the work
Not built.
