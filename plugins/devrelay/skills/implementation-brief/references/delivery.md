# Delivering the brief view

The view is a convenience for reviewing and approving; the markdown brief is the record. Never edit the HTML by hand and never publish HTML that was not regenerated from the current markdown. The view is shown to the author for approval, so rendering and publishing it does not change the approval gate: nothing is built, committed or pushed before approval.

If neither files nor artifacts can be delivered, use the conversation-only handoff in SKILL.md. Resume rendering from the current Markdown when a view is available.

## Render

- With Python 3, from this skill's folder: `python3 scripts/brief.py check <brief.md>` then `python3 scripts/brief.py render <brief.md> -o <name>.html`. Fix every error in the markdown first.
- Without Python: copy `assets/brief.html` and replace the single `__BLUEPRINT_SPEC__` placeholder with the brief's text, adding one backslash after any `<` that is followed by `/script` or `!--` (so `</script` becomes `<\/script` and `<!--` becomes `<\!--`), including where backslashes are already there. Check by hand that Goal, Scope and at least one `- [ ]` acceptance criterion exist.
- With a browser and no tools: open `assets/brief.html` unfilled and choose, drop or paste the `.md`. Nothing is uploaded.
- `python3 scripts/brief.py shell` rebuilds `assets/brief.html` from the blueprint shell and `assets/brief.js`; only maintainers of this skill need it.

## By host

**Claude (Claude Code, the Claude app, Claude Desktop).** When the brief is first shown for approval, render the draft to a scratch folder outside the project and publish it as an artifact; keep the artifact's slug. After each revision and each status change, render again and republish to that same artifact (read its current version first); never create a second one. When saving the record, add `artifact: <slug>` to the front matter so a later status change, even in a new session, updates the same artifact, and put the line `**View:** [published page](<url>)` under the `# ` title so readers of the markdown can open the view. Use the URL the artifact tool returns; it cannot be built from the slug. Then render the saved record and republish once, so the page's markdown includes the line and its footer names the record's path in the repository. Without an artifact tool, hand over the HTML file as below.

**ChatGPT, Codex.** Hand over the HTML file with the markdown. Before approval, the draft markdown is in the conversation and the HTML is a downloadable file; after approval, put the HTML next to the saved markdown record. Regenerate it after each revision and status change.

**Any other agent or a person.** Same as above: the HTML file next to the markdown file, regenerated from it. If files cannot be written, give the markdown and say the view can be made by opening `assets/brief.html` and pasting it.
