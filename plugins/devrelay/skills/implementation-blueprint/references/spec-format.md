# Blueprint spec format

The spec is one markdown file: optional front matter, a title line, then `## ` sections. Headings are matched by name, case-insensitively. `assets/skeleton.md` is a copyable starting point.

## Front matter

```yaml
---
status: draft        # draft | approved | in-progress | built | done (default draft)
type: feature        # feature | fix | refactor | docs | chore (optional)
created: 2026-12-19  # YYYY-MM-DD, set once
updated: 2026-12-19  # YYYY-MM-DD, set on every change
repo: owner/name     # from the origin remote; leave out if there is none (optional)
priority: Medium     # Urgent | High | Medium | Low (see issue.md)
difficulty: Medium   # Small | Medium | High
---
```

Set `created:` when the record is first written and never change it. Set `updated:` to today's date on the same day, and again with every later change to the record. Recording `published:` alone is not a change: leave `updated:` as it is, or the page shows as out of date. The view shows both; an older record without them still opens.

One `key: value` per line; a `#` comment after a value is ignored. `branch: <name>` (optional) names the branch that is building the spec; it is added when building starts. `artifact: <slug>` (optional) names the published copy of the view; the Claude adapter writes it and builders read it (see `sync.md`). `issue: <url>` or `issue: none` (optional) records the answer to the issue question (see `issue.md`). `priority: <name>` and `difficulty: <level>` are set with the first draft, and the view shows both. Priority follows the Priority section of `issue.md`; `priority: none` records that the developer wants none. Difficulty is how hard the work is to build: `Small` (one contained change along an existing pattern), `Medium` (several files or some design choices) or `High` (cross-cutting, unfamiliar or risky). `part: 1 of 2` (optional) marks one part of a split blueprint (see `splitting.md`). Other keys are kept and ignored. Older plan-agent specs open too: `todo` reads as `draft` and `completed` as `done`, and `# Plan:` titles are accepted.

## Required sections

**`# Blueprint: <title>`.** A short line naming the outcome, not a ticket summary.

**`## Objective`.** Who benefits, or what behaves differently, once this ships, then `Done when:` and the one observable check that proves it. Name the actor specifically (a reader, a maintainer running the merge gate, the build-team coordinator), never "users". If only one implementation could satisfy it, it is a task, not an objective: rewrite it. The `Done when:` check names a behaviour (what someone sees, a command's result), not a file or test this plan creates.

**`## Steps`.** A numbered list. Each item is one logical line (it may wrap) with a result, then `Why:`, then `Verify:`:

```markdown
1. Every page follows one theme choice. Why: moves "toggling once and reloading renders dark". Verify: toggling in the running app flips `data-theme` on the root, and the choice survives a reload.
```

- **Result:** one sentence saying what is true when the step is finished. Name a method, file or command only when `what-to-keep.md` says it earns its place. Split a step when it delivers two independently checkable increments, not when it touches two files.
- **Why:** the acceptance criterion it moves, in that criterion's words, plus any reason a newcomer needs. A step that moves no criterion is speculative: cut it, or add the criterion it serves.
- **Verify:** a command and its expected result, or the behaviour that proves the increment. Name the bad input or failure that matters most, not only the case that works. "`grep` finds the text" only counts when the text is the deliverable.
- Number steps 1, 2, 3 across the whole plan; lane and phase headings group them and never restart the numbers.
- Mark progress with `[x]` after the number: `3. [x] Mount the provider…`.

**`## Acceptance Criteria`.** A checklist of results a user or caller observes, each true or false: "`npm test` exits 0 with the new suite included", never "tests are improved". Each criterion would fail if the objective did not hold. Criteria state results, not the route; record the chosen route in `## Decisions`. Collapse bookkeeping (versions, changelog, README rows) into one ship-gate criterion that names the repository's own commands. Tick with `- [x]`.

**`## Verification`.** The end-to-end walk that proves the objective as a user or caller would experience it, with at least one check someone else can re-run. Every step verifying is not enough if the objective was never exercised. Before the blueprint is `built`, run it once and note what you ran and saw in a `Ran:` line here (see `checks.md`).

## Optional sections

Include a section when it earns its place.

- **`## Parts`:** the other parts of a split blueprint, with links. Required with `part:`. See `splitting.md`.
- **`## Context`:** why now, constraints, known risks and their mitigations, and the issue link if there is one. Write for a reader who was not in the planning conversation. Omit for self-evident chores.
- **`## Decisions`:** settled choices, one bullet each, with the reason. A resumed session reads this instead of re-arguing. A gap the developer left to you starts with `Assumed:` (see `gap-check.md`).
- **`## Shared names`:** what one lane or step makes and another relies on: file paths, commands with their inputs and outputs, data fields, markers. See `lanes.md`. Leave it out when nothing is shared.
- **`## Files`:** only files a builder would not find or would get wrong, such as one whose name misleads. `- path (new|modified|deleted|generated) — note`. Lanes' `owns:` lists are checked against your intent here.
- **`## Developer Handoff`:** work only a person can do. See Developer handoff below.
- **`## Tests`:** the real tests that ship with the change, objective test first, each with its run command. Leave it out when the steps' `Verify:` lines already name them.
- **`## Previews`:** see `ui-previews.md`.
- **`## Follow-ups`** (also read as `Next Steps` or `Out of Scope`): worthwhile work that was not asked for. Label speculative ideas as a wish list.
- **`## Open Questions`:** questions only the developer can answer, each with the default the blueprint assumed.

Other `##` sections are shown as written.

## Developer handoff

```markdown
## Developer Handoff

### Before starting

- [ ] Create the mail account and add its key as `MAIL_API_KEY`. Why you: it needs your billing details. Blocks: step 3. Confirm: say "the mail key is set up".

### Before merging

- [ ] Open the sign-up page on a real phone. Why you: no phone can be reached from here. Blocks: the merge. Confirm: the keyboard does not cover the button.

### After merge

- [ ] Publish the release. Why you: only you may publish. Confirm: the new version shows on the releases page.
```

- The task comes first, in one sentence: what to do and where.
- **Why you:** why the agent cannot do it, or is not allowed to. If you cannot fill this in, it is a step, not a developer task.
- **Blocks:** the steps that cannot be built or finished without it. Required under Before starting, optional elsewhere.
- **Confirm:** what the developer should see or say, so both sides know it is done.
- **Before starting** holds accounts, keys, access, paid plans and installs. **Before merging** holds checks only a person can make. **After merge** holds release steps and the final sign-off. Leave out a checklist with no tasks.
- Name a key, never its value.

Developer tasks are counted apart from steps and criteria, so they never change the progress bar or hold back `built`. An open one holds back `done`.

## Acceptance checks that stay open

A criterion that works only on the installed version starts with `After release:`; the others are build checks. One the agent tried and could not finish gets an indented `Blocked:` line, and one the developer accepted at a merge gets an `Accepted:` line. `checks.md` has the rules and an example.

## Sizing

| Shape | Steps | Add |
| --- | --- | --- |
| Contained change | 1 to 3 | 2 or 3 criteria; skip Context |
| Feature or multi-file fix | 3 to 6 | Context, Decisions, Tests |
| Cross-cutting or hard to reverse | 6 to 10 | Decisions, a decision story in Context, phases or lanes |
| Long chain | over 10 | Offer a split (see `splitting.md`). If it stays whole, `### Phase:` headings, each ending at a state a fresh session can pick up |
| Independent parts | 4+ | `### Lane:` headings, at most 4 besides `lead` and about 6 steps in each (see `lanes.md`) |

Different objectives are different blueprints. Phases are for one objective that is simply long.

## Phases

`### Phase: <name>` inside `## Steps` groups a run of steps into a checkpoint. Each phase needs at least one step. Inside a lane, a phase is that lane's checkpoint.

## Writing

Write for someone who was not in the planning session. Use plain language, expand jargon and acronyms on first use, and keep real names (paths, commands, flags) exact. Use lists rather than prose, with one idea per item. Never state an assumption as a fact: say "assumes X; confirm before step 3" and make the confirmation part of the plan. Write no HTML in the spec except inside a preview's html block.

## The check

`scripts/blueprint.py check` and the HTML view run the same rules. Without Python, confirm each by hand.

Errors, all of which block handoff:

- An invalid `status` (a missing one means `draft`; an empty one is invalid), an invalid `type` (it is optional), or a missing title line.
- No `## Objective`, or no `Done when:` in it.
- No numbered steps, or a step without `Why:` or `Verify:`.
- No acceptance-criteria checklist items, or an empty `## Verification`.
- A phase with no steps.
- Lane problems: see `lanes.md`, including a `lead` lane that does not run after every other lane.
- A preview without exactly one html block containing a full document.
- A developer task outside the three checklists, or without `Why you:`, `Confirm:` or (under Before starting) `Blocks:`.
- `status: built` while a step or build check is unticked, or `status: done` while any acceptance criterion is, also one that starts with `After release:`.

Warnings, worth fixing:

- Step numbers that skip or restart.
- For a record created on or after 2026-12-25: `approved` or `in-progress` with no `issue:` key, or `built` or `done` with no `Ran:` line.
- Everything the next status needs is ticked but the status is behind: set `built` or `done`.
- `status: done` with unticked steps or open developer tasks, or `status: draft` with ticked steps.
- A Developer Handoff section with no tasks.
- A draft with more than 10 steps and no lanes, more than 4 lanes besides `lead`, or a lane with more than 6 steps. See `splitting.md`.
- A new draft over 2,000 words, or with a step over 60. See `what-to-keep.md`.
- A `part:` that is not like `1 of 2`, or that has no `## Parts` section.
- Lanes that each wait for the one before, so nothing runs in parallel.
- A preview that seems to name an outside address or navigate (a best-effort check of common patterns).

## From a brief

Implementation-brief offers a blueprint when a draft is over 200 lines, has more than 5 scope items, or more than 6 build checks, and the developer accepts. Treat that brief as the answer to "ask once":

- Its goal becomes the objective.
- Every scope item and acceptance criterion carries over word for word. Add steps and criteria if the plan needs them; never remove or reword one away.
- Its Verification goes to `## Verification`, word for word. Add to it if the plan needs more. If the brief has none, its last start-to-finish check becomes the walk.
- Its developer tasks go to `## Developer Handoff`, on the same checklists, word for word. Add `Why you:`, `Blocks:` and `Confirm:` after each.
- Its constraints and delivery go into Context. Ask only what the brief leaves open.
