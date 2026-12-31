# Implementation plan
Purpose: releases and tasks.
Status: release 1 built and tested locally, not deployed, 2026-12-30.

Releases target sessions; dates depend on the session calendar (open question).

| ID | Task | Size | Acceptance | Depends on | Status |
|---|---|---|---|---|---|
| P0-1 | Repository, tooling, checks | M | drift check and tests run | Gate 3b | done |
| P0-2 | CI and branch rules | S | Gate 5 | P0-1 | done |
| P1-1 | Accounts and sign-in; admin creates users | M | E-AUTH-1, E-AUTH-2 | P0-1 | done |
| P1-2 | Queue and sandbox runner for Python | M | E-SBX-1, E-SBX-2 | P0-1 | done |
| P1-3 | Editor, submit, score, progress | M | E-SCR-1, E-SCR-2 | P1-1, P1-2 | done |
| P1-4 | First six Python exercises | S | E-SCR-1 | P1-3 | done |
| P1-5 | Deploy, backup, load test | M | E-LOAD-1, restore drill | P1-3, server access | blocked: server access |
| P2-1 | JavaScript runner and exercises | M | E-SCR-1 | P1-3 | todo |
| P2-2 | Admin session release and progress view | M | role tests | P1-1 | done |
| P2-3 | Learner screens: dashboard, one step per page, coding workspace | M | product tests | P2-2 | done |
| P2-4 | Course content for 30 sessions and the Drive practice app | L | product tests | P2-3 | done |
| P3-1 | File drive and HR practice apps (API) | L | app tests | P2-1 | todo |
| P3-2 | Postman upload and Newman scoring | M | reference collection scores full | P3-1 | done |
| P4-1 | AI platform practice app (web) | L | app tests | P3-1 | todo |
| P4-2 | Selenium and pytest scoring | M | reference suite scores full | P4-1 | done |
| P5-1 | JMeter upload and capped runs | L | E-TGT-1 | P3-1 | done |
| P5-2 | Cloud-drive project with web page and Android app | L | interface tests pass; app walkthrough on an emulator | P5-1 | done |
| P5-3 | Project task sheet, starters and scored uploads | M | each reference scores full; each starter passes | P5-2 | done |
| P5-4 | Automatic build on the server from main | S | tests pass; a merge to main appears on the server | P5-3 | in progress |
| P5-5 | Download the practice app from the platform | S | signed-in download works; access test | P5-3 | done |
| P5-6 | Beginner help: code line by line, plain-words results, concept pictures, friendlier look | M | every line noted, every module has a picture, summaries silent on sealed runs; owner reviews the boards | P5-5 | review |
| P5-7 | Tool guides: what, why, install (Windows, Mac, Linux), use, commands | S | every guide complete; signed-in only; open from the first day | P5-6 | review |
| P5-8 | Workspace of courses and the course as a journey (Sessions and Modules tabs) | M | one stop per session, locked ones not linked, "You are here" matches Continue; closed during evaluations | P5-7 | review |
| P5-9 | Daily tracking and activity log for the trainer | M | attendance, time, runs and log per day; admin only | P5-8 | review |
| P5-10 | Tutorials on public practice targets, without Drive | M | complete steps per tool; signed in only; load only on the learner's own computer | P5-7 | review |
| P5-11 | Live class board, raised hands, tutorial checklist, sortable tables, progress on success | M | own ticks and hand only; admin sees the board; works without reload | P5-9 | review |
| P5-12 | Tool work, feedback, mock competition and results report in evaluations | L | references score full; sealed until release; admin only report | P5-11 | review |
| P6-1 | Mobile target and upload checks | L | needs ADR-0005 M1 | P3-1 | todo |
| P6-2 | Secret challenge sets | M | reference solutions score full | P4-2 | todo |
