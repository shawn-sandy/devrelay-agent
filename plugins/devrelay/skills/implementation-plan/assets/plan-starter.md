---
status: todo
type: feature
created: YYYY-MM-DD
repo: <repository name>
path: docs/plans/<verb-target>.html
glance: <2–3 plain sentences on one line: why this matters now and how we'll know it worked>
---

# Plan: <title: what changes, stated as an outcome>

## Objective

<Who benefits or what behaves differently once this ships.> Done when: <one observable check, naming the command, page or caller in full>.

## Context

<Why this is needed now, constraints, risks with mitigations, issue link. Omit for self-evident chores.>

## Decisions

- <A settled choice> — <why it was chosen>.

## Files

- <path> (new) — <what happens in this file>
- <path> (modified) — <what changes>

## Steps

1. <The increment this step delivers, naming the file or command> Why: <the acceptance criterion it moves, and why> Verify: <a command and its expected result, or the observable behaviour>.
2. <Action> Why: <reason> Verify: <how to confirm>.

## Tests

Tier 1 — This plan changes application code
- Objective: <what it proves>. File: <test path>; Type: smoke; Asserts: <the Done-when check>; Run: <test command>
- Unit: <what it covers>. File: <test path>; Targets: <function or module>; Key cases: <cases>

## Acceptance Criteria

- [ ] <A falsifiable result a user or caller can observe>
- [ ] <Another; flip to [x] only once verified>

## Verification

<The end-to-end check, walked as a user or caller would, with at least one command or end state someone else can re-run.>

## Unresolved Questions

<Open questions that need the person's input. Omit if none.>
