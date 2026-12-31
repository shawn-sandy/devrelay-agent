---
status: draft
type: feature
part: 2 of 2
priority: Medium
difficulty: High
created: 2026-12-30
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
---

# Blueprint: carry removals over and offer the lead's plugins

## Objective

A developer who follows a lead computer can also let go of what they deleted there, and pick from its plugins, without losing anything they still use. Done when: a skill deleted on the lead is offered for removal on the other computer and goes only after a yes, with a copy kept, while the lead's plugins are listed and none is turned on unless picked.

## Parts

- **Part 1:** The interview, restoring only the picks, and a lead computer with remembered answers, in `docs/devrelay/2026-12-30-matched-machines-part-1-blueprint.md`.
- **Part 2:** Removals and plugins (this part). Waits for part 1.

## Context

Restore deletes nothing today, so two computers drift apart as the lead is tidied. Removing is the riskiest thing this script would do. The main danger is taking "not in the backup" for "deleted": a file is also left out when it looks like it holds a secret or cannot be read, and before part 1 that list was printed but not saved.

Must not change:

- Preview and a yes before any write, no secrets, account-synced skills skipped, the limits on someone else's repository, and nothing that runs unasked. A remembered answer is never a yes.
- A restore with no picks never removes anything and installs nothing.
- Python standard library and git only, on macOS, Linux and Windows. Installing a plugin also needs the `claude` command.

Part 1 provides the item list, the picks file, the approval code, the sealed practice runner, the names of left-out files and the agent folders in each backup, and `~/.agent-sync-restored.json`, the record of what a restore put here. That record also holds items from a restore that failed halfway, and only those that were copied.

**Other work in the same files:** as in part 1. Rebase before building, before the practice run and before the release files, and take the next free version.

## Decisions

- Decided by the developer on 2026-12-30: a locally installed plugin is installed only once picked, and is recommended no until then. The developer means to avoid local plugins and rely on account plugins, which sync by themselves. The interview therefore asks about plugins last, in one question that a single no answers.
- Decided by the developer on 2026-12-30: a hook that names the lead's home folder in full (`/Users/<name>/...`) is rewritten to this computer's agent folder when it points inside the lead's, and the preview shows the change. Part 1 builds this; removals compare the rewritten hook.
- Decided by the developer on 2026-12-30: moving the cleaner setup to the lead is a one-time clean-up by hand there, before its next backup. A restore cannot do it, because "no plugins here" is not something a backup records.
- A removal needs all of this: the developer's own backup, a record here that a restore from that same lead put the item here, and no change to it since. Items restored before part 1 have no record, so they are never offered.
- The backup also saves the names of its account-synced skills. Part 1 already saves the names of what it left out and which agent folders it found. An item named in either list is never offered for removal. Nor is anything when that information or the agent's whole folder is missing, as in a backup made by an older version, part 1's included.
- Only what the restore put here goes. Files added to a skill folder here stay, and so does the folder. A link is never removed or followed.
- The same rules hold for one file that is gone from a skill the lead still has. It is offered by its own name.
- `reference/my-skills.md` is never offered for removal, because it describes this computer.
- A hook is recognised as in part 1. When the match is not clear, it is not offered for removal. An unreadable record file means no removal offer at all.
- A hook and its script go together or not at all, except that a shared script stays, as below.
- A script stays while any hook or command setting that remains here names it.
- Removals are a question of their own that lists every item by name. "Remove" is recommended, except when more than half of the recorded items would go: then "keep" is, with the reason, because the lead may have been reset. A kept item is remembered, and keeping it is recommended next time.
- Each item is copied to `~/.agent-sync-backups/` and the copy is checked before the item goes. If copying fails, it stays.
- A removed settings part or hook takes out only that part or hook.
- The script runs the plugin installs, after the files are written, with the agent's own command: `claude plugin install NAME --marketplace SOURCE`. A marketplace the settings give no address for is named as `NAME@MARKETPLACE` instead. It passes arguments without a shell and checks names and addresses first. The preview shows each command, and the approval code covers them.
- It never passes `--yes` or `--accept-command`. A plugin whose marketplace wants to run a command to install it is reported, to be installed by hand.
- Only plugins turned on in the lead's `settings.json` are listed. One that is installed here already is marked. One from a folder on the lead is named as not installable here. Part 1's `pluginConfigs` stays out: plugins are set up by hand, because those values can be private.
- Codex plugins are named only, because no install command for them was checked.

## Files

- plugins/devrelay/skills/agent-sync/scripts/agent_sync.py (modified) — what a backup records, removals and plugin installs
- plugins/devrelay/skills/agent-restore/SKILL.md (modified) — "No local file is deleted" becomes the removal rules
- plugins/devrelay/skills/agent-restore/references/interview.md (modified) — the removal and plugin questions
- plugins/devrelay/skills/agent-sync/SKILL.md (modified) — what the backup records
- scripts/practice_restore.py (modified) — a stand-in `claude`, and the scratch folder for step 6
- scripts/test_agent_sync.py (modified) — tests, with a stand-in `claude` command
- README.md, docs/usage-guide.md, CHANGELOG.md, plugins/devrelay/.claude-plugin/plugin.json (modified) — release notes and version; the README also says restore deletes nothing

## Steps

1. Rebase onto `origin/main`, compare this plan with what part 1 delivered, then save the names of the account-synced skills in the backup's marker. Why: "a backup made before this version leads to no removal offer"; without the names, such a skill looks deleted. Verify: tests find the names, a second unchanged backup adds no commit, and a shared copy holds none of it.
2. Mark items as gone in `--list` when every condition under Decisions holds. Why: "a skill restored earlier and then deleted on the lead is offered for removal". Verify: tests cover each condition alone, including an older backup, a left-out file, a missing agent folder, an unreadable record, an unclear hook match, a skill that became account-synced, one file gone from a skill that stays, and a script another hook uses.
3. Accept removals in the picks file and carry them out after a checked copy. Why: "copied before it goes"; this is the riskiest step. Verify: tests compare the whole fake home; an added file, a link, and an item whose copy failed all stay, and a change after the preview stops the apply.
4. List the lead's plugins in `--list`, and install the picked ones after the files are written. Why: "plugins are listed, and none is turned on unless picked". Verify: with a stand-in `claude`, tests check the exact arguments, a name that looks like an option, a failed install, and no `claude` command at all.
5. Add the removal and plugin questions to `interview.md`, and correct both skills. Why: the objective; the removal question must stand apart from the others. Verify: no skill text still says that restore never deletes, and `validate_marketplace.py` passes.
6. Install one public plugin through the script into a scratch Claude Code folder, set with `CLAUDE_CONFIG_DIR`. Why: "one picked plugin installs through the agent's own command"; a stand-in cannot prove that. Verify: a check that the folder is inside the practice folder passes before the install; `claude plugin list --json` there shows the plugin, and the real folder's plugin list is the same as before.
7. Rebase again, rerun the tests, then do the walk under Verification with a fresh agent session, through part 1's practice runner only. Why: it proves both parts together. Verify: the second home matches the picks; note the run in a `Ran:` line.
8. Rebase, then update the version, changelog, README and usage guide. Why: "ship gates pass". Verify: the commands in that criterion exit 0.

## Acceptance Criteria

- [ ] Unit test: a skill restored earlier and then deleted on the lead is offered for removal and copied before it goes.
- [ ] Unit test: no removal is offered for an item edited here, one with no record, or one the lead left out as a possible secret.
- [ ] Unit test: plugins are listed, and none is turned on unless picked.
- [ ] In a scratch Claude Code folder, one picked plugin installs through the agent's own command, and a failed install is reported without undoing the rest.
- [ ] Unit test: a file added here to a removed skill's folder is still there afterwards.
- [ ] Unit test: a backup made before this version leads to no removal offer.
- [ ] Unit test: a restore with no picks removes nothing and installs nothing.
- [ ] Ship gates pass: `python scripts/validate_marketplace.py`, `python scripts/check_version_bump.py` and `python -m unittest discover -s scripts -p "test_*.py"` exit 0.

## Verification

Use part 1's practice runner for every command. With two fake homes, back up the lead, then have a fresh agent session follow the skill on the other: take instructions and one hook, refuse plugins. Change one skill and delete another on the lead, back up again, and repeat. The second home matches the picks and nothing else changed. For the deleted skill to be offered, take both skills in the first round as well. Anyone can repeat the script's side with `python -m unittest scripts/test_agent_sync.py`. No backup or restore runs against real agent folders.

## Follow-ups

- Offer to uninstall a plugin that the lead turned off.
- Install Codex plugins, once its command has been checked.
