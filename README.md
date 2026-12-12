# DevRelay marketplace

Version 0.3.0 — adds Implementation Plan, which writes goal-driven plans as Markdown and delivers them as self-rendering pages, as a Claude artifact where available.

See the [changelog](CHANGELOG.md) for version history and verification limitations, or the [GitHub releases](https://github.com/shawn-sandy/devrelay-agent/releases) for downloadable releases.

DevRelay contains four independent, portable agent skills:

- **Implementation Brief**: write a short, approval-gated development brief.
- **Implementation Plan**: write a goal-driven plan as Markdown and deliver it as a page that renders itself, with no build step.
- **Live Verification**: verify real runtime behavior and persisted outcomes.
- **Repository Security**: read-only GitHub security audit, scoped change preview, explicit approval, and independent verification.

The marketplace manifest is at `.claude-plugin/marketplace.json`. The plugin is at `plugins/devrelay`; each skill has its own `SKILL.md`. Use the skills together or independently. No external tool is required by the manifests; live testing depends on the authorized capabilities of the host.

## Plugin and slash commands

DevRelay is a single marketplace plugin (`devrelay@devrelay`) containing four independently invocable skills. In Claude Code, after installing and enabling the plugin, use the following commands:

| Skill | Claude Code slash command | What it does |
| --- | --- | --- |
| [Implementation Brief](plugins/devrelay/skills/implementation-brief/SKILL.md) | `/devrelay:implementation-brief` | Scope a development task with acceptance criteria and wait for approval. |
| [Implementation Plan](plugins/devrelay/skills/implementation-plan/SKILL.md) | `/devrelay:implementation-plan` | Write a goal-driven implementation plan and publish it as a page. Plans only; does not implement. |
| [Live Verification](plugins/devrelay/skills/live-verification/SKILL.md) | `/devrelay:live-verification` | Test real runtime behavior, independently verify results, and report blockers. |
| [Repository Security](plugins/devrelay/skills/repository-security/SKILL.md) | `/devrelay:repository-security` | Audit GitHub security settings read-only, preview changes, and apply only explicitly approved changes. |

**Example commands** (enter each in an interactive Claude Code session):

```text
/devrelay:implementation-brief Scope a React dialog accessibility fix and wait for approval.
/devrelay:implementation-plan Plan a dark-mode toggle that survives reloads; publish the plan, do not implement.
/devrelay:live-verification Verify the dialog fix in an isolated browser; report evidence, do not merge.
/devrelay:repository-security Audit this GitHub repository read-only; do not change settings.
```

The command names follow [Claude Code's documented plugin skill namespace](https://code.claude.com/docs/en/skills). Actual DevRelay invocation in Claude Code remains unverified. In ChatGPT, select the installed skill or ask for it by name in plain language; do not assume Claude Code slash commands work there.

## Validation status

The original two skill definitions have been validated and installed in ChatGPT as personal skills. This marketplace bundle has been checked for manifest syntax, source paths, skill names, and metadata assets. Repository Security is structurally validated and its Python audit helper is tested with mocked GitHub responses; live installation and authenticated audit have not been verified. Marketplace import and actual execution in Claude Code or other agents have not yet been verified. Claude Code and other agent compatibility is not yet confirmed. Public availability does not imply runtime compatibility.

## Quick usage examples

Once the skills are available in your agent, ask in plain language. Select the installed skill explicitly if the agent does not pick it up automatically. Exact invocation syntax depends on the host.

### Implementation Brief — before coding

> Use Implementation Brief to scope a keyboard accessibility fix for the React dialog. Preserve its public API, require focus restoration and Escape-key tests, and wait for my approval.

Expected: a concise brief with goal, scope, constraints, acceptance criteria, delivery, and an approval request. No implementation starts yet.

### Implementation Plan — for larger work

> Use Implementation Plan to plan a dark-mode toggle that survives reloads. Publish the plan and stop before implementing.

Expected: a Markdown plan with an outcome-based objective, steps with why and verify notes, falsifiable acceptance criteria and an end-to-end check, plus a rendered page (a Claude artifact where available, otherwise a single HTML file).

### Live Verification — before merging

> Use Live Verification to test this dialog fix in an isolated browser session. Check keyboard interaction, focus restoration, and regressions. Report actual results and blockers; do not merge.

Expected: evidence from the exact candidate, with automated checks separated from live outcomes.

### Repository Security — before hardening

> Use Repository Security to audit the current GitHub repository. Verify its identity, review branch protection, dependency alerts, scanning and workflow permissions, and show proposed changes only. Do not modify settings.

Expected: a read-only audit with verified findings, unknowns, risks and recommendations. Explicit approval is required before changes.

### Combine all three

> Prepare an implementation brief for the dialog fix. Wait for approval, then implement only the approved scope and use Live Verification to validate it. Before release, use Repository Security for a read-only audit. Report the results without merging or publishing.

See the [full usage guide](docs/usage-guide.md) for more prompts, expected outputs, approval boundaries and troubleshooting.

## Install in Claude Code

Review the source, then run these commands inside Claude Code:

```text
/plugin marketplace add shawn-sandy/devrelay-agent
/plugin install devrelay@devrelay
```

For a fixed initial release, use `shawn-sandy/devrelay-agent#v0.1.0` as the marketplace source instead. See [Anthropic's plugin installation documentation](https://code.claude.com/docs/en/plugins/install).

To use live browser verification with Claude Code's Chrome integration, install the [Claude in Chrome extension](https://code.claude.com/docs/en/chrome), launch `claude --chrome`, then check the connection with `/chrome`. Browser access is optional; the skill works with the authorized runtime tools available. Actual Claude Code execution has not yet been verified.

## Validate the marketplace locally

Install the validation dependency with `python -m pip install -r requirements-dev.txt`, then run `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p "test_*.py"` (Python 3.9 or newer). This checks manifest syntax, source paths, skill names, descriptions, icon references, and OpenAI metadata policies. If present, `policy` may contain only `allow_implicit_invocation` with a boolean value. GitHub Actions runs the same checks on pushes and pull requests. A passing check does not establish live runtime compatibility.

## Project resources

- [Usage guide](docs/usage-guide.md) — prompts, workflows, and troubleshooting.
- [Contributing](CONTRIBUTING.md) — development and pull request guidelines.
- [Security policy](SECURITY.md) — responsible vulnerability reporting.
- [MIT License](LICENSE) — licensing terms.
