---
name: build-team
description: Build a large, multi-part feature (front end or back end) in parts from one shared spec, in parallel or in sequence, from a prototype, an approved blueprint, a design or a web page, following the repo's conventions. Use for "build out this whole dashboard", "send this to the build team", "build this blueprint" or "build this in parallel". Not for small fixes; use build-task.
---

# Build Team

Split a large build into parts, build them in parallel or one at a time, and turn them into production code in the target repository. The source decides **what** gets built; the repository's own conventions decide **how**. Work with any coding agent or human developer; assume no particular model, host, IDE, or tool.

## When to use

Use this for builds too big for one pass: a full dashboard, a home page, a feature with several independent parts, a multi-part back-end change. If taking stock shows the job is a single component or a small fix, hand it to Build Task rather than stopping at a suggestion:

- Say so in one line, for example: "This is one small fix, so Build Task is taking it from here."
- Carry on with the Build Task skill, passing along the request and everything taking stock found (the source and what it asks for, conventions and where each came from, real commands, baseline check results), so it does not start over.
- Build Task still asks its questions and gets its spec approved before any code, as it always does.

A job handed over from Build Task is never handed back: if it looks borderline, build it here.

## Goal and why

A multi-part build is cheapest and most consistent when every part shares one written spec and reads nothing else. Without a spec, parallel builders guess differently and each re-reads the codebase; without repo conventions, the result looks like the source but not like the project.

## Done when

- Every part the source defines exists in the repository as code that follows the recorded conventions, and nothing the source does not ask for was added.
- Every quality requirement in the spec is met.
- Every check named in the spec passes against its stated pass condition.
- When the source is a blueprint, every built step is either ticked with its checks passed, or unticked with a `Blocked:` line saying what stopped its check ("Prove a step before ticking it" in the blueprint skill's `sync.md`).
- The developer approved the strategy, the open decisions, and the spec, with no open questions left, before any code was written.
- No personal or sensitive details the spec rules out reach the output.
- Nothing was committed, pushed, merged, or deployed without the developer's separate say-so.

## How to work

Use your judgment about everything below except the order of the approval points and the spec coming before any part is built.

**Name the source.** Decide which kind of source you were given and read its reference before anything else: `references/sources/prototype.md`, `references/sources/blueprint.md`, `references/sources/design.md`, or `references/sources/web-page.md`. Each says how to read that source, what becomes a part, what excerpt each part gets, and which checks it adds. If unclear, or there is more than one, ask in the question round below.

**Take stock.** Read the source once, as its reference describes. Find the repository's conventions in the same pass: agent instruction files (for example AGENTS.md or CLAUDE.md), contributing and design documents, lint and format configuration, the component library and design tokens, the styling approach, type strictness, and test and story patterns. Record where each convention came from.

Then ask what a senior engineer for this kind of work would cover that the source does not show: for UI, accessibility, responsive layouts, loading, empty and error states, and performance; for back-end work, errors, limits, data integrity and migrations. These become quality requirements on the parts already in the source. Go deeper, not bigger: the source is the scope limit, so add no new parts, features, or deliverables.

If any part makes or changes UI and the WCAG Guide skill is installed (`../wcag-guide/SKILL.md`, or in the host's list of skills), use its Build mode: put the criteria that matter into the spec for each UI part, name the topic files that part's worker reads, check the stitched result, and put its two results in the report. If it is not installed, build as usual: no error, no question and no suggestion to install it; the final report says in one line that the WCAG checks were not run. Work with no UI never loads it.

Use the repository's real data shapes and fixtures, not invented figures, and note its real commands for building, type checking, linting, testing, and stories.

Walk every part through the readiness checklist in `references/readiness.md`. Anything the source, its plan, or the repository does not answer becomes a question. Ask before building, as a developer clears up a ticket before picking it up.

Stay inside the task and ask only about what this build needs. Anything it depends on that the task does not include (for example login, roles, or a new backend service) becomes a follow-up: the build uses what exists or a clearly marked placeholder.

**Ask once, before building.** Put one combined question to the developer covering:

- **Strategy.** Recommend parallel workers or building one part at a time, with a one-line reason. Parallel work pays off when there are several parts that share little beyond the spec and the host can run isolated workers; a small or tightly linked build is usually cheaper in sequence. If the host cannot run parallel work, say so and plan to build in sequence.
- **Open decisions** the source leaves unresolved, with the source's own recommendation as the default.
- **Missing conventions.** If none were found, or gaps affect the code (styling, component source, type strictness, test style), ask rather than guess.
- **Developer tasks.** The open Before starting tasks of a brief or blueprint (its Developer handoff). If one is not ready, build the parts it does not block, stop at the rest, and say what is waiting.
- **Readiness questions** from the checklist that the source or the repository did not answer, and any question the source's reference requires (such as rights to a web page).

**Draft the spec and get it approved.** Draft a short spec file that maps each part to its files, its interface (props, function signatures or endpoints), required states, quality requirements, reference excerpt path, and the components and conventions it must use. It also records:

- **Data.** The data types, the signature of every data call, and the definition of every derived figure, so a figure means one thing everywhere. Parts build against matching fixtures; real queries or backend changes are their own part.
- **Privacy.** Which personal or sensitive details must never reach the output, with a check that proves they do not.
- **Shared files.** Who owns each shared file (global styles, routes, navigation, package dependencies, configuration, schemas). Other parts request changes there instead of editing them.
- **Checks.** Each check, its pass condition, and whether it runs per part or on the whole build: build, type checks, linters, and tests green with the repository's real commands, plus the checks the source's reference adds. Back-end parts are proven by the repository's own tests and commands, never by visual checks.
- **Open questions.** Anything still unanswered. The spec cannot be approved while this list has entries.
- **Follow-ups.** Work the build depends on that is outside this task, each with what the build used in its place.

Present it for approval before writing any code. After approval the spec is frozen, and changes go back through the developer.

**Write the shared code.** After approval, one worker writes everything the parts share: the data and interface types, one tested function per derived figure, and the shell (a page with a named slot per part, or the modules and wiring the parts plug into). Save each part's reference excerpt at the path the spec records. See `references/handoff.md` for the handoff note and the token rules.

**Build the parts.** Give each part only the spec, its own excerpt, and the components it names. In parallel, each worker writes only its own files on an isolated branch if supported; only the coordinator ticks a blueprint. In sequence, build the parts one at a time from the same spec.

If a worker hits a gap the spec does not answer, it pauses that part and sends the question to the coordinator instead of guessing; other parts keep going. The coordinator batches the questions for the developer, records each answer in the spec as an approved change, and resumes the paused parts. Frequent mid-build questions mean the readiness pass missed something; note it in the report.

**Stitch and check once.** Wire each part into place, remove anything it replaces, swap fixtures for the real data calls, then run every check named in the spec, per part and whole build, against its pass condition. Send specific failures back to the part that owns them, up to two retries per part; report anything still failing rather than looping.

**Run the open checks.** For a brief or blueprint, the coordinator runs every open build check before the pull request opens, and gives one it cannot finish a `Blocked:` line. Before a merge, it shows the developer everything still open and merges only on a yes given after that. Follow `../implementation-blueprint/references/checks.md`.

**Offer a spec review.** When a pull request that builds a brief or blueprint opens, the coordinator does this, not a worker: ask once, "Review this pull request against its spec?", and follow `../implementation-blueprint/references/spec-review.md`. A no is final, and with no one to ask, skip it and say so.

## Budget

Tell workers the real time and token budget, and whether to finish quickly or use what is available. Do not set a budget smaller than the work.

## Report

Summarize what was built, the source and strategy, the conventions followed and their sources, check results, follow-ups, anything still failing or unverified, the open checks with their reasons, the developer tasks waiting for the developer to confirm, and the developer's next decision (for example, whether to commit or open a pull request).
