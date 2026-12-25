---
status: in-progress
branch: feat/artifact-notes-app
issue: https://github.com/shawn-sandy/devrelay-agent/issues/82
artifact: ab3cb4b3-18b6-4fc9-8f93-c8ef990c4297
published: 55d821ce983f
repo: shawn-sandy/devrelay-agent
created: 2026-12-25
updated: 2026-12-25
priority: Medium
difficulty: Small
---

# Implementation brief: Artifact app that Claude can read

**View:** [published page](https://claude.ai/artifact/N9R621mVnuNRmARgEYigq4)

**Issue:** [#82](https://github.com/shawn-sandy/devrelay-agent/issues/82)

**Goal:** Give Shawn a private app, built as a Claude artifact, where he saves simple notes and the app's settings, and both last between visits and devices. In any later chat, he can paste the app's link and Claude reads them back.

**Scope:**

- A form to add a note (title, note, tag and date), plus edit and delete.
- A list of saved notes that updates live, with search, and a small settings panel (default tag and sort order).
- Notes and settings stored in the artifact database: one record per note, with created and updated dates, and one record for the settings.
- A short description of the data saved beside the notes, so Claude in a new chat knows what each field means, and a "Use with Claude" section in the app with access steps and a test prompt to copy.
- Installable from Claude Desktop as its own app; it also works in a browser.

**Constraints:**

- Anything that must last goes in the artifact database (`db`), never `localStorage`, which Claude can't read. Defaults: 100 MB, 25,000 records, 256 KB a record.
- Private, one user, on a Pro plan or above. No sharing, roles, file uploads, or disk access.
- No passwords, API keys or card numbers in the database.
- JavaScript is type-checked, and saved data is checked before it is shown.
- Assumed: default tag and sort order are the first two settings.
- Source: `examples/artifact-notes/` in this repository. Live app: [Artifact Notes](https://claude.ai/artifact/NhQmRbA3ohUKTUwvosAqsu).

**Developer handoff:**

Before merging:

- [ ] Install the app from Claude Desktop and confirm it opens with the saved notes.

**Acceptance criteria:**

- [x] Editing a note changes only that record, proven by comparing every record before and after in a browser run with a stand-in database.
- [x] Deleting a note removes only that record, proven the same way.
- [x] A failed save keeps the typed text and shows an error, proven by a run with a stand-in database that refuses the write.
- [x] With no notes, the app shows how to add the first one, proven by a rendered page.
- [x] `tsc --strict --checkJs` on `app.js` exits with no errors.
- [ ] Start to finish: add three notes and change a setting in the live app, reload it, then a separate session given only the link reads all four back correctly.
  Blocked: saving in the live app needs Shawn's signed-in browser, and he has not been asked yet to allow it. With a stand-in database, a note and the settings survived a reload; Claude's tools also read two sample notes from the live database.

**Delivery:** A private artifact link, the source files, and evidence for each check. Ask before sharing the app or merging.

**Approval:** Approved on 2026-12-25, with an issue in `shawn-sandy/devrelay-agent`.
