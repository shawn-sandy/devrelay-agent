# Adapter: ChatGPT and Codex

## Asking questions

Ask in plain text in one round, each question with your recommended default. In a voice conversation, keep each question to one sentence.

## Where files go

- Codex, or ChatGPT with a repository workspace: save the record in `docs/devrelay/` unless the project's `AGENTS.md` names a plans folder.
- ChatGPT with no repository: give the markdown as a downloadable `.md` file, and also in the conversation if it is short.

## Showing the view

1. Where Python is available (for example in a code environment), render the view: `python3 scripts/blueprint.py render <spec> -o <name>.html`. Hand over the HTML file with the `.md` file.
2. Without Python, copy `assets/blueprint.html` and replace the `__BLUEPRINT_SPEC__` placeholder with the spec text, adding one backslash after any `<` that is followed by `/script` or `!--` (so `</script` becomes `<\/script` and `<!--` becomes `<\!--`), including where backslashes are already there. Hand that file over. Before you hand over either page, check that an open blueprint's page has its build prompt, as `../copy-rules.md` says.
3. Where canvas is available, you can also show the rendered HTML there for preview, but the downloadable `.md` remains the record.
4. The person can also open an unfilled `assets/blueprint.html` in any browser and choose the `.md` file. Nothing is uploaded.

The markdown stays the source of truth. After progress updates, regenerate the HTML from it rather than editing the page.

## Reviewing a pull request

`../spec-review.md` has the rules every host shares. Models checked 2026-12-23.

- **Start a fresh reviewer:** start one new subagent, asking for it by name, such as "spec reviewer", and use the default agent type, because a custom agent's file can set its own model. Give it no copy of the conversation: where the spawn tool has `fork_turns`, set `fork_turns: "none"`. Leaving it out can copy the whole conversation, and such a copy keeps the session's model and refuses the one you ask for. The subagent shares the session's permissions, so it cannot be locked to read-only; the comparison of the working tree matters here.
- **Ask for this model:** the newest GPT Astra the plan offers (now `gpt-6.3-astra`). If Astra is not available, GPT-6.2 Sol (`gpt-6.2-sol`) or a newer Sol. If the spawn tool takes no model, the subagent runs on the session's own, or on a default set in the Codex settings; go on only if that one meets the minimum.
- **Minimum model:** GPT-6.2 Sol or newer. An Astra counts from the same version, 6.2. Terra and Luna do not count, whatever their version.
- **Without one:** if the plan has neither model, or there are no subagents, say which and offer the three choices in When there is no reviewer. A new session can use another model only if the plan has it.

## Planning by default (opt-in)

Nothing is changed automatically. A developer who wants blueprints for every plan can add this line to their project's `AGENTS.md`, or to their ChatGPT custom instructions:

```text
When I ask you to plan work, use the implementation-blueprint skill.
```
