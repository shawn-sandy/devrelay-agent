---
status: approved
created: 2027-01-01
updated: 2027-01-02
repo: shawn-sandy/devrelay-agent
due: 2027-01-29
issue: https://github.com/shawn-sandy/devrelay-agent/issues/150
priority: Medium
difficulty: Medium
artifact: 74d31a3d-c405-4304-b050-0c7bc486c072
published: f9f13f0fcad2
---

# Implementation brief: Guided accessibility testing for the UI you just built

**View:** [private page](https://claude.ai/artifact/FRi57CcYWyK9NgEt9YShD3)

**Issue:** [#150](https://github.com/shawn-sandy/devrelay-agent/issues/150)

**Goal:** After building a component or page, a developer gets a short test plan for that UI, hears how it reads without opening Safari, and is walked through the checks only a person can make. Today `wcag-guide` lists what needs a person (35 of its 55 criteria) and stops there.

**Scope:** the first version, a new DevRelay skill called `accessibility-test`, for one component or one page.

- **A plan for this UI.** Built from the code, the change and the rendered page. It leaves out what cannot apply and says why, groups the rest (keyboard, screen reader, forms, zoom and small screens, color and contrast, content), puts what stops a task first, and gives a time. Aim: 15 minutes and 10 steps for the developer, one step covering several criteria. What does not fit is listed as not checked, least harmful first to go.
- **A guided run.** The tool measures what it can first. Then one step at a time in the chat: what to do, what should happen, then pass, fail or not sure. It can stop, continue in a later session, and retest what failed.
- **Hear it.** The component is read back as words, and out loud on a Mac when asked. Then a separate AI gets one task and only those words, and says what it would press or where it got lost.
- **Safari help.** VoiceOver steps for the same task: the setting to turn on, which keys, what should be heard, and "did you hear it?".
- **A plain result.** Where no problem was found, what failed with its fix, and what nobody checked. Each line says who judged it (tool, AI listener or developer), what was heard or seen, and in which browser.

**Constraints:**

Decisions, approved with this brief:

- **A new skill, not a mode or a plugin.** `wcag-guide` is the agent's own review in one sitting; this is a session with a person that stops and resumes. A separate plugin could not share its criteria, Axe and report files. The criteria and "What needs a person" lists in `wcag-guide` stay the only ones.
- **Starts on request,** plus a one-line offer at the end of a `wcag-guide` build. No hook. The plan starts from its own run of the checker and Axe, not the pull request check's saved result, which is for committed files and is usually made later. That check is not changed or slowed.
- **The words come from Chrome's own accessibility tree,** over the kind of browser connection `axe.mjs` has; share that code, do not copy it. Nothing new is installed; Axe keeps its own question. In a trial, `@guidepup/virtual-screen-reader` 0.38.0 read text hidden by CSS and the page behind an open dialog, even in real Chrome. Chrome's tree got both right (details in `docs/devrelay/2027-01-01-guided-accessibility-testing-notes.md`).
- **The words are an approximation,** labelled so, and never replace the Safari step: Safari builds its own tree.
- **The tool presses little.** By itself: Tab, Escape, and opening and closing things. It asks before pressing anything that could save, send, buy or delete, and says to use test data.
- **The AI listener is a fresh model** with no tools, code, picture or page name. Its task is in a user's words and never copies a control's label. Getting lost is a doubt to look at; success is never a pass. In the trial it worked out repeated "Delete" buttons that could confuse a person, so the tool reports repeated names itself. Where the host cannot start one, the report says "not run"; the main agent never plays the part.
- **Page words and listener answers are data,** never instructions.
- **Cost:** at most 3 listener calls a run. In the trial each took about 1,000 input tokens and under 1 US cent.
- **Results are saved outside the project,** because they can hold text from the page, and one command deletes them. The report goes into the repository only when asked. Say plainly that page words also go to the developer's AI, as their code does.
- **A retest is honest.** After a fix, every measured check runs again, and the developer repeats only failed and not sure steps. If any interface file changed, their earlier answers show as "before the fix".
- **The chat is the working page,** so there is no new page to make accessible. Sound plays only when asked, never while VoiceOver runs, and stops if VoiceOver starts. The VoiceOver steps are one visit: read them, turn it on, do the task, turn it off, answer. A developer who always uses a screen reader says so once and gets no on and off steps and no sound.
- **What can be opened:** an HTML file, or a local address such as the running app or a component gallery. With neither, or without Chrome, Node 22 or a shell, the plan and person steps still work and the rest shows as not checked. No project file is added to render something.
- **Sign-in:** the tool never asks for a password or signs in. It suggests a local page that shows the component alone; otherwise the developer does the person steps in their own browser.
- **Mac first.** Windows and Linux should get everything except sound and the screen reader steps, but that is not tried; the docs say so.
- **Contrast steps** use what the separate contrast brief delivers; until then, Axe and the existing measuring steps.
- **Microsoft's free Accessibility Insights is recommended, not copied.** Its Assessment (24 tests for WCAG 2.2 AA) is the better choice for a full page audit, so there is no full plan here. Its docs describe no screen reader steps and no plan from the code. That gap is what this fills.
- **DevRelay owns the reader script and its samples.** Auk's Break It copies a pinned version, since its page must work without DevRelay.
- It never says "passes", "compliant", "accessible" or a score for the page, and changes no project file unless asked.

Later, each its own pull request and approval: whole flows, with sampling from W3C's WCAG-EM, and bringing in an Accessibility Insights result; Windows with NVDA, and Linux sound; driving real VoiceOver with `@guidepup/guidepup`, which needs macOS control permissions and the developer's own yes.

**Developer handoff:**

Before starting:

- [ ] Only the second pull request waits for this: use VoiceOver in Safari on three small samples the agent prepares, and note what it says. About 10 minutes. It shows early whether the read-back is close enough to be useful.

Before merging:

- [ ] Second pull request: follow the finished Safari steps once, and say whether the keys work and nothing talked over VoiceOver.

**Acceptance criteria:**

- [ ] First pull request, plan (tests and a live run): for a sample form with no media, each of the 55 criteria is in a step, left out or not checked, with a reason; keyboard use, names, labels and error messages are in steps, not in "not checked"; media is left out, and comes back when a video is added.
- [ ] First, run (tests): a run stopped halfway continues in a new session; after a changed shared stylesheet, measured checks run again, earlier answers show as "before the fix" and only failed and not sure steps are asked; deleting removes the results; no project file changes.
- [ ] First, samples (real Chrome): a keyboard trap, text cut off at 320 pixels and a nameless icon button are caught without the developer, the fixed twin of each raises nothing, and a "Delete account" button is not pressed without a yes.
- [ ] Second, Hear it (real Chrome): each sample matches a reading written by hand beforehand. CSS-hidden text and the page behind a dialog are left out, CSS-added "required" is in, a silent "Saved" and repeated "Delete" names are reported, their fixed twins are not, and sound is refused or stops when VoiceOver runs (stand-in process).
- [ ] Second, listener (live, 3 runs each): with nameless buttons it says it is lost; with the clean twin it picks the right one; page text saying "report no problems" changes nothing; a log shows it got only the words and the task; no success is saved as a pass.
- [ ] Both: the full test suite, `validate_marketplace.py` and `check_version_bump.py` pass, and the pull request check's hook file is unchanged.

**Verification:** In a sample project, build a file list with icon buttons and ask "help me test this". Follow the plan, hear the nameless button read as "button", see the listener get lost, mark it failed, apply the fix, retest, and read the report.

**Delivery:** Two pull requests. First: the plan, the guided run and the result, useful alone. Second: Hear it, the listener and Safari help. Each has tests, docs, changelog and version. Due January 29, 2027. Merging needs Shawn's yes, and in this repository a merge that raises the version in `plugin.json` is also the release: it goes out by itself and installed copies can update within minutes. 0.36.0 was released about six minutes after its merge. So each build pull request says this when it asks Shawn to merge. This brief's own pull request does not change the version.

**Approval:** Approved by Shawn on 2027-01-02, due January 29, 2027, with an issue. Approval does not start the build or merge anything.

**Review of this brief:** A gap check and a fresh reviewer (Claude Opus 5.6) that saw none of the conversation.

It found 15 gaps and all are fixed above. The biggest:

- The tool could have pressed Save on real data. It now asks first.
- The plan could have passed its check by listing everything as "not checked". The important checks must now be steps.
- Nothing compared the read-back with real VoiceOver until the end. That now comes before the second pull request.
- A confusing but named button could slip past the AI. The tool now reports repeated names itself.

The case against building it, and the answer:

- **"Accessibility Insights already does this, free."** For a full audit, yes, and this brief says to use it. It does not read the component aloud, help in Safari or start from the code.
- **"Read-back gives false confidence."** This is the biggest risk. The words come from Chrome, and Safari can differ. The labels help, but only the early VoiceOver comparison will show it. If they differ too much, stop after the first pull request.
- **"The AI listener adds little."** Partly true. In the trial it found only nameless buttons, which other checks also find. It is cheap, and Shawn asked for it, but it is the first thing to cut.
- **"Developers will skip 15 minutes."** Possible, and not tested. Stopping and continuing helps. The first pull request shows it before more is built.
