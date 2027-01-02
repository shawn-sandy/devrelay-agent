---
status: done
branch: feat/wcag-pr-check-build
artifact: db18a1a1-e677-433e-a728-3eaf1eaab7d3
published: 40ed14e37f09
created: 2027-01-01
updated: 2027-01-01
repo: shawn-sandy/devrelay-agent
due: 2027-01-15
priority: Medium
difficulty: Medium
issue: https://github.com/shawn-sandy/devrelay-agent/issues/144
---

# Implementation brief: Check accessibility before a pull request opens

**View:** [published page](https://claude.ai/artifact/U4BoSzDJkDofc7HdiHsXPp)

**Issue:** [#144](https://github.com/shawn-sandy/devrelay-agent/issues/144)

**Goal:** When Claude Code is about to open a pull request that changes the interface, the WCAG Guide skill reviews those changes and blocks it while there are accessibility failures, including ones axe-core cannot judge.

**Scope:**
- **A local hook** on `gh pr create`, `gh api` pull requests and the GitHub connector's create tool. With no result yet for the committed interface changes (HTML, JSX, TSX, Astro, Vue, Svelte, CSS, SCSS, Sass, Less, MDX), it stops the call once and asks Claude to run the skill on them.
- **One result per version of those files:** failures, doubts and what was not checked. The retry reads it: a failure blocks; otherwise the pull request opens, with doubts and anything unchecked shown. With no result, the developer is asked.
- **Judgement, not only rules:** alt text, labels and focus order. A judged problem the skill is sure of, with its reason, is a failure; otherwise a doubt. Each finding is marked as from Axe, the checker or reading. Each failure shows its fix, in a review and when a pull request is stopped: the code now and the smallest change, a suggestion to check where wording is a judgement, and words where no small code fix exists.
- **An Axe step in the skill,** usable on request without the hook.
- **Docs, tests, changelog and version,** including how to turn it off and what is not covered.

**Constraints:**
- Only the developer can override a failure: once, for that version of the files, in a permission prompt Claude cannot answer, with the reason in the pull request. Confirm the prompt in auto and bypass modes, and report any mode where it does not appear.
- A review changes no project file and never declares a page compliant. Results are kept outside the project.
- Compare the pull request's own head and base. A head that is not checked out is reported as unchecked, and the developer is asked. A command that commits and opens at once is stopped to be run separately.
- The review is of committed files; uncommitted edits to them never earn a clean result.
- Axe is the project's own copy, or a pinned one downloaded outside the project after a yes (a no is remembered). Never bundled (MPL-2.0) or installed.
- Use a running page only if it is shown to serve this code. Otherwise say "Axe not run" and why; that does not block.
- One round over changed files, aiming under five minutes, no fixing unasked. What is not reached is reported. One line at the start, then a short result.
- The existing hooks behave as before. Changes to other files only are silent.
- Not covered: the GitHub website, your terminal, editor buttons, scripts, Copilot's create tool, other Git hosts, and `.js` or `.ts` changes. The app's Create PR button is covered, as it runs `gh pr create`; Create draft PR was not tried. The hook trusts the recorded result.
- ChatGPT, Codex and the Claude app: the skill runs when asked. The hook acts only on a positive sign of Claude Code, since Codex can load plugin hooks.
- Non-goals: a GitHub check on pull requests (a later option), Codex support (later), blocking merges, auto-fixing.
- On by default; `DEVRELAY_WCAG_CHECK=off` turns it off for a project or a user. Draft pull requests are checked too.

**Developer handoff:**

Before merging:

- [x] In the Claude desktop app with this version loaded, try the app's own pull request button on a planted problem, and say whether the check ran and blocked it.
  Confirmed 2027-01-01: the developer pressed Create PR on a planted problem and it was blocked, on commit 0dbaabf, before the later review fixes. Create draft PR was not tried.

**Acceptance criteria:**
- [x] Hook tests: interface changes with no result stop `gh pr create`, `x && gh pr create` and a connector call once, naming the files; a retry with no result, or another head, asks.
- [x] Hook tests: a failure blocks, a developer override asks for confirmation, a clean result is silent, changed or uncommitted content earns no old result, and other files, the off setting and a non-Claude host give no output, each in under one second.
- [x] Headless Claude Code on a sample repository: a planted problem keeps the pull request call refused, naming the problem, and a clean page's call goes through with no alert.
- [x] A live review of a rendered page shows a finding only Axe reported and one Axe missed (meaningless alt text or wrong focus order), each labelled.
- [x] Asked without the hook, the skill runs Axe; with no Axe or page it says so, downloads nothing unasked and changes no file.
- [x] Existing hook and WCAG tests, the full suite and `validate_marketplace.py` pass.

**Verification:** In a sample repository with a stand-in remote, add a picture with alt text "image", ask Claude Code to open a pull request and read the alert. Fix it, ask again, and see it open with no alert.

Ran: 2027-01-01, headless Claude Code (Sonnet) on a sample repository with a stand-in remote and a stand-in `gh`. With alt="image" the call was refused and the alert named it. After the fix was committed and pushed it was checked again and the call went through. It showed one note about what was not checked, and no failure alert. The permission prompt for an override was returned and held the call in default and auto modes; the prompt itself was not seen on screen. In bypass mode the hook refuses instead of asking. Asked without the hook to review a sample checkout page, the skill ran Axe: Axe alone reported low text contrast, marked `[axe]`; reading found a wrong focus order and `alt="image"` that Axe and the checker missed, marked `[reading]`; no file changed. With no Axe it asked before downloading, downloaded nothing until a yes, and changed no file. With fixes added, the `alt="image"` refusal was run again: the developer was shown 1.1.1, "A suggestion: check the wording.", the line as it was and with `alt="Acme"`, then both choices; no pull request call went through and no file changed. A full review showed both versions for low contrast, words alone for the focus order, and no invented alt text for a missing picture.

**Delivery:** One pull request with the hook, skill changes, tests and docs. No merge, release or plugin update.

**Approval:** Approved 2027-01-01 after a gap check and an adversarial review. The developer chose blocking, a one-time override only they can give, on by default, drafts checked, about five minutes, and Claude Code only. Approval does not start the build. Added 2027-01-01: showing fixes with before-and-after code, approved by the developer by voice and relayed through the control center session.
