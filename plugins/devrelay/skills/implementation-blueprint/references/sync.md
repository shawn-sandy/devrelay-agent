# Keeping the view in step while building

Load this when you tick a blueprint's steps or criteria as work lands (Build Team, Build Task, or a person). The markdown spec stays the source of truth; the HTML view and any published copy are regenerated from it, never edited.

## When it applies

Sync only if the spec has an `artifact:` key in its front matter, or a rendered `.html` already sits beside it. With neither, build and tick as usual and touch nothing else.

## After each step passes its Verify

1. Tick the step, and any acceptance criterion its Verify now proves. Criteria proven only by `## Verification` are ticked when that walk passes.
2. Set `status: in-progress` on the first tick, and `status: done` when every acceptance criterion is ticked.
3. Run `python3 scripts/blueprint.py check <spec>`, then `render <spec> -o <name>.html` (same path as before). Without Python, rebuild the page as the adapter describes. If the check fails, fix the markdown first.
4. If the spec names an `artifact:` and the host has an artifact tool, update that artifact with the new HTML, using the artifact's live version (read it from the tool each time; the spec stores only the slug). Without an artifact tool, the regenerated HTML file is the update.

One sync per step, not per checkbox: batch every box that step ticked.

## A rejected update

If the tool says the artifact is out of date, read the artifact again to get its live version, regenerate the HTML from the spec (step 3), and retry once. If it is rejected again, stop updating, keep the regenerated file, and tell the developer. Never publish a page that was not regenerated from the spec.

## Parallel lanes

Workers never tick, render or update the artifact. The coordinating session does all three, once per lane, after that lane's last Verify passes and the coordinator has integrated its changes into the build workspace (no Git commit or merge is needed or implied), so two workers can never update the artifact at once.

## First publish

The adapter publishes the view first, then records `artifact: <slug>` in the front matter. The view ignores the key, so the first page needs no republish; the next sync embeds it.
