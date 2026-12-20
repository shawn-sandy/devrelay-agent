# Source: a prototype

Load this file when the source is a runnable prototype: an HTML page, a clickable mockup, or a prototype route in the repository. This is Build Team's original path and works exactly as before.

## Read it

Read the prototype once. Note its parts (regions such as header, tiles, cards, charts, tables), the data each part reads and every derived figure with its definition, the controls and which parts they drive, the states to render, and any backend work the page needs.

## Parts

Each region of the prototype is a part. The page shell gets a named slot for each one.

## Excerpts

Save each part's own section of the prototype (its markup and the styles it uses) at the excerpt path the spec records. Workers read only their excerpt, never the whole prototype.

## Scope

The prototype is the scope limit. Placeholders, future work and review-only notes it shows are out of scope; record them as follow-ups.

## Checks it adds

- Each part matches its prototype excerpt in layout and content (per part).
- An accessibility scan of the whole page with no serious issues (whole page).
