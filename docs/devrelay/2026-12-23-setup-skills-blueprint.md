---
status: in-progress
branch: claude/setup-skills
type: feature
created: 2026-12-23
updated: 2026-12-23
repo: shawn-sandy/devrelay-agent
artifact: 8bf6984c-43d2-4d4d-b49c-7d48b4e6c673
published: cac1141bf4c3
---

# Blueprint: A setup form for any skill you share

**View:** [published page](https://claude.ai/artifact/JHRtU3UmXSFto7VEvsNodC)

## Objective

A developer who shares a skill gives it a real setup, and the person who installs it fills in a form instead of editing a file. Done when: in a clean account folder without DevRelay, a person installs a sample plugin, runs its setup command, changes two settings in the form, saves, and the sample skill uses the new values the next time it runs. DevRelay uses it first, for its own plan hub.

## Context

Two skills, as asked: one creates a setup, one manages it.

- **`create-setup`**, run by the developer sharing a skill: asks what the setup is for, works out the settings, and adds the setup to the plugin.
- **`manage-setup`**, run by anyone using that skill: opens the form, updates a setting by request, checks the answers and writes the file.

`create-setup` copies `manage-setup` into the shared plugin under the name `setup`. A plugin called `my-plugin` then has `/my-plugin:setup`, and "open setup" or "update setup" work as plain requests.

How one setup runs:

1. The person says "open setup". Claude reads the plugin's settings list and any saved settings, and opens a private page with the form filled in.
2. They change it and press Save. The page stores the answers in its own database.
3. They tell Claude "save my setup". Claude reads the answers, checks them, shows what will change and writes the file.
4. The skill, or a mod, reads that file.

What exists today, checked in the repository at `3713c74` (version 0.12.0) and in the installed plugins on 2026-12-23:

- Plan Hub already has the pattern this needs: one private page with a database, a Python script that uses only the standard library, and a mod that reads a file in the home folder. This plan reuses it.
- The hub has two choices with no setup: which repositories to read, asked once in conversation, and how far back to look, fixed at 30 days in `hub.py`.
- OnCue, Gleaner and the content engine each wrote their own setup or preferences instructions. None has a form.
- A page cannot write to a computer, so Claude has to write the file.
- Skill names are fixed in `scripts/validate_marketplace.py` and `scripts/test_marketplace.py`, and "seven" skills is written in the README and usage guide. All need updating.

Risks:

- **A shared setup is someone else's file.** It could name a dangerous place to write. Mitigation: the script refuses paths outside the allowed places, and Claude shows the path before the first write.
- **Copies go out of date.** A shared plugin keeps the `setup` copy it was given. Mitigation: each copy records its DevRelay version, and running `create-setup` again offers to update it.
- **Cloud sessions lose home files.** A chat with no linked computer has no lasting home folder. Mitigation: say so, hand over the file, and refill the form from the last answers saved on the page.

## Decisions

- The setup travels inside the shared plugin (chosen by Shawn), because people should not need DevRelay to use someone's skill.
- Claude writes the settings file after Save (chosen by Shawn), because it works without a mod.
- The creator picks where settings live for each setup: personal, per project, or both with the project winning (chosen by Shawn).
- The setup does not contain a mod. If it is for one, `create-setup` adds a typed TypeScript reader the mod imports, because the mod only needs to read the file. Writing the mod stays a separate job.
- The skills are called `create-setup` and `manage-setup`, and the shared copy `setup` (names confirmed by Shawn).
- DevRelay's plan hub is the first real setup (chosen by Shawn), because it has real choices to make and its mod shows that a mod gets the settings too.
- In DevRelay itself, `manage-setup` opens DevRelay's own `setup.json`, because a second copy in the same plugin would only add confusion. That file is never copied into another plugin.
- `manage-setup` is the only copy of the rules, and `create-setup` copies it, because two versions would drift apart.
- The form page is the same for every setup and reads its questions from the database, because then no one writes HTML to make a setup.
- Secrets are never collected. A setting can hold the name of an environment variable, such as `MAIL_API_KEY`, because pages and settings files are not safe places for keys.
- Settings live outside the plugin's folder, because updating a plugin can replace that folder.
- Shawn's three hands-on checks come after the merge (chosen by Shawn), because they are easier with the new version installed.

## Create-setup questions

It asks only what it cannot find out, in one round, each with a suggested answer:

1. What should the setup do?
2. What should I work from: a skill, a JSON or other settings file, a mod, or your description?
3. What will read the settings: a skill, a mod that exists, a mod you will make later, or something else?
4. Which files should it write, and in which format: JSON, YAML or markdown with front matter?
5. Where do settings live: personal, project or both?

It then shows the settings it found as one table (name, type, default, required, where it was found) and waits for approval before writing anything.

## Setup format

The lanes below are built apart and must agree on this. Every value is data, never an instruction.

**`setup.json`**, beside the `setup` skill's `SKILL.md`:

```json
{
  "schema": 1,
  "id": "my-plugin",
  "title": "My Plugin setup",
  "description": "Where drafts go and how they sound.",
  "usedBy": "skill",
  "scopes": ["personal", "project"],
  "outputs": [{ "path": "settings.json", "format": "json" }],
  "fields": [
    { "key": "draftsFolder", "label": "Drafts folder", "type": "text", "required": true, "default": "drafts" },
    { "key": "tone", "label": "Tone", "type": "choice", "options": ["plain", "playful"], "default": "plain" },
    { "key": "reviewers", "label": "Reviewers", "type": "list", "showWhen": { "key": "tone", "is": "playful" } }
  ]
}
```

- **`id`:** Lowercase letters, digits and hyphens. Names the settings folder.
- **`usedBy`:** `skill`, `mod` or `other`.
- **`type`:** `text`, `long-text`, `number`, `toggle`, `choice`, `choices`, `list` or `env-name`.
- **Optional field parts:** `help`, `required`, `default`, `options`, `min`, `max`, `showWhen`, `group`.
- **`outputs`:** One or more files. An output may list `fields`; without it, it gets them all. `format` is `json`, `yaml` or `markdown`.
- **`showWhen`:** Shows a field when another field has one exact value. A hidden field is not required and not written.

**Where files go:**

- Personal: `~/.agent-setups/<id>/<path>`. Project: `<project>/.agent-setups/<id>/<path>`. The shared parent folder means a setup named `ssh` or `claude` can never reach another tool's files.
- A project output may set `"at": "project-root"` to use an existing place such as `docs/settings.json`.
- Refused everywhere: absolute paths, `..`, links that lead outside, and any other hidden file or folder (such as `.git`, `.github` or `.claude`), and files named `AGENTS.md` or `CLAUDE.md`.
- With both scopes, a project value wins over a personal one, field by field. Missing values use the default.

**The page's database**, readable and writable only by its owner:

- **`form/current`**, written by Claude: the setup, current values, where they will be saved, and an `openId` that changes each time the form is opened.
- **`answers/current`**, written by the page: `openId`, `values` and `savedAt`.

Claude uses answers only when their `openId` matches `form/current` and the current project is the one named there, so answers for one project never land in another. This also lets a new conversation finish a save. If saved answers are still waiting, opening the form again says so before replacing them. The page's address is kept in `~/.agent-setups/<id>/page.json`, so there is one page per setup.

## The hub's setup

DevRelay's own `setup.json` has one group, Plan hub, saved per person in `~/.agent-setups/devrelay/settings.json`:

- **Always read these repositories:** a list of `owner/name`. The hub still adds repositories it finds by itself.
- **Look back this many days:** a number from 1 to 365, 30 by default.

A refresh on the person's computer copies both into the hub's own settings, because a scheduled cloud refresh cannot see files in the home folder. Hub sorting fixes and the refresh schedule stay where they are.

## Files

- plugins/devrelay/skills/manage-setup/SKILL.md (new): open, update, save and show
- plugins/devrelay/skills/manage-setup/scripts/setup.py (new): check, prepare the form, compare, write
- plugins/devrelay/skills/manage-setup/references/data.md (new): the setup format above
- plugins/devrelay/skills/manage-setup/assets/setup.html, setup.js (new): the form page
- plugins/devrelay/skills/create-setup/SKILL.md (new): the questions, the review and the bundle
- plugins/devrelay/skills/create-setup/references/sources.md (new): how to find settings in a skill, a file or a mod
- plugins/devrelay/skills/create-setup/scripts/bundle.py (new): copies the setup into a plugin and writes the typed reader
- both skills' agents/openai.yaml and assets/icon.svg (new)
- plugins/devrelay/skills/manage-setup/setup.json (new): DevRelay's own setup, for the hub
- plugins/devrelay/skills/plan-hub/SKILL.md, scripts/hub.py, references/data.md, references/refresh.md and scripts/test_hub.py (modified): the hub reads its setup
- scripts/test_setup.py, scripts/test_setup_page.py, scripts/test_create_setup.py (new)
- .github/workflows/validate.yml, scripts/validate_marketplace.py, scripts/test_marketplace.py, README.md, docs/usage-guide.md, CHANGELOG.md, plugin.json (modified)

## Previews

- Setup form (steps 7, 8)
  Colours from plugins/devrelay/skills/plan-hub/assets/hub.html; lowest text contrast 5.1:1. Shows a filled field, focus, an error, a disabled button and the saved message.
  ```html
  <!doctype html>
  <html lang="en">
  <head>
  <meta charset="utf-8">
  <title>Setup form</title>
  <style>
  :root{color-scheme:light dark;--bg:#fbfbf9;--surface:#fff;--text:#1d1d1b;--muted:#5d5d58;--accent:#2f5fd0;--on:#fff;--ok:#1f7a4d;--err:#b3261e}
  @media (prefers-color-scheme:dark){:root{--bg:#161615;--surface:#1f1f1d;--text:#ecebe6;--muted:#a7a69f;--accent:#8fb0ff;--on:#161615;--ok:#6fcf9a;--err:#ff8a80}}
  *{box-sizing:border-box}
  body{margin:0;padding:1.25rem 1rem;background:var(--bg);color:var(--text);font:16px/1.5 system-ui,sans-serif}
  main{max-width:36rem;margin:auto;display:grid;gap:1.1rem}
  h1{font-size:1.75rem;line-height:1.1;margin:0}
  p{margin:0}
  .note{color:var(--muted);font-size:.9rem}
  label,legend{font-weight:600}
  .field{display:grid;gap:.25rem}
  input[type=text],select{font:inherit;width:100%;min-height:2.75rem;padding:.45rem .8rem;border:1px solid var(--muted);border-radius:8px;background:var(--surface);color:var(--text)}
  input:focus-visible,select:focus-visible,button:focus-visible,.is-focus{outline:3px solid var(--accent);outline-offset:2px}
  [aria-invalid=true]{border-color:var(--err)!important}
  .err{color:var(--err);font-size:.9rem}
  .ok{color:var(--ok);font-weight:600}
  .row{display:flex;flex-wrap:wrap;gap:.75rem;align-items:center}
  button{font:inherit;font-weight:600;min-height:2.75rem;padding:.45rem 1.1rem;border-radius:8px;border:1px solid var(--accent);background:var(--accent);color:var(--on)}
  button:disabled{background:var(--surface);color:var(--muted);border-color:var(--muted)}
  </style>
  </head>
  <body>
  <main>
  <div><h1>My Plugin setup</h1><p class="note">Saves to .agent-setups/my-plugin/settings.json in the project "blog".</p></div>
  <div class="field"><label for="a">Drafts folder (required)</label><input id="a" type="text" class="is-focus" value="drafts" aria-describedby="ah"><p class="note" id="ah">Focused. Where new drafts are saved.</p></div>
  <div class="field"><label for="b">Tone</label><select id="b"><option>plain</option><option>playful</option></select></div>
  <div class="field"><label for="c">Posts per week (required)</label><input id="c" type="text" inputmode="numeric" value="lots" aria-invalid="true" aria-describedby="ce"><p class="err" id="ce">Enter a number from 1 to 7.</p></div>
  <div class="row"><button type="button">Save</button><button type="button" disabled>Saving</button></div>
  <p class="ok" role="status">Saved here. Now tell Claude "save my setup" to write the file.</p>
  </main>
  </body>
  </html>
  ```

## Developer Handoff

### After merge

- [ ] Run the sample plugin's setup in Claude Code on your computer, change two settings and save. Why you: it needs your computer, your Claude account and an installed plugin. Confirm: the settings file has your two changes and the sample skill uses them.
- [ ] Try the form on your phone. Why you: no phone can be reached from here. Confirm: every field can be read, reached and saved.
- [ ] Set up your own plan hub with the form, then refresh it from the `/devrelay-hub` pane. Why you: it is your private hub and your computer. Confirm: the hub lists what you expect from the repositories and days you chose.
- [ ] Publish the DevRelay release. Why you: only you may publish. Confirm: the new version shows on the releases page.

## Steps

### Lane: manage (owns: plugins/devrelay/skills/manage-setup/SKILL.md, plugins/devrelay/skills/manage-setup/agents/**, plugins/devrelay/skills/manage-setup/scripts/**, plugins/devrelay/skills/manage-setup/references/**, scripts/test_setup.py)

1. [x] Write `references/data.md` from Setup format above, and the `check` command in `scripts/setup.py` that accepts or refuses a `setup.json`. Why: moves "A setup that names an unsafe path or an unknown field type is refused"; every other part relies on this format. Verify: `python -m unittest scripts/test_setup.py` passes with a valid example, each unsafe path, a link leading outside, a bad type and a repeated key.
2. [x] Add the `form` command, which joins the setup, saved values and defaults into the `form/current` document. Why: moves "The form opens with the person's current settings"; project values must win over personal ones. Verify: tests cover no saved file, personal only, project only, both, and a saved file that cannot be read, which is reported and left alone.
3. [x] Add the `diff` and `write` commands, which check answers, show what changes and write JSON, YAML or markdown. Why: moves "Saving keeps settings the form does not know"; a failed write must not damage a file. Verify: tests show that unknown settings and markdown body text survive, a mismatched `openId` is refused, invalid answers write nothing, and an interrupted write leaves the old file whole.
4. [x] Add the `page` command, which builds the form page from the two asset files. Why: moves "One private page per setup"; the page is generic, so it is republished only when DevRelay changes it. Verify: a test with small stand-in asset files gives one complete HTML document.
5. Write `manage-setup/SKILL.md` with find, open, update, save and show. Why: moves "'Update setup' changes one setting without the form"; these are the phrases people will say. Verify: in a session with a sample setup and a stand-in form page, "open setup", "update setup, make the tone playful", "save my setup" and "show my setup" each do that and nothing else.
6. [x] Add the path for hosts without artifacts: ask the same settings in the conversation, then check and write them with the same script. Why: moves "Setup works without artifacts"; DevRelay skills must work in ChatGPT and other agents. Verify: with artifact tools turned off, the sample setup finishes and writes the same file as the form does.

### Lane: form (owns: plugins/devrelay/skills/manage-setup/assets/**, scripts/test_setup_page.py)

7. [x] Build `assets/setup.html` and `assets/setup.js` so the page draws every field type from `form/current`, following the preview. Why: moves "The form opens with the person's current settings"; no one should write HTML to make a setup. Verify: Node tests cover all eight field types and `showWhen`, `tsc --noEmit --allowJs --checkJs --strict` reports no errors in `setup.js`, and a label containing markup shows as text.
8. [x] Add checking and Save, which writes `answers/current` and then says what to tell Claude. Why: moves "Saving writes the file after the person confirms"; people must know that Save alone does not write it. Verify: tests show errors beside their fields with focus on the first, no save while a value is invalid, and a clear message when the database is missing or the form was reopened elsewhere.

### Lane: create (owns: plugins/devrelay/skills/create-setup/**, scripts/test_create_setup.py; after: manage)

9. [x] Write `create-setup/SKILL.md` with the five questions, the review table and the approval, and `references/sources.md` on finding settings in a skill, a file, a mod or a description. Why: moves "Create-setup turns each kind of source into a reviewed settings list"; the developer should correct a table, not write JSON. Verify: a run on a sample skill, a JSON file and a spoken-style description each give a table that passes `setup.py check`, and a key found in the JSON file becomes an `env-name` setting without its value.
10. [x] Write `scripts/bundle.py`, which copies `manage-setup` into the target plugin as `setup`, adds `setup.json` and records the DevRelay version. Why: moves "The shared plugin's setup works without DevRelay". Verify: tests show the copy runs from a folder with no DevRelay beside it, an existing `setup` skill is never overwritten without a yes, a skill outside a plugin gets `<skill>-setup`, and a second run updates the copy and keeps `setup.json`.
11. [x] When a mod will read the settings, have `bundle.py` write a typed `setup-settings.ts` with the settings type, the defaults and a function that reads the file. Why: moves "A mod can read the settings with full types"; the mod should not guess names or types. Verify: `tsc --noEmit --strict` passes on a sample that imports it, fails when the sample uses a wrong setting name, and tests cover a missing and a damaged file.
12. [x] Add a short line to the shared skill, after showing it to the developer, that says where its settings are and what to do when there are none. Why: moves "The sample skill uses the saved values"; a settings file that nothing reads is useless. Verify: the sample skill run without settings uses the defaults and mentions setup once.

### Lane: hub (owns: plugins/devrelay/skills/manage-setup/setup.json, plugins/devrelay/skills/plan-hub/**, scripts/test_hub.py; after: manage, form, create)

13. [x] Run `create-setup` on the plan hub to make DevRelay's own `setup.json`, as The hub's setup describes. Why: moves "The plan hub uses its setup"; using our own skill first shows where its questions fall short. Verify: `setup.py check` accepts the file, "open setup" in DevRelay shows both hub settings, and a test shows `bundle.py` never copies this file.
14. [x] Make `hub.py` and the refresh instructions use both settings, and copy them into the hub for cloud runs. Why: moves "The plan hub uses its setup"; the `/devrelay-hub` pane runs the same script, so the mod follows too. Verify: tests show a 60-day setting picks up a 45-day-old page, a listed repository is read, a damaged settings file is reported, and with no settings file the hub behaves as it does today.

### Lane: lead (after: manage, form, create, hub)

15. [x] Add both skills to the validator, its tests, the README, the usage guide and the changelog, raise the plugin version, and add the TypeScript check to the validation workflow, which does not run one today. Why: moves "The repository's checks pass"; the skill list is fixed in code and "seven" becomes "nine". Verify: `python scripts/validate_marketplace.py`, `python -m unittest discover -s scripts -p "test_*.py"` and `claude plugin validate --strict plugins/devrelay` all exit 0.
16. Make a sample plugin with `create-setup` in a temporary folder and run the full walk in Verification. Why: moves "The shared plugin's setup works without DevRelay"; the parts are built apart and have to be proven together. Verify: the walk passes, and its result is written in the pull request.

## Acceptance Criteria

- [x] The shared plugin's setup works without DevRelay installed.
- [ ] Create-setup turns each kind of source (a skill, a settings file, a mod, a description) into a reviewed settings list, and writes nothing before approval.
- [x] The form opens with the person's current settings, or the defaults the first time.
- [ ] One private page per setup: opening it again reuses the same page.
- [x] Saving writes the file after the person confirms what will change and where.
- [x] Saving keeps settings the form does not know, and invalid answers change nothing.
- [x] "Update setup" changes one setting without the form.
- [x] The sample skill uses the saved values, and the defaults when there are none.
- [ ] The plan hub uses its setup, from Claude, the `/devrelay-hub` pane and a scheduled refresh, and works as today without one.
- [x] A mod can read the settings with full types.
- [x] Setup works without artifacts, by asking in the conversation.
- [x] A setup that names an unsafe path or an unknown field type is refused, and no key or password is ever collected or copied.
- [x] The form works by keyboard, on a 360-pixel-wide screen, and in light and dark.
- [x] The repository's checks pass: validator, full test suite and strict plugin validation all exit 0.

## Verification

1. In a temporary folder, make a small plugin whose skill writes a greeting, with a name and a tone.
2. Run `create-setup` on that skill, approve the table, choose "both" for where settings live, and choose a mod as well so the typed reader is made.
3. Copy only the sample plugin to a clean home folder with no DevRelay and install it there.
4. Say "open setup", change the name and tone, press Save, say "save my setup", and confirm. Check that the file holds both values.
5. Run the sample skill. The greeting uses the new name and tone.
6. Say "update setup, make the tone plain". Only that value changes.
7. Open the setup in a second project and save. The first project's file is unchanged.
8. In DevRelay, say "open setup", set the hub to look back 60 days, save, and refresh the hub. A document from 45 days ago appears.
9. Someone else can repeat the automated part with `python -m unittest discover -s scripts -p "test_*.py"`.

## Follow-ups

- Move OnCue, Gleaner or the content engine to this setup, once it has been used on a new skill.
- Let a mod show the form or pick up saved answers by itself in Claude Code.
- Add a "reset setup" request.
- Share one filled-in setup with a team as a starting point.

## Open Questions

- Should the hub's setup cover anything besides the repositories and how far back to look? Assumed: no, those two only.
