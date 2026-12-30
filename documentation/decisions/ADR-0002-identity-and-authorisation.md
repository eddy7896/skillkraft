# ADR-0002: Identity and authorisation

- **Status:** Accepted (2026-12-30, faheem)
- **Plan / module:** [project brief](../project_brief.md)
- **Builds on:** ADR-0001
- **Origin:** Issued IDs decided by the owner; details proposed by the assistant

## Context
The admin issues user IDs and passwords. There is no email or company sign-in.

## Decision
1. Only an admin creates, disables or resets accounts. There is no self-signup.
2. Passwords are generated, stored only as Argon2 hashes, and shown once.
3. Sessions are server-side, in an HttpOnly, Secure, SameSite cookie, with CSRF protection on changes.
4. Two roles, learner and admin. Deny by default, enforced in one shared dependency (SEC-1).
5. The user comes from the session, never from the request.
6. Login attempts are rate limited.

## Alternatives considered
- **Company sign-in:** not chosen by the owner.
- **Signed tokens held in the browser:** harder to revoke.

## Consequences
- A forgotten password needs the admin.

## Enforcement
| Rule | Check |
|---|---|
| Every private route rejects no login and the wrong role | test over all routes |
| A learner cannot read another's work | test |

## Status of the work
Not built.
