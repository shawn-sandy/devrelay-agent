---
created: 2026-12-19
repo: shawn-sandy/devrelay-agent
---

# Eval: implementation-blueprint compared with Agentics implementation-plan

Run on 2026-12-19 for acceptance criterion 6 of the [implementation brief](2026-12-19-implementation-blueprint-brief.md).

## Method

- **Requests:** five real planning requests against `shawn-sandy/devrelay-agent` (zip packaging per skill, a prototype skill for the build family, a CI size check for `SKILL.md`, automatic skill discovery in the validator) and against the Agentics plan-agent plugin (title search in the plans gallery).
- **Generation:** the old and the new skill each wrote all five plans in one agent run, on the same model (Claude Sonnet 5.5), with the same rules: read the repositories only, ask no questions, and write only the markdown spec.
- **Judging:** a different model (Claude Opus 5.5) compared each pair blind. The pairs were split between slots A and B and stripped of front matter and section-name differences that would reveal which skill wrote them. The judge scored seven criteria from 1 to 5 (objective, steps, acceptance criteria, accuracy against the repository, scope, structure and handoff readiness) and spot-checked at least three facts per plan in the repositories.
- **Cost:** the agent run's total tokens, which include exploring the repositories as well as reading the skill.

## Results

| Case | Old score | New score | Preferred |
| --- | --- | --- | --- |
| 1. Zip packaging | 32 | 31 | Old (narrow) |
| 2. Prototype skill | 27 | 33 | New |
| 3. SKILL.md size check | 34 | 34 | Tie |
| 4. Gallery title search | 35 | 32 | Old |
| 5. Automatic skill discovery | 31 | 35 | New |
| **Total** | **159** | **165** | 2 each, 1 tie |

| Run | Tokens | Tool calls | Time |
| --- | --- | --- | --- |
| Old skill, five plans | 200,680 | 22 | 4 min 30 s |
| New skill, five plans | 166,794 | 25 | 4 min 3 s |

The new skill matched the old one's plan quality (165 to 159, within noise for five cases) at about 17% fewer tokens. Its instructions are about 7 KB against the old skill's 47 KB `SKILL.md` plus up to 58 KB of guidelines. All five new plans passed `blueprint.py check`, and so did all five old ones, which confirms that existing plan-agent specs still open in the new view.

## What the judge found, and what changed

- **Case 1:** the new plan split the work into lanes that each waited for the one before, so nothing could run in parallel. The lanes guide already advised against this. The check now gives a `lane-serial` warning in both the Python helper and the browser view, and that plan now triggers it. The eval was not rerun after this change.
- **Case 4:** the new plan opened with a manual browser check and did not say how its test reaches a broken copy of the page. No change was made for a single case.
- **Old skill, case 2:** it edited a `SKILL.md` with 1 byte of room left, which was not requested. **New skill, case 5:** it wrote into the real repository during verification and pointed to a follow-up that did not exist.

## Limits

- Five cases is a small sample. Differences of a few points are within judge noise, and no train/test split was used.
- The ChatGPT side of criterion 8 (the same request giving an equivalent spec in Claude and in ChatGPT) was not run, because ChatGPT was not available in this session. The core `SKILL.md` naming no platform-specific tool is covered by a test.
- Skill triggering (criterion 7) depends on each host's skill selection and was not measured. The description carries the trigger phrases and points small jobs to the sibling skills.
