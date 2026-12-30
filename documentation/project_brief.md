# Project Brief: SkillKraft
Purpose: what we are building and for whom. Status: confirmed by faheem on 2026-12-30.

## Summary
SkillKraft trains 11 to 30 people, new to coding and testing, towards the WorldSkills Software Testing modules. They practise on a 40 to 50 minute call each day, get an automatic score, then practise alone. The first 30 sessions are phase one of the competition training. Day 1 is 2026-12-31 and needs no platform.

## Users and surfaces
| Kind of user | Signs in with | Device | Offline | Surface |
|---|---|---|---|---|
| Learner | ID and password issued by the admin | Laptop browser and local tools | No | Learner web app |
| Admin and trainer | ID and password | Laptop browser | No | Admin screens |

## Apps, services and packages
| Name | Kind | Purpose | Used by |
|---|---|---|---|
| Web app | Server-rendered web | Lessons, editor, uploads, progress, admin | Learners, admin |
| Runner | Worker | Runs and scores submissions in locked-down containers | Web app |
| Practice apps | Three small apps | HR system, file drive, AI platform, with planted bugs | Learners, runner |
| Database | PostgreSQL | Accounts, submissions, scores, job queue | Web app, runner |

## Data and rules
- Main entities: user, exercise, variant (correct or bugged), submission, run, score, admin action.
- A score comes only from the server. A learner's test must pass on the correct version and fail on each bugged one.
- Walls: learners see only their own work, never answers or bugged versions. The admin sees everything.
- Audit: account changes and admin actions.

## Sensitive data and law (unverified, needs counsel)
User ID, password hash, submissions, scores. Real names are not stored.

## Money and offline
None.

## Reliability
Biggest fear: failing or queuing during a call. Second: learner code damaging the server.

## Integrations
None at first. AI tasks use a simulated AI service.

## Hosting and team
Owner's Hostinger VPS (4 CPU, 16 GB or more, nothing important on it), Docker, private GitHub repo. Builder: the assistant. Approver: faheem.

## Content and quality bar
- 18 topics from the study guide, plus interface (Postman, Newman), performance (JMeter), web and mobile automation (Selenium, Appium, pytest, Allure) and secret challenges.
- Languages: Python and JavaScript. Interface language: English.
- Hybrid practice: basics in the browser; competition modules in real tools on laptops, uploaded for scoring.
- Sources are in `Literature/`. The competition papers are marked (c) WorldSkills: keep the repo and platform private.

## Out of scope for now
The owner excluded nothing. Delivery is staged.

## Decided by the assistant (owner may change)
| Decision | Why |
|---|---|
| First release (session 2): login, Python unit exercises, score, progress | Smallest useful release |
| Full load runs on laptops; server runs are short and capped | Protects the call |
| Mobile automation runs on laptops; the server checks uploads | No emulator on the VPS (nested virtualisation unverified) |
| Simulated AI service | No per-use cost |

## Open questions
| # | Question | Needed by |
|---|---|---|
| 1 | Can learner laptops run JMeter and an Android emulator? | Performance module |
| 2 | Session days and times | Release 1 |
| 3 | Domain name and VPS access | Release 1 |
| 4 | The first secret-challenge paper (in the marking scheme, not in the folder) | That module |
