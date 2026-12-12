# Changelog

Notable DevRelay marketplace changes are recorded here. Published source archives and tags are available on [GitHub Releases](https://github.com/shawn-sandy/devrelay-agent/releases).

## [Unreleased]

No changes recorded.

## [0.3.0] — 2026-12-12

### Added

- Implementation Plan, a portable skill that writes goal-driven implementation plans as Markdown specs and stops before implementing. It follows goal-first guidance: outcome, reasons and completion criteria instead of a fixed process, with questions only when an answer would change the plan.
- A self-rendering plan template (`assets/plan-template.html`) that builds the plan page in the browser from the Markdown, with no Node or build step for users. Delivery notes cover Claude artifacts (default), ChatGPT and other agents, and `scripts/build_plan_page.py` (Python standard library) produces a single-file page.
- `renderer/`, the maintainer-only bundle of the Agentics plan-agent renderer, with a parity test against the Node CLI.
- Implementation Brief now points to Implementation Plan when a task needs a deeper plan.

### Verification and limitations

- Parity: on 99 Agentics plan specs, the template matched the Node renderer for all 56 valid specs (text, element structure and plan meta tags) and showed the same error for all 43 invalid ones, in headless Chrome.
- A sample plan published as a Claude artifact (template plus `plan.md`) started normally in the artifact viewer with no errors, and its theme button worked.
- Marketplace validation and all 18 automated tests passed.
- ChatGPT execution, canvas rendering and custom Claude artifact types remain unverified; no documented way to create a custom artifact type was found.

## [0.2.1] — 2026-12-11

### Fixed

- Removed unsupported `policy.products` metadata from Implementation Brief and Live Verification to address the reported `IMPORTED_PLUGIN_CONTENT_INVALID` installation error.
- Added YAML policy validation and regression tests to reject unsupported policy keys and non-boolean invocation settings before import. Local validation and CI now use the development dependency in `requirements-dev.txt`.
- Reject duplicate YAML mapping keys so repeated policy or invocation fields cannot hide invalid settings.

### Verification and limitations

- Marketplace validation and all 13 automated tests passed, including regressions for duplicate policy and invocation keys.
- Live plugin import and execution remain unverified.

## [0.2.0] — 2026-12-11

### Added

- Repository Security, a portable skill for read-only repository audits, change previews, explicit approvals, scoped implementation, and independent verification.
- Checks for repository identity, branch protection and rulesets, available dependency and code-scanning alerts, secret scanning configuration, and GitHub Actions permissions, subject to available tools and permissions.
- A Python read-only audit helper for GitHub CLI, and six automated regression tests covering target identity, permission failures, redaction, bounded samples, and safe read-only behavior.
- Marketplace metadata and CI integration for the third skill.

### Verification and limitations

- Marketplace structure validation and all six automated tests passed; GitHub Actions passed before and after [pull request #2](https://github.com/shawn-sandy/devrelay-agent/pull/2) merged.
- A partial read-only ChatGPT connector smoke test verified repository identity, permissions, workflow configuration, and CI status.
- Authenticated CLI auditing, Claude Code live execution, ChatGPT marketplace import, and unavailable security settings remain unverified. Claude Code testing was deferred for this early release.
- No repository security settings were changed. The skill is not a comprehensive source-code vulnerability scanner.

## [0.1.0] — 2026-12-11

### Added

- Implementation Brief: concise, approval-gated development briefs.
- Live Verification: isolated runtime testing, independent readback, and release readiness.
- Marketplace and plugin manifests, skill metadata, and documentation.

### Verification and limitations

- Skill definitions and package structure checked; the two skills were installed as personal skills in ChatGPT.
- Claude Code marketplace import and live execution were not verified.

[0.3.0]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.3.0
[0.2.1]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.2.1
[0.2.0]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.2.0
[0.1.0]: https://github.com/shawn-sandy/devrelay-agent/releases/tag/v0.1.0
