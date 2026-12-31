---
status: done
branch: feat/brief-verification
created: 2026-12-25
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
artifact: 57503d26-54f5-45b9-a731-b5fb68220001
published: 843565f8c094
issue: https://github.com/shawn-sandy/devrelay-agent/issues/84
priority: Medium
difficulty: Small
---

# Implementation brief: Give briefs the Verification section that blueprints have

**View:** [published page](https://claude.ai/artifact/BnM6P7h1Ep75XT55RQ8i8Y)

**Issue:** [#84](https://github.com/shawn-sandy/devrelay-agent/issues/84)

**Goal:** A blueprint has a Verification section that walks the finished result from start to finish. A brief only hides that run in its last acceptance check, where it is easy to miss. Give briefs the same section, so both kinds of spec say plainly how the whole thing will be proven.

**Scope:**

- **The section.** A brief gets `**Verification:**` after Acceptance criteria: one to three sentences, or a few numbered steps, that walk the finished result the way its user would, with at least one check someone else can repeat.
- **The run.** The `Ran:` line goes there, as in a blueprint. The last acceptance check no longer has to be the start-to-finish run, so every check proves one thing.
- **The check.** A new brief with no Verification, or an empty one, is an error, as it is for a blueprint. Older briefs get no new error or warning.
- **The page.** The brief's page shows Verification between the checks and Delivery, and its build prompt tells the builder to run it.
- **From brief to blueprint.** When a brief becomes a blueprint, its Verification carries over word for word.

**Constraints:**

- Before this change, a brief that had a Verification section lost it on the page: the check passed, but the text was not shown.
- Version 0.19 already asks for this run and its `Ran:` line. This moves it to its own section and does not add a second run.
- It is text, not a checkbox: no new list, status or progress bar, as agreed in issue 79.
- "New" means created on or after 2026-12-26, the day after this was built, so briefs already drafted under 0.19 stay valid. Older briefs with the run as their last check stay valid.
- The section counts toward the 200-line limit, but not toward the limit of 6 build checks.
- The Python check and the page code must give the same answers. The hook, shared references, changelog, usage guide and version change with them.
- Not included: changes to the blueprint format, or rewriting existing briefs.

**Acceptance criteria:**

- [x] A new brief without Verification fails the check, and the same brief with it passes, in both the script and the page code, shown by tests that fail before the change.
- [x] Every existing brief in `docs/devrelay/` gives the same result as before, shown by comparing the check's output before and after.
- [x] A `Ran:` line under Verification lets the hook set `built`, and without one it does not, shown by the hook's tests.
- [x] The page shows the section in the right place in light, dark and phone width, shown by screenshots.
- [x] The full test suite and `validate_marketplace.py` pass.
- [x] The walk under Verification was run once with this branch's skill, and its `Ran:` line says what it showed.
- [x] After release: a fresh session, asked only for a brief, drafts one that has a Verification section.
  Confirmed by the developer on 2026-12-31; this walk was not run by the agent that ticked it. Seen without changing anything: `2026-12-31-enforce-gap-review-brief.md`, created after this shipped, has a Verification section. The record does not show how its session was asked.

**Verification:** In a scratch repository, with this branch's skill:

1. Draft a small brief. It has a Verification section without being asked for one.
2. Delete that section and run the check. It fails and names Verification. Put it back and it passes.
3. Approve and build the brief, tick its checks, and try to finish without a `Ran:` line. It does not become `built`.
4. Do its Verification walk and add the `Ran:` line. It becomes `built` by itself, and its page shows the section and what was run.

Ran: in a scratch repository with a small `greet.py`, using this branch's skill text, scripts and hook. The check failed without the section and passed with it. With every check ticked the hook left the brief `in-progress` and asked for the run; after the `Ran:` line it set the status by itself, to `done`, because nothing else was open. The page showed the section and the run in light, dark and phone width, with no errors. The brief was dated 2026-12-26 so the new rule applied. The session that built this also drafted it, and the hook was started by a script, so drafting in a fresh session is the check after release.

**Delivery:** One pull request to DevRelay with test output, screenshots and the live run. Merging and updating the installed plugin each need a separate yes.

**Approval:** Approved by Shawn on 25 December 2026, with an issue.
