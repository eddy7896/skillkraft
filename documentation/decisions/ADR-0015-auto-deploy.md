# ADR-0015: The server builds main by itself

- **Status:** Accepted (2026-12-31, faheem) for building automatically on a merge to main; the method is proposed by the assistant
- **Plan / module:** [implementation plan](../implementation_plan.md)
- **Builds on:** ADR-0007, ADR-0008
- **Origin:** Owner asked that a push builds on the VPS

## Context
The platform runs on one VPS. The owner releases by merging into `main`.

## Decision
1. A systemd timer on the server runs `deploy/auto-deploy.sh` every two minutes. It fetches `main` with a read-only deploy key and builds a commit it has not tried.
2. The database is backed up before a build.
3. Nothing is built while `.deploy/hold` exists, or inside `DEPLOY_QUIET`, so a release can wait for a session to end.
4. A failed build is not retried until a new commit arrives.

## Alternatives considered
- **GitHub Actions logging in over SSH:** puts a key to the server in GitHub.
- **A self-hosted Actions runner:** another service with full control of Docker.

## Consequences
- Merging into `main` is now a deployment. ADR-0007 point 5 holds only if quiet hours or the hold file are set.
- The server does not wait for CI; only merge pull requests that pass.
- A failed build shows only in `journalctl -u skillkraft-deploy`.

## Enforcement
| Rule | Check |
|---|---|
| Builds once per commit, holds when told, backs up first | `tests/test_auto_deploy.py` |

## Status of the work
Installed on the VPS for the web app and runners. The Python runner there uses a rootless Docker of its own, set up by `deploy/setup-rootless-docker.sh`: sandbox limits and the missing network were checked. The first automatic build of `main` succeeded, and one reference upload per tool scored 100 there. A restart of the server has not been tried.
