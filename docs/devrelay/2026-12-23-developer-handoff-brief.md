---
status: in-progress
branch: feat/developer-handoff
created: 2026-12-23
repo: shawn-sandy/devrelay-agent
artifact: 31071e30-7562-40bf-85fa-726df9715629
---

# Implementation brief: developer handoff and spec wording in briefs and blueprints

**View:** [published page](https://claude.ai/artifact/749CiW1Kuk4gxjX7QhhFaQ)

**Goal:** Every brief and blueprint sets apart the work only a person can do, so the developer knows what to do to start the project and what to do before it counts as finished. Today those tasks get buried or found mid-build. Both skills also say plainly that they are specs: a brief is the short spec, a blueprint the full spec.

**Scope:**

- **Developer handoff section** in both skills, with three checklists: **Before starting** (accounts, keys, access, paid plans, installs), **Before merging** (real-device or visual checks) and **After merge** (release steps, final sign-off).
- **Depth:** a brief gives each task one line. In a blueprint, each task says what to do, why the agent can't, which step it blocks, and how to confirm it.
- **Rules for the agent:** look for these tasks while planning, ask for the Before starting items before building, and if one isn't ready, build what doesn't need it, stop at the steps that do and say what is waiting. Tick one only when the developer confirms it in plain words, such as "keys are set up". A task found mid-build goes on the right checklist and the developer hears about it at once, with no new approval unless it changes the scope.
- **Everything that reads a brief or blueprint** recognizes the section: the checks, page views, build prompt, completion hook and Plan Hub show open developer tasks separately from the build progress, and Build Task and Build Team don't set `done` while one is open.
- **Spec wording:** each skill's description and opening lines, plus the README and usage guide, call a brief a short spec and a blueprint a full spec, and say when to use which. The README line that gives a "small spec" to Build Task and a "large spec" to Build Team is reworded to match.

**Constraints:**

- List a task only if the agent truly can't do it or isn't allowed to. Leave the section out when there are none.
- Extend the blueprint's existing "Prove a step before ticking it" rule; don't add a second one.
- When a brief becomes a blueprint, its developer tasks carry over word for word. They don't count toward the brief's size limit.
- Name the keys needed, never their values.
- Existing briefs and blueprints still pass unchanged, and the skills stay agent-agnostic.
- Keep the skill names and their current trigger phrases. A spec request that fits Build Task or Build Team still goes there.
- Not included: reminders, assigning tasks to people, or other changes to Build Task, Build Team and Plan Hub.

**Developer handoff:**

Before merging:

- [ ] In a Claude Code session with this branch's plugin, ask for a brief and a blueprint of a small project that needs an API key and a phone check, then a brief of one that needs neither. Start building the first with the key not ready. This proves the first three criteria, which need a live session.

**Acceptance criteria:**

- [ ] A sample project needing an API key and a phone check gets both tasks under the right checklist, in a brief and in a blueprint, and turning that brief into a blueprint keeps both word for word.
- [ ] A project with no developer-only work gets no section, and every existing record gives the same check result as before.
- [ ] With an open Before starting task, the agent asks for it, builds only the steps that don't need it, and reports which steps are waiting on it. A task found mid-build is added and reported the same way.
- [x] A record with an open developer task can't pass as `done`, whichever skill builds it, and the Plan Hub shows the task as waiting on the developer. The hook names open Before starting and Before merging tasks before a pull request or merge; open After merge tasks don't trigger that warning.
- [x] A developer reading only the two descriptions can tell that both are specs and which one is shorter, and the current trigger phrases still pick the right skill.
- [x] Both page views show the three checklists, the Python and browser checks agree, and the repository's tests pass with new tests for the section.

**Delivery:** One pull request with a version bump, changelog entry and test evidence. You decide the merge.

**Approval:** Approved by the developer on 2026-12-23. Building started the same day on the developer's go-ahead.
