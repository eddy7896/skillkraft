# ADR-0016: Learners download the practice app from the platform

- **Status:** Accepted (2026-12-31, faheem) for a direct download; serving it from the web app is proposed by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0012
- **Origin:** Owner asked for a link learners can use instead of waiting for the trainer

## Context
Laptop and upload tasks need SkillKraft Drive. The trainer had to send it.

## Decision
1. The web app serves the folder `practice-apps/drive` as a zip at `/downloads/skillkraft-drive.zip`, to signed-in users only.
2. Laptop tasks and upload tasks link to it.

## Alternatives considered
- **An object storage service (such as MinIO):** another service to run, secure and keep in step, for one small file that the web image already holds.
- **A public link:** would need no sign-in, against deny by default.

## Consequences
- Learners can read the app's source, including the defects the trainer switches on. ADR-0012 already accepted this for the folder the trainer sent.
- The Android app is not prebuilt; learners build it with the build script in the app's Android folder.
- Scoring references and planted faults for uploads are not in the folder and are not sent.

## Enforcement
| Rule | Check |
|---|---|
| Sign-in needed; only the app folder is sent | `tests/test_downloads.py` |

## Status of the work
Built and tested. Reaches the server with the next release to `main`.
