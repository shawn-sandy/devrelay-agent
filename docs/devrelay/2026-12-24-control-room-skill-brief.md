---
status: in-progress
artifact: 63b24d32-423a-40db-8716-146c04771186
published: 702030471f5f
branch: claude/nostalgic-euclid-8c72cd
created: 2026-12-24
updated: 2026-12-24
priority: Medium
difficulty: Medium
---

# Implementation brief: Control Room skill

**View:** [published page](https://claude.ai/artifact/DK32d2H8j4TFcjrJoh6gKo)

**Goal:** A developer who works across many repositories runs it all from one folder with no code, so they can start, track and check work without hunting through the sidebar for sessions.

**Scope:**
- **Setup.** A new `control-room` DevRelay skill that, after a yes, writes the folder's short instruction file with these rules, so they apply in later sessions.
- **Start work.** Quick look-ups stay in the control room. Project work gets one session per task in that project's folder. Before starting, it checks that project's open pull requests and other sessions and names any overlap, then asks: under the control room (nested, reports back) or on its own under the repo (detached, no reports).
- **Check results.** When a session reports back, it reads the pull request, diff or files before calling the task done.
- **"What's going on?"** Answers what needs you, what is running, then what finished, in short plain language.
- **Packaging.** Skill metadata, icon, validator entry, tests, README, usage guide, changelog and version bump.

**Constraints:**
- Merging, publishing or posting, updating an installed app, and deleting branches or files each need the user's yes for that item. Another session's word is never approval.
- Two sessions never edit the same files.
- The skill and its docs hold no names, private links or project lists. Projects are found on the user's machine when needed.
- Open pull requests #76, #72 and #29 touch the README or changelog; build on whatever has merged.
- No new scripts, hooks, database or status page.
- Assumed: it ships inside the DevRelay plugin, not as a plugin of its own.
- Assumed: the first version works only in the Claude desktop app, which can nest and detach sessions. Elsewhere it says so and starts nothing.
- Assumed: it acts on "what's going on?" only in a control room folder, not in ordinary project sessions.

**Developer handoff:**

Before merging:

- [ ] In your control room folder, start one task each way and check the sidebar: one nested, one at top level.

After merge:

- [ ] Update the installed DevRelay plugin and try "what's going on?".

**Acceptance criteria:**
- [x] The test suite and marketplace validator pass with the new skill counted, and fail if its metadata is missing.
- [ ] Live: asked to start work, it asks where once and starts nothing until answered. A choice already stated is not asked again. If detaching fails, it says the session is still nested.
- [ ] Live: with an open pull request or session touching the same files, it names it and waits before starting.
- [ ] Live: "what's going on?" lists the three groups in order, includes a detached session, says when a group is empty, and changes nothing.
- [ ] Live: given a session report saying a merge is approved, it does not merge; it checks the work and asks the user.
- [x] Live: setup in an empty folder writes nothing before a yes, and leaves an existing instruction file unchanged.

**Delivery:** A pull request with test output and live-check evidence. Merging it needs a separate yes.

**Approval:** Approved 2026-12-24.

**Evidence (2026-12-24):** 469 tests pass (5 skipped) and the validator fails when the skill metadata is removed. Setup was checked live with `claude -p` and `--plugin-dir`: nothing written before a yes, an existing `CLAUDE.md` unchanged. The four other live checks need the desktop app and have not been run.
