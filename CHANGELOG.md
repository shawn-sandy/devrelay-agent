# Changelog

Notable DevRelay marketplace changes are recorded here. Published source archives and tags are available on [GitHub Releases](https://github.com/shawn-sandy/devrelay-agent/releases).

## [Unreleased]

## [0.37.0] — 2027-01-02

### Added

- **Session Manager lists what is coming up.** Work that is not done and is due in the next 14 days is listed in the daily log under Due, after the overdue, due-today and blocked items, each with a link: `Coming up: [title](link), due 5 January; in progress`. The spoken rundown gets one line: how many, and the nearest with its date. Running it again the same day updates those lines.

### Fixed

- A brief or blueprint whose progress reached the plan hub before a refresh could be listed twice in what is due: once from GitHub and once from the hub's saved copy. It is now matched by the artifact its record names. Titles are never compared.

## [0.36.1] — 2027-01-02

### Changed

- **Session Manager always puts the time in a session's name.** It is titled with the date and the time the session started, such as `Session · January 3, 2027 · 8:01 AM`, scheduled and unattended runs too. Before, the time was added only when another session already had that day's name. A name you give, with `--name` or in words, is still used exactly as given, and running it again in the same session that day keeps the name.

## [0.36.0] — 2027-01-01

### Added

- **An accessibility check before a pull request opens (Claude Code).** When a pull request changes or deletes interface files, WCAG Guide reviews them first, including what Axe cannot judge: whether alt text and labels make sense, and focus order. A failure keeps the pull request from opening; doubts and anything not checked are shown and do not. It is on by default, drafts included. `DEVRELAY_WCAG_CHECK=off` turns it off. ([#144](https://github.com/shawn-sandy/devrelay-agent/issues/144))
- Each failure, in a blocked pull request or a full review, shows how to fix it: the code there now and the smallest change. Nothing is changed unless you ask.
- Only you can override a failure: tell the session to open it anyway and why, then confirm in the permission prompt. The reason goes in the pull request's description.
- **An Axe step in WCAG Guide,** also usable on request. It needs Node 22 or newer and a Chrome or Chromium on the machine. It looks for your project's axe-core and a kept copy itself; with neither it says what Axe is and asks before downloading it once, outside your project.

### Limits

- Claude Code only. Not caught: the GitHub website, your own terminal, editor buttons, scripts, Copilot's create tool, other Git hosts, and changes only to `.js` or `.ts` files. The desktop app's **Create PR** button is covered; **Create draft PR** has not been tried.
- The hook trusts the result the session records; it cannot tell whether the review really ran.
- In bypass permissions mode it refuses where it would otherwise ask, since a prompt may not appear there.

## [0.35.0] — 2027-01-01

### Added

- **A daily log in your control room's repository.** Say "turn on the daily log" in a control room that has its own private GitHub repository. Session Manager and Control Room then keep each day as `log/YYYY-MM-DD.md`: what needs you, what is due, running and finished, and decisions and notes, with a link on every line. Each day has its own branch and pull request. ([#142](https://github.com/shawn-sandy/devrelay-agent/issues/142))
- It is off until you turn it on, and with it off nothing changes. Turning it on lets the log push its own branches and open their pull requests without asking; merging a day always needs its own yes, and scheduled runs never merge.
- The control room's checkout is never touched. Several sessions, computers and people can write to one day, and lines you type or reword are left alone.
- Nothing is pushed to a repository that is public or cannot be checked unless you say yes for that run. Known kinds of keys and tokens are removed from every entry.

### Changed

- With the daily log on, the rundown's one link is today's file instead of the devlog. It is no longer than before.

### Limits

- GitHub only. Session links show as text to copy and open only on the computer that holds the session.
- Tried with a local stand-in for GitHub and stand-in session tools, not yet in a real control room.

## [0.34.0] — 2026-12-31

### Changed

- **Start of Day is now Session Manager**, since it is run more than once a day. Call it with `/devrelay:session-manager`; "start my day" still works. A scheduled task or saved prompt that names `devrelay:start-of-day` needs the new name.
- The session is titled `Session · <date>`, such as `Session · December 31, 2026`. The time is added when another session that day has that title or the old `Start of day ·` one.

### Added

- **Name the session yourself** with `--name <text>`, or by saying what to call it. That text is the title, with no date added. Without it you get the dated name.
- **A link to your devlog** on the rundown's devlog line: the Enterprise app when the day was saved there, otherwise your Devlog page. Other links still come only when you ask.

## [0.33.0] — 2026-12-31

### Added

- **Start of Day asks which model to use.** At the start of a run you are there for, it names the current model and offers the other two of Sonnet, Opus and Fable; where it cannot tell which is current, it asks whether to keep this one or switch. Anything but a new name keeps the current one. In the Claude desktop app it switches this session once you approve; elsewhere, or if refused, it says how to switch by hand. No default is changed, and a scheduled run does not ask. ([#132](https://github.com/shawn-sandy/devrelay-agent/issues/132))
- **The session carries the date**, such as `Start of day · December 31, 2026`, in your time zone, with the time added when another session that day has the name. Where the host cannot rename a session, nothing happens, and a refused rename never holds up the run.

### Changed

- Control Room still never changes its own model unasked, and now says your own pick is the exception.
- The suggested morning task's instruction now says the run is unattended. A task made earlier can keep its old wording.

## [0.32.0] — 2026-12-31

### Added

- **Control Room works as the lead session.** Each session's brief names the checks that prove the task is done. The control room confirms them itself, from CI or in the session's worktree, and never from pasted output alone. When one fails it sends the work back to the nested session, at most twice, then asks you. ([#129](https://github.com/shawn-sandy/devrelay-agent/issues/129))
- **Big jobs become a list of sessions.** It shows each session, the files it owns and the order, and one yes starts the list. Parts that change the same files run one after the other, the second after the first is merged.
- **Each finished pull request gets a risk**, low, normal or high, with the reason. It guides your review only: every merge, publish, app update and deletion still asks you. Agent instructions, briefs, blueprints, settings, workflows, dependencies and anything whose merge publishes or deploys are never low.
- It suggests a judging model for the control room and a building model for the sessions, and sets a session's model only where the session tool allows it.

Existing control rooms need no change.

### Limits

- Sending work back needs the Claude desktop app's session messaging. That has not been run live for this release; without it, you get the text to paste.

## [0.31.0] — 2026-12-31

### Added

- **Start of Day, a morning rundown.** Say "start my day": it records yesterday in your devlog with `enterprise:devlog`, then says what needs you, what is due, what is running and what finished, and changes nothing else. Due covers overdue records, ones due today and release checks marked `Blocked:`, including built records, which the plan hub never marks overdue. It reads records from GitHub, also ones the hub has not seen. It does not see records that are not pushed, or ones on a branch with no pull request that the hub does not know. No schedule is made unless you ask.

## [0.30.0] — 2026-12-30

### Changed

- **Your skills is now Agent Skill Manager, and part of the `devrelay` plugin.** It no longer needs a separate install. Run `/agent-skill-manager` (or say "show me skills"), and `/agent-skill-manager save` to save your list. The list keeps its file, `reference/my-skills.md`, and a list saved before is still read.
- The optional upload matches are now read from `agent-skill-manager.json` in your Claude folder. An existing `your-skills.json` is still read when there is no `agent-skill-manager.json`.
- The `your-skills` plugin and its marketplace entry are removed. If you installed it, remove it with `claude plugin uninstall your-skills@devrelay`; kept installed, both would answer "show me skills".
- The panel's `listPath` setting moved into `agent-skill-manager.json`, so installing DevRelay asks you to configure nothing.

## [0.29.0] — 2026-12-30

### Added

- **The gap review attacks the plan.** A fresh reviewer that did not write the draft argues how it would fail or be misused, and its findings go into the same report. It runs on every blueprint, and on a brief unless its difficulty is `Small`. The reviewer is picked as for the pull request spec review. The report always names the reviewing model. A reviewer below the minimum, or that cannot name its model, still counts, and the report says so. When the host offers no model that meets the minimum, the strongest one it has reviews. With no subagents, the session argues against its own draft and says it was not a fresh review. It adds one model run to each reviewed document. It has not been run in ChatGPT or Codex.

## [0.28.0] — 2026-12-30

### Changed

- **A shared copy leaves out your skills list.** `~/.claude/reference/my-skills.md`, the list the Your skills plugin saves, is backed up and never shared, because it can name private skills.

### Added

- **Your skills, a second plugin in this marketplace** (`your-skills@devrelay`). Say "show me skills" in Claude Code to see your saved skills and plugins and install the ones with a recorded source. It has its own version and [README](plugins/your-skills/README.md). ([#115](https://github.com/shawn-sandy/devrelay-agent/issues/115))

## [0.26.0] — 2026-12-30

### Added

- **A backup lists your skills.** `SKILLS.md` names each skill found, its folder, its source where an install record gives one, and whether it is synced from your claude.ai account. A shared copy does not hold it, and a restore installs nothing from it.

### Changed

- **Account-synced skills are no longer backed up, shared or restored.** Skills under `~/.claude/skills/synced/`, and links that lead there, come back when you sign in to claude.ai. Each command says how many it skipped, also when restoring an older or `settings-sync` backup, where a skill folder with exactly the same files as a synced one is skipped and named too. The files of every other skill are saved as before. Earlier commits in a backup repository still hold the synced files.

## [0.25.0] — 2026-12-29

### Added

- **Agent Sync and Agent Restore, two new skills.** Agent Sync saves the skills, instructions and settings of Claude Code, Codex and ChatGPT exports to a private git repository, one branch per computer, or writes a cleaned copy with its own history to share. Agent Restore previews a restore, writes only after a yes, deletes nothing, keeps a copy of each replaced file and reads `settings-sync` backups. ([#95](https://github.com/shawn-sandy/devrelay-agent/issues/95))

### Limits

- A file that looks like it holds a secret is left out whole, so documentation with example passwords is left out too. Pattern matching can also miss a secret.
- A shared copy does not detect project, company or other private words. Read it before sharing.
- Restoring a repository that is not your own takes only a short list of settings. Skills, commands and agents are restored after a warning, and can ask for tools in their front matter.
- Not run on Windows or from inside Codex, and no real backup has been restored. `settings-sync` stays until one has.

## [0.24.0] — 2026-12-28

### Added

- **Briefs and blueprints have due dates.** Both skills ask when the work is due, once, with the first draft, and take "no due date". The date shows on the document's page, the plan hub page and the `/devrelay-hub` pane, and unfinished work past its date is marked Overdue. Older records are unchanged and are not asked about. A plan hub set up earlier shows dates once you ask for its page to be republished. The Enterprise 1970 app's Plans view is not changed by this.
- **The plan hub can live in the Enterprise 1970 app.** Ask to move it: the items, sorting fixes and settings are copied, running the copy twice adds nothing, and the brief and blueprint skills, a refresh and the `/devrelay-hub` pane on that computer then read and write there, and another computer switches the next time the plan hub skill runs on it. The app has to be a version with the Plans view. The old hub page is deleted only on your yes. Without the app, the plan hub works as before.

## [0.23.0] — 2026-12-28

### Added

- **The gap check reports its result.** After the first draft of a brief or blueprint, the developer is told that it ran, what it found, what was fixed and what is left, also when it found nothing, and is offered a walk through the open points, one at a time.
- **Blueprint pages follow the same copy rules as briefs.** Every code block has its own Copy button, also inside a step, a check or a developer task. A draft's build prompt no longer has a path to fill in: copying adds the blueprint's full text. The prompt names the branch while the default branch does not have the file, and a `built` or `done` blueprint says why it has no prompt. A blueprint that is on the default branch keeps the same prompt. The two pages share the code, and both skills share the rules in `references/copy-rules.md`. ([#99](https://github.com/shawn-sandy/devrelay-agent/issues/99))
- **Every code block on a brief's page has its own Copy button,** in every section, also inside a check or a developer task. It copies only that block, without the fence lines.

### Changed

- **Briefs guide the builder instead of instructing it.** A brief keeps a detail only if a capable builder would otherwise get it wrong. After the gap check the draft is trimmed once and compared with the draft before it, and you are told in one line what was cut. Decisions, limits, checks, verification and your own tasks are never dropped. The check gives a reminder for a new draft over 600 words; it never blocks approval, and older briefs get none. Both skills and the usage guide now say how the two differ: a brief gives the builder freedom inside guardrails, a blueprint gives a plan to follow, with its exact detail: in a [small trial](https://github.com/shawn-sandy/devrelay-agent/blob/main/docs/devrelay/2026-12-28-goal-first-plans-trial.md) shorter briefs did slightly better, and shorter blueprints did not. ([#102](https://github.com/shawn-sandy/devrelay-agent/issues/102))
- The page of a `built` or `done` brief says in one line why it has no build prompt, and `brief.py render` prints a warning.
- A brief's build prompt names its branch while the default branch does not have the brief yet, so an agent that starts from the default branch can find it. ([#94](https://github.com/shawn-sandy/devrelay-agent/issues/94))
- Implementation Brief checks that an open brief's page has its build prompt before showing it.

### Fixed

- A code block in a blueprint's Developer Handoff was missing from its page, and one inside a step or a check was run into its text. Both are now shown as blocks.
- **A draft brief's page has a build prompt.** It was left out, without a word, whenever the brief was rendered outside a repository, which is how every draft is rendered. The copied prompt now includes the whole brief, so the agent needs nothing else; the page shows the instructions and says the text is added. A brief that is on the default branch keeps the same prompt. ([#94](https://github.com/shawn-sandy/devrelay-agent/issues/94))
- A code block in a brief's Developer handoff section was missing from its page, and one inside an acceptance check was run into the check's text. Both are now shown as blocks.

### Limits

- A page made before this version gets the new buttons and prompt the next time it is rendered and updated.
- The branch in a prompt is the one checked out at the render. `render` does not check that it has been pushed.
- The gap check report has not been tried in a fresh session, and neither it nor the shorter briefs have been tried in ChatGPT.

## [0.22.0] — 2026-12-25

### Added

- **Dependency Alerts, a new skill.** It works through a repository's Dependabot alerts, tests each fix in the running app before and after, and opens a pull request for a fix that works. A fix that breaks something becomes a recommendation instead. It uses Dependabot's own pull request where there is one, opens at most three in a run, never opens the same one twice and never merges. It covers npm. A repository can list its commands and pages in `.devrelay/dependency-alerts.json`.
- **A sample app, `examples/artifact-notes/`.** A notes app built as a Claude artifact that saves to the artifact database, with steps and a prompt for having Claude read the notes back.

### Changed

- Repository Security's description sends requests to fix Dependabot alerts to Dependency Alerts. Its audit is unchanged.

### Limits

- Dependency Alerts has been run on two sample apps with a stand-in for GitHub and once on a real, private app. It has not been run on a schedule, in ChatGPT or on Windows.

## [0.21.0] — 2026-12-25

### Added

- **Save to my folder.** The setup form's button hands the save to the Claude conversation open beside the page. Claude still shows each old and new value and writes only after a yes. When no such conversation can take it, the button reads Save and the page says what to type, as before.
- **A plugin's own look on the form.** Create Setup takes a folder with `look.css` and fonts (`--look`), puts the fonts inside the page and refuses a style that loads anything from outside. An update keeps the look.
- **`spokenName` in `setup.json`,** for a plugin that already has a skill people open with "setup": they say "open Acme settings" and "save my Acme settings" instead.
- **`compatibility` in `setup.json`,** which adds that line to the setup skill, for plugins whose own checks require it.
- **A `color` field,** checked as `#` and six digits, with a color picker beside the text box.

### Changed

- **An issue for a brief or blueprint is a short summary with a link, not a copy.** It has two to four sentences, a link to the markdown file and a link to its page. The scope, steps and criteria stay in the file. Issues that already exist are not changed.
- **A yes to the issue also pushes the approved brief or blueprint,** and only that file, to the branch the work will be built on, so the link works at once. The question says so, and says when a public repository makes both readable by anyone. "Approve only" still commits and pushes nothing.
- A menu with nothing chosen says "Not set" instead of "None".
- A form page made before this version is published again the next time it is opened, and declares `room` as well as `db`.

### Limits

- The button has been tested in a browser with a stand-in for the Claude app, not yet in the real one.

## [0.20.0] — 2026-12-25

### Added

- **Briefs have a Verification section, like blueprints.** It comes after the acceptance criteria and walks the finished result from start to finish, the way its user would. The `Ran:` line goes there. The page shows it, and the build prompt tells the builder to do it. When a brief becomes a blueprint, it carries over word for word.
- The check and the page report an error when a brief created on or after 2026-12-26 has no Verification. Older briefs get no new error or warning.

### Changed

- A brief's last acceptance check no longer has to be the start-to-finish run, so every check proves one thing.

### Fixed

- A brief that already had a Verification section lost it on its page. It is now shown.

## [0.19.0] — 2026-12-24

### Added

- **A `built` status, between `in-progress` and `done`.** Built means every build check, and every step of a blueprint, is ticked: coding is finished and it can merge. Done means everything is ticked, including `After release:` checks and developer tasks. In Claude Code the hook sets both. The plan hub has a Built column. A hub page published before this version shows built records under Unknown until its page is published again.
- **Three lists on the page:** Build checks, After release and Yours, with one progress bar for the build and the rest counted beside it ("Built, 2 after release, 2 waiting on you").
- **The agent runs its own acceptance checks.** Before a pull request opens, it runs every open build check. One it cannot finish stays open with a `Blocked:` line that says what it tried and what stopped it. A check that works only on the installed version starts with `After release:`. Both skills and both build skills follow one new shared file, `references/checks.md`.
- **Unfinished work is accepted knowingly.** Before a merge, the developer sees every open build check with its reason and every open Before merging task, and only a yes given after that list counts. The record notes what was accepted and when; the check stays open.
- **The issue is part of the approval question:** "Approve and create an issue", "Approve only" or "Request changes". The check and the hook warn when an approved record has no `issue:` key.
- **The finished result is run once before `built`.** The agent runs it from start to finish and notes what it ran and saw in a `Ran:` line under the check, or in a blueprint's Verification section. The check and the hook warn when there is none, and the hook does not set `built` or `done` without it. Both warnings apply only to records created from 2026-12-25 on.
- After a merge in the session, the hook names the `After release:` checks that are waiting.

### Changed

- An open developer task or `After release:` check no longer keeps a finished build `in-progress`; it is `built`. A record that waited on one now gets a warning to set `built`, and an older `done` record with open developer tasks gets a warning, not an error.
- Each check covers one thing. The brief's limit of 6 counts build checks only.
- Before a pull request, the hook names only the open checks that do not say why. Before a merge, it lists every open one with its reason, however many there are, and what comes after the merge for information.
- A check only a person can make is a Before merging task. A step no longer stays open for it.

### Limits

- The hook cannot judge a reason, only that there is one. It cannot tell which record a merge was for, so the reminder names the waiting checks of every started record in the folder.

## [0.18.0] — 2026-12-24

### Added

- **Control Room skill.** Run work across many repositories from one folder with no code: it sets the folder up after a yes, checks a project's pull requests and sessions before starting work, asks whether each session is nested or on its own, checks what a session reports, and answers "what's going on?".
- Merging a new plugin version to main publishes its GitHub release once validation passes, with that version's changelog section as the notes. Versions 0.3.0 to 0.16.0 have no release; their notes are below.
- Install steps for ChatGPT and Codex: uploading one skill, importing the marketplace as a workspace admin, and adding it in Codex CLI. They follow OpenAI's documentation and have not been tested with this DevRelay release.

### Limits

- Only Control Room setup has been run live. Starting and tracking sessions, which need the Claude desktop app, have not.

## [0.17.0] — 2026-12-23

### Added

- **Spec review on any agent.** The Claude, ChatGPT and other-agent adapters each say how to start a fresh reviewer, which model to ask for, the minimum, and what to do without one. ChatGPT and Codex ask for GPT Astra, with GPT-6.2 Sol as the minimum. An agent with no known minimum names the model that ran and carries on.
- Without a reviewer, you get three choices: a ready-made prompt to paste into a new session, a review in the session with a warning, or skipping it.
- The session compares the working tree before and after a review. It reports anything the reviewer changed and does not commit it. It cannot see edits to untracked files that git ignores, and says so.

### Changed

- The shared spec review rules name no model or host. On Claude the question, the minimum and the report are the same as before.

### Limits

- The review has not been run in ChatGPT or Codex. The steps for them follow OpenAI's documentation and the Codex repository, checked 2026-12-23.

## [0.16.0] — 2026-12-23

### Added

- Briefs and blueprints record `difficulty:` (Small, Medium or High), and their views show it.

### Changed

- `priority:` is now set with the first draft, not only when an issue is created, so a record keeps it even if you decline the issue.

## [0.15.0] — 2026-12-23

### Added

- **WCAG Guide** guides an agent while it builds UI, and reviews UI that exists without changing it. Every report gives two results, WCAG 2.1 AA (the minimum) and WCAG 2.2 AA (the target), with evidence for each finding, and lists what could not be checked and what needs a person. It works with a browser, with only a shell, or by reading code, and needs no particular host. It replaces the `wcag-compliance-reviewer` skill of the Agentics repository, which stays as it is.
- Its checker reads whole tags in HTML, JSX, TSX and Astro files, and CSS files and `<style>` blocks. It calculates contrast when both colours are plain values in one rule, names every interface file it skips, and never reports a pass when nothing was checked. It needs only Python.
- Its references cover all 55 A and AA criteria of WCAG 2.2, split by topic, and are stamped with the version, the W3C source and the date they were checked.

### Changed

- Build Task and Build Team use WCAG Guide for UI work when it is installed. Without it they build as before.

### Limits

- The checker does not read Vue, Svelte, Sass, plain `.js` or `.ts` files, and does not resolve CSS variables or utility classes. It names what it skipped.
- WCAG Guide has not been run in ChatGPT.

## [0.14.0] — 2026-12-23

### Added

- **Spec review.** Right after a pull request that builds a brief or blueprint opens, the agent asks once whether to review it against its spec. A yes starts a fresh subagent on the strongest model (on Claude, Opus 5.6 or newer, or Fable) that reads the spec, the diff, the pull request's description and the repository's rules, changes nothing, and reports blockers, suggestions and open questions. The session then fixes the real blockers in one push and asks about the rest, one at a time. If no model is strong enough, you are told and can skip it or have the session review. It never blocks a merge.

## [0.13.0] — 2026-12-23

### Added

- **Create Setup** gives a skill, plugin or mod you share its own setup. It works from the skill, a settings file, a mod or a description, shows the settings as a table, and writes nothing before you approve. The setup is a copy inside your plugin, so the people who use it do not need DevRelay. A setup for a mod also gets a typed TypeScript reader.
- **Manage Setup** opens the settings as a form on a private page, changes one by request, and shows the settings in force. The agent checks the answers, shows each change and writes the JSON, YAML or markdown file after a yes. Settings can be personal, per project or both. Without artifacts it asks in the conversation.
- DevRelay has its own setup, for the Plan Hub: repositories to always read, and how many days to look back for new documents. A refresh in chat, in the `/devrelay-hub` pane and on a schedule uses both. Without a setup the hub works as before.
- The validation workflow installs TypeScript, so the tests type check the setup form and the reader.
- Briefs and blueprints record `created:` and `updated:` dates in their front matter, and their pages show both. The completion hook refreshes `updated:` when it changes a record's status.
- The usage guide has a Plan Hub section, with screenshots of the hub page (sample data) and the `/devrelay-hub` pane.
- CI runs the plugin's pane tests and a type check of the hub page.

### Changed

- The `/devrelay-hub` pane is easier to scan. In the terminal and the desktop app, each item is one title line and one detail line. Pressing an item shows its whole title and its buttons. Search, tabs and Refresh stay in place while the list scrolls in a terminal.

### Fixed

- The build prompt for a brief or blueprint with a published page says to republish it after every tick and status change, so an agent that starts from the prompt alone keeps the page current.
- The reminder after `gh pr merge` covers briefs. A brief now records `published:` after each publish, as blueprints do; briefs without that value are skipped.

### Limits

- Settings are one level deep, and passwords and keys are never collected.
- The form was filled in and saved in a test browser with a stand-in database, and a real private page's database was written and read separately. The `/devrelay-hub` pane and a scheduled refresh were not run live with a setup.

## [0.12.1] — 2026-12-23

### Changed

- The build prompt in the brief and blueprint views names the repository, and this project's records name `shawn-sandy/devrelay-agent`.

## [0.12.0] — 2026-12-23

### Added

- A blueprint draft with more than 10 steps and no lanes, or more than 4 lanes besides `lead`, is offered as linked parts before approval. Each part is a complete blueprint with its own page, branch, pull request and issue. All parts are written and approved together, and a later part is checked against what the earlier one delivered before it is built.
- The check and the view warn when a draft is over a limit, or when a lane has more than 6 steps. A long lane is regrouped by what its steps are about, and related steps stay together. Only drafts get these warnings.
- The view shows which part a blueprint is and links to the others, and its build prompt says to confirm the earlier parts first.

### Changed

- The guidance on lanes is now 2 to 4 lanes plus `lead`, instead of 2 to 5.

## [0.11.0] — 2026-12-23

### Added

- The first draft of a brief or blueprint is checked for gaps before the approval question, without being asked. The agent fixes what it can and asks the developer about the rest, one question at a time with a recommended answer. Stopping early takes the recommended answers, and the approval question names them.
- The question about creating an issue suggests a priority with a short reason. The chosen one is set on the repository's Priority field or its existing priority label, saved as `priority:` in the record, and shown in the view. No field or label is ever created for it.

### Changed

- A brief's size rule is applied after the gap check, so it covers the answers too.

## [0.10.0] — 2026-12-23

### Added

- After a brief or blueprint is approved and saved, the agent asks once whether to create an issue for it. A yes creates one issue with the goal, scope or steps, acceptance criteria, and links to the markdown record and its artifact page, with a note on how to ask for access. A no is saved as `issue: none`. Without an issue tool, the text is given ready to paste.
- While that work is built, the issue carries an in-progress label and every pull request names it; the one that finishes the work closes it on merge.
- The brief and blueprint views show a link to the issue.

## [0.9.0] — 2026-12-23

### Added

- Briefs and blueprints can have a Developer handoff: the work only a person can do, on up to three checklists (Before starting, Before merging, After merge). A brief gives each task one line. A blueprint also says why the agent cannot do it, what it blocks and how to confirm it, and its check fails when one of these is missing.
- The agent asks for the Before starting tasks before it builds, works around one that is not ready, and ticks a task only when the developer confirms it. A task found while building is added and reported at once.
- The page views, build prompts, completion hook and Plan Hub show open developer tasks apart from the build's progress. The hook names open Before starting and Before merging tasks before a pull request or a merge. After merge tasks never cause that warning.

### Changed

- A brief or blueprint cannot be `done` while a developer task is open. Documents without a Developer handoff behave as before.
- A brief is now described as the short spec and a blueprint as the full spec, in both skills, the README and the usage guide. Skill names and trigger phrases are unchanged.
- A brief that becomes a blueprint keeps its developer tasks word for word. They do not count toward the brief's size limit.

## [0.8.3] — 2026-12-23

### Changed

- The Claude Code hook asks before a merge that names a pull request it cannot match to the checked-out branch: a number, a link, another branch, a `gh api` merge or a GitHub connector merge. It used to check the checked-out branch instead, which could be the wrong one. `gh pr merge` with no number, or with the checked-out branch's name, is still silent when the work is finished, and a repository that has never held a brief or blueprint is not asked about.

### Fixed

- When the hook's check of a merge fails, it asks the user and says the check could not finish. The merge used to go ahead unchecked. Other failures stay silent.
- A `--repo` that belongs to another command in a chain, or to quoted text, no longer hides a merge or a new pull request in this repository, and every merge in a command is checked.
- An apostrophe in a shell comment no longer hides a merge that follows it.

## [0.8.2] — 2026-12-23

### Added

- A request to build that names no brief or blueprint now has the session ask which one before building.
- Opening a pull request with open boxes now tells the session, not only you, to tick what passed and explain the rest.

### Fixed

- Build Task now says to tick a brief's acceptance criteria as their checks pass, not only a blueprint's steps.
- When no record is linked, the completion hook's note now also asks for the passed boxes to be ticked after linking. The linking commit changes only the record, so no later note asked.
- The completion hook now follows a folder change made through a variable or on a later line (`W=/path; cd $W`), so it checks the checkout the command ran in.

## [0.8.0] — 2026-12-22

### Added

- Plan Hub: one private page that lists the developer's plans, briefs, blueprints, design docs and recaps with their status, and the `/devrelay-hub` pane that shows it in Claude Code.
- A Refresh button in the `/devrelay-hub` pane. One press collects new and changed documents, sorts them with `hub.py` and updates the hub in place, with no Claude turn and no browser. It shares one running state with the hub page and starts nothing while another refresh is running, and a refresh that fails says so and can be pressed again. It needs a session with the `claude-artifacts` tools.

### Fixed

- A hub refresh no longer replaces progress that a brief or blueprint sent to the hub with an older copy from GitHub. It keeps the progress until GitHub has that record or a newer one.
- A hub refresh reports the repositories it could not read.
- A page that cannot be read no longer removes its item from the hub or resets its status. The refresh says it did not finish, and the next one tries that page again.
- The pane no longer marks an item as a guess after the developer has chosen its tab.

## [0.7.1] — 2026-12-22

### Changed

- Building from a blueprint proves each step as it is built. `references/sync.md` gains "Prove a step before ticking it", which Build Task and Build Team follow: run the step's `Verify:` with the build, strict type check and tests, tick it in the feature's own commit only when everything passes, and list any check the agent cannot make (how something sounds or looks, a real device, a set time) for the developer to confirm before ticking. It applies to blueprints with no published page too. Commits still need the developer's permission, which can be given once for the build. A check that already failed before the build, or that the repository does not have, does not block a tick.
- A blueprint is `done` only when its steps are ticked as well as its criteria; three places in the skills named the criteria alone. The copyable build prompt now says to leave checks only you can make unticked.

## [0.7.0] — 2026-12-22

### Added

- The Claude Code hook links a brief or blueprint to the branch that builds it. Naming the record in a prompt (file path or artifact link) and then committing code writes `branch:` and `status: in-progress`. It asks instead of guessing when several records fit.
- The hook checks the linked record after every code commit and lists what is still open. It warns before a pull request opens with open items, and asks the user before a merge. A record with no acceptance criteria, or marked `done` with open boxes, counts as unfinished. It covers `gh pr`, `gh api` and GitHub connector tools. It still never ticks a box and never uses the network.

- Briefs and blueprints record their repository as `repo: owner/name` in the front matter, and both views show it. A rendered page also takes it from the `origin` remote, so records without the line show it after a new render.
- The Repository Security audit helper reports the signed-in account, the ruleset rules in force on the default branch, that branch's recent workflow runs (pull request runs left out) and its recent code scanning analyses.
- `validate_marketplace.py` fails when the README, changelog or usage guide states a different version than `plugin.json`.
- CI also tests Python 3.9 and runs `claude plugin validate --strict`. Dependabot checks the GitHub Actions versions weekly.
- A plugin icon.

### Changed

- The dark mode button in both views is a sun and moon icon, still named "Dark mode" for screen readers.
- Repository Security calls its audit helper by full path, so it runs from any folder, and Claude Code no longer asks before running that read-only helper.
- CI runs on pushes to `main` and on pull requests, so a pull request branch is no longer checked twice.

### Fixed

- The hook recognizes `git` and `gh` commands with environment prefixes, global `git` options or parentheses, and no longer reacts to commands quoted inside commit messages or here-documents.
- The usage guide states the current version, and the README's pinned install points to v0.2.1, the latest tagged release, instead of v0.1.0.

## [0.6.1] — 2026-12-22

### Changed

- The Implementation Brief and Implementation Blueprint descriptions put their trigger phrases first and cover "create", "write", "make", "do" and "draft" for each. The wording that discouraged the brief skill is gone, and neither description mentions the other skill.

## [0.6.0] — 2026-12-21

### Added

- A Claude Code hook (`PostToolUse` on Edit, Write and Bash) keeps a finished brief or blueprint's status in step with its ticks. When an edit ticks the last box of an `approved` or `in-progress` record, it sets `status: done`. After `git push` or `gh pr create`, it names the open boxes in records the branch changed, flags a finished record that is not `done` or not committed, and writes one pull request note for the session to post and later update. It never ticks a box, uses local files and local git only, and stays silent on a push that changes nothing in the records.
- `brief.py check`, `blueprint.py check` and both views warn (`ticked-not-done`) when everything is ticked but the status is still `approved` or `in-progress`. The warning replaces the views' separate hint.

### Changed

- `references/sync.md` sets a blueprint to `done` when every step and criterion is ticked, and its closing step does so if it was missed. It never sets `done` while a box is open.
- The auto-handoff and skill-size-split briefs, finished in earlier pull requests, now say `done`.

### Limitations

- The hook needs Claude Code with the plugin. It does not see a pull request opened outside such a session, or a record the branch did not change.

## [0.5.2] — 2026-12-21

### Fixed

- The brief and blueprint views' Copy markdown and Copy build prompt buttons work inside framed viewers such as published artifact pages and the browser pane. The browser blocks the Clipboard API there by permissions policy, so the view falls back to copying through a hidden text field.
- The tests that check the copy buttons match the new copy code, so `python -m unittest discover -s scripts` passes again.

### Added

- The brief and blueprint views have a Dark mode toggle beside the title. It overrides the system setting, and in a browser it is remembered for the next visit. Inside a published artifact page the browser blocks saved settings, so there the choice lasts until the page is closed.

### Changed

- The brief and blueprint views read better. Prose lines stop at about 75 characters and headings wrap evenly, and on narrow screens the header scrolls away instead of covering over a quarter of the screen. In the blueprint view, done steps are dimmed instead of struck through, and on narrow screens each step's Why and Verify sit under their labels instead of in a squeezed column.

## [0.5.1] — 2026-12-21

### Changed

- The brief and blueprint views show the progress bar first, above the title, at the top of the page.
- Build Task and Build Team hand a wrong-sized job to each other instead of stopping at a suggestion. The skill says why in one line, passes on the request and what taking stock found, and the receiving skill still asks its questions and gets its spec approved before any code. A handed-over job is never handed back, so a borderline job is built by the second skill.
- Published briefs and blueprints link both ways. The markdown gets a `**View:** [published page](<url>)` line under the title, using the URL the artifact tool returns, and the page is republished once so its embedded markdown includes the line (for blueprints, before `published:` is recorded). The brief and blueprint views name the markdown file's repository path in their footer when render knows it.

## [0.5.0] — 2026-12-20

### Added

- Published blueprint pages are republished when the work finishes. `references/sync.md` gains a closing step, run when the work's pull request merges or the status is set to `done`: check, render, update the artifact, and record the page's fingerprint. It re-renders what the spec says and never sets a status from the ticks. A spec with no `artifact:` key has its page looked up by title (one match is recorded; with none or several the developer is asked, so no page is published that nobody published before). Build Task and Build Team point to the closing step.
- `blueprint.py fingerprint <spec>` prints a short hash of the spec without its own `published:` line. Publishing records it as `published:` beside `artifact:`, and is not finished until both keys are saved.
- A Claude Code hook (`PostToolUse` on Bash) ships with the plugin. After `gh pr merge` in a session, it looks in the plans folder (when it is inside the project) and `docs/devrelay/` for specs whose `published:` fingerprint is missing or out of date and asks the session to republish them. It looks only at blueprints (a published brief is skipped), and reacts only to `gh pr merge` at the start of a command or after `;`, `&`, `|` or a new line, not to text that mentions it (a subshell or an environment-variable prefix is not recognised), and passes on only a plain slug and file name from each spec. It only reminds, works offline, and is silent when nothing applies.

### Changed

- The check warns on legacy status words (`completed`, `todo`, `in_progress`) and names the current one; the closing step rewrites them, so the file and the page use the same word.
- The blueprint view drops its Download button. Copy markdown stays; the `.md` file is already in the repository, and the artifact server warned on every publish about a download that does nothing in its viewer. The brief view still has its button.

### Verification and limitations

- Automated tests and a simulated hook call only. The hook sees only `gh pr merge` run inside a Claude Code session with the plugin: a merge clicked on GitHub or run elsewhere is caught by the next closing step, not by the hook. No GitHub Action, because CI cannot reach the artifact tool.

## [0.4.0] — 2026-12-20

### Added

- Blueprint views stay in step while a blueprint is built. When Implementation Blueprint first publishes the view as an artifact, it records the artifact's slug in the spec's front matter (`artifact: <slug>`); the check accepts the key and the render ignores it. Build Task and Build Team follow a new `references/sync.md` after each passing step: tick the step and the criteria it proves, set `status: in-progress` on the first tick and `done` when every criterion is ticked, re-render, and update the named artifact (or regenerate the HTML file where there is no artifact tool). A rejected update is retried once after re-reading the artifact, and a page not regenerated from the spec is never published. In Build Team only the coordinating session ticks and updates, once per integrated lane, never the parallel workers. A blueprint with no `artifact:` key and no rendered HTML beside it is built as before.

### Verification and limitations

- Structural validation and automated tests only; live use on a real project has not been verified.

## [0.3.0] — 2026-12-20

### Added

- Build Team, a portable skill for large prototyped builds (a full dashboard, page or multi-part feature). It splits the work into parts built from one shared spec, in parallel or one at a time, and produces code that follows the target repository's conventions. It records conventions from the repository (or asks when none are found), recommends parallel or sequential building, walks each part through a readiness checklist and asks every open question before building, records out-of-scope dependencies as follow-ups, adds expert quality requirements without widening the prototype's scope, locks data shapes, a privacy rule, and shared-file ownership, writes one shared spec with named pass/fail checks for approval before any code, builds each part from the spec and its own prototype excerpt, and runs one completion check with bounded retries.
- Marketplace validation and tests updated for the fourth skill.
- The README is titled "DevRelay agent skills" and explains the naming. The repository name is unchanged.
- Build Task, a portable skill for one small, one-off task. It keeps Build Team's rules (record the repository's conventions or ask when none are found, ask every question before building, record out-of-scope needs as follow-ups, go deeper not bigger) but builds in one pass from a few-line spec shown in the conversation, with no split into parts and no strategy question. It points multi-part work to Build Team, and Build Team now points small jobs to Build Task. It handles natural-language and spoken requests (drops filler, takes the last correction, plays the task back in one line), and runs the repository's checks before building so the spec never promises a pass the repository cannot reach.
- Markdown records. Implementation Brief saves each approved brief, and Build Task saves each finished task, as a markdown file. Both use one location rule: the host's configured plans folder for the project (for example Claude Code's `plansDirectory`), otherwise `docs/devrelay/`. Only approved briefs are saved, existing records are never overwritten, and records are not committed.
- Marketplace validation and tests updated for the fifth skill.
- Implementation Blueprint, a portable planning skill for large or multi-part builds, rewritten from the Agentics plan-agent `implementation-plan` skill to follow current agent-harness guidance (a goal and a finish line instead of a scripted workflow, references loaded only when a plan needs them, one check at handoff). The core `SKILL.md` is under 7 KB, down from about 47 KB plus 58 KB of guidelines. The markdown spec is the source of truth; a Node-free static HTML view renders it with a status chip and a progress bar computed from ticked steps and acceptance criteria, and opens offline in any browser. A standard-library Python helper checks, measures and renders specs; the same rules run in the browser and a parity test keeps them identical. The check covers required sections, a Why and a Verify on every step, lane ownership, dependencies and cycles, preview documents, warns when lanes only run one after another, and refuses `status: done` while any acceptance criterion is unticked. A blind comparison on five real planning requests found equal plan quality at about 17% fewer tokens ([eval record](docs/devrelay/2026-12-19-implementation-blueprint-eval.md)). Per-platform adapters cover Claude (artifact first) and ChatGPT or Codex, with markdown as the fallback everywhere. Using it as the default for planning is opt-in, through one line in `CLAUDE.md` or `AGENTS.md`. For prototyped UI work, lanes map onto Build Team parts; other blueprints are built lane by lane.
- Implementation Blueprint review follow-ups: previews can no longer submit forms (`form-action 'none'`), and the check warns, on a best-effort basis, about previews that seem to name an outside address (including protocol-relative local ones such as `//localhost:3000`) or navigate, because no policy can stop a preview's own script from navigating its frame. Glob matching for lane ownership now runs in linear time; the old regex could hang on patterns with many wildcards. The usage guide shows how to run the check from the installed skill's folder.
- Implementation Blueprint gains a short "aim higher" step while drafting: aim the objective at the outcome after the task, plan like a top expert with outside checks, and test the plan as a skeptic would, with any extra scope kept in Follow-ups. Adapted from Felix Rieseberg's [How to be more ambitious](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/).
- Build Team takes any of four sources: a prototype (unchanged), an approved implementation blueprint, a design, or a web page. One intake step names the source and loads its reference, which says how to read it, what becomes a part, what excerpt each part gets, and which checks it adds. A blueprint maps straight onto the shared spec (lane to part, `owns:` to files, `after:` to merge order, `Verify:` to checks) with no re-planning; gaps go back to the blueprint as approved changes, and steps are ticked as they pass. Back-end parts are proven by the repository's own tests, not visual checks, and ask no layout questions. A web page is rebuilt in the repository's own stack, only when the developer owns it or has rights to it, never from content behind a sign-in. `SKILL.md` stays under 500 lines. Implementation Blueprint now hands any approved blueprint to Build Team.
- Marketplace validation and tests updated for the sixth skill, plus 15 regression and parity tests for the blueprint checker and view.
- Implementation Blueprint's view gains a Build prompt section with a Copy button: a short, paste-ready prompt assembled from the spec, not written by a model. It names the spec's path (recorded by `blueprint.py render` from the repository root, or a placeholder when unknown), the title and its "Done when" check, Build Team with the lanes in merge order or the steps in sequence, ticking only after each Verify passes, the open questions to settle first, and to stop before committing or merging. Drafts ask for approval first; done or broken specs show no prompt. 5 new tests.
- Implementation Brief gains an HTML view, like the blueprint's. `scripts/brief.py` checks, measures and renders a brief; the view shows the goal, scope, constraints, acceptance criteria and delivery, a status chip (draft, approved, in-progress, done) and a progress bar computed from the ticked acceptance criteria. A brief now starts with a small front matter block (`status`, `created`) and writes acceptance criteria as `- [ ]` checkboxes; its sections and length limit are unchanged. The check fails, naming the section, when the goal, scope or acceptance criteria are missing, and refuses `status: done` while a criterion is unticked. The view reuses the blueprint's shell, styles, front matter parser, checkbox parser and embedding (the blueprint skill's files are unchanged), loads nothing from the network, and follows light and dark mode. In Claude the view is published as one artifact when the brief is first shown for approval and republished to that artifact after each revision and status change; elsewhere the HTML file is handed over beside the markdown. The markdown stays the only source of truth, only the markdown record is committed, and the approval gate is unchanged. Without Python, the markdown is embedded in `assets/brief.html` by hand (see `references/delivery.md`). The view also has a Build prompt section with a Copy button, assembled from the brief (its repository path, title and goal, read it all first, implement within scope, tick a criterion only after it passes, stop before committing or merging); it is omitted for a brief outside a repository, a done brief or one with errors, and inside an artifact only Copy is offered, not Download. New tests in `scripts/test_brief.py` cover the checks, progress, rendering, the offline guarantee and parity between the Python and browser rules.
- Implementation Blueprint's Build prompt no longer lists a "Settle these open questions with me first" block when Open Questions has nothing to settle (empty, "None", "N/A", or all questions answered); anything containing a question mark is still listed. This is a one-time exception, approved by the user, to this release's rule that the blueprint's behaviour does not change; the only blueprint file touched is `assets/blueprint.html`, and the brief view's shell is regenerated from it.
- Review fixes on the brief view: a combined `**Goal and Scope:**` label is accepted and shown as one section; link destinations are no longer rewritten by bold or italic markers in the link text or URL; the file chooser's focus is visible (brief view only). The blueprint's "nothing to settle" filter now drops only entries that start with None, N/A, Nothing, No questions, or All/Every ... answered, so "None of the tenants has an answer yet." and "Not all questions have been answered." are still asked.

### Verification and limitations

- Structural validation and automated tests only; live use on a real project has not been verified.

## [0.2.1] — 2026-12-11

### Fixed

- Removed unsupported `policy.products` metadata from Implementation Brief and Live Verification to address the reported `IMPORTED_PLUGIN_CONTENT_INVALID` installation error.
- Added YAML policy validation and regression tests to reject unsupported policy keys and non-boolean invocation settings before import. Local validation and CI now use the development dependency in `requirements-dev.txt`.
- Reject duplicate YAML mapping keys so repeated policy or invocation fields cannot hide invalid settings.

### Verification and limitations

- Marketplace validation and all 13 automated tests passed, including regressions for duplicate policy and invocation keys.
- Live plugin import and execution remain unverified.

## [0.2.0] — 2026-12-11

### Added

- Repository Security, a portable skill for read-only repository audits, change previews, explicit approvals, scoped implementation, and independent verification.
- Checks for repository identity, branch protection and rulesets, available dependency and code-scanning alerts, secret scanning configuration, and GitHub Actions permissions, subject to available tools and permissions.
- A Python read-only audit helper for GitHub CLI, and six automated regression tests covering target identity, permission failures, redaction, bounded samples, and safe read-only behavior.
- Marketplace metadata and CI integration for the third skill.

### Verification and limitations

- Marketplace structure validation and all six automated tests passed; GitHub Actions passed before and after [pull request #2](https://github.com/shawn-sandy/devrelay-agent/pull/2) merged.
- A partial read-only ChatGPT connector smoke test verified repository identity, permissions, workflow configuration, and CI status.
- Authenticated CLI auditing, Claude Code live execution, ChatGPT marketplace import, and unavailable security settings remain unverified. Claude Code testing was deferred for this early release.
- No repository security settings were changed. The skill is not a comprehensive source-code vulnerability scanner.

## [0.1.0] — 2026-12-11

### Added

- Implementation Brief: concise, approval-gated development briefs.
- Live Verification: isolated runtime testing, independent readback, and release readiness.
- Marketplace and plugin manifests, skill metadata, and documentation.

### Verification and limitations

- Skill definitions and package structure checked; the two skills were installed as personal skills in ChatGPT.
- Claude Code marketplace import and live execution were not verified.

[0.2.1]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.2.1
[0.2.0]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.2.0
[0.1.0]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.1.0
