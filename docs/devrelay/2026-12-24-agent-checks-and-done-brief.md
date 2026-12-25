---
status: in-progress
branch: claude/agent-checks-and-done-431c41
artifact: de4a17b3-369a-4049-94a2-1bbf316c4c6b
published: 90d2e15d0104
issue: https://github.com/shawn-sandy/devrelay-agent/issues/79
created: 2026-12-24
updated: 2026-12-24
repo: shawn-sandy/devrelay-agent
priority: High
difficulty: Medium
---

# Implementation brief: run every acceptance check, and let built mean the coding is done

**View:** [published page](https://claude.ai/artifact/UT4GEstJ5Ua4rvUctnhQJe)

**Issue:** [#79](https://github.com/shawn-sandy/devrelay-agent/issues/79)

**Goal:** Briefs and blueprints merge with acceptance checks nobody ran, and stay in progress while they wait on the developer. Make the agent run its own checks, and add "built" for finished coding, so waiting on a release or on the developer never blocks it and the status can be trusted.

**Scope:**
- **The agent's checks.** In the brief and blueprint skills, settle how the agent will run each acceptance check while drafting. A check only a person can make goes under Developer handoff. Before a pull request opens, the agent tries every open check that can run before release. One it cannot finish stays open with a `Blocked:` line saying what it tried and what stopped it. "Not run yet" or "needs the app" is not a reason.
- **Checks that need the release.** A check that only works on the installed version starts with `After release:`. It never holds back a merge. The merge reminder names it afterwards, and the agent runs it once the developer says the update is in.
- **Built, then done.** A record is `built` when every build check, and every step of a blueprint, is ticked: coding is finished and it can merge. It is `done` when everything is ticked, including `After release:` checks and the developer's tasks. The page shows three lists, Build checks, After release and Yours. One progress bar covers the build, with the rest counted beside it: "Built, 2 after release, 2 waiting on you". Each check covers one thing, and the size limit counts build checks only.
- **Merging unfinished work.** Before a merge, the agent names every open build check with its reason, and every open Before merging task. The other open items are listed for information. It merges only when the developer, having seen that list, says to merge anyway. The record notes what was accepted and the date.
- **The issue is part of the approval.** Both skills ask "Approve and create an issue", "Approve only" or "Request changes" in one question. The check and the hook warn, without blocking, about an approved record with no `issue:` key, if it was created on or after 2026-12-25.
- **The finished result is run once.** Each build check says how it will be proven. Before a record is `built`, the agent runs the result from start to finish and notes what it ran and saw in a `Ran:` line. If it cannot, the check stays open with a `Blocked:` line. There is no new list, status or bar.
- **The devlog flags it.** The devlog skill shows the same for each brief and blueprint: Built or Done, progress on the build checks, then counts such as "2 after release, 2 waiting on you". A built one's next step is its first open After release check or developer task. One merged with build checks open reads "Merged with 22 checks open", with the first open check as its next step. Older records without `built` still read correctly.

**Constraints:**
- The devlog change is a separate, small pull request in the devlog's own repository, built after the DevRelay one has merged. The devlog stays read only and adds no new sources.
- Both skills, their shared references, the check scripts, the page code and the completion hook change together, with the changelog, usage guide and a version bump.
- The progress bar already leaves developer tasks out. Keep that, and add no second bar.
- A box is still ticked only on evidence, and a developer task only when the developer confirms it.
- A record is never `done` with an open acceptance check, including an `After release:` one.
- Older records stay valid without edits. A `done` one with open developer tasks gets a warning, not an error.
- Not included: running the checks already left open in older records, and the plan hub's own layout.
- Open pull request #72 also edits the blueprint skill, README and changelog; build on it if it has merged.
- Accepting an unfinished build check allows that merge only. The box stays open and the record stays in progress until the check passes.
- A yes given before the list was shown, or passed on by another session, does not count as accepting it.

**Acceptance criteria:**
- [x] Tests that fail before the change pass after it: the script, the page code and the hook give a brief and a blueprint `built` when the build is ticked and something else is open, and `done` only when nothing is. An open build check blocks both.
- [x] Before a pull request, the hook names each open build check without a `Blocked:` line. Before a merge, it asks only about open build checks and tasks due by then, and lists the rest for information; a no leaves the pull request unmerged. After a merge, the reminder names the `After release:` checks.
- [x] Live, using this branch's skills: a drafted brief with one check only a person can make puts it under Developer handoff. A build then runs its other checks, or writes a specific `Blocked:` line.
- [x] Rendered in a browser, a built brief shows its three lists, one full progress bar and "Built, 3 after release, 2 waiting on you", in light, dark and phone width.
- [x] The approval question in both skills offers the issue, and a new approved record with no `issue:` key, or a new built one with no `Ran:` line, gets a warning from the check, the page and the hook. A record created before 2026-12-25 gets neither.
- [ ] A devlog made for 2026-12-24 shows an earlier blueprint as merged with its real number of open build checks, and a `built` brief with its progress and what it still waits for. Older records and earlier days read as before.
  Blocked: this is the devlog change, a second pull request that starts once the DevRelay one has merged, so there is nothing to run yet.
- [x] The full test suite and `validate_marketplace.py` pass, and every existing record gives no new errors.
  Ran: the brief skill from this branch drafted a real brief in a scratch repository. It asked the joint approval and issue question, and its last check was a start-to-finish run.

**Delivery:** Two pull requests, DevRelay first, with test output, live-check evidence and page screenshots. Merging and updating the installed plugin each need a separate yes.

**Approval:** Approved 2026-12-24. The `built` status, the three lists, the drafting rules, the joint issue question and the start-to-finish run were added and agreed on 2026-12-24, before the pull request.
