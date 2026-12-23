---
status: in-progress
branch: feat/offer-issue-after-approval
artifact: 42e1e1a8-86db-42bf-92c8-de5bb1c216df
created: 2026-12-23
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Offer an issue after approval

**View:** [published page](https://claude.ai/artifact/9G1zwbRopLX99hJC8yCQWz)

**Goal:** When a brief or blueprint is approved, the developer is asked whether to create an issue for it, so approved work can be tracked where the team already looks. Today both skills save the record and stop there.

**Scope:**
- **Ask after approval.** Once the record is saved, `implementation-brief` and `implementation-blueprint` ask one question: "Create an issue for this in owner/name?" It says so if that repository is public.
- **Create on yes.** The issue takes the record's title, its goal or objective, its scope or steps, its acceptance criteria as checkboxes, a link to the markdown record, and a link to its artifact page if it has one.
- **Record the answer.** A yes saves `issue: <url>` and a visible issue link under the title. A no saves `issue: none`. Then the view is refreshed.
- **Show progress, close on merge.** When building starts, the issue gets an `in progress` label; it comes off when the record is parked or finished. Every pull request for the record names the issue from the moment it opens: `Refs #<number>` while any step or criterion is open, and `Closes #<number>` once all are ticked.
- **Fall back.** With no way to create an issue, give the title and body ready to paste.

**Constraints:**
- Never create an issue without a yes; approving the document is not one. No answer creates nothing.
- Ask once per record, never when `issue:` is set. If the developer says "approve and build", ask, but start building without waiting.
- Work that started from an existing issue links that issue and skips the question.
- Use the repository's existing in-progress label if it has one, else create `in progress`. If labelling fails, say so and carry on building.
- Use the record's own repository and whatever issue tool the host has. The core rules name no required host or tool.
- The issue is a copy made at approval; the markdown stays the source of truth. Its artifact link is marked "private unless shared", with a note that readers can comment to ask the developer for access, and creating the issue never shares the page.
- The markdown link must open. If the record is not on GitHub yet, show its path, then replace it with a permalink to the pushed commit once it is pushed.
- Non-goals: syncing ticks to the issue, other labels, assignees or project status, one issue per lane or step, and Build Task.

**Acceptance criteria:**
- [ ] Approving a brief, and approving a blueprint, each leads to the question once, after the record is saved; "approve and build" does not wait for the answer.
- [ ] A yes creates one issue in the named repository with the content above, and the record and its view show the link. Its markdown link opens once the record is pushed, and its artifact link opens the right page for the owner.
- [ ] A no saves `issue: none`, and a new session does not ask again; no answer creates nothing.
- [ ] A draft, a revision request, or work that started from an issue never triggers the question.
- [ ] Starting work labels the issue, and parking or finishing removes the label. An open pull request shows on the issue. A finished record's pull request closes the issue on merge; an unfinished one does not. With no issue tool, the developer gets paste-ready text.
- [ ] New regression tests, the full test suite and `validate_marketplace.py` pass; one live run of each skill confirms the question.

**Delivery:** One PR with both skill updates, tests, usage guide, changelog and version bump. The live runs create real issues, so they need your go-ahead first.

**Approval:** Approved 2026-12-23, with the access note added at approval.
