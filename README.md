# DevRelay marketplace

Version 0.2.0 — adds Repository Security.

See the [changelog](CHANGELOG.md) for version history and verification limitations, or the [GitHub releases](https://github.com/shawn-sandy/devrelay-agent/releases) for downloadable releases.

DevRelay contains three independent, portable agent skills:

- **Implementation Brief**: write a short, approval-gated development brief.
- **Live Verification**: verify real runtime behavior and persisted outcomes.
- **Repository Security**: read-only GitHub security audit, scoped change preview, explicit approval, and independent verification.

The marketplace manifest is at `.claude-plugin/marketplace.json`. The plugin is at `plugins/devrelay`; each skill has its own `SKILL.md`. Use the skills together or independently. No external tool is required by the manifests; live testing depends on the authorized capabilities of the host.

## Validation status

The original two skill definitions have been validated and installed in ChatGPT as personal skills. This marketplace bundle has been checked for manifest syntax, source paths, skill names, and metadata assets. Repository Security is structurally validated and its Python audit helper is tested with mocked GitHub responses; live installation and authenticated audit have not been verified. Marketplace import and actual execution in Claude Code or other agents have not yet been verified. Claude Code and other agent compatibility is not yet confirmed. Public availability does not imply runtime compatibility.

## Example requests

- Use Implementation Brief to scope a keyboard accessibility fix and wait for approval.
- Use Live Verification to verify a new feature in an isolated environment and report the evidence.
- Use Repository Security to audit owner/repo without changing settings.

## Install in Claude Code

Review the source, then run these commands inside Claude Code:

```text
/plugin marketplace add shawn-sandy/devrelay-agent
/plugin install devrelay@devrelay
```

For a fixed initial release, use `shawn-sandy/devrelay-agent#v0.1.0` as the marketplace source instead. See [Anthropic's plugin installation documentation](https://code.claude.com/docs/en/plugins/install).

To use live browser verification with Claude Code's Chrome integration, install the [Claude in Chrome extension](https://code.claude.com/docs/en/chrome), launch `claude --chrome`, then check the connection with `/chrome`. Browser access is optional; the skill works with the authorized runtime tools available. Actual Claude Code execution has not yet been verified.

## Validate the marketplace locally

Run `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p "test_*.py"` (Python 3.9 or newer). This checks manifest syntax, source paths, skill names, descriptions, and icon references. GitHub Actions runs the same check on pushes and pull requests. A passing check does not establish live runtime compatibility.
