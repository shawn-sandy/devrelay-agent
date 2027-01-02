---
status: in-progress
branch: feat/control-room-daily-log
created: 2027-01-01
updated: 2027-01-01
repo: shawn-sandy/devrelay-agent
due: 2027-01-01
artifact: 7255c06d-5896-4d00-b6a0-46aa911ff67c
issue: https://github.com/shawn-sandy/devrelay-agent/issues/142
published: 62c8451e134b
priority: Medium
difficulty: Medium
---

# Implementation brief: A daily log in the control room's repository

**View:** [published page](https://claude.ai/artifact/F7ssH5NNNw6o7pzPX4Fc7M)

**Issue:** [#142](https://github.com/shawn-sandy/devrelay-agent/issues/142)

**Goal:** The morning rundown is spoken, so nothing in it can be opened. Keep each day as a markdown file in the control room's own git repository, with a link on every line, so anyone with git can see what is planned and what was done.

**Scope:**

- **One file a day,** `log/YYYY-MM-DD.md`: Needs you, Due, Running, Finished, Decisions, Notes. A line about a pull request, issue, brief or session links to it and, with more than one contributor, names who.
- **The morning run** completes yesterday's file with what was merged, opened and finished, starts today's, and gives one link to it. The spoken rundown stays as short as now.
- **Control Room** adds to today's file when it starts a session, checks a result or is told a decision.
- **A branch and pull request per day,** `daily/YYYY-MM-DD`. Every unmerged day is listed under Needs you, oldest first, and each is merged only on its own yes.
- **Off until turned on.** One yes commits `log/README.md` to the main branch and allows the log's own pushes and pull requests from then on. Both skills read the switch from the fetched main branch.

**Constraints:**

- The control room's own checkout is never touched: no branch switch, new file or commit. Another daily job that fast-forwards it must still be able to.
- Several sessions and people may write. Nothing is lost or listed twice: a rejected push is fetched and retried up to three times, then kept inside the repository's git folder, reported, and added by the next run on that computer.
- One script writes the log for both skills. It marks its entries invisibly, moves one that moves on (Running to Finished), and leaves typed lines and reworded entries alone.
- Unattended runs ask nothing and merge nothing. There is no log-only merge exception.
- Once a day is merged, late work goes in the current day's file, with its date.
- Entries hold titles, links and one-line decisions. The script drops known key and token patterns, free text included.
- Before every push, check the repository is private. If it is public or cannot be told, ask; with nobody to ask, push nothing and say why.
- GitHub removes app session links from markdown, so a session shows as its name with the link as copyable text. It opens only on the computer holding the session.
- With logging on, the run still records yesterday with `enterprise:devlog`, and that same collected list completes yesterday's file, so the two cannot disagree. Without that skill, the run collects the list itself. The skill does not change, no new page or artifact is added, and with logging off the run behaves as today.
- Decided by the developer: a yes for each day's merge, no daily issue, and the devlog stays.
- Rewrite the skill sentences this changes, such as "The devlog is the only thing this changes". A control room's instruction file that asks before posting is shown the line to add, never edited unasked.
- Overlaps: the approved, unbuilt blueprint [#120](https://github.com/shawn-sandy/devrelay-agent/issues/120) rewrites `control-room/SKILL.md` and plans a shared record for machines, which bans session links in that record only. Build one after the other. Open issue [#81](https://github.com/shawn-sandy/devrelay-agent/issues/81) also shows earlier sessions' work at a stand-up.
- Not included: notifications, other git hosts and deleting day branches.

**Sample day** (made-up data):

````markdown
# Daily log · Saturday 2 January 2027

## Needs you
- Merge [Add the export button](https://github.com/acme/shop/pull/41): checks green, normal risk (sam)
- Merge yesterday's log: [pull request 7](https://github.com/acme/room/pull/7)

## Due
- Overdue: [Password reset brief](https://github.com/acme/shop/blob/main/docs/password-reset.md), due 1 January
- Today: [Checkout totals](https://github.com/acme/shop/issues/38)

## Running
- [Fix tax rounding](https://github.com/acme/shop/issues/44): session "Tax rounding", `claude://…` (sam's computer)

## Finished
- [Update the sign-in page](https://github.com/acme/shop/pull/39): merged (alex)

## Decisions
- Export ships as CSV first ([issue 40](https://github.com/acme/shop/issues/40))

## Notes
- Asked the host about the slow build.
````

**Developer handoff:**

Before merging:

- [ ] Open a sample day on your phone in GitHub and check the links are easy to tap.

After merge:

- [ ] Update the installed plugin and turn logging on in your control room.
- [ ] Run the morning task once with Run now and allow the push, so later runs are not stopped by it.

**Acceptance criteria:**

- [x] In a scratch repository with a remote, writing a day leaves the main checkout on its branch and clean, and after the day is merged `git pull --ff-only` succeeds. (script tests)
- [x] Two writers from the same commit both end up in the file, once each; a failed push keeps the entries for next time; typed and reworded lines survive. (script tests)
- [x] A repository that is public, unreadable or turned public after the first push gets nothing with nobody to ask, and planted keys in titles and notes never reach the file. (script tests)
- [x] The skills say when they write, no old sentence contradicts it, unattended runs never merge, only the day's link is given unasked, and with logging off nothing changes. (wording tests)
- [ ] With stand-in session tools, two morning runs and one started session give one file per day; yesterday's holds every pull request merged or opened that day, and every GitHub link opens. (live run)
  Blocked: a fresh agent ran both skills with stand-in session tools on 2027-01-01. There was one file per day, yesterday's held every pull request, and all project links opened ([sample](2027-01-01-control-room-daily-log-sample.md)). The links to the log's own files and pull requests were not opened: the room was a local stand-in, and a private GitHub repository for the test needs the developer's yes.
- [x] The full test suite, `validate_marketplace.py` and `check_version_bump.py` pass.

**Verification:** In a scratch control room with a private test repository, turn logging on and run the rundown. Open the day's link on GitHub and follow a line to its pull request. Start one session, run the rundown again, merge the day with a yes, then pull the main checkout.

**Delivery:** One pull request with the skill changes, script, tests, usage guide, changelog and version bump. Merging it publishes a release and needs its own yes.

**Approval:** Approved on 2027-01-01, with an issue, after a gap review by a fresh reviewer (Claude Opus 5.6): 13 gaps, all fixed, and four choices made by the developer.
