---
status: approved
created: 2026-12-31
updated: 2026-12-31
repo: shawn-sandy/devrelay-agent
priority: Low
difficulty: Small
issue: https://github.com/shawn-sandy/devrelay-agent/issues/123
artifact: 3a557598-a921-42e6-8e90-c06e6d117b80
published: 13a71d24a07a
---

# Implementation brief: Bordered cards for the Agent Skill Manager panel

**View:** [published page](https://claude.ai/artifact/8Cnw7uWDxpqwF67QsnMJKR)

**Issue:** [#123](https://github.com/shawn-sandy/devrelay-agent/issues/123)

**Goal:** Make the panel easier to scan by putting its rows in bordered, headed cards (look B of the three mocked), showing each item's tool and kind at a glance.

**Scope:**

- On the Can install, Installed and No install tabs, rows sit in cards, one per tool and kind: Codex first, then Claude Code, plugins before skills. The heading reads like "Codex · plugins", with the card's item count across all pages at its right.
- Codex cards use the theme colour `permission` (blue) and Claude Code cards use `claude` (orange) for border and heading.
- On No install, a reason shared by every item in a card shows once under the heading; where reasons differ, each name carries its own under it.
- No install opens with: "The panel has no install command for these and did not find them on this computer."

The look, with made-up names (the drawing cannot show colour):

```text
List saved 2030-01-02.  To use this panel: (the same hint as now)
[a] Can install (1)   [b] Installed (103)   [c] No install (13) *

The panel has no install command for these and did not find them
on this computer.

╭──────────────────────────────────────────────────────────╮
│ Codex · plugins                                       12 │  blue
│ Codex records no repository for it                       │
│ plugin-one                                               │
│ plugin-two                                               │
╰──────────────────────────────────────────────────────────╯
╭──────────────────────────────────────────────────────────╮
│ Claude Code · plugins                                  1 │  orange
│ no repository is recorded for the marketplace "example"  │
│ plugin-three                                             │
╰──────────────────────────────────────────────────────────╯

On Can install:

╭──────────────────────────────────────────────────────────╮
│ Claude Code · plugins                                  1 │  orange
│ plugin-four                                [1] Install   │
│   from example/plugins                                   │
╰──────────────────────────────────────────────────────────╯
```

**Constraints:**

- Change only how the list is drawn (`plugins/devrelay/hooks/agent-skill-manager/register.tsx` and its tests). The hint, keys, tab buttons, notes, page controls, install flow, confirm and result screens, reason wording and how status is worked out stay as they are.
- Build from `origin/main`, using only what a mod panel draws (`Box` borders and gap, `Text` colour and bold). Never rely on colour alone.
- Paging keeps its sizes (6 on Can install, 12 elsewhere). A card split across pages repeats its heading and shared reason.
- Can install rows keep their source line and `[1]` to `[6]` Install buttons, numbered top to bottom at the right of the row.
- The repository is public: tests and screenshots use made-up names.
- A change under `plugins/devrelay/` needs a higher version and a changelog section, or CI fails. Merging it publishes a release.
- Decided: one card per tool and kind, even where reasons differ.
- Assumed: Claude Code cards use `claude` orange, not the mock's warning amber, which would read as a problem on Installed.
- Assumed: the desktop app draws the same borders and theme colours as the terminal; the types allow it, and it has not been seen.

**Developer handoff:**

Before merging:

- [ ] Look at the three tabs in the desktop app and confirm the cards and colours read well.

**Acceptance criteria:**

- [ ] On all three tabs, each tool and kind on the page has its own bordered card in the stated order and colour, with the heading and count; an empty tab says "Nothing here." with no card. (`claude plugin test plugins/devrelay`)
- [ ] No install shows the opening sentence; a card with one shared reason shows it once, and a card with differing reasons, including a flagged marketplace, shows each under its own name. (`claude plugin test plugins/devrelay`)
- [ ] With more items than a page holds, every item appears exactly once across the pages, and Install key `[n]` opens the confirm screen for the nth row shown. (`claude plugin test plugins/devrelay`)
- [ ] The existing panel tests pass, changed only where row wording changed, and `claude plugin validate --strict plugins/devrelay` passes.
- [ ] The version is raised and the changelog has its section. (`python3 scripts/check_version_bump.py`)

**Verification:** Run the branch in a terminal with `claude --plugin-dir plugins/devrelay`, point the panel's `listPath` at a made-up list so Can install has an item, and type "show me my skills". Visit each tab, page through a long one, start an install and cancel it, then put `listPath` back as it was.

**Delivery:** A pull request with test results and a screenshot using made-up names. Merging needs its own approval. Not to be built until asked.

**Approval:** Approved on 2026-12-31. Not to be built until asked.
