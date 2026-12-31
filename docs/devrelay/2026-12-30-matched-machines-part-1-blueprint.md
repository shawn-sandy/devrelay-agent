---
status: draft
type: feature
part: 1 of 2
priority: Medium
difficulty: High
created: 2026-12-30
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
---

# Blueprint: choose what comes over from the lead computer

## Objective

A developer with two computers keeps the second working like the first. They back up the lead computer, then choose on the other one, in a short interview, what to bring over. Done when: with two fake homes, a fresh agent session follows `agent-restore` on the second one, takes the instructions and one hook, and only those files and settings change there.

## Parts

- **Part 1:** The interview, restoring only the picks, and a lead computer with remembered answers (this part).
- **Part 2:** Removals and plugins, in `docs/devrelay/2026-12-30-matched-machines-part-2-blueprint.md`. Waits for part 1.

## Context

Today a restore takes everything it can, so a deliberately clean computer would also get every plugin the lead has turned on. Checked in `agent_sync.py` at version 0.26.0, with made-up data, and unchanged in version 0.29.0:

- Restoring the developer's own backup replaces `settings.json` except `permissions` and `autoMode`. A setting only this computer has is lost from the file; a copy is kept.
- The missing-path check sees only full paths. A hook that names its script through `~`, `$HOME` or `$CLAUDE_CONFIG_DIR` is kept even when the script is not there. One that names another user's home folder is dropped.
- The approval code is only the backup's commit, so it cannot tell which picks were approved.

Must not change:

- Preview and a yes before any write, copies of replaced files, no secrets, account-synced skills skipped, the limits on someone else's repository, and nothing that runs unasked. A remembered answer is never a yes.
- A restore with no picks behaves as it does now and never removes anything.
- Each computer writes only its own branch. The lead is a default for reading.
- Python standard library and git only, on macOS, Linux and Windows.

Not in this work: merging changes both ways, scheduled restores, choosing what a backup saves, and splitting Codex's `config.toml`, which is taken whole or not at all.

**Other work in the same files.** On 2026-12-31 main is at version 0.29.0. Since this plan was first written it gained the Your skills plugin and changed `agent_sync.py`, its tests and `agent-sync/SKILL.md`: `reference/my-skills.md`, the list that plugin saves, is backed up but kept out of shared copies. [Pull request 119](https://github.com/shawn-sandy/devrelay-agent/pull/119), open that day, takes version 0.30.0 and edits the same three files again. So rebase before building, before the practice run and before the release files.

An adversarial review of this plan by Claude Opus 5.6 led to the decisions dated 2026-12-31. In each of those, the first sentence is what the developer decided; the rest is how this plan carries it out.

## Decisions

- Decided by the developer on 2026-12-30: a hook that names the lead's home folder in full (`/Users/<name>/...`) is rewritten to this computer's agent folder when it points inside the lead's, and the preview shows the change. A changed path with a space in it, where the command has no quotes, cannot be picked and says why. Today such a hook is dropped when the user names differ.
- Decided by the developer on 2026-12-30: moving the cleaner setup to the lead is a one-time clean-up by hand there, before its next backup. A restore cannot do it, because "no plugins here" is not something a backup records.
- Decided by the developer on 2026-12-30: a locally installed plugin is installed only once picked, and is recommended no until then. The developer means to avoid local plugins and rely on account plugins, which sync by themselves. Part 2 adds the question; until then the interview only names them.
- Two linked parts, each with its own pull request, because the developer asked for two stages and part 1 is useful alone.
- The script lists and writes; the agent only talks. `restore SOURCE --list` prints JSON and `restore SOURCE --picks FILE` previews the picks. Any agent that can run Python can then hold the interview, with no question tool. The picks file goes in a temporary folder, or comes in on standard input as `-`.
- `--list` shows names, states and commands, never a setting's value, and hides secrets in commands as the preview does now.
- Every file and setting is listed exactly once, in one group:

  | Group | Holds |
  | --- | --- |
  | Instructions | `CLAUDE.md`, `AGENTS.md`, `AGENTS.override.md`, Claude's `rules` and `reference` except `my-skills.md`, ChatGPT text files, `instructions` and `gpts` |
  | Skills | each skill folder, `.skill-lock.json`, `reference/my-skills.md` |
  | Commands | `commands`, `agents`, `prompts` |
  | Hooks | each hook in `settings.json` and Codex's `hooks.json`, the status line, `hooks` and `scripts` files, each script once with the hooks that use it |
  | Settings | each other top-level key of `settings.json`, `keybindings.json`, `output-styles`, `config.toml`, Codex's `rules` |

- A skill saved under two agents' folders with the same files is one item that names both, because a link is saved as a copy.
- A picked settings part changes only that part. A picked hook is added to the hooks here, or takes the place of its older version.
- A hook, a status line or any other setting that runs a command needs the saved script it names. The script is found through a full path, `~`, `$HOME` or `$CLAUDE_CONFIG_DIR`. A script that calls another script is not followed; the interview says so.
- Decided by the developer on 2026-12-31: a script that several hooks use is listed once, names those hooks, and comes with whichever of them is picked. The preview also names other hooks here that use it, because they get the new version too. A script inside a skill's folder brings the whole skill, and the question says so.
- Decided by the developer on 2026-12-31: a hook and its script are copied together or not at all, and the reason is shown. A hook whose script is neither in the backup nor here cannot be picked. Scripts are written first. If one cannot be written, or the script here is kept because it looks like it holds a secret, its hook is left out. If the settings file then fails, the scripts written for it are put back as they were.
- Decided by the developer on 2026-12-31: a changed hook replaces its older version when the match is clear, and the developer is asked when it is not. A hook is one command under one event and one matcher, in one settings file. What identifies it is that file, the event, the matcher and the script it names, or the whole command when it names none.
  - Clear: exactly one hook here has the same identity, an earlier restore put it here, and it was not edited since.
  - Not clear: several match, the event or matcher changed, a command without a script changed, or the one here was edited or has no record. The question offers replace, keep both or keep mine, and recommends "keep mine".
- Decided by the developer on 2026-12-31: a script that changed since the last yes is called out by name and asked about again, also one inside a skill. The remembered yes does not count for it. The interview offers to show what changed before the answer.
- The approval code for picks covers the commit, the picks, what would be written, and the files here as they were at the preview. A restore with no picks keeps the plain commit.
- First-time recommendations: yes for what this computer does not have; "keep mine" for what differs here. Always no, unless the developer says otherwise: anything that can loosen safety, environment values, a `config.toml` that would replace one or that names plugins, a script nothing runs, and `.skill-lock.json` unless every shared skill is picked.
- A path is rewritten only for picks from the developer's own backup, and the change shows in the preview. A backup made before this version does not say where the lead's folders were, so such a hook is left out and listed, as now.
- The interview asks once whether to follow the chosen computer. The answer travels in the picks file, so it is saved only after the yes. After that, `--list` and `--picks` use the lead when no computer is named; a plain restore still asks which one.
- A file that is gone from a picked skill stays here in part 1, and the preview names it.
- Decided by the developer on 2026-12-31: a setting that can loosen safety is recommended no, and the preview names each one. That covers permission rules, `sandbox` and `disableAllHooks` in `settings.json`; Codex's `rules` and `agents`; and a `config.toml` that sets `approval_policy` or `sandbox_mode`. These names are kept in one list in the script. A `settings.json` key the script does not know is recommended no too, and named as unknown, because it cannot tell.
- Decided by the developer on 2026-12-31: `reference/my-skills.md` is an item of its own, recommended "keep mine", because it describes the computer it was made on. A copy of it under another name is treated the same way.
- Decided by the developer on 2026-12-31: a backup saves the names, never the values, of the files it left out. The list and the preview show them, so a missing file is not a surprise. A shared copy never holds these names.
- Permission rules (`permissions`, `autoMode`) are offered only where this computer has none.
- An item edited here since the last restore is shown as such, with "keep mine" recommended.
- `enabledPlugins`, `extraKnownMarketplaces` and `pluginConfigs` are named but cannot be picked in part 1, so the interview never turns on a Claude Code plugin.
- The lead and the answers live in `~/.agent-sync.json`. What a restore put here, with a fingerprint of each item, lives in `~/.agent-sync-restored.json`. Both stay on this computer and never enter a backup. Part 2 needs the second file, so it starts now.
- Decided by the developer on 2026-12-31: the lead and the answers are saved after the yes even when no file changes, so a preview with picks always gives an approval code. Without a yes nothing is saved.
- Decided by the developer on 2026-12-31: a restore that fails halfway records each item that was copied, and no other.
- Decided by the developer on 2026-12-31: if `~/.agent-sync.json` cannot be read or parsed, it is left as it is and the developer is told that the lead and answers were not saved. It is never replaced by a file with only the new keys. The restore itself can go on. An unreadable record file is treated the same way, and items count as having no record.
- Someone else's repository can be picked from, within today's limits. It is never followed and its answers are not remembered.
- Decided by the developer on 2026-12-31: the practice run is sealed off. A small runner starts the script with a fake home folder and with `CLAUDE_CONFIG_DIR`, `CODEX_HOME` and `AGENT_SYNC_CHATGPT` cleared. Before anything is written it checks that every target, after following links, is inside the practice folder: the agent folders, the ChatGPT folder, the two files above, the folder for copies, and the backup repository and its remote. If one is not, it stops.
- Tests come first in each step, in `scripts/test_agent_sync.py`, which already has fake homes. A separate red phase would repeat every step.

## Files

- plugins/devrelay/skills/agent-sync/scripts/agent_sync.py (modified) — list, picks, pairing, approval code, lead, records and left-out names
- plugins/devrelay/skills/agent-restore/SKILL.md (modified) — starts with the interview; restoring everything stays available
- plugins/devrelay/skills/agent-restore/references/interview.md (new) — questions, recommendations and how to stop
- scripts/practice_restore.py (new) — the sealed runner for the practice run
- scripts/test_practice_restore.py (new) — tests that it refuses a real folder
- plugins/devrelay/skills/agent-sync/SKILL.md (modified) — the lead, and what the backup now records
- scripts/test_agent_sync.py (modified) — tests for each step
- README.md, docs/usage-guide.md, CHANGELOG.md, plugins/devrelay/.claude-plugin/plugin.json (modified) — release notes and version

## Developer Handoff

### Before merging

- [x] Confirm that the work computer's settings may be kept in a personal private repository. Confirmed by the developer on 2026-12-30, relayed by another session, for their one work computer only. It is not a yes for work computers in general. Why you: only you know what that computer's owner allows. Confirm: say yes for that computer.

## Steps

1. Rebase onto `origin/main` and compare this plan with what changed there. Then add `restore SOURCE --list` to `agent_sync.py`: JSON with each group's items, their files, whether each is new, changed, the same or edited here, and the files the backup left out, whose names the backup now saves. Why: "every kind of file a backup can hold appears in exactly one group" and "the list names each file the backup left out"; the interview reads this. Verify: the existing tests pass after the rebase; a test builds a backup holding every entry of `AGENTS`, finds each file and setting once, and fails if an entry is added without a group; the fake home is unchanged; a second unchanged backup adds no commit.
2. Pair each command with its script, and save the backup's agent folders in the backup's marker so a path inside them can be changed to this computer's folder. Why: "a picked hook brings its script" and "works under a different user name". Verify: tests cover a full path, `~`, `$HOME`, `$CLAUDE_CONFIG_DIR`, another user name, a missing script, a script two hooks use, one inside a skill, and a folder with a space; a shared copy's marker holds no folder and no left-out name.
3. Add `--picks FILE`, which previews and writes only the picked items, with `settings.json` changed one part at a time. Name every setting that can loosen safety. Why: "changes only that skill", "leaves every other key here as it was" and "recommended no and named in the preview". Verify: tests compare the whole fake home before and after; an unknown item stops with nothing written.
4. Write a hook and its script together or not at all, and match a changed hook to its older version. Why: "leaves neither behind" and "replaces its older version". Verify: tests make the script fail, then the settings file, and compare the whole fake home with the one before; tests cover each clear and unclear match under Decisions.
5. Make the approval code cover the picks, what would be written and the files here. Why: "changing the picks after the preview makes the apply stop with nothing written". Verify: tests change the picks, then a local file, between preview and apply; both stop, and a restore with no picks still accepts the plain commit.
6. Remember the lead and the answers after the yes, and each item that was copied, from the developer's own backup only. Why: "a second restore from the lead offers the remembered answers, marks new items, and writes nothing without a yes". Verify: tests cover a second run, a yes that changes no file, a run that fails halfway, a lead branch that is gone, an unreadable `~/.agent-sync.json` and record file, an item edited here, a script that changed since the last yes, and someone else's repository, which leaves no record.
7. Write the interview in `agent-restore/references/interview.md` and start `agent-restore/SKILL.md` with it; describe the lead and the saved left-out names in `agent-sync/SKILL.md`. Why: the objective; without it no agent asks. Verify: the text names no host's question tool, and covers "all, some or none" for a long group, stopping halfway, an unclear hook match, a changed script, left-out files, and what is recommended no; `validate_marketplace.py` passes.
8. Add the sealed runner in `scripts/practice_restore.py`. Why: "the practice runner stops before anything is written"; a set `CLAUDE_CONFIG_DIR` would send the practice run to the real folder. Verify: tests set each of the three variables, and a link, to a folder outside the practice folder; the variables are ignored, the link stops the run, and nothing outside changes.
9. Rebase again, rerun the tests, then do the walk under Verification with a fresh agent session, through the runner only. Why: tests prove the script, not that an agent can hold the interview. Verify: the second home differs only by the picks; note the run in a `Ran:` line.
10. Rebase, then update the version, changelog, README and usage guide. Why: "ship gates pass". Verify: the commands in that criterion exit 0.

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
- [ ] Unit test: each setting that can loosen safety, and Codex agents, is recommended no and named in the preview.
- [ ] Unit test: an unreadable `~/.agent-sync.json` is unchanged after a restore, and the output says the answers were not saved.
- [ ] Unit test: after a yes that changes no file, the lead and the answers are remembered.
- [ ] Unit test: a restore that fails halfway records the items that were copied and no other.
- [ ] Unit test: when a hook or its script cannot be written, the restore leaves neither behind and says why.
- [ ] Unit test: a changed hook replaces its older version when the match is clear, and is reported as a question when it is not.
- [ ] Unit test: a script two hooks use is listed once and comes with either.
- [ ] Unit test: a script that changed since the last yes is marked to be asked about again.
- [ ] Unit test: the list names each file the backup left out, and shows no value from it.
- [ ] Unit test: `reference/my-skills.md` is an item of its own, recommended "keep mine".
- [ ] Unit test: the practice runner stops before anything is written when a target is outside the practice folder.
- [ ] Ship gates pass: `python scripts/validate_marketplace.py`, `python scripts/check_version_bump.py` and `python -m unittest discover -s scripts -p "test_*.py"` exit 0.
- [ ] After release: the interview runs from start to preview in Codex.

## Verification

Use the practice runner for every command, so that no real agent folder can be reached. With two fake homes under different user names, back up the lead, then have a fresh agent session follow the skill on the other. Stop halfway once: nothing is written. Start again, take instructions and one hook, and refuse the rest. Change one skill, the hook and its script on the lead, back up again, and repeat with the remembered answers: the changed script is asked about again. The second home matches the picks and nothing else changed. Anyone can repeat the script's side with `python -m unittest scripts/test_agent_sync.py`. No backup or restore runs against real agent folders.

## Follow-ups

- Check before a backup, asked for by the developer as its own piece of work: on the computer being backed up, report scripts a hook or setting names that are missing, files that will be left out and why, and settings that loosen safety. It only reports and never edits the agent folders. Problems can then be fixed on the lead instead of being found at a restore.
- Split Codex's `config.toml` into parts.
- Let a backup leave out chosen items.
