---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
artifact: ccbd6ac9-0f67-445e-aca7-8293931d425e
published: 649c5e55efe1
---

# Implementation brief: "Show me skills" panel

**View:** [published page](https://claude.ai/artifact/SHNBDp6UsF29gJEoiHqATP)

**Goal:** Saying "show me skills" opens a panel beside the chat listing your skills and plugins, each with a way to install it locally, including on a work machine signed in to a company account. To make that work, your uploaded skills move into a private git marketplace, and the panel ships as a mod in its own marketplace plugin.

**What is possible** (checked 2026-12-30):

- **No install link exists** for any kind. `claude://` and `claude-cli://` links only prefill a prompt. A button or a copied command is the closest thing.

| What you have | On a company account | Install |
| --- | --- | --- |
| Plugin from a git marketplace (16 now) | Works if the repo is reachable; `enterprise` and `serve513-admin` are in private repos | `claude plugin install <name> --marketplace <owner>/<repo>` |
| Upload in your account (15 now, your own skills among them) | **No command.** It lives only in your account | Gets one once moved into your private marketplace (decided) |
| Anthropic skills and catalog plugins | Depends on that account's catalog and policy | Not verified |
| Local-only skill | Needs a saved copy of its files | Copy the folder into `~/.claude/skills/` |

- **Desktop install cards** offer only what the signed-in account's catalog holds, so not your personal uploads (read from the tools' descriptions, not tried).
- **A private page** can show the list and commands. It cannot install or run anything, opening app links from it is undocumented, and a company login cannot open your private page.
- **Agent sync's new `SKILLS.md` is not enough.** It lists skill folders only, so none of the 40 plugins above, uploads included.

**Mod or plain skill** (mod chosen):

| | Mod | Plain skill |
| --- | --- | --- |
| Panel beside the chat | Yes, a real pane | A page or a list in the chat |
| Install button | Yes, it can run commands and write files | No; you ask and Claude runs the command |
| Works in | Claude Code: terminal and local desktop Code sessions | Also claude.ai and Codex, though those cannot install into `~/.claude` |

The mod column comes from the mod API of Claude Code 2.1.358; none of it has been tried.

**Scope:**

- A private git marketplace holding your uploaded skills and plugins, also added to your personal account so they still follow you.
- A saved list of your account's plugins and local skills, with each one's source, readable without your personal account.
- A mod, shipped as its own marketplace plugin (not inside DevRelay).
- Its panel, opened by "show me skills" or a command, showing each item as installed, installable or manual, and why.
- An Install button for git-marketplace plugins and saved local skills, at user level, showing the source and exact command or files before you confirm.

**Constraints:**

- Do not edit `agent-sync` or `agent-restore`.
- Install only from your own list. A plugin can run code as you, and a skill gives Claude instructions, so a new or changed source is flagged, never silently trusted.
- Never overwrite an existing skill folder or accept a marketplace-declared command.
- A local install does **not** follow you to other machines, and the panel says so.
- A company may block mods or marketplaces; show the refusal, do not work around it.
- Codex skills stay local. Claude only.
- The marketplace stays private. Skills that are not yours to copy stay out of it.
- Copy uploads; do not remove the account originals until the new copies are confirmed.
- Using the marketplace at work means signing in to your personal GitHub there.

**Developer handoff:**

Before starting:

- [ ] Approve creating the private repository and say which uploads go in it.

Before merging:

- [ ] On the work machine, confirm the company account and GitHub access allow the mod and your marketplaces.

After merge:

- [ ] Remove the old uploads from your claude.ai account once the new copies work.

**Acceptance criteria:**

- [ ] In an empty `CLAUDE_CONFIG_DIR` with no account, each moved upload installs from the private marketplace with one command, and its files match the original (live run, diff).
- [ ] After installing the mod from its marketplace, "show me skills" opens the panel beside the chat in a local desktop Code session (live run, screenshot).
- [ ] Confirming Install on a plugin makes it appear in `claude plugin list`; cancelling changes nothing (live run).
- [ ] Installing a saved local skill creates `~/.claude/skills/<name>/`; an existing folder is left untouched (`claude plugin test`).
- [ ] A missing list, an unreachable or private repo without access, or a blocked source shows the reason and installs nothing (`claude plugin test`).
- [ ] The saved list holds no secrets, email address or home path (test on a fixture).

**Verification:** Save the list at home. In a fresh `CLAUDE_CONFIG_DIR`, install the mod, say "show me skills", install one moved upload and one local skill, start a new session and use both.

**Open questions:**

1. Which private repository holds the uploads: a new one (recommended) or your existing private `enterprise-epoch`?
2. Which of the 15 uploads move, and are any not yours to copy or already in another repository?
3. May the work machine sign in to your personal GitHub? If not, the private marketplace cannot install there.
4. Where does the mod live: its own public repository (recommended, installs without your GitHub) or the private marketplace?
5. Where does the list live: the private repository (recommended) or `~/.claude/reference/`, which is backed up but also shared?
6. Skills you make in claude.ai later are uploads again. Should the panel flag them as not yet moved?
7. Should the panel list Anthropic and directory items, or only yours?
8. Is the terminal enough if the work machine has no desktop app?
9. Due date?

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Creating a repository, moving skills and pushing each need your yes. Then working changes, test evidence and a PR if requested. No merge or release without approval.

**Approval:** Draft, to be refined. Awaiting approval: "Approve and create an issue", "Approve only" or "Request changes"?
