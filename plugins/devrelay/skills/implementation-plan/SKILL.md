---
name: implementation-plan
description: Write a goal-driven implementation plan as a Markdown spec and deliver it as a self-rendering page, publishing it as an artifact where the host supports one. Use for "write an implementation plan", "plan this feature", "make a plan file", or when a task is too large or risky for an implementation brief. Plans only; does not implement.
---

# Implementation Plan

Turn a development request into a plan that another person or agent can carry out and check without asking follow-up questions. The plan states the outcome, the reasons behind it and how to prove it is done. It leaves technical choices to the implementer unless a choice is essential. Work with any coding agent or human developer; do not assume a particular model, IDE, repository host or tool.

## When to use a plan instead of a brief

Use the Implementation Brief skill for small or medium tasks where agreeing on scope is enough. Write a plan when the work spans several files or systems, needs ordered steps to stay safe, carries real risk (data, security, public APIs), or will be implemented in a later session or by someone else. If the person asked for a brief, write a brief.

## What a good plan does

- **States an outcome, not a task.** The Objective says who benefits or what behaves differently, and ends with `Done when:` and one observable check. If only one implementation could satisfy it, rewrite it.
- **Makes every criterion falsifiable.** Each acceptance criterion would fail if the outcome did not hold, and names no file or function the Objective doesn't require.
- **Earns each step.** Every step says what it delivers, why (the criterion it moves) and how to verify it. Cut a step that moves no criterion. Prescribe order only where order matters.
- **Proves the whole.** Verification walks the change end to end, as a user or caller would, with at least one check someone else can re-run.
- **Surfaces what could go wrong** in Context, with mitigations, and records settled choices with their reasons in Decisions.
- **Fits the work.** A one-file fix gets a short plan; a cross-cutting change gets phases, tests and decisions. Add a section only when it helps someone judge or carry out the plan.

## How to work

1. **Understand the request.** Read the code, docs, issues or earlier decisions it touches, as far as the plan needs and you are authorized. Separate verified facts from assumptions. Planning is read-only: do not change source files, settings or anything outside the plan files.
2. **Ask only what changes the plan.** If an answer would change scope, approach or acceptance criteria, ask it, batching questions into one round, using the host's question tool if it has one and plain text otherwise. If nobody is there to answer, state the assumption in the plan and continue.
3. **Write the spec.** Follow `references/spec-format.md`; `assets/plan-starter.md` is a starting point. Name the file after what changes, in kebab-case (`add-dark-mode-toggle.md`), in the repository's plans folder if it has one, otherwise `docs/plans/`. Set `path:` in the frontmatter to the matching `.html` path.
4. **Check it once.** Before delivering, confirm that the page renders without an error (see Deliver) and that the plan meets the points above. Fix the Markdown, never the generated page.
5. **Deliver.** Follow `references/delivery.md` for the current host. In short: publish an artifact where the host has them (default in Claude), otherwise produce the single-file page with `scripts/build_plan_page.py`, and always hand over the Markdown.
6. **Stop.** Report the plan's location, the page link or file, assumptions made and open questions. Do not implement. Implementation, merging, releasing and deploying each need the person's separate go-ahead, even if the original request bundled planning with building.

## The page

`assets/plan-template.html` is one self-contained HTML file that turns the plan's Markdown into a styled, interactive page in the browser: objective, steps with their why and verify notes, file tree, tests, acceptance criteria, progress, and copyable implement prompts. It reads the Markdown either from inside itself (single-file pages) or from a `plan.md` beside it (artifacts published from files). Agents never edit the template; they write Markdown.

The template is built from the Agentics plan-agent renderer and produces the same page. Maintainers rebuild it with `renderer/` at the repository root; using the skill needs no build step.

## Updating a plan

All state lives in the Markdown. Mark a finished step with `[x]` after its number, tick verified criteria as `- [x]`, and move `status:` from `todo` to `in-progress` to `completed`. Then republish to the same artifact (`artifact-url:` in the frontmatter) or rebuild the single-file page. Never hand-edit the generated HTML; it is replaced on the next render.

## Example

For "plan a dark-mode toggle that survives reloads": the Objective names the reader who switches themes and ends with "Done when: toggling dark mode in the running app and reloading keeps the dark theme." Context notes the existing tokens file and the risk of a flash of the wrong theme on load. Steps add the theme state, wire the toggle, persist the choice and apply it before first paint, each with a verify. Criteria cover persistence, system-default behaviour and contrast. Verification walks toggle, reload and a fresh profile. The plan is published as an artifact, and the reply gives its link, the Markdown path and one open question about the default theme.
