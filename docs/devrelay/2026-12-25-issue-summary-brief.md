---
status: built
branch: feat/issue-summary
created: 2026-12-25
updated: 2026-12-25
repo: shawn-sandy/devrelay-agent
artifact: e5fc360a-2d48-4208-a4f4-c34e8bdde3cb
published: f2ce01d99ddb
issue: https://github.com/shawn-sandy/devrelay-agent/issues/87
priority: Medium
difficulty: Small
---

# Implementation brief: Issues hold a summary and a link, not the whole spec

**View:** [published page](https://claude.ai/artifact/VQB6a4j4wju2iaMBUM3bJz)

**Issue:** [#87](https://github.com/shawn-sandy/devrelay-agent/issues/87)

**Goal:** When a brief or blueprint gets a GitHub issue, almost the whole spec is copied into it. That makes a long issue that goes out of date as soon as the spec changes. The issue should hold a short summary and a link to the spec, so there is one full copy to read.

**Scope:**

- **Summary:** the issue body is two to four plain sentences: what will change, for whom, and why. No scope list, steps or acceptance criteria.
- **Links:** below it, a link to the markdown file and, when there is one, the artifact page with its note about access.
- **A link that works at once:** choosing "Approve and create an issue" also commits the approved spec, and only that file, to the branch the work will be built on, and pushes it. The issue links to that commit. The approval question says so.
- **Both kinds of spec:** briefs, blueprints and each part of a split blueprint follow the same rule.

**Constraints:**

- "Approve only" still commits and pushes nothing.
- On a public repository, the question says that the spec itself becomes public, not only the issue.
- If the spec cannot be pushed, the issue shows its path as text and gets the link after the first push, as today.
- Nothing goes in the issue that is not in the spec. Title, priority, labels and the `Closes` line stay as they are.
- Builders read the spec, never the issue, for scope and criteria.
- Not included: rewriting issues that already exist.

**Developer handoff:**

After merge:

- [ ] Delete the branch `test/short-issue` in the Pressroom repository.

**Acceptance criteria:**

- [x] The issue rules give a body with a summary and links only, and no longer ask for scope or criteria, shown by the text tests.
- [x] The approval question in both skills names the push and, for a public repository, that the spec becomes public, shown by the text tests.
- [x] The rules commit only the spec file, leaving other changes in the working tree alone, shown by a run in a scratch repository with an unrelated edit.
- [x] The rules say what happens when the push fails, shown by a run in a scratch repository with no remote.
- [x] The usage guide, changelog and version match, and the full test suite and `validate_marketplace.py` pass.

**Verification:** Approve a small test brief with an issue in a private repository. The issue is a few sentences long, its link opens the brief on GitHub straight away, and the commit holds only that file. Then change the brief and see that the issue still reads correctly. Close the test issue and delete its branch.

Ran: with a small test brief in the private Pressroom repository ([issue 3](https://github.com/shawn-sandy/pressroom/issues/3), now closed). The issue was one short paragraph and a link that opened the brief at once. The push held only the brief, and an unrelated edit to the README stayed behind. After the brief changed, the issue still read correctly. The walk also found that the count of unpushed commits was wrong in a clone that tracks no remote branches: it said 5 instead of 0. That is fixed and tested, and the count is now 0 in that clone. The test branch could not be deleted from the cloud session, so that is left to the developer.

**Delivery:** One pull request to DevRelay with the test output and the test issue's text. Merging and updating the installed plugin each need a separate yes.

**Approval:** Approved by Shawn on 25 December 2026, with an issue.
