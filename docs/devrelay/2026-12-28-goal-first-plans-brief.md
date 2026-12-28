---
status: built
branch: docs/goal-first-plans
created: 2026-12-28
updated: 2026-12-28
repo: shawn-sandy/devrelay-agent
priority: Medium
difficulty: Medium
issue: https://github.com/shawn-sandy/devrelay-agent/issues/102
artifact: 5uZSx89zHXDShvfSaNS4Aw
published: ea0786044eaa
---

# Implementation brief: Plans that guide instead of instruct

**View:** [published page](https://claude.ai/artifact/5uZSx89zHXDShvfSaNS4Aw)

**Issue:** [#102](https://github.com/shawn-sandy/devrelay-agent/issues/102)

**Changed after the merge, by Shawn on 2026-12-28:** briefs keep everything below. Blueprints went back to their full detail, with no trim, length reminder or result-only steps, because their shorter versions did not build better. See [the trial record](2026-12-28-goal-first-plans-trial.md).

**Goal:** A brief or blueprint tells Claude the result, the decisions, the limits and how to prove it, then leaves the method to Claude. Plans get shorter, and the builds are at least as good.

**Scope:**

- One writing rule that both skills share: keep a detail only if a capable builder who reads the code would otherwise get it wrong. The two lists below apply it.
- Blueprint steps that name a result. `Why:` and `Verify:` stay. The method appears only when you chose it, a test showed it matters, or another part of the build depends on it.
- A trim after the gap check, in both skills. Claude cuts what fails the rule and tells you in one line what went.
- A length reminder that never blocks approval. For a brief: over 600 words. For a blueprint: over 2,000 words in total, or over 60 in one step.
- A trial of old and new plans before the change is merged, so you can see how it feels.

**Constraints:**

- A decision you made is never trimmed. If unsure, it stays.
- Exact detail stays where a mistake is costly: security, data, money, releases, shared file formats, and which lane owns which files.
- Steps stay in order when the order matters. A lane meant for a smaller model may keep more detail.
- Existing plans get no new warnings.
- Not included: rewriting old plans, or shortening the rest of the skills' own instructions.

**What stays:**

- Your decisions, hard limits and test findings, each with its reason.
- Build checks and Verification.
- Your own tasks: before starting, before merging and after merge.

Their wording can get shorter, but none is dropped.

**What goes:**

- Step-by-step methods and file-by-file instructions.
- Code snippets you did not choose.
- Long background, and anything said in more than one place.

**Example**, from step 5 of the OnCam 1 blueprint:

- **Now:** "Draw the host in `src/scenes.ts` and `src/render.ts`: full frame for `host`, and for `split` the scene in a top panel of about 38% with the host below."
- **New:** "Show the host full frame, or below the scene in a split, with the scene in about the top 38%."

**Why now:**

- Your briefs grew from about 320 words to about 790 in one week (medians). The skill asks for 150 to 350, but its check only counts lines and items.
- Anthropic says to [prefer general instructions over prescriptive steps](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/claude-prompting-best-practices), and that skills made for older models are [often too prescriptive for Claude Fable 5](https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-fable-5). That is about prompts and skills, not plans, so the trial decides.

**Developer handoff:**

Before merging:

- [ ] Read both versions of the trial plans and their results, and say whether the new style ships.

**Acceptance criteria:**

- [x] **Brief trial:** one finished DevRelay brief is rewritten the new way. Fresh sessions build both versions from the code before that work, on Opus and on Sonnet, without seeing the finished work. On each, the new version passes at least as many of the original checks.
- [x] **Blueprint trial:** the same comparison passes for one phase or lane of a finished blueprint, on Opus.
- [x] Both rewrites keep every decision, limit, check and developer task from the original, confirmed by a separate reviewer.
- [x] Tests show the length reminder appears for a long new brief, blueprint and step, stays quiet for older records, and never fails the check.
- [x] The full test suite and `validate_marketplace.py` pass.

**Verification:** In a new session, ask for a brief and then a blueprint for two real requests. Each says what it trimmed and passes its check with no length reminder.

Ran: one fresh session wrote a brief and a blueprint for two new DevRelay requests with the changed skills. It said what it trimmed for each, and both passed their check with no reminder: the brief went from 699 to 546 words and the blueprint from 2,164 to 1,772. The trial results are in [the trial record](2026-12-28-goal-first-plans-trial.md).

**Delivery:** One pull request to DevRelay with the trial results: checks passed, tokens and time for each build. If the new style loses, it is not merged. Merging and releasing each need your yes.

**Approval:** Approved by Shawn on 2026-12-28.
