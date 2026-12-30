# Environment
Purpose: how to run the system and where secrets live.
Status: draft for Gate 3, 2026-12-30.

Nothing is runnable yet. Verified on the development Mac: Python 3.9.6, Node 20.20.2, Docker 29.9.3. The platform will run Python inside containers.

## Variables (names only; planned)
| Name | Secret | Use |
|---|---|---|
| `DATABASE_URL` | yes | database connection |
| `SESSION_SECRET` | yes | signing login cookies |
| `ADMIN_BOOTSTRAP_PASSWORD` | yes | first admin account |
| `PUBLIC_HOSTNAME` | no | address Caddy serves |

Real values live only in environment files on the server. **Unverified:** server operating system, rootless Docker support, domain.
