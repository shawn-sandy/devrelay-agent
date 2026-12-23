---
repo: shawn-sandy/devrelay-agent
status: done
created: 2026-12-21
artifact: 53a96175-7db6-4953-9366-3e793fc07b77
---

# Implementation brief: Mark briefs and blueprints done before the PR merges

**View:** [published page](https://claude.ai/artifact/BLC8rgGHT5RPikmv1YnJbg)

**Goal:** A finished brief or blueprint says `done` in the same PR that finishes it, and the PR shows what was checked. Today this depends on the agent remembering: the briefs built in #21 and #23 merged with every criterion ticked but `status: in-progress`, and `brief.py check` gave no warning.

**Scope:**
- **Status follows the ticks.** A Claude Code hook sets `status: done` when an edit ticks the last box of an approved or in-progress record (criteria for a brief; steps and criteria for a blueprint).
- **Check at PR time.** After `gh pr create` or `git push`, the hook finds records changed on the branch, flags any that are fully ticked but not `done` (for example, ticked by a shell command), and lists open boxes. The session ticks those with evidence and leaves the rest open.
- **PR note.** The hook writes the note's text (record, status, count, open items). The session posts it as one PR comment and updates that comment later.
- **Checker warning.** Both `check` commands, and the matching browser views, warn when everything is ticked but the status is not `done`.
- **Cleanup.** Set the two finished briefs from #21 and #23 to `done`.

**Constraints:**
- The hook never ticks a box. In #22, four criteria were left open because they were never run live; auto-ticking would have recorded false passes.
- The hook uses local files and local git only. The session posts the note, so normal permissions apply.
- Reminders never block a push or PR, and do not repeat until the record changes.
- Reuse the existing parsers and folder lookup. Update `sync.md` to match.
- Limits: needs Claude Code with the plugin. A record the branch never touched is not found.
- Non-goals: a GitHub Action, an AI judge that decides whether work passed, and any merge automation.

**Acceptance criteria:**
- [x] Ticking the last box sets `done`; one open box, a `draft` record, or an unrelated markdown file is left unchanged.
- [x] After a simulated `gh pr create`, open boxes on a changed record are listed by name, and the record's ticks are unchanged.
- [x] A second push with no record change gives no output, as does a branch with no records.
- [x] `check` warns on "all ticked, not done" in Python and the browser view, and the two older briefs pass without it.
- [x] Live run with the plugin installed: a test PR contains the `done` status and exactly one note, updated after a second push.
- [x] The full test suite and `validate_marketplace.py` pass.

**Delivery:** One PR with tests, a version bump, a changelog entry and the live-run evidence. Posting to the test PR needs your go-ahead.

**Approval:** Approved 2026-12-21.
