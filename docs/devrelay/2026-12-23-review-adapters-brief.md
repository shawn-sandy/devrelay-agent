---
status: in-progress
branch: feat/review-adapters
artifact: b259c572-0f3c-4ee5-9441-64734c80e1c3
published: a918611287f9
created: 2026-12-23
updated: 2026-12-23
repo: shawn-sandy/devrelay-agent
issue: https://github.com/shawn-sandy/devrelay-agent/issues/67
priority: Medium
---

# Implementation brief: Spec review on any agent

**View:** [published page](https://claude.ai/artifact/P2N4KYA2C3cvQ68Gp7Rnjk)

**Issue:** [#67](https://github.com/shawn-sandy/devrelay-agent/issues/67)

**Goal:** The spec review works the same way in ChatGPT, Codex and any other agent as it does in Claude: a fresh, strong reviewer, one report, and a session that fixes the blockers. Today the shared rules name only Claude's models and settings, so other agents have to guess.

**Scope:**
- **Keep the shared rules neutral.** `spec-review.md` keeps the question, the reviewer's instructions, the report and the hand-back. Every model name and host setting moves out of it.
- **Use the adapters that exist.** Claude, ChatGPT and other agents each have an adapter in the blueprint skill. Each gains a "Reviewing a pull request" section with four answers: how to start a fresh reviewer, which model to ask for, the minimum model, and what to do without one.
- **ChatGPT and Codex.** Ask for one new subagent by name, with no copy of the conversation, on GPT Astra. The minimum is GPT-6.2 Sol or newer.
- **Any other agent.** Ask for the strongest model the host offers. With no minimum to name, the session carries on: it says which model ran and that a clean report from a weaker model means less, then fixes blockers and asks about the rest as usual.
- **Add a fallback that stays fresh.** Without subagents, offer three choices: paste a ready-made prompt into a new session, review in this session with a warning, or skip.

**Constraints:**
- Claude's behavior does not change: same minimum, same question, same report.
- The report format is the same everywhere, so the hand-back does not depend on who reviewed.
- The four skills still point to the one shared reference, and still name no model.
- A Codex subagent shares the session's permissions, so it cannot be locked to read-only. The session compares the working tree before and after the review, and reports any change instead of keeping it.
- Model names go stale, so each adapter names its models in one place, with the date they were checked.
- Depends on pull request #65. Build this on a new branch after it merges.
- Non-goals: one vendor's agent reviewing another's work, shipping custom agent files, and changing how Build Team picks models.

**Acceptance criteria:**
- [x] `spec-review.md` names no model or host setting, and each of the three adapters answers the same four questions.
- [ ] In Codex, a yes on a pull request that builds a brief starts one new subagent on Astra, or on Sol when Astra is not available. The report starts with the model it ran on.
- [x] On a plan with neither model, the developer is told and offered the three choices. No weaker model reviews without a warning. (Simulated only: no real plan without both models was tried.)
- [x] On an agent with no subagents, the prompt pasted into a new session returns a report that the first session can act on without changes. With no known minimum, the session names the model and carries on without stopping to ask.
- [x] A reviewer that edits a file is caught: the session says what changed and does not commit it.
- [x] New regression tests fail before the change and pass after; the existing spec review tests, the full suite and `validate_marketplace.py` pass.

**Developer handoff:**

Before merging:

- [ ] Run the review once in Codex or the ChatGPT desktop app, on a plan that has Astra or Sol, and confirm the report. The agent building this may not have access to ChatGPT.

**Delivery:** One pull request with the shared reference, the three adapters, tests, usage guide, changelog and version bump.

**Approval:** Approved 2026-12-23 after a gap check. The developer chose Astra with Sol as the minimum on ChatGPT, and that the session carries on when an agent has no known minimum.
