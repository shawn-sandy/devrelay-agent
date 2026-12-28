---
created: 2026-12-28
repo: shawn-sandy/devrelay-agent
---

# Trial: shorter plans compared with the originals

Run on 2026-12-28 for [Plans that guide instead of instruct](2026-12-28-goal-first-plans-brief.md) ([#102](https://github.com/shawn-sandy/devrelay-agent/issues/102)).

**Result:** builds from the shorter plans passed every check in the original plans, on both models. The shorter plans are quicker to read. They did not make building cheaper.

## Method

- **Plans:** two finished DevRelay plans, each rewritten with the new rule. The brief is "Blueprint pages follow the same copy rules as briefs". From the blueprint "A setup form for any skill you share", only steps 1 to 4 of the `manage` lane were built. Read them side by side: [original brief](goal-first-trial/brief-original.md), [shorter brief](goal-first-trial/brief-shorter.md), [original blueprint](goal-first-trial/blueprint-original.md), [shorter blueprint](goal-first-trial/blueprint-shorter.md).
- **Builds:** six fresh sessions, each in its own copy of the code from before that work, with no history. Their commands were searched afterwards: none opened another copy of the repository, an installed skill or the web.
- **Judging:** two other sessions ran their own checks on unlabelled copies, without knowing which plan each came from.

## Results

| Build | Plan words | Original checks passed | Blind ranking | Tokens |
| --- | --- | --- | --- | --- |
| Brief, original, Opus | 727 | 6 of 6 | 2nd | 290,532 |
| Brief, shorter, Opus | 643 | 6 of 6 | 1st | 291,262 |
| Brief, original, Sonnet | 727 | 6 of 6 | 4th | 243,572 |
| Brief, shorter, Sonnet | 643 | 6 of 6 | 3rd | 262,438 |
| Blueprint steps, original, Opus | 2,981 | 4 of 4 | 1st, slightly | 204,228 |
| Blueprint steps, shorter, Opus | 2,362 | 4 of 4 | 2nd | 214,515 |

Every difference between neighbors was slight. The builds took 20 to 33 minutes, but they shared one small computer, so their times are not compared.

- **Brief:** with each model, the shorter plan's build ranked just above the original's. Both Sonnet builds missed one rare case, a code block in Previews outside a preview item.
- **Blueprint:** the original plan's build had fewer small bugs in unusual input, such as a 400-digit number. The shorter plan's build also had to guess two file names that another lane relies on. It guessed right. The rule now says to keep such names.

## What trimming lost at first

The first trimmed versions were too short. A separate reviewer found 3 losses in the brief and 17 in the blueprint, including a whole piece of work, several test conditions and the reasons for four decisions. The important ones were put back before the builds, and a second reviewer then found every decision, limit, check and developer task in both. That reviewer also missed one small deliverable outside the steps built, the skills' icon and listing files. It is back in the shorter blueprint.

So the trim now ends with a comparison against the draft before it.

## The finished skills on two new requests

One fresh session wrote a brief and a blueprint for new requests with the changed skills.

| Plan | Before the trim | After | Reminder after |
| --- | --- | --- | --- |
| Brief | 699 words | 546 | None |
| Blueprint | 2,164 words, 8 steps over 60 | 1,772 | None |

## Limits

- Six builds are a small sample, and slight differences can be chance.
- The rewritten plans were still over the reminder limits, because they had to keep everything the originals decided.
- The original brief was already mostly about results, so its two versions are close.
- The whole blueprint was not built, and nothing was tried in ChatGPT.
