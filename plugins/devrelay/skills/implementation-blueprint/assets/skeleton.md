---
status: draft
type: feature
priority: Medium
difficulty: Medium
created: YYYY-MM-DD
updated: YYYY-MM-DD
repo: owner/name
---

# Blueprint: <the outcome, as a short rallying line>

## Objective

<Who benefits, or what behaves differently, once this ships.> Done when: <the one observable check that proves it, named in full>.

## Context

<Why now, the constraints that shaped the approach, and known risks with their mitigations. Omit for a self-evident chore.>

## Decisions

- <A settled choice> because <its reason>.

## Shared names

<!-- What one lane or step makes and another relies on: names and shapes, never how. Delete this section when nothing is shared. -->

- <file, command, data field or marker>. Made by: <lane>. Used by: <lanes>.

## Files

<!-- Only files a builder would not find or would get wrong, such as one whose name misleads. Otherwise delete this section. -->

- path/to/file (new) — <what happens here>
- path/to/other (modified) — <what changes>

## Developer Handoff

<!-- Work only a person can do. Delete a checklist with no tasks, and the whole section when there are none. -->

### Before starting

- [ ] <An account, key, access or install the build needs.> Why you: <why the agent cannot do it>. Blocks: <step numbers>. Confirm: <what you will see or say when it is done>.

### Before merging

- [ ] <A check only a person can make.> Why you: <reason>. Confirm: <what it should look like>.

### After merge

- [ ] <A release step or the final sign-off.> Why you: <reason>. Confirm: <what shows it is done>.

## Steps

<!-- For one chain of work, delete the lane headings. For independent parts, keep one lane per part. -->

### Lane: part-a (owns: path/one/**, path/two.ts)

1. <What is true when this step is finished; a method only if it was chosen or matters.> Why: <the acceptance criterion it moves, plus the reason>. Verify: <a command and its expected result, or the behaviour that proves it>.
2. <Result.> Why: <reason>. Verify: <check; the lane's last Verify proves the lane on its own>.

### Lane: part-b (owns: path/three/**; after: part-a)

3. <Result.> Why: <reason>. Verify: <check>.

### Lane: lead (after: part-a, part-b)

4. <Shared files: CHANGELOG, README, version, generated indexes.> Why: <reason>. Verify: <the repository's merge gate passes>.

## Acceptance Criteria

- [ ] <A result a user or caller observes, which fails if the objective does not hold.>
- [ ] <Ship gates pass: the repository's own build, test and lint commands exit 0.>

## Verification

<Walk the whole change end to end as a user or caller would, naming at least one check someone else can re-run.>

## Follow-ups

- <Worthwhile work that was not asked for.>

## Open Questions

- <Anything only the developer can answer, with the default the blueprint assumed.>
