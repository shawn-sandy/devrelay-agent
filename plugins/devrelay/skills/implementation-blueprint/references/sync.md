# Keeping the view in step while building

Load this when you build from a blueprint and tick its steps or criteria as work lands (Build Team, Build Task, or a person). The markdown spec stays the source of truth; the HTML view and any published copy are regenerated from it, never edited.

## When the blueprint is one of several parts

If the front matter has `part:`, follow "Build the parts" in `splitting.md` before building starts. Tick, sync and finish each part on its own.

## Prove a step before ticking it

This applies to every blueprint, published or not, as soon as each step is built. Do not leave it for the end of the branch.

1. **Split the step's `Verify:`** into checks you can run and checks only the developer can confirm: how something sounds or looks to a person, a real device, an installed app or an account you cannot reach, a time that has not come yet. If you can test part of a check another way, do, and say what that leaves unproven. When unsure who can judge it, it is the developer's.
2. **Run your part** and read the output: every runnable check in the `Verify:`, plus the repository's build, strictest type check and tests. Check that they cover the files the step changed; a type check that skips the tests does not cover the tests. A check passes when it gives the result the `Verify:` states, including an expected failure (a RED step), and the repository's checks show no new failures against the baseline taken before building. A check the repository does not have, or that cannot apply to the files the step changed, is not needed: say so. Any other check that was skipped, or not run, has not passed.
3. **Everything passed and nothing is left for the developer:** tick the step, and any criterion this proves, in the same commit as the feature. If you may not commit, leave the tick in the same uncommitted change. Ask once, before building starts, for permission to commit after every step; it does not cover pushing or merging.
4. **A check failed:** fix it, or report it. The step stays unticked.
5. **Something is left for the developer:** leave the step unticked, commit the feature without the tick if you may, and ask. List each open check with the step number, what to do, and what they should see or hear. Say what you already proved. Tick only after they confirm that check: in a small commit of its own if you may commit, otherwise uncommitted. Silence, or a general "looks good" about something else, is not a confirmation. The same goes for a task under `## Developer Handoff`: tick it only when they confirm that task. When a check left for them is not listed there yet, add it under Before merging, so it is not lost; their confirmation ticks both.

Repeat the open checks in the final report and in the pull request description, so an unticked step always has its reason beside it.

## When it applies

Sync the view only if the spec has an `artifact:` key in its front matter, or a rendered `.html` already sits beside it. With neither, prove and tick each step as above and touch nothing else.

## After each step passes its Verify

1. Tick the step, and any acceptance criterion its Verify now proves, following "Prove a step before ticking it". Criteria proven only by `## Verification` are ticked when that walk passes. Set `updated:` to today's date with every tick or other change to the record.
2. Set `status: in-progress` and `branch: <branch>` when building starts, and `status: done` when every step and acceptance criterion is ticked and no developer task is open. In Claude Code the plugin's hook sets `done` after the edit that ticks the last box (see The completion hook and its limits); read the file again before editing it further.
3. Run `python3 scripts/blueprint.py check <spec>`, then `render <spec> -o <name>.html` (same path as before). Without Python, rebuild the page as the adapter describes. If the check fails, fix the markdown first.
4. If the spec names an `artifact:` and the host has an artifact tool, update that artifact with the new HTML, using the artifact's live version (read it from the tool each time; the spec stores only the slug). Without an artifact tool, the regenerated HTML file is the update.
5. Only after the artifact tool has updated the published page, record `published: <fingerprint>` in the front matter, from `python3 scripts/blueprint.py fingerprint <spec>`. The fingerprint leaves out its own line, so recording it does not make the spec out of date; leave `updated:` as it is in this write. A regenerated local file alone leaves `published:` as it was, so the page still shows as out of date until it is published.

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

Here "as soon as each step is built" means when its lane is integrated: the coordinator then proves each of the lane's steps in the build workspace, and their ticks go in the commit that brings the lane in, if it may commit. A step that can only be proven in the whole build, such as one still running on fixtures, stays unticked until that check passes.

A result that integration makes impossible to repeat is proven from the worker's evidence instead. For an expected failure (a RED step), the worker runs the check before writing the implementation and reports the command and its output. The coordinator ticks the step when that output shows the failure and reason the `Verify:` asks for, and the same check now passes. With no such output, the step stays unticked until the failure is shown again without the implementation.

## First publish

The adapter publishes the view first, then records `artifact: <slug>` in the front matter, puts the line `**View:** [published page](<url>)` under the `# Blueprint:` title (the URL the artifact tool returns; it cannot be built from the slug), renders again and updates the same artifact so the page's markdown includes the line, and only then records `published: <fingerprint>`. Publishing is not finished until both keys are in the file: without `artifact:` no later sync or reminder can find the page. The view ignores both keys; the second update is for the link line, which is part of the markdown the page embeds.

## When the blueprint has an issue

If the front matter has `issue: <url>`, follow "While building" in `issue.md` when building starts, when each pull request opens, and when the blueprint is parked or finished.

## When a pull request opens

Right after a pull request that builds the blueprint opens, offer one review against its spec, as `spec-review.md` describes.

## When the work is finished

Run this once more when the work's pull request merges, or when `status` is set to `done`, even if the last step already synced: the final ticks and status often land after it.

1. If the spec still uses a legacy status word (`completed`, `todo`, `in_progress`; the check warns), write the current one (`done`, `draft`, `in-progress`). If the check warns that everything is ticked but the status is not `done`, set `done`. Change nothing else: this step never sets `done` while a box is open, so a blueprint with open steps or developer tasks stays `in-progress`. If After merge tasks are open, tell the developer which ones; when they confirm the last, set `done` and run this step again.
2. If the spec has no `artifact:` key, look the page up by its title (the `# Blueprint:` line) with the host's artifact list tool, among your own artifacts. One match: record its slug and add its `**View:**` link line as in First publish. None: ask the developer whether to publish one; this step never publishes a page nobody published before. More than one: ask the developer which, and record it. With no artifact tool, skip this.
3. Run `check`, `render`, update the artifact, record the fingerprint and update the plan hub, as in steps 3 to 6 above. With no artifact tool, regenerate the HTML file only.

## The completion hook and its limits

The DevRelay plugin for Claude Code ships a hook for briefs and blueprints in the plans folder (only when it is inside the project) and `docs/devrelay/`. It never ticks a box, because it cannot know whether a check passed.

**Which record is being built.** A record is linked to a branch when its front matter has `branch: <that branch>`, or when the branch edited it and it is `in-progress` or `done`. Writing a record does not link it, and a record that names another existing branch stays with that branch.

- **A prompt that names a record** (its file name or path, or an artifact link saved in the record) is remembered for the session. The first code commit then writes `branch:` and `status: in-progress`. If the branch already builds a record, or several were named, ask the developer. If a request says "build" or "implement" but names no record while some are active, the session is told to ask which one before building; the first code commit asks again if none is linked.
- **On the default branch** the link lasts for the session only, and no `branch:` is written.
- **To park or switch**, remove `branch:` and set `status: approved`, then link the other record.

**Developer tasks.** The hook lists them apart from the build's boxes. Open Before starting and Before merging tasks count as unfinished work. Open After merge tasks never cause a warning or a question before a merge, but they do hold back `status: done`.

**What it does.**

- **After a commit of code**, it lists the linked record's open boxes and the files committed. Tick a box only with evidence that its check passed. It is silent for commits that change only records, unless a linked record has no acceptance criteria.
- **Before a pull request opens**, it warns the user what is still open, and tells the session to tick each box that passed and explain the rest in the description. **Before a merge**, it pauses and asks the user when the checked-out branch has unfinished work, when the merge names a pull request that may be another branch, or when the check itself fails. A record with no criteria, or marked `done` with open boxes, counts as unfinished. Unlinked and unstarted records only get a warning, and a branch that changes nothing but records is silent, unless the merge names a pull request. A command that chains several merges has each one checked, and merges in other repositories are ignored. Both work for `gh pr`, `gh api` and GitHub connector tools.
- **After an edit** that ticks the last box (criteria for a brief; steps and criteria for a blueprint; developer tasks for both) in an `approved` or `in-progress` record, it sets `status: done`. A `draft` is left alone, and so is a finished record someone sets back to `in-progress`.
- **After `git push` or a new pull request**, it names the open boxes of records changed on the branch, and says when a finished record is not `done` or not committed. It also writes the text of a pull request note, starting with `<!-- devrelay-completion -->`. Post it as one comment, and update that comment when the text changes. A push that changes nothing in the records is silent.

**Limits.**

- It uses local files and local git only. It checks the branch that is checked out when the command starts and names it in the message. It cannot tell which branch a pull request number belongs to, so `gh pr merge 3`, a `gh api` merge and every connector merge ask, even when the work is finished. To have the work checked instead, check out its branch and run `gh pr merge` with no number, or with that branch's name. A repository with no brief or blueprint on any branch known locally is never asked about.
- It does not see merges clicked on GitHub, `git merge`, or commands inside a script or `bash -c "..."`.
- An unattended run cannot answer the merge question, so that merge is refused.
- Renaming a branch leaves the old name in `branch:`; the record still counts as linked only if the branch edited it.
- An artifact link that is not saved in a record cannot be matched; the hook asks the session to open it and match the title.
- Names from prompts are kept outside the repository, in the plugin's data folder, for 30 days. The prompt text is not.
- Other hosts have no hook: set the status and branch by hand; `check` warns when `done` was forgotten.

## The merge reminder and its limits

The DevRelay plugin for Claude Code ships a hook that runs after `gh pr merge` in a session. It looks in the plans folder (only when it is inside the project) and `docs/devrelay/` for specs with an `artifact:` key whose `published:` value is missing or no longer matches `fingerprint`, and asks the session to republish them. It covers briefs too, once they have a `published:` value; older briefs without one are skipped. It reacts to `gh pr merge` at the start of a command or after `;`, `&`, `|` or a new line; other forms, such as `(gh pr merge 3)` or `GH_TOKEN=x gh pr merge 3`, get no reminder. It only reminds; it cannot update a page itself, and it is silent when nothing is out of date.

It sees only merges run inside a Claude Code session with the plugin installed. A merge clicked on GitHub, run from a terminal, or made by another tool is not seen: the next session's closing step, or `fingerprint` compared by hand with `published:`, catches it. A GitHub Action would not help, because CI cannot reach the artifact tool; at most it could fail a check on a stale page and block merges over a display problem.
