---
status: done
created: 2026-12-26
updated: 2026-12-27
repo: shawn-sandy/devrelay-agent
branch: fix/brief-copy-prompt
priority: Medium
difficulty: Small
issue: https://github.com/shawn-sandy/devrelay-agent/issues/94
artifact: 35189530-2bd5-4530-9682-cbaca0e3cbd2
published: 099897f3481c
---

# Implementation brief: Every brief page has a prompt to copy

**View:** [published page](https://claude.ai/artifact/7ZH9TGo7y4W3oivGM97CTs)

**Issue:** [#94](https://github.com/shawn-sandy/devrelay-agent/issues/94)

**Goal:** Every brief that can still be built shows a prompt you can copy and paste into a coding agent, starting with the first draft. Every other copy block on the page can be copied with one click too. Today a draft's page leaves the prompt out and does not say why, and a code block written in the brief has no button.

**Scope:**

- **A prompt without a saved file:** when the page does not know the brief's path in a repository, the prompt is still there, and the copied text includes the whole brief. The agent needs nothing else.
- **A short page:** the page shows the instructions and says that the brief's text is added when you copy. It does not print the brief twice.
- **A button on every copy block:** each fenced code block in the brief, in any section, has its own Copy button that copies only that block.
- **A reason when there is none:** a `built` or `done` brief still has no prompt, and its page says so in one line.
- **The skill knows about it:** `SKILL.md` and `references/delivery.md` say that every page for an open brief has a build prompt, and to check for it before showing the page.

**Constraints:**

- Cause: drafts are rendered outside the project, as the skill says to. `render` then finds no repository path, and `buildPrompt` in `assets/brief.js` returns nothing without one. Blueprints use a placeholder path instead, so they always show a prompt.
- A brief with a known path keeps today's prompt, word for word. A draft's prompt still tells the agent to get approval before changing code.
- Edit `assets/brief.js`, then rebuild `brief.html` with `brief.py shell`. The page still loads nothing from the network.
- Each Copy button has a name that tells it apart for screen readers, works from the keyboard, and says whether the copy worked, as the existing button does.
- [Issue 94](https://github.com/shawn-sandy/devrelay-agent/issues/94) reports this bug and is reopened for this work.
- Open pull request 29 also edits `SKILL.md` and `delivery.md`. Whichever merges second needs a rebase.
- Assumed: the prompt belongs on the page, not in the markdown file.
- Assumed: a full copy of the brief is better than a placeholder path, which you would have to fill in by hand.
- Assumed: a copy block is a fenced code block. Short code inside a sentence gets no button.
- Not included: blueprint pages (their placeholder path and their code blocks), or updating pages that already exist.
- Added at Shawn's request on 2026-12-27, to finish issue 94: the prompt names the brief's branch while the default branch does not have the brief, which is the one exception to "word for word", and `render` prints a warning when it leaves the prompt out.

**Acceptance criteria:**

- [x] A draft with code fences and a `</script>` tag, rendered outside a repository, gives a prompt that holds its full markdown unchanged and the "get my approval" line. A new test fails before the fix and passes after.
- [x] A brief inside a repository gives exactly the same prompt as before, shown by a test against the current text.
- [x] A `built` and a `done` brief show the one-line reason and no build prompt button, shown in a browser.
- [x] In a browser, both opened directly and inside a frame, the build prompt's button puts the full prompt on the clipboard.
- [x] In a browser, a brief with two code blocks in different sections shows a Copy button on each, and each copies exactly its own block, without the fence lines.
- [x] The rebuilt `brief.html` matches `brief.js`, the changelog has an entry, and the full test suite and `validate_marketplace.py` pass.

**Verification:** Render a valid brief as a draft in a folder outside any repository, which is how drafts lose their prompt today. Open the page, copy the prompt and paste it into a new agent session with no other context. The agent sums up the right brief and asks for approval before it changes anything. Then open this brief's page and copy the prompt under Delivery with its own button.

Ran: rendered a draft with a code block and a `</script>` tag outside any repository, copied its prompt in Chrome, and gave it to a fresh subagent in a throwaway repository, because the command-line agent was not signed in. It summed up the right brief, asked for approval and changed nothing. It could also see the request to build this brief, so it was not fully without context. Then opened this brief's rendered page in a sandboxed frame, not at its claude.ai address: the button under Delivery copied that prompt exactly. For the 2026-12-27 addition: rendered a brief saved on a new branch of a cloned repository, and the prompt copied in Chrome named that branch; rendering this brief, which is `done`, printed the warning.

**Delivery:** One pull request to DevRelay with the test output and a picture of a draft's page. Merging and releasing each need a separate yes.

Prompt to copy, once this brief is approved and saved:

```text
Build the implementation brief at `docs/devrelay/2026-12-26-brief-copy-prompt-brief.md`: "Every brief page has a prompt to copy".
Repository: shawn-sandy/devrelay-agent.
Goal: every brief that can still be built shows a prompt to copy, starting with the first draft, and every code block on the page has its own Copy button.
Read it all first; it is the working contract. If the file is missing or still a draft, stop and ask me.
Implement within scope and test against the acceptance criteria. Set `status: in-progress` when you start, and tick a criterion (`- [x]`) in the markdown only after it passes.
Run every check yourself. Leave one you cannot finish open, with an indented `Blocked:` line: what you tried, what stopped it.
Then do the walk under Verification once, and add a `Ran:` line there saying what you ran and what you saw.
Stop before committing, pushing or merging, and report what passed and what did not.
```

**Approval:** Approved by Shawn on 2026-12-26, with issue 94 reopened.
