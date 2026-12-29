# Contributing to DevRelay

Bug reports, documentation improvements, tests, and focused skill enhancements are welcome.

## Before opening a pull request

- Check existing issues and the [usage guide](docs/usage-guide.md).
- For ordinary bugs, include the skill version, agent/runtime, redacted prompt, expected and actual behavior, and reproduction steps. Report security vulnerabilities privately as described in [SECURITY.md](SECURITY.md).
- For substantial features, propose the scope before implementing.

## Development

1. Fork or clone the repository and create a focused branch from main.
2. Keep skills portable. Do not assume a particular host, tool, or credential; document missing-capability fallbacks.
3. Preserve read-only defaults, explicit approval gates, and scope boundaries. Never use real secrets, private repository data or production settings as fixtures.
4. Add regression tests for behavioral changes and update examples or documentation where appropriate.
5. Run from the repository root using Python 3.9 or newer:

```sh
python -m pip install -r requirements-dev.txt
python scripts/validate_marketplace.py
python -m unittest discover -s scripts -p "test_*.py"
```

For runtime-dependent changes, include isolated live verification where possible. State any blocked or untested scenarios; static checks do not establish compatibility.

## Pull requests

Describe the problem, scope, changes, validation results and remaining limitations. Keep each pull request small; avoid unrelated formatting or feature changes. Do not include credentials or private identifiers. Maintainers review the changes and CI before merging; a passing check is not approval to release. Update the [changelog](CHANGELOG.md) for meaningful changes.

A pull request that changes anything under `plugins/devrelay/` raises the version and adds its changelog section; the `validate` check fails without both.

Merging a new `version` in `plugins/devrelay/.claude-plugin/plugin.json` to main publishes a GitHub release once validation passes. Its notes come from that version's changelog section.

Participation should be respectful, constructive and focused on technical evidence. Contributions to this repository are provided under its [MIT License](LICENSE); submit only material you have the right to contribute.
