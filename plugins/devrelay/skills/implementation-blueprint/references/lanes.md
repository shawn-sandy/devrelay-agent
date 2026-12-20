# Lanes

A lane is a run of steps that one worker owns end to end, so independent parts can be built in parallel and merged back in order. Build Team runs one part per lane. A blueprint with no lane headings is one chain, built in sequence.

## Chain or lanes

- **A chain:** step seven depends on a choice made in step two. Parallel workers gain nothing, so use phases if it is long.
- **Lanes:** groups of steps that touch disjoint files and can each be verified on their own. Use 2 to 5 lanes.
- **Both:** lanes on the outside, phases inside a lane as that worker's checkpoints.

Never force lanes on a chain: if every lane would wait for the one before it, nothing runs in parallel, so plan a chain (the check warns about this). When in doubt, plan a chain.

## Syntax

```markdown
### Lane: parser (owns: src/parse/**, tests/parse.test.ts)

1. … Why: … Verify: …

### Lane: docs (owns: docs/parsing.md; after: parser)

2. … Why: … Verify: …

### Lane: lead (after: parser, docs)

3. Update CHANGELOG.md and the version. Why: … Verify: the repository's merge gate passes.
```

- The name is kebab-case.
- `owns:` lists the paths or globs the lane may change. `*` matches within one folder and `**` matches across folders.
- `after:` lists the lanes that must merge first.
- Separate the two clauses with `;` and the items in each with `,`.

## Rules

1. **Disjoint ownership.** No path or glob appears in two lanes, and no glob nests inside another lane's (`scripts/**` beside `scripts/lib/**` overlaps). The check is deliberately cautious: two globs with the same fixed folder, such as `src/*.ts` and `src/*.tsx`, count as overlapping. Give the files to one lane or name them exactly.
2. **Every step sits in a lane** once any lane heading exists.
3. **Steps touching the same file stay in one lane.**
4. **Shared files belong to `lead`.** CHANGELOG, README, version and manifest files, and generated indexes go in a final `lead` lane. It owns nothing else, may omit `owns:`, lists every lane in `after:`, and runs last in the coordinating session, never as a parallel worker. No lane may run after `lead`.
5. **A lane is a deliverable.** Its last `Verify:` holds on that lane's branch before anything else merges. "Passes once the other lane lands" is an `after:` edge, not a separate lane.
6. **Real dependencies are declared.** An undeclared dependency shows up as a merge conflict or a lane that fails on its own. `after:` must name existing lanes and must not form a cycle.

## Handing off to Build Team

Build Team takes an approved blueprint as its spec: lane = part, `owns:` = the part's files, `after:` = merge order, and the lane's steps and verifies are the part's checks. If Build Team's readiness pass finds a question the blueprint did not answer, the answer goes back into the blueprint as an approved change, so the record stays true.
