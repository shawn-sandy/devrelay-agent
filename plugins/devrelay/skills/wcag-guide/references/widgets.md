# Custom widgets and messages

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for dialogs, menus, tabs, accordions, comboboxes, tooltips, toasts, loading states and icon buttons.

### 1.4.13 Content on Hover or Focus · AA

Content that appears on hover or focus can be dismissed without moving away (Escape), can be hovered itself, and stays until the person leaves, dismisses it or it stops being true. Browser tooltips from `title` are exempt, but keyboard and touch users never see them.

### 2.5.3 Label in Name · A

When a control has visible text, its accessible name contains that text. A button that shows "Search" and has `aria-label="Find products"` fails for people who say "click Search". Best practice: start the name with the visible text.

### 4.1.2 Name, Role, Value · A

Every control tells assistive technology its name, its role, and its state or value, and tells it when they change. Native elements do this when used as intended.

- Icon button: `aria-label`, or visually hidden text.
- State: `aria-expanded`, `aria-pressed`, `aria-selected`, `aria-checked`, `aria-current`, kept up to date.
- Never put `aria-hidden="true"` on something that can take focus, or around it.
- No ARIA is better than wrong ARIA. A role promises the keyboard behaviour that goes with it.

### 4.1.3 Status Messages · AA

A message that appears without taking focus (saved, 12 results, loading, an error summary) is in a live region: `role="status"` for most, `role="alert"` for something urgent. The region has to be in the page *before* the text goes into it.

## Build it this way

Look for the project's own component, or a well-tested library, before writing one of these. For the expected keys of each pattern, see the ARIA Authoring Practices Guide: https://www.w3.org/WAI/ARIA/apg/patterns/

```tsx
// Good: the native modal dialog handles focus, Escape and the page behind it
import { useId, useRef, type ReactNode } from "react";

interface ConfirmProps {
  trigger: string;
  title: string;
  children: ReactNode;
  onConfirm: () => void;
}

export function Confirm({ trigger, title, children, onConfirm }: ConfirmProps) {
  const dialog = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  return (
    <>
      <button type="button" onClick={() => dialog.current?.showModal()}>
        {trigger}
      </button>
      <dialog ref={dialog} aria-labelledby={titleId}>
        <h2 id={titleId}>{title}</h2>
        {children}
        <button type="button" onClick={() => dialog.current?.close()}>
          Cancel
        </button>
        <button
          type="button"
          onClick={() => {
            dialog.current?.close();
            onConfirm();
          }}
        >
          Confirm
        </button>
      </dialog>
    </>
  );
}
```

`showModal()` moves focus in, makes the rest of the page inert, closes on Escape and returns focus on close. `show()` also moves focus in and can return it, but the page stays usable and Escape does nothing, so it suits a dialog that is not modal. Setting the `open` attribute yourself does none of this.

```tsx
// Good: tabs move focus with the arrow keys; only the active tab is in the tab order
import { useId, useRef, useState, type KeyboardEvent, type ReactNode } from "react";

interface Tab {
  label: string;
  content: ReactNode;
}

export function Tabs({ label, tabs }: { label: string; tabs: Tab[] }) {
  const id = useId();
  const [active, setActive] = useState(0);
  const buttons = useRef<Array<HTMLButtonElement | null>>([]);

  function onKeyDown(event: KeyboardEvent<HTMLDivElement>): void {
    const last = tabs.length - 1;
    const targets: Record<string, number> = {
      ArrowRight: active === last ? 0 : active + 1,
      ArrowLeft: active === 0 ? last : active - 1,
      Home: 0,
      End: last,
    };
    const next = targets[event.key];
    if (next === undefined) return;
    event.preventDefault();
    setActive(next);
    buttons.current[next]?.focus();
  }

  return (
    <div>
      <div role="tablist" aria-label={label} onKeyDown={onKeyDown}>
        {tabs.map((tab, index) => (
          <button
            key={tab.label}
            ref={(node) => {
              buttons.current[index] = node;
            }}
            type="button"
            role="tab"
            id={`${id}-tab-${index}`}
            aria-selected={index === active}
            aria-controls={`${id}-panel-${index}`}
            tabIndex={index === active ? 0 : -1}
            onClick={() => setActive(index)}
          >
            {tab.label}
          </button>
        ))}
      </div>
      {tabs.map((tab, index) => (
        <div
          key={tab.label}
          role="tabpanel"
          id={`${id}-panel-${index}`}
          aria-labelledby={`${id}-tab-${index}`}
          tabIndex={0}
          hidden={index !== active}
        >
          {tab.content}
        </div>
      ))}
    </div>
  );
}
```

```tsx
// Good: a disclosure whose name stays the same while its state changes, and a status region that is always there
import { useId, useState } from "react";

export function Filters({ resultCount }: { resultCount: number }) {
  const id = useId();
  const [open, setOpen] = useState(false);

  return (
    <section aria-label="Results">
      <button type="button" aria-expanded={open} aria-controls={id} onClick={() => setOpen(!open)}>
        Filters
      </button>
      <div id={id} hidden={!open}>
        <label>
          <input type="checkbox" name="stock" /> In stock only
        </label>
      </div>
      <p role="status">{resultCount} results</p>
    </section>
  );
}
```

```html
<!-- Bad: an icon button with no name -->
<button type="button"><svg viewBox="0 0 24 24"><path d="M4 4l16 16"></path></svg></button>

<!-- Good -->
<button type="button" aria-label="Close"><svg aria-hidden="true" viewBox="0 0 24 24"><path d="M4 4l16 16"></path></svg></button>
```

## Look for

- A name that changes together with the state: "Hide, expanded" is confusing. Change one of them.
- A toast that disappears before it can be read, or that holds the only copy of an action such as Undo.
- `role="menu"` on site navigation. It promises application-menu keys; a list of links is right.
- A live region added to the page together with its message. Many screen readers stay silent.
