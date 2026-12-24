# Colour, zoom and layout

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for styles, themes, design tokens, dark mode, charts and responsive layout.

### 1.3.4 Orientation · AA

The page works in portrait and landscape. Do not lock one unless it is essential.

### 1.4.1 Use of Color · A

Colour is never the only sign of an error, a state, a link in text or a chart series. Add text, an icon, a pattern or an underline. A link in a paragraph marked only by colour can pass if it differs from the text by 3:1 and gains another cue on hover and focus; an underline is simpler.

### 1.4.3 Contrast (Minimum) · AA

Text and images of text: 4.5:1 with the background. Large text: 3:1. Large means at least 24px (18pt), or 18.66px (14pt) when bold. Exempt: disabled controls, decoration, hidden text and logos. Placeholder text is not exempt.

### 1.4.4 Resize Text · AA

Text can grow to 200% with nothing lost or cut off. Do not set `user-scalable=no` or a `maximum-scale` under 2. Fixed heights on text boxes are the usual cause of clipping.

### 1.4.5 Images of Text · AA

Use real text, unless the picture of the text is essential, as in a logo.

### 1.4.10 Reflow · AA

At a width of 320 CSS pixels (1280 zoomed to 400%) there is no sideways scrolling and nothing is lost. Exempt: parts that need two dimensions, such as data tables, maps, diagrams, video and games. The exception covers that part, not the page around it.

### 1.4.11 Non-text Contrast · AA

3:1 against what is next to it, for whatever is needed to recognise a control and its state (a field's border, a checkbox tick, a custom focus ring) and to understand a graphic (icons, chart lines). Exempt: disabled controls and browser defaults left as they are. A button whose text already identifies it does not need a border at 3:1.

### 1.4.12 Text Spacing · AA

Nothing is cut off or overlaps when the user sets line height to 1.5, paragraph spacing to 2, letter spacing to 0.12 and word spacing to 0.16 times the font size. Your own styles do not have to use these values.

## Measure, do not guess

Use the method in [testing.md](testing.md). A colour in the source is not the colour on the screen: variables, themes, opacity, gradients and overrides change it. Measure each theme and each state: default, hover, focus, selected, error.

```css
/* Good: #595959 on white is 7.00:1 */
.note {
  color: #595959;
  background: #ffffff;
}
```

```css
/* Bad: #999999 on white is 2.84:1 */
.note {
  color: #999999;
  background: #ffffff;
}
```

```css
/* Good: a layout that reflows, and text boxes that can grow */
.cards {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
  gap: 1rem;
}

.card {
  min-height: 8rem;
}
```

## Look for

- Grey helper text, placeholders and text over photos or gradients.
- Dark mode, where only the light theme was checked.
- Error and success states told apart by red and green only.
- Forced-colours mode, where backgrounds and shadows disappear. That is a best practice, not a criterion.
