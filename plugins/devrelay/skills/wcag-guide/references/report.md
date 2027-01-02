# The report

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Use this shape for a review, and the short form at the end after a build. Leave out a section that is empty, except **Result** and **Not checked**.

````markdown
# WCAG report: <page or component>

**Checked:** <what, at which address or commit, with which tools, themes and widths>

## Result

- **WCAG 2.1 AA (minimum):** <No failures found in what was checked | Not met: N failures>
- **WCAG 2.2 AA (target):** <No failures found in what was checked | Not met: N failures, M of them new in 2.2>

<One or two sentences: what matters most. If only the minimum holds, say to go for 2.2 and what it takes.>

## Must fix

### 1. <Problem in plain words>

- **Criterion:** 4.1.2 Name, Role, Value (A)
- **Where:** `src/Header.tsx:42`, or the page and element
- **Evidence:** <the code, or the measured values and how they were measured>
- **Who it affects:** <who, and what they cannot do>
- **Fix:** <the change in words. When it is a small code change, both blocks below; otherwise words only>

Now:

```<the file's language>
<the lines there now, copied from the file>
```

Change to:

```<the file's language>
<those lines with the smallest change>
```

## Still needed for 2.2

<Failures of criteria that are new in 2.2, in the same form.>

## Best practices

<Improvements that no A or AA criterion requires. Never call them failures.>

## Not checked

- **UNVERIFIED:** <each value or criterion that applies but could not be checked, why, and how to check it>
- **Needs a person:** <each one, and what to try>
- **Skipped files:** <named, with the reason>
````

## Rules

- **Every finding has all five parts**: criterion with its level, where, evidence, who it affects, fix. Its evidence starts with where it came from: `[axe]`, `[checker]` or `[reading]`, and more than one when they agree. A table is fine if it has a column for each. Write a separate report for each page.
- **Without a browser**, the evidence for a contrast ratio or a size starts with `UNVERIFIED (calculated from source)`, and the result line says how many findings rest on such values.
- **Count each problem once**, under the criterion that fits best. Name a second criterion only if it needs a separate fix. The same problem in twenty places is one finding with a list.
- **Order** by harm: what stops someone from finishing a task comes first. 2.1 failures come before those new in 2.2.
- **2.2 includes 2.1.** Any 2.1 failure means 2.2 is not met either.
- **"No failures found" is only about what was checked.** If anything that applies is unverified or needs a person, the result line ends with "N criteria still to check". Never write "passes", "compliant", "accessible" or a score.
- **A developer who asks for 2.1 only** still gets both lines. Say what 2.2 adds and why it is worth it: it helps people with low vision, limited movement and memory or reading difficulties. Do not give legal advice; which version a law or contract asks for is theirs to confirm.
- **A `check` from the checker is not a failure** until you have looked and can say why.

## Showing a fix

A fix with code always has both halves, under **Now:** and **Change to:**: the lines as they are, then the smallest change in the project's own style. The new code alone is not enough. Use the file's language tag and only the lines that matter. For example, for `about.html`:

Now:

```html
<img src="logo.svg" alt="image">
```

Change to:

```html
<img src="logo.svg" alt="Acme">
```

- **When the words depend on what the developer means**, such as alt text, a label or a link's text, say so: "A suggestion: check the wording." If you cannot tell what a picture is for, say what the text should cover. Do not invent it.
- **When no small code change fixes it**, such as a focus order, a reordering of elements or a layout, say what to change in words and give no code block. This holds even when you could write the rearranged code.
- **Showing a fix changes nothing.** Edit project files only when the developer asks.

## After a build

Keep it short: the two result lines, what was built to meet which criteria, what was measured or operated, and **Not checked**. Fix failures in what you built before reporting; list failures you noticed in code you did not build as follow-ups.
