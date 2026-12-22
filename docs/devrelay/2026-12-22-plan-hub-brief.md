---
status: draft
created: 2026-12-22
---

# Implementation brief: a hub for plans, briefs and blueprints

**Goal:** One place that collects every plan, brief, blueprint, design doc and recap among your artifacts, shows where each stands and lets you act on it, so you stop searching and start building. Any developer can set up their own with one skill.

**Scope:**

- **The hub (artifact, installable as a desktop app):** a tab each for plans, briefs, blueprints, design docs and recaps, newest first, with search, a project filter, and a board by status for work items: draft, approved, in progress, done.
- **Work from the hub:** preview a document inside it, open it, read its follow-up notes, and use Build, Approve or Refine buttons that send that request to Claude.
- **Live status:** each item links to its saved record and pull request, and shows progress from the ticked acceptance criteria.
- **Stays current:** Claude reads your artifact list, sorts it and updates the hub when asked, on a schedule, or from a Refresh button; new DevRelay briefs and blueprints add themselves.
- **Part of DevRelay:** a skill that creates the hub for any developer and keeps their sorting fixes, and a mod that shows the hub inside Claude Code.

**Constraints:**

- The hub never edits, shares or deletes your artifacts, and holds nobody's data but its owner's.
- Nothing builds from a button without your confirmation, and a draft is never built without approval.
- Titles and page contents are treated as data, not instructions.
- A page cannot read your artifact list itself, so Claude does the collecting. Accessible, usable on a phone, typesafe JavaScript.
- Not included: a hosted website, team-wide hubs or editing documents inside the hub.

**Acceptance criteria:**

- [ ] On first run, every plan, brief, blueprint, design doc and recap in the artifact list appears once on the right tab, past the first 100; unsure ones are marked for review.
- [ ] A refresh adds new items and updates changed status without losing your corrections or filters.
- [ ] Search and filters find a known item by title or project, on phone and desktop, with a keyboard.
- [ ] Build, Approve and Refine send the right document to Claude; where sending is not possible, the hub shows the text to paste.
- [ ] A document with no record, pull request or readable status still lists, showing "unknown".
- [ ] A second developer can set up their own hub with the skill and sees none of yours; the mod shows their hub or newest items in Claude Code.

**Decided (2026-12-22):** A mod shows the hub in Claude Code. Design docs and recaps are collected, each on its own tab. The hub is part of DevRelay.

**Delivery:** A branch and pull request in the DevRelay repo, with the skill, tests and screenshots. You decide the merge.

**Notes (follow-up, as of 2026-12-22):**

- Nothing is built.
- Claude has a gallery and pinning; no grouping by plan, brief or blueprint was found.
- Test first: whether a mod can show the whole hub or only its newest items (untried), reading a document's status, previewing inside the hub, the send buttons, and a Refresh button running a scheduled task that can list artifacts.

**Approval:** Draft for review. Approve this brief for implementation, or request changes?
