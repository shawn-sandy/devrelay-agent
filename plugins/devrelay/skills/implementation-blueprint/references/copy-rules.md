# What can be copied from the page

Briefs and blueprints share these rules, and their pages share the code. Load this before you show or publish the page of either one.

## The build prompt

The page of an open record (`draft`, `approved` or `in-progress`) has a Build prompt section with a Copy button, starting with the first draft. Check that it is there before you show or publish the page. If it is missing, the record has an error to fix, or the page came from an older version of the skill: fix the markdown and render again.

- **The page knows the file's path** (the record is inside a repository): the prompt names it.
- **It does not** (a draft in a scratch folder, or a page filled by hand): the page shows the instructions and says that the full text is added when you copy. That is expected, and the agent that gets the prompt needs nothing else.
- **The default branch does not have the file yet:** the prompt also names the branch that was checked out at the render. Render again after switching branches, and push the branch before anyone else uses the prompt.
- **`built` or `done`:** there is no prompt. The page says so in one line, and `render` prints a `no-prompt` warning. The warning is expected and needs no fix.

## Code blocks

Every fenced code block has its own Copy button, in every section, also inside a step, a check or a developer task. It copies only that block, without the fence lines. A UI preview in a blueprint has none: the page shows it as a live picture. Short code inside a sentence has none either.
