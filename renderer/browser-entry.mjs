// Browser entry for the plan renderer. Bundled into
// plugins/devrelay/skills/implementation-plan/assets/plan-template.html by build.mjs.
//
// On load it finds the plan's Markdown, renders it with the same code the
// Agentics Node CLI uses, and replaces the whole document with the result.
// The Markdown comes from, in order:
//   1. an inline <script type="application/json" id="plan-spec"> holding a JSON string
//      (single-file pages built by build_plan_page.py), or
//   2. a sibling file named plan.md (pages published as several files, such as
//      a Claude artifact).
import { renderPlanHtml } from './src/build-plan-html.mjs';
import { parseSpecMarkdown, ParseError } from './src/lib/plan-spec.mjs';

function basenameOf(p) {
  return String(p).replace(/\\/g, '/').split('/').filter(Boolean).pop() || 'plan.html';
}

/** Render a plan spec to a full HTML document string. Throws ParseError on an invalid spec. */
export function renderPlan(markdown) {
  const parsed = parseSpecMarkdown(markdown);
  const planPath = parsed.metadata.path || 'plan.html';
  return renderPlanHtml(parsed, { fileName: basenameOf(planPath), planPath });
}

function showError(message) {
  document.title = 'Plan could not be rendered';
  document.body.innerHTML =
    '<main style="font:16px/1.5 system-ui,sans-serif;max-width:720px;margin:48px auto;padding:0 16px">' +
    '<h1>Plan could not be rendered</h1><p>The plan\'s Markdown is not a valid plan spec:</p>' +
    '<pre id="plan-error" style="white-space:pre-wrap"></pre></main>';
  document.getElementById('plan-error').textContent = message;
}

async function loadMarkdown() {
  const inline = document.getElementById('plan-spec');
  if (inline) {
    const value = JSON.parse(inline.textContent || 'null');
    if (typeof value === 'string') return value;
  }
  const response = await fetch('plan.md', { cache: 'no-store' });
  if (!response.ok) throw new Error(`No inline plan and plan.md could not be loaded (HTTP ${response.status}).`);
  return response.text();
}

async function main() {
  let markdown;
  try {
    markdown = await loadMarkdown();
  } catch (err) {
    showError(err instanceof Error ? err.message : String(err));
    return;
  }
  let html;
  try {
    html = renderPlan(markdown);
  } catch (err) {
    showError(err instanceof ParseError || err instanceof Error ? err.message : String(err));
    return;
  }
  mount(html);
}

// Swap the rendered page into this document without resetting it. document.open()
// would also discard listeners a host installed (an artifact viewer's runtime, for
// one), so the template's own nodes are replaced and the rendered ones moved in.
// Scripts are recreated so the browser runs them, in document order.
function mount(html) {
  const next = new DOMParser().parseFromString(html, 'text/html');
  const runIn = (node) => {
    if (node.nodeName !== 'SCRIPT') {
      for (const script of node.querySelectorAll?.('script') ?? []) runIn(script);
      return node;
    }
    const fresh = document.createElement('script');
    for (const { name, value } of node.attributes) fresh.setAttribute(name, value);
    fresh.textContent = node.textContent;
    node.replaceWith?.(fresh);
    return fresh;
  };
  for (const { name, value } of next.documentElement.attributes) {
    if (name !== 'data-theme') document.documentElement.setAttribute(name, value);
  }
  for (const node of document.querySelectorAll('[data-plan-template]')) node.remove();
  for (const node of [...next.head.childNodes]) {
    document.head.appendChild(document.adoptNode(node));
    if (node.nodeName === 'SCRIPT') runIn(node);
  }
  for (const { name, value } of next.body.attributes) document.body.setAttribute(name, value);
  document.body.replaceChildren();
  for (const node of [...next.body.childNodes]) {
    const adopted = document.adoptNode(node);
    // Scripts inside the node must be live before it is inserted so they run in order.
    if (adopted.nodeName === 'SCRIPT') document.body.appendChild(runIn(adopted));
    else {
      const inner = adopted.querySelectorAll ? [...adopted.querySelectorAll('script')] : [];
      if (inner.length === 0) { document.body.appendChild(adopted); continue; }
      document.body.appendChild(adopted);
      for (const script of inner) runIn(script);
    }
  }
}

if (typeof window !== 'undefined') {
  window.PlanRenderer = { renderPlan };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => { void main(); });
  else void main();
}
