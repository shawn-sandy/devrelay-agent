# Adapter: ChatGPT and Codex

## Asking questions

Ask in plain text in one round, each question with your recommended default. In a voice conversation, keep each question to one sentence.

## Where files go

- Codex, or ChatGPT with a repository workspace: save the record in `docs/devrelay/` unless the project's `AGENTS.md` names a plans folder.
- ChatGPT with no repository: give the markdown as a downloadable `.md` file, and also in the conversation if it is short.

## Showing the view

1. Where Python is available (for example in a code environment), render the view: `python3 scripts/blueprint.py render <spec> -o <name>.html`. Hand over the HTML file with the `.md` file.
2. Without Python, copy `assets/blueprint.html` and replace the `__BLUEPRINT_SPEC__` placeholder with the spec text, adding one backslash after any `<` that is followed by `/script` or `!--` (so `</script` becomes `<\/script` and `<!--` becomes `<\!--`), including where backslashes are already there. Hand that file over.
3. Where canvas is available, you can also show the rendered HTML there for preview, but the downloadable `.md` remains the record.
4. The person can also open an unfilled `assets/blueprint.html` in any browser and choose the `.md` file. Nothing is uploaded.

The markdown stays the source of truth. After progress updates, regenerate the HTML from it rather than editing the page.

## Planning by default (opt-in)

Nothing is changed automatically. A developer who wants blueprints for every plan can add this line to their project's `AGENTS.md`, or to their ChatGPT custom instructions:

```text
When I ask you to plan work, use the implementation-blueprint skill.
```
