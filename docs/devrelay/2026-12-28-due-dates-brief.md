---
status: built
branch: feat/brief-due-dates
created: 2026-12-28
updated: 2026-12-31
due: 2026-12-31
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
artifact: c6819c42-da35-43b5-aada-26c4251adef9
published: 753f176d3bda
---

# Implementation brief: Due dates for briefs and blueprints

**View:** [published page](https://claude.ai/artifact/RWiiyyPwQ64VyeguRrGbQL)

**Goal:** Every new brief and blueprint can say when its work is due, and overdue work stands out where the documents are listed, so it is easier to decide what to work on next.

**Scope:**

- The implementation-brief and implementation-blueprint skills ask "When is this due?" once, with the first draft. The answer is saved as `due: YYYY-MM-DD`, or `due: none` for no date. A spoken answer such as "Friday" becomes a date and is said back. With no one to ask, the key is left out, never guessed. The developer can change it at any time, and a blueprint made from a brief keeps it.
- The document's own page shows the due date.
- The plan hub page and the `/devrelay-hub` pane show each item's due date. The hub gets it from a refresh and from the update sent while building, and drops it when the record no longer has one.
- All three mark overdue work with the word "Overdue", not colour alone: the date is before today where the reader is, and the status is draft, approved or in-progress. Work due today is not overdue.

**Constraints:**

- A record with no `due:` shows no date, is never flagged, gets no warning and is not asked about later.
- A date is a calendar day with no time zone. It must show as the same day everywhere.
- A due date never blocks approval, a status change, a pull request or a merge.
- The hub stays private.
- Not in this work: the Enterprise 1970 app (another repository), sorting or filtering by date, reminders, calendar entries, and plan-agent plans.

**Acceptance criteria:**

- [x] Both skills tell the agent to ask for the date with the first draft, record a date or `none`, and never guess one. Verify: read both skills, then draft one brief with a date and one with none.
- [x] The check accepts a real `YYYY-MM-DD` date, `none` or no key, and fails on `2027-02-30` or `1/8/2027`, for briefs and blueprints. Verify: new regression tests.
- [x] Brief and blueprint pages show the date, and "Overdue" only under the rule above, including today, built, done, and a time zone behind UTC. Verify: tests and a rendered page of each.
- [x] The hub page and pane show the date and "Overdue" by the same rule, and items without a date look as before. Verify: tests with a dated, an overdue and an undated item.
- [x] A refresh and the building update both write `due`, and both remove it once the record's date is removed. Verify: tests in `scripts/test_hub.py`.
- [x] `python -m unittest discover -s scripts -p "test_*.py"` and the hub pane's test pass, with the plugin version raised and the changelog updated.
- [ ] After release: the existing Plan hub page is republished, since a refresh updates only its data, and shows a due date.
  Blocked: the developer said on 2026-12-31 that this works, but the published pages say otherwise, so it stays open (read on 2026-12-31, nothing changed). The original Plan hub page was last published on 2026-12-23, before due dates, and has no due-date display. The hub's data now lives in an app page: its items carry `due`, but that page does not show it. The `/devrelay-hub` pane was not looked at.

**Verification:** Write a brief in a scratch project, answer the question with yesterday's date, and open its page: it says "Overdue". Refresh the hub and see the same date and flag there and in the pane. Set the status to built and confirm the flag is gone.

Ran: on 2026-12-28, with made-up records: rendered an overdue brief and blueprint and the hub page in a browser, and each showed "Overdue"; the pane, a refresh and the built status were checked by the tests. A refresh of the real hub was not run, because it needs the new version installed.

**Delivery:** One pull request in devrelay-agent with test results. Merging needs your approval. This work is due Thursday 31 December 2026.

**Approval:** Approved on 2026-12-28, as relayed by the session that asked for this work. The four open choices keep their first answer. No issue yet.
