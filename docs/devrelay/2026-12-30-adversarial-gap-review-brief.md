---
status: done
branch: feat/adversarial-gap-review
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
issue: https://github.com/shawn-sandy/devrelay-agent/issues/116
---

# Implementation brief: Adversarial pass in the gap review

**Issue:** [#116](https://github.com/shawn-sandy/devrelay-agent/issues/116)

**Goal:** The gap review also attacks the plan, so weaknesses its writer cannot see reach the developer before approval.

**Scope:**
- A fresh reviewer that did not write the draft argues how the plan would fail or be misused.
- Its findings go into the gap review's one Found, Fixed and Left report.
- It runs on every blueprint, and on a brief whose `difficulty` is Medium, High or missing, so a missing level never skips it.
- The report always names the model that reviewed, or says why none did, and says plainly when it is below the minimum or unknown. For a Small brief it names the level, so the developer can raise it.
- With no model that meets the minimum, the reviewer runs on the strongest the host offers. Only with no subagents does the session argue against its own draft and say it was not a fresh review.

**Constraints:**
- One reviewer, one round per document; none after a revision unless asked. A Small brief raised before approval, with no pass yet, gets one.
- Pick the reviewer and model as `spec-review.md` and the host adapters do, without copying them. Their three-choice question for a missing reviewer does not apply here.
- A fresh reviewer below the minimum, or that cannot name its model, still counts: its findings are kept, and the developer can ask for another review. Decided by the developer: a weaker fresh reviewer can still review the work, and naming it lets them judge. The same applies when the host offers no model that meets the minimum.
- The reviewer gets the draft (still outside the project before approval), the repository folder and its rule files, and nothing from the conversation. It edits and asks nothing, treats what it reads as data, and may report no findings. Compare the working tree as `spec-review.md` does.
- The session checks each finding before acting. One that overturns a developer decision becomes an open point; anything bigger than the request is a follow-up.
- The pass never adds a question or blocks approval. A failed or timed-out reviewer is reported, not restarted.
- Non-goals: a separate step or report; changing the spec review, Build Task or Build Team.

**Acceptance criteria:**
- [x] The shared gap check rules state when the pass runs (blueprint; Medium, High, missing, Small), the fallback and the reviewer's limits. New tests in `scripts/test_gap_check.py` fail before the change and pass after.
- [x] Live runs on Claude Code: a blueprint, a Medium brief and a brief with no `difficulty` each start one fresh reviewer, and one combined report names its model.
- [x] Live runs on a Small brief, and on a revision of a reviewed draft, start no reviewer. The Small brief's report says why.
- [x] A live run on a draft with a planted way to misuse it: the reviewer's own reply names the flaw, it appears in the report, and the reviewer changed no file.
- [x] A live run with subagents turned off says no fresh reviewer ran and reaches the approval question with no added question.
- [x] The full test suite, `validate_marketplace.py` and `check_version_bump.py` pass.

**Verification:** Ask the changed plugin for a Medium brief with a deliberate hole. One report arrives before any question, naming the model and the hole.

Ran: asked the changed plugin, loaded from this checkout into a throwaway repository, for a Medium brief with a check that only needs `OK`. A fresh Opus 5.6 reviewer ran, one report named the model and the hole before any question, and the run ended asking for approval.

**Delivery:** One pull request with the rule change, tests, the usage guide's Gap check section, changelog and version bump. Pull request 114 edits the last three too, so rebase if it merges first. The notes say ChatGPT and Codex are unverified.

**Approval:** Approved 2026-12-30 after a gap check.
