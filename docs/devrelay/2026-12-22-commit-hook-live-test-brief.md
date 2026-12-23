---
status: draft
artifact: bab7b997-d936-45ad-909d-242a8cd594ea
created: 2026-12-22
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Live test the commit check hook

**View:** [published page](https://claude.ai/artifact/Q4HioMnzTWfmsSCioK2dEZ)

**Goal:** Prove that the 0.7.0 hook works in a real Claude Code session, then close the one open item in `2026-12-22-commit-check-hook-brief.md`. So far only the hook script has been tested, by the test suite and by hand.

**Scope:**
- **Set up.** Update the DevRelay plugin to 0.7.0, start a new session, and use a throwaway GitHub repository holding one short approved brief with two or more criteria.
- **Link and commit.** Name the brief in a prompt, have the session make a small code change, and commit it.
- **Pull request and merge.** Open a pull request with one item still open, then ask the session to merge it.
- **Cloud run.** Repeat the merge in a cloud session, which uses `gh api`.
- **Close out.** Record what happened, tick the open item in the commit check brief, and fix or log anything that failed.

**Constraints:**
- Use a throwaway repository: answering yes at the merge question really merges.
- Answer no at the merge question first, then finish the open item and merge again.
- Non-goals: new hook features. A failure that needs more than a small fix gets its own brief.

**Acceptance criteria:**
- [ ] Naming the brief changes nothing; the first code commit sets `status: in-progress` and `branch:` on that brief only.
- [ ] After that commit, the session is shown the open items and ticks only one it has evidence for.
- [ ] Opening the pull request shows a warning that names the open item, and the pull request still opens.
- [ ] Merging with an open item asks first, in a local and a cloud session, and answering no leaves the pull request unmerged.
- [ ] With every item ticked and the brief `done`, the merge goes ahead with no question from the hook.
- [ ] The commit check brief's last item is ticked with this evidence and its status is `done`, or each failure is logged as an issue.

**Delivery:** One small PR with the ticked briefs, the evidence and any small fix.

**Approval:** Awaiting approval. Approve this brief for implementation, or request changes?
