---
name: live-verification
description: Verify a feature, patch, plugin, skill, or integration in its real runtime using isolated test data, exact build identity, acceptance scenarios, independent readback, evidence-based results, and safe test cleanup. Use when asked for live verification, end-to-end acceptance testing, smoke testing, real-world regression testing, verification before merge or release, or cleaning up artifacts from a verification run. Do not substitute static checks for actual execution.
---

# Live Verification

Test the behavior the user requested, not just the code that describes it. Use the tools and runtime available to the current agent: browser UI, API, CLI, app, test instance, or other documented authorized surface. Keep the workflow portable, with no required vendor or tool.

## Establish the test scope

- Read the approved brief, change diff, acceptance criteria, and repository or project instructions when available. Identify the exact build, revision, version, branch, or artifact. Record the expected behavior and what must not change. Resolve major ambiguities before accepting a high-risk change.
- Choose the smallest representative test run: typically a happy path, a negative or edge case, and a regression or protection case. For writes, include preview/confirmation or cancellation when supported, wrong-target and stale-state protection, and persistence readback. For multi-item actions, include selective execution, duplicate/retry behavior, and partial failure handling when relevant.
- Use a disposable workspace, fixture, test account, branch, isolated plugin install, or clearly scoped test records. Do not change production data, settings, or live customer accounts just to test. Obtain approval when a necessary test would exceed the authorized scope or create an irreversible side effect. Use read-only checks otherwise.

**Source alone.** Mark keyboard behavior and visible focus unverified until observed on a running fixture. Describe the Tab sequence and expected focus indicator for the tester. In read-only scope, use an existing authorized fixture without writes. Skip setup, mutation and cleanup that would change state. If no fixture is available, report the blocked live check and continue independent inspection.

## Run the checks

1. Run relevant automated tests, static validation, and lint when available. Count actual results; separate skipped checks and failures. These checks do not establish live behavior.
2. Install, deploy, or launch the exact candidate in the isolated runtime. Verify its version or revision and capabilities before testing. If a required tool or runtime is unavailable, try a documented permitted alternative; do not simulate a passing live result.
3. Record the baseline: exact target identity, initial state, relevant permissions, and expected change. Use realistic inputs. Run the actual feature as a user would, observing its interface and outputs. Do not supply expected answers merely to obtain a passing result.
4. For each mutation, verify the intended target and old state before applying it. Exercise the feature's approval gate where applicable; never act on an unapproved or stale preview. Reopen, reload, or independently query the same stable target after the action. A success message alone is not evidence; check actual persisted state, unchanged protected targets, and any observable side effects. Do not blindly retry uncertain writes.
5. Exercise negative and regression scenarios independently. Verify cancellation, missing permissions or unavailable tools, invalid or stale inputs, retry/idempotency, and partial outcomes as relevant. Keep tests bounded and do not expand scope without approval. If a meaningful defect appears, reproduce it, document expected versus actual behavior, and keep the candidate out of merge-ready status until resolved. If authorized to fix it, retest the new exact build and affected scenarios.
6. When requested, check CI status, review findings, and merge readiness against the same revision. After an authorized merge or release, verify the actual merged state, published version, release workflow result, and inclusion of the intended change; do not confuse a merge with a published or deployed release.

## Clean up test artifacts

- At setup, record every disposable resource created or installed for the run (exact identity, scope, ownership, and intended cleanup), and identify pre-existing resources that must remain unchanged.
- After testing, preserve the evidence first, then remove only explicitly disposable artifacts created for the run when cleanup is authorized. Include temporary plugins, test accounts, conversations, fixtures, files, and environments as applicable. Prefer reversible cleanup; obtain explicit approval for permanent deletion or changes outside the agreed scope.
- Verify the exact target and current state immediately before each removal. Never remove the production plugin, existing installation, saved content, or unrelated resources. Use the host's supported uninstall, archive, or removal tools, not guessed paths or bulk deletion.
- Independently read back the state after cleanup. Confirm the test artifact is gone or disabled and protected resources remain. If a tool is unavailable, ownership is uncertain, or cleanup fails, stop that action and report what remains. Retain artifacts needed to reproduce unresolved defects unless their removal is authorized and evidence is preserved.

## Report

Use a short evidence-based report:

- Candidate version/revision and isolated test surface.
- Scenario | Expected | Actual evidence | Pass / Fail / Blocked / Not run.
- Automated results, separately from live results.
- Defects, limitations, and any untested scenarios; no unsupported claims of comprehensive coverage.
- Merge/release readiness: ready, conditional, or blocked, with reasons. Do not merge, publish, deploy, send external messages, or change production unless already authorized.
- Cleanup: removed, retained, blocked, or not applicable; identify any remaining disposable resources and confirm protected resources were preserved.
- Preserve a useful test record in the requested destination; do not expose private test identifiers, sessions, or sensitive data in public reports.

Keep a small task small. Select additional cases when the risk warrants them, rather than turning each live verification into a large test plan.

## Example

For a chat renaming feature: verify suggestion-only leaves the title unchanged; preview the exact old/new title for a disposable conversation; confirm and independently reopen the same conversation; cancel a second preview; preview a scoped batch with an explicitly protected title; approve only an eligible row and verify the protected title remains; change a disposable title after preview and confirm the stale request skips the write. Report actual observed titles and candidate version, and explicitly distinguish untested wrong-target or multi-row failure cases.
