---
name: implementation-blueprint
description: Use for "create a blueprint", "write a blueprint", "make a blueprint", "do a blueprint", "draft a blueprint", "blueprint this", "implementation blueprint", "plan this build", "let's plan this" or "write a plan for this". Writes a full spec: a markdown plan for a large or multi-part build, with verified steps, acceptance criteria, developer-only tasks and progress tracking. For a small or medium change, use implementation-brief, the short spec.
---

# Implementation Blueprint

A blueprint is a **full spec**. Its sibling, the implementation brief, is the **short spec**: a goal, a scope and checks on one screen, for a small or medium change.

**A blueprint gives the builder a plan to follow; a brief gives the builder freedom inside guardrails.** The blueprint settles the steps, the files and the order, so its exact details matter.

Plan a large build so that someone else (a developer, another agent, or you in a fresh session) can carry it out without re-deriving decisions, and so anyone can see how far along it is. The plan is a markdown spec; a static HTML page shows it with status and a progress bar. Work with any coding agent or human developer; the core rules here name no particular model, host or tool.

## When to use

Use this for work too big for one pass: several parts, more than one pull request, a migration, or a build that Build Team will run in parallel. A small or medium change with a clear outcome is cheaper as an Implementation Brief, and a one-off task goes to Build Task; if taking stock shows the job is that small, say so and suggest the smaller skill.

**From a brief:** keep every item; see `references/spec-format.md`.

## Goal and why

Large plans fail when "done" is vague, when steps can't be checked, when parallel workers collide on the same files, or when the plan and its record drift apart. A blueprint fixes those four things: falsifiable acceptance criteria, a Why and a Verify on every step, lanes that own disjoint files, and one markdown file that is both the plan and the record of progress.

## Done when

- The spec is saved as markdown (see Record) and passes the check before handoff.
- Every step has an action, a `Why:` naming the criterion it moves, and a `Verify:` someone else can re-run.
- Every acceptance criterion is a result a user or caller can observe, with a settled way for the agent to run it (see `references/checks.md`), and `## Verification` walks the whole change end to end. That walk is run once before the blueprint is `built`.
- If there are lanes, no two own the same files and each lane's last `Verify:` proves that lane on its own.
- Work only the developer can do is under `## Developer Handoff`, each task with its `Why you:` and `Confirm:`.
- Open questions were asked before drafting, or, with no one to ask, listed under `## Open Questions` with the default assumed.
- The first draft was checked for gaps once, the result was reported, and the open points were settled with the developer or written down as assumed.
- A draft over the size limits was offered as linked parts, once, and the developer decided.
- The developer approved the blueprint (`status: approved`), and it was delivered the way the host's adapter describes.
- The developer was asked once whether to create an issue, and none was created without a yes.
- Nothing was built or merged as part of planning, and nothing was committed or pushed except the approved spec itself, when the developer said yes to the issue.

## How to work

Use your judgment about the order and depth of everything below, except that questions come before the draft and the check comes before handoff.

**Take stock.** Read the code the plan touches, in proportion to its size: entry points, existing tests and their real commands, and the repository's conventions (agent instruction files such as AGENTS.md or CLAUDE.md, contributing docs, lint and type settings). Note constraints and risks as you go, and anything only the developer can do: accounts, keys, access, checks on a real device, release steps.

**Ask once, before drafting.** Ask only what changes scope, approach or acceptance, all in one short round, each with your recommended default. If nothing is unclear, skip straight to the draft.

**Aim higher.** Before sizing, ask what should be true after this ships, beyond the task as asked: "fix this crash" usually means "keep the app crash-free". Let that sharpen the objective and its `Done when:`, not the scope. Plan the work the way a top expert in the field would, from the rawest data, with their methods and tools, and set the bar they would set. Make every check one the builder can run outside its own judgment. Then try to break the plan as a skeptic would (a missing case, a weak check, an assumption the data contradicts) and fix what you find. Anything bigger than the request goes to `## Follow-ups` or becomes a question.

**Size it.** Match depth to the work: a few steps and two or three criteria for a contained change; Context, Decisions and Files for a feature; a decision story, phases or lanes for cross-cutting work. Plan only what was requested. Worthwhile extras go under `## Follow-ups`, never into the steps.

**Draft from `assets/skeleton.md`.** Set `priority:` and `difficulty:` in the front matter with the first draft, and use whatever the developer says instead. `references/spec-format.md` has the exact syntax and the writing rules; read it the first time you write a blueprint in a session. Load the other references only when the plan needs them:

- `references/lanes.md` when the work splits into independent parts, or Build Team will run it.
- `references/red-green-verify.md` when steps change application code and the repository has a test runner.
- `references/ui-previews.md` when the plan changes something people see.

**Check before handoff.** Where you can run Python 3, run `python3 scripts/blueprint.py check <spec>` from this skill's folder and fix every error in the markdown. Otherwise walk the check list in `references/spec-format.md` by hand. The check covers the required sections, Why and Verify on every step, lane ownership and dependencies, size, developer tasks, preview blocks, and status.

**Ask when it is due.** With the first draft, ask once, "When is this due?", with "no due date" as an option. Save the answer as `due: YYYY-MM-DD`, or `due: none`. Turn a spoken date such as "Friday" into the date and say it back. With no one to ask, leave `due:` out; never guess a date. Do not ask when the draft has the key, which a blueprint keeps from the brief it came from, and do not ask about a record written without it. The developer can change it at any time. It never blocks approval, a status change, a pull request or a merge.

**Show it and close the gaps.** Give a one-paragraph summary (objective, number of steps and lanes, the riskiest step, open questions) and the blueprint itself through the host's adapter. Then, once and without being asked, check the draft for gaps: fix what you can, and interview the developer on the rest, one question at a time. Follow `references/gap-check.md`.

**Offer a split when it is long.** Run the check on the updated draft. If it warns about size, first regroup a lane that mixes unrelated work. If the blueprint still has more than 10 steps without lanes, or more than 4 lanes besides `lead`, offer once to split it into linked parts. The developer decides, and a no is final. Follow `references/splitting.md`.

**Get approval.** Say what the gap check changed and assumed, then ask about the blueprint and its issue in one question: "Approve and create an issue in owner/name, at Medium priority", "Approve only" or "Request changes". Treat any clear yes, including a short spoken one, as approval, then set `status: approved` and save the record.

**Offer an issue.** The approval question offers it, with a short reason for the priority. It says that a yes also pushes the blueprint, and only that file, to the branch the work will be built on, so the issue can link to it. If that repository is public, it says that the issue and the blueprint can then be read by anyone. "Approve and create an issue" is a yes to both, and "Approve only" is a no to the issue. A plain "approved" is not a yes to the issue: once the approved record is saved, ask once, "Create an issue for this in owner/name, at Medium priority?", before any question about building or merging. If the developer said to approve and build, ask but start building without waiting. Skip it when the front matter has `issue:`. The issue holds a short summary and a link, not a copy. `references/issue.md` has how to push the blueprint, what the issue holds, how to choose and set the priority, how each answer is recorded, and the label and pull request lines while building.

**Deliver through the host's adapter.** Read the one adapter that matches where you are running: `references/adapters/claude.md`, `references/adapters/chatgpt.md`, or `references/adapters/other.md` for any other agent or a human. Each covers how the view is shown, where files go, how to ask questions, how to start a pull request reviewer, and the opt-in planning snippet.

## Status and progress

The markdown spec is the only source of truth. The HTML view is generated from it and never edited by hand.

- `status:` in the front matter moves `draft` → `approved` → `in-progress` → `built` → `done`. Older words (`completed`, `todo`) are read but warned about; write these five.
- Set `created:` when the record is first written and never change it. Set `updated:` to today's date on the same day, and again with every later change to the record. Recording `published:` alone is not a change: leave `updated:` as it is, or the page shows as out of date.
- When building starts, set `status: in-progress` and `branch: <branch>` before the first step lands. Writing a blueprint never adds `branch:`; see `references/sync.md` for what the hook does with it.
- As work lands, tick steps (`1. [x] …`) and criteria (`- [x] …`) in the markdown. The view computes the progress bar from the steps and build checks; checks that start with `After release:` and developer tasks are counted beside it.
- A blueprint is `built` when every step and build check is ticked: coding is finished and it can merge. It is `done` when nothing is open, including `After release:` checks and developer tasks. The check fails on a status the build has not earned, and warns when one is due. In Claude Code the plugin's hook sets both (see `references/sync.md`).
- After editing the spec, regenerate the view (`python3 scripts/blueprint.py render <spec>`, or embed the spec in `assets/blueprint.html` as the adapter describes). A spec with `artifact: <slug>` also has its published copy updated, including once more when the work merges; see `references/sync.md`.

Whoever builds from the blueprint (Build Team, Build Task or a person) owns the ticking; the blueprint never ticks a box without the evidence its `Verify:` names.

## Developer handoff

`## Developer Handoff` sets apart the work only a person can do, on up to three checklists: **Before starting**, **Before merging** and **After merge**. `references/spec-format.md` has the syntax. Leave the section out when there is no such work.

- List a task only if the agent truly cannot do it or is not allowed to. Name a key, never its value.
- Before building, ask for the open Before starting tasks. If one is not ready, build the steps it does not block, stop at the ones it does, and say what is waiting.
- Tick a task only when the developer confirms it, as "Prove a step before ticking it" in `references/sync.md` says.
- A task found while building goes on the right checklist, and the developer hears about it at once. It needs no new approval unless it changes the scope.
- Open tasks do not hold back `built`, only `done`. Open Before merging tasks are shown to the developer before a merge; open After merge tasks never hold back a pull request or a merge.

## Record

Save the approved blueprint as one markdown file, using the same location rule as the other DevRelay agent skills:

1. If the host has a plans folder configured for this project (the adapter says where each host keeps it), save there.
2. Otherwise save in `docs/devrelay/` at the repository root, creating it if needed.
3. If the host cannot write files, give the markdown in the conversation and say where it belongs.

Name it `YYYY-MM-DD-<slug>-blueprint.md` and never overwrite an existing record; later progress edits update the same file. The HTML view is regenerated on demand and does not need to be committed. Saving does not commit anything; only a yes to the issue does.

## Handing off to Build Team

An approved blueprint can go to Build Team, front end or back end, with or without a prototype: each lane is one part, its `owns:` list is the part's files, and `after:` is the merge order. Build Team still records conventions and asks its readiness questions. Without Build Team, build lane by lane in `after:` order (see `references/lanes.md`). The view's Build prompt section gives a paste-ready prompt, assembled from the spec, that points any coding agent at the file and says how to build it. Every page for an open blueprint has it, starting with the first draft: check for it before you show the page, as `references/copy-rules.md` says.

## Before a pull request and before a merge

Before a pull request opens, whoever builds the blueprint runs every open check that can run before the release. One that cannot be finished stays open with a `Blocked:` line. Before a merge, the developer sees every open check, step and Before merging task, and decides. Follow `references/checks.md`.

## After a pull request opens

Right after a pull request that builds the blueprint opens, whoever builds it does this: ask once, "Review this pull request against its spec?", and follow `references/spec-review.md`. A no is final, and with no one to ask, skip it and say so.

## Report

Summarize the objective, the size and shape of the plan (steps, lanes, phases), the check result, open questions and their assumed defaults, where the record was saved, and the decision the developer needs to make next.
