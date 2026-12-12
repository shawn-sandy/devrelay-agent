// Maintainer-only build: bundles the renderer into the skill's plan template.
// Agents using the skill never run this; they only copy the built template.
//
//   cd renderer && npm install && npm run build
//
// Output: plugins/devrelay/skills/implementation-plan/assets/plan-template.html
import { build } from 'esbuild';
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, resolve } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const out = resolve(here, '../plugins/devrelay/skills/implementation-plan/assets/plan-template.html');
const stub = resolve(here, 'shim-node.js');

const result = await build({
  entryPoints: [resolve(here, 'browser-entry.mjs')],
  bundle: true,
  format: 'iife',
  platform: 'browser',
  minify: true,
  write: false,
  legalComments: 'none',
  alias: {
    'node:path': resolve(here, 'shim-path.js'),
    'node:fs': stub,
    'node:child_process': stub,
    'node:url': stub,
  },
  define: { 'process.argv': '[]' },
});

// The bundle sits inside a <script> element, so no "</script" may appear in it.
const js = result.outputFiles[0].text.replace(/<\/script/gi, '<\\/script');

const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta data-plan-template charset="utf-8">
<meta data-plan-template name="viewport" content="width=device-width, initial-scale=1">
<title data-plan-template>Implementation plan</title>
<meta data-plan-template name="claude:search" content="An implementation plan page: objective, steps with why and verify notes, acceptance criteria, verification and progress. It builds itself in the browser from the plan's Markdown.">
<meta data-plan-template name="generator" content="devrelay implementation-plan template">
</head>
<body>
<p data-plan-template id="plan-loading" style="font:16px system-ui,sans-serif;margin:48px auto;max-width:720px;padding:0 16px">Loading plan…</p>
<!-- PLAN-SPEC: build_plan_page.py replaces the next line with the plan's Markdown as a JSON string. Leave it as-is to load plan.md instead. -->
<script type="application/json" id="plan-spec">null</script>
<script>${js}</script>
</body>
</html>
`;
writeFileSync(out, html);
console.log(`wrote ${out} (${html.length} bytes)`);
