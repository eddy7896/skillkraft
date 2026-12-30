# Module: accounts and admin
Purpose: sign-in, roles and account management.
Status: Python release 1 built, not deployed, 2026-12-30.

**Rules:** ADR-0002; SSOT A1 to A3, V1, V2.
**Workflow:** the admin creates a batch of learners, sees each password once and hands them out; the learner signs in.
**Data:** user, login session, audit event. **Screens:** sign in, admin users.
**Tasks:** P1-1, P2-2. **Evals first:** E-AUTH-1, E-AUTH-2.
**Not in scope:** self-signup, email reset, company sign-in.
