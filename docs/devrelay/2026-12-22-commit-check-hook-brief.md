---
status: in-progress
branch: feat/commit-check-hook
artifact: 16846fa2-a7ee-4809-8ef2-1c944c5398a4
created: 2026-12-22
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Check briefs and blueprints on every commit

**View:** [published page](https://claude.ai/artifact/3nGitErxnFindo3Ube9aGB)

**Goal:** A brief or blueprint is checked off as its work lands, and nobody merges unfinished work without knowing. Today's hook (`completion.py`, 0.6.1) is silent on commits, merges, connector pull requests, records the branch did not edit, and records with no acceptance criteria.

**Scope:**
- **Link the right record.** Naming a record in a prompt (file path or artifact link) notes it for that session. The first code commit then writes `branch: <name>` and `status: in-progress`. If the branch already has a record, or several were named, the session asks. If none was named but some are active, it asks too.
- **Every code commit.** The hook gives the session the linked record's open steps and criteria with the files just committed. The session ticks what it has evidence for.
- **Pull request.** The hook warns the user what is still open, without stopping it.
- **Merge.** If a linked record has open items, the hook pauses and asks the user. Unlinked active records only get a warning.
- **Bad records.** Linked records with no acceptance criteria, or marked `done` with open boxes, count as unfinished.

**Constraints:**
- Extend the one hook script and reuse its parsers. No AI calls or network. The hook never ticks a box.
- Linked means the record names the branch, or the branch edited it and it is `in-progress` or `done`. Writing a brief does not link it: drafts and approved, unstarted records never pause a merge and get at most a "not started" note.
- A link ends when the record is finished, or the user parks or switches it (the session removes `branch:`). On the default branch a link lasts for the session only.
- Stay quiet on branches that only change records, and on commits that only tick boxes, unless criteria are missing.
- Cover `gh` (including environment prefixes and auto-merge) and GitHub connector tools.
- Known limits: Claude Code only; merges clicked on GitHub are not seen; the hook checks the checked-out branch and names it, so merging another pull request can check the wrong one; renaming a branch breaks its link; artifact links not saved in the record are matched by the session; unattended runs refuse a paused merge.
- Non-goals: a GitHub Action, or an AI judge of whether work passed.

**Acceptance criteria:**
- [x] Naming a record by path or artifact link, then committing code, links that record only; a prompt alone changes no file, and a second record or several named records produce a question.
- [x] A code commit lists the linked record's open items and changes no ticks; tick-only commits and record-only branches are silent.
- [x] With open items, opening a pull request warns the user and merging asks first, through `gh` and a connector; a finished record causes neither.
- [x] Records with no criteria, or `done` with open boxes, are treated as unfinished.
- [x] Unlinked, unstarted, parked and other-branch records never pause a merge.
- [ ] The full test suite and `validate_marketplace.py` pass, and a live Claude Code run shows a link, a tick and a paused merge.

**Delivery:** One PR with the hook, updated skill instructions, tests, version bump and changelog. The live run needs the user's own Claude Code session, so its criterion stays open until then.

**Approval:** Approved 2026-12-22.
