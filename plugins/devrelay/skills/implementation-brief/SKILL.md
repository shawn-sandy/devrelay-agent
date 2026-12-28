---
name: implementation-brief
description: Use for "create a brief", "write a brief", "make a brief", "do a brief", "draft a brief", "implementation brief", "brief the developer" or "scope this task". Writes a short spec: a concise, goal-driven development brief for a human or agent, with acceptance checks, developer-only tasks and an approval gate. For a large or multi-part build, use implementation-blueprint, the full spec.
---

# Implementation Brief

A brief is a **short spec**. Its sibling, the implementation blueprint, is the **full spec**: the same idea with numbered steps, for a large or multi-part build. Use the brief when the outcome fits on one screen.

**A brief gives the builder freedom inside guardrails; a blueprint gives the builder a plan to follow.** The brief sets the goal, the limits and the checks, and the builder chooses the way there.

Create a compact development brief that communicates the outcome, boundaries, and evidence of success. Keep a detail only if a capable builder would otherwise get it wrong, and leave the method to them; `references/what-to-keep.md` has the rule. Work with any coding agent or human developer; do not assume a particular model, IDE, repository host, or tool.

## Workflow

1. Understand the request. Inspect relevant existing code, documentation, or prior decisions only as needed and when authorized. Separate verified facts from assumptions. Ask a concise question only if ambiguity materially affects scope or acceptance; otherwise state a reasonable assumption. Look for work only the developer can do (see Developer handoff). Settle how you will run each acceptance check, as `../implementation-blueprint/references/checks.md` says.
2. Write the brief using the format below. Aim for one screen or approximately 150–350 words; shorter is better when the task is simple. Do not write a full implementation plan, detailed architecture, file list, code, or step-by-step schedule.
3. Show the first draft with its view (see View). With the first draft, ask once, "When is this due?", with "no due date" as an option. Save the answer as `due: YYYY-MM-DD`, or `due: none`. Turn a spoken date such as "Friday" into the date and say it back. With no one to ask, leave `due:` out; never guess a date. Do not ask when the draft has the key, which a blueprint keeps from the brief it came from, and do not ask about a record written without it. The developer can change it at any time. It never blocks approval, a status change, a pull request or a merge. Then check it for gaps once, without being asked: fix what you can, and interview the developer on the rest, one question at a time. Follow `../implementation-blueprint/references/gap-check.md`. Do not repeat it after a revision unless asked. Then trim the draft once, as `references/what-to-keep.md` says, and tell the developer in one line what was cut.
4. Apply the size rule (see Size rule) to the updated draft. Then present the brief for explicit approval, with its view (see View), and ask about the issue in the same question: "Approve and create an issue in owner/name, at Medium priority", "Approve only" or "Request changes" (see Issue). Do not implement, create files in the target project, commit, open a PR, deploy, or make external changes before approval. Read-only discovery is allowed. If the user requests revisions, revise the brief, refresh the view, and request approval again.
5. Once approved, set `status: approved`, save the final brief as a markdown record (see Record), and refresh the view. Save only the approved version, never drafts or rejected revisions. Then, if they chose the issue, push the brief and create it (see Issue).
6. After approval, if asked to implement, use the approved brief as the working contract. Implement within scope, test against the acceptance criteria, and report evidence and limitations. Approval to implement does not automatically authorize a merge, release, production deployment, or other separate irreversible action. Follow the host's permissions. Pause for approval if a material scope change is needed. When work starts, set `status: in-progress` and `branch: <branch>` (in Claude Code the plugin's hook does this on the first code commit if the developer's prompt named the brief). Tick each acceptance criterion (`- [x]`) only after its check passes, do the walk under Verification once and note it there in a `Ran:` line (in a brief created before 2026-12-26 with no Verification section, under its last build check), set `status: built` when every build check is ticked, and `status: done` when the `After release:` checks and developer tasks are ticked too (in Claude Code the plugin's hook sets both after the tick that earns them; the check warns if it was missed). Refresh the view after every tick and status change, not only at the end: if the brief has an `artifact:` key, republish that page each time. After each code commit the hook lists what is still open: tick only what you have evidence for. Before a pull request opens, run every open build check, and before a merge show the developer everything still open; follow `../implementation-blueprint/references/checks.md` for both. If the developer parks the brief or switches to another, remove `branch:` and set `status: approved`. If the hook gives you a pull request note, post it as one comment and update that comment later.
7. Right after a pull request that builds the brief opens, ask once, "Review this pull request against its spec?", and follow `../implementation-blueprint/references/spec-review.md`. A no is final, and with no one to ask, skip it and say so.

## Brief format

Start the markdown with a front matter block, then the sections below. Write each acceptance criterion as a checkbox (`- [ ]`); the view computes progress from the ticks. Set `priority:` and `difficulty:` with the first draft, as `../implementation-blueprint/references/spec-format.md` defines them, and use whatever the developer says instead. Set `created:` when the record is first written and never change it. Set `updated:` to today's date on the same day, and again with every later change to the record. Recording `published:` alone is not a change: leave `updated:` as it is, or the page shows as out of date.

```markdown
---
status: draft            # draft, approved, in-progress, built or done
created: YYYY-MM-DD      # set once
updated: YYYY-MM-DD      # set on every change
repo: owner/name         # from the origin remote; leave out if there is none
due: YYYY-MM-DD          # or none; the developer's answer, left out when nobody was asked
branch: feat/name        # added when building starts, never when the brief is written
issue: <url>             # added after approval if an issue was created; none if the developer said no
priority: Medium         # Urgent, High, Medium or Low; set with the first draft
difficulty: Small        # Small, Medium or High; set with the first draft
---

# Implementation brief: [short task name]
```

**Goal:** One or two sentences explaining the outcome and why it matters.

**Scope:** Two to five concrete deliverables. Focus on behavior rather than implementation steps.

**Constraints:** What must remain unchanged, the important boundaries, dependencies, or assumptions. Include compatibility, security, accessibility, data integrity, or performance only when relevant. Identify explicit non-goals to prevent scope creep.

**Developer handoff:** Only when there is work the agent cannot do or is not allowed to do. One line per task, on up to three checklists (see Developer handoff).

**Acceptance criteria:** Three to six observable pass/fail build checks, each a `- [ ]` item that proves one thing, including appropriate regression coverage and how to verify the outcome. Include a negative or edge case when relevant. Distinguish live verification from static or automated checks if tools or a real runtime matter. Each is a check the agent runs: one only a person can make goes under Developer handoff, and one that works only on the installed version starts with `After release:` and comes on top of the six. Each says how it will be proven: a command, a run of the app, a rendered page. Split a check that packs in several outcomes, or that the build can prove only in part.

**Verification:** One to three sentences, or a few numbered steps, that walk the finished result from start to finish the way its user would, with at least one check someone else can repeat. It is text, not a checkbox, and does not count toward the build checks. Before the brief is `built`, do the walk once and add a `Ran:` line here, after a blank line, saying what you ran and what you saw (see `../implementation-blueprint/references/checks.md`). Briefs created before 2026-12-26 may have the walk as their last build check instead; leave them as they are.

**Delivery:** State the expected handoff (for example, working changes, test evidence, and a PR if requested). Mention any decision requiring approval.

**Approval:** Awaiting approval. Ask: "Approve and create an issue", "Approve only" or "Request changes"?

For a simple change, combine headings or omit empty constraints/delivery details; always retain the goal, scope, testable acceptance criteria, verification, and approval gate. If a larger, high-risk, or multi-system request cannot be safely scoped this way, identify the specific risk and ask whether a deeper plan is needed; do not turn every task into a full plan.

## Developer handoff

Some work only a person can do: open an account, add a key, look at the result on a real phone, publish a release. Set it apart so the developer knows what starts the work and what finishes it.

```markdown
**Developer handoff:**

Before starting:

- [ ] Create the mail account and add its key as `MAIL_API_KEY`.

Before merging:

- [ ] Open the sign-up page on a real phone and check the keyboard does not cover the button.

After merge:

- [ ] Publish the release and sign off.
```

- **Before starting** holds what the build needs: accounts, keys, access, paid plans, installs. **Before merging** holds checks only a person can make. **After merge** holds release steps and the final sign-off. Leave out a checklist with no tasks, and the whole section when there are none.
- List a task only if the agent truly cannot do it or is not allowed to. Anything it can run or check is an acceptance criterion.
- Name a key, never its value.
- Before building, ask for the open Before starting tasks. If one is not ready, build what does not need it, stop at the work that does, and say what is waiting.
- Tick a task only when the developer confirms that task in plain words ("the key is set up"). Silence, or a general "looks good", is not a confirmation.
- A task found while building goes on the right checklist, and the developer hears about it at once. It needs no new approval unless it changes the scope.
- Open developer tasks do not hold back `built`, only `done`; the page counts them beside the progress bar ("2 waiting on you"). Open Before merging tasks are shown to the developer before a merge. Open After merge tasks never hold back a pull request or a merge.

## Size rule

A brief must stay readable on one screen. Before asking for approval, flag it if it is over 200 lines of markdown, or has more than 5 scope items, or more than 6 build checks. `After release:` checks and the Developer handoff section do not count. `python3 scripts/brief.py check <brief>` warns (`oversized`) with the same limits, which live as `MAX_LINES`, `MAX_SCOPE_ITEMS` and `MAX_CRITERIA` in `scripts/brief.py` and `assets/brief.js`.

- A flagged brief is not put up for approval yet. Say why in one line (for example "7 build checks, limit 6") and offer to carry its goal, scope and criteria into an implementation blueprint. The developer decides.
- Accepted: hand the whole draft to implementation-blueprint. Its objective is the goal, and every scope item, acceptance criterion and developer task, and its Verification, carries over word for word, with constraints and delivery kept as context. Nothing is dropped, and nothing is converted without the yes.
- Declined: keep the brief as it is, say nothing more about size, and go on to approval.
- At or under every limit, show the brief as usual with no flag.

Length is separate. For a new draft over 600 words, the check gives a `wordy` reminder: trim it, and do not offer a blueprint for that alone. It never blocks approval.

## Record

Save each approved brief as one markdown file. Use the same location rule as Build Task, so all DevRelay records end up in one place:

1. If the host has a plans folder configured for this project (for example `plansDirectory` in Claude Code's project settings), save there.
2. Otherwise save in `docs/devrelay/` at the repository root, creating it if needed.
3. If the host cannot write files, say so and leave the brief in the conversation.

Name the file `YYYY-MM-DD-<task-slug>-brief.md`; never overwrite an existing record. Saving the record does not commit it; only a yes to the issue does (see Issue). Skip the record only if the developer says not to keep one.

## Issue

The approval question offers the issue too (step 4), with a short reason for the priority. It says that a yes also pushes the brief, and only that file, to the branch the work will be built on, so the issue can link to it. If that repository is public, it says that the issue and the brief can then be read by anyone. "Approve and create an issue" is a yes to both, and "Approve only" is a no to the issue. A plain "approved" is not a yes to the issue: once the approved brief is saved, ask once, "Create an issue for this in owner/name, at Medium priority?", before any question about building or merging. If the developer said to approve and build, ask but start building without waiting. A yes pushes the brief, creates one issue with a short summary and a link to it, and links the issue in the brief. A no saves `issue: none` and pushes nothing, and a brief with `issue:` is never asked about again. Follow `../implementation-blueprint/references/issue.md` for how to push the brief, what the issue holds, how to choose and set the priority, the fallback without an issue tool, and the label and pull request lines while building.

## View

The markdown is the only source of truth. A self-contained HTML view (goal, scope, constraints, three short lists named Build checks, After release and Yours, verification, delivery, a status chip, and a progress bar for the build checks with counts of what else is open beside it) is generated from it and never edited by hand. It loads nothing from the network.

- Check and render: `python3 scripts/brief.py check <brief>` then `python3 scripts/brief.py render <brief> -o <name>.html`, run from this skill's folder. The check fails, naming the section, when the goal, scope or acceptance criteria are missing, or when a brief created on or after 2026-12-26 has no Verification. Without Python, embed the markdown in `assets/brief.html` by hand (see `references/delivery.md`).
- Every page for an open brief has a Build prompt section with a Copy button, starting with the first draft, and every code block has its own. Check for the prompt before you show the page, as `../implementation-blueprint/references/copy-rules.md` says.
- Show the view with the first draft, and again after every revision and status change, as the host's delivery rules in `references/delivery.md` describe (Claude: one artifact, republished; others: an HTML file beside the markdown).
- Before approval, write drafts and their HTML outside the project (a temp or scratch folder), so nothing is created in the target project. Commit the markdown record only; the HTML does not need to be committed.

## Example

For a separate chat renaming feature, the goal is on-demand descriptive names without interfering with clip saving. Scope includes a suggestion, an explicit single rename, and a scoped preview of batch changes. Constraints preserve manual titles and existing platform workflows. Acceptance checks verify read-only suggestions, confirmation before writes, exact conversation identity, persisted title readback, safe fallback, and unchanged unrelated chats. Verification renames one real chat from start to finish and reads the title back. Delivery is a separate PR with test evidence. Ask for approval before implementation.
