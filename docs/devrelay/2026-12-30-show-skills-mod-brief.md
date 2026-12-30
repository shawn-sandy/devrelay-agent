---
status: draft
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
due: 2027-01-06
priority: Medium
difficulty: Medium
artifact: ccbd6ac9-0f67-445e-aca7-8293931d425e
published: 3f29a8738a81
---

# Implementation brief: "Show me skills" panel

**View:** [published page](https://claude.ai/artifact/SHNBDp6UsF29gJEoiHqATP)

**Goal:** Saying "show me skills" opens a panel beside the chat listing the skills and plugins you have now, installable from the marketplace it already comes from where it has one, including on a work machine signed in to a company account.

**What is possible** (checked 2026-12-30):

- **No install link exists.** `claude://` and `claude-cli://` links only prefill a prompt. The panel offers a button or a command to copy.
- **Marketplace plugins install anywhere the repo is reachable:** `claude plugin marketplace add <owner>/<repo>`, then `claude plugin install <name>@<marketplace>`. For example `impeccable`, from `pbakaus/impeccable`. `enterprise` and `serve513-admin` are in private repos.
- **Anthropic skills** come from `anthropics/skills`, in bundles (for example `document-skills@anthropic-agent-skills`). 12 of the 23 synced here are in it; the other 11 come with the account.
- **Codex:** `codex plugin marketplace add <owner>/<repo>`, then `codex plugin add <name>@<marketplace>` (the CLI bundled in the ChatGPT app, not on `PATH` here). [OpenAI's docs](https://developers.openai.com/codex/plugins/build) say its desktop app also reads `.claude-plugin/marketplace.json`; no install has been tried.
- **A private page** cannot install or run anything, and a company login cannot open yours. **Desktop install cards** offer only the signed-in account's catalog (not tried).
- **Agent sync's `SKILLS.md` lists skill folders only,** not plugins, so the panel needs its own list. This Mac's `settings.json` names no plugins; the old Mac's backup enables 43.
- **A mod** can draw the panel and install from a button in Claude Code (terminal and local desktop sessions). A plain skill can only list and have Claude run commands, though it also works in claude.ai and Codex. Mod chosen; untried (from the 2.1.358 mod API).

**Your 15 account uploads** (matched by name; all three matches differ in content from the upload):

| Upload | Installs from |
| --- | --- |
| `jot` | `jot` in `shawn-sandy/gleaner` |
| `app-shell` | `app-skill-creator` in `shawn-sandy/app-creator-skill` |
| `voice-guide-interview` | `cm-agent` in `shawn-sandy/cm-agent` (the whole plugin) |

**Exceptions, no marketplace found (12):** `agentics-content-engine`, `ai-native-sdlc-advisor`, `course-study-partner`, `feedback-loop`, `hello-neighbor-provider-app`, `intent-capture`, `page-to-project`, `plan-from-spec`, `pr-review-policy`, `resume-system-builder`, `spec-from-intent`, `youtube-to-blog`. They stay manual (download the ZIP from claude.ai). The three matches install from their marketplace copies.

**Local and project skills** get no Install. A local-only skill stays on its own machine, and a project skill comes with the project. The old Mac's backup holds 70 local skills; a plugin may cover some, such as `hallmark`.

**Scope:**

- A command that saves and refreshes a list of your plugins and skills, with each one's source and whether you use it in Codex, readable without your personal account.
- A mod, shipped as its own marketplace plugin in its own repository.
- Its panel, opened by "show me skills" or a command, showing the list's date and each item as installed, installable, or needing no or manual install, and why.
- An Install button that adds the item's existing marketplace if needed, then installs with the normal Claude Code command, or Codex's for Codex items, showing the source and exact commands before you confirm.
- A plain readable list with each item's commands to copy, for a machine that blocks mods.

**Constraints:**

- Create no marketplace for existing skills, and move none.
- Do not edit `agent-sync` or `agent-restore`.
- Install only from your own list. A plugin can run code as you, and a skill gives Claude instructions, so a marketplace name already pointing somewhere else on this computer is flagged and not installed from.
- A source that cannot be resolved (no repository recorded, or a folder on one computer) is manual, with the reason.
- No update or remove in this version.
- Never accept a marketplace-declared command.
- An install does **not** follow you to other machines, and the panel says so.
- A company may block mods or marketplaces; show the refusal, do not work around it.
- The panel runs in Claude Code only, including for Codex installs.
- The list travels in your private backup repository, so the work machine signs in to your personal GitHub.
- Assumed: it is saved under `~/.claude/reference/`, and only that file is taken from the backup, not a full restore. A shared copy of your setup would include it, so read it before sharing.
- Codex items come from what Codex has installed where you save the list.
- Anthropic directory items are listed as manual.
- The terminal is enough on the work machine.
- Assumed: the list combines the account plugins synced to this computer (an undocumented file), this computer's settings and, once, the old Mac's settings.

**Developer handoff:**

Before starting:

- [ ] Name the mod's repository and approve creating it.
- [ ] Sign in once in a throwaway `CLAUDE_CONFIG_DIR` for the live runs.

Before merging:

- [ ] Say "show me skills" in a local desktop Code session and check the panel opens beside the chat.
- [ ] On the work machine, confirm the company allows the mod, your marketplaces and your personal GitHub sign-in.

**Acceptance criteria:**

- [ ] After installing the mod from a local folder marketplace, "show me skills" opens the panel (terminal run).
- [ ] The list saved from fixture settings and account files holds every plugin and skill in them, with its source (test).
- [ ] With that list, each item shows installed, installable or why not; manual, local and project items have no Install button (`claude plugin test`).
- [ ] Confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing (live run, throwaway folder).
- [ ] Confirming Install on a Codex item shows it in `codex plugin list`, using an empty `CODEX_HOME` (live run).
- [ ] A missing list or Codex CLI, a repo without access, a flagged or blocked source, or a failure after the marketplace was added shows what happened and installs nothing (`claude plugin test`).
- [ ] The saved list, opened without the mod, shows each installable item's commands, ready to copy (test).
- [ ] The saved list holds no secrets, email address or home path (test on a fixture).

**Verification:** Save the list. In a fresh `CLAUDE_CONFIG_DIR`, install the mod, say "show me skills", install `impeccable` and one Codex item, start a new session in each tool and use them.

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Then working changes, test evidence and a PR if requested. Creating a repository and pushing each need your yes.

**Approval:** Draft, not yet up for approval: 8 build checks, limit 6. Convert it to an implementation blueprint, or keep it as a brief?
