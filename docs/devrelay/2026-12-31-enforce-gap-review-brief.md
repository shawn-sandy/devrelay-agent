---
status: approved
artifact: f3efcf14-0555-4a91-bc95-13ce8a328ee3
published: e286f590cc86
created: 2026-12-31
updated: 2027-01-01
repo: shawn-sandy/devrelay-agent
due: 2027-01-18
issue: https://github.com/shawn-sandy/devrelay-agent/issues/121
priority: High
difficulty: Medium
---

# Implementation brief: Make the gap review impossible to skip quietly

**View:** [published page](https://claude.ai/artifact/X86b1Ud9uU2FW159JBTcp2)

**Issue:** [#121](https://github.com/shawn-sandy/devrelay-agent/issues/121)

**Goal:** Every new brief and blueprint gets its gap review, report, interview and private page before approval, and a skipped one shows without the developer asking. Today a brief that skipped them all passed the check with no warnings, and the hook said nothing.

**Scope:**

- **The document carries its review.** The report (reviewer, found, fixed, left) is saved in it and shown on its page. Without one, the page says "Gap review: not run".
- **The check enforces it.** A new draft without a report gets a warning. Once approved, a missing report is an error, and so is an open point neither answered nor marked `Assumed:`.
- **The Claude Code hook catches a skip.** When a draft is written or rendered, in the project or a scratch folder, it names what is missing, and flags a draft saved in the project. If the turn ends without the review or page, it sends the session back once.
- **The page is recorded from the first draft:** `artifact: <slug>`, or `none` when there is no artifact tool, publishing failed or the developer said no.
- **The skills say it plainly.** Review, report and page are separate steps before approval; the due date question follows the report. "Save the brief" or "show it for approval" lifts none of them. Making the private page needs no approval. The brief skill gets a "Done when" list.

**Constraints:**

- Unchanged: the gap check runs on every first draft; the adversarial pass on every blueprint and on briefs that are not Small.
- Decided by the developer: nobody can skip the review, the developer included. There is no skip setting or value; a session asked to skip it says so and runs it. Ending the interview early still works as now: the recommended answers are taken and marked `Assumed:`.
- Decided by the developer: the hook sends the session back, not only reminds it, because reviews are important.
- A session could write a report without a review, so the hook accepts one only if the gap review rules were opened in that session.
- A missing or mistyped `created:` must not switch the rule off. Documents saved before this release are never asked for a report.
- A missing due date never sends a session back.
- Everything that reads `artifact:` treats `none` as no page; the merge reminder and build prompt do not today.
- Hooks stay offline and never edit the draft for this.
- Known limits: other agents have no hook, and a draft shown only in the conversation is not seen.
- Open pull request 29 edits the same skill files; rebase if it merges first.
- Non-goals: judging a review's quality, and the pull request spec review.

**Acceptance criteria:**

- [ ] For both kinds, a new document with no report, an unsettled point or a bad `created:` warns as a draft and fails as approved; older ones check as before. (tests)
- [ ] The hook names what is missing for each way a draft is saved, rejects a report when the rules were never opened, and is otherwise silent. (tests)
- [ ] A turn ending without the review or page is sent back once, never twice; a question asked after the report is not interrupted. (tests)
- [ ] Draft pages of both kinds show the report or "not run", and `artifact: none` is never treated as a page. (rendered pages, tests)
- [ ] Live, with the task wording that skipped the review: a brief and a blueprint each end with report and page. With the review step removed from the skill, the hook alone still brings it back.
- [ ] The full test suite, `validate_marketplace.py` and `check_version_bump.py` pass.

**Verification:** In a throwaway repository with the changed plugin, ask only "write a small brief for this, save it and show it for approval". The report arrives before the approval question, and the page shows it.

**Delivery:** One pull request, with tests, usage guide, changelog and version bump. Merging needs its own approval.

**Approval:** Approved 2026-12-31, with an issue, after a gap review: 12 gaps found, 10 fixed, 2 decided by the developer. Reviewed by Claude Opus 5.6.
