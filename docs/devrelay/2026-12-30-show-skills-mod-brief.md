---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
artifact: ccbd6ac9-0f67-445e-aca7-8293931d425e
published: 7cfd0c2a8da4
---

# Implementation brief: "Show me skills" panel

**View:** [published page](https://claude.ai/artifact/SHNBDp6UsF29gJEoiHqATP)

**Goal:** Saying "show me skills" opens a panel beside the chat listing your skills and plugins, each with a way to install it locally, including on a work machine signed in to a company account.

**What is possible** (checked 2026-12-30):

- **No install link exists** for any kind. `claude://` and `claude-cli://` links only prefill a prompt. A button or a copied command is the closest thing.

| What you have | On a company account | Install |
| --- | --- | --- |
| Plugin from a git marketplace (16 now) | Works if the repo is reachable; `enterprise` and `serve513-admin` are in private repos | `claude plugin install <name> --marketplace <owner>/<repo>` |
| Upload in your account (15 now, your own skills among them) | **No command.** It lives only in your account | Download the ZIP by hand, or first move it into a git marketplace |
| Anthropic skills and catalog plugins | Depends on that account's catalog and policy | Not verified |
| Local-only skill | Needs a saved copy of its files | Copy the folder into `~/.claude/skills/` |

- **Desktop install cards** offer only what the signed-in account's catalog holds, so not your personal uploads (read from the tools' descriptions, not tried).
- **A private page** can show the list and commands. It cannot install or run anything, opening app links from it is undocumented, and a company login cannot open your private page.
- **Agent sync's new `SKILLS.md` is not enough.** It lists skill folders only, so none of the 40 plugins above, uploads included.

**Mod or plain skill** (recommended: mod):

| | Mod | Plain skill |
| --- | --- | --- |
| Panel beside the chat | Yes, a real pane | A page or a list in the chat |
| Install button | Yes, it can run commands and write files | No; you ask and Claude runs the command |
| Works in | Claude Code: terminal and local desktop Code sessions | Also claude.ai and Codex, though those cannot install into `~/.claude` |

The mod column comes from the mod API of Claude Code 2.1.358; none of it has been tried.

**Scope:**

- A saved list of your account's plugins and local skills, with each one's source, written at home and readable without your personal account.
- A panel, opened by "show me skills" or a command, showing each item as installed, installable or manual, and why.
- An Install button for git-marketplace plugins and saved local skills, at user level.
- Before installing: the source, the exact command or files, and a confirm.

**Constraints:**

- Do not edit `agent-sync` or `agent-restore`.
- Install only from your own list. A plugin can run code as you, and a skill gives Claude instructions, so a new or changed source is flagged, never silently trusted.
- Never overwrite an existing skill folder or accept a marketplace-declared command.
- A local install does **not** follow you to other machines, and the panel says so.
- A company may block mods or marketplaces; show the refusal, do not work around it.
- Codex skills stay local. Claude only.

**Developer handoff:**

Before merging:

- [ ] On the work machine, confirm the company account allows the mod and your marketplaces.

**Acceptance criteria:**

- [ ] In a local desktop Code session, "show me skills" opens the panel beside the chat (live run, screenshot).
- [ ] With an empty `CLAUDE_CONFIG_DIR` and no account, the panel reads the saved list and marks every upload as manual, with no install button (live run).
- [ ] Confirming Install on a public-marketplace plugin makes it appear in `claude plugin list`; cancelling changes nothing (live run in that folder).
- [ ] Installing a saved local skill creates `~/.claude/skills/<name>/`; an existing folder is left untouched (`claude plugin test`).
- [ ] A missing list, an unreachable repo or a blocked source shows the reason and installs nothing (`claude plugin test`).
- [ ] The saved list holds no secrets, email address or home path (test on a fixture).

**Verification:** Save the list at home. In a fresh `CLAUDE_CONFIG_DIR`, say "show me skills", install one plugin and one local skill, start a new session and use both.

**Open questions:**

1. Your uploads: move them into a git marketplace (recommended, private if need be), save copies in the backup, or leave them manual?
2. Where does the list live so a work machine can read it? A file in `~/.claude/reference/` is already backed up, but a shared copy would include it.
3. Ship the mod inside DevRelay, which also serves Codex, or as its own plugin (recommended)?
4. Should it list Anthropic and directory items, or only yours?
5. Is the terminal enough if the work machine has no desktop app?
6. Due date?

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Then working changes, test evidence and a PR if requested. No merge or release without approval.

**Approval:** Draft, to be refined. Awaiting approval: "Approve and create an issue", "Approve only" or "Request changes"?
