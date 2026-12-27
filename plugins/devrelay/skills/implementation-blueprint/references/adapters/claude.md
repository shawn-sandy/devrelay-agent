# Adapter: Claude (Claude Code, the Claude app, Claude Desktop)

## Asking questions

Use the host's question tool when one is available (for example AskUserQuestion in Claude Code); otherwise ask in plain text. Ask everything in one round, each question with your recommended default.

## Plan mode

Claude Code's plan mode is read-only. If you are in it, draft the blueprint in the conversation and save the record once you leave plan mode with the developer's approval. Never edit files to get around it.

## Where files go

- Claude Code: the record goes in `plansDirectory` from the project's `.claude/settings.local.json`, then `.claude/settings.json`, then `~/.claude/settings.json`, otherwise `docs/devrelay/`.
- The Claude app with no repository: give the markdown in the conversation, or as a file the person can download.

## Showing the view

1. Render the view: `python3 scripts/blueprint.py render <spec> -o <name>.html`. Without Python, copy `assets/blueprint.html` and replace the `__BLUEPRINT_SPEC__` placeholder with the spec text, adding one backslash after any `<` that is followed by `/script` or `!--` (so `</script` becomes `<\/script` and `<!--` becomes `<\!--`), including where backslashes are already there. Before you publish it, check that an open blueprint's page has its build prompt, as `../copy-rules.md` says.
2. Where an artifact tool is available, publish the rendered HTML as an artifact so the developer gets a link, then record its slug in the spec's front matter as `artifact: <slug>`, put the line `**View:** [published page](<url>)` under the `# Blueprint:` title (use the URL the artifact tool returns; it cannot be built from the slug), render again and update the same artifact, and only then record `published: <fingerprint>`, from `python3 scripts/blueprint.py fingerprint <spec>`. Publishing is not finished until both keys and the link are saved. Update that same artifact after each progress update instead of creating a new one, as `references/sync.md` describes. Read the live version from the artifact tool before each update; do not store it.
3. After the page is published, and after each later update to it, update the blueprint's item in the developer's plan hub if they have one, as Updating the plan hub in `references/sync.md` describes. With no hub this does nothing and asks nothing.
4. Without artifacts, hand over the HTML file and the `.md` file. In Claude Code, the developer can open the HTML file locally in a browser.

The markdown stays the source of truth. Never publish an edited HTML page that was not regenerated from the spec.

## Reviewing a pull request

`../spec-review.md` has the rules every host shares. Models checked 2026-12-23.

- **Start a fresh reviewer:** start one subagent. It begins without the conversation. Prefer an agent type that cannot edit files.
- **Ask for this model:** `opus` or `fable`. Claude Code takes a subagent's model by family, not by version, and a family name can point to an older model, so the first line of the report decides.
- **Minimum model:** Opus 5.6 or newer, or Fable.
- **Without one:** say whether subagents or the model are missing, and offer the three choices in When there is no reviewer.

## Planning by default (opt-in)

Nothing is changed automatically. A developer who wants blueprints for every plan can add this line to their own `CLAUDE.md` (project or user level):

```text
When I ask you to plan work, use the implementation-blueprint skill.
```
