---
status: draft
type: feature
priority: Medium
difficulty: Medium
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
due: 2027-01-06
artifact: bc2dd6a6-7fe1-4d62-a229-b1e879996d90
published: e2518aaba401
---

# Blueprint: Your skills, one "show me skills" away

**View:** [published page](https://claude.ai/artifact/QEknEQBvA6b7mYgEXrm6o1)

## Objective

Saying "show me skills" opens a panel beside the chat listing the skills and plugins you have now, installable from the marketplace it already comes from where it has one, including on a work machine signed in to a company account. Done when: in a fresh `CLAUDE_CONFIG_DIR`, "show me skills" lists your saved skills and plugins, and confirming Install on `impeccable` makes it usable in a new session.

## Scope

- A command that saves and refreshes a list of your plugins and skills, with each one's source and whether you use it in Codex, readable without your personal account.
- A mod, shipped as its own marketplace plugin in its own repository.
- Its panel, opened by "show me skills" or a command, showing the list's date and each item as installed, installable, or needing no or manual install, and why.
- An Install button that adds the item's existing marketplace if needed, then installs with the normal Claude Code command, or Codex's for Codex items, showing the source and exact commands before you confirm.
- A plain readable list with each item's commands to copy, for a machine that blocks mods.

## Context

Carried from [the brief](2026-12-30-show-skills-mod-brief.md). A mod is a Claude Code add-on that can draw its own panel and run commands.

**What is possible** (checked 2026-12-30):

- No install link exists. `claude://` and `claude-cli://` links only prefill a prompt.
- Claude Code: `claude plugin marketplace add <owner>/<repo>`, then `claude plugin install <name>@<marketplace>`. `impeccable` comes from `pbakaus/impeccable`. `enterprise` and `serve513-admin` are in private repositories.
- Anthropic skills come from `anthropics/skills` in bundles, such as `document-skills@anthropic-agent-skills`. 12 of the 23 synced to this Mac are in it; the other 11 come with the account.
- Codex: `codex plugin marketplace add <owner>/<repo>`, then `codex plugin add <name>@<marketplace>`. The CLI is bundled in the ChatGPT app and is not on `PATH` here. [OpenAI's docs](https://developers.openai.com/codex/plugins/build) say its desktop app also reads `.claude-plugin/marketplace.json`; no install has been tried.
- Agent sync's `SKILLS.md` lists skill folders only, not plugins. This Mac's `settings.json` names no plugins; the old Mac's backup enables 43.

**Uploads with a marketplace copy** (matched by name; each copy differs in content from the upload):

| Upload | Installs from |
| --- | --- |
| `jot` | `jot` in `shawn-sandy/gleaner` |
| `app-shell` | `app-skill-creator` in `shawn-sandy/app-creator-skill` |
| `voice-guide-interview` | `cm-agent` in `shawn-sandy/cm-agent` (the whole plugin) |

**Manual, no marketplace found (12):** `agentics-content-engine`, `ai-native-sdlc-advisor`, `course-study-partner`, `feedback-loop`, `hello-neighbor-provider-app`, `intent-capture`, `page-to-project`, `plan-from-spec`, `pr-review-policy`, `resume-system-builder`, `spec-from-intent`, `youtube-to-blog`.

**Constraints:**

- Create no marketplace for existing skills, and move none.
- Do not edit `agent-sync` or `agent-restore`.
- Install only from your own list. A plugin can run code as you, and a skill gives Claude instructions, so a marketplace name already pointing somewhere else on this computer is flagged and not installed from.
- A source that cannot be resolved (no repository recorded, or a folder on one computer) is manual, with the reason.
- No update or remove in this version.
- Never accept a marketplace-declared command.
- Local and project skills get no Install. An install does **not** follow you to other machines, and the panel says so.
- A company may block mods or marketplaces; show the refusal, do not work around it.
- The panel runs in Claude Code only, including for Codex installs.

**Risks:**

- The mod panel, its buttons and both install routes are untried. Step 1 tests them before anything is built on them.
- The account's plugin list is read from an undocumented file that an update could change. The save command says so and stops rather than writing a short list.

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Then working changes, test evidence and a PR if requested. Creating a repository and pushing each need your yes.

## Decisions

- A mod, not a plain skill, because it can show a real panel beside the chat with an Install button.
- The mod ships from its own repository and marketplace, because that is how you ship skills.
- The list travels in your private backup repository, so the work machine signs in to your personal GitHub.
- Codex items come from what Codex has installed where you save the list.
- Anthropic directory items are listed as manual.
- The three uploads with a marketplace copy install from that copy. The other 12 stay manual (download the ZIP from claude.ai).
- The terminal is enough on the work machine.
- Assumed: the list is one file, `~/.claude/reference/my-skills.md`, readable on its own, with the data the panel reads in a block inside it.
- Assumed: only that file is taken from the backup, not a full restore. A shared copy of your setup would include it, so read it before sharing.
- Assumed: the list combines the account plugins synced to this computer (an undocumented file), this computer's settings and, once, the old Mac's settings.
- Assumed: the three upload matches are written into the list by name, because matching names alone could pick a stranger's plugin.

## Files

All paths are in the mod's new repository, not in `devrelay-agent`.

- .claude-plugin/plugin.json (new) — the mod's manifest
- .claude-plugin/marketplace.json (new) — its own marketplace
- hooks/register.tsx (new) — the command, the panel and the Install buttons
- hooks/list.ts (new) — reads the sources and writes the list
- hooks/register.test.tsx (new) — tests on fixtures
- tests/fixtures/ (new) — settings and account files with no real data
- README.md (new) — install commands and how to fetch the list at work

## Developer Handoff

### Before starting

- [ ] Name the mod's repository and approve creating it. Why you: it is a new repository under your account. Blocks: steps 2 to 9. Confirm: say the name, and public or private.
- [ ] Sign in once in a throwaway `CLAUDE_CONFIG_DIR` for the live runs. Why you: signing in is yours to do. Blocks: steps 1, 6 and 7. Confirm: say "the test folder is signed in" and where it is.

### Before merging

- [ ] Say "show me skills" in a local desktop Code session and check the panel opens beside the chat. Why you: the agent cannot drive the desktop app's own session. Confirm: the panel is beside the chat with your list.
- [ ] On the work machine, confirm the company allows the mod, your marketplaces and your personal GitHub sign-in. Why you: the agent has no access to that machine or your company's rules. Confirm: the mod installs there, or you say what was refused.

## Steps

### Phase: Prove the untried parts

1. Build a throwaway mod in a scratch folder with one panel and one Install button, and run it, then `claude plugin install` and `codex plugin add` against empty `CLAUDE_CONFIG_DIR` and `CODEX_HOME` folders. Why: "show me skills" opens the panel and confirming Install shows the item in `claude plugin list` and `codex plugin list` all rest on behaviour nobody has tried. Verify: a short note of what opened and what installed; if the panel or an install fails, stop and report before step 2.

### Phase: The list

2. Create the mod's repository locally with `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` and an empty panel opened by a command and by "show me skills". Why: after installing the mod from a local folder marketplace, "show me skills" opens the panel. Verify: add the folder as a marketplace, install, and say "show me skills" in a terminal session.
3. Write the save command in `hooks/list.ts`, reading account files, settings (including a second settings file for the old Mac), local and project skills, `codex plugin list` and the `anthropics/skills` bundles, and writing the one list file. Why: the list saved from fixtures holds every plugin and skill in them, with its source. Verify: `claude plugin test` compares the saved list with the fixtures item by item.
4. Add to the saved file each installable item's commands, the source reasons for manual items, and redaction of secrets, email addresses and home paths. Why: the list opened without the mod shows each item's commands, and holds no secrets, email address or home path. Verify: `claude plugin test` on a fixture that plants each of the three; then read the file as plain Markdown.

### Phase: The panel and Install

5. Draw the panel from the list file, taking its path as a setting, with the date and each item's status and reason. Why: each item shows installed, installable or why not; manual, local and project items have no Install button. Verify: `claude plugin test` with one fixture item of each kind.
6. Add the Claude Code Install button with a confirm showing the source and exact commands. Why: confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing. Verify: live run in the throwaway folder, once cancelling and once confirming.
7. Add the Codex Install button, finding the `codex` program on `PATH` or inside the ChatGPT app. Why: confirming Install on a Codex item shows it in `codex plugin list`. Verify: live run using an empty `CODEX_HOME`.
8. Handle a missing list or Codex CLI, a repository without access, a flagged or blocked source and a failure after the marketplace was added. Why: each shows what happened and installs nothing. Verify: `claude plugin test`, one case for each.

### Phase: Ship

9. Write `README.md` with the two commands that install the mod and the `git show` command that takes only the list file from the backup, then, with your yes, create the repository and push. Why: the walk in Verification starts on a machine that has neither the mod nor the list. Verify: follow the README in a fresh clone and a fresh `CLAUDE_CONFIG_DIR`.

## Acceptance Criteria

- [ ] After installing the mod from a local folder marketplace, "show me skills" opens the panel (terminal run).
- [ ] The list saved from fixture settings and account files holds every plugin and skill in them, with its source (test).
- [ ] With that list, each item shows installed, installable or why not; manual, local and project items have no Install button (`claude plugin test`).
- [ ] Confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing (live run, throwaway folder).
- [ ] Confirming Install on a Codex item shows it in `codex plugin list`, using an empty `CODEX_HOME` (live run).
- [ ] A missing list or Codex CLI, a repo without access, a flagged or blocked source, or a failure after the marketplace was added shows what happened and installs nothing (`claude plugin test`).
- [ ] The saved list, opened without the mod, shows each installable item's commands, ready to copy (test).
- [ ] The saved list holds no secrets, email address or home path (test on a fixture).
- [ ] `claude plugin validate` and `claude plugin test` pass in the mod's repository.

## Verification

Save the list. In a fresh `CLAUDE_CONFIG_DIR`, install the mod, say "show me skills", install `impeccable` and one Codex item, start a new session in each tool and use them.

## Open Questions

- Should the mod's repository be public? Assumed: yes, so the mod installs without a sign-in. It holds none of your list. You confirm when you name it.
