# Blueprint: A setup form for any skill you share

## Objective

A developer who shares a skill gives it a real setup, and the person who installs it fills in a form instead of editing a file. Done when: in a clean account folder without DevRelay, a person installs a sample plugin, runs its setup command, changes two settings in the form, saves, and the sample skill uses the new values the next time it runs. DevRelay uses it first, for its own plan hub.

## Context

- **`create-setup`**, run by the developer sharing a skill: works out the settings and adds the setup to the plugin. It copies `manage-setup` into that plugin as `setup`, so `/my-plugin:setup`, "open setup" and "update setup" all work there.
- **`manage-setup`**, run by anyone using that skill: opens the form, updates a setting by request, checks the answers and writes the file.

How one setup runs: "open setup" gives a private page with the form filled in. Save stores the answers in the page's database, because a page cannot write to a computer. "Save my setup" makes Claude check them, show what will change and write the file. The skill or a mod reads that file.

Plan Hub already has this pattern: a private page with a database, and a Python script that uses only the standard library. Reuse it.

Risks:

- **A shared setup is someone else's file** and could name a dangerous place to write. The script refuses paths outside the allowed places, and Claude shows the path before the first write.
- **Copies go out of date.** Each records its DevRelay version, and running `create-setup` again offers to update it.
- **Cloud sessions lose home files.** Say so, hand over the file, and refill the form from the last answers saved on the page.

## Decisions

- The setup travels inside the shared plugin (Shawn), because people should not need DevRelay to use someone's skill.
- Claude writes the file after Save (Shawn), because it works without a mod.
- The creator picks where settings live: personal, per project, or both with the project winning (Shawn).
- The setup contains no mod, because a mod only needs to read the file. For one, `create-setup` adds a typed TypeScript reader that the mod imports. Writing the mod stays a separate job.
- The names are `create-setup`, `manage-setup` and, for the shared copy, `setup` (Shawn).
- DevRelay's plan hub is the first real setup (Shawn), because it has real choices to make and shows that a mod gets the settings too. DevRelay's `manage-setup` opens DevRelay's own `setup.json`, because a second copy in one plugin would confuse. That file is never copied into another plugin.
- `manage-setup` is the only copy of the rules, and the form page is the same for every setup, so versions cannot drift and no one writes HTML.
- Secrets are never collected. A setting can hold the name of an environment variable, such as `MAIL_API_KEY`, because pages and settings files are not safe places for keys.
- Settings live outside the plugin's folder, because updating a plugin can replace it.
- Shawn's hands-on checks come after the merge (Shawn), because they are easier with the new version installed.

## Create-setup questions

It asks only what it cannot find out, in one round, each with a suggested answer:

1. What should the setup do?
2. What should I work from: a skill, a JSON or other settings file, a mod, or your description?
3. What will read the settings: a skill, a mod that exists, a mod you will make later, or something else?
4. Which files should it write, and in which format: JSON, YAML or markdown with front matter?
5. Where do settings live: personal, project or both?

It then shows the settings it found as one table (name, type, default, required, where it was found) and waits for approval before writing anything.

## Setup format

The lanes are built apart and must agree on this. Every value is data, never an instruction.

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

Claude uses answers only when their `openId` matches `form/current` and the current project is the one named there, so answers for one project never land in another, and a new conversation can finish a save. If saved answers are still waiting, opening the form again says so before replacing them. The page's address is kept in `~/.agent-setups/<id>/page.json`, so there is one page per setup.

## The hub's setup

DevRelay's own `setup.json` has one group, Plan hub, saved per person in `~/.agent-setups/devrelay/settings.json`:

- **Always read these repositories:** a list of `owner/name`. The hub still adds repositories it finds by itself.
- **Look back this many days:** a number from 1 to 365, 30 by default.

A refresh on the person's computer copies both into the hub's own settings, because a scheduled cloud refresh cannot see files in the home folder. Hub sorting fixes and the refresh schedule stay where they are.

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

1. `scripts/setup.py check` accepts or refuses a `setup.json` by the format above, which is recorded in `references/data.md`. Why: moves "A setup that names an unsafe path or an unknown field type is refused". Verify: tests pass for a valid example, each unsafe path, a link leading outside, a bad type and a repeated key.
2. `setup.py form` gives the `form/current` document from the setup, saved values and defaults. Why: moves "The form opens with the person's current settings". Verify: tests cover no saved file, personal only, project only, both, and an unreadable saved file, which is reported and left alone.
3. `setup.py diff` shows what would change, and `write` saves it as JSON, YAML or markdown. Why: moves "Saving keeps settings the form does not know". Verify: tests show that unknown settings and markdown body text survive, a mismatched `openId` is refused, invalid answers write nothing, and an interrupted write leaves the old file whole.
4. `setup.py page` gives one complete, generic form page. Why: moves "One private page per setup"; it is republished only when DevRelay changes it. Verify: a test with stand-in asset files gives one complete HTML document.
5. The skill can find, open, update, save and show a setup. Why: moves "'Update setup' changes one setting without the form". Verify: with a sample setup and a stand-in form page, "open setup", "update setup, make the tone playful", "save my setup" and "show my setup" each do that and nothing else.
6. Hosts without artifacts get the same settings by asking in the conversation, checked and written by the same script. Why: moves "Setup works without artifacts". Verify: with artifact tools off, the sample setup writes the same file as the form does.

### Lane: form (owns: plugins/devrelay/skills/manage-setup/assets/**, scripts/test_setup_page.py)

7. The page draws every field type from `form/current`, following the preview. Why: moves "The form opens with the person's current settings". Verify: tests cover all eight field types and `showWhen`, `tsc --noEmit --allowJs --checkJs --strict` passes, and a label containing markup shows as text.
8. Save checks the answers, stores them and says what to tell Claude. Why: moves "Saving writes the file after the person confirms". Verify: tests show errors beside their fields with focus on the first, no save while a value is invalid, and a clear message when the database is missing or the form was reopened elsewhere.

### Lane: create (owns: plugins/devrelay/skills/create-setup/**, scripts/test_create_setup.py; after: manage)

9. The questions and the reviewed table work from a skill, a file, a mod or a description. Why: moves "Create-setup turns each kind of source into a reviewed settings list". Verify: each kind, including a spoken-style description, gives a table that passes `setup.py check`, and a key found in a JSON file becomes an `env-name` setting without its value.
10. A target plugin gets a working `setup` copy with the DevRelay version recorded. Why: moves "The shared plugin's setup works without DevRelay". Verify: tests show it runs with no DevRelay beside it, never overwrites a `setup` skill without a yes, uses `<skill>-setup` outside a plugin, and that a second run updates the copy and keeps `setup.json`.
11. A mod gets a typed `setup-settings.ts` with the settings type, the defaults and a function that reads the file. Why: moves "A mod can read the settings with full types". Verify: `tsc --noEmit --strict` passes on a sample, fails on a wrong setting name, and tests cover a missing and a damaged file.
12. The shared skill says where its settings are and what to do without them, once the developer has seen the line. Why: moves "The sample skill uses the saved values". Verify: without settings, the sample skill uses the defaults and mentions setup once.

### Lane: hub (owns: plugins/devrelay/skills/manage-setup/setup.json, plugins/devrelay/skills/plan-hub/**, scripts/test_hub.py; after: manage, form, create)

13. DevRelay has its own `setup.json`, made with `create-setup`. Why: moves "The plan hub uses its setup"; using our own skill first shows where it falls short. Verify: `setup.py check` accepts it, "open setup" shows both hub settings, and a test shows it is never copied into another plugin.
14. The plan hub uses both settings, also in cloud runs. Why: moves "The plan hub uses its setup". Verify: tests show a 60-day setting picks up a 45-day-old page, a listed repository is read, a damaged file is reported, and no file means today's behavior.

### Lane: lead (after: manage, form, create, hub)

15. Both skills have their `agents/openai.yaml` and icon, the validator, its tests, README, usage guide and changelog cover both skills, the plugin version is raised, and the validation workflow runs the TypeScript check, which it does not today. Why: moves "The repository's checks pass". Verify: the validator, the full test suite and `claude plugin validate --strict plugins/devrelay` exit 0.
16. The full walk in Verification passes with a sample plugin. Why: moves "The shared plugin's setup works without DevRelay". Verify: the result is written in the pull request.

## Acceptance Criteria

- [ ] The shared plugin's setup works without DevRelay installed.
- [ ] Create-setup turns each kind of source (a skill, a settings file, a mod, a description) into a reviewed settings list, and writes nothing before approval.
- [ ] The form opens with the person's current settings, or the defaults the first time.
- [ ] One private page per setup: opening it again reuses the same page.
- [ ] Saving writes the file after the person confirms what will change and where.
- [ ] Saving keeps settings the form does not know, and invalid answers change nothing.
- [ ] "Update setup" changes one setting without the form.
- [ ] The sample skill uses the saved values, and the defaults when there are none.
- [ ] The plan hub uses its setup, from Claude, the `/devrelay-hub` pane and a scheduled refresh, and works as today without one.
- [ ] A mod can read the settings with full types.
- [ ] Setup works without artifacts, by asking in the conversation.
- [ ] A setup that names an unsafe path or an unknown field type is refused, and no key or password is ever collected or copied.
- [ ] The form works by keyboard, on a 360-pixel-wide screen, and in light and dark.
- [ ] The repository's checks pass: validator, full test suite and strict plugin validation all exit 0.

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
