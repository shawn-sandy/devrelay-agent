# Pointer, touch and dragging

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for touch targets, icon rows, carousels, maps, sliders, sortable lists and swipe actions.

### 2.5.1 Pointer Gestures · A

Anything done with several fingers or by drawing a path (pinch, swipe) can also be done with a single tap or click. Swipe carousels need Previous and Next buttons; pinch zoom needs + and −.

### 2.5.2 Pointer Cancellation · A

Nothing happens on press alone: act on release, so people can slide off to cancel, or offer undo. `click` does this already. Watch for actions on `mousedown`, `pointerdown` and `touchstart`.

### 2.5.4 Motion Actuation · A

Anything done by shaking or tilting has an ordinary control too, and responding to motion can be turned off.

### 2.5.7 Dragging Movements · AA · new in 2.2

Anything done by dragging can be done with single clicks or taps: buttons, a menu, or tap to pick up and tap to place. A keyboard alternative does not meet this one by itself, because it does not help someone who uses only a pointer. Exempt: dragging is essential, or the browser provides it unmodified, such as scrolling or a native range input.

### 2.5.8 Target Size (Minimum) · AA · new in 2.2

Each target is at least 24 by 24 CSS pixels. A smaller one passes when any of these is true:

- **Spacing:** a 24px circle centred on it touches no other target, and no circle of another small target.
- **Equivalent:** another control on the page does the same and meets this criterion itself.
- **Inline:** it is in a sentence, or its size is limited by the line height of text around it.
- **Browser default:** its size was not changed by the author.
- **Essential:** the size matters for the information, such as pins on a map, or the law requires it.

Check the exceptions before calling a small target a failure. 44 by 44 is a good size to aim for on touch screens, but it is the AAA criterion, so report less than that only as a best practice.

## Build it this way

```tsx
// Good: a list that can be dragged elsewhere in the code, and reordered here with single clicks
interface Item {
  id: string;
  name: string;
}

interface ReorderListProps {
  items: Item[];
  onMove: (from: number, to: number) => void;
}

export function ReorderList({ items, onMove }: ReorderListProps) {
  return (
    <ol>
      {items.map((item, index) => (
        <li key={item.id}>
          {item.name}
          <button
            type="button"
            className="icon-button"
            aria-label={`Move ${item.name} up`}
            aria-disabled={index === 0}
            onClick={() => index > 0 && onMove(index, index - 1)}
          >
            ↑
          </button>
          <button
            type="button"
            className="icon-button"
            aria-label={`Move ${item.name} down`}
            aria-disabled={index === items.length - 1}
            onClick={() => index < items.length - 1 && onMove(index, index + 1)}
          >
            ↓
          </button>
        </li>
      ))}
    </ol>
  );
}
```

`aria-disabled` keeps focus on the button when an item reaches the end; `disabled` would drop it. Announce the new position in a status region (4.1.3).

```css
/* Good: the target is bigger than the icon */
.icon-button {
  display: inline-grid;
  place-items: center;
  min-width: 2.75rem;
  min-height: 2.75rem;
}
```
