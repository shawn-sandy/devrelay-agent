// @ts-check
// Source of the brief view. `python3 scripts/brief.py shell` splices this into the implementation-blueprint
// shell (its styles, layout and `blueprint-core` script) to make assets/brief.html. Do not edit brief.html.
// BriefCore must not touch the DOM: scripts/test_brief.py runs it on its own and compares it with scripts/brief.py.

/** @typedef {{done: boolean, text: string}} Check */
/** @typedef {{when: string|null, done: boolean, text: string}} Task */
/** @typedef {{meta: Record<string, string>, title: string, sections: Record<string, string>, lines: number, scopeItems: number, criteria: Check[], handoff: Task[]}} Brief */
/** @typedef {{level: 'error'|'warning', code: string, message: string}} Issue */

const BriefCore = (() => {
  // The size rule: a brief past any of these is flagged and a blueprint is offered. Keep in step with scripts/brief.py.
  const MAX_LINES = 200, MAX_SCOPE_ITEMS = 5, MAX_CRITERIA = 6;
  const MAX_WORDS = 600; // the length reminder: a new draft past this is trimmed, not turned into a blueprint
  const WORDS_FROM = '2026-12-29'; // drafts made before this date are never asked
  const FENCED_RE = /^[ \t]*(`{3,})(?!`)[^\n]*\n(?:[^\n]*\n)*?[ \t]*\1`*[ \t]*$/gm; // the same as in the blueprint's core script
  const ITEM_RE = /^(?:[-*+]|\d+[.)])\s+\S/;
  const STATUSES = ['draft', 'approved', 'in-progress', 'built', 'done'];
  const TITLE_RE = /^# (?:Implementation brief|Brief):\s*(.+?)\s*$/i;
  const LABEL_RE = /^\*\*(Goal and Scope|Goal|Scope|Constraints|Developer handoff|Acceptance criteria|Verification|Delivery|Approval):\*\*[ \t]*(.*)$/i;

  /** Top-level list items in a section: the shallowest indent wins, so nested points and fenced examples are not counted. @param {string} scope */
  function countItems(scope) {
    /** @type {number[]} */ const indents = [];
    /** @type {string|null} */ let fence = null;
    for (const line of scope.split('\n')) {
      const s = line.trim();
      if (fence === null && s.startsWith('```')) fence = s.slice(0, s.length - s.replace(/^`+/, '').length);
      else if (fence !== null && s.startsWith(fence) && s.replace(/`/g, '') === '') fence = null;
      else if (fence === null && ITEM_RE.test(line.trimStart())) indents.push(line.length - line.trimStart().length);
    }
    const top = Math.min(...indents);
    return indents.filter((n) => n === top).length;
  }

  /** @param {string} input @returns {Brief} */
  function parse(input) {
    // Front matter comes from the blueprint's parser; the body starts after its closing line.
    const meta = BlueprintCore.parse(input).meta;
    let lines = input.replace(/\r\n?/g, '\n').split('\n');
    if (lines[0].trim() === '---') {
      const end = lines.findIndex((l, i) => i > 0 && l.trim() === '---');
      if (end > 0) lines = lines.slice(end + 1);
    }
    let title = '';
    /** @type {Record<string, string[]>} */ const raw = Object.create(null);
    /** @type {string|null} */ let current = null;
    /** @type {string|null} */ let fence = null;
    for (const line of lines) {
      const s = line.trim();
      if (fence === null && s.startsWith('```')) fence = s.slice(0, s.length - s.replace(/^`+/, '').length);
      else if (fence !== null && s.startsWith(fence) && s.replace(/`/g, '') === '') fence = null;
      else if (fence === null) {
        const t = TITLE_RE.exec(line);
        if (t && !title && current === null) { title = t[1]; continue; }
        const m = LABEL_RE.exec(line);
        if (m) { current = m[1].toLowerCase(); (raw[current] = raw[current] || []).push(m[2]); continue; }
      }
      if (current !== null) raw[current].push(line);
    }
    /** @type {Record<string, string>} */ const sections = Object.create(null);
    for (const key of Object.keys(raw)) sections[key] = raw[key].join('\n').replace(/^\n+|\n+$/g, '');
    const criteria = BlueprintCore.parseChecks(raw['acceptance criteria'] || []);
    const scope = sections['scope'] !== undefined ? sections['scope'] : (sections['goal and scope'] || '');
    const total = input.replace(/\r\n?/g, '\n').replace(/\n+$/, '').split('\n').length;
    // The developer handoff does not count toward the size limit, so its lines are taken off.
    const handoffLines = raw['developer handoff'] ? raw['developer handoff'].join('\n').replace(/\n+$/, '').split('\n').length : 0;
    return { meta, title, sections, lines: total - handoffLines, scopeItems: countItems(scope), criteria,
      handoff: BlueprintCore.parseHandoff(sections['developer handoff'] || '') };
  }

  /** The words in a brief's sections, leaving out code blocks and the developer's own tasks. @param {Brief} brief */
  const countWords = (brief) => Object.keys(brief.sections).filter((name) => name !== 'developer handoff')
    .reduce((sum, name) => sum + (brief.sections[name].replace(FENCED_RE, '').match(/\S+/g) || []).length, 0);

  /** @param {Brief} brief */
  const statusOf = (brief) => (brief.meta.status === undefined ? 'draft' : brief.meta.status).toLowerCase();

  /** @param {Brief} brief @returns {Issue[]} */
  function check(brief) {
    /** @type {Issue[]} */ const issues = [];
    const status = statusOf(brief);
    if (!STATUSES.includes(status)) issues.push({ level: 'error', code: 'status', message: 'status must be one of ' + STATUSES.join(', ') });
    if (!brief.title) issues.push({ level: 'error', code: 'title', message: "missing the '# Implementation brief: <title>' line" });
    const both = (brief.sections['goal and scope'] || '').trim(); // SKILL.md lets a simple brief combine the two
    if (!both && !(brief.sections['goal'] || '').trim()) issues.push({ level: 'error', code: 'goal', message: "missing Goal (a '**Goal:**' paragraph)" });
    if (!both && !(brief.sections['scope'] || '').trim()) issues.push({ level: 'error', code: 'scope', message: "missing Scope (a '**Scope:**' list)" });
    if (!brief.criteria.length) issues.push({ level: 'error', code: 'criteria', message: "missing Acceptance criteria (a '**Acceptance criteria:**' list of '- [ ]' items)" });
    if (BlueprintCore.needsVerification(brief) && !(brief.sections['verification'] || '').trim()) {
      issues.push({ level: 'error', code: 'verification', message: "missing Verification (a '**Verification:**' walk of the finished result, start to finish)" });
    }
    BlueprintCore.checkHandoff(brief, (level, code, message) => { issues.push({ level, code, message }); });
    BlueprintCore.checkStatus(brief, status, (level, code, message) => { issues.push({ level, code, message }); });
    if (status === 'draft' && brief.criteria.some((c) => c.done)) issues.push({ level: 'warning', code: 'draft-ticked', message: 'status is draft but some criteria are ticked; set in-progress' });
    const over = [[brief.lines, 'lines', MAX_LINES], [brief.scopeItems, 'scope items', MAX_SCOPE_ITEMS], [BlueprintCore.buildChecks(brief.criteria).length, 'build checks', MAX_CRITERIA]]
      .filter(([n, , cap]) => n > cap).map(([n, what, cap]) => `${n} ${what} (limit ${cap})`);
    if (over.length) issues.push({ level: 'warning', code: 'oversized', message: `brief is too big for one screen: ${over.join(', ')}; offer an implementation blueprint instead` });
    const words = countWords(brief), made = brief.meta.created || '';
    if (status === 'draft' && /^[0-9]{4}-[0-9]{2}-[0-9]{2}$/.test(made) && made >= WORDS_FROM && words > MAX_WORDS) {
      issues.push({ level: 'warning', code: 'wordy', message: `${words} words, limit ${MAX_WORDS}; trim what a capable builder would get right anyway` });
    }
    return issues;
  }

  /** @param {Brief} brief */
  function progress(brief) {
    const checks = BlueprintCore.buildChecks(brief.criteria);
    const done = checks.filter((c) => c.done).length;
    const total = checks.length;
    return { status: statusOf(brief), criteria: { done, total },
      percent: total ? Math.floor((200 * done + total) / (2 * total)) : 0, complete: total > 0 && done === total,
      ...BlueprintCore.releaseProgress(brief.criteria), ...BlueprintCore.handoffProgress(brief.handoff) };
  }

  const { esc } = BlueprintCore;

  /** Bold and italics on text that is already escaped. @param {string} s */
  const emphasis = (s) => s
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/(^|[\s(])[*_](?!\s)(.+?)(?<!\s)[*_](?=[\s).,;:!?]|$)/g, '$1<em>$2</em>');

  /**
   * Inline markdown: code, bold, italics and http(s) links. Everything else is escaped.
   * Code and link destinations are set aside first, so emphasis never rewrites a URL.
   * @param {string} text
   */
  function inline(text) {
    /** @type {string[]} */ const codes = [];
    /** @type {string[][]} */ const links = [];
    let s = text.replace(/[\u0000\u0001]/g, '').replace(/`([^`]+)`/g, (_, c) => { codes.push(c); return '\u0000' + (codes.length - 1) + '\u0000'; });
    s = s.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => { links.push([label, url]); return '\u0001' + (links.length - 1) + '\u0001'; });
    s = emphasis(esc(s)).replace(/\u0001(\d+)\u0001/g, (_, i) => {
      const [label, url] = links[Number(i)];
      return `<a href="${esc(url)}" rel="noopener noreferrer">${emphasis(esc(label))}</a>`;
    });
    return s.replace(/\u0000(\d+)\u0000/g, (_, i) => '<code>' + esc(codes[Number(i)]) + '</code>');
  }

  /** @param {string} text */
  const oneLine = (text) => text.replace(/\s+/g, ' ').trim();

  /**
   * The paste-ready prompt that hands this brief to a coding agent, assembled from the brief alone.
   * Null when there is nothing to build (errors, status built or done). Without a path it points at the brief's own text,
   * which `withBrief` adds when the prompt is copied.
   * @param {Brief} brief @param {string} path the brief's path from the repository root, or '' when unknown
   * @param {string} repo the repository's name (owner/name), or '' when unknown
   * @param {string} branch the branch that holds the brief, when the default branch does not have it, or ''
   * @returns {string|null}
   */
  function buildPrompt(brief, path, repo = '', branch = '') {
    if (['built', 'done'].includes(statusOf(brief)) || check(brief).some((i) => i.level === 'error')) return null;
    const draft = statusOf(brief) === 'draft';
    const lines = [`Build the implementation brief at ${path ? `\`${path}\`` : 'the end of this prompt'}: "${brief.title}".`];
    if (repo) lines.push(`Repository: ${repo}.`);
    lines.push(...BlueprintCore.branchPrompt('brief', path, branch));
    const goal = oneLine(brief.sections['goal'] || brief.sections['goal and scope'] || '');
    if (goal.split(' ').length <= 60) lines.push(`Goal: ${goal}`);
    lines.push('Read it all first; it is the working contract.');
    if (draft) lines.push('It is still a draft: summarize it and get my approval before changing any code.');
    lines.push(...BlueprintCore.savePrompt(path, draft));
    lines.push('Implement within scope and test against the acceptance criteria. Set `status: in-progress` when you start, and tick a criterion (`- [x]`) in the markdown only after it passes.');
    lines.push(BlueprintCore.CHECKS_PROMPT);
    if ((brief.sections['verification'] || '').trim()) lines.push('Then do the walk under Verification once, and add a `Ran:` line there saying what you ran and what you saw.');
    lines.push(...BlueprintCore.pagePrompt(brief.meta.artifact, "the implementation-brief skill's references/delivery.md"));
    lines.push(...BlueprintCore.handoffPrompt(brief.handoff));
    lines.push('Stop before committing, pushing or merging, and report what passed and what did not.');
    return lines.join('\n');
  }

  /** The prompt with the brief's whole markdown after it, for a brief with no file to point at. @param {string} prompt @param {string} text */
  const withBrief = (prompt, text) => BlueprintCore.withText('brief', prompt, text);

  return { parse, check, progress, buildPrompt, withBrief, esc, inline };
})();
// @ts-ignore -- CommonJS export so the parity test can load this script in Node.
if (typeof module !== 'undefined') module.exports = BriefCore;

if (typeof document !== 'undefined') (() => {
  const SHOWN = ['goal and scope', 'goal', 'scope', 'constraints', 'acceptance criteria', 'verification', 'developer handoff', 'delivery', 'approval'];
  /** @type {Record<string, string>} */
  const LABELS = { 'goal and scope': 'Goal and scope', goal: 'Goal', scope: 'Scope', constraints: 'Constraints', 'developer handoff': 'Yours', 'acceptance criteria': 'Build checks', verification: 'Verification', delivery: 'Delivery', approval: 'Approval' };
  const { esc, inline } = BriefCore;
  const { codeBlock, copyOn, liftSection, checklist, looseBlocks, buildPromptSection } = CopyView;
  /** @param {string} id */
  const byId = (id) => /** @type {HTMLElement} */ (document.getElementById(id));

  // Dark mode toggle: an explicit choice sets data-theme on <html>, which the CSS already honours; otherwise the system setting wins.
  const root = document.documentElement;
  const darkQuery = matchMedia('(prefers-color-scheme: dark)');
  const isDark = () => root.dataset.theme ? root.dataset.theme === 'dark' : darkQuery.matches;
  const themeButton = byId('theme');
  const syncTheme = () => themeButton.setAttribute('aria-pressed', String(isDark()));
  themeButton.addEventListener('click', () => {
    root.dataset.theme = isDark() ? 'light' : 'dark';
    try { localStorage.setItem('devrelay-theme', root.dataset.theme); } catch {}
    syncTheme();
  });
  darkQuery.addEventListener('change', syncTheme);
  syncTheme();
  /** Paragraphs, bullet or numbered lists and code blocks. @param {string} text @param {string} where its section's name */
  function blocks(text, where) {
    const lines = text.split('\n');
    let html = '';
    /** @type {string[]} */ let para = [];
    /** @type {{tag: string, items: string[]}|null} */ let list = null;
    const flush = () => {
      if (para.length) { html += '<p>' + inline(para.join(' ')) + '</p>'; para = []; }
      if (list) { html += `<${list.tag}>` + list.items.map((i) => '<li>' + i + '</li>').join('') + `</${list.tag}>`; list = null; }
    };
    for (let i = 0; i < lines.length; i++) {
      const s = lines[i].trim();
      if (s.startsWith('```')) {
        flush();
        const opener = lines[i];
        const fence = s.slice(0, s.length - s.replace(/^`+/, '').length);
        /** @type {string[]} */ const body = [];
        for (i++; i < lines.length && !(lines[i].trim().startsWith(fence) && lines[i].trim().replace(/`/g, '') === ''); i++) body.push(lines[i]);
        html += codeBlock(BlueprintCore.blockText(body, opener), where);
        continue;
      }
      if (!s) { flush(); continue; }
      const b = /^[-*]\s+(.*)$/.exec(s);
      const n = /^\d+\.\s+(.*)$/.exec(s);
      if ((b || n) && !lines[i].startsWith('  ')) {
        if (para.length) { html += '<p>' + inline(para.join(' ')) + '</p>'; para = []; }
        const tag = b ? 'ul' : 'ol';
        if (!list || list.tag !== tag) { if (list) flush(); list = { tag, items: [] }; }
        list.items.push(inline(b ? b[1] : /** @type {RegExpExecArray} */ (n)[1]));
      } else if (list && lines[i].startsWith('  ')) list.items[list.items.length - 1] += ' ' + inline(s);
      else { if (list) flush(); para.push(s); }
    }
    flush();
    return html;
  }

  /** @param {string} text */
  function show(text) {
    const brief = BriefCore.parse(text);
    const issues = BriefCore.check(brief);
    const prog = BriefCore.progress(brief);
    document.title = (brief.title || 'Implementation brief') + ' · brief';
    byId('open-panel').hidden = true;
    byId('top').hidden = false;
    byId('title').textContent = brief.title || 'Untitled brief';
    const chips = [`<li class="chip status-${esc(prog.status)}">Status: ${esc(prog.status)}</li>`];
    const repoMeta = document.querySelector('meta[name="blueprint-repo"]');
    const found = repoMeta ? repoMeta.getAttribute('content') || '' : '';
    const repo = brief.meta.repo || (found === '__BLUEPRINT' + '_REPO__' ? '' : found);
    if (repo) chips.push(`<li class="chip">Repo: ${esc(repo)}</li>`);
    if (brief.meta.created) chips.push(`<li class="chip">Created: ${esc(brief.meta.created)}</li>`);
    if (brief.meta.updated) chips.push(`<li class="chip">Updated: ${esc(brief.meta.updated)}</li>`);
    const issue = BlueprintCore.issueLink(brief.meta.issue);
    if (issue) chips.push(`<li class="chip"><a href="${esc(issue.url)}" rel="noopener noreferrer">${esc(issue.label)}</a></li>`);
    chips.push(...BlueprintCore.dueChips(brief.meta.due, prog.status, BlueprintCore.localDate(new Date())));
    const priority = BlueprintCore.priorityName(brief.meta.priority);
    if (priority) chips.push(`<li class="chip">Priority: ${esc(priority)}</li>`);
    const difficulty = BlueprintCore.priorityName(brief.meta.difficulty);
    if (difficulty) chips.push(`<li class="chip">Difficulty: ${esc(difficulty)}</li>`);
    byId('chips').innerHTML = chips.join('');
    const bar = byId('bar');
    bar.setAttribute('aria-valuenow', String(prog.percent));
    bar.classList.toggle('complete', prog.complete);
    /** @type {HTMLElement} */ (bar.firstElementChild).style.width = prog.percent + '%';
    byId('progress-label').textContent = BlueprintCore.progressLabel(prog);

    let html = '';
    if (issues.length) {
      const errors = issues.filter((i) => i.level === 'error').length;
      html += `<section class="card issues${errors ? ' has-errors' : ''}" aria-labelledby="issues-title"><h2 id="issues-title" style="border:0;margin-top:0">` +
        `${errors ? errors + ' problem' + (errors > 1 ? 's' : '') + ' to fix in the brief' : 'Notes on this brief'}</h2><ul>` +
        issues.map((i) => `<li class="${i.level}">${esc(i.message)}</li>`).join('') + '</ul></section>';
    }
    CopyView.reset();
    for (const key of SHOWN) {
      if (!Object.hasOwn(brief.sections, key) || !brief.sections[key].trim()) continue;
      const lifted = liftSection(brief.sections[key], LABELS[key], key === 'acceptance criteria');
      const criteria = key === 'acceptance criteria' ? BlueprintCore.parseChecks(lifted.text.split('\n')) : [];
      const tasks = key === 'developer handoff' ? BlueprintCore.parseHandoff(lifted.text) : [];
      const body = key === 'acceptance criteria'
        ? looseBlocks(lifted, criteria) + checklist(BlueprintCore.buildChecks(criteria), inline, lifted)
        : tasks.length
          ? looseBlocks(lifted, tasks) +
            BlueprintCore.handoffGroups(tasks).map((g) => (g.name ? `<h3>${esc(g.name)}</h3>` : '') + checklist(g.tasks, inline, lifted)).join('')
          : blocks(brief.sections[key], LABELS[key]);
      html += `<section aria-labelledby="section-${key.replace(/ /g, '-')}"><h2 id="section-${key.replace(/ /g, '-')}">${LABELS[key]}</h2>${body}</section>`;
      const later = key === 'acceptance criteria' ? BlueprintCore.releaseChecks(criteria) : [];
      if (later.length) html += `<section aria-labelledby="section-after-release"><h2 id="section-after-release">After release</h2>${checklist(later, inline, { ...lifted, where: 'After release' })}</section>`;
    }
    const meta = document.querySelector('meta[name="blueprint-path"]');
    const path = meta ? meta.getAttribute('content') || '' : '';
    const known = path === '__BLUEPRINT' + '_PATH__' ? '' : path;
    const promptRepo = brief.meta.repo || (found === '__BLUEPRINT' + '_REPO__' ? '' : found);
    const prompt = BriefCore.buildPrompt(brief, known, promptRepo, CopyView.branch());
    html += buildPromptSection('brief', 'brief', prompt, prog.status, known !== '');
    // Framed viewers (such as artifact pages) refuse downloads, so offer Copy only there.
    const framed = window.self !== window.top;
    html += '<div class="tools"><button type="button" id="copy">Copy markdown</button>' +
      (framed ? '' : '<button type="button" id="download">Download .md</button>') + '</div>' +
      (known ? `<p class="hint">This page is a view of <code>${esc(known)}</code> in the repository. Edit that file, not this page.</p>`
        : '<p class="hint">This page is a view of the markdown brief. Edit the <code>.md</code> file, not this page.</p>');
    byId('content').innerHTML = html;
    copyOn('copy', text);
    if (prompt !== null) copyOn('copy-prompt', known ? prompt : BriefCore.withBrief(prompt, text));
    CopyView.wire();
    if (!framed) byId('download').addEventListener('click', () => {
      const a = document.createElement('a');
      a.href = URL.createObjectURL(new Blob([text], { type: 'text/markdown' }));
      a.download = (brief.title || 'brief').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '') + '.md';
      a.click();
      URL.revokeObjectURL(a.href);
    });
  }

  function openPanel() {
    byId('open-panel').hidden = false;
    const file = /** @type {HTMLInputElement} */ (byId('file'));
    /** @param {File|undefined} f */
    const read = (f) => { if (f) f.text().then(show); };
    file.addEventListener('change', () => read(file.files ? file.files[0] : undefined));
    const drop = byId('drop');
    drop.addEventListener('dragover', (e) => { e.preventDefault(); drop.classList.add('over'); });
    drop.addEventListener('dragleave', () => drop.classList.remove('over'));
    drop.addEventListener('drop', (e) => { e.preventDefault(); drop.classList.remove('over'); read(e.dataTransfer ? e.dataTransfer.files[0] : undefined); });
    byId('show').addEventListener('click', () => {
      const text = /** @type {HTMLTextAreaElement} */ (byId('paste')).value;
      if (text.trim()) show(text);
    });
  }

  const embedded = byId('blueprint-spec').textContent || '';
  // Undo the embedding's one added backslash after "<" before "/script" or "!--".
  const unescaped = embedded.replace(/<\\(\\*)(\/script|!--)/gi, '<$1$2');
  if (unescaped.trim() && unescaped.trim() !== '__BLUEPRINT' + '_SPEC__') show(unescaped.replace(/^\n/, ''));
  else openPanel();
})();
