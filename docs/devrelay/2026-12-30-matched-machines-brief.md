---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: High
---

# Implementation brief: keep two computers matched

**Goal:** A developer with two computers keeps the second working like the first. They back up the lead computer, then choose on the other one, in a short interview, what to bring over. Today a restore takes everything it can, so a deliberately clean computer would also get every plugin the lead has turned on.

**Scope:**

- **Interview.** `agent-restore` asks about one group at a time: instructions, skills, commands, hooks, settings. Each question names what is new, changed or gone, and gives a recommended answer. It is plain conversation, so it works in any agent. Stopping halfway writes nothing.
- **Restore only the picks.** The script lists what a backup offers in a form any agent can read, and previews and writes only what was picked. Everything a backup can hold belongs to a group, for every agent. `settings.json` is offered in parts. A hook or status line and the script it names are offered as one item.
- **Lead computer and memory.** The other computer remembers which computer it follows and the last answers. They become the recommended answers next time; anything new is asked about.
- **Removals.** An item an earlier restore put here, and that has since gone from the lead, is offered for removal in a question of its own.
- **Plugins.** The lead's plugins are listed by name and marketplace, none picked. Picked ones are installed with the agent's own install command, after a yes that names them.

**Constraints:**

- Unchanged: preview and a yes before any write, copies of replaced files, no secrets, account-synced skills skipped, the limits on someone else's repository, and nothing that runs unasked. A remembered answer is never a yes.
- A restore with no picks behaves as it does now and never removes anything.
- The yes covers exactly what was shown. Today the approval code is only the backup's commit; it must also cover the picks, settings parts and removals.
- A picked settings part changes only that part. Today a restore of the developer's own backup replaces the whole file except the permission rules, so a setting only this computer has is lost. Permission rules and environment values are parts of their own, recommended no; permission rules are offered only where this computer has none.
- A removal needs all of this: the developer's own backup, a record here that a restore put the item here, and no change to it since. It is copied to `~/.agent-sync-backups/` first. Items restored before this feature have no record, so they are never offered.
- Missing from a backup does not always mean deleted: a file is also left out when it looks like it holds a secret or cannot be read. The backup must record what it left out, and those items are never offered for removal. Nor is anything when that record or the agent's whole folder is missing.
- An item edited here since the last restore is shown as such, with "keep mine" recommended.
- Hooks often name their script through `~`, `$HOME` or `$CLAUDE_CONFIG_DIR`. The missing-path check sees only full paths, so pairing must read these too. A script that calls another script is not followed; the interview says so.
- Answers and records stay on each computer and never enter a backup. If the lead's branch is gone, ask again.
- The lead is a default for reading: each computer still writes only its own branch.
- Python standard library and git only, on macOS, Linux and Windows.
- Not in this work: merging changes both ways, scheduled restores, choosing what a backup saves, and splitting Codex's `config.toml`, which is taken whole or not at all.
- Assumed: a hook that names the lead's home folder in full (`/Users/<name>/...`) is rewritten to this computer's agent folder when it points inside the lead's, and the preview shows the change. Today it is dropped when the user names differ.
- Assumed: moving the cleaner setup to the lead is a one-time clean-up by hand there, before its next backup. A restore cannot do it, because "no plugins here" is not something a backup records.
- Assumed: plugins are recommended no on every computer until picked once, since the account may already provide them and the script cannot tell.
- Assumed: removals and plugins are built after the first three scope items, which are useful alone.

**Developer handoff:**

Before merging:

- [x] Confirm that the work computer's settings may be kept in a personal private repository. Confirmed by the developer on 2026-12-30, relayed by another session, for their one work computer only. It is not a yes for work computers in general.

**Acceptance criteria:**

- [ ] Unit test: restoring one picked skill into a fake home changes only that skill, and the preview named only it.
- [ ] Unit test: every kind of file a backup can hold appears in exactly one group.
- [ ] Unit test: picking one part of `settings.json` leaves every other key here as it was, including one the lead does not have.
- [ ] Unit test: a picked hook brings its script, also when the hook names it through `~` or `$HOME`.
- [ ] Unit test: a picked hook that names the lead's home folder in full works under a different user name, and the preview shows the changed path.
- [ ] Unit test: changing the picks after the preview makes the apply stop with nothing written.
- [ ] Unit test: a second restore from the lead offers the remembered answers, marks new items, and writes nothing without a yes.
- [ ] Unit test: a skill restored earlier and then deleted on the lead is offered for removal and copied before it goes.
- [ ] Unit test: no removal is offered for an item edited here, one with no record, or one the lead left out as a possible secret.
- [ ] Unit test: plugins are listed, and none is turned on unless picked.
- [ ] In a scratch Claude Code folder, one picked plugin installs through the agent's own command, and a failed install is reported without undoing the rest.
- [ ] Unit test: a restore with no picks gives the same result as before this change.
- [ ] After release: the interview runs from start to preview in Codex.

**Verification:** With two fake homes, back up the lead, then have a fresh agent session follow the skill on the other: take instructions and one hook, refuse plugins. Change one skill and delete another on the lead, back up again, and repeat. The second home matches the picks and nothing else changed.

**Delivery:** A pull request with tests and updated skills, README and changelog. No backup or restore against real agent folders while building.

**Approval:** Awaiting approval. Over the size limit for a brief (12 build checks, limit 6): decide first whether it becomes a blueprint.
