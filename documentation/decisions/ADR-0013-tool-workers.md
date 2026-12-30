# ADR-0013: Workers that score Postman, Selenium and JMeter uploads

- **Status:** Accepted (2026-12-30, faheem) for building workers for these tools; the design below is proposed by the assistant
- **Plan / module:** [competition tracks](../modules/competition-tracks.md)
- **Builds on:** ADR-0003, ADR-0004, ADR-0012
- **Origin:** Owner asked for server workers for Postman and the other tools

## Context
Laptop sessions were checked only by the trainer. Tool work is code too: collections, tests and plans all run scripts.

## Decision
1. A learner uploads one file: a Postman collection, a pytest and Selenium file, or a JMeter plan. The web app stores it and never runs it.
2. One runner service per tool takes only its own queue. Python runs keep their own.
3. Each run is a new container with no network, a read-only root, no rights and CPU, memory, process and time limits. It holds a private copy of SkillKraft Drive and the tool.
4. Scoring follows ADR-0004: the work must pass on the correct app, then earns a share for each planted fault it catches. The faults are kept in `content/uploads`, not in the app learners receive.
5. A JMeter plan must also send a minimum number of requests.
6. Uploads are practice only. Evaluations are unchanged. Appium has no worker.

## Alternatives considered
- **Desktop tools on the server:** too much memory for the team.
- **One runner for everything:** a slow load test would hold up everyone's tests.

## Consequences
- A Selenium test or JMeter script runs real code beside the app and could read it to cheat; the trainer can read any upload.
- Three more images to build and keep up to date, about 2.7 GB on disk.
- Each score runs the work up to five times, so a run can take a minute or more.
- The rootless Docker setup script must build these images too before it is used.

## Enforcement
| Rule | Check |
|---|---|
| Reference work catches every fault | `test_the_reference_catches_every_fault` |
| No network for uploaded code | `test_uploaded_code_has_no_network` |
| Faults never shown | `test_upload_queue_score_and_secrecy` |

## Status of the work
Built; not deployed. Load with many learners not tested.
