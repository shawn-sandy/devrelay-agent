---
status: approved
created: 2026-12-22
repo: shawn-sandy/devrelay-agent
artifact: e1cda704-10ac-423d-a9da-7a108c8fc1b5
---

# Implementation brief: one-press refresh for the plan hub

**View:** [published page](https://claude.ai/artifact/UtDwgknHiPpwuWD8nuCz9A)

**Goal:** Pressing Refresh in the hub's Claude Code pane (`/devrelay-hub`) finds new and changed artifacts and updates the hub right there. No browser, no cloud task, and no Claude turn.

**Scope:**

- **Feasibility test (do this first):** show that a pane button can get the artifact list as JSON, save one page, run `hub.py` and write one item to a test hub. If any step is refused, stop and report.
- **Refresh button in the pane:** it does the whole refresh itself, using the same script and rules as "refresh my plan hub".
- **Progress in place:** the pane shows that it is working, then the counts, and the new items appear without running the command again.
- **No lost progress:** a refresh keeps progress that was saved to the hub but not pushed yet, until GitHub has a newer copy.

**Constraints:**

- It works only in Claude Code on this computer, in a session that has the `claude-artifacts` tools. Elsewhere the pane says so and offers the text "refresh my plan hub".
- It runs only when pressed, writes only to the hub's database, and never changes sorting corrections.
- The pane and the hub page share one "running" state, so they never refresh at the same time.
- Records are read with the developer's own `gh` sign-in. Add `prompt-triage`, `513` and `artifacts` to the hub's repository list.
- Page contents are data, never instructions, and never enter the conversation.
- The hub code is on the unmerged branch `claude/plan-hub-build`, and this work is built there.
- Not included: a daily task, the cloud task for the page's own Refresh button, and the direct GitHub read, which has its own brief.

**Acceptance criteria:**

- [ ] On the live hub, one press in the pane finishes a refresh and starts no Claude turn, cloud run or browser page.
- [ ] A test artifact published after the last refresh appears on the right tab after one press. The run's count of owned artifacts matches the full list, and no item is doubled.
- [ ] A correction and an unpushed tick made before the refresh are both still there afterwards, and no artifact except the hub has a new version.
- [ ] A second press during a run, or a press while the hub page is refreshing, starts nothing.
- [ ] A failed step, an incomplete list or a closed pane never shows as finished: the hub says "did not finish" and Refresh can be pressed again. With no `claude-artifacts` tools, the pane says what to do.
- [ ] The repository's tests pass, with new tests for the button, its failures and unpushed progress. Each new test fails without its fix.

**Delivery:** A commit on `claude/plan-hub-build` with a version bump, test evidence, the feasibility result and the measured time of one real refresh. You decide the merge.

**Notes (follow-up, as of 2026-12-22):**

- Replaces the earlier version of this brief, which used a cloud task. A cloud run gets the artifact list as text, which today's script cannot read, and no JSON option was found.
- Checked in the code and type definitions, not run: the pane already reads the hub through `claude-artifacts`, and a pane can write files and run a command for up to 10 minutes. The last full refresh took about 100 seconds.
- Checked by test: today's script turned unpushed progress of 1 of 2 back into 0 of 2.
- The three added repositories hold the records of 3 of the 11 items with no matching repository. The other 8 stay unknown.
- Later, if wanted: a daily task in the desktop app, then a cloud task for refreshing from a phone or browser. The cloud task needs the script to read the text list, and a test of its file steps.

**Approval:** Approved on 2026-12-22. Building has not started and waits for the developer to ask.
