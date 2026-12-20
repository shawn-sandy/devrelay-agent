# Source: a design

Load this file when the source is a design rather than running code: a Figma, Sketch or Penpot file, a design canvas, exported frames, or screenshots with annotations.

## Read it

Read it through whatever the host offers: a design tool connection, an export, or images the developer attached. If you can reach only part of it, say which frames you could not read and ask for them; do not guess what they show.

Note each frame or artboard, the components and variants it uses, the design tokens (colours, type, spacing, radius, shadows), annotations and redlines, and any states the designer drew (hover, empty, error, mobile).

## Parts

Each frame, artboard or clearly separate region within one is a part. Several frames of the same screen at different sizes are one part with responsive requirements, not several parts.

## Tokens and components

Map each design token to the repository's existing token or variable. Where none matches, list it as an open question rather than adding a new value. Map each design component to the repository's existing component; a design component with no match is its own part or a follow-up, as the developer decides.

## Excerpts

Each part's excerpt is an export of its frame (an image, or the tool's code or measurements for it) saved at the path the spec records, with the tokens it uses written beside it.

## Scope

The design is the scope limit. States, sizes or interactions it does not show become quality requirements on its parts (from the take-stock step) or questions; they are not new screens.

## Checks it adds

- Each part matches its frame in layout, content and tokens at each size the design shows (per part).
- No raw colour, size or font value where the spec maps a token (per part).
- An accessibility scan of the whole page with no serious issues (whole page).
