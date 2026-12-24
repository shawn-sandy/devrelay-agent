# Structure, text and links

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

Load this for pages, layouts, images, icons, headings, lists, tables, links and navigation.

### 1.1.1 Non-text Content · A

Everything that is not text has a text alternative that does the same job. Decoration is hidden from assistive technology.

- Informative image: `alt` says what it tells the reader. An image inside a link or button: `alt` says where it goes or what it does.
- Decoration: `alt=""` for `<img>`, `aria-hidden="true"` for an inline SVG or icon component.
- Chart or diagram: a short `alt`, plus the data or a description in the page.
- A CAPTCHA needs a text description of its purpose and a version for another sense.

`alt` that repeats the caption, the file name or "image of" is present but useless. That is for a person to judge.

### 1.3.1 Info and Relationships · A

What the layout shows, the code says too: headings, lists, tables, groups, labels and landmarks.

- Use the element that means it: `<h1>`–`<h6>`, `<ul>`, `<ol>`, `<table>` with `<th scope>`, `<fieldset>` with `<legend>`, `<main>`, `<nav>`.
- Text that looks like a heading but is a styled `<div>` fails.
- Skipping a heading level is not a failure by itself. Report it as a best practice.

### 1.3.2 Meaningful Sequence · A

The source order makes sense when read straight through. Watch for `order`, `flex-direction: row-reverse`, grid placement and absolute positioning that change the visual order of content whose order matters.

### 1.3.3 Sensory Characteristics · A

Instructions do not depend only on shape, size, position or sound. "Press Save, the round button on the right" is fine; "press the round button" is not.

### 2.4.1 Bypass Blocks · A

People can skip what repeats on every page. A `<main>` landmark or proper headings can be enough; a skip link helps keyboard users most.

### 2.4.2 Page Titled · A

`<title>` names the page's topic or purpose. In a single-page app it changes with the view.

### 2.4.4 Link Purpose (In Context) · A

The link text, alone or with its sentence, list item, table cell or paragraph, says where it goes. A bare "Read more" in a card fails unless that context, or a longer name such as "Read more about returns", explains it.

### 2.4.5 Multiple Ways · AA

There are at least two ways to reach each page: menu, search, site map, related links. Steps inside a process are exempt.

### 2.4.6 Headings and Labels · AA

The headings and labels that exist describe their topic or purpose. This criterion does not require headings to be there.

### 3.1.1 Language of Page · A

`<html lang="en">`, with the language the page is really in.

### 3.1.2 Language of Parts · AA

A passage in another language has its own `lang`. Names and words that have become part of the main language are exempt.

### 3.2.3 Consistent Navigation · AA

Navigation that repeats across pages keeps the same relative order. Build it once in a shared layout.

### 3.2.4 Consistent Identification · AA

The same function has the same name everywhere: not "Search" on one page and "Find" on another.

### 3.2.6 Consistent Help · A · new in 2.2

If contact details, a contact form or chat, a help page or a chatbot appear on several pages, they come in the same order relative to the rest of the page. It does not require you to offer help.

## Build it this way

```html
<!-- Good -->
<!doctype html>
<html lang="en">
  <head>
    <title>Order history · Acme</title>
  </head>
  <body>
    <a class="skip-link" href="#main">Skip to main content</a>
    <header>
      <nav aria-label="Main">
        <ul>
          <li><a href="/">Home</a></li>
          <li><a href="/orders" aria-current="page">Orders</a></li>
        </ul>
      </nav>
    </header>
    <main id="main" tabindex="-1">
      <h1>Order history</h1>
      <h2>December</h2>
      <article>
        <h3 id="order-81">Order 81</h3>
        <a id="view-81" href="/orders/81" aria-labelledby="view-81 order-81">View details</a>
      </article>
    </main>
  </body>
</html>
```

```css
/* Good: the skip link is off screen until it has focus */
.skip-link {
  position: absolute;
  left: 0;
  transform: translateY(-120%);
}

.skip-link:focus {
  transform: translateY(0);
}
```

Text only for screen readers, when visible text is not possible:

```css
/* Good */
.visually-hidden:not(:focus):not(:active) {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}
```
