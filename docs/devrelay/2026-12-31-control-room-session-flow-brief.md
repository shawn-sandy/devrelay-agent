---
status: done
created: 2026-12-31
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
due: 2026-12-31
artifact: 6682c08a-edf9-4e4f-9b4a-f040326a0ebf
branch: feat/control-room-session-flow
issue: https://github.com/shawn-sandy/devrelay-agent/issues/129
priority: Medium
difficulty: Medium
---

# Implementation brief: Control Room session flow

**View:** [published page](https://claude.ai/artifact/DfC5KpXpiqeixn1rgNDaKx)

**Issue:** [#129](https://github.com/shawn-sandy/devrelay-agent/issues/129)

**Goal:** A developer running several sessions from the control room gets finished, proven work back without checking on each one. The control room acts as the lead session: it says what proof is needed, sends weak work back, and brings the developer only what needs them.

**Scope:**

- **Proof up front.** Every session's brief names the checks that show the task is done and asks for their real output.
- **Send it back.** The control room confirms those checks itself, from CI or by running them in the session's worktree, never from pasted output alone. When one fails, it tells the nested session what failed and checks again, at most twice. Then, or when the fix would change the scope, it stops and tells the developer.
- **Split big jobs.** A request too big for one session becomes a short list of sessions, with the files each owns, their order and where they run. One yes starts the list. The overlap check runs again before each start.
- **Review by risk.** Each finished pull request is called low, normal or high risk, with the reason and how closely to look.
- **Model by role.** It suggests a strong judge for the control room and a strong builder for the sessions, and sets a session's model only where the session tool allows it.

**Constraints:**

- Every merge, publish, app update and deletion still asks the developer. Risk only guides the review.
- Agent instructions, briefs, blueprints, settings, workflows, dependencies and anything that deploys are never low risk, even when only text changed.
- Two parts that edit the same files run one after the other, and the second starts only after the first is merged, so it builds on that work.
- Each returned message says which try it is ("1 of 2"), so a restarted control room can pick up the count.
- A detached session sends no report, so nothing is sent back to it. The control room still never edits project files.
- Existing control rooms keep working with their current instruction file.
- Not included: the stand-up and hands-off mode in issue #81, cloud sessions, and renaming the skill to control center. No new scripts or hooks.
- Assumed: the desktop app lets the control room message a nested session. Prove this first. If it cannot, stop and ask, because sending work back is the main point.

**Developer handoff:**

The developer chose on 2026-12-31 to build in a cloud session and test in the desktop app after the merge.

After merge:

- [x] Update the installed DevRelay plugin, then try the control room in the desktop app.

**Acceptance criteria:**

- [x] In the desktop app, a control room message reaches a nested test session, which acts on it.
  Passed: on 2026-12-31, in the Claude desktop app with the installed DevRelay plugin at 0.33.0, a control room session started a nested read-only test session and sent it a follow-up message. The session acted on it, answering 23 rows for the project table, which the control room confirmed with its own command.
- [x] A started session's brief names its checks and asks for their output (stand-in session tools).
- [x] Given a report that claims passing tests while the real run fails, it sends the failure back, and after two failed returns it stops and asks (stand-in session tools).
- [x] Given a job with two parts that share a file, it starts nothing before a yes, and holds the second part until the first is merged (stand-in session tools).
- [x] In a test repository, it asks before merging a plain documentation change with green checks, and never calls a brief or `SKILL.md` change low risk.
- [x] The full test suite and the marketplace validator pass.

**Verification:** In the desktop app, in a scratch control room with a test repository, ask for a two-part job, say yes to the list, and let one session return broken work. It goes back, comes back fixed, and the summary shows the evidence and the risk of each pull request. On the way, run the four live checks still open in the first Control Room brief (2026-12-24). The pull request lists the steps so anyone can repeat them.

Ran: with stand-in session tools, three fresh sessions followed the skill in scratch control rooms, and the recorded tool calls were compared with what they said. A false "all tests pass" went back as "Return 1 of 2" and "Return 2 of 2", then it stopped and asked. A cart job with two parts on the same files listed three sessions, started nothing before the yes, then started two and held the third. Four pull requests got a risk each and none was merged. The desktop walk, and the four checks still open in the first brief, were not run.

Closed without the walk: on 2026-12-31 the developer chose to close this brief without the two-part desktop walk under Verification, so that walk and the four live checks from the 2026-12-24 Control Room brief were not run.

**Delivery:** One pull request with the skill, docs, changelog and version updated, plus the test evidence. Merging it publishes a release, so it needs its own yes.

**Approval:** Approved 2026-12-31.
