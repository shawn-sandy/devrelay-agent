# Keeping the view in step while building

Load this when you tick a blueprint's steps or criteria as work lands (Build Team, Build Task, or a person). The markdown spec stays the source of truth; the HTML view and any published copy are regenerated from it, never edited.

## When it applies

Sync only if the spec has an `artifact:` key in its front matter, or a rendered `.html` already sits beside it. With neither, build and tick as usual and touch nothing else.

## After each step passes its Verify

1. Tick the step, and any acceptance criterion its Verify now proves. Criteria proven only by `## Verification` are ticked when that walk passes.
2. Set `status: in-progress` on the first tick, and `status: done` when every acceptance criterion is ticked.
3. Run `python3 scripts/blueprint.py check <spec>`, then `render <spec> -o <name>.html` (same path as before). Without Python, rebuild the page as the adapter describes. If the check fails, fix the markdown first.
4. If the spec names an `artifact:` and the host has an artifact tool, update that artifact with the new HTML, using the artifact's live version (read it from the tool each time; the spec stores only the slug). Without an artifact tool, the regenerated HTML file is the update.
5. Only after the artifact tool has updated the published page, record `published: <fingerprint>` in the front matter, from `python3 scripts/blueprint.py fingerprint <spec>`. The fingerprint leaves out its own line, so recording it does not make the spec out of date. A regenerated local file alone leaves `published:` as it was, so the page still shows as out of date until it is published.

One sync per step, not per checkbox: batch every box that step ticked.

## A rejected update

If the tool says the artifact is out of date, read the artifact again to get its live version, regenerate the HTML from the spec (step 3), and retry once. If it is rejected again, stop updating, keep the regenerated file, and tell the developer. Never publish a page that was not regenerated from the spec.

## Parallel lanes

Workers never tick, render or update the artifact. The coordinating session does all three, once per lane, after that lane's last Verify passes and the coordinator has integrated its changes into the build workspace (no Git commit or merge is needed or implied), so two workers can never update the artifact at once.

## First publish

The adapter publishes the view first, then records `artifact: <slug>` in the front matter, puts the line `**View:** [published page](<url>)` under the `# Blueprint:` title (the URL the artifact tool returns; it cannot be built from the slug), renders again and updates the same artifact so the page's markdown includes the line, and only then records `published: <fingerprint>`. Publishing is not finished until both keys are in the file: without `artifact:` no later sync or reminder can find the page. The view ignores both keys; the second update is for the link line, which is part of the markdown the page embeds.

## When the work is finished

Run this once more when the work's pull request merges, or when `status` is set to `done`, even if the last step already synced: the final ticks and status often land after it.

1. If the spec still uses a legacy status word (`completed`, `todo`, `in_progress`; the check warns), write the current one (`done`, `draft`, `in-progress`). Change nothing else: this step never sets a status from the ticks, so a blueprint with open steps stays `in-progress`.
2. If the spec has no `artifact:` key, look the page up by its title (the `# Blueprint:` line) with the host's artifact list tool, among your own artifacts. One match: record its slug and add its `**View:**` link line as in First publish. None: ask the developer whether to publish one; this step never publishes a page nobody published before. More than one: ask the developer which, and record it. With no artifact tool, skip this.
3. Run `check`, `render`, update the artifact and record the fingerprint, as in steps 3 to 5 above. With no artifact tool, regenerate the HTML file only.

## The merge reminder and its limits

The DevRelay plugin for Claude Code ships a hook that runs after `gh pr merge` in a session. It looks in the plans folder (only when it is inside the project) and `docs/devrelay/` for specs with an `artifact:` key whose `published:` value is missing or no longer matches `fingerprint`, and asks the session to republish them. It reacts to `gh pr merge` at the start of a command or after `;`, `&`, `|` or a new line; other forms, such as `(gh pr merge 3)` or `GH_TOKEN=x gh pr merge 3`, get no reminder. It only reminds; it cannot update a page itself, and it is silent when nothing is out of date.

It sees only merges run inside a Claude Code session with the plugin installed. A merge clicked on GitHub, run from a terminal, or made by another tool is not seen: the next session's closing step, or `fingerprint` compared by hand with `published:`, catches it. A GitHub Action would not help, because CI cannot reach the artifact tool; at most it could fail a check on a stale page and block merges over a display problem.
