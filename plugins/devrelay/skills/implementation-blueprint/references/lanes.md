# Lanes

A lane is a run of steps that one worker owns end to end, so independent parts can be built in parallel and merged back in order. Build Team runs one part per lane. A blueprint with no lane headings is one chain, built in sequence.

## Chain or lanes

- **A chain:** step seven depends on a choice made in step two. Parallel workers gain nothing, so use phases if it is long.
- **Lanes:** groups of steps that touch disjoint files and can each be verified on their own. Use 2 to 4 lanes, plus `lead`. Keep related steps in one lane; `splitting.md` covers a lane or a blueprint that is too long.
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

1. **Disjoint ownership.** No file may be claimed by two lanes. The check flags any two entries that could match the same path: the same path twice, nested globs (`scripts/**` beside `scripts/lib/**`), crossing globs (`src/*/foo.ts` beside `src/bar/*`), and a plain folder beside anything under it (`docs` beside `docs/guide.md`; an entry whose last part has no file extension, such as `docs` or `.github`, counts as a folder). When in doubt it reports an overlap, so give the files to one lane or name them exactly.
2. **Every step sits in a lane** once any lane heading exists.
3. **Steps touching the same file stay in one lane.**
4. **Shared files belong to `lead`.** CHANGELOG, README, version and manifest files, and generated indexes go in a final `lead` lane. It owns nothing else, may omit `owns:`, must list every lane in `after:` (the check fails otherwise), and runs last in the coordinating session, never as a parallel worker. No lane may run after `lead`.
5. **A lane is a deliverable.** Its last `Verify:` holds on that lane's branch before anything else merges. "Passes once the other lane lands" is an `after:` edge, not a separate lane.
6. **Real dependencies are declared.** An undeclared dependency shows up as a merge conflict or a lane that fails on its own. `after:` must name existing lanes and must not form a cycle.

## Shared names

Builders working apart cannot ask each other, so anything two lanes must agree on is settled in the plan, once, under `## Shared names`:

```markdown
## Shared names

- `src/parse/index.ts` exports `parse(text)`, which returns `{ nodes, errors }`. Made by: parser. Used by: docs, cli.
- `parsed.json`: `{ version, nodes }`. Made by: cli. Used by: docs.
```

- List names and shapes only: file paths, commands with their inputs and outputs, data fields, markers. How each is made stays with its builder.
- To find them, read each lane as its builder, with the other lanes' work missing, and list what you would have to guess. The same goes for a later step that a fresh session picks up.
- Settle a name that nobody has chosen yet. It is an `Assumed:` decision, and a builder who finds a better one changes it here, not only in the code.
- A format that already has its own section is linked, not repeated, but fill its gaps.

## Handing off to Build Team

Give Build Team the approved blueprint, with its prototype if it has one: lane = part, `owns:` = the part's files, `after:` = merge order, and the lane's steps and verifies are the part's checks. If its readiness pass finds a question the blueprint did not answer, the answer goes back into the blueprint as an approved change, so the record stays true.

Back-end lanes (a parser, a migration, tooling) work the same way and are checked by the repository's own tests. Without Build Team, run each lane as its own task, in `after:` order, with any agent or person, ticking each step as `references/sync.md` says ("Prove a step before ticking it").
