---
status: in-progress
created: 2026-12-23
updated: 2026-12-23
repo: shawn-sandy/devrelay-agent
branch: feat/hub-pane-style
artifact: f53428ee-be8b-4bb2-a144-8c2944bd5d8b
published: cf13a75cb053
---

# Implementation brief: Cleaner DevRelay hub pane

**View:** [published page](https://claude.ai/artifact/XHAu5QN1FdyyUsQixMrBvS)

**Goal:** Make the `/devrelay-hub` pane in Claude Code easy to scan. Today every item takes three to five lines with the same weight, its buttons repeat all the way down, and titles run into each other.

**Scope:**

- **Compact list:** each item is a one-line title, cut with an ellipsis when it is too long, and one dim line under it. A blank line separates items.
- **Quieter details:** the dim line shows status, project and date, and leaves out the document kind that the open tab already names. The board and its search results still show the kind.
- **Actions on demand:** pressing an item opens it in place with its full title and its Open, Build, Approve and Refine buttons. One item is open at a time, and pressing it again closes it.
- **Calm header:** search, tabs, one status line and Refresh with the full page link on one row. The header stays in place while the list scrolls.
- **Color with a job:** accent marks the current tab, warning marks "needs review" and "waiting on you", and everything else is plain or dim.

**Constraints:**

- Change only how the pane looks and opens items. The hub's data, refresh, corrections, request texts and the rule for which buttons a status gets stay the same.
- Use only the pane's own components and theme colors, so light and dark themes both work. Status is always written as a word, never shown by color alone.
- Everything works from the keyboard, and pressing an action still fills the prompt box and sends nothing.
- It must run on the Claude Code version that CI pins.
- Not included: the hub's web page, new filters, sorting or new data.
- Assumed: "this UI" means the Claude Code pane in the screenshot, not the hub's web page.
- Decided by the developer: actions stay hidden until an item is opened, at the cost of one extra press.

**Developer handoff:**

Before merging:

- [ ] Open `/devrelay-hub` in a real terminal, in a light and a dark theme, and confirm it looks clean.

**Acceptance criteria:**

- [x] A closed item draws one title line and one detail line at 40 and at 80 columns, with a long title and with no project. "Needs review" and "waiting on you" fit on the detail line.
- [x] Pressing an item shows its full title and exactly the buttons its status allows today; opening another closes the first. Changing tab or searching closes it.
- [x] The search box, tabs and Refresh stay visible while a list of 90 items scrolls.
- [x] The loading, empty, no match, no hub, unreachable and refreshing messages all still show.
- [x] By keyboard alone, a person can reach a tab, open an item and press Refine, and the prompt box is filled with the same text as today.
- [x] New pane tests cover the points above, and every existing repository check passes.

**Delivery:** Working changes in `plugins/devrelay/hooks/register.tsx` with its tests, before and after screenshots, a changelog line, and a pull request once the developer says so.

**Approval:** Approved by the developer on 2026-12-23.
