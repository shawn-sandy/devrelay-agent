---
name: build-task
description: Build one small, one-off development task in a single pass from a short approved spec, following the repo's own conventions, and save a markdown record of it. Use for "build-task", "build out this task", "can you build", "whip up" or "throw together" a quick fix or component, including rambling spoken requests. Not for multi-part builds; use build-team.
---

# Build Task

Build one small task (a component, a fix, a small feature) in a single pass and turn it into production code in the target repository. The request decides **what** gets built; the repository's own conventions decide **how** it is written. Work with any coding agent or human developer; do not assume a particular model, host, IDE, or tool.

## When to use

Use this for one-off work that one agent can do well in one pass. If taking stock shows the job has several independent parts, needs a prototype split into regions, or would benefit from parallel workers, hand it to Build Team rather than stopping at a suggestion:

- Say so in one line, for example: "This has three independent parts, so Build Team is taking it from here."
- Carry on with the Build Team skill, passing along the request as heard and everything taking stock found (files read, conventions and where each came from, real commands, baseline check results), so it does not start over.
- Build Team still asks its question round and gets its spec approved before any code, as it always does.

A job handed over from Build Team is never handed back: if it looks borderline, build it here.

## Goal and why

Small tasks go wrong in the same ways big ones do, just faster: the agent guesses at conventions, asks questions halfway through, or quietly builds more than was asked. A few lines of agreed spec and one up-front question round prevent all three without the overhead of a full plan.

## Done when

- The task is built in the repository as code that follows the recorded conventions, and nothing outside the spec was added.
- Every check in the spec passes.
- The developer approved the spec, with no open questions left, before any code was written.
- A markdown record of the task was saved (see Record).
- Nothing was committed, pushed, merged, or deployed without the developer's separate say-so.

## How to work

Use your judgment about everything below except that questions and approval come before any code.

**Hear the request.** Requests are often spoken or typed in natural language, with filler, restarts, and mid-sentence corrections. Pull out the actual task: drop the filler, and when the developer corrects themselves, the last version wins. Do not ask them to rephrase; work from what they meant.

**Take stock.** Read the code the task touches. Find the repository's conventions in the same pass: agent instruction files (for example AGENTS.md or CLAUDE.md), contributing documents, lint and format configuration, the component library and design tokens, type strictness, and test patterns. Note the real commands for building, type checking, linting, and testing, and run them once before building to see where the repository already stands. A check that already fails is recorded as the baseline, so the spec promises only "no new failures" for it, never a pass the repository cannot reach.

Ask what a senior engineer would cover that the request does not say, such as accessibility, loading, empty and error states, or edge cases, and treat these as quality requirements on the task itself. Go deeper, not bigger: add no new features or deliverables.

If the task makes or changes UI and the WCAG Guide skill is installed (`../wcag-guide/SKILL.md`, or in the host's list of skills), use its Build mode: put the criteria that matter in the spec's checks, and its two results in the report. If it is not installed, build as usual: no error, no question and no suggestion to install it; the final report says in one line that the WCAG checks were not run. Work with no UI never loads it.

Stay inside the task. Anything it depends on that the task does not include (for example login, roles, or a new backend service) becomes a follow-up: the build uses what already exists or a clearly marked placeholder, and does not build it.

**Ask once, before building.** If anything affects scope or the code (an unclear requirement, missing conventions, a decision the request leaves open), ask it all in one short round, with your recommended default for each. If nothing is unclear, skip straight to the spec. Do not ask mid-build; if a real gap appears later, stop and ask rather than guess.

**Show the spec and get it approved.** Write a short spec in the conversation, a few lines, not a document. It must read well out loud as well as on screen:

- **Heard:** the task in one plain line, as you understood it, so the developer can catch a mishearing before anything is built.
- **Task:** what will be built, in one or two sentences.
- **Files:** the files to add or change.
- **Conventions:** the ones this task must follow, and where each came from.
- **Checks:** the real commands and the observable behavior that must pass, with any baseline failures noted.
- **Follow-ups:** out-of-scope needs and what the build used in their place.

Ask "Approve this spec, or request changes?" and wait. Treat any clear yes, including a short spoken "yeah" or "go ahead", as approval. After approval the spec is fixed; changes go back through the developer.

**Build and check once.** Build within the spec, then run its checks. Fix specific failures up to two times; report anything still failing rather than looping.

## Building from a blueprint

If the spec is a step of an approved implementation blueprint, follow "Prove a step before ticking it" in the blueprint skill's `references/sync.md`: run the step's `Verify:` yourself, tick it in the feature's own commit when everything passes, and make what only the developer can check a developer task. Then keep the view in step as the same file says: set `status: in-progress` and `branch: <branch>` when you start, `built` when every step and build check is ticked and `done` when nothing is open, re-render, and update the artifact named by `artifact:` in the front matter, or regenerate the HTML file where there is no artifact tool. With no `artifact:` key and no rendered HTML, update nothing. When the task's pull request merges or the blueprint is set to `built` or `done`, run the closing step in `sync.md` ("When the work is finished"). If the blueprint's front matter has `issue: <url>`, also follow "While building" in the blueprint skill's `references/issue.md`: the in-progress label, and the issue line in every pull request.

## Building from a brief

If the task comes from an approved implementation brief, tick each acceptance criterion (`- [x]`) in the brief only after its check passes, in the feature's own commit, and set its `updated:` to today's date. Leave the rest open and say why in the report. Set `status: in-progress` when you start, `built` when every build check is ticked and `done` when the `After release:` checks and developer tasks are ticked too. If the brief's front matter has `issue: <url>`, also follow "While building" in the blueprint skill's `references/issue.md`: the in-progress label, and the issue line in every pull request.

## Before a pull request and before a merge

When the task builds a brief or blueprint, run every open build check before its pull request opens, and give one you cannot finish a `Blocked:` line. Before a merge, show the developer everything still open and merge only on a yes given after that. Follow `../implementation-blueprint/references/checks.md`.

## After the pull request opens

If the pull request builds a brief or blueprint, ask once, "Review this pull request against its spec?", and follow `../implementation-blueprint/references/spec-review.md`. A no is final, and with no one to ask, skip it and say so.

## Developer tasks

A brief or blueprint can have a Developer handoff: work only the developer can do. Before building, ask for its open Before starting tasks. If one is not ready, build what it does not block, stop at the rest, and say what is waiting. Tick a task only when the developer confirms it. Add one you find while building to the right checklist and tell the developer at once; it needs no new approval unless it changes the scope. Open tasks do not hold back `built`, only `done`. List them in the report.

## Record

After the build, save one markdown record of the task. Use the same location rule as Implementation Brief, so all DevRelay records end up in one place:

1. If the host has a plans folder configured for this project (for example `plansDirectory` in Claude Code's project settings), save there.
2. Otherwise save in `docs/devrelay/` at the repository root, creating it if needed.
3. If the host cannot write files, show the record in the conversation and say where it belongs.

Name the file `YYYY-MM-DD-<task-slug>-task.md`; never overwrite an existing record. Include the approved spec, what was built, the check results, and the follow-ups. Saving the record does not commit it. Skip the record only if the developer says not to keep one.

## Report

Summarize what was built, the conventions followed, check results, the follow-ups, where the record was saved, anything still failing or unverified, and the decision the developer needs to make next (for example, whether to commit or open a pull request).
