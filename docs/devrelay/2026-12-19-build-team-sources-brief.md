---
created: 2026-12-19
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Build Team builds from any source

2026-12-19 · Shawn

**Goal:** Build Team can take a large build from any of four sources (a prototype, an approved implementation blueprint, a design, or a web page) and build it into the repository in parts, front end or back end. Today it only accepts a prototyped UI build, so non-UI blueprints and designs have no way in.

**Scope:**

- One intake step that names the source and maps it into Build Team's existing shared spec, so everything after intake (readiness questions, approval, shared code, parts, stitching, checks) stays the same.
- **Prototype:** unchanged. Regions become parts, with prototype excerpts as the reference.
- **Blueprint:** lanes become parts, `owns:` lists become each part's files, `after:` becomes the merge order, and each lane's `Verify:` lines become that part's checks. Build Team does not re-plan what the approved blueprint settled; open gaps go back into the blueprint as approved changes. Steps are ticked in the blueprint as their checks pass.
- **Design:** frames or artboards (Figma, a Claude design canvas, or exported images) become parts, used the way prototype excerpts are today, with the project's tokens mapped from the design.
- **Web page:** its structure, content and states are captured as the reference and rebuilt in the repository's own stack and conventions, not copied. Only pages the developer owns or has the right to reproduce; the brand, text and images of someone else's site are not reproduced.
- **Back-end parts:** checked with the repository's own tests, type checks and commands, not browser or visual checks.
- Description and trigger phrases cover the new sources; README, usage guide and CHANGELOG are updated.

**Constraints:**

- `build-team/SKILL.md` was close to its size cap, so the per-source detail moves into one reference file per source, loaded only for that source. The core stays at or under 500 lines.
- Portable across Claude and ChatGPT; no platform-only tools in the core.
- The prototype path behaves exactly as today.
- Small jobs still go to Build Task.
- Non-goals: building without an approved spec, and scraping pages behind a sign-in.

**Acceptance criteria:**

1. Each of the four sources, given a small sample, produces a valid shared spec with parts, files, checks and follow-ups.
2. A prototype build runs through the same steps and questions as before this change.
3. An approved blueprint with non-UI lanes is built with no prototype questions, and its lanes, files, merge order and checks carry over unchanged.
4. A web page from a site the developer doesn't own triggers a rights question before anything is captured.
5. `build-team/SKILL.md` stays at or under 500 lines, and the marketplace validator and tests pass.

**Delivery:** One PR with the updated skill, the four source references, docs and tests, plus this brief saved as a record.

**Approval:** Approved on 19 Dec 2026.
