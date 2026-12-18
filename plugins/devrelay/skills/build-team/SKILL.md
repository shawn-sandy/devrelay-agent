---
name: build-team
description: Split a large, prototyped UI build (a full dashboard, home page or multi-panel feature) across a team of parallel workers from one shared contract, following the repo's own conventions. Use for "build out this whole dashboard", "send this to the build team" or "build this in parallel". Not for single components or small fixes.
---

# Build Team

Split a large build that already has a prototype across a team of workers, and turn it into production code in the target repository. The prototype decides **what** gets built; the repository's own conventions decide **how** it is written. Work with any coding agent or human developer; do not assume a particular model, host, IDE, or tool.

## When to use

Use this for builds too big to do well in one pass: a full dashboard, a home page, a feature with several independent parts. A single component or a small fix is cheaper as an ordinary request; if taking stock shows the job is that small, say so and suggest doing it directly instead.

## Goal and why

A multi-part UI (a dashboard, a settings page, a multi-panel screen) is cheapest and most consistent to build when every part shares one written contract and reads nothing else it does not need. Without a contract, parallel builders guess differently and each re-reads the codebase; without repo conventions, the result looks like the prototype but not like the project.

## Done when

- Every region of the prototype exists in the repository as code that follows the recorded conventions.
- The page builds, its type checks and linters pass, and its tests pass, including tests for the states the prototype shows (empty, missing data, no access, and so on).
- The developer approved the strategy, the open decisions, and the contract before any building started.
- Nothing was committed, pushed, merged, or deployed without the developer's separate say-so.

## How to work

Use your judgment about everything below except the order of the approval points and the contract coming before any part is built.

**Take stock.** Read the prototype once. Note its parts (regions such as header, tiles, cards, charts, tables), the data each part reads and every derived figure with its definition, the controls and which parts they drive, the states to render, and any backend work the page needs.

Find the repository's conventions in the same pass: agent instruction files (for example AGENTS.md or CLAUDE.md), contributing and design documents, lint and format configuration, the component library and design tokens, the styling approach, type strictness, and test and story patterns. Record where each convention came from.

**Ask once, before building.** Put one combined question to the developer covering:

- **Strategy.** Recommend parallel workers or building one part at a time, with a one-line reason. Parallel work pays off when there are several parts that share little beyond the contract and the host can run isolated workers; a small or tightly linked page is usually cheaper built in sequence. If the host cannot run parallel work, say so and plan to build in sequence.
- **Open decisions** the prototype or its plan leaves unresolved, with the prototype's recommendation as the default.
- **Missing conventions.** If you found no conventions, or the ones you found leave gaps that affect the code (styling approach, component source, type strictness, test style), ask rather than guess.

**Write the contract, then get it approved.** One worker writes everything the parts share: the data and props types, one tested function per derived figure, the page shell with a named slot for each part, and a short contract file mapping each slot to its file, props, required states, and the components and conventions it must use. Save each part's own section of the prototype as a separate excerpt. See `references/handoff.md` for the handoff note and the token rules. Present the contract for approval; after approval it is frozen, and changes go back through the developer.

**Build the parts.** Give each part only the contract, its own excerpt, and the components it names. In parallel, each worker writes only its own files on an isolated branch or workspace where the host supports one. In sequence, build the parts one at a time from the same contract.

**Stitch and check once.** Wire each part into its slot, remove anything it replaces, then run the build, type checks, linters, and tests, and compare the result against the prototype. Send specific failures back to the part that owns them, up to two retries per part; report anything still failing rather than looping.

## Budget

Tell workers the real time and token budget, and whether to finish quickly or use what is available. Do not set a budget smaller than the work.

## Report

Summarize what was built, the strategy used, the conventions followed and their sources, check results, anything still failing or unverified, and the decision the developer needs to make next (for example, whether to commit or open a pull request).
