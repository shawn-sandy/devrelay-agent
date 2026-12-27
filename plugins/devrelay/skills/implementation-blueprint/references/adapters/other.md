# Adapter: any other agent, or a person

## Asking questions

Ask in whatever channel the host provides, in one round, each question with your recommended default. With no one to ask, list the questions under `## Open Questions` with the default you assumed.

## Where files go

Save the record in the project's plans folder if its agent instructions name one, otherwise in `docs/devrelay/`. If you cannot write files, give the markdown in your reply and say where it belongs.

## Showing the view

- With Python 3: `python3 scripts/blueprint.py render <spec> -o <name>.html` writes a self-contained page that opens in any browser, offline.
- Without Python: open `assets/blueprint.html` in a browser and choose the `.md` file, drop it in, or paste the text. Nothing is uploaded.
- Without a browser: the markdown is readable on its own. Report progress from `python3 scripts/blueprint.py status <spec>`, or by counting the ticked steps and criteria.
- Before you hand over a page, check that an open blueprint's page has its build prompt, as `../copy-rules.md` says.

## Reviewing a pull request

`../spec-review.md` has the rules every host shares. This adapter names no model, so none can go stale here.

- **Start a fresh reviewer:** start one subagent, background task or separate agent run that does not get this conversation, read-only if the host can do that.
- **Ask for this model:** the strongest model the host offers, by the host's own description.
- **Minimum model:** None is known. Do not stop to ask: say which model ran and that a clean report from a weaker model means less, then act on the report as usual.
- **Without one:** if the host cannot start a separate agent, say so and offer the three choices in When there is no reviewer. For a new session, suggest the strongest model the developer has.

## Planning by default (opt-in)

If the agent reads an instructions file (for example `AGENTS.md`), a developer can add:

```text
When I ask you to plan work, use the implementation-blueprint skill.
```
