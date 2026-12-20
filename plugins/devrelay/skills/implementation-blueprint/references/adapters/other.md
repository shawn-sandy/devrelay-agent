# Adapter: any other agent, or a person

## Asking questions

Ask in whatever channel the host provides, in one round, each question with your recommended default. With no one to ask, list the questions under `## Open Questions` with the default you assumed.

## Where files go

Save the record in the project's plans folder if its agent instructions name one, otherwise in `docs/devrelay/`. If you cannot write files, give the markdown in your reply and say where it belongs.

## Showing the view

- With Python 3: `python3 scripts/blueprint.py render <spec> -o <name>.html` writes a self-contained page that opens in any browser, offline.
- Without Python: open `assets/blueprint.html` in a browser and choose the `.md` file, drop it in, or paste the text. Nothing is uploaded.
- Without a browser: the markdown is readable on its own. Report progress from `python3 scripts/blueprint.py status <spec>`, or by counting the ticked steps and criteria.

## Planning by default (opt-in)

If the agent reads an instructions file (for example `AGENTS.md`), a developer can add:

```text
When I ask you to plan work, use the implementation-blueprint skill.
```
