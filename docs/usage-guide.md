# DevRelay usage guide

DevRelay v0.3.0 provides four independent agent skills for scoping, planning, verification, and GitHub repository security. Use them separately or together. [Read the README](../README.md) for installation and [changelog](../CHANGELOG.md) for verified compatibility.

## Getting started

1. Install the marketplace/plugin where supported, or load the individual skill folder using the host's supported mechanism.
2. Open the target repository or provide its exact URL. Never assume a remote or branch when the identity is ambiguous.
3. Invoke a skill by name in natural language, or select it using your host's skill selector.
4. Review the result and approve only the exact next action you want.

Claude Code marketplace installation commands are in the README. In ChatGPT, use the installed skill where available and connect GitHub when an authorized repository operation requires it. ChatGPT marketplace import and Claude Code live execution remain unverified for v0.2.0; the ChatGPT connector smoke test was partial. GitHub CLI authentication and repository permissions are separate from skill installation.

## Plugin and command reference

DevRelay is a single marketplace plugin (`devrelay@devrelay`) containing four independently invocable skills. In Claude Code, after installing and enabling the plugin, use the following commands:

| Skill | Claude Code slash command | What it does |
| --- | --- | --- |
| [Implementation Brief](../plugins/devrelay/skills/implementation-brief/SKILL.md) | `/devrelay:implementation-brief` | Scope a development task with acceptance criteria and wait for approval. |
| [Implementation Plan](../plugins/devrelay/skills/implementation-plan/SKILL.md) | `/devrelay:implementation-plan` | Write a goal-driven implementation plan and publish it as a page. Plans only; does not implement. |
| [Live Verification](../plugins/devrelay/skills/live-verification/SKILL.md) | `/devrelay:live-verification` | Test real runtime behavior, independently verify results, and report blockers. |
| [Repository Security](../plugins/devrelay/skills/repository-security/SKILL.md) | `/devrelay:repository-security` | Audit GitHub security settings read-only, preview changes, and apply only explicitly approved changes. |

**Example commands** (enter each in an interactive Claude Code session):

```text
/devrelay:implementation-brief Scope a React dialog accessibility fix and wait for approval.
/devrelay:live-verification Verify the dialog fix in an isolated browser; report evidence, do not merge.
/devrelay:repository-security Audit this GitHub repository read-only; do not change settings.
```

The command names follow [Claude Code's documented plugin skill namespace](https://code.claude.com/docs/en/skills). Actual DevRelay invocation in Claude Code remains unverified. In ChatGPT, select the installed skill or ask for it by name in plain language; do not assume Claude Code slash commands work there.

## Implementation Brief

Use this before coding when a concise agreement on scope is enough.

**Example: accessibility fix**

> Use Implementation Brief to scope a fix for a React dialog that loses focus when closed. Preserve the public component API. Include keyboard and focus-restoration acceptance checks. Wait for approval.

**Example: reporting regression**

> Write an implementation brief to align first-time guest counts across the dashboard and export. Preserve existing reporting windows and require cross-year regression tests. Do not implement yet.

**Expected result:** a short goal, scope, constraints, acceptance criteria, delivery, and an explicit approval question. The brief is not a full technical specification. After approving, separately ask the agent to implement the agreed scope; merging, releasing, or production deployment requires separate authorization.

## Implementation Plan

Use this when a brief isn't enough: work that spans several files or systems, needs ordered steps, carries real risk, or will be built later or by someone else.

**Example: feature plan**

> Use Implementation Plan to plan a dark-mode toggle that survives reloads. Publish the plan and stop before implementing.

**Example: from an approved brief**

> Turn the approved dialog brief into an implementation plan with phases, tests and a verification walk-through.

**Expected result:** a Markdown plan (`docs/plans/<name>.md`) with an outcome-based objective and `Done when:` check, steps with `Why:` and `Verify:` notes, falsifiable acceptance criteria and an end-to-end verification, plus a page that renders it. The agent asks questions only when an answer would change the plan.

**Where the page goes:** in Claude, an artifact (the template plus `plan.md`). In ChatGPT, a downloadable HTML file built with the bundled Python script; canvas and Pages are optional. Elsewhere, the same single HTML file. The page builds itself in the browser, so no Node or build step is needed. See the skill's `references/delivery.md`.

**Updating progress:** edit the Markdown (`[x]` after a finished step's number, `- [x]` for verified criteria, `status:`), then republish or rebuild the page. Never edit the generated HTML.

## Live Verification

Use this to evaluate actual behavior after implementation, before a merge or release.

**Example: accessibility validation**

> Use Live Verification on the exact candidate build. In an isolated browser session, open the dialog, test Tab and Escape, confirm focus returns to the trigger, and check protected behavior. Report actual evidence separately from unit tests. Do not merge.

**Example: integration testing**

> Verify this feature with disposable test data. Test success, cancellation and a stale preview; independently read the persisted result and remove only authorized test artifacts. Report blocked or untested cases.

**Expected result:** exact candidate identity; scenario, expected and actual evidence, pass/fail/blocked/not run; automated results separate from live checks; defects, limitations, cleanup, and readiness. A passing unit test is not proof of live behavior.

## Repository Security

Use this to audit a GitHub repository before hardening. Start read-only.

**Example: current repository**

> Use Repository Security to identify the current GitHub repository, verify its default branch and permissions, then run a read-only security audit. Show risks, unknowns, and prioritized recommendations without changing settings.

**Example: explicit target**

> Audit owner/repo with Repository Security. Review branch protection, rulesets, dependency alerts, code and secret scanning configuration, and GitHub Actions permissions. Explain effects on CI and releases. Do not apply changes.

**Example: approved change**

> Preview enabling required pull request reviews on main. Include the current setting, exact proposed value, workflow impact and rollback method. Wait for approval.

After reviewing a specific preview, an approval can name the exact repository, branch, proposed setting and accepted impact. The agent must recheck the baseline before applying approved changes and independently verify the resulting setting. A changed baseline requires fresh approval. No other setting is authorized.

**Optional CLI helper:** from the repository-security skill directory, run:

```sh
python3 scripts/audit.py OWNER/REPO
```

Requires Python 3 and authenticated GitHub CLI. The script accepts an explicit repository argument and performs GET requests only. Repository detection is handled by the agent, not the script. The helper reports bounded alert samples and does not retrieve raw secret-scanning alerts. Unsupported, unavailable or denied checks are unknown, not a pass. The agent uses a connector or other authorized tools for additional checks where supported. The skill does not substitute for a source-code vulnerability audit.

## End-to-end workflow

1. Ask Implementation Brief to define the change and acceptance criteria.
2. Approve the brief and request implementation.
3. Ask Live Verification to test the exact candidate with isolated data.
4. Ask Repository Security for a read-only audit and proposed security improvements.
5. Review evidence and authorize only the desired merge, release, or setting changes.

Example:

> Scope a React keyboard-accessibility fix with Implementation Brief. Wait for my approval. After I approve and request implementation, implement within scope and verify the result using Live Verification. Run Repository Security in read-only mode. Report evidence, risks and blockers. Do not merge, publish or change security settings.

## Troubleshooting

| Situation | Safe next step |
| --- | --- |
| Skill not selected | Select the installed skill or explicitly name it in your prompt. |
| Repository ambiguous | Provide the exact owner/repository or GitHub URL. |
| GitHub CLI not authenticated | Use an authorized connector if it supports the operation; otherwise authenticate in the environment running the CLI. |
| Permissions or features unavailable | Record the check as unknown; do not treat it as disabled or secure. |
| Agent cannot open a real test runtime | Report live verification as blocked; do not substitute static tests. |
| Proposed change is different from the approved preview | Stop and obtain fresh approval. |

When reporting a problem, include the skill name, version, host, prompt (redacted), expected result, actual result, and reproducible steps. See [Contributing](../CONTRIBUTING.md) and [Security](../SECURITY.md).
