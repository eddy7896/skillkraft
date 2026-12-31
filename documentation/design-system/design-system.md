# Design system
Purpose: how SkillKraft looks and speaks.
Status: proposed, 2026-12-31 (version 0.2.0).

Decision: [ADR-0006](../decisions/ADR-0006-design-foundation.md), extended by [ADR-0017](../decisions/ADR-0017-beginner-help.md). Maintained by the agent; the owner approves changes.

## Direction
Clear, encouraging, focused. Never childish or punishing. Used on laptops during calls, often beside a video window.

## Colour
Teal `primary` for the one main action, active state and focus. Amber is the `warning` colour, meaning "look again" (for example surviving bugs). Green and red for pass and fail always come with a word or symbol. Values live only in `tokens.json`.

## Type
Inter for the interface and JetBrains Mono for code, self-hosted in the product. Licences: SIL Open Font License 1.1, **unverified** until the font files are added.

## Components
Button (primary, secondary, ghost, danger), labelled input with hint and error, checkbox, select, status badge, alert, card, tabs, navigation, dialog, table row, empty state, code editor, run status (queued, running, scored, failed), score summary. Each has default, hover, focus, disabled, loading, error and empty states where they apply, works by keyboard and has an accessible name.

## Beginner help
| Component | What it does | Rules |
|---|---|---|
| Line explainer | A numbered list of code lines; tapping one opens its plain-words note | Every non-blank line has a note |
| Result summary | What happened, what was expected, what to try next, above the full output | Built only from what the learner already sees; none on sealed runs |
| Concept picture | Steps, number line, decision table or state machine | Readable without JavaScript; keyboard works; pass and fail carry a symbol, not colour alone |
| Progress marker | The position bar with a short encouraging phrase | Never implies a score |

## Voice
Plain sentences. Say what happened and what to try next. Never blame the learner.

## Logo
One concept: a tick in a rounded square. A placeholder; not trademark checked.

## Boards
Open the [design boards](artboards/index.html) in a browser.
