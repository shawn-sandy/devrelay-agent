---
repo: shawn-sandy/devrelay-agent
status: draft
created: 2026-12-21
---

# Implementation brief: Dev Relay on Claude Free

**Goal:** Prepare an editable plan in Claude Free and hand off approved work safely when repository access is missing.

**Scope:**
- Export briefs and blueprints with their approval state intact.
- Support sequential builds, optional delegation and read-only verification.

**Constraints:** Preserve namespaced commands, configured plan locations and approval gates. Never claim a commit or runtime check without evidence.

**Acceptance criteria:**
- [ ] D1 · Plan a React Save button with visible keyboard focus. Decline once, then approve a fresh draft. Export Markdown and pass the blueprint checker with the focus requirement intact.
- [ ] D2 · With Button.tsx supplied, add type="button" via a patch that passes `git apply --check`. Without source, request it. List unrun tests.
- [ ] D3 · Split a form and results list with and without workers. Preserve one approved spec and distinct file ownership.
- [ ] D4 · With source alone, mark keyboard behavior and branch protection unverified. Verify only observations supported by a running fixture or authorized settings. Make zero writes.
- [ ] Compare clean installations at pinned baseline and candidate commits using identical synthetic inputs. Demonstrate the core draft or clip live in Claude Free without connectors. Claude Code must invoke installed skills and save plans. Cowork keeps scoped delegation. ChatGPT opens the progress view. Codex checks the diff without changing remotes.
- [ ] Pass `python scripts/validate_marketplace.py` and `python -m unittest discover -s scripts -p 'test_*.py'`. Record failures, skips and blocked checks separately.

**Delivery:** Submit an isolated implementation diff with redacted evidence per host, version checks and rollback instructions. Hold release if a required check is blocked or a working path regresses. Restore the prior test package and repeat the failing case.

**Approval:** Documentation only. Implementation and release require separate approval.
