// Maintainer-only parity test: the browser template must render exactly what the
// Node CLI renders, for every plan spec in a folder.
//
//   node parity.mjs <folder-of-plan-specs> [path-to-chrome]
//
// For each spec it renders the Node reference and a single-file template page,
// opens both in headless Chrome, and compares visible text, element structure
// and plan-* meta tags. Invalid specs must show the same error message.
import { chromium } from 'playwright-core';
import { readFileSync, readdirSync, writeFileSync, mkdtempSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join, resolve, basename, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { renderPlanHtml } from './src/build-plan-html.mjs';
import { parseSpecMarkdown } from './src/lib/plan-spec.mjs';

const here = dirname(fileURLToPath(import.meta.url));
const [folder, chrome = '/usr/bin/google-chrome'] = process.argv.slice(2);
if (!folder) { console.error('usage: node parity.mjs <folder> [chrome]'); process.exit(2); }
const builder = resolve(here, '../plugins/devrelay/skills/implementation-plan/scripts/build_plan_page.py');
const work = mkdtempSync(join(tmpdir(), 'plan-parity-'));

const browser = await chromium.launch({ executablePath: chrome, args: ['--no-sandbox'] });
const page = await browser.newPage();
const pageErrors = [];
page.on('pageerror', (e) => pageErrors.push(e.message));
const snapshot = () => page.evaluate(() => ({
  text: document.body.innerText.replace(/\s+/g, ' ').trim(),
  tags: [...document.querySelectorAll('*')].map((e) => e.tagName + '<' + (e.parentElement?.tagName || '')).join(','),
  metas: [...document.querySelectorAll('head meta[name^=plan-]')].map((m) => `${m.name}=${m.content}`).join('|'),
  error: document.getElementById('plan-error')?.textContent ?? null,
}));

let same = 0; let errorsMatched = 0; const failures = [];
for (const file of readdirSync(folder).filter((f) => f.endsWith('.md') && f !== 'README.md')) {
  const md = readFileSync(join(folder, file), 'utf8');
  let reference = null; let referenceError = null;
  try {
    const parsed = parseSpecMarkdown(md);
    const planPath = parsed.metadata.path || 'plan.html';
    reference = renderPlanHtml(parsed, { fileName: basename(planPath), planPath });
  } catch (err) { referenceError = err.message; }

  const specCopy = join(work, file);
  writeFileSync(specCopy, md);
  const pagePath = join(work, basename(file, '.md') + '.html');
  execFileSync('python3', [builder, specCopy, '-o', pagePath]);
  await page.goto('file://' + pagePath);
  await page.waitForFunction(() => !document.getElementById('plan-loading'), null, { timeout: 5000 }).catch(() => {});
  const fromTemplate = await snapshot();

  if (referenceError !== null) {
    if (fromTemplate.error === referenceError) errorsMatched++;
    else failures.push(`${file}: expected error "${referenceError}", got "${fromTemplate.error}"`);
    continue;
  }
  const refPath = join(work, basename(file, '.md') + '.ref.html');
  writeFileSync(refPath, reference);
  await page.goto('file://' + refPath);
  const fromNode = await snapshot();
  const diffs = ['text', 'tags', 'metas'].filter((k) => fromNode[k] !== fromTemplate[k]);
  if (diffs.length === 0) same++; else failures.push(`${file}: differs in ${diffs.join(', ')}`);
}
await browser.close();
console.log(JSON.stringify({ identical: same, invalidSpecsWithMatchingError: errorsMatched, failures, pageErrors: [...new Set(pageErrors)] }, null, 2));
process.exit(failures.length || pageErrors.length ? 1 : 0);
