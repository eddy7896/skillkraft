# ADR-0014: The cloud-drive project and its Android app

- **Status:** Accepted (2026-12-30, faheem) for growing Drive into a practice project with an Android app; the features and the build method are proposed by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0005, ADR-0012, ADR-0013
- **Origin:** Owner asked for a larger project for learners working alone, shaped like the tasks in the competition papers, without copying their system or wording

## Context
The modules practise one tool at a time on a very small app. The competition tasks test a whole system through its interface, under load and on Android.

## Decision
1. SkillKraft Drive gains a second API under `/v1/api` (`practice-apps/drive/cloud.py`): verification codes, accounts, folders, upload and download, recycle bin, sharing with expiry and access codes, user administration and system reset. The page `/cloud` uses it. The first API and page stay as they are, so existing labs and uploads keep working.
2. The Android app (`practice-apps/drive/android`) is native Java with plain Android views and no third-party libraries. `build.sh` builds it with the Android SDK command-line tools, without Gradle. This decides M1 of ADR-0005.
3. The verification code is returned in the answer, so tests can read it.
4. Data is made up, kept in memory and forgotten when the app stops.

## Alternatives considered
- **A web view around the web page:** less work, but Appium would not practise native controls or toast messages.
- **Gradle and Android libraries:** needs large downloads and adds dependencies for no learning value.
- **A new app beside Drive:** more to run and to copy into the sandboxes.

## Consequences
- The fixed passwords and returned codes make this app unsafe on a public address.
- `python-multipart` is now needed wherever Drive runs.
- Five uploads score the project: three Postman collections (session 13), one Selenium file (session 19) and one JMeter plan (session 24). The Android part is checked by the trainer.
- Learners get a task sheet and one working test per tool in `practice-apps/drive/project`.
- A Postman upload of a file always sends the server's own `sample.txt`.

## Enforcement
| Rule | Check |
|---|---|
| The project behaves as described | `tests/test_cloud_drive.py` |
| The project uploads are fair and the starters run | `tests/test_uploads.py` |
| The first API is unchanged | `tests/test_practice_app.py`, `tests/test_uploads.py` |

## Status of the work
Built. The web page was walked in headless Chrome, and the Android app under Appium on an Android emulator (API 37). Those walkthrough scripts are not in the repository. Not tried on other Android versions or on a physical phone.
