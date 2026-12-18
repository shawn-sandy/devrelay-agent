# Handoff note and token rules

Load this file when writing the contract or handing a part to a worker.

## Contract file

Keep it short. For each slot record:

- Slot id and the file it lives in.
- Props type name (from the shared types file).
- States it must render.
- Components, design tokens, and conventions it must use, with the source of each convention.

Add the locked decisions and the developer's answers about conventions at the top.

## Handoff note for each part

```
Build the <slot-id> part.
Read: the contract, the shared types, the shared figures module, excerpts/<slot-id>.html, and these components: <list>.
Write: <component path> and its tests or stories.
Follow the conventions listed in the contract.
Props: <PropsType>. Leave shared files alone; if the contract is wrong, stop and say why.
States: <list>.
Budget: <time and tokens>; <finish quickly | use what is available>.
Done when the type checks, linters, and this part's tests pass.
Report in ten lines or fewer: files written, states covered, anything not done.
```

## Token rules

- Only the take-stock step reads the whole prototype and searches the repository for conventions. Workers get excerpts and the contract.
- Workers do not read each other's output; they meet only through the contract.
- Reports are short summaries, not code. Read files at stitch time only when needed.
- Reuse existing components and tokens instead of restyling from scratch.
- When the host lets you choose, use a lighter, cheaper worker for well-specified parts and the strongest available worker for the contract and the stitch.
