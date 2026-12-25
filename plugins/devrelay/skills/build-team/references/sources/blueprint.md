# Source: an approved implementation blueprint

Load this file when the source is an implementation blueprint (a markdown file with `# Blueprint:` or `# Plan:`, steps that carry `Why:` and `Verify:`, and acceptance criteria), usually written with the implementation-blueprint skill. It can describe front-end work, back-end work or both, with or without a prototype.

## Read it

Check the front matter first. Build only a blueprint whose `status` is `approved` or `in-progress`. If it is `draft`, stop and ask the developer to approve it; do not approve it yourself. If the blueprint skill's checker is available, run it and treat its errors as blockers.

The blueprint already made the plan. Do not re-plan it: the readiness pass fills gaps the blueprint leaves; it does not replace its decisions.

## Map it to the spec

| Blueprint | Shared spec |
|---|---|
| `### Lane: name` | one part, named after the lane |
| `owns:` paths | the files that part may write; a path two lanes share is a shared file with one owner |
| `after:` | merge and build order; a lane starts only after the lanes it names are done |
| Steps in the lane | the part's task list, in order |
| each step's `Verify:` | that part's per-part checks, with the pass condition the step states |
| Acceptance Criteria and Verification | whole-build checks |
| Developer Handoff | the question round (Before starting) and the report (the rest); each part waits for the tasks that block its steps |
| Follow-ups | the spec's follow-ups, unchanged |
| Open Questions | the spec's open questions; the spec cannot be approved while any remain |
| Previews | the part's reference excerpt, when a lane has one |

A blueprint with no lanes is one part, or split along its phases if the developer agrees. Lanes with `after:` chains build in sequence even when the strategy is parallel.

## Gaps go back to the blueprint

If the blueprint is wrong or silent on something the build needs (a missing owner, a step with no runnable `Verify:`, a lane that collides with another), do not patch it in the spec alone. Put it to the developer as a change to the blueprint, update the blueprint once they agree, and carry the change into the spec.

## Keep it current

As each step is built, follow "Prove a step before ticking it" in the blueprint skill's `references/sync.md`: run its `Verify:`, tick it (`[x]`) in the feature's own commit when everything passes, and make what only the developer can check a developer task. Tick a developer task only when the developer confirms it, and add one found while building to the right checklist and tell them at once. With parallel lanes, the coordinator does this as it integrates each lane. Set `status: in-progress` and `branch: <branch>` (the branch the pull request comes from) when building starts, `status: built` when every step and build check is ticked, and `status: done` when the `After release:` checks and developer tasks are ticked too.

Keep the blueprint's HTML view in step as in the blueprint skill's `references/sync.md`: after each lane is integrated, re-render, and update the artifact named by `artifact:` in the front matter. Only the coordinating session ticks, renders and updates; parallel workers never do. A blueprint with no `artifact:` key and no rendered HTML beside it needs none of this. When the pull request merges, or the blueprint is set to `built` or `done`, the coordinator runs the closing step in `sync.md` ("When the work is finished").

If the blueprint's front matter has `issue: <url>`, also follow "While building" in the blueprint skill's `references/issue.md`: the in-progress label, and the issue line in every pull request. Only the coordinating session does this.

## Front end or back end

A lane with a prototype or previews gets the prototype's checks from `references/sources/prototype.md`. A back-end lane (APIs, jobs, data, migrations, scripts) asks no prototype or layout questions: its checks are the repository's own tests and commands, plus each step's `Verify:`.
