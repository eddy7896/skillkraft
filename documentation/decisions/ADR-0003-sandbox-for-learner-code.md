# ADR-0003: Sandbox for learner code

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0001
- **Origin:** Proposed by the assistant

## Context
Submissions are untrusted code: Python, JavaScript, Postman scripts and JMeter plans, which can run scripts. Damage to the server is the second biggest fear.

## Decision
1. Each run uses a new container: non-root, no internet, read-only root, with CPU, memory, process and time limits, removed afterwards.
2. A sandbox reaches only its own private practice-app copy, when the exercise needs one.
3. Containers are started by a rootless Docker daemon used only by the runner (support on this VPS is unverified).
4. A sandbox gets no secrets, database access or host folders.
5. The runner caps parallel runs and shows the queue position. Caps are set from a load test with 30 submissions.

## Alternatives considered
- **Run inside the web app process:** unsafe.
- **Browser-only execution:** cannot run JMeter, Newman or Selenium.
- **Hosted code-execution service:** costs money and code leaves the server.

## Consequences
- Containers reduce risk but are not a perfect boundary. Keep nothing important on this VPS.

## Enforcement
| Rule | Check |
|---|---|
| No network, limits, non-root | tests with hostile submissions |
| Copes with 30 at once | load test before release |

## Status of the work
Not built.
