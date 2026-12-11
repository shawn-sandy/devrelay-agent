# DevRelay marketplace

Version 0.1.0 — initial marketplace release.

DevRelay contains two independent, portable agent skills:

- **Implementation Brief**: write a short, approval-gated development brief.
- **Live Verification**: verify real runtime behavior and persisted outcomes.

The marketplace manifest is at `.claude-plugin/marketplace.json`. The plugin is at `plugins/devrelay`; each skill has its own `SKILL.md`. Use the skills together or independently. No external tool is required by the manifests; live testing depends on the authorized capabilities of the host.

## Validation status

Both skill definitions have been validated and installed in ChatGPT as personal skills. This marketplace bundle has been checked for manifest syntax, source paths, skill names, and metadata assets. Marketplace import and actual execution in Claude Code or other agents have not yet been verified. Claude Code and other agent compatibility is not yet confirmed. Public availability does not imply runtime compatibility.

## Example requests

- Use Implementation Brief to scope a keyboard accessibility fix and wait for approval.
- Use Live Verification to verify a new feature in an isolated environment and report the evidence.
