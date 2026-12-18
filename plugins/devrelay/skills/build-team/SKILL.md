---
name: build-team
description: Split a large, prototyped UI build (a full dashboard, home page or multi-panel feature) into parts built from one shared spec, in parallel or one at a time, following the repo's own conventions. Use for "build out this whole dashboard", "send this to the build team" or "build this in parallel". Not for single components or small fixes; use build-task for those.
---

# Build Team

Split a large build that already has a prototype into parts, build them in parallel or one at a time, and turn them into production code in the target repository. The prototype decides **what** gets built; the repository's own conventions decide **how** it is written. Work with any coding agent or human developer; do not assume a particular model, host, IDE, or tool.

## When to use

Use this for builds too big to do well in one pass: a full dashboard, a home page, a feature with several independent parts. A single component or a small fix is cheaper as an ordinary request; if taking stock shows the job is that small, say so and suggest Build Task instead.

## Goal and why

A multi-part UI (a dashboard, a settings page, a multi-panel screen) is cheapest and most consistent to build when every part shares one written spec and reads nothing else it does not need. Without a spec, parallel builders guess differently and each re-reads the codebase; without repo conventions, the result looks like the prototype but not like the project.

## Done when

- Every region of the prototype exists in the repository as code that follows the recorded conventions, and nothing the prototype does not show was added.
- Every quality requirement in the spec is met.
- Every check named in the spec passes against its stated pass condition.
- The developer approved the strategy, the open decisions, and the spec, with no open questions left, before any code was written.
- No personal or sensitive details the spec rules out reach the page.
- Nothing was committed, pushed, merged, or deployed without the developer's separate say-so.

## How to work

Use your judgment about everything below except the order of the approval points and the spec coming before any part is built.

**Take stock.** Read the prototype once. Note its parts (regions such as header, tiles, cards, charts, tables), the data each part reads and every derived figure with its definition, the controls and which parts they drive, the states to render, and any backend work the page needs.

Find the repository's conventions in the same pass: agent instruction files (for example AGENTS.md or CLAUDE.md), contributing and design documents, lint and format configuration, the component library and design tokens, the styling approach, type strictness, and test and story patterns. Record where each convention came from.

Then ask what a senior frontend engineer would cover that the prototype does not show: accessibility, responsive layouts, loading, empty and error states, performance. These become quality requirements on the parts already in the prototype. Go deeper, not bigger: the prototype is the scope limit, so add no new parts, features, or deliverables.

Use the repository's real data shapes and fixtures where they exist, not invented figures, and note the real commands for building, type checking, linting, testing, and stories.

Walk every part through the readiness checklist in `references/readiness.md`: data source and definitions, states, roles, privacy, layout, controls, shared files, what done means, and what is out of scope. Anything the prototype, its plan, or the repository does not answer becomes a question. Ask before building, as a developer clears up a ticket before picking it up.

Stay inside the task. Ask only about what this build needs. Anything the page depends on that the task does not include (for example login, roles, or a new backend service) becomes a follow-up: the build uses what already exists or a clearly marked placeholder, and does not build it.

**Ask once, before building.** Put one combined question to the developer covering:

- **Strategy.** Recommend parallel workers or building one part at a time, with a one-line reason. Parallel work pays off when there are several parts that share little beyond the spec and the host can run isolated workers; a small or tightly linked page is usually cheaper built in sequence. If the host cannot run parallel work, say so and plan to build in sequence.
- **Open decisions** the prototype or its plan leaves unresolved, with the prototype's recommendation as the default.
- **Missing conventions.** If you found no conventions, or the ones you found leave gaps that affect the code (styling approach, component source, type strictness, test style), ask rather than guess.
- **Readiness questions** from the checklist that the prototype, its plan, or the repository did not answer.

**Draft the spec and get it approved.** Draft a short spec file that maps each slot to its file, props, required states, quality requirements, prototype excerpt path, and the components and conventions it must use. It also records:

- **Data.** The data types and the signature of every data call, and the definition of every derived figure, so a figure means one thing everywhere. Parts build against fixtures that match these types; real queries or backend changes are their own part.
- **Privacy.** Which personal or sensitive details must never reach the page, with a check that proves they do not.
- **Shared files.** Who owns each shared file (global styles, routes, navigation, package dependencies, configuration). Other parts request changes there instead of editing them.
- **Checks.** Each check, its pass condition, and whether it runs per part or on the whole page, for example: build, type checks, linters, and tests green with the repository's real commands (per part and whole page); an accessibility scan with no serious issues (whole page); each part matching its prototype excerpt in layout and content (per part).
- **Open questions.** Anything still unanswered. The spec cannot be approved while this list has entries.
- **Follow-ups.** Work the page depends on that is outside this task, each with what the build used in its place.

Present it for approval before writing any code. After approval the spec is frozen, and changes go back through the developer.

**Write the shared code.** After approval, one worker writes everything the parts share: the data and props types, one tested function per derived figure, and the page shell with a named slot for each part. Save each part's own section of the prototype at the excerpt path the spec records. See `references/handoff.md` for the handoff note and the token rules.

**Build the parts.** Give each part only the spec, its own excerpt, and the components it names. In parallel, each worker writes only its own files on an isolated branch or workspace where the host supports one. In sequence, build the parts one at a time from the same spec.

If a worker hits a gap the spec does not answer, it pauses that part and sends the question to the coordinator instead of guessing; other parts keep going. The coordinator batches these questions for the developer, records each answer in the spec as an approved change, and resumes the paused parts. Frequent mid-build questions mean the readiness pass missed something; note it in the report.

**Stitch and check once.** Wire each part into its slot, remove anything it replaces, swap fixtures for the real data calls, then run every check named in the spec, per part and whole page, against its pass condition. Send specific failures back to the part that owns them, up to two retries per part; report anything still failing rather than looping.

## Budget

Tell workers the real time and token budget, and whether to finish quickly or use what is available. Do not set a budget smaller than the work.

## Report

Summarize what was built, the strategy used, the conventions followed and their sources, check results, the follow-ups from the spec, anything still failing or unverified, and the decision the developer needs to make next (for example, whether to commit or open a pull request).
