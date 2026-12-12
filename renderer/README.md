# Plan renderer (maintainers only)

This folder builds `plugins/devrelay/skills/implementation-plan/assets/plan-template.html`, the self-rendering page the Implementation Plan skill delivers. Using the skill needs none of this: agents copy the built template and write Markdown.

- `src/` is the renderer from the Agentics plan-agent (`shawn-sandy/agentics-kit`, `kit/plugins/plan-agent/scripts`, commit `8b907428`), copied unchanged. Both projects are MIT-licensed by the same author.
- `browser-entry.mjs` loads the plan's Markdown (inline or from `plan.md`) and renders it in the browser with that code.
- `shim-path.js` and `shim-node.js` stand in for the few Node modules the renderer imports, so it bundles for the browser.
- `build.mjs` bundles everything into the template. `parity.mjs` checks that the template renders exactly what the Node CLI renders.

```sh
cd renderer
npm install
npm run build                              # rebuild the template
node parity.mjs <folder-of-plan-specs>     # compare against the Node renderer in headless Chrome
```

To pick up renderer changes from Agentics, copy the three files into `src/` again, record the new commit above, rebuild, and run the parity test before committing the template.
