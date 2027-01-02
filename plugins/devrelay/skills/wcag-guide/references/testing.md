# Measuring and testing

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this when a criterion marked `browser` or `person` in [criteria.md](criteria.md) applies. Use whatever browser the host has: a browser tool, an extension, or a script with Playwright or Puppeteer. Test an isolated copy with test data; never submit real forms, sign in as someone or change live data to test.

## Measure in a browser

Wait until the page has settled, and do this again for each theme, state and width that matters. Paste what came back into the finding.

**Colour and size of one element.** Run in the page:

```js
(() => {
  /** @param {string} selector */
  const measure = (selector) => {
    const element = document.querySelector(selector);
    if (!element) return null;
    const style = getComputedStyle(element);
    const box = element.getBoundingClientRect();
    /** @type {string[]} */
    const backgrounds = [];
    for (let at = /** @type {Element | null} */ (element); at; at = at.parentElement) {
      const { backgroundColor, backgroundImage, opacity } = getComputedStyle(at);
      backgrounds.push(`${at.tagName.toLowerCase()} ${backgroundColor} ${backgroundImage} opacity ${opacity}`);
    }
    return {
      color: style.color, fontSize: style.fontSize, fontWeight: style.fontWeight,
      outline: style.outline, boxShadow: style.boxShadow, border: style.border,
      width: box.width, height: box.height, backgrounds,
    };
  };
  return JSON.stringify(measure("SELECTOR"), null, 2);
})()
```

The background is the first one in the list that is solid. With transparency, blend each layer over the one below it first. Over a photo or gradient, take the worst spot from a screenshot.

**Contrast.** Turn each colour into luminance, then divide:

```python
def luminance(rgb):
    parts = [v / 255 for v in rgb]
    parts = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in parts]
    return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

def contrast(one, two):
    high, low = sorted((luminance(one), luminance(two)), reverse=True)
    return (high + 0.05) / (low + 0.05)
```

Do not round up: 4.499 fails 4.5.

**Keyboard.** Press Tab from the top to the end. At each stop note which element has focus, whether it shows, and whether something covers it (compare its box with sticky and fixed elements). Then work each widget with its keys, and leave it.

**Reflow.** Set the width to 320 CSS pixels and compare `document.documentElement.scrollWidth` with `clientWidth`. Check that nothing is lost, not only that nothing scrolls.

**Text size and spacing.** Zoom to 200%. Then apply the four 1.4.12 values as one style and look for clipped or overlapping text.

**Names and roles.** Read the browser's accessibility tree, not only the source. It shows the name a screen reader gets.

**Automated engine.** Run Axe as SKILL.md describes (`scripts/axe.mjs`), or the project's own similar tool. It covers part of the criteria and it can be wrong, so confirm each result. Do not install one without asking.

## No browser

Mark every contrast ratio and rendered size `UNVERIFIED`, with the reason and how to check it. There are two cases:

- **The source gives the values**, as plain colours, a variable you can trace, or a fixed size. Work it out and list it with the other findings, but start its evidence with the label: "UNVERIFIED (calculated from source): `#9aa0a6` on `#fff` is 2.64:1, needs 4.5:1. Confirm in the browser's colour picker, in each theme." This includes the checker's own contrast results.
- **It does not.** Put it under Not checked: "UNVERIFIED (no browser): contrast of text over the hero photo. Take the worst spot from a screenshot."

## What needs a person

List these in the report when they apply. An agent can prepare them, not decide them. A case that is plainly wrong, such as `alt="image"` on an informative picture, is still a failure: report it, and leave the rest to a person.

- Whether `alt` text, link text, headings and error messages make sense to the people who use the page.
- Whether captions, transcripts and audio descriptions are right.
- A full task with a screen reader: NVDA or JAWS with a Windows browser, VoiceOver with Safari, TalkBack with Chrome.
- A full task by keyboard alone, at 400% zoom, and on a real phone.
- Flashing content, and whether consistency across the whole site holds.
- Testing with disabled people. No checklist replaces it.
