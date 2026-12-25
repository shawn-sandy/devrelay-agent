// @ts-check
// Source of the setup form's script. scripts/setup.py puts it into setup.html. The format is references/data.md.
// SetupCore must not touch the DOM: DevRelay's tests run it in Node and compare it with setup.py.
// Every value from the database is data: it is checked here and shown with textContent only.

/** @typedef {'text'|'long-text'|'number'|'toggle'|'choice'|'choices'|'list'|'env-name'|'color'} Kind */
/** @typedef {string|number|boolean|string[]|null} Value */
/** @typedef {{key: string, label: string, type: Kind, help: string, group: string, required: boolean, options: string[],
 *   min: number|null, max: number|null, showWhen: {key: string, is: Value}|null}} Field */
/** @typedef {Record<string, Value>} Values */
/** @typedef {{openId: string, title: string, description: string, where: string, files: string[], fields: Field[],
 *   values: Values, notes: string[], written: string, id: string, spokenName: string}} Form */

const SetupCore = (() => {
  /** @type {readonly string[]} */
  const KINDS = ['text', 'long-text', 'number', 'toggle', 'choice', 'choices', 'list', 'env-name', 'color'];
  const CONTROL = /[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]/;
  const SECRET = /\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{16,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{16}|AIza[\w-]{30,})|-----BEGIN [A-Z ]*PRIVATE KEY-----/;

  /** @param {unknown} v @returns {v is Record<string, unknown>} */
  const isObject = (v) => typeof v === 'object' && v !== null && !Array.isArray(v);
  /** @param {unknown} v @returns {string} */
  const text = (v) => (typeof v === 'string' ? v : '');
  /** @param {unknown} v @returns {string[]} */
  const texts = (v) => (Array.isArray(v) ? v.filter((/** @type {unknown} */ x) => typeof x === 'string') : []);
  /** @param {unknown} v @returns {number|null} */
  const number = (v) => (typeof v === 'number' && Number.isFinite(v) ? v : null);
  /** @param {unknown} v @returns {v is Kind} */
  const isKind = (v) => typeof v === 'string' && KINDS.includes(v);

  /** @param {Kind} type @returns {Value} */
  const blank = (type) => (type === 'toggle' ? false : type === 'number' ? null : type === 'choices' || type === 'list' ? [] : '');

  /** The value in the shape its field needs, or blank. @param {Kind} type @param {unknown} v @returns {Value} */
  function shaped(type, v) {
    if (type === 'toggle') return typeof v === 'boolean' ? v : false;
    if (type === 'number') return number(v);
    if (type === 'choices' || type === 'list') return texts(v);
    return text(v);
  }

  /** Reads form/current. Null when it is not one. @param {unknown} doc @returns {Form|null} */
  function read(doc) {
    if (!isObject(doc) || !isObject(doc.setup) || !Array.isArray(doc.setup.fields) || !text(doc.openId)) return null;
    const saved = isObject(doc.values) ? doc.values : {};
    /** @type {Field[]} */
    const fields = [];
    for (const raw of doc.setup.fields) {
      if (!isObject(raw) || !text(raw.key) || !isKind(raw.type)) return null;
      const when = isObject(raw.showWhen) && text(raw.showWhen.key) ? raw.showWhen : null;
      const is = when ? when.is : null;
      fields.push({
        key: text(raw.key), label: text(raw.label) || text(raw.key), type: raw.type, help: text(raw.help), group: text(raw.group),
        required: raw.required === true, options: texts(raw.options), min: number(raw.min), max: number(raw.max),
        showWhen: when ? { key: text(when.key), is: typeof is === 'string' || typeof is === 'number' || typeof is === 'boolean' ? is : null } : null,
      });
    }
    if (!fields.length) return null;
    return {
      openId: text(doc.openId), title: text(doc.setup.title) || 'Setup', description: text(doc.setup.description),
      where: doc.scope === 'project' ? `the project "${text(doc.projectName)}"` : 'your personal settings', files: texts(doc.files),
      fields, values: Object.fromEntries(fields.map((f) => [f.key, shaped(f.type, saved[f.key])])), notes: texts(doc.notes), written: text(doc.written),
      id: text(doc.setup.id), spokenName: /^[A-Za-z0-9][A-Za-z0-9 -]{0,38}[A-Za-z0-9]$/.test(text(doc.setup.spokenName)) ? text(doc.setup.spokenName) : 'setup',
    };
  }

  /** @param {Value} v */
  const isEmpty = (v) => v === null || (Array.isArray(v) ? v.length === 0 : typeof v === 'string' && v.trim() === '');

  /** Why a value does not fit, or ''. Follows value_problem in setup.py. @param {Field} field @param {Value} value @returns {string} */
  function problem(field, value) {
    const { type, min, max } = field;
    if (type === 'toggle') return typeof value === 'boolean' ? '' : 'Choose on or off.';
    if (type === 'number' && typeof value === 'string' && value.trim()) return 'Enter a number.'; // what was typed is kept
    if (isEmpty(value)) return field.required ? 'This is required.' : '';
    if (type === 'number') {
      if (typeof value !== 'number') return 'Enter a number.';
      if ((min === null || value >= min) && (max === null || value <= max)) return '';
      if (min !== null && max !== null) return `Enter a number from ${min} to ${max}.`;
      return min !== null ? `Enter a number of at least ${min}.` : `Enter a number of at most ${max}.`;
    }
    const many = type === 'choices' || type === 'list';
    if (many !== Array.isArray(value)) return many ? 'Enter a list of values.' : 'Enter text.';
    const all = Array.isArray(value) ? value : [value];
    /** @type {string[]} */
    const list = [];
    for (const v of all) {
      if (typeof v !== 'string') return 'Enter text.';
      list.push(v);
    }
    if (many && list.some((v) => !v.trim())) return 'Enter a list of values.';
    if (list.length > 500) return 'This list is too long.';
    if (list.some((v) => [...v].length > 10000)) return 'This is too long.';
    if (list.some((v) => CONTROL.test(v))) return 'This has characters that cannot be saved.';
    if (list.some((v) => SECRET.test(v))) return 'This looks like a secret key. Never put one here.';
    if ((type === 'choice' || type === 'choices') && list.some((v) => !field.options.includes(v))) return 'Choose from the list.';
    if (type === 'env-name' && !/^[A-Z_][A-Z0-9_]*$/.test(list[0] ?? '')) return 'Enter the name of an environment variable, such as MAIL_API_KEY.';
    if (type === 'color' && !/^#[0-9a-fA-F]{6}$/.test(list[0] ?? '')) return 'Enter a color as # and six digits, such as #0b4f8a.';
    if (type !== 'long-text' && list.some((v) => v.includes('\n'))) return 'Use one line.';
    return '';
  }

  /** The keys of the fields that apply for these values. @param {Field[]} fields @param {Values} values @returns {Set<string>} */
  function visible(fields, values) {
    /** @type {Set<string>} */
    const shown = new Set();
    for (const { key, showWhen } of fields) if (!showWhen || (shown.has(showWhen.key) && values[showWhen.key] === showWhen.is)) shown.add(key);
    return shown;
  }

  /** [key, problem] for each shown field that is wrong. @param {Field[]} fields @param {Values} values @returns {[string, string][]} */
  function problems(fields, values) {
    const shown = visible(fields, values);
    return fields.filter((f) => shown.has(f.key)).map((f) => /** @type {[string, string]} */ ([f.key, problem(f, values[f.key] ?? null)])).filter(([, why]) => why);
  }

  /** What a typed text means for its field. @param {Kind} type @param {string} typed @returns {Value} */
  function parse(type, typed) {
    const clean = typed.replace(/\r\n?/g, '\n');
    if (type === 'list') return clean.split('\n').map((line) => line.trim()).filter(Boolean);
    if (type === 'number') {
      const t = clean.trim();
      return t === '' ? null : /^[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?$/i.test(t) && Number.isFinite(Number(t)) ? Number(t) : typed;
    }
    return type === 'long-text' ? clean : clean.trim();
  }

  /** What to send for answers/current. A number still typed as text never gets here: it is a problem. @param {Form} form @param {Values} values @param {string} savedAt */
  const answers = (form, values, savedAt) => {
    const shown = visible(form.fields, values);
    return { openId: form.openId, savedAt, values: Object.fromEntries(form.fields.map((f) => [f.key, shown.has(f.key) ? (values[f.key] ?? null) : shaped(f.type, values[f.key])])) };
  };

  /** What the button hands to Claude. It holds no settings: Claude reads those from the database. @param {Form} form @param {string} savedAt */
  const request = (form, savedAt) => ({ label: `Save my ${form.spokenName}`.slice(0, 120), action: 'save-setup', setup: form.id, openId: form.openId, savedAt });

  /** Whether the button may promise the folder. Only a conversation open beside the page can take the request and ask for the yes. @param {unknown} answer */
  const reachable = (answer) => answer === 'available';
  /** @param {boolean} near @param {boolean} busy */
  const button = (near, busy) => (busy ? 'Saving' : near ? 'Save to my folder' : 'Save');
  /** @param {string} [spokenName] */
  const typed = (spokenName = 'setup') => `Saved here. Now tell Claude "save my ${spokenName}" to write the file.`;

  return { read, blank, shaped, problem, problems, visible, parse, answers, request, reachable, button, typed, isObject };
})();

if (typeof document !== 'undefined') (() => {
  /** @param {string} id @returns {HTMLElement} */
  const $ = (id) => {
    const found = document.getElementById(id);
    if (!found) throw new Error(`#${id} is missing`);
    return found;
  };
  /** @param {keyof HTMLElementTagNameMap} tag @param {{id?: string, className?: string, text?: string}} [props] @param {Node[]} [children] */
  const el = (tag, props = {}, children = []) => {
    const node = document.createElement(tag);
    if (props.id) node.id = props.id;
    if (props.className) node.className = props.className;
    if (props.text !== undefined) node.textContent = props.text;
    node.append(...children);
    return node;
  };
  /** The page host's own object. Its types are not published, so it is treated as unknown shapes at the edges. @type {any} */
  const host = /** @type {any} */ (globalThis).claude;
  const save = /** @type {HTMLButtonElement} */ ($('save'));
  const box = $('fields');

  /** @type {Form|null} */
  let form = null;
  /** @type {Values} */
  let values = {};
  /** A newer form that arrived while this one had unsaved changes. @type {Form|null} */
  let newer = null;
  /** Answers kept from before a reload. @type {{openId: string, values: Record<string, unknown>}|null} */
  let kept = null;
  let dirty = false;
  let busy = false;
  let tried = false;
  /** @type {any} */
  let db = null;
  /** The way to the Claude conversation open beside this page. @type {any} */
  let room = null;
  /** True only while that conversation can take what the button sends. */
  let near = false;
  /** Counts the questions, so a slow old answer never replaces a newer one. */
  let asked = 0;

  /** @param {string} message @param {'note'|'ok'|'err'} [tone] */
  const say = (message, tone = 'note') => {
    $('state').className = tone;
    if ($('state').textContent !== message) $('state').textContent = message;
  };
  /** @param {any} e */
  const why = (e) => String(e?.message ?? e ?? 'unknown problem').slice(0, 200);
  const saved = () => SetupCore.typed(form?.spokenName);

  /** Asks again whether Claude can be reached: it changes when the conversation beside the page opens or closes. */
  async function reach() {
    const turn = ++asked;
    let now = false;
    try { now = room ? SetupCore.reachable(await room.canSendToClaudeSession()) : false; } catch { /* An older host: the page says what to type. */ }
    if (turn !== asked || now === near) return;
    near = now;
    refresh();
  }

  /** Shows and hides fields, and puts each problem beside its field. Problems wait for the first Save. */
  function refresh() {
    if (!form) return;
    const shown = SetupCore.visible(form.fields, values);
    const wrong = new Map(tried ? SetupCore.problems(form.fields, values) : []);
    for (const { key } of form.fields) {
      $(`field-${key}`).hidden = !shown.has(key);
      const message = wrong.get(key) ?? '';
      const error = $(`error-${key}`);
      error.hidden = !message;
      if (error.textContent !== message) error.textContent = message;
      const input = $(`input-${key}`);
      if (message) input.setAttribute('aria-invalid', 'true');
      else input.removeAttribute('aria-invalid');
    }
    for (const group of box.querySelectorAll('section')) group.hidden = !group.querySelector('.field:not([hidden])');
    save.setAttribute('aria-disabled', String(busy));
    save.textContent = SetupCore.button(near, busy);
  }

  /** @param {string} key @param {Value} value */
  function change(key, value) {
    values[key] = value;
    dirty = true;
    if (!newer) say('You have changes that are not saved.');
    refresh();
  }

  /** @param {Field} f @returns {HTMLElement} */
  function control(f) {
    const id = `input-${f.key}`;
    const value = values[f.key] ?? null;
    const about = [f.help || f.type === 'env-name' || f.type === 'list' ? `help-${f.key}` : '', `error-${f.key}`].filter(Boolean).join(' ');
    const help = f.help || (f.type === 'env-name' ? 'The name of an environment variable. Never put the secret itself here.' : f.type === 'list' ? 'One per line.' : '');
    const notes = [...(help ? [el('p', { id: `help-${f.key}`, className: 'note', text: help })] : []), el('p', { id: `error-${f.key}`, className: 'err' })];
    const name = f.required ? `${f.label} (required)` : f.label;

    if (f.type === 'choices') {
      const set = el('fieldset', { id: `field-${f.key}`, className: 'field' }, [el('legend', { text: name })]);
      const group = el('div', { id, className: 'picks' });
      group.tabIndex = -1;
      group.setAttribute('role', 'group');
      group.setAttribute('aria-label', name);
      group.setAttribute('aria-describedby', about);
      f.options.forEach((option) => {
        const tick = document.createElement('input');
        tick.type = 'checkbox';
        tick.checked = Array.isArray(value) && value.includes(option);
        tick.addEventListener('change', () => {
          const now = values[f.key];
          const chosen = new Set(Array.isArray(now) ? now : []);
          if (tick.checked) chosen.add(option);
          else chosen.delete(option);
          change(f.key, f.options.filter((o) => chosen.has(o)));
        });
        group.append(el('label', { className: 'tick' }, [tick, el('span', { text: option })]));
      });
      set.append(group, ...notes);
      return set;
    }
    if (f.type === 'toggle') {
      const tick = document.createElement('input');
      tick.type = 'checkbox';
      tick.id = id;
      tick.checked = value === true;
      tick.setAttribute('aria-describedby', about);
      tick.addEventListener('change', () => change(f.key, tick.checked));
      return el('div', { id: `field-${f.key}`, className: 'field' }, [el('label', { className: 'tick' }, [tick, el('span', { text: f.label })]), ...notes]);
    }
    const label = document.createElement('label');
    label.htmlFor = id;
    label.textContent = name;
    /** @type {HTMLSelectElement|HTMLTextAreaElement|HTMLInputElement} */
    let input;
    if (f.type === 'choice') {
      const select = document.createElement('select');
      select.append(new Option(f.required ? 'Choose one' : 'Not set', ''), ...f.options.map((o) => new Option(o, o)));
      input = select;
    } else if (f.type === 'long-text' || f.type === 'list') {
      const area = document.createElement('textarea');
      area.rows = f.type === 'list' ? 4 : 6;
      input = area;
    } else {
      const line = document.createElement('input');
      line.type = 'text';
      line.autocomplete = 'off';
      if (f.type === 'number') line.inputMode = f.min !== null && f.min >= 0 ? 'decimal' : 'text';
      if (f.type === 'env-name') line.autocapitalize = 'characters';
      input = line;
    }
    if (f.type !== 'long-text') input.spellcheck = false;
    input.id = id;
    input.value = Array.isArray(value) ? value.join('\n') : value === null ? '' : String(value);
    if (f.required) input.setAttribute('aria-required', 'true');
    input.setAttribute('aria-describedby', about);
    input.addEventListener(f.type === 'choice' ? 'change' : 'input', () => change(f.key, SetupCore.parse(f.type, input.value)));
    if (f.type !== 'color') return el('div', { id: `field-${f.key}`, className: 'field' }, [label, input, ...notes]);
    // The text box holds the value, because a color picker cannot be empty.
    const picker = document.createElement('input');
    picker.type = 'color';
    picker.setAttribute('aria-describedby', about);
    const match = () => {
      const set = /^#[0-9a-fA-F]{6}$/.test(input.value.trim());
      if (set) picker.value = input.value.trim();
      // Unset, the picker itself would show and announce black.
      picker.classList.toggle('unset', !set);
      picker.setAttribute('aria-label', `Pick: ${name}, ${set ? picker.value : 'not set'}`);
    };
    match();
    input.addEventListener('input', match);
    picker.addEventListener('input', () => { input.value = picker.value; match(); change(f.key, picker.value); });
    return el('div', { id: `field-${f.key}`, className: 'field' }, [label, el('div', { className: 'color' }, [input, picker]), ...notes]);
  }

  /** Draws a form from the start. Only for a new openId, so nothing a person is typing is replaced. @param {Form} next @param {Values} [draft] */
  function draw(next, draft) {
    form = next;
    newer = null;
    dirty = Boolean(draft);
    tried = false;
    values = { ...next.values, ...draft };
    const back = kept?.openId === next.openId ? kept.values : null;
    if (back && !draft) for (const f of next.fields) if (f.key in back) values[f.key] = SetupCore.shaped(f.type, back[f.key]);
    document.title = next.title;
    $('title').textContent = next.title;
    $('description').textContent = next.description;
    $('description').hidden = !next.description;
    $('where').textContent = `For ${next.where}: ${next.files.join(', ')}`;
    $('notes').replaceChildren(...next.notes.map((n) => el('li', { text: n })));
    $('notes').hidden = !next.notes.length;
    $('reload').hidden = true;
    /** Fields with no group come first, so none of them seems to belong to the group above it. @type {HTMLElement[]} */
    const loose = [];
    /** @type {Map<string, HTMLElement>} */
    const groups = new Map();
    next.fields.forEach((f) => {
      const made = control(f);
      if (!f.group) { loose.push(made); return; }
      const known = groups.get(f.group);
      if (known) { known.append(made); return; }
      const heading = el('h2', { id: `group-${groups.size}`, text: f.group });
      const section = el('section', {}, [heading, made]);
      section.setAttribute('aria-labelledby', heading.id);
      groups.set(f.group, section);
    });
    box.replaceChildren(...loose, ...groups.values());
    $('form').hidden = false;
    save.hidden = false;
    if (dirty) say('You have changes that are not saved.');
    else if (back) say(saved(), 'ok');
    else if (next.written) say('Claude wrote these settings to the file.', 'ok');
    else say('Change what you need, then press Save.');
    refresh();
  }

  /** @param {unknown} data */
  function arrived(data) {
    const next = SetupCore.read(data);
    if (!next) {
      if (!form) say(data ? 'This setup could not be read. Ask Claude to open the setup again.' : 'Nothing is open here yet. Ask Claude to open the setup.');
      return;
    }
    if (!form) { draw(next); return; }
    if (next.openId !== form.openId) {
      if (!dirty && !busy) { draw(next); return; }
      newer = next;
      $('reload').hidden = false;
      say('Claude opened a newer form. These changes can no longer be saved. Copy what you need, then load the new form.', 'err');
      return;
    }
    if (next.written && next.written !== form.written) {
      form.written = next.written;
      if (!dirty) say('Claude wrote these settings to the file.', 'ok');
    }
  }

  $('reload').addEventListener('click', () => { if (newer && !busy) { draw(newer); $('title').focus(); } });

  // The click, not the submit it causes: the host proves the person's press from it. Enter in a field clicks this button too.
  $('form').addEventListener('submit', (event) => event.preventDefault());
  save.addEventListener('click', async (event) => {
    event.preventDefault();
    if (!form || busy || newer) return;
    tried = true;
    const wrong = SetupCore.problems(form.fields, values);
    refresh();
    if (wrong.length) {
      say(wrong.length === 1 ? 'One answer needs fixing. Nothing was saved.' : `${wrong.length} answers need fixing. Nothing was saved.`, 'err');
      $(`input-${wrong[0]?.[0]}`).focus();
      return;
    }
    if (!db) { say('This page cannot save here. Open it signed in to Claude, or tell Claude your changes.', 'err'); return; }
    busy = true;
    dirty = false;
    say('Saving.');
    refresh();
    const sent = SetupCore.answers(form, values, new Date().toISOString());
    // Both calls start in the click itself: the host proves the click from that. Claude compares savedAt, so it never uses older answers.
    const stored = db.doc('answers/current').set(sent);
    /** @type {Promise<boolean>} */
    const told = near ? Promise.resolve(room.sendToClaudeSession(SetupCore.request(form, sent.savedAt), { deliver: 'send', attachPresence: false })).then(() => true, () => false) : Promise.resolve(false);
    try {
      await stored;
      kept = sent;
      const passed = await Promise.race([told, new Promise((done) => { setTimeout(() => done(false), 8000); })]);
      if (!dirty && !newer) say(passed ? 'Saved here. Go on in the conversation: Claude shows the changes and writes the file after your yes.' : saved(), 'ok');
      if (!passed) void reach();
    } catch (e) {
      dirty = true;
      say(`Not saved: ${why(e)}. Your changes are still here. Try again.`, 'err');
    }
    busy = false;
    refresh();
  });

  /** @param {any} before */
  async function start(before) {
    // Not awaited: the form must not wait for it.
    if (host) Promise.resolve(host.use('room')).then((/** @type {any} */ found) => { room = found; return reach(); }).catch(() => {});
    try { db = host ? await host.use('db') : null; } catch { db = null; }
    if (!db) { say('Your settings cannot be reached here. Open this page signed in to Claude.', 'err'); return; }
    const timer = setTimeout(() => { if (!form) say('Your settings are taking a while. Still trying.', 'err'); }, 10000);
    /** @param {any} e */
    const stop = (e) => { clearTimeout(timer); say(`Your settings stopped loading: ${why(e)}. Reload the page to try again.`, 'err'); };
    try {
      const found = (await db.doc('answers/current').get()).data();
      if (SetupCore.isObject(found) && typeof found.openId === 'string' && SetupCore.isObject(found.values)) {
        kept = { openId: found.openId, values: found.values };
      }
    } catch { /* The form still opens; only saved answers from before a reload are missing. */ }
    db.doc('form/current').onSnapshot((/** @type {any} */ s) => {
      if (s.metadata?.fromCache && !s.exists) return; // not an answer yet
      if (s.metadata?.fromCache && !form) return; // an older form must not be filled in
      clearTimeout(timer);
      const data = s.data();
      const next = before && !form ? SetupCore.read(data) : null;
      if (next && before.openId === next.openId && SetupCore.isObject(before.values)) {
        /** @type {Values} */
        const draft = {};
        for (const f of next.fields) {
          const v = before.values[f.key];
          draft[f.key] = f.type === 'number' && typeof v === 'string' ? v : SetupCore.shaped(f.type, v);
        }
        draw(next, draft);
      } else arrived(data);
    }, stop);
  }

  addEventListener('focus', () => { void reach(); });
  document.addEventListener('visibilitychange', () => { if (!document.hidden) void reach(); });

  // A new version of the page reloads it: keep what was typed.
  const hot = host?.hot;
  hot?.snapshot?.(() => (form && dirty ? { openId: form.openId, values } : {}));
  if (hot?.ready) hot.ready((/** @type {any} */ data) => { void start(data?.openId ? data : null); });
  else void start(hot?.data?.openId ? hot.data : null);
})();
