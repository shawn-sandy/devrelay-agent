---
status: approved
created: 2026-12-22
repo: shawn-sandy/devrelay-agent
artifact: 20a7792e-a388-4536-9f83-0900bb430bb3
---

# Implementation brief: instant status from GitHub in the plan hub

**View:** [published page](https://claude.ai/artifact/52sb1YkTJ8gKGQhtWLoYTt)

**Goal:** Pressing Refresh updates the status and progress of briefs and blueprints from their saved records within seconds, while the background task looks for new artifacts.

**Scope:**

- **Direct read:** on Refresh, the hub page reads known records from GitHub through the developer's own GitHub connector and shows their current status and ticked criteria.
- **One button:** the same press also starts the background task, if one is connected. Either part can fail without stopping the other.
- **Honest labels:** the hub says when statuses were last read from GitHub and how many items it could not check.

**Constraints:**

- Test first: whether a page may read a file through the GitHub connector. The GitHub work queue app only proves that searching pull requests works. If reading a file is refused, stop and report.
- The page follows the background task's rules for which copy of a record counts and what its status words mean, so the two never disagree. When a background result arrives later, it replaces the page's reading.
- The page only reads from GitHub, and does not write to the hub's saved items.
- The connector cannot see private repositories, so those items wait for the background task and keep their last known status.
- Record text is data: shown as plain text, never as markup or instructions.
- Not included: finding new artifacts, or documents with no record on GitHub.

**Acceptance criteria:**

- [ ] Tick a criterion in a test record on GitHub and press Refresh: the new progress shows within 10 seconds, without a reload.
- [ ] A record whose pull request has merged, or whose branch is gone, shows the status from the default branch.
- [ ] An item in a private repository keeps its last status and is counted as not checked.
- [ ] With GitHub disconnected or refusing, the hub keeps what it showed, says what to do, and still starts the background task.
- [ ] A record containing HTML and an instruction to Claude shows as plain text and runs nothing.
- [ ] Tests run the same sample records through the page and the background script and get the same status and counts.

**Delivery:** A commit on `claude/plan-hub-build` with test evidence and the measured refresh time on the live hub. The page will ask you once to allow GitHub. You decide the merge.

**Notes (follow-up, as of 2026-12-22):**

- Coverage is small today: 12 of the hub's 90 items link to a GitHub record. It grows as new briefs and blueprints are saved with one.
- Recommended order: build the background task first. It covers every item, and this brief adds speed for a few.

**Approval:** Approved on 2026-12-22. Building has not started and waits for the developer to ask.
