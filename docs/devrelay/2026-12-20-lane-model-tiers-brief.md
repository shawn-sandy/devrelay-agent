---
repo: shawn-sandy/devrelay-agent
status: approved
created: 2026-12-20
artifact: 4e961460-3e3b-40c0-a1b4-7bea70e23e6d
---

# Implementation brief: Build Team matches each subagent's model to its task

**View:** [published page](https://claude.ai/artifact/Ahqp3EmYh3PdR8teNGkL1z)

**Goal:** In a Build Team run, the lead (coordinator) picks the model for every subagent it starts to fit that subagent's task: a light task gets a light model, a standard task a standard one, and a task that needs the strongest model gets it. Today every subagent inherits the session's model, and the only guidance is the last token rule in `references/handoff.md`, which no step acts on. Choosing per subagent costs nothing extra: a subagent starts fresh with only its handoff note, so a different model re-reads nothing, unlike switching the model of a session already running.

**Scope:**
- A **Tier** for every subagent the lead starts (the shared-code worker, each part worker, and any checker), with three host-neutral tiers: `light`, `standard`, `strongest`. Tiers for the shared code, each part and each planned checker sit in the spec's parts list, each with a one-line reason, so no subagent starts on a tier the developer did not see; the developer approves them with the spec. The combined question round only points to them, so there is still one approval point. Tiers apply only to subagents: when the lead builds the parts one at a time itself (a sequence build, or a host that cannot run parallel workers), no tier is picked and the report says so in one line instead of listing tiers.
- A short sizing guide in `references/handoff.md`, replacing the current last token rule, with an example task per tier. `light`: mechanical work with one right answer (for example, counting or listing, running a named check and reporting its output, moving or renaming files, or filling a table from values a tool printed). `standard`: judgment work and code written against a fixed interface, fixtures and named components (for example, a verdict table that weighs one thing against another, or one dashboard card from its excerpt and props type). `strongest`: design-heavy work or work the spec leaves to judgment (for example, the shared types, figures and shell, or a part with an unresolved layout). When a part needs a judgment call, it is not `light`. When unsure, go one tier up.
- A host mapping paragraph in `references/handoff.md`: the host maps each tier to its own models. Example, Claude Code: the subagent's `model` parameter takes `haiku`, `sonnet`, `opus` or `fable`; `light` is `haiku`, `standard` is `sonnet`, `strongest` is `opus` or `fable`. A host that cannot choose a model per subagent says so once in the question round, and every subagent runs on the session's model.
- The handoff note gets a `Tier: <tier>` line, and the lead requests the mapped model when it starts each subagent.
- The report lists each subagent's tier and the model the lead requested for it (the lead cannot see a host setting that overrides the request, so the report claims no more), and any subagent retried on a higher tier.

**Constraints:**
- Match, not just cheapen: a subagent whose task needs `strongest` gets it even when the session runs a lighter model. The spec and the stitch stay with the lead, on the session's model.
- Default when the developer says nothing: the proposed tiers stand.
- Retries stay inside the existing limit of two per part: the first retry runs on the same tier; if it fails again, the second and last retry runs one tier up (a subagent already on `strongest` retries on `strongest`). Anything still failing is reported, not looped.
- SKILL.md and references stay host-neutral: no model names in SKILL.md, model names only in the mapping example, and the portability test's banned words (for example "Agent tool") nowhere.
- Non-goals: global settings or a default subagent model, a per-lane model hint in blueprints (`implementation-blueprint/references/lanes.md` is unchanged), cost estimates, changing the strategy choice, and changing Build Task.

**Acceptance criteria:**
- [ ] `SKILL.md` ("Ask once, before building", "Draft the spec and get it approved", "Write the shared code", "Build the parts", "Report") says the lead picks a tier for every subagent it starts, names the Tier column, the developer's override and the default, and puts each subagent's tier and requested model in the report (or, with no subagents, one line saying no tiers were picked).
- [ ] `references/handoff.md` holds the three tiers with an example task each, the "one tier up when unsure" rule, the Claude Code mapping as one example, the fallback for hosts without per-subagent models, and a `Tier:` line in the handoff note.
- [ ] New tests in `scripts/test_build_team.py` fail before the change and pass after: the three tier names appear in `handoff.md`; `SKILL.md` names no model (`haiku`, `sonnet`, `opus`, `fable`); the old "lighter, cheaper worker" rule is gone.
- [ ] The full suite passes (`python -m unittest discover -s scripts -p "test_*.py"` and `python scripts/validate_marketplace.py`), including the portability test and the 500-line cap.
- [ ] Live check, on the changed skill rather than the installed copy: start Claude Code from the DevRelay checkout that holds the change with `claude --plugin-dir plugins/devrelay`, and first confirm the loaded Build Team skill is the changed one by finding the new tier wording (the three tier names and the `Tier:` line) in the skill text it loaded. Then one Build Team run on a small blueprint with one mechanical lane (it only counts files and runs a named check and reports the output) and one code lane shows the tiers in the spec (`light` and `standard`), requests different models for them, and the report lists each subagent's tier and requested model.
- [ ] The plugin version goes from 0.5.0 to 0.6.0 in `plugins/devrelay/.claude-plugin/plugin.json` and the README's version line, and `CHANGELOG.md` gets a `[0.6.0]` section for this change.

**Delivery:** Working changes to `plugins/devrelay/skills/build-team/SKILL.md`, `plugins/devrelay/skills/build-team/references/handoff.md`, `scripts/test_build_team.py`, `CHANGELOG.md`, `plugins/devrelay/.claude-plugin/plugin.json` and `README.md`, with test output and the live-run notes, in one PR when asked.

**Approval:** Approved 2026-12-20.
