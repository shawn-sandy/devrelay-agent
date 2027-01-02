# DevRelay agent skills: usage guide

DevRelay agent skills are portable instructions for coding agents; see [About the name](../README.md#about-the-name) for why. DevRelay v0.37.0 provides fifteen agent skills: Implementation Brief, Implementation Blueprint, Build Task, Build Team, Live Verification, Repository Security, Dependency Alerts, Plan Hub, Create Setup, Manage Setup, WCAG Guide, Control Room, Session Manager, Agent Sync and Agent Restore. Use them separately or together; Agent Restore needs Agent Sync installed, and the devlog step of Session Manager needs the `enterprise` plugin. [Read the README](../README.md) for installation and [changelog](../CHANGELOG.md) for verified compatibility.

## Getting started

1. Install the marketplace/plugin where supported, or load the individual skill folder using the host's supported mechanism.
2. Open the target repository or provide its exact URL. Never assume a remote or branch when the identity is ambiguous.
3. Invoke a skill by name in natural language, or select it using your host's skill selector.
4. Review the result and approve only the exact next action you want.

Installation steps are in the README for [Claude Code](../README.md#install-in-claude-code) and for [ChatGPT and Codex](../README.md#install-in-chatgpt-and-codex): uploading one skill, or adding the marketplace. The ChatGPT and Codex steps follow OpenAI's documentation and have not been tested with this DevRelay release. In ChatGPT, use the installed skill where available and connect GitHub when an authorized repository operation requires it. ChatGPT marketplace import and Claude Code live execution remain unverified; the ChatGPT connector smoke test for v0.2.0 was partial. GitHub CLI authentication and repository permissions are separate from skill installation.

## Plugin and command reference

DevRelay (`devrelay@devrelay`) is one plugin containing fifteen invocable skills. In Claude Code, after installing and enabling the plugin, use the following commands:

| Skill | Claude Code slash command | What it does |
| --- | --- | --- |
| [Implementation Brief](../plugins/devrelay/skills/implementation-brief/SKILL.md) | `/devrelay:implementation-brief` | Write the short spec: scope a small or medium change with acceptance criteria and wait for approval. |
| [Implementation Blueprint](../plugins/devrelay/skills/implementation-blueprint/SKILL.md) | `/devrelay:implementation-blueprint` | Write the full spec: plan a large or multi-part build as a checked markdown blueprint with lanes for Build Team and a status and progress view. For small or medium jobs, use Implementation Brief. |
| [Live Verification](../plugins/devrelay/skills/live-verification/SKILL.md) | `/devrelay:live-verification` | Test real runtime behavior, independently verify results, and report blockers. |
| [Repository Security](../plugins/devrelay/skills/repository-security/SKILL.md) | `/devrelay:repository-security` | Audit GitHub security settings read-only, preview changes, and apply only explicitly approved changes. |
| [Dependency Alerts](../plugins/devrelay/skills/dependency-alerts/SKILL.md) | `/devrelay:dependency-alerts` | Fix Dependabot alerts, compare the running app before and after, and open a pull request for each fix that works. |
| [Build Team](../plugins/devrelay/skills/build-team/SKILL.md) | `/devrelay:build-team` | Split a large build into parts built from one shared spec, in parallel or one at a time, following the repo's conventions. Starts from a prototype, an approved blueprint, a design or a web page. For small jobs, use Build Task. |
| [Build Task](../plugins/devrelay/skills/build-task/SKILL.md) | `/devrelay:build-task` | Build one small, one-off task in a single pass from a short approved spec, following the repo's conventions, and save a markdown record. |
| [Plan Hub](../plugins/devrelay/skills/plan-hub/SKILL.md) | `/devrelay:plan-hub` | List your plans, briefs, blueprints, design docs and recaps with their status on one private page. In Claude Code, `/devrelay-hub` shows it in a pane with a Refresh button. |
| [Create Setup](../plugins/devrelay/skills/create-setup/SKILL.md) | `/devrelay:create-setup` | Give a skill, plugin or mod you share its own setup, so people change its settings in a form. They do not need DevRelay. |
| [Manage Setup](../plugins/devrelay/skills/manage-setup/SKILL.md) | `/devrelay:manage-setup` | Open, change, save or show your own DevRelay settings, such as which repositories the plan hub reads. |
| [WCAG Guide](../plugins/devrelay/skills/wcag-guide/SKILL.md) | `/devrelay:wcag-guide` | Build UI to WCAG 2.2 AA, or review existing UI read-only, with a 2.1 AA and a 2.2 AA result and evidence for each finding. |
| [Control Room](../plugins/devrelay/skills/control-room/SKILL.md) | `/devrelay:control-room` | Start, check and track work across repositories from one folder. Starting and tracking sessions needs the Claude desktop app. |
| [Session Manager](../plugins/devrelay/skills/session-manager/SKILL.md) | `/devrelay:session-manager` | Record yesterday in the devlog, then say what needs you, what is due, what is running and what finished. |
| [Agent Sync](../plugins/devrelay/skills/agent-sync/SKILL.md) | `/devrelay:agent-sync` | Back up your coding-agent setup to a private git repository, or write a cleaned copy to share. |
| [Agent Restore](../plugins/devrelay/skills/agent-restore/SKILL.md) | `/devrelay:agent-restore` | Preview and restore that backup, a shared copy or a `settings-sync` backup. |

In Claude Code the plugin also has [Agent Skill Manager](agent-skill-manager.md): say "show me skills" or run `/agent-skill-manager` to open a panel of your saved skills and plugins.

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
/devrelay:control-room Turn on the daily log.
```

The command names follow [Claude Code's documented plugin skill namespace](https://code.claude.com/docs/en/skills). Actual DevRelay invocation in Claude Code remains unverified. In ChatGPT, select the installed skill or ask for it by name in plain language; do not assume Claude Code slash commands work there.

## Agent Sync and Agent Restore

Both need Python 3.9 or newer and git.

> Back up my agent settings to the private repository at ~/repos/agent-backup, and tell me what was left out.

Expected: one branch for this computer, the commit and whether it was pushed, each file left out because it looks like it holds a secret, and how many skills synced from your claude.ai account were skipped. The backup's `SKILLS.md` lists your skills.

> On this new computer, preview a restore from https://github.com/me/agent-backup. Change nothing until I say yes.

Expected: the computers to choose from, what would be added and replaced, what is skipped, every hook, script and command that would run, and a request for a yes.

## Brief or blueprint?

A brief gives the builder freedom inside guardrails. A blueprint gives the builder a plan to follow.

| | Brief | Blueprint |
| --- | --- | --- |
| **What it is** | The short spec, on one screen | The full spec |
| **What it settles** | The goal, your decisions, the limits and the checks | All of that, plus the steps, their order and who owns which files |
| **Who decides how** | The builder | The blueprint |
| **Use it for** | A small or medium change with a clear outcome | A large or multi-part build, or one that several builders share |

If you are not sure, start with a brief. The agent offers a blueprint when a brief gets too big.

## Implementation Brief

Use this before coding when a concise agreement on scope is enough.

**Example: accessibility fix**

> Use Implementation Brief to scope a fix for a React dialog that loses focus when closed. Preserve the public component API. Include keyboard and focus-restoration acceptance checks. Wait for approval.

**Example: reporting regression**

> Write an implementation brief to align first-time guest counts across the dashboard and export. Preserve existing reporting windows and require cross-year regression tests. Do not implement yet.

**Expected result:** a short goal, scope, constraints, acceptance criteria, verification, delivery, and an explicit approval question. The first draft is shown, then [checked for gaps](#gap-check) before you are asked to approve it. A brief is the short spec; for the full one, with numbered steps, use Implementation Blueprint. It is also shown as an HTML page with its status (draft, approved, in-progress, built, done) and a progress bar from its ticked build checks; in Claude that page is one artifact that is updated after each revision and status change, and elsewhere the HTML file is handed over beside the markdown. The markdown is the only source of truth. Once approved, the final brief is saved as a markdown record (see [Records](../README.md#records)) with an [issue](#issues-for-approved-work) if you chose one. After approving, separately ask the agent to implement the agreed scope; merging, releasing, or production deployment requires separate authorization.

## Live Verification

Use this to evaluate actual behavior after implementation, before a merge or release.

**Example: accessibility validation**

> Use Live Verification on the exact candidate build. In an isolated browser session, open the dialog, test Tab and Escape, confirm focus returns to the trigger, and check protected behavior. Report actual evidence separately from unit tests. Do not merge.

**Example: integration testing**

> Verify this feature with disposable test data. Test success, cancellation and a stale preview; independently read the persisted result and remove only authorized test artifacts. Report blocked or untested cases.

**Expected result:** exact candidate identity; scenario, expected and actual evidence, pass/fail/blocked/not run; automated results separate from live checks; defects, limitations, cleanup, and readiness. A passing unit test is not proof of live behavior.

## Repository Security

Use this to audit a GitHub repository before hardening. Start read-only.

**Example: current repository**

> Use Repository Security to identify the current GitHub repository, verify its default branch and permissions, then run a read-only security audit. Show risks, unknowns, and prioritized recommendations without changing settings.

**Example: explicit target**

> Audit owner/repo with Repository Security. Review branch protection, rulesets, dependency alerts, code and secret scanning configuration, and GitHub Actions permissions. Explain effects on CI and releases. Do not apply changes.

**Example: approved change**

> Preview enabling required pull request reviews on main. Include the current setting, exact proposed value, workflow impact and rollback method. Wait for approval.

After reviewing a specific preview, an approval can name the exact repository, branch, proposed setting and accepted impact. The agent must recheck the baseline before applying approved changes and independently verify the resulting setting. A changed baseline requires fresh approval. No other setting is authorized.

**Optional CLI helper:** from the repository-security skill directory, run:

```sh
python3 scripts/audit.py OWNER/REPO
```

Requires Python 3 and authenticated GitHub CLI. The script accepts an explicit repository argument and performs GET requests only. Repository detection is handled by the agent, not the script. The helper reports bounded alert samples and does not retrieve raw secret-scanning alerts. Unsupported, unavailable or denied checks are unknown, not a pass. The agent uses a connector or other authorized tools for additional checks where supported. The skill does not substitute for a source-code vulnerability audit.

## Dependency Alerts

Use this when GitHub reports vulnerable packages, or on a schedule. It covers npm and `package-lock.json`.

**Example: one repository**

> Fix the Dependabot alerts in owner/repo. The sign-in page and everything under /orders must never break.

**Example: Dependabot's own pull request**

> Is Dependabot's pull request 42 safe to merge? Test it in the running app first.

**Expected result:** related packages are fixed together, and a major upgrade always alone. For each fix the agent builds, type-checks and tests the app and opens its pages at computer and phone size, before and after. A fix that works becomes a pull request, at most three in one run. A fix that breaks something gets no pull request: you get the evidence and one recommendation. Every alert is in the report with its result. What failed before the fix is listed as already failing. A second run finds the pull requests of the first and opens no duplicates.

**What it never does:** merge, dismiss an alert, turn off a check, edit a test to make it pass, or use live data. A page it cannot open with sample data is listed as not checked.

**Settings:** a repository can name its commands, pages and sample values in `.devrelay/dependency-alerts.json`; see [the format](../plugins/devrelay/skills/dependency-alerts/references/settings.md). Without it, the agent works them out and says what it chose.

**On a schedule:** ask for it and name the repositories and the day. Nothing is scheduled until you say so.

It needs git, Node 20 or newer, Python 3.9 or newer, and the GitHub CLI signed in with access to Dependabot alerts. Checking pages needs Playwright or another browser the agent can use.

## Implementation Blueprint

A blueprint is the full spec. Use it before a large or multi-part build: a migration, a feature spanning several pull requests, or work Build Team will run in parallel. For a small or medium change, Implementation Brief is enough; see [Brief or blueprint?](#brief-or-blueprint).

**Example: plan a multi-part build**

> Blueprint the move of our settings pages to the new design system. Split it into lanes Build Team can run in parallel, and wait for my approval.

Expected: one round of questions, then a markdown blueprint. Every step carries a Why and a Verify, the acceptance criteria are checkable, and lanes own separate files. The blueprint passes its check before you see it. The first draft is shown, then [checked for gaps](#gap-check) before you are asked to approve it. The agent runs the helper from the installed skill's own folder, `python3 <skill folder>/scripts/blueprint.py check <blueprint.md>`, or walks the same rules by hand. In a copy of this repository the skill folder is `plugins/devrelay/skills/implementation-blueprint`. An HTML view shows status and a progress bar computed from the ticked boxes in the markdown. In Claude it arrives as an artifact where available; in ChatGPT and other agents, as `.md` and `.html` files. Once you approve it, the record is saved (see [Records](../README.md#records)), an [issue](#issues-for-approved-work) is created if you chose one, and nothing is built until you ask. When the pull request for a published brief or blueprint merges, the page is republished from the markdown; in Claude Code a plugin hook reminds the session after `gh pr merge`, but a merge clicked on GitHub is not seen. For a blueprint, the next closing step catches it. A brief published before its `published:` value was recorded gets no reminder.

**Long blueprints.** A draft with more than 10 steps and no lanes, or with more than 4 lanes besides the final `lead` lane, is offered as linked parts before you approve it. Each part is a complete blueprint that leaves the project working, with its own branch, pull request and issue. You see and approve them all at once, and a later part is checked against what the earlier one delivered before it is built. Say no and the blueprint stays whole. A lane with more than 6 steps is regrouped only when its steps are not related.

**Tracking progress.** The markdown is the only source of truth. As work lands, steps and criteria are ticked in the `.md` file and the view is regenerated. Status moves from draft to approved, in progress, built and done. **Built** means every step and build check is ticked: coding is finished and the work can merge. **Done** means everything is ticked, including checks after the release and your own tasks. The page shows three lists, Build checks, After release and Yours, and one progress bar for the build with the rest counted beside it, for example "Built, 2 after release, 2 waiting on you".

**Checks and merging.** This is the same for briefs. Each check covers one thing and says how it will be proven. Before a document is built, the agent does the walk in its Verification section once, from start to finish, and notes what it ran and saw there in a `Ran:` line. Every blueprint has that section, and so does every brief created from 2026-12-26 on; without it, the check fails. The agent runs every build check itself before it opens a pull request. One it cannot finish stays open with a `Blocked:` line saying what it tried and what stopped it. One that works only on the installed version starts with `After release:`; the agent runs it once you say the update is installed. Before a merge you see every open build check with its reason and every open Before merging task, and it merges only if you then say to merge anyway. Checks after the release and your After merge tasks are listed for information. What you accepted is noted in the record with the date. The check stays open, and the document stays in progress until it passes.

**Work only you can do.** A brief or blueprint can have a Developer handoff with up to three checklists: Before starting (accounts, keys, access), Before merging (checks on a real device) and After merge (release steps, sign-off). The agent asks for the first list before it builds, works around anything that is not ready, and ticks a task only when you say it is done, for example "the key is set up". Open tasks do not hold back `built`, only `done`. After merge tasks do not cause a warning when you merge. The section is left out when there is nothing for you to do.

**Planning by default.** This is opt-in. Add `When I ask you to plan work, use the implementation-blueprint skill.` to your own `CLAUDE.md` or `AGENTS.md`.

## Gap check

After the first draft of a brief or blueprint, the agent checks it for gaps without being asked: missing cases, weak checks, unstated assumptions, conflicts with the code, and work only you can do. It fixes what it can, then reports that it ran, what it found, what it fixed and what is left, even when it found nothing. It offers to walk through the open points, one question at a time, most important first, each with a recommended answer.

Say no to the walk, or "that's enough" at any point, and the recommended answers fill in the rest; the approval question names them. With no gaps for you to settle, you go from the report straight to approval. The check runs once per document; ask for another whenever you want one.

The check also attacks the plan. A fresh reviewer that did not write the draft argues how it would fail or be misused, and what it finds is part of the same report. This runs on every blueprint and on any brief whose difficulty is not `Small`; raise a brief's difficulty before approval to get it. It adds one model run. The report names the model that reviewed. A reviewer weaker than the minimum still counts, and the report says so, so you can ask for another. If your host offers no model that good, the strongest one it has reviews instead. With no subagents, the agent argues against its own draft and tells you it was not a fresh review.

## Shorter briefs

A brief says what must be true, what you have decided and how it will be proven, and leaves the method to the builder. After the gap check, the agent trims the draft once and tells you in one line what it cut. Your decisions, limits, checks, verification and own tasks always stay; how-to steps, file lists and repeated background go, unless you chose them or they matter.

The check gives a reminder when a new draft is over 600 words. It never blocks approval. Blueprints are full specs, so they keep their exact detail and are not trimmed.

## Issues for approved work

Each new brief or blueprint records a `priority:` and a `difficulty:` (Small, Medium or High) from the first draft, and its view shows both. Tell the agent to use different ones.

The approval question offers the issue too: "Approve and create an issue", "Approve only" or "Request changes". It says that a yes also pushes the brief or blueprint, and that both can be read by anyone if the repository is public. If you only say "approved", the agent asks about the issue once. For records created from 2026-12-25 on, the check and the Claude Code hook warn when an approved one has no answer. The question suggests a priority with a short reason, for example "at Medium priority?"; name another, or say no priority.

- **Yes** pushes the approved brief or blueprint, and only that file, to the branch the work will be built on. Then it creates one issue with a summary of two to four sentences, a link to that file and a link to its artifact page. The scope and criteria stay in the file, so there is one full copy. If the file cannot be pushed, the issue shows its path and gets the link later. Artifact pages stay private, so the issue tells readers to comment to ask you for access. The record and its view link back to the issue.
- **Priority** goes on the issue's Priority field if the repository has one, or on its existing priority label. The agent never creates either; without them the priority stays in the record and its view.
- **No** is saved in the record as `issue: none`, so you are not asked again. Nothing is committed or pushed.
- Without a way to create issues, you get the title and body ready to paste.

While the work is built, the issue carries an in-progress label and each pull request names it. The pull request that finishes the work closes it on merge. Ticks are not copied to the issue; the markdown record stays the source of truth.

## Spec review

Right after a pull request that builds a brief or blueprint opens, the agent asks once: "Review this pull request against its spec?"

- **Yes** starts a fresh reviewer that sees only the spec, the diff, the pull request's description and the repository's rules. It treats the description as claims to check, not as proof. It changes nothing and asks nothing. Its report names the model it ran on, then lists blockers, suggestions and open questions, or says there are no findings. The agent checks each one, fixes the real blockers in one push, and asks you about the rest one at a time.
- **No** is final for that pull request. Later pushes bring no question, and a pull request with no spec never does.
- **Model:** the reviewer runs on the strongest model, whatever your session uses, and its report names it.

  | Agent | Asks for | Minimum |
  | --- | --- | --- |
  | Claude | Opus or Fable | Opus 5.6 or newer, or Fable |
  | ChatGPT and Codex | GPT Astra, otherwise Sol | GPT-6.2 Sol or newer |
  | Any other agent | The strongest it offers | None known: it names the model and carries on |

  Checked 2026-12-23. The [adapters](../plugins/devrelay/skills/implementation-blueprint/references/adapters/) are the source.

- **No reviewer:** if your agent has no subagents, or the model is below the minimum or cannot say what it is, you are told and get three choices. Paste a ready-made prompt into a new session and bring its reply back, have this session review with a warning that it is not fresh, or skip it.
- **Your files:** the agent compares the working tree before and after the review. If the reviewer changed anything, it tells you what and does not commit it.

It checks the work against the spec only, so keep your usual code review for general bugs. It runs once unless you ask for another, and never blocks a merge.

## Build Team

Use this when a large build (a full dashboard, a home page, a multi-part front-end or back-end feature) is ready to become production code. It starts from one of four sources: a prototype, an approved implementation blueprint, a design, or a web page you own or have rights to. The source decides what gets built; the repository's conventions decide how. For a single component or small fix, use Build Task instead.

**Example: dashboard from a prototype**

> Use Build Team to build out the whole dashboard from docs/prototypes/impact-dashboard.html into this repository. Follow the repo's conventions, recommend parallel or sequential building, and wait for my approval of the spec.

Expected: one question covering the build strategy, open decisions, and any conventions it could not find; then a spec for approval. No part is built before approval, and nothing is committed without a separate request.

**Example: from an approved blueprint**

> Use Build Team to build docs/devrelay/2026-12-19-settings-migration-blueprint.md. Keep its lanes, and wait for my approval of the spec.

Expected: each lane becomes one part with the files it owns, built in `after:` order; each step's `Verify:` becomes a check. Back-end lanes are checked with the repository's own tests. A draft blueprint is sent back for approval first, and gaps are proposed as changes to the blueprint.

**Example: from a web page**

> Use Build Team to rebuild our pricing page from https://example.com/pricing in this repo's components.

Expected: it first confirms you own the page or have rights to rebuild it, then rebuilds it in the repository's stack without copying its markup, styles or assets.

## Build Task

Use this for one small, one-off task: a component, a fix, a small feature. It keeps Build Team's rules (follow the repo's conventions, ask before building, record out-of-scope needs as follow-ups) without splitting the work or asking about strategy. For multi-part builds, use Build Team.

**Example: small component change**

> Use Build Task to add an empty state to the projects list. Follow the repo's conventions and show me the spec before building.

Expected: at most one short round of questions, then a spec of a few lines (task, files, conventions, checks, follow-ups) for approval. After approval it builds in one pass, runs the checks, and saves a markdown record (see [Records](../README.md#records)). Nothing is committed without a separate request.

## Plan Hub

Plan Hub keeps one private page that lists the plans, briefs, blueprints, design docs and recaps you own in Claude. It needs a host with Claude's artifact tools, such as Claude Code or the Claude app with the artifacts connector. Without them the skill says so and builds nothing.

![The Plan Hub page with sample data: five tabs, search, a project filter and the list of briefs](images/plan-hub.png)

- **Set up:** run `/devrelay:plan-hub`, or say "set up my plan hub". It makes the page, collects your documents, and shows the ones it was unsure of. It then offers to pin the page and to refresh it on a schedule; both wait for a yes. Running it again finds the same hub and never makes a second one.
- **Open:** run `/devrelay:plan-hub open`, or open the page from Claude. In the Claude desktop app the page shows an Install app button until you have installed it as a desktop app.
- **Refresh:** run `/devrelay:plan-hub refresh`, or say "refresh my plan hub". In Claude Code you can also press Refresh in the `/devrelay-hub` pane, which uses no Claude turn. Refresh on the page starts a run if you agreed to the schedule at setup; otherwise it shows the text to send to Claude. While one refresh is running, the page and the pane do not start another. A run older than 30 minutes no longer counts as running.
- **Find things:** each kind of document has a tab, newest first. Search by title or project, filter by project, or switch to the status board, which sorts plans, briefs and blueprints into Draft, Approved, In progress, Built, Done and Unknown.

![The Plan Hub status board with sample data](images/plan-hub-board.png)

- **Fix a sorting mistake:** open the item, choose the right tab or project, or mark it as not a work document, and save. The hub keeps your choice through every refresh. The Needs review button gathers the items whose tab was a guess.
- **Work from the hub:** Preview shows a document inside the hub, view-only, and Open opens it. Build, Approve and Refine send that request to Claude. Build asks you to confirm first and is never offered for a draft.
- **Stay current while you build:** when Implementation Brief or Implementation Blueprint updates a document's own page, it also updates that document's item in the hub. With no hub it does nothing and asks nothing.
- **In Claude Code:** type `/devrelay-hub` to show the hub in a pane beside the session. Press an item to see its whole title and its buttons; press it again to close it. Build, Approve and Refine fill the prompt box and send nothing until you do.

![The /devrelay-hub pane in Claude Code with sample data: search, the tabs, the Refresh button, and a list with its first item open](images/plan-hub-pane.png)

Limits:

- A refresh adds only artifacts changed in the last 30 days, or the number of days in [your DevRelay setup](#create-setup-and-manage-setup). Items already in the hub stay.
- A document's status is read from its page and from its saved record on GitHub, in the repositories you name at setup and any that your documents' pages name. Without a readable status it shows as Unknown.
- Briefs stored as Claude Docs cannot be read, so they show as Unknown.
- Only artifacts you own are listed. The hub stays private to you; the skill never changes who can see it.

## Create Setup and Manage Setup

Use Create Setup when people who install your skill, plugin or mod need to adjust it. It asks what the setup is for and what to work from: a skill, a settings file, a mod or your description. It then shows the settings as a table and writes nothing until you approve.

**Example: from a skill**

> Create a setup for my notes skill. People should choose the folder and the tone. Both for the person and for each project.

**Expected result:** a `setup` skill inside your plugin with its own `setup.json`, form and script, and a short section in your skill that reads the settings. The people you share it with do not need DevRelay. A setup made for a mod also gets `setup-settings.ts`, which reads the settings with exact types. The mod itself is not written.

The person using it says:

| Say | What happens |
| --- | --- |
| "Open setup" | A private page opens with the form filled in. They change it and press **Save to my folder**, which asks the conversation beside the page to save. With no conversation beside it, the button reads **Save** and they then say "save my setup" |
| "Save my setup" | The agent checks the answers, shows what will change and where, and writes the file after a yes |
| "Update setup, make the tone playful" | One setting changes, with no form. The change is still shown first |
| "Show my setup" | The settings in force, and whether each is the default, their own or the project's |

A page cannot write files, so the agent always shows the changes and writes them after a yes, also after the button. Personal settings go in `~/.agent-setups/<name>/` and project settings in `.agent-setups/<name>/` in the project. Where there are no artifacts, the same settings are asked for in the conversation. Passwords and keys are never collected: a setting can hold the name of an environment variable instead. The format is in [data.md](../plugins/devrelay/skills/manage-setup/references/data.md).

To give people a newer copy after DevRelay changes, ask to update the setup in your plugin. Your `setup.json` and look are kept.

**Your plugin's own look.** The form can use your design system: put a `look.css` and its fonts in a folder and ask Create Setup to use it. The fonts go inside the page, and a style that loads anything from outside is refused.

**If your plugin already has a "setup" skill,** give the settings another name, such as "Acme settings". People then say "open Acme settings" and "save my Acme settings".

**DevRelay's own setup** has two settings, both for the Plan Hub: repositories it always reads, and how many days it looks back for new documents (30 unless you change it). Say "open DevRelay setup". They count from the next refresh on your computer, in chat or in the `/devrelay-hub` pane, and a scheduled refresh follows after that. Without a setup the hub works as before.

## WCAG Guide

Use this while building an interface, or to review one that exists. It targets WCAG 2.2 AA and always reports 2.1 AA beside it, so you can see "no 2.1 failures found, but it does not meet 2.2 yet" and what is missing.

**Example: build**

> Use WCAG Guide to build an accessible newsletter form with our components.

Expected: the agent reads only the rules for the parts it is making, builds with your components, checks the result, and reports what it checked and what needs a person.

**Example: review**

> Review the checkout page against WCAG 2.1 and 2.2 AA. Do not change anything.

Expected: two results, then each failure with its criterion, level, place, evidence, who it affects and a fix. Failures of the 2.1 minimum come first, then those new in 2.2. Nothing is changed; you choose what to fix.

- **With a browser** it measures and operates the real page. **With only a shell** it runs its checker. **With neither** it reads the code and marks every rendered value `UNVERIFIED`, with how to check it.
- **The checker** reads HTML, JSX, TSX, Astro and CSS with Python 3.9 or newer and nothing else to install: `python3 plugins/devrelay/skills/wcag-guide/scripts/wcag.py src`. It names every interface file it skips, such as Vue, Svelte or Sass. It finds a small part of what WCAG asks, so a clean run is not a pass.
- **The WCAG references are bundled**, each stamped with its version, source and the date it was checked, so a normal run does not fetch W3C pages.
- **Axe** runs on a rendered page, on request or as part of the check below: `node plugins/devrelay/skills/wcag-guide/scripts/axe.mjs page.html`. It needs Node 22 or newer and a Chrome or Chromium already installed. [Getting Axe](#getting-axe) says what happens the first time.
- **Build Task and Build Team** use it for UI work when it is installed. Without it they build as before and say in one line that the WCAG checks were not run. The DevRelay plugin includes it.
- It never declares a page compliant, and gives no legal advice.

### Getting Axe

[Axe](https://github.com/dequelabs/axe-core) is a free accessibility testing engine that checks the page as the browser draws it. You do not need to look for it or install it.

- **The first time:** the skill looks for your project's own axe-core, then for a copy it kept earlier. With neither, it says what Axe is and what is missed without it, and asks whether to download it: once, about 0.7 MB, to `~/.cache/devrelay/axe`, outside your project. Nothing is downloaded before you say yes.
- **Yes:** it downloads a pinned version and carries on. Axe checks the page in both the light and dark colour schemes, not a theme you switch with a button.
- **No:** it remembers, runs the other checks, and the result says "Axe not run".
- **Yes later, after a no:** say "turn on Axe".
- **If the download fails** (no network, for example), it says why and how to try again, and carries on without Axe. A missing Axe never blocks a pull request.
- **Remove the copy:** delete `~/.cache/devrelay/axe`. This also forgets a no, so you are asked again.

### Before a pull request opens

In Claude Code, the plugin checks interface changes before `gh pr create`, a `gh api` pull request or the GitHub connector opens one. Interface files are HTML, JSX, TSX, Astro, Vue, Svelte, CSS, SCSS, Sass, Less and MDX. Deleting one counts: the check looks at what still relies on it. Other changes are not slowed.

1. The first try is held, and the session runs WCAG Guide on the changed files: one round, aiming under five minutes.
2. **A failure keeps the pull request from opening.** Fix and commit it, and the check runs again. Doubts and anything not checked are shown and do not stop it.
3. The same files are not checked twice. Changing one needs a new check.

- **Each failure comes with a fix:** the code there now and the smallest change, or words where no small code change fixes it. Wording such as alt text is marked as a suggestion to check. When there are many, the first three show code; ask to see the rest. A review you ask for shows fixes the same way.
- **On a failure you choose:** have it fixed, or say to open it anyway this once and why. To override, you confirm in the permission prompt, and the reason goes in the pull request's description. Bypass permissions mode shows no prompt, so switch modes first.
- **Turn it off:** add `"env": {"DEVRELAY_WCAG_CHECK": "off"}` to the project's `.claude/settings.json`, or to your own `~/.claude/settings.json`.
- **Push first.** If GitHub has another version of the interface files, or cannot be asked about a branch this clone never fetched, you are asked.
- **Commit first.** A command that also commits, merges, pulls or switches branch before opening the pull request is held, whatever files it changes, and uncommitted edits to interface files never count as checked.
- **Not covered:** the GitHub website, your own terminal, editor buttons, scripts, Copilot's create tool, other Git hosts, and changes only to `.js` or `.ts` files. The desktop app's own **Create PR** button is covered, since it runs `gh pr create`; **Create draft PR** has not been tried. ChatGPT, Codex and the Claude app run the check only when you ask.
- The hook trusts the recorded result; it cannot tell whether the review really ran. Results are kept in `~/.cache/devrelay/wcag`, outside your project.

## Control Room

Use this to run work across many repositories from one place. Make an empty folder, open a session in it and ask for setup.

> Set up a control room in this folder.

It shows the instruction file it will write and writes it only after your yes. An existing `CLAUDE.md` is left unchanged: if it has no `# Control room` heading, add the heading and rules shown to it yourself, or the folder is not treated as a control room. Then, in the same folder:

> Start the README fix in my docs project.

It checks that project's open pull requests and sessions, then asks where the session goes: **under the control room** (nested, reports back) or **on its own under the repo** (detached, no reports).

Each session is told which checks prove its task is done. When it reports back, the control room confirms them itself, from CI or by running them in that session's worktree. If one fails, it sends the work back, at most twice, and then asks you. A detached session sends no report, so nothing goes back to it.

> Rebuild the settings page and update its guide.

A job too big for one session becomes a short list first: each session, the files it owns and the order. One yes starts it. Two parts that change the same files run one after the other, the second after the first is merged.

> What's going on?

It answers with what needs you, what is running and what finished, and changes nothing. Each finished pull request comes with its risk, low, normal or high, and why. The risk only tells you how closely to look: every merge still asks you.

A control room made with an earlier version needs no change to its `CLAUDE.md`.

Merging, publishing or posting, updating an installed app and deleting each need your yes. Starting and tracking sessions needs the Claude desktop app; elsewhere it says so and starts nothing. Only setup has been tried live.

## Session Manager

The rundown of your day, usually from a control room. Run it first thing, and again whenever you want to hear where things stand. Say:

> Start my day.

It titles the session with the date and the time the session started, such as `Session · December 31, 2026 · 8:01 AM`, on scheduled runs too, where the host can rename it. Running it again in the same session that day keeps the name.

To pick the title yourself, add `--name` or say what to call it: `/devrelay:session-manager --name Release day`. It is used exactly as given, with no date added.

It asks which model to use, Sonnet, Opus or Fable, naming the current one where it can tell; say "keep" to stay on it. A switch in the desktop app needs your approval and lasts for that session, and no default is changed. A scheduled run does not ask.

Then it records the previous day in your devlog with `enterprise:devlog`, then answers in this order: **Needs you**, **Due**, **Running**, **Finished**. Due comes from your plan hub and the records on GitHub: overdue, due today, and release checks marked `Blocked:`. It also says in one line how much is coming up in the next two weeks and which is nearest; with nothing coming up it says nothing about it. Apart from the session's name and a model you pick, it changes nothing but the devlog, and the [daily log](#daily-log) if you turned that on, and names anything it could not read. The devlog line ends with a link to the devlog, in the Enterprise app or on your Devlog page; other links come when you ask. With the daily log on, the one link is to today's file instead. It needs the whole plugin: copied on its own, its folder cannot check what is due.

To get it every morning, ask in the control room for a scheduled task at 8:00 whose instruction is `Use the devrelay:session-manager skill. This run is unattended, so ask nothing.` The schedule stays on that computer and runs while the Claude desktop app is open and the computer is awake.

## Daily log

The rundown is spoken, so nothing in it can be opened. The daily log keeps each day as a file in your control room's own GitHub repository, with a link on every line. It is off until you turn it on, and needs Python 3.9, git and a signed-in `gh`.

> Turn on the daily log.

One yes commits `log/README.md` to the repository's main branch. From then on Session Manager and Control Room write `log/YYYY-MM-DD.md` on a `daily/YYYY-MM-DD` branch and open one pull request for it, without asking each time. If your control room's `CLAUDE.md` asks before publishing, you are shown a line to add; the file is not edited for you.

```markdown
# Daily log · Saturday 2 January 2027

## Needs you
- Merge [Add the export button](https://github.com/acme/shop/pull/41): checks green, normal risk (sam)
- Merge yesterday's log: [pull request 7](https://github.com/acme/room/pull/7)

## Due
- Overdue: [Password reset brief](https://github.com/acme/shop/blob/main/docs/password-reset.md), due 1 January
- Coming up: [Export brief](https://github.com/acme/shop/blob/main/docs/export.md), due 5 January; in progress

## Running
- [Fix tax rounding](https://github.com/acme/shop/issues/44): session "Tax rounding", `claude://…` (sam's computer)

## Decisions
- Export ships as CSV first ([issue 40](https://github.com/acme/shop/issues/40))
```

- **The morning run** finishes yesterday's file from the same list as the devlog, starts today's and ends with one link to it. Starting a session, checking a result or telling Control Room a decision adds to today's file.
- **Coming up** sits under Due: work that is not done and is due in the next 14 days, soonest first. A later run the same day updates these lines, and one that is now due today, overdue or finished stops being Coming up.
- **Merging is yours.** Each day is merged only on its own yes, and days that wait are listed under Needs you. A scheduled run never merges. Work that arrives after a day is merged goes in today's file, with its date.
- **Your checkout is not touched.** Nothing is switched, added or committed in the control room's folder; merged days arrive with your next pull.
- **Type in the file whenever you like.** Lines you typed or reworded are left alone. A line you delete comes back if it is still true at the next run. Keep the hidden comment at the end of a line when you reword it, or the item can be listed again.
- **Private repositories only.** This is checked before every push. If the repository is public or cannot be checked, you are asked; a scheduled run pushes nothing and says why.
- **Nothing is lost when a push fails.** The entries wait inside the repository's `.git` folder, and the next run on that computer adds them.
- **Keys and tokens** of known kinds are removed, also from notes. No pattern knows every secret, so leave them out of notes and decisions.
- **Session links** show as text to copy, because GitHub removes app links. They open only on the computer that holds the session.

In a scheduled task, use Run now once and allow the push, so later runs are not stopped by it. To turn the log off, delete `log/README.md` from the main branch.

## End-to-end workflow

1. Ask Implementation Brief to define the change and acceptance criteria, or Implementation Blueprint for a large, multi-part build.
2. Approve the brief and request implementation.
3. Ask Live Verification to test the exact candidate with isolated data.
4. Ask Repository Security for a read-only audit and proposed security improvements.
5. Review evidence and authorize only the desired merge, release, or setting changes.

Example:

> Scope a React keyboard-accessibility fix with Implementation Brief. Wait for my approval. After I approve and request implementation, implement within scope and verify the result using Live Verification. Run Repository Security in read-only mode. Report evidence, risks and blockers. Do not merge, publish or change security settings.

## Troubleshooting

| Situation | Safe next step |
| --- | --- |
| Skill not selected | Select the installed skill or explicitly name it in your prompt. |
| Repository ambiguous | Provide the exact owner/repository or GitHub URL. |
| GitHub CLI not authenticated | Use an authorized connector if it supports the operation; otherwise authenticate in the environment running the CLI. |
| Permissions or features unavailable | Record the check as unknown; do not treat it as disabled or secure. |
| Agent cannot open a real test runtime | Report live verification as blocked; do not substitute static tests. |
| Proposed change is different from the approved preview | Stop and obtain fresh approval. |

When reporting a problem, include the skill name, version, host, prompt (redacted), expected result, actual result, and reproducible steps. See [Contributing](../CONTRIBUTING.md) and [Security](../SECURITY.md).
