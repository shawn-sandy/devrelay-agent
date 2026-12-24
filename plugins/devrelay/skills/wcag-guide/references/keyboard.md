# Keyboard and focus

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for anything a person clicks, opens, closes or moves through, and for sticky headers, footers and banners.

### 2.1.1 Keyboard · A

Everything the mouse can do, the keyboard can do, with no timing. The exception is input that depends on the path of the movement, such as freehand drawing.

### 2.1.2 No Keyboard Trap · A

Focus can always leave a component with the keyboard. A modal dialog that holds focus is fine as long as Escape or a Close button lets people out.

### 2.1.4 Character Key Shortcuts · A

A shortcut that is a single letter, number or symbol can be turned off or remapped, or works only while its component has focus. Speech input can set these off by accident.

### 2.4.3 Focus Order · A

Focus moves in an order that keeps the meaning. When a dialog opens, focus goes into it; when it closes, focus returns to what opened it. When the focused item is removed, focus goes somewhere sensible, not to the top of the page.

### 2.4.7 Focus Visible · AA

There is a visible indicator on whatever has keyboard focus. Any visible change counts here. The 3:1 contrast of an indicator you style yourself comes from 1.4.11.

### 2.4.11 Focus Not Obscured (Minimum) · AA · new in 2.2

The focused item is not *entirely* hidden by content the author put on top: sticky bars, cookie banners, chat buttons. Partly hidden passes. Content the user opened does not count if they can reveal the focused item without moving focus, for example with Escape.

### 3.2.1 On Focus · A

Receiving focus does not navigate, submit, open a window or move focus on.

## Build it this way

Use the native element first. `<button>`, `<a href>`, `<details>` and `<dialog>` bring focus, keys and roles with them.

```tsx
// Good
export function DeleteButton({ onDelete }: { onDelete: () => void }) {
  return (
    <button type="button" onClick={onDelete}>
      Delete
    </button>
  );
}
```

```tsx
// Bad: no role, no focus, no keys
export function DeleteButton({ onDelete }: { onDelete: () => void }) {
  return <div onClick={onDelete}>Delete</div>;
}
```

A `<div role="button">` needs `tabindex="0"`, Enter on key down and Space on key up. That is a lot of code to get back what `<button>` already does.

```css
/* Good: a clear ring for keyboard focus, and room for a sticky header and footer */
:focus-visible {
  outline: 3px solid #1d4ed8;
  outline-offset: 2px;
}

html {
  scroll-padding-top: 5rem;
  scroll-padding-bottom: 4rem;
}
```

```css
/* Bad: the ring is gone and nothing replaces it */
button:focus {
  outline: none;
}
```

A background or colour change can count as the indicator, but look at it. `outline: 2px solid transparent` with a `box-shadow` ring is a good pattern: the outline comes back in forced-colours mode, where shadows are removed.

## Look for

- Focus after an action: item deleted, filter applied, step changed, dialog closed.
- `tabindex` above 0. It is allowed, but it nearly always breaks the order.
- Controls that are off screen or transparent but still take focus. `display: none`, `hidden` and `inert` remove them properly; `opacity: 0` and `height: 0` do not.
- Menus that only open on hover.
