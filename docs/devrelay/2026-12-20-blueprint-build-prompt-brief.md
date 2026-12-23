---
created: 2026-12-20
repo: shawn-sandy/devrelay-agent
---

# Implementation brief: Copy-ready build prompt in the blueprint view

**Goal:** Every blueprint's HTML view offers a "Copy build prompt" button: a short prompt to paste into any coding agent that points it at the markdown file and tells it how to build the blueprint. The prompt is assembled from the blueprint itself, not written by a model, so it is the same every time and always matches the spec.

**Scope:**
- A build-prompt section in the view (`assets/blueprint.html`) with a Copy button, beside the existing Copy markdown.
- The prompt is assembled from the spec: the file's path, the title and its "Done when" check, how to build it (lanes: hand to Build Team, one part per lane, merged in `after:` order; no lanes: the steps in order), tick steps and criteria only after their Verify passes, the open questions to settle first, and stop before committing or merging.
- `blueprint.py render` records the spec's path relative to the repository root so the prompt names the real file; a spec opened in the view's open panel uses a clear placeholder instead.

**Constraints:** The markdown stays the only source of truth; no new spec syntax. The view still loads nothing from the network and works inside artifacts (Copy only). The Python and JavaScript parsers keep identical results. Non-goals: per-lane or per-step prompts, prompts for Brief or Build Task.

**Acceptance criteria:**
- A blueprint with lanes gives a prompt naming Build Team and the lanes in merge order; one without lanes says to build the steps in sequence.
- A draft blueprint's prompt says it is not approved and to get approval first; a done blueprint shows no build prompt.
- Copy puts the exact prompt text on the clipboard, inside an artifact too.
- The prompt stays short (about 120 words, plus the open questions).
- New cases in `scripts/test_blueprint.py` cover lanes, no lanes, draft, done and a missing path, and `python -m unittest discover -s scripts -p "test_*.py"` passes.

**Delivery:** Working changes with test output; a PR when asked.

**Approval:** Approved 2026-12-20 ("Implement").
