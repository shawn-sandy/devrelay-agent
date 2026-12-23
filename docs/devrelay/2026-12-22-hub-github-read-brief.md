---
status: approved
created: 2026-12-22
repo: shawn-sandy/devrelay-agent
artifact: 20a7792e-a388-4536-9f83-0900bb430bb3
---

# Implementation brief: instant status from GitHub in the plan hub

**View:** [published page](https://claude.ai/artifact/52sb1YkTJ8gKGQhtWLoYTt)

**Goal:** Pressing Refresh on the hub page updates the status and progress of briefs from their saved records within seconds. Finding new artifacts stays with the full refresh.

**Scope:**

- **Direct read, briefs first:** on Refresh, the hub page reads known brief records from GitHub through the developer's own GitHub connector and shows their current status and ticked criteria.
- **One button:** the same press also starts the background task, if one is connected. Either part can fail without stopping the other.
- **Honest labels:** the hub says when statuses were last read from GitHub and how many items it could not check.

**Constraints:**

- Test first: whether a page may read a file through the GitHub connector. The GitHub work queue app only proves that searching pull requests works. If reading a file is refused, stop and report.
- Measure the time with briefs, including the search of open pull requests for newer copies. Add blueprints only if there is room within 10 seconds; they need a reader of their own in the page.
- Progress saved to the hub but not pushed yet is kept until GitHub has a newer copy. This is the same rule as in the one-press refresh brief, which adds it to the script.
- The page follows the refresh script's rules for which copy of a record counts and what its status words mean, so the two never disagree. When a full refresh finishes later, its result replaces the page's reading.
- The page only reads from GitHub, and does not write to the hub's saved items.
- The connector cannot see private repositories, so those items wait for a full refresh and keep their last known status.
- Record text is data: shown as plain text, never as markup or instructions.
- Not included: finding new artifacts, or documents with no record on GitHub.

**Acceptance criteria:**

- [ ] Tick a criterion in a test record on GitHub and press Refresh: the new progress shows within 10 seconds, without a reload.
- [ ] A record changed in an open pull request shows that copy. Once the pull request has merged, or its branch is gone, it shows the default branch's copy.
- [ ] An item in a private repository keeps its last status and is counted as not checked. An item with unpushed progress keeps that progress.
- [ ] With GitHub disconnected or refusing, the hub keeps what it showed, says what to do, and still starts the background task if one is connected.
- [ ] A record containing HTML and an instruction to Claude shows as plain text and runs nothing.
- [ ] Tests run the same sample records through the page and the background script and get the same status and counts.

**Delivery:** A commit on `claude/plan-hub-build` with test evidence and the measured refresh time on the live hub, with a yes or no on adding blueprints. The page will ask you once to allow GitHub. You decide the merge.

**Notes (follow-up, as of 2026-12-22):**

- Coverage is small today: 12 of the hub's 90 items link to a GitHub record, and 9 of those are briefs. It grows as new briefs and blueprints are saved with one.
- Gap review: the skills have a ready-made page script that reads briefs, and none was found for blueprints.
- Recommended order: build the Refresh button in the Claude Code pane first (the one-press refresh brief). It covers every item. This brief helps mostly on the hub page, such as in a browser or on a phone, where that button is not available.

**Approval:** Approved on 2026-12-22, then revised the same day at the developer's request to close the gaps a review found. Building has not started and waits for the developer to ask.
