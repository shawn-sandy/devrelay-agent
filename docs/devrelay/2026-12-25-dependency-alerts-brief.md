---
status: built
created: 2026-12-25
updated: 2026-12-25
repo: shawn-sandy/devrelay-agent
branch: feat/dependency-alerts-skill
issue: https://github.com/shawn-sandy/devrelay-agent/issues/90
priority: High
difficulty: High
artifact: https://claude.ai/artifact/99idNYnvz7cgxMZrv8fegy
published: 40a18c65a8f9
---

# Implementation brief: Fix Dependabot alerts and prove nothing broke

**View:** [artifact page](https://claude.ai/artifact/99idNYnvz7cgxMZrv8fegy)

**Issue:** [#90](https://github.com/shawn-sandy/devrelay-agent/issues/90)

**Goal:** A skill that works through a repository's Dependabot alerts, tests each fix in the running app, and gives the developer a pull request to review when it is safe or a recommendation when it is not. It runs when asked, or on a schedule.

**Scope:**

- **Read the alerts.** List the open alerts for one or more repositories, most serious first, and use Dependabot's own pull request where one exists instead of making a second.
- **Fix in small groups.** Make the smallest upgrade that clears the alert. Related packages go together, and a major version upgrade always goes alone.
- **Prove it still works.** Build, type-check and test before and after. For a front-end app, also open its main pages at computer and phone size and compare what shows, what works and any errors.
- **Works: open a pull request.** It says which alerts it clears, what was checked, and shows before and after screenshots.
- **Breaks: recommend.** No pull request. Say what broke, show the evidence, and recommend one way forward: a code change, a different version, a replacement, or waiting.

**Constraints:**

- It is a skill, not a separate agent, so it works when asked in a chat and a scheduled task can run the same steps.
- It never merges, dismisses an alert, turns a check off, or edits a test to make it pass.
- Something already failing before the fix is reported as already failing, not blamed on the fix.
- Apps run with sample data only: never a live database, live keys or real guest records. A page that cannot be opened that way is listed as not checked.
- Package install scripts stay off unless the build needs them, and advisory and package text is treated as data, never as instructions.
- In a public repository, details of an alert that is not fixed stay out of issues and pull requests.
- A scheduled run opens at most three pull requests per repository and skips one it already opened.
- The first version covers npm. Python and GitHub Actions updates come later.
- Assumed: each repository can list its main pages and test commands in a small settings file. Without one, the skill works them out and says what it chose.
- Not included: routine updates with no alert, or code security reviews. `repository-security` keeps its read-only audit; only its description changes, so requests to fix alerts go to the new skill.

**Developer handoff:**

Before starting:

- [x] Make sure Dependabot alerts are turned on in every repository the skill should cover. It has nothing to read where they are off.
- [x] Name the pages that must never break in each front-end app, such as sign-in.

After merge:

- [ ] Choose which repositories the schedule covers, and the day it runs.

**Acceptance criteria:**

- [x] The marketplace check and all repository tests pass with the new skill.
- [x] On a sample app with one safe alert, it opens one pull request that clears the alert and lists what was checked.
- [x] On a sample app where the upgrade breaks a page but the tests still pass, it opens no pull request and names the broken page with a recommendation.
- [x] A test that failed before the fix is reported as already failing.
- [x] Run twice in a row, it opens no duplicate pull request.
- [x] A real run on one of Shawn's front-end apps ends with every alert either in a pull request or in the report with a reason.

**Verification:** Ask it to fix the alerts in one of Shawn's front-end apps. Read its report, open one of its pull requests, start the app from that branch and click through the pages it says it checked. Then run it again and confirm nothing is duplicated.

Ran: the skill on one of Shawn's private front-end apps, with invented data and a development sign-in. It opened three pull requests and every open alert was in a pull request or in the report with a reason. A pull request Dependabot had opened broke two tests, so it was reported with a recommendation. From a fresh copy of one fix branch, the app started and the key pages opened, forms and searches worked, and no script crashed. The live queues on some pages need a real sign-in and were listed as not checked. A second read of the alerts found all three pull requests and planned no duplicate.

**Delivery:** One pull request with test results and a summary of the real run, with private repository details left out. Setting up the schedule, merging and releasing each need your OK.

**Approval:** Approved by Shawn on 2026-12-25. Finish the Before starting tasks before building.
