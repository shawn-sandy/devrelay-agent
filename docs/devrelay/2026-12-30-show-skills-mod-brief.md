---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
artifact: ccbd6ac9-0f67-445e-aca7-8293931d425e
published: 13a9d4a9b176
---

# Implementation brief: "Show me skills" panel

**View:** [published page](https://claude.ai/artifact/SHNBDp6UsF29gJEoiHqATP)

**Goal:** Saying "show me skills" opens a panel beside the chat listing the skills and plugins you have now, each installable from the marketplace it already comes from, including on a work machine signed in to a company account.

**What is possible** (checked 2026-12-30):

- **No install link exists.** `claude://` and `claude-cli://` links only prefill a prompt. The panel offers a button or a command to copy.
- **Marketplace plugins install anywhere the repo is reachable:** `claude plugin install <name> --marketplace <owner>/<repo>`. For example `impeccable`, from `pbakaus/impeccable`. `enterprise` and `serve513-admin` are in private repos.
- **A private page** cannot install or run anything, and a company login cannot open yours. **Desktop install cards** offer only the signed-in account's catalog (from the tools' descriptions, not tried).
- **Agent sync's `SKILLS.md` lists skill folders only,** not plugins, so the panel needs its own list. This Mac's `settings.json` names no plugins; the old Mac's backup enables 43.
- **A mod** can draw the panel and install from a button in Claude Code (terminal and local desktop sessions). A plain skill can only list and have Claude run commands, though it also works in claude.ai and Codex. Mod chosen; untried (from the 2.1.358 mod API).

**Your 15 account uploads** (matched by name; all three matches differ in content from the upload):

| Upload | Installs from |
| --- | --- |
| `jot` | `jot` in `shawn-sandy/gleaner` |
| `app-shell` | `app-skill-creator` in `shawn-sandy/app-creator-skill` |
| `voice-guide-interview` | `cm-agent` in `shawn-sandy/cm-agent` (the whole plugin) |

**Exceptions, no marketplace found (12):** `agentics-content-engine`, `ai-native-sdlc-advisor`, `course-study-partner`, `feedback-loop`, `hello-neighbor-provider-app`, `intent-capture`, `page-to-project`, `plan-from-spec`, `pr-review-policy`, `resume-system-builder`, `spec-from-intent`, `youtube-to-blog`. The panel marks them manual (download the ZIP from claude.ai).

**Local skills in the old Mac's backup (70):**

- 17 `chatcut-*` have an install record (the ChatCut app's), with no marketplace or source address.
- No install record was found for the other 53 (`argent`, `clerk`, `remotion` and others). Some may be covered by a plugin, such as `hallmark`.

**Scope:**

- A saved list of your plugins and local skills, with each one's source, readable without your personal account.
- A mod, shipped as its own marketplace plugin in its own repository.
- Its panel, opened by "show me skills" or a command, showing each item as installed, installable or manual, and why.
- An Install button that uses the item's own marketplace (or a saved local skill's files), at user level, showing the source and exact command or files before you confirm.

**Constraints:**

- Create no marketplace for existing skills, and move none.
- Do not edit `agent-sync` or `agent-restore`.
- Install only from your own list. A plugin can run code as you, and a skill gives Claude instructions, so a new or changed source is flagged.
- Never overwrite an existing skill folder or accept a marketplace-declared command.
- A local install does **not** follow you to other machines, and the panel says so.
- A company may block mods or marketplaces; show the refusal, do not work around it.
- Codex skills stay local. Claude only.

**Developer handoff:**

Before merging:

- [ ] On the work machine, confirm the company allows the mod, your marketplaces and, for the two private repos, your GitHub sign-in.

**Acceptance criteria:**

- [ ] After installing the mod from its marketplace, "show me skills" opens the panel beside the chat in a local desktop Code session (live run, screenshot).
- [ ] With an empty `CLAUDE_CONFIG_DIR` and no account, each listed item shows its marketplace or why it is manual, and manual items have no Install button (live run).
- [ ] Confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing (live run).
- [ ] Installing a saved local skill creates `~/.claude/skills/<name>/`; an existing folder is left untouched (`claude plugin test`).
- [ ] A missing list, a repo without access or a blocked source shows the reason and installs nothing (`claude plugin test`).
- [ ] The saved list holds no secrets, email address or home path (test on a fixture).

**Verification:** Save the list. In a fresh `CLAUDE_CONFIG_DIR`, install the mod, say "show me skills", install `impeccable` and one local skill, start a new session and use both.

**Open questions:**

1. Do the 12 exceptions stay manual (assumed), or will you give some a marketplace later?
2. For the three matches, is the marketplace version the one you want?
3. Should the 53 local skills without a record be saved as files, or do you know where they come from?
4. Where does the list live: `~/.claude/reference/`, which is backed up but also copied into a shared setup, or somewhere else?
5. Should the panel list Anthropic and directory items, or only yours?
6. Is the terminal enough if the work machine has no desktop app?
7. Due date?

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Then working changes, test evidence and a PR if requested. Creating a repository and pushing each need your yes.

**Approval:** Draft, to be refined. Awaiting approval: "Approve and create an issue", "Approve only" or "Request changes"?
