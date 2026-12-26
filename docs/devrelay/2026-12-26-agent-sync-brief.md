---
status: draft
created: 2026-12-26
updated: 2026-12-26
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: High
---

# Implementation brief: agent-sync

**Goal:** Let a developer back up the skills, instructions and settings of their coding agents to a private git repo, restore them safely on a new or different machine, and share a cleaned copy that another person, developer or not, can start from. The point is to be working quickly on any machine.

**Scope:**

- A new DevRelay skill, `agent-sync`, that any coding agent can follow, with one script and a list per agent of what to save and what never to save. Claude Code and Codex are read from their folders on disk (honouring `CLAUDE_CONFIG_DIR` and `CODEX_HOME`, plus `~/.agents/skills`).
- ChatGPT: an import folder where the developer puts what they exported by hand. The skill says what to put there and signs in to nothing.
- Backup: copy only listed items to the private repo, one branch per machine, commit only real changes, push, and report what was left out and must be added back by hand.
- Restore: check operating system and agent, preview every change, write only after a yes, and skip settings that point at paths this machine does not have. It can read an existing `settings-sync` backup.
- Share: a separate cleaned export with a plain-language README, apart from the private backup and its history.

**Constraints:**

- Python standard library and git only; no `rsync`, `jq` or shell-specific commands, so it runs on macOS, Linux and Windows.
- Secrets never leave the machine. Sign-in and key files (such as `~/.codex/auth.json`, `~/.claude.json`, `.env`) are never read into the backup, and a listed file that looks like it holds a secret is left out whole, including in unattended runs. Pattern matching cannot catch every secret, so the list of what is saved stays an allow list.
- The backup is never pushed to a repository known to be public. Restore never deletes a local file, and keeps a copy of each file it replaces.
- Not in this work: two-way merging between machines, sessions, history, memories, plugin caches, a hosted service or MCP connector, and changes to the `agentics` repo.
- Assumed: the tool named in the talk ("Saturn Sync" as heard) is the `settings-sync` plugin in `shawn-sandy/agentics`, and "connector" means the skill's support for one agent, not a hosted connector.

**Developer handoff:**

Before starting:

- [ ] Answer the open questions below.

Before merging:

- [ ] Read the shared export from a real backup and confirm nothing personal is in it.
- [ ] Run one backup and restore preview on Windows.
- [ ] Run a backup preview from inside Codex.

After merge:

- [ ] Create the private backup repo, then publish the release.

**Open questions:**

- Is `agent-sync` the name?
- Is the Claude app in the first version, through the same import folder as ChatGPT? This brief leaves it out.
- Is the restore safety rule above (check OS and agent, skip machine-only paths, preview first) what you want? It was suggested, not confirmed.
- Should `settings-sync` be retired once this ships, or kept alongside?
- Should a shared export go to a zip or folder (assumed), or to its own public repo?

**Acceptance criteria:**

- [ ] Unit test: a backup from a fake home with Claude Code, Codex and ChatGPT import files puts every listed item in a branch for that machine on a scratch remote, leaves out sign-in files and sessions, and a second unchanged run adds no commit.
- [ ] Unit test: secrets planted in a settings file, a skill and an instructions file appear in no commit, attended or not, the report names each file to add back without printing the value, and a backup to a repository reported as public stops.
- [ ] Unit test: restoring into a different fake home writes nothing before approval; after it, no local file is deleted, replaced files have copies, machine-only paths are skipped and listed, a malformed settings file is left untouched, and a `settings-sync` `machines/<name>` backup restores too.
- [ ] Unit test: the shared export holds none of the planted name, email, home path or secrets, has no git history from the backup, includes the README and publishes nothing.
- [ ] `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p "test_*.py"` pass, with the skill added to the README and changelog.
- [ ] In Claude Code on this Mac, a preview of the real configuration into a scratch repo with no remote lists what would be saved and left out, the saved files show no secrets on a second scan, and the live configuration is unchanged.

**Verification:** Back up a fake machine with Claude Code and Codex set up, restore it into an empty home through the preview, then make the shared export and open its README. Anyone can repeat this with the unit tests.

**Delivery:** A pull request with the skill, tests and test output. No release, no push to a real backup repo and no change to real agent settings without a separate yes. If the answers add scope (the Claude app, a public share repo), turn this into a blueprint.

**Approval:** Awaiting approval. Ask: "Approve and create an issue", "Approve only" or "Request changes"?
