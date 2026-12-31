---
status: draft
type: feature
part: 1 of 2
priority: Medium
difficulty: High
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
---

# Blueprint: choose what comes over from the lead computer

## Objective

A developer with two computers keeps the second working like the first. They back up the lead computer, then choose on the other one, in a short interview, what to bring over. Done when: with two fake homes, a fresh agent session follows `agent-restore` on the second one, takes the instructions and one hook, and only those files and settings change there.

## Parts

- **Part 1:** The interview, restoring only the picks, and a lead computer with remembered answers (this part).
- **Part 2:** Removals and plugins, in `docs/devrelay/2026-12-30-matched-machines-part-2-blueprint.md`. Waits for part 1.

## Context

Today a restore takes everything it can, so a deliberately clean computer would also get every plugin the lead has turned on. Checked in `agent_sync.py` at version 0.26.0, with made-up data:

- Restoring the developer's own backup replaces `settings.json` except `permissions` and `autoMode`. A setting only this computer has is lost from the file; a copy is kept.
- The missing-path check sees only full paths. A hook that names its script through `~`, `$HOME` or `$CLAUDE_CONFIG_DIR` is kept even when the script is not there. One that names another user's home folder is dropped.
- The approval code is only the backup's commit, so it cannot tell which picks were approved.

Must not change:

- Preview and a yes before any write, copies of replaced files, no secrets, account-synced skills skipped, the limits on someone else's repository, and nothing that runs unasked. A remembered answer is never a yes.
- A restore with no picks behaves as it does now and never removes anything.
- Each computer writes only its own branch. The lead is a default for reading.
- Python standard library and git only, on macOS, Linux and Windows.

Not in this work: merging changes both ways, scheduled restores, choosing what a backup saves, and splitting Codex's `config.toml`, which is taken whole or not at all.

**Overlap with [pull request 117](https://github.com/shawn-sandy/devrelay-agent/pull/117)**, open on 2026-12-30. It takes version 0.27.0 and edits `plugin.json`, `CHANGELOG.md`, `README.md` and `docs/usage-guide.md`, as step 8 does. It touches no agent-sync or agent-restore file. Rebase after it merges and take the next free version. It also adds a fresh reviewer to the gap review; this blueprint was reviewed under the released rules, without one.

## Decisions

- Decided by the developer on 2026-12-30: a hook that names the lead's home folder in full (`/Users/<name>/...`) is rewritten to this computer's agent folder when it points inside the lead's, and the preview shows the change. Today it is dropped when the user names differ.
- Decided by the developer on 2026-12-30: moving the cleaner setup to the lead is a one-time clean-up by hand there, before its next backup. A restore cannot do it, because "no plugins here" is not something a backup records.
- Decided by the developer on 2026-12-30: a locally installed plugin is installed only once picked, and is recommended no until then. The developer means to avoid local plugins and rely on account plugins, which sync by themselves. Part 2 adds the question; until then the interview only names them.
- Two linked parts, each with its own pull request, because the developer asked for two stages and part 1 is useful alone.
- The script lists and writes; the agent only talks. `restore SOURCE --list` prints JSON and `restore SOURCE --picks FILE` previews the picks. Any agent that can run Python can then hold the interview, with no question tool. The picks file goes in a temporary folder, or comes in on standard input as `-`.
- `--list` shows names, states and commands, never a setting's value, and hides secrets in commands as the preview does now.
- Every file and setting belongs to exactly one item, and every item to one group:

  | Group | Holds |
  | --- | --- |
  | Instructions | `CLAUDE.md`, `AGENTS.md`, `AGENTS.override.md`, Claude's `rules` and `reference`, ChatGPT text files, `instructions` and `gpts` |
  | Skills | each skill folder, `.skill-lock.json` |
  | Commands | `commands`, `agents`, `prompts` |
  | Hooks | each hook in `settings.json` and Codex's `hooks.json`, the status line, `hooks` and `scripts` files |
  | Settings | each other top-level key of `settings.json`, `keybindings.json`, `output-styles`, `config.toml`, Codex's `rules` |

- A skill saved under two agents' folders with the same files is one item that names both, because a link is saved as a copy.
- A picked settings part changes only that part. A picked hook is added to the hooks here. If an earlier restore put an older version of it here and it was not edited, the new one takes its place, so an updated hook does not run twice.
- A hook, a status line or any other setting that runs a command is one item with the saved script it names. The script is found through a full path, `~`, `$HOME` or `$CLAUDE_CONFIG_DIR`. A script used by several hooks comes with each. If the script is not in the backup or here, the item says so and is recommended no. A script that calls another script is not followed; the interview says so.
- The approval code for picks covers the commit, the picks, what would be written, and the files here as they were at the preview. A restore with no picks keeps the plain commit.
- First-time recommendations: yes for what this computer does not have; "keep mine" for what differs here. Always no, unless the developer says otherwise: permission rules, environment values, Codex's `rules`, a `config.toml` that would replace one or that names plugins, a script nothing runs, and `.skill-lock.json` unless every shared skill is picked.
- A path is rewritten only for picks from the developer's own backup, and the change shows in the preview. A backup made before this version does not say where the lead's folders were, so such a hook is left out and listed, as now.
- The interview asks once whether to follow the chosen computer. The answer travels in the picks file, so it is saved only after a yes. After that, `--list` and `--picks` use the lead when no computer is named; a plain restore still asks which one.
- A file that is gone from a picked skill stays here in part 1, and the preview names it.
- Permission rules (`permissions`, `autoMode`) are offered only where this computer has none.
- An item edited here since the last restore is shown as such, with "keep mine" recommended.
- `enabledPlugins`, `extraKnownMarketplaces` and `pluginConfigs` are named but cannot be picked until part 2, so the interview never turns on a Claude Code plugin.
- The lead and the answers live in `~/.agent-sync.json`. What a restore put here, with a fingerprint of each item, lives in `~/.agent-sync-restored.json`. Both are written only after a successful apply, stay on this computer and never enter a backup. Part 2 needs the second file, so it starts now.
- Someone else's repository can be picked from, within today's limits. It is never followed and its answers are not remembered.
- Tests come first in each step, in `scripts/test_agent_sync.py`, which already has fake homes. A separate red phase would repeat every step.

## Files

- plugins/devrelay/skills/agent-sync/scripts/agent_sync.py (modified) — list, picks, pairing, approval code, lead and records
- plugins/devrelay/skills/agent-restore/SKILL.md (modified) — starts with the interview; restoring everything stays available
- plugins/devrelay/skills/agent-restore/references/interview.md (new) — questions, recommendations and how to stop
- plugins/devrelay/skills/agent-sync/SKILL.md (modified) — the lead, and what the backup now records
- scripts/test_agent_sync.py (modified) — tests for each step
- README.md, docs/usage-guide.md, CHANGELOG.md, plugins/devrelay/.claude-plugin/plugin.json (modified) — release notes and version

## Developer Handoff

### Before merging

- [x] Confirm that the work computer's settings may be kept in a personal private repository. Confirmed by the developer on 2026-12-30, relayed by another session, for their one work computer only. It is not a yes for work computers in general. Why you: only you know what that computer's owner allows. Confirm: say yes for that computer.

## Steps

1. Add `restore SOURCE --list` to `agent_sync.py`: JSON with each group's items, their files, and whether each is new, changed, the same or edited here. Why: "every kind of file a backup can hold appears in exactly one group"; the interview reads this. Verify: a test builds a backup holding every entry of `AGENTS`, finds each file and setting once, and fails if an entry is added without a group; the fake home is unchanged.
2. Pair each command with its script, and save the backup's agent folders in the backup's marker so a path inside them can be changed to this computer's folder. Why: "a picked hook brings its script" and "works under a different user name". Verify: tests cover a full path, `~`, `$HOME`, `$CLAUDE_CONFIG_DIR`, another user name, a missing script, and a folder with a space; a shared copy's marker holds no folder.
3. Add `--picks FILE`, which previews and writes only the picked items, with `settings.json` changed one part at a time. Why: "changes only that skill" and "leaves every other key here as it was". Verify: tests compare the whole fake home before and after; an unknown item stops with nothing written.
4. Make the approval code cover the picks, what would be written and the files here. Why: "changing the picks after the preview makes the apply stop with nothing written". Verify: tests change the picks, then a local file, between preview and apply; both stop, and a restore with no picks still accepts the plain commit.
5. Remember the lead, the answers and what was restored, after a successful apply from the developer's own backup. Why: "a second restore from the lead offers the remembered answers, marks new items, and writes nothing without a yes". Verify: tests cover a second run, a lead branch that is gone, an unreadable record file, an item edited here, an updated hook, an apply that fails halfway, which records only what was written, and someone else's repository, which leaves no record.
6. Write the interview in `agent-restore/references/interview.md` and start `agent-restore/SKILL.md` with it; describe the lead in `agent-sync/SKILL.md`. Why: the objective; without it no agent asks. Verify: the text names no host's question tool, covers "all, some or none" for a long group, stopping halfway, and what is never recommended; `validate_marketplace.py` passes.
7. Run the walk under Verification with a fresh agent session and two fake homes. Why: tests prove the script, not that an agent can hold the interview. Verify: the second home differs only by the picks; note the run in a `Ran:` line.
8. Rebase, then update the version, changelog, README and usage guide. Why: "ship gates pass". Verify: the commands in that criterion exit 0.

## Acceptance Criteria

- [ ] Unit test: restoring one picked skill into a fake home changes only that skill, and the preview named only it.
- [ ] Unit test: every kind of file a backup can hold appears in exactly one group.
- [ ] Unit test: picking one part of `settings.json` leaves every other key here as it was, including one the lead does not have.
- [ ] Unit test: a picked hook brings its script, also when the hook names it through `~` or `$HOME`.
- [ ] Unit test: a picked hook that names the lead's home folder in full works under a different user name, and the preview shows the changed path.
- [ ] Unit test: changing the picks after the preview makes the apply stop with nothing written.
- [ ] Unit test: a second restore from the lead offers the remembered answers, marks new items, and writes nothing without a yes.
- [ ] Unit test: a restore with no picks gives the same result as before this change.
- [ ] Unit test: picking every item offered turns on no Claude Code plugin, and the list names the plugins that were left out.
- [ ] Unit test: picking from someone else's repository takes nothing that a restore of it refuses today, and is not remembered.
- [ ] Ship gates pass: `python scripts/validate_marketplace.py`, `python scripts/check_version_bump.py` and `python -m unittest discover -s scripts -p "test_*.py"` exit 0.
- [ ] After release: the interview runs from start to preview in Codex.

## Verification

With two fake homes under different user names, back up the lead, then have a fresh agent session follow the skill on the other. Stop halfway once: nothing is written. Start again, take instructions and one hook, and refuse the rest. Change one skill and the hook on the lead, back up again, and repeat with the remembered answers. The second home matches the picks and nothing else changed. Anyone can repeat the script's side with `python -m unittest scripts/test_agent_sync.py`. No backup or restore runs against real agent folders.

## Follow-ups

- Split Codex's `config.toml` into parts.
- Let a backup leave out chosen items.
