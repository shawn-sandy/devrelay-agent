# Notes: trials and sources behind the guided accessibility testing brief

Supports [the brief](2027-01-01-guided-accessibility-testing-brief.md). Checked January 1, 2027, on a Mac. The trial code was thrown away.

## What was counted

`wcag-guide`'s `references/criteria.md` has 55 criteria: 35 need a person, 16 a browser, 4 only code.

## Trial 1: reading a page as words

One sample page, read three ways: `@guidepup/virtual-screen-reader` 0.38.0 in jsdom 31.3.0, the same package inside headless Chrome 161, and Chrome's own accessibility tree over its debugging connection.

| On the page | Package, jsdom | Package, Chrome | Chrome's tree |
| --- | --- | --- | --- |
| Icon button with no name | "button" | "button" | no name, button |
| Text hidden by a CSS class | read (wrong) | read (wrong) | left out |
| `hidden`, inline `display:none`, `inert`, `aria-hidden` | not tried | left out | left out |
| "required" added to a label by CSS | missed | missed | "Email required" |
| Web component content | read | read | read |
| Page behind an open modal dialog | not tried | still read (wrong) | left out |
| "Saved" in a status area | not tried | announced | new text, marked `polite` |

- jsdom and real Chrome gave the same words on that page, so a real browser alone does not fix the package.
- The package announces status messages by itself. Chrome's tree is a picture of one moment, so it has to be compared before and after an action. Tried: after pressing Save, the new word "Saved" was marked `polite` in a `role="status"` area and not marked at all in a plain `div`, which is the difference the build needs. A status area added together with its text also looked fine, though real screen readers can miss that, so it stays a listening step.
- Pressing Tab in headless Chrome showed a planted keyboard trap: focus stayed on the same field for five presses.
- The package needs Node 24 or newer; `axe.mjs` needs 22.
- Chrome's tree is not what Safari gives VoiceOver. Nothing here was compared with real VoiceOver.
- macOS `say` wrote a spoken line to a sound file with nothing installed. Headless Chrome offered no voices of its own.

## Trial 2: an AI that gets only the words

A file list with Rename and Delete buttons. The task: delete notes.txt. The model had no tools, no code and no picture. Two Claude models, three runs for each version.

| Version | Result in 6 runs |
| --- | --- |
| Clear names ("Delete notes.txt") | right button, 6 of 6 |
| No names ("button") | said it was lost and picked nothing, 6 of 6 |
| Repeated names ("Delete", "Delete") | right button, 6 of 6, from the order of the list |

- The third row is why a success is never a pass: the model is more patient than a person who jumps from button to button.
- About 1,000 input tokens a call, 1 to 3 seconds, from $0.0003 to $0.0073.
- This is a small, easy sample. The task also used the same words as the clear label, which the brief now forbids.

## Accessibility Insights for Web

Free, MIT, for Chrome and Edge. Version 2.49.0 came out September 8, 2026, and its repository had changes this week.

- [FastPass](https://accessibilityinsights.io/docs/web/overview/): about 50 automatic checks and a Tab stops check, in under five minutes.
- [Quick Assess](https://accessibilityinsights.io/docs/web/getstarted/quickassess/): 10 requirements. Its page says WCAG 2.1 AA.
- [Assessment](https://accessibilityinsights.io/docs/web/getstarted/assessment/): 24 tests for WCAG 2.2 AA, with pass and fail for each, how to fix, save and load, and HTML or JSON export. The overview page still says 2.1.

**It does well:** complete, guided, highlights things on the page, can be saved and continued. **Its pages do not mention** screen reader steps, reading the code, or choosing tests by what the page has; the Assessment page recommends doing its tests in order.

**Use it for** a full audit of a page. **Use this for** a short plan after a build, hearing the component, Safari steps, and fixes in the code.

## Others

- [Deque's guided tests](https://www.deque.com/blog/intelligent-automation-and-the-new-era-of-guided-testing/) run five kinds of test with AI and a person confirms. They need a paid product or its trial.
- Other agent skills for manual accessibility testing exist. The two read, [Accessibility Agents](https://github.com/community-access/accessibility-agents) and [mgifford's manual testing skill](https://skills.sh/mgifford/accessibility-skills/manual-testing), do not say they read a component aloud. The second page was only partly readable.

## W3C methods

- [WCAG-EM 2.0](https://www.w3.org/TR/WCAG-EM/) (July 23, 2026): set the scope, explore, pick a sample, evaluate, report. The first version borrows two ideas: say the scope first, and test complete tasks. Sampling comes with whole flows. It also says a sample cannot support a claim about a whole site.
- [EARL](https://www.w3.org/TR/EARL10-Schema/) names five results: passed, failed, cannot tell, inapplicable and untested. They match pass, fail, not sure, left out and not checked.

## VoiceOver

- Apple's pages give [on and off](https://support.apple.com/guide/voiceover/general-commands-cpvokys01/mac) as Command-F5, VO as Control-Option or Caps Lock, [moving](https://support.apple.com/guide/voiceover/navigation-commands-cpvokys04/mac) as VO with an arrow, the rotor as VO-U, and [pressing](https://support.apple.com/guide/voiceover/interaction-commands-cpvokys07/mac) as VO-Space.
- Apple also says Tab does not reach everything on a Mac. Safari has its own setting for Tab to reach links; confirm its place in the current Safari during the build.
- [Driving real VoiceOver](https://www.guidepup.dev/docs/guides/manual-voiceover-setup) needs AppleScript control turned on and an Accessibility permission for the terminal or editor.
