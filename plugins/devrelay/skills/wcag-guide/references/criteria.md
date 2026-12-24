# WCAG 2.2 A and AA criteria

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

All 55 criteria a build or review answers for. A page meets the 2.1 AA minimum when every row without "yes" holds, and the 2.2 AA target when all rows hold.

- **New in 2.2** decides which result a failure counts against. A 2.1 failure also fails 2.2.
- **Topic** is the file with the requirement in plain words, how to build it, and what to look for.
- **Judged by** is the least it takes to answer: `code` (reading source is enough), `browser` (the page has to be rendered and measured or operated), `person` (someone has to judge meaning, or watch, listen or try it across pages). Source can still prove a *failure* of a `browser` or `person` row.

4.1.1 Parsing is not in the table. WCAG 2.2 removed it, and W3C's note in WCAG 2.1 says to treat it as always satisfied for HTML and XML. Never report it. Report what broken markup causes, such as a missing name, under the criterion it affects.

| Criterion | Name | Level | New in 2.2 | Topic | Judged by |
| --- | --- | --- | --- | --- | --- |
| 1.1.1 | Non-text Content | A |  | [structure](structure.md) | person |
| 1.2.1 | Audio-only and Video-only (Prerecorded) | A |  | [media](media.md) | person |
| 1.2.2 | Captions (Prerecorded) | A |  | [media](media.md) | person |
| 1.2.3 | Audio Description or Media Alternative (Prerecorded) | A |  | [media](media.md) | person |
| 1.2.4 | Captions (Live) | AA |  | [media](media.md) | person |
| 1.2.5 | Audio Description (Prerecorded) | AA |  | [media](media.md) | person |
| 1.3.1 | Info and Relationships | A |  | [structure](structure.md) | person |
| 1.3.2 | Meaningful Sequence | A |  | [structure](structure.md) | person |
| 1.3.3 | Sensory Characteristics | A |  | [structure](structure.md) | person |
| 1.3.4 | Orientation | AA |  | [visual](visual.md) | browser |
| 1.3.5 | Identify Input Purpose | AA |  | [forms](forms.md) | code |
| 1.4.1 | Use of Color | A |  | [visual](visual.md) | person |
| 1.4.2 | Audio Control | A |  | [media](media.md) | person |
| 1.4.3 | Contrast (Minimum) | AA |  | [visual](visual.md) | browser |
| 1.4.4 | Resize Text | AA |  | [visual](visual.md) | browser |
| 1.4.5 | Images of Text | AA |  | [visual](visual.md) | person |
| 1.4.10 | Reflow | AA |  | [visual](visual.md) | browser |
| 1.4.11 | Non-text Contrast | AA |  | [visual](visual.md) | browser |
| 1.4.12 | Text Spacing | AA |  | [visual](visual.md) | browser |
| 1.4.13 | Content on Hover or Focus | AA |  | [widgets](widgets.md) | browser |
| 2.1.1 | Keyboard | A |  | [keyboard](keyboard.md) | browser |
| 2.1.2 | No Keyboard Trap | A |  | [keyboard](keyboard.md) | browser |
| 2.1.4 | Character Key Shortcuts | A |  | [keyboard](keyboard.md) | person |
| 2.2.1 | Timing Adjustable | A |  | [media](media.md) | person |
| 2.2.2 | Pause, Stop, Hide | A |  | [media](media.md) | person |
| 2.3.1 | Three Flashes or Below Threshold | A |  | [media](media.md) | person |
| 2.4.1 | Bypass Blocks | A |  | [structure](structure.md) | person |
| 2.4.2 | Page Titled | A |  | [structure](structure.md) | code |
| 2.4.3 | Focus Order | A |  | [keyboard](keyboard.md) | browser |
| 2.4.4 | Link Purpose (In Context) | A |  | [structure](structure.md) | person |
| 2.4.5 | Multiple Ways | AA |  | [structure](structure.md) | person |
| 2.4.6 | Headings and Labels | AA |  | [structure](structure.md) | person |
| 2.4.7 | Focus Visible | AA |  | [keyboard](keyboard.md) | browser |
| 2.4.11 | Focus Not Obscured (Minimum) | AA | yes | [keyboard](keyboard.md) | browser |
| 2.5.1 | Pointer Gestures | A |  | [pointer](pointer.md) | person |
| 2.5.2 | Pointer Cancellation | A |  | [pointer](pointer.md) | person |
| 2.5.3 | Label in Name | A |  | [widgets](widgets.md) | person |
| 2.5.4 | Motion Actuation | A |  | [pointer](pointer.md) | person |
| 2.5.7 | Dragging Movements | AA | yes | [pointer](pointer.md) | person |
| 2.5.8 | Target Size (Minimum) | AA | yes | [pointer](pointer.md) | browser |
| 3.1.1 | Language of Page | A |  | [structure](structure.md) | code |
| 3.1.2 | Language of Parts | AA |  | [structure](structure.md) | person |
| 3.2.1 | On Focus | A |  | [keyboard](keyboard.md) | browser |
| 3.2.2 | On Input | A |  | [forms](forms.md) | browser |
| 3.2.3 | Consistent Navigation | AA |  | [structure](structure.md) | person |
| 3.2.4 | Consistent Identification | AA |  | [structure](structure.md) | person |
| 3.2.6 | Consistent Help | A | yes | [structure](structure.md) | person |
| 3.3.1 | Error Identification | A |  | [forms](forms.md) | person |
| 3.3.2 | Labels or Instructions | A |  | [forms](forms.md) | person |
| 3.3.3 | Error Suggestion | AA |  | [forms](forms.md) | person |
| 3.3.4 | Error Prevention (Legal, Financial, Data) | AA |  | [forms](forms.md) | person |
| 3.3.7 | Redundant Entry | A | yes | [forms](forms.md) | person |
| 3.3.8 | Accessible Authentication (Minimum) | AA | yes | [forms](forms.md) | person |
| 4.1.2 | Name, Role, Value | A |  | [widgets](widgets.md) | code |
| 4.1.3 | Status Messages | AA |  | [widgets](widgets.md) | browser |
