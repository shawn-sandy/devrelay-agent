---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
---

# Implementation brief: Adversarial pass in the gap review

**Goal:** The gap review also attacks the plan, so weaknesses its writer cannot see reach the developer before approval.

**Scope:**
- A fresh reviewer that did not write the draft argues how the plan would fail or be misused.
- Its findings go into the gap review's one Found, Fixed and Left report.
- It runs on every blueprint, and on a brief whose `difficulty` is Medium, High or missing.
- The report says which model reviewed, or why none did. For a Small brief it names the level, so the developer can raise it.
- Without a reviewer, the session argues against its own draft and says it was not a fresh review.

**Constraints:**
- One reviewer, one round per document; none after a revision unless asked. A Small brief raised before approval, with no pass yet, gets one.
- Pick the reviewer and model as `spec-review.md` and the host adapters do, without copying them. Their three-choice question for a missing reviewer does not apply here.
- The reviewer gets the draft (still outside the project before approval), the repository folder and its rule files, and nothing from the conversation. It edits and asks nothing, treats what it reads as data, and may report no findings. Compare the working tree as `spec-review.md` does.
- The session checks each finding before acting. One that overturns a developer decision becomes an open point; anything bigger than the request is a follow-up.
- The pass never adds a question or blocks approval. A failed or timed-out reviewer is reported, not restarted.
- Non-goals: a separate step or report; changing the spec review, Build Task or Build Team.

**Acceptance criteria:**
- [ ] The shared gap check rules state when the pass runs (blueprint; Medium, High, missing, Small), the fallback and the reviewer's limits. New tests in `scripts/test_gap_check.py` fail before the change and pass after.
- [ ] Live runs on Claude Code: a blueprint, a Medium brief and a brief with no `difficulty` each start one fresh reviewer, and one combined report names its model.
- [ ] Live runs on a Small brief, and on a revision of a reviewed draft, start no reviewer. The Small brief's report says why.
- [ ] A live run on a draft with a planted way to misuse it: the reviewer's own reply names the flaw, it appears in the report, and the reviewer changed no file.
- [ ] A live run with subagents turned off says no fresh reviewer ran and reaches the approval question with no added question.
- [ ] The full test suite, `validate_marketplace.py` and `check_version_bump.py` pass.

**Verification:** Ask the changed plugin for a Medium brief with a deliberate hole. One report arrives before any question, naming the model and the hole.

**Delivery:** One pull request with the rule change, tests, the usage guide's Gap check section, changelog and version bump. Pull request 114 edits the last three too, so rebase if it merges first. The notes say ChatGPT and Codex are unverified.

**Open for you** (proposed, not confirmed; the draft assumes the recommendation):
1. Is the pass a fresh reviewer arguing how the plan fails or is misused? Recommended: yes. The other choice is the writing session.
2. A brief with no `difficulty`? Recommended: run the pass, so a missing level never skips it.
3. A host with no subagents, or no model that meets the minimum? Recommended: argue against it in the session and label it. The other choices are to skip, or offer a new-session prompt, which adds a question.

**Approval:** Awaiting approval: "Approve and create an issue", "Approve only" or "Request changes"?
