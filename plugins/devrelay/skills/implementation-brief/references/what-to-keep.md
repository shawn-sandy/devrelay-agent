# What a brief keeps, and what it leaves to the builder

Load this when you write a first draft, and again for the trim after the gap check. It is for briefs only: a blueprint is a full spec, and its exact details are the point of it.

**Keep a detail only if a capable builder who reads the code would otherwise get it wrong.** The brief says what must be true, what is already decided and how it will be proven. The builder works out how.

## Always keep

- The developer's decisions, hard limits and test findings, each with its reason. If you are not sure whether the developer decided something, keep it.
- Every scope item, acceptance criterion and developer task, and the Verification walk. Their wording can get shorter; none is dropped.
- Exact detail where a mistake is costly: security, data, money, releases, shared file formats, and names or commands that something else relies on.
- Order, where it matters.

## Leave out

- How to do it: step-by-step methods, file-by-file instructions, function names and code the developer did not choose.
- What the code, the repository's own rules or ordinary good practice already say.
- Long background, and anything said in more than one place. Say it once, where it is needed.

A method earns its place when the developer chose it, a test or a past failure showed that it matters, or something else depends on it. Give that reason with it.

| Instead of | Write |
| --- | --- |
| "Draw the host in `src/scenes.ts` and `src/render.ts`: full frame for `host`, and for `split` the scene in a top panel of about 38% with the host below." | "Show the host full frame, or below the scene in a split, with the scene in about the top 38%." |

## The trim

Once, after the gap check and before asking for approval, reread the draft line by line against this rule and cut or shorten what fails it. Never cut from the list under Always keep.

Then compare the result with the draft before the trim, item by item, because a shorter sentence easily loses a condition. Put back every decision, reason for a decision, limit, deliverable and check condition that is gone or means something else.

Then run the check. It gives a reminder for a new draft over 600 words. Code blocks and the developer's own tasks do not count. Trim again if something can go. If everything left has earned its place, leave it and say so. The reminder never blocks approval, and it is no reason to drop a check.

Tell the developer in one line what was cut, such as "Trimmed the file list and two how-to notes", or that nothing was.

The limit lives as `MAX_WORDS` in `scripts/brief.py` and `assets/brief.js`.
