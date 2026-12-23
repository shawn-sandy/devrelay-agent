# Handoff note and token rules

Load this file when writing the spec or handing a part to a worker.

## Spec file

Keep it short. For each slot record:

- Slot id and the file it lives in.
- Props type name (from the shared types file).
- States it must render, and its quality requirements.
- Path of its reference excerpt (from the source's reference file), chosen before approval.
- Data calls and fixtures it uses.
- Checks that apply to it alone.
- Components, design tokens, and conventions it must use, with the source of each convention.

Add the locked decisions, the developer's answers, the privacy rule, shared-file owners, every check with its pass condition and scope (per part or whole page), the Open questions section (empty at approval), and the Follow-ups section at the top.

## Handoff note for each part

```
Build the <slot-id> part.
Read: the spec, the shared types, the shared figures module, <excerpt path from the spec>, and these components: <list>.
Write: <component path> and its tests or stories.
Follow the conventions listed in the spec.
Props: <PropsType>. Build against the fixtures named in the spec.
Leave shared files alone; request changes to them from their owner.
If the spec does not answer something, pause and send the question to the coordinator; do not guess.
States and quality requirements: <list>.
Budget: <time and tokens>; <finish quickly | use what is available>.
Done when this part passes the spec's per-part checks. The stitch step runs the whole-page checks.
For each check that expects a failure (a RED step), run it before writing the implementation and save the command and its output to a file.
Report in ten lines or fewer: files written, states covered, saved failure output, anything not done.
```

## Token rules

- Only the take-stock step reads the whole source and searches the repository for conventions. Workers get excerpts and the spec.
- Workers do not read each other's output; they meet only through the spec.
- Reports are short summaries, not code. Read files at stitch time only when needed.
- Reuse existing components and tokens instead of restyling from scratch.
- When the host lets you choose, use a lighter, cheaper worker for well-specified parts and the strongest available worker for the spec and the stitch.
