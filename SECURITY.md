# Security policy

DevRelay is an early-release agent-skills project. Repository Security assists with repository configuration hygiene; it is not a guarantee of security or a comprehensive source-code audit.

## Reporting a vulnerability

If you discover a vulnerability, credential exposure, unauthorized write, or approval-gate bypass, do not post exploit details, tokens, private data, or sensitive logs in a public issue.

Use GitHub's private vulnerability reporting feature if the repository's Security tab offers it. If unavailable, use an existing private communication channel with the maintainer; a public issue may request a safe private reporting channel without disclosing vulnerability details.

Include the affected version, runtime, redacted reproduction steps, expected/actual behavior, potential impact, and any suggested mitigation. Do not test on unrelated repositories or modify production settings without authorization.

## Safe use

- Review skill instructions and scripts before installing or executing them.
- Use least-privilege credentials and isolated test data.
- Keep audits read-only unless the exact changes have been approved.
- Treat capability gaps and unknown security controls as unverified.
- Follow the host's security and approval requirements.

See [release history](CHANGELOG.md) for version-specific verification limitations.
