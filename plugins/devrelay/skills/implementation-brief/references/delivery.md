# Delivering the brief view

The view is a convenience for reviewing and approving; the markdown brief is the record. Never edit the HTML by hand and never publish HTML that was not regenerated from the current markdown. The view is shown to the author for approval, so rendering and publishing it does not change the approval gate: nothing is built, committed or pushed before approval.

## Render

- With Python 3, from this skill's folder: `python3 scripts/brief.py check <brief.md>` then `python3 scripts/brief.py render <brief.md> -o <name>.html`. Fix every error in the markdown first.
- Without Python: copy `assets/brief.html` and replace the single `__BLUEPRINT_SPEC__` placeholder with the brief's text, adding one backslash after any `<` that is followed by `/script` or `!--` (so `</script` becomes `<\/script` and `<!--` becomes `<\!--`), including where backslashes are already there. Check by hand that Goal, Scope, at least one `- [ ]` acceptance criterion and, in a brief created on or after 2026-12-26, Verification exist.
- With a browser and no tools: open `assets/brief.html` unfilled and choose, drop or paste the `.md`. Nothing is uploaded.
- Before you show or publish the page of an open brief (`draft`, `approved` or `in-progress`), check that it has a Build prompt section with its Copy button. If it is missing, the brief has an error to fix or the page came from an older version of this skill: fix the markdown and render again. The section names the brief's path when the brief is inside a repository; otherwise the page says that the brief's full text is added when you copy, and that is expected for a draft. A `built` or `done` brief has one line there instead, saying why there is no prompt, and `render` prints a `no-prompt` warning. That warning is expected for those two and needs no fix. When the default branch does not have the brief yet, the prompt also names the branch that was checked out at the render, so render again after switching branches, and push the branch before anyone else uses the prompt.
- `python3 scripts/brief.py shell` rebuilds `assets/brief.html` from the blueprint shell and `assets/brief.js`; only maintainers of this skill need it.

## By host

**Claude (Claude Code, the Claude app, Claude Desktop).** When the brief is first shown for approval, render the draft to a scratch folder outside the project and publish it as an artifact; keep the artifact's slug. After each revision and each status change, render again and republish to that same artifact (read its current version first); never create a second one. When saving the record, add `artifact: <slug>` to the front matter so a later status change, even in a new session, updates the same artifact, and put the line `**View:** [published page](<url>)` under the `# ` title so readers of the markdown can open the view. Use the URL the artifact tool returns; it cannot be built from the slug. Then render the saved record and republish once, so the page's markdown includes the line and its footer names the record's path in the repository. After every republish of a saved record, and only once the artifact tool has updated the page, record `published: <fingerprint>` in the front matter, from `python3 scripts/brief.py fingerprint <brief.md>`; the plugin's merge reminder compares it, and the fingerprint leaves out its own line. Without an artifact tool, hand over the HTML file as below.

Once the record is saved with its `artifact:` key and link line, update the plan hub after every republish, as Updating the plan hub describes.

**ChatGPT, Codex.** Hand over the HTML file with the markdown. Before approval, the draft markdown is in the conversation and the HTML is a downloadable file; after approval, put the HTML next to the saved markdown record. Regenerate it after each revision and status change.

**Any other agent or a person.** Same as above: the HTML file next to the markdown file, regenerated from it. If files cannot be written, give the markdown and say the view can be made by opening `assets/brief.html` and pasting it.

## Updating the plan hub

A developer who uses the Plan Hub skill has one private page that lists their documents. After this document's own page is updated, and never before or in its place, update its item there:

1. Before you update the document's page, run `python3 ../plan-hub/scripts/hub.py item <record.md>` from this skill's folder, in the same command as the check of the record. Run it at every sync, because `data` changes each time. If it prints `"hub": null` or a `skip`, there is nothing to do: stop here, with no message and no question.
2. Otherwise read the document at `path` in the artifact whose slug is `hub`, only to get its version. Send that read in the same message as the read of the page's own live version, so it adds no round trip.
3. After the page is updated, send one write that merges `data` into `path`, with that version (`ifVersion`) if the document exists. If it does not exist yet, add the fields under `ifNew` to the same write. Send it in the same message as the next thing the sync does anyway, such as recording the fingerprint.

The update must not add a round trip to a sync: it rides along with calls the sync already makes. Send one update per sync. Never list artifacts, read another page or start a refresh from here. If any part fails, or the hub cannot be reached, carry on: nothing stops, and the hub's next refresh catches up. Without Python or a tool that writes to an artifact's database, skip this.
