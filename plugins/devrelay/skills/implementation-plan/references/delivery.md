# Delivering the plan page

The Markdown plan is always the source of truth and is always delivered. The page is a view of it. Every route below uses the same template, `../assets/plan-template.html`, which builds the page in the browser, so no Node or other runtime is needed. Use the first route the current host supports, and say in one line which one you used and why an earlier one wasn't available.

## Claude (claude.ai, Claude apps, Claude Code with the artifact tool)

1. **Artifact type, if one exists.** If the person or their organization has an "Implementation Plan" artifact type (list the artifact types to check), create the artifact from it and write only the plan's Markdown, following the type's own instructions.
2. **Artifact from files (default).** Publish an artifact from two files: `../assets/plan-template.html` unchanged as `index.html`, and the plan's Markdown as `plan.md`. The template loads `plan.md` beside it. Give the artifact the plan's title. To update the page, republish `plan.md` alone to the same artifact.
3. **Artifact from one document.** If the artifact tool takes only a single HTML document, build the single-file page (below) and publish that.

After publishing, add `artifact-url: <url>` to the plan's frontmatter so later sessions republish to the same page instead of creating a second one. If that URL is already present, publish to it.

Ask questions with the host's question tool (in Claude, AskUserQuestion) when it is available.

## ChatGPT

1. **Downloadable page.** Use the Python tool to run `scripts/build_plan_page.py plan.md -o plan.html` and offer `plan.html` as a download beside `plan.md`. It opens in any browser.
2. **Canvas preview.** Canvas renders HTML, but the page is about 135 KB, so only open it in canvas if the person asks and the whole file can be passed. Otherwise give the download.
3. **Page in Space.** On plans with ChatGPT Pages, the Markdown plan can be put on a Page for sharing and editing. A Page shows the Markdown, not the rendered page.
4. **No Python tool.** Deliver the Markdown plan and tell the person they can run `scripts/build_plan_page.py` to get the page.

Ask questions with ChatGPT's question tool when it is available; otherwise ask in one short message.

## Any other agent or a plain shell

- With Python 3: run `scripts/build_plan_page.py <plan>.md`, which writes `<plan>.html` beside the plan.
- Without Python: copy `../assets/plan-template.html` beside the plan, name the plan `plan.md`, and serve the folder over HTTP (browsers block `fetch` from `file://`), or deliver the Markdown alone.

## Checking the plan renders

The page shows an error naming the problem if the Markdown is not a valid spec. Before delivering, open the page if you can (a browser tool, a screenshot, or the artifact preview). If you can't, check the plan against `spec-format.md` yourself: the title line, the four required sections, and `Why:` and `Verify:` on every step.
