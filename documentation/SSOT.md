# Product rules (single source of truth)
Purpose: what the product does, as testable rules.
Status: draft for Gate 3, 2026-12-30.

Marks: `[OWNER]` decided by the owner, `[ADR-n]` decided in an ADR, `[DESIGN]` the assistant's proposal, `[GUARD]` guardrail.

## Accounts
- A1 Only an admin creates, disables and resets accounts. `[OWNER]`
- A2 A generated password is shown once and stored only as a hash. `[ADR-2]`
- A3 A disabled account cannot sign in and its login sessions end. `[DESIGN]`

## Course
- C1 There are 30 sessions of 40 to 50 minutes, each followed by self-practice. `[OWNER]`
- C2 Languages are Python and JavaScript; the learner chooses where an exercise offers both. `[OWNER]`
- C3 A learner can redo any released exercise at any time. `[DESIGN]`
- C4 The admin releases sessions. A learner sees an unreleased module as a locked card with its title and session only; its lessons, questions and tasks cannot be opened. `[DESIGN]`

## Submission and scoring
- S1 A submission runs on the correct version first. If it fails there, the score is 0 and the output is shown. `[ADR-4]`
- S2 Otherwise the score is the percentage of bugged versions caught, rounded down. `[ADR-4]`
- S3 The best score per exercise counts; all attempts are kept. `[DESIGN]`
- S4 Feedback says how many bugs survived and gives a hint, never the bugged code. `[GUARD]`
- S5 A learner has at most one practice run waiting or running at a time, and one per task in an evaluation. `[DESIGN]`
- S6 A run past its time limit fails with a plain message and does not block the queue. `[ADR-3]`

## Learning and evaluation
- L1 Each exercise follows Learn, Practise, Evaluate. `[OWNER]`
- L4 A module is one topic: concepts and runnable examples, 10 practice questions, 10 unseen evaluation questions. `[OWNER]`
- L2 Each surviving bug gets a clue and an explanation, without any code from the bug. `[OWNER]`
- L3 The trainer sees the time each learner spent on each step. Time counts only while the page is visible and in use. `[DESIGN]`
- E1 Only the trainer creates, starts and closes an evaluation, on exercises never used in practice. `[OWNER]`
- E2 While one is open, learners can reach no lesson or practice page. `[DESIGN]`
- E3 Leaving the tab, window or full screen, and copy or paste, are warned and recorded. The screen is watched on the video call, not by the platform. `[OWNER]`
- E4 Scores stay hidden until the trainer releases them. `[OWNER]`

## Visibility
- V1 A learner sees only their own submissions and scores. There is no leaderboard. `[OWNER]`
- V2 The admin sees everything, including submitted code. `[OWNER]`

## Practice apps
- P1 The admin can reset the shared copy. `[ADR-5]`
- P2 Load tests never target the shared copy. `[GUARD]`
- P3 Practice apps contain made-up data only. `[GUARD]`
