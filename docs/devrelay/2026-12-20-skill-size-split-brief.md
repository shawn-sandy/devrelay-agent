---
repo: shawn-sandy/devrelay-agent
status: done
created: 2026-12-20
artifact: aba6c457-1bec-41c8-9da8-9340248e7848
---

# Implementation brief: Replace the byte cap with a 500-line cap

**Goal:** Stop CI failing on small wording edits by measuring skill size the way Anthropic's guidance does, in lines (under 500), instead of the 8,192-byte cap.

**Scope:**
- Replace the byte-cap tests for build-team and implementation-blueprint with a line-count test of 500 lines or fewer.
- Apply the same line test to all six skills (build-task, build-team, implementation-blueprint, implementation-brief, live-verification, repository-security).
- Update any docs that mention the 8 KB cap (for example CONTRIBUTING).

**Constraints:**
- No SKILL.md content changes: all six are already 75 lines or fewer, so nothing needs to move.
- Keep the PR #19 wording as it is.
- Non-goals: splitting skills into reference files, rewording rules, or changing scripts.

**Acceptance criteria:**
- [x] No test or doc in the repo still enforces or mentions the 8,192-byte cap.
- [x] One test checks every SKILL.md is 500 lines or fewer, and it passes.
- [x] The test fails when a SKILL.md is over 500 lines (checked with a temporary oversized copy).
- [x] The full test suite (`python -m unittest discover -s scripts -p "test_*.py"`) passes.

**Delivery:** One small PR on top of PR #19, or after it merges. Decision for you: which of the two.

**Approval:** Approved 2026-12-20.
