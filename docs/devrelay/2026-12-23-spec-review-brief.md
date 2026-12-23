---
status: in-progress
branch: feat/spec-review
artifact: 80890cc5-0675-45ec-a311-5282e23001ee
published: 1cebb68e8aaf
created: 2026-12-23
updated: 2026-12-23
repo: shawn-sandy/devrelay-agent
issue: https://github.com/shawn-sandy/devrelay-agent/issues/63
priority: Medium
---

# Implementation brief: Spec review after the pull request opens

**View:** [published page](https://claude.ai/artifact/GsaiqQmFrSj4oT7ANLVszD)

**Issue:** [#63](https://github.com/shawn-sandy/devrelay-agent/issues/63)

**Goal:** When a pull request that builds a brief or blueprint opens, the developer can have a fresh, strong model check the work against its spec. It catches what the session that did the building no longer sees, before the merge.

**Scope:**
- **Offer it once.** After the pull request opens, ask one question: "Review this pull request against its spec?" A no is final for that pull request.
- **Review in a subagent.** It starts fresh with only the spec, the diff, the pull request's description and the repository's rules, and treats the description as claims to check. It changes nothing and asks nothing; anything unclear goes in its report as an open question.
- **Set a model floor.** The reviewer runs on Opus 5.6 or newer, or Fable, whatever model the session uses.
- **Report in one shape.** Each finding is a blocker, a suggestion or an open question, and names the spec line and the file it is about. "No findings" is a valid result.
- **Hand back to the session.** The session's own model checks each finding, fixes the real blockers, and brings the rest to the developer one at a time.

**Constraints:**
- A blocker is an acceptance criterion or scope item that is missing, wrong or ticked without evidence, or a constraint that is broken.
- One review round per pull request, unless the developer asks for another. Blocker fixes go up in one push, so checks rerun once.
- The approved spec is never changed to match the code without the developer's yes.
- The rules live in one shared reference used by both spec skills, Build Task and Build Team. The skills name no model; the reference asks for the strongest tier and gives the Claude floor as its host example.
- On Claude Code a subagent is requested by family (`opus`, `fable`), not by version, and a family name can point to an older model. So the report starts with the model the reviewer says it is running on. If that is below the floor, or it cannot tell, treat the floor as not met.
- If the host has no subagents or cannot meet the floor, say so and offer to skip or review in the session. A review in the session follows the same rules: it fixes the blockers and asks about the rest. Never use a weaker model silently.
- With no one to ask, skip the review and say so in the final report.
- The review checks the work against the spec only. General code bugs stay with the repository's own code review.
- Non-goals: blocking a merge and reviewing pull requests that have no spec.

**Acceptance criteria:**
- [x] Opening a pull request that builds a brief, and one that builds a blueprint, each brings the question once. Later pushes, a no, or a pull request with no spec bring none.
- [ ] With the session on a lighter model, a yes starts a subagent requested on Opus or Fable, the report starts with the model it ran on, and the session's model does not change. A model below the floor, or one it cannot name, brings the warning and the offer to skip or review in the session.
- [x] On a test pull request with one unmet criterion, one minor issue and one ambiguous spec line, the report lists them as a blocker, a suggestion and an open question. The subagent asks nothing and edits no files.
- [x] The session fixes only the blocker, in one push, and asks about the other two one at a time. No second review starts.
- [x] With no subagents or no model that meets the floor, the developer is told and offered a review in the session, which may fix blockers. When the review is skipped or fails, or there is no one to ask, that is reported and the pull request is left as it was.
- [x] New regression tests fail before the change and pass after; the full suite and `validate_marketplace.py` pass.

**Delivery:** One pull request with the shared reference, the skill updates, tests, usage guide, changelog and version bump, plus evidence from one live run on a test pull request.

**Approval:** Approved 2026-12-23 after a gap check. The developer chose a spec-only review, and on 2026-12-23 agreed that the reviewer also gets the pull request's description.
