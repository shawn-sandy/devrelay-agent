---
status: approved
created: 2026-12-31
updated: 2027-01-01
repo: shawn-sandy/devrelay-agent
due: 2027-01-19
issue: https://github.com/shawn-sandy/devrelay-agent/issues/126
artifact: e55d9d35-eca8-428b-a8e9-a2d16532878c
published: 4283aa0f2625
priority: Medium
difficulty: Medium
---

# Implementation brief: Issues by default, and due-today briefs start at once

**View:** [published page](https://claude.ai/artifact/VKjkKrNpSbkLY9uGVNWBvB)

**Issue:** [#126](https://github.com/shawn-sandy/devrelay-agent/issues/126)

**Goal:** Track every approved brief and blueprint with an issue unless the developer says "no issue", and start a brief due today as soon as it is approved.

**Scope:**

- **The approval question** offers "Approve" or "Request changes", not the issue. It says an issue will be created in owner/name at the suggested priority unless they say "no issue", that only the spec file is pushed, and that anyone can read both in a public repository (or that visibility cannot be told).
- **Approval creates it.** Any clear yes pushes the file and creates the issue without asking whether to; the check and hook messages about a missing `issue:` follow.
- **Saying no,** in the request or up to approval ("Approve only" still counts), saves `issue: none` as soon as there is a record and pushes nothing. Asking for an issue later still works.
- **Due today starts now.** Once such a brief is approved, this session builds it without asking, or a new session does if this one has unfinished changes or an open pull request for other work. The approval question says so.
- **A security fix is tracked privately.** For an unfixed vulnerability in a public repository, approval creates a draft GitHub security advisory holding what is needed to fix it, and no public issue. The approval question says so.

**Constraints:**

- Nothing is pushed, created or built before approval. Merging needs its own approval.
- Open Before starting tasks are still asked for first.
- "Not yet" at approval still approves and creates the issue; only the build waits.
- A new session must be able to read the brief, pushed or not, and work on its branch.
- Limit: an agent cannot wait for a free session. If none can be started, say the work has not started and why.
- The issue is created without asking only at the approval that announced it. A later session that finds an approved record with no `issue:` asks once.
- Unchanged: existing `issue:` or source issue, the duplicate-title question, one issue per blueprint part, priority, issue content, push safeguards and fallbacks.
- Decided by the developer: blueprints get issues by default too.
- Decided by the developer: a vulnerability goes to a private advisory, so it gets fixed. Its spec and fix never go to a public branch or pull request. The fix uses the advisory's temporary private fork: no CI there, and only an admin can merge.
- Creating an advisory needs admin or security manager rights. Without them, send a private vulnerability report if the repository accepts them, or else hand over the text to send privately and say it is not tracked.
- When unsure whether something is a vulnerability, ask before pushing.
- Assumed: "no issue" skips the advisory too.
- Decided by the developer, for now: when the due date has passed at approval, ask before starting.
- Decided by the developer: a blueprint due today is not started by itself; ask first.
- Pull request 29 and issue 121 touch the same skills; rebase as needed.

**Developer handoff:**

Before merging:

- [ ] Name a public test repository on GitHub, where you are admin, for a real issue and a made-up advisory.

**Acceptance criteria:**

- [ ] The skills, `issue.md`, usage guide and README offer no issue choice, and the question carries the whole notice. (tests)
- [ ] A clear yes creates one issue, and neither the skills nor the check or hook message asks whether to. (tests, walk)
- [ ] "No issue" or "Approve only" saves `issue: none` and pushes nothing; neither that, no approval nor an unannounced older record creates an issue unasked, even in a later session. (tests, walk)
- [ ] A vulnerability brief ends with a draft advisory, a private report or text to send privately, and never a public push, issue or pull request. (tests, walk)
- [ ] An approved brief due today starts here, or in a new session when busy, or says it has not started; a past due date, or a blueprint due today, asks first, and otherwise nothing starts. (tests, walk)
- [ ] The full test suite, `validate_marketplace.py` and `check_version_bump.py` pass.

**Verification:** In the test repository, approve a small brief with "approved": one issue links to the pushed file. Approve a second, due today, with "no issue": nothing is pushed and the build starts. Approve a third, due today, while that work is unfinished: a new session builds it, or the agent says why not. Approve a made-up vulnerability fix: a draft advisory appears and nothing public changes.

**Delivery:** One pull request with updated tests, usage guide, changelog and version bump.

**Approval:** Approved 2026-12-31, with an issue, after a gap review by a fresh reviewer (Claude Opus 5.6). The advisory and ask-first rules were added after that review.
