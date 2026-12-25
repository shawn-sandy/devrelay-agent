# Splitting a long blueprint

Load this when the check warns about a draft's size, or when you start a later part of a split blueprint.

## The limits

| Blueprint | Limit |
| --- | --- |
| No lanes | 10 steps |
| With lanes | 4 lanes, not counting `lead` |
| Any one lane | 6 steps |

They are warnings, and only a draft gets them. They live as `MAX_STEPS`, `MAX_LANES` and `MAX_LANE_STEPS` in `scripts/blueprint.py` and `assets/blueprint.html`. Measure after the gap check, because its answers can add steps. Never get under a limit by merging steps: a step still delivers one thing that can be checked on its own.

## A long lane: regroup it first

A lane holds related work, so judge it by what its steps are about, not by the number.

- A step that belongs with another lane's work moves there, with its files.
- Two kinds of work become two lanes, each with its own files.
- Steps that all belong together stay together. Leave the lane whole and say why in one line under `## Decisions`. A long lane alone is not a reason to offer a split.

## Offer the split

When the blueprint is over the step or lane limit, make one offer before asking for approval. Say why in one line, then where you would cut and what each part delivers: "This has 16 steps, limit 10. I'd split it after step 7: part one imports the data, part two adds the reports. Split it?"

- **Yes:** split it as below.
- **No:** keep it whole, say nothing more about size, and go on to approval.
- **No one to ask:** keep it whole and say in the report that it is over the limit.

## Where to cut

- Cut where the work reaches a finished state someone can check, never just at step 10. Each part leaves the project working if the next one is never built.
- Cut between lanes, never through one. Never break up a lane to reach a number.
- Two parts are usual. Use more when a part would still be over a limit.
- If there is no such place to cut, say so and keep the blueprint whole.

## Write the parts

Write every part in full now, so the developer sees and approves the whole plan at once. Keep a copy of the unsplit draft in the scratch folder until the last check below.

1. Each part is a complete blueprint with its own objective, `Done when:`, steps, criteria and verification. Its file is `YYYY-MM-DD-<slug>-part-1-blueprint.md`, and so on. Rename the draft's own file to part 1, so no unsplit draft is left among the records.
2. Every step, criterion and developer task goes to exactly one part, word for word. Only step numbers change: restart them at 1 in each part, and correct every mention of a step number. A mention of a step in another part names that part.
3. A criterion goes to the part whose steps prove it. One that needs several parts goes to the last of them, and so do checks on the whole result.
4. Copy the context and decisions a part needs. Add a criterion, a verification or a `lead` step where a part could not stand alone without it.
5. Remove from a lane's `after:` any lane that is now in an earlier part. The whole part waits for that one.
6. Put `part: N of M` in each front matter, with that part's own number and the real total: `part: 1 of 2` in the first, `part: 2 of 2` in the second. After each objective, add this section, with "this part" on the part you are writing and links on the others. This is the one in part 1:

```markdown
## Parts

- **Part 1:** Import the data (this part).
- **Part 2:** [Add the reports](<address of its page>), in `docs/devrelay/2026-12-23-reports-part-2-blueprint.md`. Waits for part 1.
```

Link a part's published page when it has one, because a path does not open from a page; otherwise give the path alone. Each part has its own page: the first keeps the draft's page. Publish the others, then add the links to every part and update every page.

Then compare the parts with the unsplit draft: nothing lost, repeated or reworded. Run the check on each part, and ask for approval of all the parts in one question. Each approved part is its own record.

## Build the parts

Each part has its own branch, pull request and issue, and its own status. Finishing one part changes nothing in another.

Before building a later part:

1. Check that the parts it waits for are `built` or `done`, and merged. If not, say so and stop. One exception: a merged part whose open build checks were accepted at the merge. Name every check still open in those parts, also the `After release:` ones, and go on only if this part does not depend on them.
2. Compare it with what they delivered: names, files, and anything learned while building. If only details moved, correct them and say what changed. If the scope, the approach or a criterion has to change, ask for approval again.
