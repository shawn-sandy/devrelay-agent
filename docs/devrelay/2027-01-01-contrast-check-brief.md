---
status: approved
created: 2027-01-01
updated: 2027-01-02
repo: shawn-sandy/devrelay-agent
due: 2027-01-22
priority: Medium
difficulty: Medium
issue: https://github.com/shawn-sandy/devrelay-agent/issues/149
artifact: d6f23ce8-b0e9-43c1-a273-e5a4626587c8
published: e2f0b952ed1a
---

# Implementation brief: Contrast check that suggests the fix

**View:** [brief page](https://claude.ai/artifact/TYTu2gB5A6KASMZKRcP7X5), private unless Shawn shares it

**Issue:** [#149](https://github.com/shawn-sandy/devrelay-agent/issues/149)

**Goal:** A developer asks DevRelay to check a component's contrast in every state and theme. They see each failure beside a picture of the component, with the closest color that passes and the place to change it. Today DevRelay can say that a text color fails, but not which color would pass, and it does not measure focus rings.

**Scope:**

- **A contrast mode in `wcag-guide`.** "Check the contrast of this component" measures text, borders, icons and focus rings in a real browser: normal, hover, pressed, focused and disabled, in each theme.
- **A suggested color for each color failure:** close to the original, measured again with it applied, and with the CSS variable or rule to change.
- **A results page** showing the component in the failing state, before and after, beside the numbers and the fix. The `wcag-guide` report lists the same findings.
- **A labeled result with no browser:** calculated from the source, marked `UNVERIFIED`, listing what it could not check.
- **Sample pages, tests, docs, changelog and version.**

**Constraints:**

- **One calculator.** All contrast math, color conversion and blending stays in `scripts/wcag.py`. It needs two additions: suggesting a color, and reading the transparent and modern colors (`oklch()`, `color()`) that browsers return, which it skips today. The browser part only collects colors, and shares its browser code with `scripts/axe.mjs`.
- **The pull request check does not run this mode.** Its hook does not change, and its steps in `wcag-guide` say to leave this mode out and list states and focus rings as unchecked.
- It reads and reports. Project files change only when the developer asks.
- It opens only files and pages on this machine, in a temporary browser profile with no keychain prompt.
- Hover, press and focus run the page's own scripts. While testing, block every request that could change data (anything but a plain read), and start each state from a fresh page so that one state cannot leak into the next.
- The rule is WCAG 2.2 AA: 4.5:1 for text; 3:1 for large text and for what is needed to recognize a control, its state or a graphic. Never round a ratio up.
- "Could not measure" never counts as a pass, and no page is called compliant.
- Not included: screen reader testing, automatic fixes, a panel inside the developer's app, a browser extension, forced-colors mode, AAA criteria, APCA, and any change to `shawn-sandy/auk`.

**Decisions:** Each was a recommendation, settled when Shawn approved the brief.

1. **Home: a mode of `wcag-guide`, plus a results page.** A new skill would compete for the same requests and repeat the same rules. A page alone cannot reach the states.
2. **States: real input first.** Move the mouse for hover. For pressed, hold the button and slide off before letting go, so it is not clicked. Press Tab for focus. Force a state in the browser only when real input cannot reach it, and label it `forced`. In a trial, forcing hover missed a color set by script; the real mouse caught it.
3. **Focus rings: compare pictures from before and after focus.** What changed is the ring, whether outline, shadow or border. With no visible change, focus is not visible, which is a failure. Judge each stretch of the ring on its own against what it touches there, as W3C's guidance says, then the whole ring by its length:
   - Outside the control: it must stand out from the page behind it. Contrast with the control is shown, not judged.
   - Inside the control: it must stand out from the control.
   - On the control's edge: it must stand out from both.
   - Partly inside and partly outside, or in two colors: that stretch passes if either part or color passes there.
   - The whole ring, in one color or two: stretches that fail along half its length or more make it a failure; less is a doubt. This threshold is ours, not WCAG's, and the report says so.
   - The browser's own untouched ring is exempt.
4. **No dark theme: also try a dark surface.** Auk's old button ring passed on its own white demo page, so testing only that page would have missed it. Draw the component on `#121212`, or a color the developer names, and do the reverse for a dark-only page. Judge only colors the component sets itself. Report these apart, as "On a surface your page does not use", outside the page's result. Suggest a value for that surface, not a weaker one for the real page.
5. **Themes.** Test light and dark by media query. For a theme switched by an attribute or class, find the switch in the code and set it. If nothing changes, say that the theme was not tested.
6. **Transparency, gradients and pictures.** Blend transparent colors with what is painted behind them. Over a gradient, the worst spot behind the text decides. Over a picture, the worst spot is a doubt, since the picture can change; suggest a backing, not a new text color.
7. **Suggested color: OKLCH, keeping the hue.** Change lightness first, and color strength only where the screen cannot show it. Change the text, ring or border before the background. If a variable already on the page holds a color that passes, offer it too. In a trial, `#111827` became `#586173`: 6.22:1 on white and 3.00:1 on `#121212`.
8. **One value for all the page's themes if one passes, otherwise one each.** In the same trial, no shade of `#111827` reached 4.5:1 on both white and `#121212`, so text often needs one per theme.
9. **Suggest the variable, not the rule.** Follow the color to where its value is set. For a shared variable, measure everything on the page that uses it again with the new value, and list its other uses in the project as not checked. If the change breaks something, suggest the component's own variable. If the color is only the fallback inside `var()`, suggest setting the variable. For Auk's old ring that is `--auk-role-focus` with its roles file loaded, and `--auk-button-focus-color` without it.
10. **Disabled controls: measured, never a failure.** WCAG exempts them; treat `aria-disabled="true"` the same. List low contrast as exempt. If a disabled control still takes focus, a weak ring is a doubt.
11. **Borders and icons need judgment.** A field's border, or an icon with no text, must reach 3:1. Not failures: a border on a button its text already identifies, an icon beside its label, a divider. Hover does not have to stand out from normal, but its text must still pass.
12. **APCA: leave it out for now.** W3C's WCAG 3 draft says its contrast method is "yet to be determined". If added later, it gets its own column, "Extra, not WCAG 2.2", and never changes a result.
13. **Results page:** one file outside the project that loads nothing from the network. Results are in words ("Fails: 1.05:1, needs 3:1"), and every swatch has its color code.

**Samples:** each is a named test. Auk fixed its rings on January 2, 2027 (`shawn-sandy/auk` pull request 92), so its live demo no longer fails. The old and new button demos are saved here as samples: the old one from Auk commit `47ef07a`, the new one from `5ed0b42`, the merge of that fix.

Must be caught:

- Auk's old button ring, `#111827`, on a `#121212` page (1.05:1)
- The same old ring on a page that is only white, reported apart
- No visible change on focus, and a ring that is clipped away
- A pale shadow ring on white
- A ring failing along three of its four sides, in one color and in two
- Text failing only on hover, by CSS and by script
- Text failing only when pressed
- A pale field border
- A pale icon with no text
- Half-transparent text, and a pale `oklch()` color
- White text over a gradient that turns pale
- A failure only under `data-theme="dark"`

Must not be flagged:

- Auk's old button ring on white (17.73:1)
- Auk's new button ring, dark with a white one around it, on white and on `#121212`
- Inherited text when a dark surface is tried
- The browser's own ring
- A blue ring outside a blue button on white
- A two-color ring where one color or the other passes all the way around
- A hover color close to the normal one, with readable text
- Disabled and `aria-disabled` buttons
- A pale border on a button with readable text
- A pale icon beside its label
- Large text at 3:1
- Dark text over the pale end of a gradient
- A page whose themes both pass

Must come back as a doubt or "could not measure", never a pass:

- Pale text over a picture: a doubt
- A color or state the browser cannot give: could not measure

**How it fits with other work:**

- **Axe.** Its documentation has one AA contrast rule, for text. The rule skips disabled controls, and does not report text over a background picture or covered by something else. Gradients come back as "needs review". It tests the state the page is in, and no rule covers focus rings, borders or icons. In a trial, Axe ran while Auk's old ring was focused at 1.05:1 and reported nothing. Axe still runs; a failure both find is listed once.
- **Guided testing,** the other big problem, which includes screen readers, is briefed in pull request 147 as its own skill, `accessibility-test`. A machine can measure contrast; a person has to judge what a screen reader says.
  - For its contrast steps, that skill runs this mode on the same component or page before it asks the developer anything. Failures go into its result with their fixes, judged by the tool. Doubts become steps for the developer. What could not be measured is listed as not checked. A retest runs this mode again.
  - Its rule on pressing wins there: it asks first before the pressed state of a control that could save, send, buy or delete.
  - Its working page is the chat, so it links to this mode's results page and does not build one.
  - Neither waits for the other. Until this mode exists, that skill uses Axe and the measuring steps already in `wcag-guide`. Both need the browser code in `axe.mjs`: whichever is built first makes it shareable, and the other reuses it.
- **Auk's theme switcher** (`shawn-sandy/auk` issue 77) will list unreadable text and focus rings for each look. It answers "which look is readable?" This answers "what do I change?", for any project. Auk's list should stay a list, with no states or suggestions added there.

**Acceptance criteria:**

- [ ] Every sample gives the result its list asks for, and each one that must be caught names the right element, state, theme and ratio. Proven by one named browser test per sample, run in CI, where finding no browser fails the test instead of skipping it.
- [ ] Every suggested color passes when applied and measured again, and keeps its hue within 2 degrees unless the original is gray. Samples also cover one value per theme, a fallback inside `var()`, and a shared variable whose change would break a second component. Proven by the same tests.
- [ ] The results page for the samples has no violations in real axe-core and no failures in this check, in light and dark, and works by keyboard and at 320 pixels wide. Proven by a recorded run.
- [ ] With no browser, the result is marked `UNVERIFIED`, lists the states not checked and claims no pass. Proven by a test.
- [ ] The pull request check is unaffected: its hook is unchanged, its steps leave this mode out, and real axe-core gives the same results in the same time, within 10%, before and after. Proven by tests and a timed run.
- [ ] A run changes nothing: a sample that saves on press, on focus and on blur sends no write, no click fires, a menu opened by one state is gone in the next, and no project file changes. Proven by a test.

**Verification:** Copy the saved old version of Auk's button demo, which has no dark theme, and ask "check the contrast of this button". On the results page, find the focus ring at 1.05:1 under "On a surface your page does not use", with a color and a variable. Add a dark theme to the copy with that value, ask again, and see the ring pass in both themes. Then check the saved new version and see no ring failure on either surface.

**Delivery:** One pull request with the mode, samples, tests and docs. Merging needs Shawn's yes. In this repository, merging a pull request that raises the version in `plugin.json` also releases it automatically, and installed copies can update within minutes, so there is no separate yes for the release. The build's pull request must say so when it asks Shawn to merge. This brief's own pull request does not change the version.

**Review of this brief:** The case against it. A fresh reviewer (Claude Opus 5.6) argued against the first draft; its points were checked.

Fixed after the review:

- A ring that cannot be seen at all changed nothing in the picture, so it would have gone unreported. It is now a failure, with samples.
- "No click" did not mean "no effect": press, focus and blur can save data. Requests that change data are now blocked, and a sample proves it.
- The browser tests could have been skipped with a green result, as the existing ones can. They must now run in CI.
- The pull request check could have slowed down through its instructions, with its hook unchanged. It now has its own check.
- The dark surface could have pushed people to weaken a good color on their real page. It is now reported apart, with its own value.

Still open to argument:

- **It may be too big.** Rings, hover and suggestions are the core. If it runs long, first drop offering a color already on the page, then text over pictures. Keep the dark surface: it is what would have caught Auk's old ring.
- **The closest passing color may look wrong.** It can sit only just above the limit and outside the brand's palette. It is a starting point for a designer, and the page should say so.
- **Judgment can be wrong.** Whether a border or icon is needed is the agent's call. When it is unsure, it should report a doubt.
- **Blocking writes changes the page.** A control that waits for a server may never show its real state. That goes under "could not measure".
- **It will not run by itself.** With the pull request check left alone, a bad ring can still merge unless someone asks. A quick ring-only step there is worth considering once real timings exist.
- **This brief is long** for its kind, because it settles the questions Shawn listed.

**Approval:** Approved by Shawn on January 2, 2027, due January 22, 2027, after a gap check and a fresh review. Approval settles the decisions above. It does not start the build.
