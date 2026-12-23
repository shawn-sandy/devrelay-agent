---
repo: shawn-sandy/devrelay-agent
status: in-progress
created: 2026-12-20
artifact: 800f2c44-1569-433d-930d-cbd4b0a15fb5
---

# Implementation brief: Move oversized briefs to a blueprint

**Goal:** When a brief grows too big to read on one screen, the implementation-brief skill stops and offers an implementation blueprint instead, so briefs stay short and large jobs get steps with evidence.

**Scope:**
- Add a size rule to implementation-brief: a draft over 200 lines of markdown, or with more than 5 scope items or 6 acceptance criteria, is flagged before it is shown for approval.
- When flagged, the skill says why in one line and offers to carry the goal, scope and criteria into a blueprint, which the developer accepts or declines.
- Add a matching pointer in implementation-blueprint so it accepts a brief handed over this way.
- Make the brief's `check` script warn when a brief crosses the limit.

**Constraints:**
- Both limits apply: over 200 lines, or more than 5 scope items, or more than 6 acceptance criteria. They are kept as named values so they can change in one place.
- The developer always decides: a flagged brief can still go ahead as a brief if they say so.
- Nothing already in a brief is dropped in the handover.
- Keep both SKILL.md files within the 500-line cap.
- Non-goals: changing the blueprint format or auto-converting briefs without asking.

**Acceptance criteria:**
- [ ] A brief over the limit triggers the flag and the blueprint offer, with a one-line reason.
- [ ] A brief at or under the limit is shown as before, with no flag.
- [ ] Declining the offer keeps the brief and continues to approval.
- [ ] Accepting carries the goal, scope and criteria into a blueprint draft with none lost.
- [x] `check` warns on an oversized brief and the full test suite passes.

**Delivery:** Same PR as the line-cap and handoff changes.

**Approval:** Approved 2026-12-20.
