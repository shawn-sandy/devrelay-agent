# Spec: keep a blueprint's published page in step after merge

Target: `shawn-sandy/devrelay-agent` (confirmed source of installed `devrelay@devrelay` 0.4.0,
`relativeSource: ./plugins/devrelay`). Read from `origin/main` at 3131552. Approved 2026-12-20; built on `feat/blueprint-republish-on-merge`.

## Root cause (from reading the code)

- `references/sync.md` gates all syncing on `artifact:` in the front matter (or a rendered
  `.html` beside the spec). The adapter says to record the slug "then", but nothing checks it
  happened, so a session that publishes and moves on leaves the spec without the key, and every
  later sync is skipped silently.
- Nothing runs at the end. Sync is per step; the merge is not a step, so the last edits
  (final ticks, `status`) are never published.

## 1. Skill step

- **First publish must record the key.** In `adapters/claude.md` step 2 and `sync.md` "First
  publish": publish, write `artifact: <slug>` and `published: <fingerprint>` into the front
  matter. Publishing is not finished until both keys are on disk.
- **New closing step** in `sync.md` ("When the work is finished"), referenced in one line from
  `build-team/SKILL.md`, `build-team/references/sources/blueprint.md` and `build-task/SKILL.md`:
  when the work's pull request merges, or `status` is set to `done`, run `check`, `render`,
  update the artifact, and write the new `published:` fingerprint. It re-renders what the spec
  says; it never sets or forces a status (the composer case: 10/12 steps stays in-progress).
- **Key missing.** Look the artifact up by the blueprint's title (artifact list tool, query =
  title, own artifacts only). Exactly one match: record its slug, then update it. None: ask
  whether to publish one (never publish unasked). More than one: ask which. No artifact tool: regenerate the HTML file
  only.
- **New `blueprint.py fingerprint <spec>`**: SHA-256 (first 12 hex) of the spec text with the
  `published:` line removed, so writing the fingerprint does not change it.

## 2. Hook (reminder only)

- Ship `plugins/devrelay/hooks/hooks.json`: `PostToolUse`, matcher `Bash`, command
  `python3 ${CLAUDE_PLUGIN_ROOT}/hooks/republish_reminder.py`.
- Script: read the hook JSON from stdin; exit 0 silently unless `tool_input.command` runs
  `gh pr merge` at the start of a command or after `;`, `&`, `|` or a new line (a text pattern,
  not a shell parser: most mentions do not match, a mention after a quoted `;` does, and a
  subshell or a `GH_TOKEN=x` prefix does not). Then resolve the plans folder the way the adapter does (`plansDirectory` from
  `.claude/settings.local.json`, `.claude/settings.json`, `~/.claude/settings.json`, else
  `docs/devrelay/`) under `CLAUDE_PROJECT_DIR`, and scan its `*.md` files for front matter with
  `artifact:`. A spec is **out of date** when `published:` is missing or differs from its
  fingerprint (import from `blueprint.py`; no network, no git, no `gh`).
- Nothing stale: no output. Stale: print
  `{"hookSpecificOutput":{"hookEventName":"PostToolUse","additionalContext":"..."}}` naming
  each spec and its slug, and pointing at `sync.md` "When the work is finished".
- Why a fingerprint and not "changed by the merged PR": the PR diff needs `gh`/network, and the
  fingerprint also catches drift from any edit, merged or not. Specs with no `artifact:` are
  invisible to the hook; the skill step's title lookup covers them.
- Cost: one Python start per Bash call (string test, then exit). If that shows up, a plain
  shell `case` pre-filter can replace it.

## 3. Stated limit (in `sync.md` and the usage guide)

The hook sees only `gh pr merge` run inside a Claude Code session that has the plugin. A merge
clicked on GitHub, run from a terminal, or by a session without the plugin is not seen; the
next build session's closing step catches it. By hand: run `fingerprint` on the spec and compare it
with `published:`; a different or missing value means the page is out of date.
No GitHub Action: CI cannot reach the artifact tool, so at best it could fail a check on a
stale `published:` value, which would block merges for a page problem. Not worth it.

## 4a. Status vocabulary: recommend `done`

Keep `done` (the skill, the check and the page chip all use it). `completed` stays accepted,
but `check` now warns `status 'completed' is a legacy word; write 'done'` (same for `todo`,
`in_progress`), and the closing step rewrites a legacy word to the current one before
rendering, so file and page agree. Note: plan-agent's `plan-status` writes `completed`; that is
another plugin, listed as a follow-up, not changed here.

## 4b. Download warning: recommend removing the Download button

`assets/blueprint.html` already hides Download in framed viewers (line ~720), but the server
scans the source and still flags `a.download` / `createObjectURL`. Remove the Download button
and its handler; Copy markdown stays, and the `.md` already lives in the repository. The
`downloads` capability adds a declaration for a file people already have.

## Versioning and docs

`0.4.0 -> 0.5.0` (minor: adds a hook and a subcommand) in `plugin.json` and the marketplace
entry, `CHANGELOG.md` entry with a "Verification and limitations" line, usage guide note.

## Proof (to be run, not asserted)

1. Tests first in `scripts/test_blueprint.py`, watched failing before the change:
   fingerprint ignores the `published:` line and changes on a tick; `check` warns on
   `completed`; the shell contains no `download`/`createObjectURL`; the hook prints nothing
   for a fresh spec and names a stale one.
2. `python -m unittest discover -s scripts -p "test_*.py"` and
   `python scripts/validate_marketplace.py` pass after.
3. Hook exercised by piping two simulated PostToolUse payloads (`gh pr merge 12 --squash`)
   into the script against a temp plans folder: one stale spec, one fresh. Output shown.
4. Dry run on a scratch copy of the cm-agent composer blueprint: closing step (`check`,
   `render`, `status`) shows `in-progress`, 10/12 steps, 4/9 criteria, unchanged status.

## Where to build

This session runs in a `cm-agent` worktree, not in `devrelay-agent`. On approval the work goes
on a new branch in a `devrelay-agent` worktree (its `main` checkout is 2 commits behind origin
and is left alone). Nothing is committed, pushed or opened as a PR without your say-so.
