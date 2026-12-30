---
status: in-progress
branch: feat/show-skills-mod
type: feature
priority: Medium
difficulty: Medium
created: 2026-12-30
updated: 2026-12-30
repo: shawn-sandy/devrelay-agent
due: 2027-01-06
issue: https://github.com/shawn-sandy/devrelay-agent/issues/115
artifact: bc2dd6a6-7fe1-4d62-a229-b1e879996d90
published: 812544a90c8f
---

# Blueprint: Your skills, one "show me skills" away

**View:** [published page](https://claude.ai/artifact/QEknEQBvA6b7mYgEXrm6o1)

**Issue:** [#115](https://github.com/shawn-sandy/devrelay-agent/issues/115)

## Objective

Saying "show me skills" opens a panel beside the chat listing the skills and plugins you have now, installable from the marketplace it already comes from where it has one, including on a work machine signed in to a company account. Done when: in a fresh `CLAUDE_CONFIG_DIR`, "show me skills" lists your saved skills and plugins, and confirming Install on `impeccable` makes it usable in a new session.

## Scope

- A command that saves and refreshes a list of your plugins and skills, with each one's source and whether you use it in Codex, readable without your personal account.
- A mod, shipped from this repository as its own plugin, listed beside `devrelay` in the same marketplace.
- Its panel, opened by "show me skills" or a command, showing the list's date and each item as installed, installable, or needing no or manual install, and why.
- An Install button that adds the item's existing marketplace if needed, then installs with the normal Claude Code command, or Codex's for Codex items, showing the source and exact commands before you confirm.
- A plain readable list with each item's commands to copy, for a machine that blocks mods.

## Context

Carried from an earlier brief. A mod is a Claude Code add-on that can draw its own panel and run commands.

**What is possible** (checked 2026-12-30):

- No install link exists. `claude://` and `claude-cli://` links only prefill a prompt.
- Claude Code: `claude plugin marketplace add <owner>/<repo>`, then `claude plugin install <name>@<marketplace>`. `impeccable` comes from `pbakaus/impeccable`. `enterprise` and `serve513-admin` are in private repositories.
- Anthropic skills come from `anthropics/skills` in bundles, such as `document-skills@anthropic-agent-skills`. 12 of the 23 synced to this Mac are in it; the other 11 come with the account.
- Codex: `codex plugin marketplace add <owner>/<repo>`, then `codex plugin add <name>@<marketplace>`. The CLI is bundled in the ChatGPT app and is not on `PATH` here. [OpenAI's docs](https://developers.openai.com/codex/plugins/build) say its desktop app also reads `.claude-plugin/marketplace.json`; no install has been tried.
- This Mac's `settings.json` names no plugins; the old Mac's backup enables 43.
- This list is **not** agent sync's `SKILLS.md` from [PR 114](https://github.com/shawn-sandy/devrelay-agent/pull/114) (merged, released as v0.26.0). That one is written by agent sync, lists skill folders only, sits in the backup and is already left out of `share`. This one also holds plugins and sources, is written by the mod and sits in `~/.claude/reference/`, which `share` copies today. It names private skills too, so it gets the same rule.

**Uploads with a marketplace copy** (matched by name; each copy differs in content from the upload):

| Upload | Installs from |
| --- | --- |
| `jot` | `jot` in `shawn-sandy/gleaner` |
| `app-shell` | `app-skill-creator` in `shawn-sandy/app-creator-skill` |
| `voice-guide-interview` | `cm-agent` in `shawn-sandy/cm-agent` (the whole plugin) |

**Manual, no marketplace found (12):** `agentics-content-engine`, `ai-native-sdlc-advisor`, `course-study-partner`, `feedback-loop`, `hello-neighbor-provider-app`, `intent-capture`, `page-to-project`, `plan-from-spec`, `pr-review-policy`, `resume-system-builder`, `spec-from-intent`, `youtube-to-blog`.

**Constraints:**

- Create no marketplace for existing skills, and move none.
- Do not edit `agent-restore`. The only `agent-sync` change is leaving the list out of shared copies.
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

**Delivery:** Start with a throwaway test of the pane and one install, since both are untried. Then working changes, test evidence and a PR if requested. Pushing and opening a PR each need your yes.

## Decisions

- A mod, not a plain skill, because it can show a real panel beside the chat with an Install button.
- The mod lives in this repository, where agent sync is. It was to have its own repository; you changed that on 2026-12-30.
- Assumed: it stays its own plugin, not part of `devrelay`, listed in this repository's `.claude-plugin/marketplace.json`.
- Assumed: the plugin is `your-skills`, in `plugins/your-skills/`, starting at version 0.1.0.
- The list travels in your private backup repository, so the work machine signs in to your personal GitHub.
- Codex items come from what Codex has installed where you save the list.
- Anthropic directory items are listed as manual.
- The three uploads with a marketplace copy install from that copy. The other 12 stay manual (download the ZIP from claude.ai).
- The terminal is enough on the work machine.
- Assumed: the list is one file, `~/.claude/reference/my-skills.md`, readable on its own, with the data the panel reads in a block inside it.
- Assumed: only that file is taken from the backup, not a full restore.
- Assumed: a shared copy never holds the list, as with `SKILLS.md`, because it can name private skills. This takes a small change to `agent-sync`, built on PR 114, now merged.
- Assumed: the list combines the account plugins synced to this computer (an undocumented file), this computer's settings and, once, the old Mac's settings.
- Assumed: the three upload matches are written into the list by name, because matching names alone could pick a stranger's plugin.

## Files

All paths are in `devrelay-agent`.

- plugins/your-skills/.claude-plugin/plugin.json (new) — the mod's manifest
- plugins/your-skills/hooks/hooks.json (new) — names the module
- plugins/your-skills/hooks/register.tsx (new) — the command, the panel and the Install buttons
- plugins/your-skills/hooks/list.ts (new) — reads the sources and writes the list
- plugins/your-skills/hooks/register.test.tsx (new) — tests on fixtures
- plugins/your-skills/types/index.d.ts (new) — the values the mod keeps
- plugins/your-skills/tests/fixtures/ (new) — settings and account files with no real data
- plugins/your-skills/README.md (new) — install commands and how to fetch the list at work
- .claude-plugin/marketplace.json (modified) — lists the second plugin
- scripts/validate_marketplace.py and scripts/test_marketplace.py (modified) — allow the second plugin and check it
- scripts/check_version_bump.py and scripts/test_version_bump.py (modified) — a change to the mod must raise its version
- .github/workflows/validate.yml (modified) — validates and tests the mod
- README.md (modified) — says there are two plugins
- plugins/devrelay/skills/agent-sync/scripts/agent_sync.py (modified) — `share` leaves the list out
- plugins/devrelay/skills/agent-sync/SKILL.md (modified) — says so
- scripts/test_agent_sync.py (modified) — tests it
- plugins/devrelay/.claude-plugin/plugin.json, CHANGELOG.md, README.md and docs/usage-guide.md (modified) — the `devrelay` version bump for the agent sync change

What a second plugin changes here (read on 2026-12-30):

- `validate_marketplace.py` fails on more than one plugin, and on any plugin name but `devrelay`.
- `check_version_bump.py` watches only `plugins/devrelay`, so a change to the mod could ship without a new version, and people who installed it may not get it.
- The `validate` workflow runs `claude plugin validate --strict` and `claude plugin test` only on `plugins/devrelay`. It pins Claude Code 2.1.353, and step 1 ran on 2.1.358.
- The release job tags and writes notes for `devrelay`'s version only. Assumed: the mod gets no GitHub release or CHANGELOG section of its own, and a merge to `main` publishes it.
- The documented versions (README, CHANGELOG, usage guide) stay `devrelay`'s.

## Developer Handoff

### Before starting

- [x] Sign in once in a throwaway `CLAUDE_CONFIG_DIR` for the live runs. Why you: signing in is yours to do. Blocks: steps 1, 7 and 8. Confirm: say "the test folder is signed in" and where it is.
- [x] Merge agent sync PR 114, or say to build on its branch. Why you: merging is your decision. Blocks: step 3. Confirm: PR 114 shows as merged, or you name the branch.

### Before merging

- [ ] Say "show me skills" in a local desktop Code session and check the panel opens beside the chat. Why you: the agent cannot drive the desktop app's own session. Confirm: the panel is beside the chat with your list.
- [ ] On the work machine, confirm the company allows the mod, your marketplaces and your personal GitHub sign-in. Why you: the agent has no access to that machine or your company's rules. Confirm: the mod installs there, or you say what was refused.

## Steps

### Phase: Prove the untried parts

1. [x] Build a throwaway mod in a scratch folder with one panel and one Install button, and run it, then `claude plugin install` and `codex plugin add` against empty `CLAUDE_CONFIG_DIR` and `CODEX_HOME` folders. Why: "show me skills" opens the panel and confirming Install shows the item in `claude plugin list` and `codex plugin list` all rest on behaviour nobody has tried. Verify: a short note of what opened and what installed; if the panel or an install fails, stop and report before step 2.
   Result (2026-12-30, Claude Code 2.1.358, codex-cli 0.180.0-alpha.5.1): passes.
   - Panel: "show me skills" opened it in a signed-in terminal session with an empty `CLAUDE_CONFIG_DIR`, the mod loaded with `--plugin-dir`.
   - Install button: after focusing the panel with ctrl+x then Tab, Install showed the two commands and `y` confirmed. `claude plugin list` in that folder then showed `impeccable` 4.13.22 enabled, from `pbakaus/impeccable`.
   - Commands run directly: `impeccable` installed into empty `CLAUDE_CONFIG_DIR` and `CODEX_HOME` folders, and each tool listed it. Codex read the `.claude-plugin/marketplace.json`.
   - Problems: the panel did not take focus on open, clicking did nothing, and no clickable button or key hint was evident.
   - Not tried: Cancel in a live run, a Codex install from the panel, using the plugin in a new session.

### Phase: The list

2. [x] Add the plugin in `plugins/your-skills/` with its manifest and an empty panel opened by a command and by "show me skills", list it in `.claude-plugin/marketplace.json`, and update the marketplace check, version check and workflow for two plugins. Why: after installing the mod from a local folder marketplace, "show me skills" opens the panel. Verify: `python3 scripts/validate_marketplace.py` and `python3 -m unittest discover -s scripts -p "test_*.py"` pass, with a case where a mod change without a version bump fails; then add this checkout as a marketplace, install `your-skills@devrelay`, and say "show me skills" in a terminal session.
   Result (2026-12-30): passes.
   - `validate_marketplace.py` passes, 662 tests pass (5 skipped), including the case where a mod change without a version bump fails. `claude plugin validate --strict` passes and the mod's 4 tests pass, on Claude Code 2.1.358. The `validate` workflow has not run, so 2.1.353 is untried.
   - Live: with this checkout added as a marketplace and `your-skills@devrelay` installed in the test folder, typing "show me skills" in a terminal session opened the panel.
   - The install warns that the hooks module "couldn't be checked, so it may approve or rewrite" tool calls, though it hooks none. Not looked into.
3. [x] Bring `main` into this branch, which predates PR 114, and make `share` in `agent_sync.py` leave out `claude/reference/my-skills.md`, with its test, documentation and version bump. Why: a shared copy made by agent sync does not hold the list file; this lands before the save command writes a real one. Verify: `python3 scripts/test_agent_sync.py` passes, with a case where `backup` holds the file and `share` does not.
   Result (2026-12-30): passes. `main` merged in; `python3 scripts/test_agent_sync.py` passes (50 tests), including one where a backup holds the list and a shared copy holds neither it nor a link to it. `devrelay` is 0.28.0, because PR 117 takes 0.27.0.
4. [x] Write the save command in `hooks/list.ts`, reading account files, settings (including a second settings file for the old Mac), local and project skills, `codex plugin list` and the `anthropics/skills` bundles, and writing the one list file. Why: the list saved from fixtures holds every plugin and skill in them, with its source. Verify: `claude plugin test` compares the saved list with the fixtures item by item.
   Result (2026-12-30): passes. `/your-skills save [old settings.json]` writes `reference/my-skills.md`; `claude plugin test` compares it item by item with invented fixtures. Changed from the plan:
   - The account records a marketplace name only, so a source comes from marketplaces recorded on this computer or in the old settings, matched by name or repository name. Otherwise the item is manual.
   - The upload matches are read from `your-skills.json` beside the settings, not written into the public plugin, so no one else is offered them.
   - What the old settings added is carried into later saves.
5. [x] Add to the saved file each installable item's commands, the source reasons for manual items, and redaction of secrets, email addresses and home paths. Why: the list opened without the mod shows each item's commands, and holds no secrets, email address or home path. Verify: `claude plugin test` on a fixture that plants each of the three; then read the file as plain Markdown.
   Result (2026-12-30): passes. `claude plugin test` (10 tests) covers the commands and a fixture that plants a key, an email address, home paths and an address with a password; the file read as plain Markdown. A live save on this Mac, in the test folder with copies of the two account manifests, listed 98 items with no email address or home path. With no old settings file given, 13 had install commands; 40 account plugins had no recorded repository, and no Codex item recorded one. `codex plugin list` once took over 3 minutes, so the save waits up to 5 for it.

### Phase: The panel and Install

6. [x] Draw the panel from the list file, taking its path as a setting, with the date and each item's status and reason. Why: each item shows installed, installable or why not; manual, local and project items have no Install button. Verify: `claude plugin test` with one fixture item of each kind.
   Found in step 2: after the hook drops the typed phrase, Claude Code puts it back in the prompt, so the composer is not empty and focus is refused. Try to clear it before asking for focus.
   Found in step 1: `focus: true` on `$.ui.open` is only a request, honoured while the prompt has the keys over an empty composer. Ask for focus on open, test it from the typed phrase, and always show on screen how to reach the panel and which keys press Install, Confirm and Cancel (ctrl+x then Tab, then `i`, `y` or `n` in the test), without relying on clicks.
   Result (2026-12-30): passes. `claude plugin test` covers one item of each kind on a pretend computer. The panel has three views (can install, installed, no install), pages, a key hint on screen, and a `listPath` setting. It reads what is installed when it opens.

7. [x] Add the Claude Code Install button with a confirm showing the source and exact commands. Why: confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing. Verify: live run in the throwaway folder, once cancelling and once confirming.
   Result (2026-12-30): passes. Live in a terminal session in the test folder: "show me skills" opened the panel with the keys (the prompt is now emptied, so `1` worked without ctrl+x), Cancel left the computer unchanged, and Confirm added `pbakaus/impeccable` and installed `impeccable`, which `claude plugin list` shows. A dialog from another plugin holding the prompt stopped the phrase on the first run.
8. [x] Add the Codex Install button, finding the `codex` program on `PATH` or inside the ChatGPT app. Why: confirming Install on a Codex item shows it in `codex plugin list`. Verify: live run using an empty `CODEX_HOME`.
   Result (2026-12-30): passes. Live with an empty `CODEX_HOME`: Confirm on the Codex item added `pbakaus/impeccable` and installed it, and `codex plugin list` shows `impeccable@impeccable` installed and enabled. It takes a minute or more on an empty Codex folder.
9. [x] Handle a missing list or Codex CLI, a repository without access, a flagged or blocked source and a failure after the marketplace was added. Why: each shows what happened and installs nothing. Verify: `claude plugin test`, one case for each.
   Result (2026-12-30): passes. `claude plugin test` has one case each for a missing list, a missing Codex program, a repository without access, a blocked source, a source that points elsewhere and a failure after the marketplace was added, plus a list edited to carry shell syntax.

### Phase: Ship

10. [x] Write the mod's `README.md` with the two commands that install it and the `git show` command that takes only the list file from the backup, mention the mod in the root README, then, with your yes, push and open the pull request. Why: the walk in Verification starts on a machine that has neither the mod nor the list. Verify: follow the README in a fresh clone and a fresh `CLAUDE_CONFIG_DIR`.
   Result (2026-12-30): passes. The mod and root READMEs say how to install it and fetch the list. Walked in a fresh clone and an empty `CLAUDE_CONFIG_DIR`: the two install commands (from the pushed branch) installed `your-skills`, and the `git show` command took only the list from a backup Agent Sync made of an invented computer. The branch is pushed with its pull request.

## Acceptance Criteria

- [x] After installing the mod from a local folder marketplace, "show me skills" opens the panel (terminal run).
- [x] The list saved from fixture settings and account files holds every plugin and skill in them, with its source (test).
- [x] With that list, each item shows installed, installable or why not; manual, local and project items have no Install button (`claude plugin test`).
- [x] Confirming Install on `impeccable` adds its marketplace and shows it in `claude plugin list`; cancelling changes nothing (live run, throwaway folder).
- [x] Confirming Install on a Codex item shows it in `codex plugin list`, using an empty `CODEX_HOME` (live run).
- [x] A missing list or Codex CLI, a repo without access, a flagged or blocked source, or a failure after the marketplace was added shows what happened and installs nothing (`claude plugin test`).
- [x] The saved list, opened without the mod, shows each installable item's commands, ready to copy (test).
- [x] The saved list holds no secrets, email address or home path (test on a fixture).
- [x] A shared copy made by agent sync does not hold the list file, while a backup does (test).
- [ ] `claude plugin validate` and `claude plugin test` pass for `plugins/your-skills`, in this checkout and in the `validate` workflow.

## Verification

Save the list. In a fresh `CLAUDE_CONFIG_DIR`, install the mod, say "show me skills", install `impeccable` and one Codex item, start a new session in each tool and use them.
