# Keeping the view in step while building

Load this when you tick a blueprint's steps or criteria as work lands (Build Team, Build Task, or a person). The markdown spec stays the source of truth; the HTML view and any published copy are regenerated from it, never edited.

## When it applies

Sync only if the spec has an `artifact:` key in its front matter, or a rendered `.html` already sits beside it. With neither, build and tick as usual and touch nothing else.

## After each step passes its Verify

1. Tick the step, and any acceptance criterion its Verify now proves. Criteria proven only by `## Verification` are ticked when that walk passes.
2. Set `status: in-progress` on the first tick, and `status: done` when every step and acceptance criterion is ticked. In Claude Code the plugin's hook sets `done` after the edit that ticks the last box (see The completion hook and its limits); read the file again before editing it further.
3. Run `python3 scripts/blueprint.py check <spec>`, then `render <spec> -o <name>.html` (same path as before). Without Python, rebuild the page as the adapter describes. If the check fails, fix the markdown first.
4. If the spec names an `artifact:` and the host has an artifact tool, update that artifact with the new HTML, using the artifact's live version (read it from the tool each time; the spec stores only the slug). Without an artifact tool, the regenerated HTML file is the update.
5. Only after the artifact tool has updated the published page, record `published: <fingerprint>` in the front matter, from `python3 scripts/blueprint.py fingerprint <spec>`. The fingerprint leaves out its own line, so recording it does not make the spec out of date. A regenerated local file alone leaves `published:` as it was, so the page still shows as out of date until it is published.

6. Update the document's item in the developer's plan hub, as Updating the plan hub describes. Its calls go in the same messages as steps 3 to 5, not after them.

One sync per step, not per checkbox: batch every box that step ticked.

## Updating the plan hub

A developer who uses the Plan Hub skill has one private page that lists their documents. After this document's own page is updated, and never before or in its place, update its item there:

1. Before you update the document's page, run `python3 ../plan-hub/scripts/hub.py item <record.md>` from this skill's folder, in the same command as the check of the record. Run it at every sync, because `data` changes each time. If it prints `"hub": null` or a `skip`, there is nothing to do: stop here, with no message and no question.
2. Otherwise read the document at `path` in the artifact whose slug is `hub`, only to get its version. Send that read in the same message as the read of the page's own live version, so it adds no round trip.
3. After the page is updated, send one write that merges `data` into `path`, with that version (`ifVersion`) if the document exists. If it does not exist yet, add the fields under `ifNew` to the same write. Send it in the same message as the next thing the sync does anyway, such as recording the fingerprint.

The update must not add a round trip to a sync: it rides along with calls the sync already makes. Send one update per sync. Never list artifacts, read another page or start a refresh from here. If any part fails, or the hub cannot be reached, carry on: nothing stops, and the hub's next refresh catches up. Without Python or a tool that writes to an artifact's database, skip this.

## A rejected update

If the tool says the artifact is out of date, read the artifact again to get its live version, regenerate the HTML from the spec (step 3), and retry once. If it is rejected again, stop updating, keep the regenerated file, and tell the developer. Never publish a page that was not regenerated from the spec.

## Parallel lanes

Workers never tick, render or update the artifact. The coordinating session does all three, once per lane, after that lane's last Verify passes and the coordinator has integrated its changes into the build workspace (no Git commit or merge is needed or implied), so two workers can never update the artifact at once.

## First publish

The adapter publishes the view first, then records `artifact: <slug>` in the front matter, puts the line `**View:** [published page](<url>)` under the `# Blueprint:` title (the URL the artifact tool returns; it cannot be built from the slug), renders again and updates the same artifact so the page's markdown includes the line, and only then records `published: <fingerprint>`. Publishing is not finished until both keys are in the file: without `artifact:` no later sync or reminder can find the page. The view ignores both keys; the second update is for the link line, which is part of the markdown the page embeds.

## When the work is finished

Run this once more when the work's pull request merges, or when `status` is set to `done`, even if the last step already synced: the final ticks and status often land after it.

1. If the spec still uses a legacy status word (`completed`, `todo`, `in_progress`; the check warns), write the current one (`done`, `draft`, `in-progress`). If the check warns that everything is ticked but the status is not `done`, set `done`. Change nothing else: this step never sets `done` while a box is open, so a blueprint with open steps stays `in-progress`.
2. If the spec has no `artifact:` key, look the page up by its title (the `# Blueprint:` line) with the host's artifact list tool, among your own artifacts. One match: record its slug and add its `**View:**` link line as in First publish. None: ask the developer whether to publish one; this step never publishes a page nobody published before. More than one: ask the developer which, and record it. With no artifact tool, skip this.
3. Run `check`, `render`, update the artifact, record the fingerprint and update the plan hub, as in steps 3 to 6 above. With no artifact tool, regenerate the HTML file only.

## The completion hook and its limits

The DevRelay plugin for Claude Code ships a hook for briefs and blueprints in the plans folder (only when it is inside the project) and `docs/devrelay/`. It never ticks a box, because it cannot know whether a check passed.

- **After an edit** that ticks the last box (criteria for a brief; steps and criteria for a blueprint) in an `approved` or `in-progress` record, it sets `status: done`. A `draft` is left alone, and so is a finished record someone sets back to `in-progress`.
- **After `git push` or `gh pr create`**, it looks at the records changed on the branch, names their open boxes, and says when a finished record is not `done` or not committed. Tick an open box only with evidence that its check passed. It also writes the text of a pull request note, starting with `<!-- devrelay-completion -->`. Post it as one comment, and update that comment when the text changes. A push that changes nothing in the records is silent.

It uses local files and local git only, so it cannot see or post pull request comments itself. It reacts to the two commands at the start of a command or after `;`, `&`, `|` or a new line; forms such as `git --no-pager push`, `(git push)` or `GH_TOKEN=x gh pr create` get no reminder. It does not see edits made by shell commands until the next push, a pull request opened outside a Claude Code session with the plugin, or a record the branch did not change. Other hosts have no hook: set the status by hand; `check` warns when it was forgotten.

## The merge reminder and its limits

The DevRelay plugin for Claude Code ships a hook that runs after `gh pr merge` in a session. It looks in the plans folder (only when it is inside the project) and `docs/devrelay/` for specs with an `artifact:` key whose `published:` value is missing or no longer matches `fingerprint`, and asks the session to republish them. It reacts to `gh pr merge` at the start of a command or after `;`, `&`, `|` or a new line; other forms, such as `(gh pr merge 3)` or `GH_TOKEN=x gh pr merge 3`, get no reminder. It only reminds; it cannot update a page itself, and it is silent when nothing is out of date.

It sees only merges run inside a Claude Code session with the plugin installed. A merge clicked on GitHub, run from a terminal, or made by another tool is not seen: the next session's closing step, or `fingerprint` compared by hand with `published:`, catches it. A GitHub Action would not help, because CI cannot reach the artifact tool; at most it could fail a check on a stale page and block merges over a display problem.
