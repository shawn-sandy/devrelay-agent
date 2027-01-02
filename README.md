# DevRelay agent skills

Version 0.36.0 — In Claude Code, WCAG Guide now checks interface changes before a pull request opens, and an accessibility failure keeps it from opening; `DEVRELAY_WCAG_CHECK=off` turns that off. Your control room can keep a daily log: one file a day in its own private repository, with a link on every line, off until you say "turn on the daily log". Start of Day is now Session Manager, `/devrelay:session-manager`, since it is run more than once a day; change any scheduled task that names `devrelay:start-of-day`. It asks which model to use, Sonnet, Opus or Fable, and keeps the current one unless you pick another, and it names the session with the date. Control Room confirms a session's work itself, sends it back when a check fails, splits big jobs into sessions and says how risky each pull request is. Session Manager is the rundown of your day: say "start my day" and it records yesterday in your devlog, then says what needs you, what is due, what is running and what finished. Agent Skill Manager is part of DevRelay: in Claude Code, say "show me skills" or run `/agent-skill-manager` to see your saved skills and plugins and install them on another computer. A shared setup copy leaves out your skills list. The gap review of briefs and blueprints now has a fresh reviewer argue how the plan would fail or be misused. It includes Agent Sync and Agent Restore (back up, share and restore your coding-agent setup), due dates on briefs and blueprints, a plan hub that can live in the Enterprise 1970 app, Dependency Alerts, Control Room, WCAG Guide, an optional spec review after a pull request opens (in Claude, ChatGPT, Codex and other agents), Create Setup and Manage Setup, Plan Hub, Implementation Blueprint, Build Task and Build Team, an HTML status view for briefs, and blueprint views that stay in step with progress while a blueprint is built and after its pull request merges. Briefs and blueprints are checked for gaps before you approve them, a long blueprint is offered as linked parts, and both set apart the work only the developer can do and say how the finished result will be proven. The agent runs its own acceptance checks, and a brief or blueprint is built, and can merge, when they pass; it is done when the checks after the release and your own tasks are ticked too. In Claude Code, a hook checks the brief or blueprint you are building on every commit, and asks before you merge unfinished work.

See the [changelog](CHANGELOG.md) for version history and verification limitations, or the [GitHub releases](https://github.com/shawn-sandy/devrelay-agent/releases) for downloadable releases.

DevRelay contains fifteen portable agent skills. Each works on its own, except two: Agent Restore runs the script installed with Agent Sync, and Session Manager reads the plan hub and writes the devlog with the `enterprise` plugin:

- **Implementation Brief**: the short spec, which gives the builder freedom inside guardrails. Write an approval-gated development brief for a small or medium change, saved as a markdown record once approved, with an optional issue and an HTML view showing its status and progress.
- **Implementation Blueprint**: the full spec, which gives the builder a plan to follow. Plan a large or multi-part build as a markdown blueprint, with steps that each carry a Why and a Verify, acceptance criteria, lanes that can run in parallel, and a status and progress view. It works in Claude and ChatGPT.
- **Live Verification**: verify real runtime behavior and persisted outcomes.
- **Repository Security**: read-only GitHub security audit, scoped change preview, explicit approval, and independent verification.
- **Dependency Alerts**: work through a repository's Dependabot alerts. Each fix is tested in the running app, before and after. One that works becomes a pull request; one that breaks something becomes a recommendation. It never merges, and covers npm only so far.
- **Build Team**: split a large build (a full dashboard, page, or front-end or back-end feature) into parts built from one shared spec, in parallel or one at a time, following the repo's own conventions. It starts from a prototype, an approved blueprint, a design or a web page.
- **Build Task**: build one small, one-off task in a single pass from a short approved spec, following the repo's conventions, and save a markdown record of it.
- **Plan Hub**: list your plans, briefs, blueprints, design docs and recaps with their status on one private claude.ai page, refreshed from your artifacts and your saved records on GitHub.
- **Create Setup**: give a skill, plugin or mod you share its own setup. The people who install it fill in a form instead of editing a file.
- **Manage Setup**: open that form, change a setting by asking, or see the settings in force. Create Setup puts a copy in your plugin; in DevRelay it changes DevRelay's own settings.
- **WCAG Guide**: build new UI to WCAG 2.2 AA, or review what exists. Every report gives two results, 2.1 AA (the minimum) and 2.2 AA (the target), with evidence for each finding and a list of what a person still has to check.
- **Control Room**: run work across many repositories from one folder with no code. It starts one session per task, says what proves it is done, confirms that itself, sends failed work back up to twice, and answers "what's going on?". Every merge still asks you. Starting and tracking sessions needs the Claude desktop app. Only setup has been tried live.
- **Session Manager**: one request, first thing or again later, records yesterday in your devlog, then gives a short spoken-style rundown: what needs you, what is due (overdue, due today and blocked release checks), what is running and what finished. It changes nothing but the devlog, and the daily log if you turned that on. The devlog comes from the `enterprise` plugin.
- **Agent Sync**: back up the skills, instructions and settings of Claude Code, Codex and ChatGPT exports to a private git repository, one branch per computer, or write a cleaned copy to share. Needs Python and git.
- **Agent Restore**: preview, then restore an agent-sync backup, a shared copy or a `settings-sync` backup. It deletes nothing and keeps a copy of each file it replaces.

The marketplace manifest is at `.claude-plugin/marketplace.json`. The plugin is at `plugins/devrelay`; each skill has its own `SKILL.md`. Use the skills together or independently. No external tool is required by the manifests; live testing depends on the authorized capabilities of the host.

## About the name

The project is called **DevRelay agent skills**.

- **DevRelay**: each skill hands work cleanly to the next stage, like a relay. A brief (the short spec) or a blueprint (the full spec) is handed to a build: one small task to Build Task, a multi-part build to Build Team. Work only a person can do is handed to the developer, and finished work to verification.
- **Agent skills**: these are portable instructions for coding agents such as Claude Code and ChatGPT or Codex. "Skills" on its own is too vague, so we always say "agent skills".
- **The repository keeps the name `devrelay-agent`**, so existing marketplace install paths and links keep working.
- **Skill names describe the job.** For example, `build-team` means bringing in a team for a large build, and `build-task` means building one small task. More generic names such as `code-team` and `dev-team` were considered and rejected.

## Plugin and slash commands

DevRelay (`devrelay@devrelay`) is one plugin containing fifteen invocable skills. In Claude Code, after installing and enabling the plugin, use the following commands:

| Skill | Claude Code slash command | What it does |
| --- | --- | --- |
| [Implementation Brief](plugins/devrelay/skills/implementation-brief/SKILL.md) | `/devrelay:implementation-brief` | Write the short spec: scope a small or medium change with acceptance criteria and wait for approval. |
| [Implementation Blueprint](plugins/devrelay/skills/implementation-blueprint/SKILL.md) | `/devrelay:implementation-blueprint` | Write the full spec: plan a large or multi-part build as a checked markdown blueprint with lanes for Build Team and a status and progress view. For small or medium jobs, use Implementation Brief. |
| [Live Verification](plugins/devrelay/skills/live-verification/SKILL.md) | `/devrelay:live-verification` | Test real runtime behavior, independently verify results, and report blockers. |
| [Repository Security](plugins/devrelay/skills/repository-security/SKILL.md) | `/devrelay:repository-security` | Audit GitHub security settings read-only, preview changes, and apply only explicitly approved changes. |
| [Dependency Alerts](plugins/devrelay/skills/dependency-alerts/SKILL.md) | `/devrelay:dependency-alerts` | Fix Dependabot alerts, compare the running app before and after, and open a pull request for each fix that works. |
| [Build Team](plugins/devrelay/skills/build-team/SKILL.md) | `/devrelay:build-team` | Split a large build into parts built from one shared spec, in parallel or one at a time, following the repo's conventions. Starts from a prototype, an approved blueprint, a design or a web page. For small jobs, use Build Task. |
| [Build Task](plugins/devrelay/skills/build-task/SKILL.md) | `/devrelay:build-task` | Build one small, one-off task in a single pass from a short approved spec, following the repo's conventions, and save a markdown record. |
| [Plan Hub](plugins/devrelay/skills/plan-hub/SKILL.md) | `/devrelay:plan-hub` | List your plans, briefs, blueprints, design docs and recaps with their status on one private page. In Claude Code, `/devrelay-hub` shows it in a pane with a Refresh button. |
| [Create Setup](plugins/devrelay/skills/create-setup/SKILL.md) | `/devrelay:create-setup` | Give a skill, plugin or mod you share its own setup, so people change its settings in a form. They do not need DevRelay. |
| [Manage Setup](plugins/devrelay/skills/manage-setup/SKILL.md) | `/devrelay:manage-setup` | Open, change, save or show your own DevRelay settings, such as which repositories the plan hub reads. |
| [WCAG Guide](plugins/devrelay/skills/wcag-guide/SKILL.md) | `/devrelay:wcag-guide` | Build UI to WCAG 2.2 AA, or review existing UI read-only, with a 2.1 AA and a 2.2 AA result and evidence for each finding. |
| [Control Room](plugins/devrelay/skills/control-room/SKILL.md) | `/devrelay:control-room` | Start, check and track work across repositories from one folder. Starting and tracking sessions needs the Claude desktop app. |
| [Session Manager](plugins/devrelay/skills/session-manager/SKILL.md) | `/devrelay:session-manager` | Record yesterday in the devlog, then say what needs you, what is due, what is running and what finished. |
| [Agent Sync](plugins/devrelay/skills/agent-sync/SKILL.md) | `/devrelay:agent-sync` | Back up your coding-agent setup to a private git repository, or write a cleaned copy to share. |
| [Agent Restore](plugins/devrelay/skills/agent-restore/SKILL.md) | `/devrelay:agent-restore` | Preview and restore that backup, a shared copy or a `settings-sync` backup. |

In Claude Code the plugin also has [Agent Skill Manager](docs/agent-skill-manager.md), a panel rather than a skill: say "show me skills" or run `/agent-skill-manager` to list your saved skills and plugins and install them on another computer.

**Example commands** (enter each in an interactive Claude Code session):

```text
/devrelay:implementation-brief Scope a React dialog accessibility fix and wait for approval.
/devrelay:implementation-blueprint Plan the settings-page rebuild as a blueprint; ask me before drafting.
/devrelay:live-verification Verify the dialog fix in an isolated browser; report evidence, do not merge.
/devrelay:repository-security Audit this GitHub repository read-only; do not change settings.
/devrelay:dependency-alerts Fix this repository's Dependabot alerts and show me what is safe to merge.
/devrelay:build-team Build out the full dashboard from docs/prototypes/dashboard.html; ask before building.
/devrelay:build-task Add an empty state to the projects list; show me the spec before building.
/devrelay:create-setup Give the skill in skills/notes a setup; show me the settings before writing anything.
/devrelay:manage-setup open
/devrelay:wcag-guide Review the checkout page against WCAG 2.1 and 2.2 AA; do not change anything.
/devrelay:control-room What is going on?
/devrelay:session-manager Start my day.
/devrelay:agent-sync Back up my agent settings and tell me what was left out.
/devrelay:agent-restore Preview a restore from my backup; change nothing until I say yes.
```

The command names follow [Claude Code's documented plugin skill namespace](https://code.claude.com/docs/en/skills). Actual DevRelay invocation in Claude Code remains unverified. In ChatGPT, select the installed skill or ask for it by name in plain language; do not assume Claude Code slash commands work there.

## Records

Implementation Brief, Implementation Blueprint and Build Task each save a markdown record once work is approved or built, so you keep a history of what was scoped and done. Both use the same location:

1. The host's plans folder for the project, if one is configured (for example `plansDirectory` in Claude Code's `.claude/settings.json`).
2. Otherwise `docs/devrelay/` at the repository root.

Files are named `YYYY-MM-DD-<task-slug>-brief.md`, `YYYY-MM-DD-<slug>-blueprint.md` or `YYYY-MM-DD-<task-slug>-task.md`. A blueprint record is also its progress record: ticked steps and criteria in the markdown drive its status and progress bar. Records are written but not committed, except that saying yes to an issue pushes the approved brief or blueprint so the issue can link to it. Tell the skill not to keep one if you don't want it.

## Validation status

The original two skill definitions have been validated and installed in ChatGPT as personal skills. This marketplace bundle has been checked for manifest syntax, source paths, skill names, and metadata assets. Repository Security is structurally validated and its Python audit helper is tested with mocked GitHub responses; live installation and authenticated audit have not been verified. Marketplace import and actual execution in Claude Code or other agents have not yet been verified. Claude Code and other agent compatibility is not yet confirmed. Public availability does not imply runtime compatibility. The [ChatGPT and Codex install steps](#install-in-chatgpt-and-codex) come from OpenAI's documentation and have not been tested, and WCAG Guide's build and review have not been checked in ChatGPT.

## Quick usage examples

Once the skills are available in your agent, ask in plain language. Select the installed skill explicitly if the agent does not pick it up automatically. Exact invocation syntax depends on the host.

### Implementation Brief — before coding

> Use Implementation Brief to scope a keyboard accessibility fix for the React dialog. Preserve its public API, require focus restoration and Escape-key tests, and wait for my approval.

Expected: a concise brief with goal, scope, constraints, acceptance criteria, verification, delivery, and an approval request. No implementation starts yet.

### Implementation Blueprint — before a large build

> Blueprint the move of our settings pages to the new design system. Split it into lanes Build Team can run, and wait for my approval.

Expected: one round of questions, then a markdown blueprint that passes its check, with an HTML view showing status and progress and a copy-ready build prompt for your coding agent. Delivered as a Claude artifact where the host has artifacts, otherwise as `.md` and `.html` files.

To make blueprints your default for planning, opt in by adding one line to your own `CLAUDE.md` or `AGENTS.md`: `When I ask you to plan work, use the implementation-blueprint skill.` Nothing changes your setup automatically.

### Live Verification — before merging

> Use Live Verification to test this dialog fix in an isolated browser session. Check keyboard interaction, focus restoration, and regressions. Report actual results and blockers; do not merge.

Expected: evidence from the exact candidate, with automated checks separated from live outcomes.

### Repository Security — before hardening

> Use Repository Security to audit the current GitHub repository. Verify its identity, review branch protection, dependency alerts, scanning and workflow permissions, and show proposed changes only. Do not modify settings.

Expected: a read-only audit with verified findings, unknowns, risks and recommendations. Explicit approval is required before changes.

### Dependency Alerts — when GitHub reports a vulnerable package

> Fix my Dependabot alerts in owner/repo. Show me what is safe to merge and what breaks.

Expected: up to three pull requests, each with the alerts it clears, what was checked and before and after pictures. Then a report with every other alert and the reason it is still open.

### Create Setup — before sharing a skill

> Create a setup for my notes skill. Work from the skill itself, and show me the settings before you write anything.

Expected: one round of questions, then a table of settings to approve. After a yes, your plugin has its own setup skill: people say "open setup", change the form, press Save and say "save my setup". See the [usage guide](docs/usage-guide.md#create-setup-and-manage-setup).

### WCAG Guide — while building UI, or to review it

> Review the sign-up form against WCAG. Tell me whether it holds up to 2.1 AA and what 2.2 AA still needs. Do not change anything.

Expected: two results, then each failure with its criterion, place, evidence and fix, best practices kept apart, and a list of what could not be checked. It never declares a page compliant.

### Combine all three

> Prepare an implementation brief for the dialog fix. Wait for approval, then implement only the approved scope and use Live Verification to validate it. Before release, use Repository Security for a read-only audit. Report the results without merging or publishing.

See the [full usage guide](docs/usage-guide.md) for more prompts, expected outputs, approval boundaries and troubleshooting.

## Install in Claude Code

Review the source, then run these commands inside Claude Code:

```text
/plugin marketplace add shawn-sandy/devrelay-agent
/plugin install devrelay@devrelay
```

To pin a release, use `shawn-sandy/devrelay-agent#v<version>` as the marketplace source instead, with a version from the [releases page](https://github.com/shawn-sandy/devrelay-agent/releases). See [Anthropic's plugin installation documentation](https://code.claude.com/docs/en/plugins/install).

To use live browser verification with Claude Code's Chrome integration, install the [Claude in Chrome extension](https://code.claude.com/docs/en/chrome), launch `claude --chrome`, then check the connection with `/chrome`. Browser access is optional; the skill works with the authorized runtime tools available. Actual Claude Code execution has not yet been verified.

## Install in ChatGPT and Codex

These steps follow OpenAI's documentation as read on 2026-12-24. **Neither route has been tested with this DevRelay release**, and menus and plan access can differ from what is written here. Review the source before you install it.

### Upload one skill to ChatGPT

OpenAI's [Skills in ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) article lists Skills for eligible Business, Enterprise, Healthcare and Edu users, subject to workspace settings. It does not list Free, Plus or Pro.

For Implementation Brief, run `python3 scripts/package_standalone_brief.py brief.zip` from the repository root. The exported copy bundles the Blueprint parser, template and reference notes. The full plugin continues to share these files. Run `python3 -m unittest discover -s scripts -p 'test_brief_standalone.py'` to compare the isolated and bundled commands. This checks the local package only. ChatGPT upload and activation still need a workspace test.

1. Zip one skill folder. From the root of a clone of this repository, for WCAG Guide:

   ```bash
   git archive -o wcag-guide.zip HEAD:plugins/devrelay/skills wcag-guide
   ```

2. In ChatGPT, select **Plugins** in the sidebar, then the **Skills** tab in the Plugin Directory.
3. Select **Add**, then **Upload from your computer**, and choose the zip.

The article does not say which file types the upload accepts or how a zip must be laid out, so zipping the folder is unconfirmed. ChatGPT scans an uploaded skill before it is available and can mark it Needs Review or Blocked. A single skill comes without the rest of the plugin, including its hooks.

### Add the DevRelay marketplace

OpenAI documents `.claude-plugin/marketplace.json`, which this repository uses, as a [legacy-compatible marketplace](https://developers.openai.com/codex/plugins/build) for the ChatGPT desktop app and as a Claude-compatible one for [workspace import](https://learn.chatgpt.com/docs/enterprise/plugin-management).

**Workspace admins** can import it from GitHub:

1. Open **Admin** > **Plugins** and select **Add** > **Import marketplace**.
2. In **Source**, enter `https://github.com/shawn-sandy/devrelay-agent`. Leave **Path** empty.
3. Select **Import marketplace** and authorize GitHub access when asked.
4. Review **Import results**, then open the imported plugin to set its installation policy.

**Codex CLI** adds a marketplace with a [documented command](https://developers.openai.com/codex/plugins/build):

```bash
codex plugin marketplace add shawn-sandy/devrelay-agent
```

Then run `codex`, enter `/plugins`, install DevRelay from the DevRelay marketplace and start a new session ([plugin documentation](https://learn.chatgpt.com/docs/plugins)). OpenAI's documentation does not say that the CLI reads `.claude-plugin/marketplace.json`, so this may not find the plugin.

**Your own ChatGPT account, without admin rights:** we found no documented way to add a GitHub marketplace in the ChatGPT web or desktop app.

## Validate the marketplace locally

Install the validation dependency with `python -m pip install -r requirements-dev.txt`, then run `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p "test_*.py"` (Python 3.9 or newer). This checks manifest syntax, source paths, skill names, descriptions, icon references, and OpenAI metadata policies. If present, `policy` may contain only `allow_implicit_invocation` with a boolean value. GitHub Actions runs the same checks on pushes and pull requests. A passing check does not establish live runtime compatibility.

## Project resources

- [Usage guide](docs/usage-guide.md) — prompts, workflows, and troubleshooting.
- [Contributing](CONTRIBUTING.md) — development and pull request guidelines.
- [Security policy](SECURITY.md) — responsible vulnerability reporting.
- [MIT License](LICENSE) — licensing terms.
