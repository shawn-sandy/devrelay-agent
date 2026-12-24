# Forms and sign-in

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for inputs, validation, multi-step forms, checkout, account and sign-in.

### 1.3.5 Identify Input Purpose · AA

Fields about the user have the matching `autocomplete` value: `name`, `given-name`, `email`, `tel`, `street-address`, `postal-code`, `bday`. Only for information about the person filling in the form.

### 3.2.2 On Input · A

Changing a field does not submit, navigate or move focus by itself unless the person was told first. A `<select>` that jumps to another page fails.

### 3.3.1 Error Identification · A

When an error is detected, text says which field is wrong and what is wrong. A red border is not enough.

### 3.3.2 Labels or Instructions · A

Every field has a label, and any format or rule is stated before it is needed. Say which fields are required. A placeholder disappears when typing starts, so it does not replace a label.

### 3.3.3 Error Suggestion · AA

If the fix is known, say it: "Enter a date like 24/12/2026", not "Invalid date". Security is the exception, as with a wrong password.

### 3.3.4 Error Prevention (Legal, Financial, Data) · AA

Submissions that buy, commit legally, change or delete the user's data, or send test answers can be reversed, or are checked with a chance to correct, or are confirmed on a review step. One of the three is enough.

### 3.3.7 Redundant Entry · A · new in 2.2

Within one process, information already given is filled in or can be picked. Exceptions: retyping is essential, needed for security, or the old value is no longer valid.

### 3.3.8 Accessible Authentication (Minimum) · AA · new in 2.2

No sign-in step depends on remembering, transcribing or solving something, unless there is another way or help. Letting a password manager fill the field, and allowing paste, is enough help. Picking objects or your own photos is allowed at this level.

- Never block paste on a password or code field.
- Use `autocomplete="current-password"`, `new-password` and `one-time-code`.
- Do not split a code into boxes that cannot take a pasted value.

## Build it this way

```tsx
// Good: label, hint, and an error in text that is announced, tied to its field and focused
import { useId, useRef, useState, type FormEvent } from "react";

interface EmailFormProps {
  onSubmit: (email: string) => void;
}

export function EmailForm({ onSubmit }: EmailFormProps) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);

  function submit(event: FormEvent<HTMLFormElement>): void {
    event.preventDefault();
    const field = input.current;
    if (!field) return;
    if (!field.validity.valid) {
      setError("Enter an email address like name@example.com.");
      field.focus();
      return;
    }
    setError(null);
    onSubmit(field.value);
  }

  return (
    <form noValidate onSubmit={submit}>
      <label htmlFor={id}>Email (required)</label>
      <p id={`${id}-hint`}>We send your receipt here.</p>
      <input
        ref={input}
        id={id}
        name="email"
        type="email"
        autoComplete="email"
        required
        aria-invalid={error !== null}
        aria-describedby={error ? `${id}-error ${id}-hint` : `${id}-hint`}
      />
      <p id={`${id}-error`} role="alert">{error}</p>
      <button type="submit">Send receipt</button>
    </form>
  );
}
```

The alert region is in the page before the error is, so the error is announced even when focus is already in the field, as after pressing Enter. `aria-describedby` lets people hear it again when they return. With several errors, use one summary at the top as the alert, link it to each field, and leave the alert role off the single messages.

```html
<!-- Good: a group of choices has a name -->
<fieldset>
  <legend>Plan</legend>
  <label><input type="radio" name="plan" value="basic"> Basic</label>
  <label><input type="radio" name="plan" value="pro"> Pro</label>
</fieldset>

<!-- Good: a password manager can fill both fields -->
<label for="user">Email</label>
<input id="user" type="email" autocomplete="username">
<label for="pass">Password</label>
<input id="pass" type="password" autocomplete="current-password">
```

## Look for

- An error shown only by colour, or shown but not tied to its field with `aria-describedby`.
- `onpaste` handlers that cancel, and code inputs that lose a pasted value.
- A billing step that asks for the shipping address again with no "same as shipping".
