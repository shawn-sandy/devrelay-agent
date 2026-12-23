---
repo: shawn-sandy/devrelay-agent
status: done
created: 2026-12-20
artifact: da76bf21-fabb-40f3-9625-2fa8b60bdbed
---

# Implementation brief: Automatic handoff between build-task and build-team

**Goal:** When a build request is the wrong size for the skill that picked it up, the job moves to the right skill automatically instead of stopping at a suggestion.

**Scope:**
- Build-team hands a single-component or small-fix job to build-task, using the spec it has already taken stock of.
- Build-task hands a multi-part job (several independent parts, a prototype split into regions, or work that benefits from parallel workers) to build-team.
- The handoff carries the request and the findings so far, so the second skill does not start over.
- Each skill states the handoff in one line, so the developer sees which skill is now running and why.

**Constraints:**
- Each skill's existing approval gate still applies before anything is built, and the handoff does not skip it.
- No change to how either skill builds once it has the job.
- A job is handed over at most once, so the two skills cannot bounce it back and forth.
- Keep each SKILL.md within the 500-line cap, with detail in a reference file if needed.
- Non-goals: changing the sizing criteria or adding a third skill.

**Acceptance criteria:**
- [x] A small request sent to build-team ends up running in build-task, with one line saying why.
- [x] A multi-part request sent to build-task ends up running in build-team, with one line saying why.
- [x] A handed-over job is not handed back, so a borderline job runs in the second skill.
- [x] The approval gate still comes before any build after a handoff.
- [x] The full test suite passes and both skills stay at or under 500 lines.

**Delivery:** Same PR as the line-cap change, with an example run for each handoff direction.

**Approval:** Approved 2026-12-20.
