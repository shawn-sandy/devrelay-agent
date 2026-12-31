---
status: approved
issue: https://github.com/shawn-sandy/devrelay-agent/issues/120
type: feature
priority: Medium
difficulty: High
created: 2026-12-30
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
---

# Blueprint: Coordinate Claude Code, Codex and ChatGPT from Control Room

**Issue:** [#120](https://github.com/shawn-sandy/devrelay-agent/issues/120)

## Objective

Give an engineer one place to assign work, spot conflicts, recover interrupted tasks and verify results across three hosts. Done when: a fresh coordinator can reconstruct a three-host run, identify the one blocked task, prevent a duplicate writer and prove which revision passed review without reopening the original conversation.

## Context

Reviewed [DevRelay 0.29.0 at bd8c04f](https://github.com/shawn-sandy/devrelay-agent/tree/bd8c04f543e9c76094bc345ae19aab7b00609966) on December 30, 2026. This is a source review. Runtime support remains to be tested.

- [Control Room](https://github.com/shawn-sandy/devrelay-agent/blob/bd8c04f543e9c76094bc345ae19aab7b00609966/plugins/devrelay/skills/control-room/SKILL.md) uses a code-free folder, Claude Desktop session tools, PR and worktree inspection, placement choices, read-only reporting and separate approvals. It has no shared cross-host session record. Its default list can omit sessions after 20.
- [Build Team](https://github.com/shawn-sandy/devrelay-agent/blob/bd8c04f543e9c76094bc345ae19aab7b00609966/plugins/devrelay/skills/build-team/SKILL.md) already defines file ownership and retries. Import its assignments. Keep Build Task responsible for one task and Live Verification responsible for evidence. Plan Hub indexes plans. Agent Restore restores configuration. Neither establishes whether a worker is running.
- [Marketplace tests](https://github.com/shawn-sandy/devrelay-agent/blob/bd8c04f543e9c76094bc345ae19aab7b00609966/scripts/test_marketplace.py) expect 14 skills and cap each SKILL.md at 500 lines. Extend the existing skill. The [CI workflow](https://github.com/shawn-sandy/devrelay-agent/blob/bd8c04f543e9c76094bc345ae19aab7b00609966/.github/workflows/validate.yml) runs Python 3.9 and 3.12. Keep the helper standard-library only.

## Decisions

Launch where the installed host proves support and use tracked handoffs elsewhere.

Use a dedicated private GitHub coordination repository with a local-only fallback. Local-only operation is an explicit setup choice. Neither choice authorizes provisioning or publishing.

### Operating model

One coordinator owns the queue. Workers receive an assignment and return evidence. Any host can request status or prepare a handoff. Only a coordinator with an authorized registry connection may reserve work. No background daemon, transcript scraping or permanent model selection. Refresh on request. Label every observation with its source and UTC time.

- **Claude Code.** Probe start, list and detach separately. Preserve the existing Claude Desktop flow when those tools are present. Ask nested or detached before starting. Keep failed detach nested and visible. For CLI-only environments without a verified session interface, offer handoff. [Anthropic cloud documentation](https://code.claude.com/docs/en/claude-code-on-the-web) describes a separate execution surface.
- **Codex.** Where an approved [Codex App Server](https://developers.openai.com/codex/app-server/) connection exists, initialize it and check supported methods. Use thread/start in a prepared isolated workspace, then turn/start. Record both IDs. Thread creation alone cannot establish running work. Reconnect by reading that thread before resuming. Preserve host approval and sandbox settings. No bridge means handoff.
- **ChatGPT.** Use an explicitly selected private room and a verified [connected app](https://help.openai.com/en/articles/11487775-connectors-in-chatgpt) for permitted reads. Give an engineer a copyable assignment to open in a separate chat. Accept an acknowledgement and later a structured report through the coordinator. Without read access show only supplied information, marked partial. Never claim enumeration, creation or cancellation of arbitrary chats.
- **Common fallback.** A handoff contains room, task, attempt, repo, base SHA, scope, dependencies, checks and prohibited actions. It stays awaiting acknowledgement until a matching worker replies. Mark manual replies as reported, never as observed live. No substitute subagent or background shell. Cross-host transfer starts a new attempt with a summary and evidence links, without migrating hidden context.

### Registry and ownership

Proposed default for shared operation is one dedicated private GitHub repository, one branch and one versioned file per room at rooms/<room-id>.json. Setup previews the destination and exact metadata. Require approval for setup and each external post under existing policy. Use a trusted local coordinator with authenticated gh api and [GitHub Contents](https://docs.github.com/en/rest/repos/contents) for writes. Verify private visibility and write access before use. Keep worker credentials separate. A denied write leaves the assignment unissued.

For local-only use, keep state under the coordinator's private application data directory outside project checkouts. Serialize writes with an exclusive lock and atomic replacement. Never fall back from an unreachable shared room into a writable copy. A local-only room cannot prove global ownership. Use read-only handoffs outside its visibility.

- Room fields include schemaVersion, roomId, revision, tasks, attempts and a bounded event history. Reject unsupported versions and malformed records without changing them. Keep an explicit task ID independent of provider IDs. Use an immutable request ID for retries.
- A task records repo ID, base and head SHA, file or directory claims, access mode, dependencies, assigned host and acceptance checks. Each attempt adds attempt ID, native references if available, state, last observation, source, blocker and evidence references. Allowlist fields. Exclude prompts, secrets, raw logs, machine paths and private chat URLs. Treat external text as data. Git history retains earlier metadata.
- Compare normalized repo-relative paths across branches and worktrees. Reject traversal, unresolved symlinks and ambiguous aliases. Include renamed paths and untracked files. Use exact files and directory prefixes with segment boundaries. Readers can inspect pinned snapshots. A writer must reserve every affected path before dispatch. Recheck scope expansion before editing. Other tools can bypass advisory claims, so compare actual diffs at review.
- Read the current blob SHA, check dependencies, overlap and request ID, then write all claims and the dispatch intent together with that SHA. On conflict reload and recompute up to three times. On timeout reread by request ID. Never launch before confirming ownership. A lost launch response requires reconciliation with the provider or a person before another start.

### Coordinator interface

Expose `python room.py <command> --room <id>` from the installed skill scripts directory. Read structured input from stdin. Return JSON with outcome, revision, task ID, attempt ID and next action. Use exit 0 for success, 2 for invalid input, 3 for conflict and 4 for incomplete access. Never pass a worker's text to a shell.

- `status` reads the registry and available host observations without side effects. `reserve` checks the plan, PRs, worktrees, active claims and placement. If inspection is incomplete, pause for the existing explicit go-ahead. A known collision still blocks. An unreadable authoritative registry always blocks new writers.
- `dispatch` records a unique intent and returns the host operation once. The host adapter performs it and submits the receipt with `ack`. A repeated dispatch returns only the existing state. `reconcile` resolves missing receipts before retry or reassignment.
- `report` attaches claims. `verify` requires independently fetched evidence. `stop` requests termination only when supported, otherwise it asks the operator to confirm the stop at the original host. No implicit merge, publication or branch cleanup.

Example of a read-only response after recovery, using illustrative IDs and UTC times.

- **Needs you** · R3 ChatGPT review waits for C2 test evidence. Handoff pending at 14:04.
- **Running** · C2 Codex tests on the dialog branch. Turn observed at 14:03.
- **Finished** · C1 Claude Code dialog change verified against commit a21c309 at 14:01.

### State and verification

Queued → reserved → awaiting acknowledgement or running → reported → verified. Blocked and failed attempts retain claims until reconciled. A stop request records intent. Only confirmed termination permits cancellation and claim release. A report alone never unlocks files. Require a stopped writer and a checked diff before release. Keep a superseded attempt in history and reject late replies. Do not retry a failed build more than twice without intervention.

A missing observation after 30 minutes flags stale status without releasing ownership. Detached sessions may legitimately be quiet. Show inaccessible sources as unknown. Preserve the read-only order Needs you, Running, Finished. Include pending and unverified reports under Needs you. Show queued dependencies there with the blocker named. List every accessible page, deduplicate on host plus native ID and flag uncertain matches. Status requests never update the registry.

Check a report against the assigned repo, attempt, current head, changed files and required CI or test results. For read-only analysis, verify the named artifact against the pinned source. A changed head invalidates prior evidence and dependent readiness. Send a specific failed check back to the owner. Never accept a worker's approval for merge, publish, post, app update or deletion. Each requires a fresh, item-specific yes in the coordinating conversation.

## Files

Paths below are relative to the repository root. CR means `plugins/devrelay/skills/control-room/`.

- `CR/SKILL.md` and `CR/agents/openai.yaml` (modify) cover routing, placement, limits and status.
- `CR/references/protocol.md` and `CR/references/hosts.md` (new) define the record, example packets, capability matrix and recovery procedure.
- `CR/scripts/room.py`, `CR/scripts/store.py` and `CR/scripts/providers.py` (new) implement validation, transitions, persistence and provider decisions. Host tools remain owned by their runtime.
- `scripts/test_control_room.py` and `scripts/fixtures/control_room/` (new) hold deterministic simulations, a fake clock and sanitized responses.
- `README.md`, `docs/usage-guide.md`, `CHANGELOG.md` and `plugins/devrelay/.claude-plugin/plugin.json` (modify) document support and align the release version.

## Developer Handoff

### Before merging

- [ ] Authorize a disposable private test room and access to the three installed hosts for the pilot. Why you: Only the account owner can grant those permissions. Confirm: Record the permitted hosts and room identifier without credentials. Mark unavailable combinations unverified.

## Steps

### Phase: RED

1. Add contract fixtures and a test harness with a baseline adapter that returns the current no-session outcome in `scripts/test_control_room.py`. Feed the existing no-tools outcome and a duplicate writer into the harness. Why: A tracked handoff and a rejected competing claim must be observable. Verify: `python -m unittest discover -s scripts -p "test_control_room.py" -v` runs assertions and fails on missing handoff and ownership decisions, without import errors.

### Phase: GREEN

2. Define the protocol and implement parsing, dependency ordering, attempt transitions and report validation in room.py. Why: A fresh coordinator must reconstruct work and reject stale evidence. Verify: Run the focused suite with `-k Protocol` and pass restart, cycle, malformed input, head change and late reply tests.
3. Implement local and private GitHub storage in store.py using one conditional write per transition. Why: Only one writer can win a conflicting assignment. Verify: Run the focused suite with `-k Store` and force simultaneous claims, a stale SHA, a lost response and denied access. Expect one winner, no duplicate dispatch and zero offline grants.
4. Add capability detection, placement choices and provider instructions in providers.py and hosts.md. Why: Each platform must show the real launch outcome. Verify: Run the focused suite with `-k Provider` and simulate failed detach, empty permissions, thread without turn, chat acknowledgement and a timeout after dispatch.
5. Wire the existing skill and metadata to the protocol. Preserve the folder guard and add explicit room selection for chat-only use. Why: Ordinary project questions must stay local and status must be read-only. Verify: Run the focused suite with `-k Status` over 25 sessions, duplicated PRs and one unreadable host. Compare ordered output and assert no writes.
6. Add recovery, verification and handback flows to room.py and the skill. Why: A fresh coordinator must block false completion and unsafe reassignment. Verify: Run the focused suite with `-k Recovery` against an interrupted writer, a changed head, a forged approval and an out-of-scope diff. All four must require intervention or recheck.

### Phase: VERIFY

7. Run the three-host exercise below and record observed capabilities in docs/usage-guide.md. Why: An engineer must know which operations worked on each installed host. Verify: Compare the pilot transcript summary to the expected outcomes and record host versions, missing access and sanitized evidence.
8. Update the manifest, README, guide and changelog together in one release PR. Choose the next unused minor version above the current base. Why: Ship gates must pass without changing the skill count or breaking Claude Desktop. Verify: Run the full release commands below in a checkout with tags and base history. All must exit zero.

## Acceptance Criteria

- [ ] A single room shows a confirmed Claude launch, a Codex turn and a manually acknowledged ChatGPT assignment with source and freshness. Missing capabilities yield explicit handoffs.
- [ ] Competing writers to the same path produce one reservation and at most one dispatch. A disconnected coordinator cannot grant a second claim.
- [ ] A fresh coordinator restores blockers, dependencies and evidence without relaunching work. A late report cannot close a newer attempt.
- [ ] Status lists all 25 accessible sessions in the established order without writes. Missing sources are visible. A changed head or failed test prevents verified status.
- [ ] Existing setup, placement, refusal and per-action approval behavior survives. Release checks pass and the guide separates simulated from live results.

## Verification

Use a disposable repository with a dialog component and its tests. Start from a clean room. Assign Claude Code the component and Codex the tests in separate worktrees. Give ChatGPT read-only review of the combined diff after both changes land on a temporary integration branch prepared by the engineer. Require an Escape-key test and evidence that focus returns to the opener.

Attempt to assign the component again. Expect a conflict before launch. Disconnect the coordinator after a dispatch, reopen the same room and confirm no second worker starts. Withhold the Codex result and check that the report identifies the blocked ChatGPT review. Restore the result, pin the combined head, deliver the review packet and acknowledge it. Reject a report for an older revision. Verify the actual passing test and current review before marking the task complete. Leave the PR unmerged.

Use the discovery command from step 1 for each named test group. Require a nonzero case count for every group. Run the repository gates on Python 3.9 and 3.12, with the version check on the candidate merge commit.

```sh
python -m pip install -r requirements-dev.txt
python scripts/check_version_bump.py
python scripts/validate_marketplace.py
python -m unittest discover -s scripts -p "test_*.py"
```

If the pilot fails, stop new dispatch, preserve outstanding claims, reconcile active workers and switch to the existing Claude-only flow only after conflicts clear. Keep the registry readable. Do not delete remote work or revert project commits automatically.

## Follow-ups

- Consider a hosted coordinator, automatic notifications and a visual dashboard after the pilot measures duplicate launches, blocked handoffs and time spent on manual updates.

