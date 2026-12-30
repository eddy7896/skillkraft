# ADR-0006: Design foundation

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0001
- **Origin:** Proposed by the assistant

## Context
Beginners need a calm, readable screen during a call.

## Decision
1. Personality: clear, encouraging, focused.
2. Colour: deep teal primary, amber accent, neutral greys. Pass and fail are never shown by colour alone.
3. Type: Inter for the interface and JetBrains Mono for code, both self-hosted.
4. Light and dark themes.
5. Accessibility floor: WCAG 2.1 AA.
6. The name "SkillKraft" in text; no logo yet.

## Alternatives considered
- **IBM Plex:** good, but wider, so less fits beside an editor.

## Consequences
- The design system is built and reviewed at Gate 3.

## Enforcement
| Rule | Check |
|---|---|
| Tokens, contrast and size minimums | design check added at Gate 4 |

## Status of the work
Not built.
