---
status: built
branch: claude/agent-sync-3c2284
created: 2026-12-26
updated: 2026-12-29
repo: shawn-sandy/devrelay-agent
issue: https://github.com/shawn-sandy/devrelay-agent/issues/95
priority: Medium
difficulty: High
---

# Implementation brief: agent-sync and agent-restore

**Issue:** [#95](https://github.com/shawn-sandy/devrelay-agent/issues/95)

**Goal:** Let a developer back up the skills, instructions and settings of their coding agents to a private git repo, restore them safely on a new or different machine, and share a cleaned copy that another person, developer or not, can start from. The point is to be working quickly on any machine.

**Scope:**

- Two new DevRelay skills that any coding agent can follow, mirroring `settings-backup` and `settings-restore`: `agent-sync` (back up and share) and `agent-restore`. They use one script and one list per agent of what to save and what never to save.
- Agents, Claude Code first: Claude Code and Codex are read from their folders on disk (honouring `CLAUDE_CONFIG_DIR` and `CODEX_HOME`, plus `~/.agents/skills`). ChatGPT comes from an import folder where the developer puts what they exported by hand; the skills sign in to nothing.
- `agent-sync` backup: copy only listed items to the private repo, one branch per machine, commit only real changes, push, and report what was left out and must be added back by hand.
- `agent-restore`: check operating system and agent, skip settings that point at paths this machine does not have, preview every change and write only after a yes. Like `settings-restore`, it takes a local repo path or a clone URL and asks which machine's branch to use. It restores a private backup, an existing `settings-sync` backup or a shared repo.
- `agent-sync` share: a cleaned copy with a plain-language README, written to its own git repo, apart from the private backup and its history. There is no share export today.

**Constraints:**

- Python standard library and git only; no `rsync`, `jq` or shell-specific commands, so it runs on macOS, Linux and Windows.
- Keep secrets out of the backup. Sign-in and key files (such as `~/.codex/auth.json`, `~/.claude.json`, `.env`) are never read into the backup, and a listed file that looks like it holds a secret is left out whole, including in unattended runs. Pattern matching cannot catch every secret, so one it misses in a listed file can still be pushed; the list of what is saved stays an allow list to limit that.
- The backup is never pushed to a repository known to be public. No public repo is created, and nothing is pushed to a shared repo, without a yes.
- Restored hooks and scripts run on this machine, so restoring someone else's repo shows a clear warning that names them before the yes. Restore never deletes a local file, and keeps a copy of each file it replaces.
- Not in this work: two-way merging between machines, sessions, history, memories, plugin caches, a hosted service or MCP connector, and changes to the `agentics` repo. The Claude app is a next step, not in this version.
- Assumed, and approved as part of this brief: the shared copy is its own git repo, nothing creates a public repo or pushes without a yes, and someone else's repo needs that warning.
- `settings-sync` stays until `agent-restore` has restored a real backup successfully, and is retired after that.
- Assumed: the tool named in the talk ("Saturn Sync" as heard) is the `settings-sync` plugin in `shawn-sandy/agentics`, and "connector" means a skill's support for one agent, not a hosted connector.

**Developer handoff:**

Before merging:

- [ ] Read the shared export from a real backup and confirm nothing personal is in it.
- [ ] Run one backup and restore preview on Windows.
- [ ] Run a backup preview from inside Codex.

After merge:

- [ ] Create the private backup repo, then publish the release.
- [ ] Restore a real backup with `agent-restore`, then retire `settings-sync` in `agentics`.

**Acceptance criteria:**

- [x] Unit test: a backup from a fake home with Claude Code, Codex and ChatGPT import files puts every listed item in a branch for that machine on a scratch remote, leaves out sign-in files and sessions, and a second unchanged run adds no commit.
- [x] Unit test: secrets planted in a settings file, a skill and an instructions file appear in no commit, attended or not, the report names each file to add back without printing the value, and a backup to a repository reported as public stops.
- [x] Unit test: restoring into a different fake home writes nothing before approval; after it, no local file is deleted, replaced files have copies, machine-only paths are skipped and listed, a malformed settings file is left untouched, a `settings-sync` `machines/<name>` backup restores from a path or clone URL, and someone else's repo shows the warning naming its hooks and scripts.
- [x] Unit test: the shared export holds none of the planted name, email, home path or secrets, is a git repo with none of the backup's history, includes the README, and is not pushed without a yes.
- [x] `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p "test_*.py"` pass, with both skills added to the README and changelog.
- [x] In Claude Code on this Mac, a preview of the real configuration into a scratch repo with no remote lists what would be saved and left out, the saved files show no secrets on a second scan, and the live configuration is unchanged.

**Verification:** Back up a fake machine with Claude Code and Codex set up, restore it into an empty home through the preview, then make the shared repo, open its README and restore it into another empty home. Anyone can repeat this with the unit tests.

Ran: `python3 -m unittest discover -s scripts -p "test_*.py"` passed, 633 tests with 5 skipped; `python3 scripts/validate_marketplace.py` passed. A real backup into a scratch repository with no remote, then a restore preview into an empty home and a shared copy, completed without changing a live file.

**Delivery:** A pull request with both skills, tests and test output. No release, no push to a real backup repo and no change to real agent settings without a separate yes. If the answers add scope (such as the Claude app), turn this into a blueprint.

**Approval:** Approved by the developer on 2026-12-26.

**Built 2026-12-29:** 26 new unit tests and the full suite pass on macOS with Python 3.9. A preview of this Mac saved 2,547 files, left out 16 that looked like secrets (all example values in skill documentation) and changed no live file. Not run: Windows, from inside Codex, a real remote backup or a restore of one.
