# Plan spec format

A plan is one Markdown file: optional frontmatter, `# Plan: <title>`, then `## <Section>` blocks. The page template parses it, so headings and markers must match exactly. An invalid spec shows an error page that names the problem; fix the Markdown, never the HTML.

`../assets/plan-starter.md` is a copyable starting point.

## Required sections

**`# Plan: <title>`** names the work. It becomes the page title and appears in the generated prompts.

**`## Objective`** is one paragraph of at most about 45 words: who benefits or what behaves differently once this ships, then `Done when:` and one observable check (what a user sees, a command's result, a page's state). If only one implementation could satisfy it, it is a task, so rewrite it. The `Done when:` check is read on its own, so name the command or page in full, and don't name a file or test this plan creates.

**`## Steps`** is a numbered list. Every item has the action, then `Why:`, then `Verify:`, in that order, as one logical line (it may wrap; no sub-bullets or blank lines inside an item). The parser rejects a step missing either marker.

```markdown
1. Add the theme provider in src/App.tsx Why: moves "the toggle survives a reload"; every component reads the theme from it Verify: toggling in the running app flips data-theme and survives a reload.
```

**`## Acceptance Criteria`** is one bullet per falsifiable result that would fail if the objective did not hold. Use `- [ ]` (unchecked) and `- [x]` (verified). Repo bookkeeping (version bump, changelog) collapses into one criterion.

**`## Verification`** is prose describing the end-to-end check, naming at least one thing someone else could re-run: a command and its expected result, or a specific end state. "Confirm it works" is not a verification.

## Optional sections

Include a section only when it helps the reader judge or carry out the plan.

- **`## Context`**: why this work is needed now, constraints, risks with mitigations, an issue link. Write it so a reader with no prior context needs no follow-up question.
- **`## Decisions`**: one bullet per settled choice, each with its reason, so a later session doesn't re-argue it.
- **`## Files`**: `- <path> (<new|modified|deleted|generated>) — <short note>`, with an em dash before the note. Drives the file tree and the effort badge.
- **`## Tests`**: a tier line, then one bullet per test, the first being the objective test.
  - `Tier 1 — This plan changes application code` when any step changes application source. Add unit, integration or end-to-end tests that apply, never empty stubs.
  - `Tier 2 — This plan doesn't change application code` for docs and metadata. The objective test's `Run:` is a shell command that exits non-zero when the objective isn't met.
  - Bullet form: `- Objective: <what it proves>. File: <path>; Type: <smoke|mock>; Asserts: <the Done-when check>; Run: <command>`.
- **`### Phase: <name>`** inside Steps groups a run of steps under a checkpoint. Numbering stays flat and global; a phase with no steps is an error.
- **`## Next Steps`** (or `## Out of Scope`): one bullet per follow-up. The first line is the summary; an indented fenced block is a self-contained prompt for a fresh session that ends with its own check. Use a longer outer fence when the prompt contains a fence.
- **`## Unresolved Questions`** and **`## Resources`**: kept in the Markdown for readers, not shown on the page.

The renderer also understands `### Lane:` headings, `## Previews` and `## Completion Report`, which belong to the Agentics plan-agent workflow. Leave them out unless the person uses that workflow.

## Progress

Progress lives in the Markdown. A completed step gets `[x]` after its number (`3. [x] Add the provider… Why: … Verify: …`). A verified criterion becomes `- [x]`. Then set `status:` and regenerate or republish the page. The page's checkboxes change only the viewer's own copy.

## Frontmatter

All keys are optional, one `key: value` line each (no multi-line values).

| Key | Values | Default |
|---|---|---|
| `status` | `todo`, `in-progress`, `completed` | `todo` |
| `type` | `feature`, `fix`, `refactor`, `docs`, `chore` | `feature` |
| `created` | `YYYY-MM-DD` | today |
| `repo` | repository name shown in the header | `repo` |
| `path` | where the page lives in the repo, such as `docs/plans/add-dark-mode.html`; the prompts point agents at the same path with `.md` | `plan.html` |
| `effort` | `low`, `medium`, `high` | from step and file counts |
| `glance` | 2–3 plain sentences on one line: why it matters and how we'll know it worked, without restating the objective | none |
| `workflow` | `auto`, `always`, `never`: whether the page offers a parallel-workflow prompt | `auto` |
| `issue`, `artifact-url` | full `http(s)` URL of the tracking issue or the published page | none |

An unrecognized value for `status`, `type`, `effort` or `workflow` fails the render and names the valid set. Unknown keys are kept but not shown.
