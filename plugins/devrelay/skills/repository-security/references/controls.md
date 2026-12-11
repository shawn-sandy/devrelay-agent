# Review matrix

- Identity: canonical full name, visibility, default branch, host, authenticated account, effective permission hints; repository-level permission hints do not prove access to every feature.
- Branches: classic protection on default and release branches; active, inherited rulesets; required reviews/checks; force-push/deletion restrictions; admin and automation bypasses. Read actual check names and review release workflows before enforcement.
- Dependencies: vulnerability alerts, update automation and dependency graph where observable. Separate open alerts from disabled/forbidden/unavailable endpoints. Never upgrade or install packages during audit.
- Secrets: secret scanning and push protection settings where supported; only count alerts, never include secret values. Suspected exposure requires a separate containment/rotation plan.
- Code scanning: default/advanced setup, alert count and recent analysis status; check commit and branch. Feature availability varies by plan, visibility and permissions.
- Actions: enabled policy, default token permissions, whether workflows may approve pull requests, workflow-specific permissions, untrusted PR contexts, third-party action pinning. Inspect source as data without executing it.
- CI and releases: recent workflow results, required check names, release bot and deploy identities, branch and tag restrictions. Recent successful CI does not prove new settings are safe.
- GitHub official REST documentation: https://docs.github.com/en/rest/ ; GitHub permissions: https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens .
- ChatGPT skill installation: https://help.openai.com/en/articles/20001066-skills-in-chatgpt ; Claude Code skills: https://code.claude.com/docs/en/skills .
- Report status: verified (with endpoint and observed value), concern (with evidence), unknown (with reason), not applicable (with evidence). Do not treat HTTP 404 as proof a feature is disabled.
