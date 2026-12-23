---
created: 2026-12-19
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: add implementation-blueprint to DevRelay

Approved on 2026-12-19, with revisions approved the same day.

**Goal:** Add a planning skill to DevRelay agent skills for large builds. It rewrites the Agentics `implementation-plan` skill to follow Anthropic's recent guidance (a goal and finish line over scripted steps, progressive disclosure, end-of-work verification, measured changes), so it costs less to run and works in both Claude and ChatGPT.

**Scope:**

- A short `SKILL.md`, in line with the other DevRelay skills at well under 500 lines. It covers the plan's goal, what a good plan contains, what "done" means and when to stop and ask. No numbered script, no boosters, almost no flags.
- Reference files that load only when a plan needs them: red-green-verify, lanes for build-team, UI previews and the section catalog.
- A platform-agnostic core with thin adapters. The core skill works the same in Claude and ChatGPT and names no platform's tools. A short adapter reference for each platform covers delivery, where plans are saved, how to ask questions and the planning snippet. Claude gets an artifact, the plans folder and `CLAUDE.md`; ChatGPT gets the HTML file or canvas, `agents/openai.yaml` and `AGENTS.md`; any other agent falls back to the `.md` file.
- Markdown as the source of truth. The `.md` spec is the file agents read and edit and the one committed to the repo. A Node-free static HTML shell renders that same spec in the browser as a view, so there is no second copy to keep in sync.
- Status and progress. The spec carries a status (draft, approved, in progress, done). The page shows a progress bar worked out from ticked steps and ticked acceptance criteria. A blueprint is done only when every acceptance criterion is ticked.
- A check before handoff, replacing the old renderer's check: every step has an action, a Why and a Verify; acceptance criteria are present; no two lanes own the same files.
- Opt-in use as the planning default. The description triggers on phrases like "let's plan this", and the README gives a one-line snippet for each platform's instructions file (`CLAUDE.md`, `AGENTS.md`). Nothing changes anyone's setup automatically.
- The usual DevRelay extras (an icon, README and CHANGELOG entries), and a clear split: implementation-brief for small and medium jobs, implementation-blueprint for large ones that feed build-team.

**Constraints:**

- Named `implementation-blueprint`, the larger sibling of implementation-brief.
- Triggered by phrases such as "blueprint this", "plan this build", "let's plan this", "write a plan for this" and "implementation blueprint". Short requests still go to implementation-brief or build-task.
- No Node and no Claude-only tools in the core flow.
- The Agentics skill stays as it is.
- Approved plans are saved where Build Task saves its records.
- Non-goals for now, as possible follow-ups: zip packaging, building a plan from a GitHub issue, and the plans library hub.

**Acceptance criteria:**

1. `SKILL.md` is 500 lines or fewer, and no reference file is read for a simple plan.
2. The same spec gives the same plan as a Claude artifact and opened from a local file, and nothing needs Node. Without artifacts, the skill hands over a readable `.md` plan.
3. The progress bar matches the ticked steps and criteria in the spec, and the status reaches done only when every acceptance criterion is ticked.
4. A spec with a step missing its Why or Verify, with no acceptance criteria, or with two lanes owning the same files is caught before handoff, and the message names the problem.
5. A plan that build-team receives has non-overlapping lanes it can run without asking questions.
6. On 5 to 10 real planning requests, the new skill matches the old one's plan quality at lower token cost. A different model judges against a rubric, and the developer reviews the results.
7. Planning phrases load implementation-blueprint, and short build-type requests trigger implementation-brief or build-task instead.
8. The same planning request run in Claude and in ChatGPT gives an equivalent `.md` spec, each delivered through its own adapter, and the core `SKILL.md` names no platform-specific tool.

**Delivery:** One PR with the skill, the renderer, the eval results and this brief saved as a markdown record.
