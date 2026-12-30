# Phase 0 and 1 plan
Purpose: the path to the first release.
Status: draft for Gate 3, 2026-12-30.

**Goal:** by session 2, a learner signs in, writes a Python test and gets a score.

**Starting point (verified 2026-12-30):** the folder held documents and literature only; the git repository was created at Gate 5.

**Order:** tooling and checks, sandbox (riskiest), accounts, submit and score, exercises, deploy. Tasks P0-1, P0-2 and P1-1 to P1-5 are in [the implementation plan](implementation_plan.md).

| Owner decision or action | Needed by |
|---|---|
| Gate approvals 3, 3b, 4, 5 | before any product code |
| Server access and domain | P1-5 |
| Private GitHub repository | Gate 5 |
| Backup destination | P1-5 |

| Risk | Mitigation |
|---|---|
| Session 2 is missed | Run session 2 as a paper exercise on partitions and boundaries; release by session 3 or 4 |
| Rootless Docker unsupported | Test on the server first; choose an alternative by ADR |
| Too slow for 30 users | Load test before the session; cap and queue |

**Gate:** E-AUTH, E-SBX, E-SCR and E-LOAD-1 pass, with a restore drill.
