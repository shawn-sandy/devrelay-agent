# Source: a web page

Load this file when the source is a live web page or site the developer points to, as the model for what to build.

## Rights first

Before reading the page in depth, confirm in the question round that the developer owns the page, or has the rights to rebuild it (their own site, their employer's or client's site, or a page licensed for reuse). If the page is someone else's and they have no such rights, do not rebuild it: offer to build an original page that meets the same goals, or to work from a page they do own.

Read only what anyone can see without signing in. Do not sign in, get past a paywall, or collect content behind an account to build from it. Do not copy someone else's text, images, logos or brand into the repository; use placeholders and record the real content as a follow-up.

## Read it

Read the page once in a browser if the host has one, otherwise from its fetched markup. Note its regions, the content and data each shows, its controls and what they drive, the states you can see, and its behaviour at phone, tablet and desktop widths.

The page shows what to build, not how: rebuild it in the repository's own stack, components and tokens. Do not copy its markup, styles, scripts or framework.

## Parts

Each region of the page is a part, as for a prototype.

## Excerpts

Each part's excerpt is a screenshot of its region at each width, plus notes on its content and behaviour, saved at the path the spec records.

## Scope

The page is the scope limit. Its third-party widgets, tracking, ads and features the developer did not ask for are out of scope; record any the build depends on as follow-ups.

## Checks it adds

- Each part matches its screenshot in layout and content at each width, using the repository's components and tokens (per part).
- No markup, styles, scripts or assets copied from the source page (whole page).
- An accessibility scan of the whole page with no serious issues (whole page).
