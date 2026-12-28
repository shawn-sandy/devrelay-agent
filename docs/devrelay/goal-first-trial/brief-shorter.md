# Implementation brief: Blueprint pages follow the same copy rules as briefs

**Goal:** A blueprint's page copies the same way a brief's page does. Every code block has its own Copy button, and an open blueprint's prompt works as pasted. Today a draft's prompt has a placeholder where the file path should be, and code blocks cannot be copied on their own.

**Scope:**

- A Copy button on every fenced code block in any section, also inside a step, a check or a developer task. It copies only that block, without the fence lines.
- A draft prompt with no placeholder. When the page does not know the file's path, it shows the instructions and says that the blueprint's full text is added when you copy.
- A prompt that names the blueprint's branch while the default branch does not have the file yet.
- One line on the page of a `built` or `done` blueprint that says why it has no prompt, and the `no-prompt` warning from `blueprint.py render`.
- Skill and adapter instructions that say to check for the prompt before showing an open blueprint's page.

**Constraints:**

- Match the wording and behavior briefs got in pull request 98, from one shared copy of the code: the brief's page is already built from the blueprint's.
- Brief pages and their prompts do not change. A blueprint on the default branch keeps today's prompt, word for word. A draft's prompt keeps its approval, parts, Build Team and open question lines.
- A branch name or path that contains one of the page's placeholders stays plain text. This was a real bug in pull request 98.
- Progress counts and the Python check results do not change.
- Each button has its own name for screen readers, works from the keyboard and says whether the copy worked. The page loads nothing from the network.
- Assumed: a UI preview gets no Copy button, because it is shown as a live picture.
- Not included: a live region for copy results, hiding the buttons in print, a better guess at an unrecorded default branch, or updating existing pages.

**Acceptance criteria:**

- [ ] A draft with code fences and a `</script>` tag, rendered outside a repository, gives a prompt with its full markdown unchanged, the "get my approval" line and no placeholder. A new test fails before the change and passes after.
- [ ] Tests show that a blueprint on the default branch keeps its exact prompt, with and without lanes, and that one only on another branch gets the branch line.
- [ ] In a browser, opened directly and in a frame, blocks in a step, a check, a developer task and a free-text section each copy exactly themselves, and the prompt's button copies the full prompt.
- [ ] In a browser, a `built` and a `done` blueprint show the reason and no prompt button, and a test shows that `render` prints the warning.
- [ ] A test shows that branch names and paths containing each page placeholder stay plain text on blueprint and brief pages.
- [ ] The brief tests pass with the same expected prompts and copied text (only names of internal code in them may change), both HTML pages match their sources, the changelog has an entry, and the full test suite and `validate_marketplace.py` pass.

**Verification:** Render a valid two-lane draft outside any repository, copy its prompt from the page and paste it into a new agent session in an empty repository. The agent sums up the right blueprint, with its lanes in order, and asks for approval before it changes anything. Then copy the code block inside a step with its own button.

**Delivery:** One pull request to DevRelay with the test output and a picture of a draft's page. Merging and releasing each need a separate yes.

Prompt to copy, once this brief is approved and saved:

```text
Build the implementation brief at `docs/devrelay/2026-12-27-blueprint-copy-rules-brief.md`: "Blueprint pages follow the same copy rules as briefs".
Repository: shawn-sandy/devrelay-agent.
Read it all first; it is the working contract. If the file is missing or still a draft, stop and ask me.
Implement within scope and test against the acceptance criteria. Set `status: in-progress` when you start, and tick a criterion (`- [x]`) in the markdown only after it passes.
Run every check yourself. Leave one you cannot finish open, with an indented `Blocked:` line: what you tried, what stopped it.
Then do the walk under Verification once, and add a `Ran:` line there saying what you ran and what you saw.
Stop before committing, pushing or merging, and report what passed and what did not.
```

**Approval:** Approved by Shawn on 2026-12-27.
