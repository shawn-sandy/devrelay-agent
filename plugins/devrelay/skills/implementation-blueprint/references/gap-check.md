# Checking a first draft for gaps

Load this right after the first draft of an implementation brief or blueprint is written and shown, before asking for approval. Both skills follow the same rules. Questions asked before drafting settle what to write; this check looks at what was written.

## When to run it

Run it once per document, by itself: the developer does not have to ask. "Create it and build it" in one go still gets the check before building.

- Do not run it again after a revision, unless the developer asks for another one.
- A brief that becomes a blueprint is a new document and gets its own check. Do not ask again anything the developer already answered.

## Look for gaps

Reread the draft as someone who has to build it and was not in the conversation, and look for:

- a change with no reason, or a visible one that nothing shows (see `what-to-keep.md`);
- a missing case: an error, an empty state, an edge, or what happens when someone says no or stops halfway;
- a check that is weak, cannot be tested, or would pass while the goal still fails;
- a check with no settled way for the agent to run it, or one only a person can make that is not under Developer handoff (see `checks.md`);
- an assumption the draft does not state, or states as a fact;
- a conflict with the code, with the repository's rules, or with something the developer said;
- work only the developer can do that is on no checklist.

Fix every gap that the code, the documents or the conversation already answers. Keep as a question only what changes scope, approach or acceptance. Something bigger than the request is a follow-up, not a question.

## Report the review

Always tell the developer the result, before asking anything about the draft, so they never have to ask whether the check ran. Keep it short and plain:

- **Ran:** the gap review ran on this draft.
- **Found:** how many gaps, or that it found none.
- **Fixed:** what you fixed yourself, one line each, or nothing.
- **Left:** each open point in one line, or nothing.

If anything is left, end by offering to walk through it, one point at a time.

## Interview the developer

On a yes, ask the questions that are left one at a time, the most important first, and wait for each answer before the next. Each question says in one sentence why it matters and gives your recommended answer. Word it so that it makes sense read aloud, with nothing on screen, and use whatever way the host has to ask. Let an answer change or remove the questions after it.

- **The developer says no to the walk, or stops early** ("that's enough", "just go with it"): take the recommended answer for every question left. A declined walk counts as stopping early.
- **No gaps that need the developer:** the report says so; offer no walk and go on. Never invent a question to have one.
- **No one to ask:** give the report, ask nothing and take the recommended answers.

## Update the draft

1. Put the answers and your own fixes into the draft, then trim it once as `what-to-keep.md` says. Write each recommended answer nobody confirmed as a line starting with `Assumed:`. In a brief it goes under Constraints. In a blueprint it goes under `## Decisions` when the developer stopped early, because approving the blueprint settles it, and under `## Open Questions` when there was no one to ask.
2. Run the document's check. For a brief, the size rule applies now, not before the interview.
3. Refresh the view, then ask for approval. Say in a line or two what the gap check changed, and name every assumed answer.

An answer in the interview is not approval of the document.
