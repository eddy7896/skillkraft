# Environment
Purpose: how to run the system and where secrets live.
Status: draft for Gate 3, 2026-12-30.

Release 1 runs locally with Docker Compose (see AGENTS.md); it is not deployed to a server. Verified on the development Mac: Python 3.9.6, Node 20.20.2, Docker 29.9.3. The platform will run Python inside containers.

## Variables (names only)
| Name | Secret | Use |
|---|---|---|
| `POSTGRES_PASSWORD` | yes | database owner, used by the setup step |
| `WEB_DB_PASSWORD` | yes | web app database role |
| `RUNNER_DB_PASSWORD` | yes | runner database role |
| `ADMIN_BOOTSTRAP_PASSWORD` | yes | first admin account, user ID `admin` |
| `PUBLIC_HOSTNAME` | no | address Caddy serves |
| `RUN_CAP` | no | sandboxes running at once |
| `NEWMAN_CAP`, `SELENIUM_CAP`, `JMETER_CAP` | no | uploaded runs at once, per tool (default 1) |
| `RUNNER_DOCKER_SOCK` | no | Docker socket the runner uses |
| `HTTP_PORT`, `HTTPS_PORT` | no | published ports |

Inside the containers the services receive `DATABASE_URL`.

On the server, `/etc/skillkraft/deploy.env` may set `APP_DIR`, `COMPOSE_OVERRIDE`, `DEPLOY_SERVICES`, `RUNNER_DOCKER_HOST`, `DEPLOY_QUIET` (for example `17:00-21:00`, server time) and `BACKUP_DIR` for the automatic build ([ADR-0015](decisions/ADR-0015-auto-deploy.md)).

Real values live only in environment files on the server. **Unverified:** server operating system, rootless Docker support, domain.
