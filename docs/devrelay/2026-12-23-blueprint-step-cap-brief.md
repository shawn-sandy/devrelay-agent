---
status: in-progress
branch: feat/blueprint-step-cap
artifact: cb69c576-78db-4472-b598-f4a78120d5bb
created: 2026-12-23
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Blueprint step cap

**View:** [published page](https://claude.ai/artifact/S7s3hFWcVordLQdxg6vV1L)

**Goal:** A blueprint stays short enough to follow and finish. Today there is no limit: a recent one ran to 16 steps, and the Plan Hub blueprint has 17. When one gets too long, the agent offers to split the work into linked parts.

**Scope:**
- **Flag long blueprints.** The check and the HTML view warn when a blueprint without lanes has more than 10 steps, or one with lanes has more than 4 lanes, not counting the final `lead` lane.
- **Fix long lanes first.** A lane with more than 6 steps gets a warning. The agent regroups it by what its steps are about: a step that belongs elsewhere moves, and two kinds of work become two lanes. A lane whose steps all belong together stays whole, with the reason noted.
- **Offer a split.** Before asking for approval, the agent says why in one line and proposes where to cut and what each part delivers. The developer decides. If they decline, the blueprint stays whole and size is not raised again.
- **Split into parts that stand alone.** Each part is its own blueprint within the limits, with its own objective, criteria and verification, and leaves the project working. Very long work can need more than two parts.
- **Link the parts.** Each part says which part it is and links to the others, in the markdown and the view. A later part names the one it waits for.

**Constraints:**
- Cut where the work reaches a finished, checkable state, never just at step 10.
- Related steps stay together. Cut between lanes, never through one, and never break up a lane just to reach a number.
- Every step, criterion and developer task lands in exactly one part, word for word. Checks on the whole result go in the last part.
- Never pass the limit by merging steps. A step still delivers one checkable thing.
- The split comes after the gap check, so this builds on version 0.11.0.
- Each limit is a warning, not an error. Existing blueprints stay valid and are never split.
- All parts are written and approved together. Before a later part is built, the agent checks it against what the earlier one delivered.
- Assumed: each part gets its own branch, pull request and issue.
- Non-goals: a setting to change the limits, and changes to briefs, Build Team or Plan Hub.

**Acceptance criteria:**
- [ ] Without lanes, 10 steps get no warning and 11 do. With lanes, 4 plus `lead` get none and 5 plus `lead` do. A lane of 7 steps gets one. Each shows in the check and the view, and the check still passes.
- [ ] A draft over the limit leads to one split offer before approval. Declining goes straight to approval and is not asked again.
- [ ] After a split, each part passes the check within the limits, and no step, criterion or developer task is lost, repeated or reworded. Lanes of related steps stay whole.
- [ ] Each part links to the others, and the links work in the view. Finishing part one does not mark part two as done.
- [ ] Existing blueprints check and render as before, apart from the new warning.
- [ ] New regression tests, the full suite and `validate_marketplace.py` pass, and one live run splits a real draft that is over a limit.

**Delivery:** One PR with the skill, format rules, check, view, tests, usage guide, changelog and version bump.

**Approval:** Approved 2026-12-23 after a gap check. The developer confirmed the limits and chose to write all parts up front.
