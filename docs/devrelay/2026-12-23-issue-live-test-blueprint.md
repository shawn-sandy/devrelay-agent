---
issue: https://github.com/shawn-sandy/devrelay-agent/issues/49
status: approved
type: chore
created: 2026-12-23
repo: shawn-sandy/devrelay-agent
---

# Blueprint: Live test of the issue offer (blueprint)

**Issue:** [#49](https://github.com/shawn-sandy/devrelay-agent/issues/49)

## Objective

An approved blueprint becomes one correct issue. This is test data and will be closed. Done when: the issue lists this objective, both steps and both criteria.

## Steps

1. Create one issue from this blueprint. Why: moves the first criterion. Verify: `gh api` returns the issue with this title.
2. Replace the record's path in the issue with a link after the push. Why: moves the second criterion. Verify: the link returns this file.

## Acceptance Criteria

- [ ] The issue holds this objective, the steps and these criteria.
- [ ] The issue's record link opens this file.

## Verification

Read the issue back from GitHub and open its record link.
