# What a plan keeps, and what it leaves to the builder

Briefs and blueprints share this rule. Load it when you write a first draft, and again for the trim after the gap check.

**Keep a detail only if a capable builder who reads the code would otherwise get it wrong.** The plan says what must be true, what is already decided and how it will be proven. The builder works out how.

## Say why, and show what changes

Every proposed change says why, in one line; a blueprint step's `Why:` does this. For a change to wording only, or one nobody can see, that is enough.

A change to how something looks or where it sits also shows both sides:

- **Before:** a screenshot of how it looks now. Check that it holds no private data and show it with the draft. Once the plan is approved, save it beside the record as `<record name>-before.png` (add a word for each further one) and name that path in the plan. The page cannot display the file, and the issue push does not take it; commit it with the record when building.
- **After:** in a brief, a few lines of text sketch in a code block, because its page does not show previews. In a blueprint, a `## Previews` item that follows `ui-previews.md`.

If the screenshot cannot be taken, or would be hard to include, leave it out and say so in the plan in one line.

## Always keep

- The reason for each change, its before screenshot path and its after sketch.
- The developer's decisions, hard limits and test findings, each with its reason. If you are not sure whether the developer decided something, keep it.
- Every scope item, acceptance criterion and developer task, and the Verification walk. Their wording can get shorter; none is dropped.
- Exact detail where a mistake is costly: security, data, money, releases, shared file formats, public names, file names or commands that another lane or a later step relies on, and which lane owns which files.
- The order of steps, where the order matters.

## Leave out

- How to do it: step-by-step methods, file-by-file instructions, function names and code the developer did not choose.
- What the code, the repository's own rules or ordinary good practice already say.
- Long background, and anything said in more than one place. Say it once, where it is needed.

A method earns its place when the developer chose it, a test or a past failure showed that it matters, or another part of the build depends on it. Give that reason with it.

| Instead of | Write |
| --- | --- |
| "Draw the host in `src/scenes.ts` and `src/render.ts`: full frame for `host`, and for `split` the scene in a top panel of about 38% with the host below." | "Show the host full frame, or below the scene in a split, with the scene in about the top 38%." |

A lane marked for a smaller model may keep more detail.

## The trim

Once, after the gap check and before asking for approval, reread the draft line by line against this rule and cut or shorten what fails it. Never cut from the list under Always keep.

Then compare the result with the draft before the trim, item by item, because a shorter sentence easily loses a condition. Put back every decision, reason for a decision, limit, deliverable and check condition that is gone or means something else, such as work named only in a file list, or what a test must cover. For a blueprint, use a fresh reader for this where the host has one.

Then run the check. For a new draft it gives a reminder when a brief is over 600 words, a blueprint is over 2,000, or a step is over 60. Code blocks and the developer's own tasks do not count toward the total; code inside a step counts toward that step. Trim again if something can go. If everything left has earned its place, leave it and say so. The reminder never blocks approval, and it is no reason to merge steps, drop a check or offer a split.

Tell the developer in one line what was cut, such as "Trimmed the file list and two how-to steps", or that nothing was.

The limits live as `MAX_WORDS` in `scripts/brief.py` and `assets/brief.js` of implementation-brief, and as `MAX_WORDS` and `MAX_STEP_WORDS` in `scripts/blueprint.py` and `assets/blueprint.html`.
