# UI previews

A `## Previews` item is one self-contained HTML document in the spec. The view shows it as a live, isolated frame beside the plan. A preview is the structure target for the steps it names, so treat it as a contract, not decoration.

## When

- Only when the plan changes something people see.
- Add one preview per component or surface that changes, not one per step. Steps with nothing visible get none.
- A preview is not a multi-screen flow or an editable design. Those belong in a prototype or design tool.

## Syntax

````markdown
## Previews

- Save button states (steps 2, 3)
  Tokens from src/styles/tokens.css; lowest contrast measured 5.7:1.
  ```html
  <!doctype html>
  <html lang="en">
  …
  </html>
  ```
````

The bullet line is the label, with an optional `(step N)` or `(steps N, M)` tag. Indented lines describe the preview. Each item has exactly one fenced `html` block. If the document contains three backticks in a row, make the outer fence longer.

## Contract

- **A full document:** doctype, `<html lang>`, a `<meta charset="utf-8">` head, and a body. Not a fragment.
- **Nothing external:** no network URLs, web fonts, CDN scripts or remote images. Use system fonts and inline everything. The frame has no access to the page around it, storage or cookies, so keep state in memory.
- **The project's real tokens:** copy colours, spacing and type from the project's stylesheet and cite the file in the description. Never invent a palette.
- **Light and dark:** put light values on `:root` and dark values in `@media (prefers-color-scheme: dark)`.
- **Every state side by side:** default, hover or focus, disabled, error, empty and loading, whichever apply, each labelled and all visible at once. Give hover and focus a class that shares the real selector (`.btn:focus-visible, .btn.is-focus`).
- **Accessible markup:** real buttons, labels and inputs; errors wired with `aria-invalid` and `aria-describedby`; a visible focus style; contrast of at least 4.5:1 for text, measured and recorded in the description.
- **Reduced motion:** stop animations under `@media (prefers-reduced-motion: reduce)`.
- **Small:** about 4 KB or less. A preview that needs more is a prototype.
- **No form reloads:** use `type="button"`, or prevent the default submit. The view blocks form submissions anyway.
- **Stay on the page:** no links to other sites and no script that changes `location` or opens windows. The view blocks outside loads and form submissions, but it cannot stop a script from navigating its own frame, so the check warns when a preview looks like it names an outside address or navigates. That check is best-effort: it catches common patterns, such as links to other sites or to `//localhost`, and setting `location`, but indirect navigation can slip past it. Review previews that run scripts.
