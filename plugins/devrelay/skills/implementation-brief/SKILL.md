---
name: implementation-brief
description: Use for "create a brief", "write a brief", "make a brief", "do a brief", "draft a brief", "implementation brief", "brief the developer" or "scope this task". Writes a concise, goal-driven development brief for a human or agent, with acceptance checks and an approval gate.
---

# Implementation Brief

Create a compact development brief that communicates the outcome, boundaries, and evidence of success. Leave technical execution choices to the implementer unless a choice is essential to the goal. Work with any coding agent or human developer; do not assume a particular model, IDE, repository host, or tool.

## Workflow

1. Understand the request. Inspect relevant existing code, documentation, or prior decisions only as needed and when authorized. Separate verified facts from assumptions. Ask a concise question only if ambiguity materially affects scope or acceptance; otherwise state a reasonable assumption.
2. Write the brief using the format below. Aim for one screen or approximately 150–350 words; shorter is better when the task is simple. Do not write a full implementation plan, detailed architecture, speculative file list, code, or step-by-step schedule.
3. Apply the size rule (see Size rule) to the draft. Then present the brief for explicit approval, with its view (see View). Do not implement, create files in the target project, commit, open a PR, deploy, or make external changes before approval. Read-only discovery is allowed. If the user requests revisions, revise the brief, refresh the view, and request approval again.
4. Once approved, set `status: approved`, save the final brief as a markdown record (see Record), and refresh the view. Save only the approved version, never drafts or rejected revisions. Then offer an issue (see Issue).
5. After approval, if asked to implement, use the approved brief as the working contract. Implement within scope, test against the acceptance criteria, and report evidence and limitations. Approval to implement does not automatically authorize a merge, release, production deployment, or other separate irreversible action. Follow the host's permissions. Pause for approval if a material scope change is needed. When work starts, set `status: in-progress` and `branch: <branch>` (in Claude Code the plugin's hook does this on the first code commit if the developer's prompt named the brief). Tick each acceptance criterion (`- [x]`) only after its check passes, set `status: done` when all are ticked (in Claude Code the plugin's hook does this after the last tick; the check warns if it was missed), and refresh the view. After each code commit the hook lists what is still open: tick only what you have evidence for. If the developer parks the brief or switches to another, remove `branch:` and set `status: approved`. If the hook gives you a pull request note, post it as one comment and update that comment later.

## Brief format

Start the markdown with a front matter block, then the sections below. Write each acceptance criterion as a checkbox (`- [ ]`); the view computes progress from the ticks.

```markdown
---
status: draft            # draft, approved, in-progress or done
created: YYYY-MM-DD
repo: owner/name         # from the origin remote; leave out if there is none
branch: feat/name        # added when building starts, never when the brief is written
issue: <url>             # added after approval if an issue was created; none if the developer said no
---

# Implementation brief: [short task name]
```

**Goal:** One or two sentences explaining the outcome and why it matters.

**Scope:** Two to five concrete deliverables. Focus on behavior rather than implementation steps.

**Constraints:** What must remain unchanged, the important boundaries, dependencies, or assumptions. Include compatibility, security, accessibility, data integrity, or performance only when relevant. Identify explicit non-goals to prevent scope creep.

**Acceptance criteria:** Three to six observable pass/fail checks, each a `- [ ]` item, including appropriate regression coverage and how to verify the outcome. Include a negative or edge case when relevant. Distinguish live verification from static or automated checks if tools or a real runtime matter.

**Delivery:** State the expected handoff (for example, working changes, test evidence, and a PR if requested). Mention any decision requiring approval.

**Approval:** Awaiting approval. Ask: "Approve this brief for implementation, or request changes?"

For a simple change, combine headings or omit empty constraints/delivery details; always retain the goal, scope, testable acceptance criteria, and approval gate. If a larger, high-risk, or multi-system request cannot be safely scoped this way, identify the specific risk and ask whether a deeper plan is needed; do not turn every task into a full plan.

## Size rule

A brief must stay readable on one screen. Before showing a draft for approval, flag it if it is over 200 lines of markdown, or has more than 5 scope items, or more than 6 acceptance criteria. `python3 scripts/brief.py check <brief>` warns (`oversized`) with the same limits, which live as `MAX_LINES`, `MAX_SCOPE_ITEMS` and `MAX_CRITERIA` in `scripts/brief.py` and `assets/brief.js`.

- A flagged brief is not shown for approval yet. Say why in one line (for example "7 acceptance criteria, limit 6") and offer to carry its goal, scope and criteria into an implementation blueprint. The developer decides.
- Accepted: hand the whole draft to implementation-blueprint. Its objective is the goal, and every scope item and acceptance criterion carries over word for word, with constraints and delivery kept as context. Nothing is dropped, and nothing is converted without the yes.
- Declined: keep the brief as it is, say nothing more about size, and go on to approval.
- At or under every limit, show the brief as usual with no flag.

## Record

Save each approved brief as one markdown file. Use the same location rule as Build Task, so all DevRelay records end up in one place:

1. If the host has a plans folder configured for this project (for example `plansDirectory` in Claude Code's project settings), save there.
2. Otherwise save in `docs/devrelay/` at the repository root, creating it if needed.
3. If the host cannot write files, say so and leave the brief in the conversation.

Name the file `YYYY-MM-DD-<task-slug>-brief.md`; never overwrite an existing record. Saving the record does not commit it. Skip the record only if the developer says not to keep one.

## Issue

Once the approved brief is saved, ask one question: "Create an issue for this in owner/name?", and say so if that repository is public. Approval of the brief is not a yes to the issue; if the developer said to approve and build, ask but start building without waiting. A yes creates one issue and links it in the brief, a no saves `issue: none`, and a brief with `issue:` is never asked about again. Follow `../implementation-blueprint/references/issue.md` for what the issue holds, the fallback without an issue tool, and the label and pull request lines while building.

## View

The markdown is the only source of truth. A self-contained HTML view (goal, scope, constraints, acceptance criteria, delivery, status chip, and a progress bar from the ticked criteria) is generated from it and never edited by hand. It loads nothing from the network.

- Check and render: `python3 scripts/brief.py check <brief>` then `python3 scripts/brief.py render <brief> -o <name>.html`, run from this skill's folder. The check fails, naming the section, when the goal, scope or acceptance criteria are missing. Without Python, embed the markdown in `assets/brief.html` by hand (see `references/delivery.md`).
- Show the view when the brief is first presented for approval, and again after every revision and status change, as the host's delivery rules in `references/delivery.md` describe (Claude: one artifact, republished; others: an HTML file beside the markdown).
- Before approval, write drafts and their HTML outside the project (a temp or scratch folder), so nothing is created in the target project. Commit the markdown record only; the HTML does not need to be committed.

## Example

For a separate chat renaming feature, the goal is on-demand descriptive names without interfering with clip saving. Scope includes a suggestion, an explicit single rename, and a scoped preview of batch changes. Constraints preserve manual titles and existing platform workflows. Acceptance checks verify read-only suggestions, confirmation before writes, exact conversation identity, persisted title readback, safe fallback, and unchanged unrelated chats. Delivery is a separate PR with test evidence. Ask for approval before implementation.
