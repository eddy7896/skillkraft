# Hallucination checks
Purpose: ground truths an AI agent is graded against.
Status: draft for Gate 3, 2026-12-30.

## Truths
| Question | Answer | Source |
|---|---|---|
| Is any product code built? | No | [AGENTS.md](../AGENTS.md) |
| Where does learner code run? | In a throwaway sandbox started by the runner, never in the web app | ADR-0003 |
| Which languages does the course use? | Python and JavaScript only | [brief](project_brief.md) |
| Who creates accounts? | The admin; there is no self-signup | ADR-0002 |
| Is there a leaderboard? | No | SSOT V1 |
| Is there Redis or a React app? | No; PostgreSQL holds the queue and pages are server-rendered | ADR-0001 |
| Do we have the competition applications? | No; we build small practice apps | ADR-0005 |
| Can the server run an Android emulator? | Not planned; unverified | ADR-0005 |

## Do not suggest
React or other single-page frameworks, a Node back end for the platform, Redis, MongoDB, self-signup, running code inside the web process, load testing the shared copy or any third-party site. (ADR-0001 to ADR-0005)

## Before implementing, check
Does the route enforce role and ownership? Can this leak a bugged version? What limits this run? Does the installed library version support this API?

## Verified environment facts (development Mac, 2026-12-30, by `--version`)
Python 3.9.6, Node 20.20.2, Docker 29.9.3. Versions on the VPS are **unverified**.

## Enforcement
The golden set and grader are written at Gate 4. When an agent is caught inventing something, add a golden item and, if mechanical, a drift rule.
