---
status: done
branch: claude/gap-check-priority-brief-e0a4a7
artifact: 979e0e69-1a09-4d07-be56-d5c66df2f667
created: 2026-12-23
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Gap check and issue priority

**View:** [published page](https://claude.ai/artifact/Kiu2rYvGsrAVLjdmaemiDU)

**Goal:** Every new brief or blueprint is checked for gaps before the developer is asked to approve it, and its issue starts with a priority. Today the developer asks for the gap check by hand each time, and issues are created with no priority.

**Scope:**
- **Check for gaps, once.** The first draft of a brief or blueprint is shown, then the agent rereads it for missing cases, weak or untestable checks, unstated assumptions, conflicts with the code, and missing developer tasks. It fixes what the code or the conversation already answers.
- **Interview the developer.** The rest comes back as questions, one at a time, most important first, each saying why it matters and giving a recommended answer. The developer can stop at any point; open gaps take the recommended answer.
- **Update, then ask for approval.** The answers go into the draft and its view is refreshed. The approval request says in a line or two what changed and what was assumed.
- **Suggest a priority.** The issue question also suggests Urgent, High, Medium or Low with a short reason: "Create an issue for this in owner/name, at Medium priority?" The developer can name another or none.
- **Set it on the issue and the record.** Use the repository's Priority field if it has one, else its existing priority labels. Save `priority:` in the record and show it in the view.

**Constraints:**
- Run the gap check once per document, not after revisions, unless the developer asks for it again. A brief that becomes a blueprint is a new document, but questions already answered are not asked again.
- "Create and build" in one go still gets the gap check before building.
- Ask only what changes scope, approach or acceptance. With no gaps, say so in one line and go on to approval.
- With no one to ask, list the gaps and the assumed answers in the document.
- The interview must work by voice and on any host. The size rule applies after the answers go in.
- Match the suggestion to the repository's own priority names. If the host's tool cannot set the field, try the labels.
- Never create a priority field or label. If neither exists or setting both fails, create the issue anyway, keep the priority in the record, and say so.
- `references/issue.md` now forbids other labels and fields; change that rule for priority only.
- Non-goals: changing priority after the issue exists, priority on existing issues, project boards, and Build Task or Build Team.

**Acceptance criteria:**
- [x] A first draft of a brief, and of a blueprint, each gets a gap check before the approval question; a revision does not trigger another.
- [x] Gaps arrive one question at a time with a recommended answer. Stopping early still leads to approval, with the assumed answers listed.
- [x] A draft with no gaps, and a run with no one to ask, both finish without a question.
- [x] The issue question suggests one priority with a reason. The chosen one appears on the issue, in the record and in the view; "none" sets nothing.
- [x] With no Priority field or label, the issue is still created, nothing new is added to the repository, and the developer is told.
- [x] Records without `priority:` check and render as before; new regression tests, the full suite and `validate_marketplace.py` pass, and one live run of each skill confirms the interview.

**Delivery:** One PR with both skill updates, the shared issue rules, the views, tests, usage guide, changelog and version bump. A live issue test needs your go-ahead first.

**Approval:** Approved 2026-12-23 after a gap check. The developer chose one suggested priority, not two.
