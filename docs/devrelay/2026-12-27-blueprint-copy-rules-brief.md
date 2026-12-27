---
status: done
created: 2026-12-27
updated: 2026-12-27
repo: shawn-sandy/devrelay-agent
branch: feat/blueprint-copy-rules
priority: Medium
difficulty: Medium
issue: https://github.com/shawn-sandy/devrelay-agent/issues/99
artifact: 4e8ca4ee-36d6-46fb-b386-4a1f4bf89a3c
published: c91a242c2224
---

# Implementation brief: Blueprint pages follow the same copy rules as briefs

**View:** [published page](https://claude.ai/artifact/AhaW3FG2b44PnnRoiuXjhu)

**Issue:** [#99](https://github.com/shawn-sandy/devrelay-agent/issues/99)

**Goal:** A blueprint's page copies the same way a brief's page now does. Every code block has its own Copy button, and an open blueprint's prompt works as pasted, with no blank to fill in. Today only the build prompt and the full markdown can be copied, and a draft's prompt has a placeholder where the file path should be.

**Scope:**

- **A Copy button on every code block:** each fenced block in any section, including inside a step, a check or a developer task, is shown as a block with its own button. It copies only that block, without the fence lines.
- **A draft prompt that works as pasted:** when the page does not know the file's path, the placeholder is gone. The page shows the instructions and says that the blueprint's full text is added when you copy.
- **The branch in the prompt:** the prompt names the blueprint's branch while the default branch does not have the file yet.
- **A reason when there is no prompt:** a `built` or `done` blueprint's page says so in one line, and `blueprint.py render` prints the `no-prompt` warning.
- **The skill knows about it:** the blueprint's `SKILL.md` and the adapters that describe rendering say to check for the prompt before showing an open blueprint's page.

**Constraints:**

- Briefs got these rules in [pull request 98](https://github.com/shawn-sandy/devrelay-agent/pull/98). Use the same wording and behavior, with one shared copy of the code: the brief's page is already built from the blueprint's.
- Brief pages and their prompts must not change. A blueprint that is on the default branch keeps today's prompt, word for word.
- A draft's prompt still says to get approval before changing code. The parts, Build Team and open question lines stay.
- A branch name or path that contains one of the page's placeholders must stay plain text. This was a real bug in pull request 98.
- Progress counts and the Python check results must not change.
- Each button has a name that tells it apart for screen readers, works from the keyboard and says whether the copy worked. The page loads nothing from the network.
- Assumed: a UI preview gets no Copy button. Its HTML is shown as a live picture, not as a code block.
- Not included: a live region for copy results, hiding the buttons in print, a better guess at the default branch when a clone does not record it, or updating pages that already exist.

**Acceptance criteria:**

- [x] A draft blueprint with code fences and a `</script>` tag, rendered outside a repository, gives a prompt with its full markdown unchanged, the "get my approval" line and no placeholder. A new test fails before the change and passes after.
- [x] Tests show that a blueprint on the default branch keeps its exact prompt, with lanes and without, and that one only on another branch gets the branch line.
- [x] In a browser, opened directly and inside a frame, blocks in a step, a check, a developer task and a free-text section each copy exactly themselves, and the build prompt's button copies the full prompt.
- [x] In a browser, a `built` and a `done` blueprint show the one-line reason and no prompt button, and a test shows that `render` prints the warning.
- [x] A test shows that branch names and paths containing each page placeholder stay plain text on blueprint and brief pages.
- [x] The brief tests still pass with the same expected prompts and copied text (only names of internal code in them may change), both HTML pages match their sources, the changelog has an entry, and the full test suite and `validate_marketplace.py` pass.

**Verification:** Render a valid two-lane blueprint as a draft in a folder outside any repository. Open the page, copy its prompt and paste it into a new agent session in an empty test repository. The agent sums up the right blueprint, with its lanes in order, and asks for approval before it changes anything. Then copy the code block inside one of its steps with its own button.

Ran: rendered a two-lane draft blueprint outside any repository, copied its prompt in Chrome and gave it to a fresh subagent in an empty test repository, because the command-line agent was not signed in. It summed up the right blueprint, put the dialog lane before the lead lane, asked for approval and changed nothing. As a subagent it may have seen the request to build this brief. In Chrome, the button in step 1 copied exactly that step's code block.

**Delivery:** One pull request to DevRelay with the test output and a picture of a draft blueprint's page. Merging and releasing each need a separate yes.

Prompt to copy, once this brief is approved and saved:

```text
Build the implementation brief at `docs/devrelay/2026-12-27-blueprint-copy-rules-brief.md`: "Blueprint pages follow the same copy rules as briefs".
Repository: shawn-sandy/devrelay-agent.
Read it all first; it is the working contract. If the file is missing or still a draft, stop and ask me.
Implement within scope and test against the acceptance criteria. Set `status: in-progress` when you start, and tick a criterion (`- [x]`) in the markdown only after it passes.
Run every check yourself. Leave one you cannot finish open, with an indented `Blocked:` line: what you tried, what stopped it.
Then do the walk under Verification once, and add a `Ran:` line there saying what you ran and what you saw.
Keep its published page (`artifact:` in the front matter) in step: after every tick and status change, republish it as the implementation-brief skill's references/delivery.md says.
Stop before committing, pushing or merging, and report what passed and what did not.
```

**Approval:** Approved by Shawn on 2026-12-27.
