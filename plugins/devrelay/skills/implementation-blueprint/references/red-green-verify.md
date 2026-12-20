# Red-green-verify

A phase shape for `## Steps` that makes a test fail before any implementation exists. The phases are ordinary `### Phase:` headings; the discipline lives in each step's `Verify:`.

## When it applies

- **Use it** when steps create or change application code and the repository has a test runner (a `test` script, a vitest, jest, pytest or `go test` setup, an existing test folder).
- **Skip it** for docs, plans and metadata, where nothing can fail for the right reason.
- **Ask once** when it is close: code with no runner (standing one up is extra scope), config-only edits, or a spike. Offer red-green-verify or single-pass steps, and say which you would pick.

## Phases

Number steps 1, 2, 3 across all phases.

**`### Phase: RED`.** Write the tests only, run them, and capture the failure. The `Verify:` asks for the failing output and the expected reason, for example: "`npx vitest run src/theme` fails with `expected dark, received light`". A test that errors on a missing import has not gone red; it has not run.

**`### Phase: GREEN`.** Write the minimum implementation that turns RED green, with one step per source change and a re-run after each. Put a cap in the phase's last step: "if tests still fail after 8 attempts, stop and report the failing assertion, the last change tried and what was ruled out; do not report success." Anything the RED tests do not demand goes to Follow-ups.

**`### Phase: VERIFY`.** Run the full suite, lint and type check as separate steps with the exact commands. Only when the plan touches UI, add a pass over the affected pages: layout holds, interactive targets are at least 44 by 44 px, and the console shows no errors. Report measured values, never a screenshot alone. Keep this phase consistent with `## Verification`.

**`### Phase: SHIP`** (optional). Add it only when the developer asked to land the change. It commits and opens the pull request, with the RED failure and the GREEN pass in the description as evidence. Before calling a failing CI check a code defect, rule out a quota or billing block. When in doubt, leave SHIP out.

## Running servers

Some hosts block background processes. Instead of "start the server in the background, then call it", write a small foreground script in the project's own language. It starts the server as a child process, polls until it answers with success, asserts, exits non-zero on failure, and stops the child when it finishes. Name it in `## Files`, and use its command as the step's `Verify:`.

## Effect on the rest of the spec

Record in `## Decisions` that the plan is red-green-verify and why. Expect about a third more steps; that is not a reason to split the plan.
