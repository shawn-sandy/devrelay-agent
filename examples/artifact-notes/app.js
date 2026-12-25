// @ts-check
// Artifact Notes: notes and settings live in the artifact's database, where Claude can read them.

/** @typedef {{ title: string, body: string, tag: string, date: string, createdAt: string, updatedAt: string }} Note */
/** @typedef {"newest" | "oldest" | "title"} Sort */
/** @typedef {{ defaultTag: string, sort: Sort }} Settings */
/** @typedef {{ id: string, exists: boolean, data(): Record<string, unknown> | undefined, metadata: { fromCache: boolean } }} Snap */
/** @typedef {{ docs: Snap[], metadata: { fromCache: boolean } }} ListSnap */
/** @typedef {{ code: string }} DbError */
/** @typedef {{ set(data: object): Promise<void>, update(data: object): Promise<void>, delete(): Promise<void>, onSnapshot(next: (s: Snap) => void, error: (e: DbError) => void): () => void }} Doc */
/** @typedef {{ add(data: object): Promise<unknown>, onSnapshot(next: (s: ListSnap) => void, error: (e: DbError) => void): () => void }} Collection */
/** @typedef {{ doc(path: string): Doc, collection(path: string): Collection }} Db */
/** @typedef {{ app?: { dock: { setIcon(png: string): Promise<unknown> } } }} Desktop */
/** @typedef {{ title: string, body: string, tag: string, date: string, editing: string, search: string }} Draft */
/** @typedef {{ snapshot(save: () => Draft): void, ready(start: (d: Record<string, unknown>) => void): void }} Hot */
/** @typedef {{ use(name: string): Promise<unknown>, hot?: Hot }} Runtime */

const APP_LINK = "https://claude.ai/artifact/NhQmRbA3ohUKTUwvosAqsu";
const runtime = /** @type {Runtime | undefined} */ (Reflect.get(globalThis, "claude"));

/** @template {HTMLElement} T @param {string} id @param {new () => T} type @returns {T} */
function el(id, type) {
  const found = document.getElementById(id);
  if (!(found instanceof type)) throw new Error(`Missing #${id}`);
  return found;
}

const form = el("note-form", HTMLFormElement);
const title = el("title", HTMLInputElement);
const body = el("body", HTMLTextAreaElement);
const tag = el("tag", HTMLInputElement);
const date = el("date", HTMLInputElement);
const save = el("save", HTMLButtonElement);
const cancel = el("cancel", HTMLButtonElement);
const search = el("search", HTMLInputElement);
const list = el("list", HTMLUListElement);
const defaultTag = el("default-tag", HTMLInputElement);
const sort = el("sort", HTMLSelectElement);
const saveSettings = el("save-settings", HTMLButtonElement);
const formError = el("form-error", HTMLElement);
const listError = el("list-error", HTMLElement);
const settingsStatus = el("settings-status", HTMLElement);

/** @type {Db | null} */ let db = null;
/** @type {Map<string, Note>} */ let notes = new Map();
/** @type {Settings} */ let settings = { defaultTag: "", sort: "newest" };
let loaded = false;
let editing = "";
let settingsTouched = false;
/** @type {Map<string, { item: HTMLLIElement, key: string }>} */ const rows = new Map();

/** @param {unknown} value */
const text = (value) => (typeof value === "string" ? value : "");
/** @param {unknown} value @returns {Sort} */
const toSort = (value) => (value === "oldest" || value === "title" ? value : "newest");

/** Saved data is untrusted: anything without a title is left out.
 * @param {Record<string, unknown> | undefined} d @returns {Note | null} */
function toNote(d) {
  if (!d || !text(d.title)) return null;
  return { title: text(d.title), body: text(d.body), tag: text(d.tag), date: text(d.date), createdAt: text(d.createdAt), updatedAt: text(d.updatedAt) };
}

function today() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}

/** @param {string} value */
function showDate(value) {
  const d = new Date(`${value}T00:00`);
  return Number.isNaN(d.getTime()) ? value : d.toLocaleDateString(undefined, { dateStyle: "medium" });
}

/** @param {unknown} error */
function reason(error) {
  const code = error && typeof error === "object" ? Reflect.get(error, "code") : "";
  if (code === "quota_exceeded") return "The app's storage is full. Delete some notes and try again.";
  if (code === "invalid_argument") return "This account can't make that change, or the note was deleted elsewhere.";
  return "Couldn't reach the database. Try again.";
}

function resetForm() {
  editing = "";
  form.reset();
  tag.value = settings.defaultTag;
  date.value = today();
  formError.textContent = "";
  showMode();
}

/** Lock the note form while a save is pending, so nothing typed meanwhile is cleared with it. Read-only keeps focus.
 * @param {boolean} on */
function setSaving(on) {
  save.disabled = on;
  cancel.disabled = on;
  for (const field of [title, body, tag, date]) field.readOnly = on;
  form.setAttribute("aria-busy", String(on));
}

function showMode() {
  el("form-title", HTMLElement).textContent = editing ? "Edit note" : "Add a note";
  save.textContent = editing ? "Save changes" : "Save note";
  cancel.hidden = !editing;
}

/** @param {string} id @param {Note} note */
function buildRow(id, note) {
  const item = document.createElement("li");
  const heading = document.createElement("h3");
  heading.textContent = note.title;
  const meta = document.createElement("p");
  meta.className = "meta";
  meta.append(showDate(note.date));
  if (note.tag) {
    const mark = document.createElement("span");
    mark.className = "tag";
    mark.textContent = note.tag;
    meta.append(" · ", mark);
  }
  const content = document.createElement("p");
  content.className = "text";
  content.textContent = note.body;
  const actions = document.createElement("div");
  actions.className = "row";
  const edit = document.createElement("button");
  edit.type = "button";
  edit.textContent = "Edit";
  edit.setAttribute("aria-label", `Edit ${note.title}`);
  edit.addEventListener("click", () => {
    if (save.disabled) return;
    editing = id;
    title.value = note.title;
    body.value = note.body;
    tag.value = note.tag;
    date.value = note.date;
    formError.textContent = "";
    showMode();
    remember();
    title.focus();
  });
  const remove = document.createElement("button");
  remove.type = "button";
  remove.className = "danger";
  const idle = () => { remove.textContent = "Delete"; remove.setAttribute("aria-label", `Delete ${note.title}`); };
  idle();
  let armed = false;
  remove.addEventListener("blur", () => { armed = false; idle(); });
  remove.addEventListener("click", async () => {
    if (!armed) {
      armed = true;
      remove.textContent = "Select again to delete";
      remove.setAttribute("aria-label", `Select again to delete ${note.title}`);
      return;
    }
    if (!db) return;
    remove.disabled = true;
    listError.textContent = "";
    try {
      await db.doc(`notes/${id}`).delete();
      if (editing === id) resetForm();
    } catch (error) {
      listError.textContent = `Couldn't delete that note. ${reason(error)}`;
      remove.disabled = false;
      armed = false;
      idle();
    }
  });
  actions.append(edit, remove);
  item.append(heading, meta);
  if (note.body) item.append(content);
  item.append(actions);
  return item;
}

function render() {
  const query = search.value.trim().toLowerCase();
  const shown = [...notes].filter(([, n]) => !query || `${n.title}\n${n.body}\n${n.tag}`.toLowerCase().includes(query));
  shown.sort(([, a], [, b]) => {
    if (settings.sort === "title") return a.title.localeCompare(b.title);
    const order = a.date.localeCompare(b.date) || a.createdAt.localeCompare(b.createdAt);
    return settings.sort === "oldest" ? order : -order;
  });
  const wanted = shown.map(([id, note]) => {
    const key = JSON.stringify(note);
    const old = rows.get(id);
    if (old?.key === key) return old.item;
    const item = buildRow(id, note);
    rows.set(id, { item, key });
    return item;
  });
  for (const id of rows.keys()) if (!notes.has(id)) rows.delete(id);
  // Leave unchanged rows alone so a focused button keeps its focus.
  if (wanted.length !== list.children.length || wanted.some((item, i) => list.children[i] !== item)) list.replaceChildren(...wanted);
  el("empty", HTMLElement).hidden = !loaded || notes.size > 0;
  el("no-match", HTMLElement).hidden = notes.size === 0 || shown.length > 0;
  if (loaded || notes.size) el("count", HTMLElement).textContent = notes.size === 1 ? "1 note saved" : `${notes.size} notes saved`;
}

/** @returns {Draft} */
const draft = () => ({ title: title.value, body: body.value, tag: tag.value, date: date.value, editing, search: search.value });
/** Keep typed text when a new version of the page loads. */
function remember() { runtime?.hot?.snapshot(draft); }

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  formError.textContent = "";
  if (!title.value.trim()) { formError.textContent = "Add a title first."; title.focus(); return; }
  if (!db) { formError.textContent = "Not saved. The database isn't available here. Sign in to Claude and reopen the app."; return; }
  const now = new Date().toISOString();
  const fields = { title: title.value.trim(), body: body.value, tag: tag.value.trim(), date: date.value, updatedAt: now };
  const id = editing;
  setSaving(true);
  try {
    if (id) await db.doc(`notes/${id}`).update(fields);
    else await db.collection("notes").add({ ...fields, createdAt: now });
    resetForm();
    remember();
  } catch (error) {
    formError.textContent = `Not saved. ${reason(error)} Your text is still here.`;
  } finally {
    setSaving(false);
  }
});
cancel.addEventListener("click", () => { resetForm(); remember(); });
form.addEventListener("input", remember);
search.addEventListener("input", () => { render(); remember(); });

el("settings-form", HTMLFormElement).addEventListener("input", () => { settingsTouched = true; settingsStatus.textContent = ""; });
el("settings-form", HTMLFormElement).addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!db) { settingsStatus.textContent = "Not saved. The database isn't available here."; return; }
  saveSettings.disabled = true;
  try {
    await db.doc("meta/settings").set({ defaultTag: defaultTag.value.trim(), sort: toSort(sort.value), updatedAt: new Date().toISOString() });
    settingsTouched = false;
    settingsStatus.textContent = "Settings saved.";
  } catch (error) {
    settingsStatus.textContent = `Settings not saved. ${reason(error)}`;
  } finally {
    saveSettings.disabled = false;
  }
});

const testPrompt = `Open my Artifact Notes app: ${APP_LINK}

Read its database with your artifact tools, not web fetch:
1. Get the record meta/guide to learn what each field means.
2. List the collection "notes".
3. Get the record meta/settings.

Tell me how many notes there are, list each one's title, tag and date, and tell me my settings. Don't change anything.`;
el("test-prompt", HTMLElement).textContent = testPrompt;

/** @param {string} id @param {string} value @param {string} done */
function copyOn(id, value, done) {
  el(id, HTMLButtonElement).addEventListener("click", async () => {
    const status = el("copy-status", HTMLElement);
    try { await navigator.clipboard.writeText(value); status.textContent = done; }
    catch { status.textContent = "Couldn't copy. Select the prompt and copy it."; }
  });
}
copyOn("copy-prompt", testPrompt, "Prompt copied.");
copyOn("copy-link", APP_LINK, "Link copied.");

function drawIcon() {
  const canvas = document.createElement("canvas");
  canvas.width = canvas.height = 256;
  const c = canvas.getContext("2d");
  if (!c) return "";
  c.fillStyle = "#0b4f8a"; c.beginPath(); c.roundRect(12, 12, 232, 232, 52); c.fill();
  c.fillStyle = "#fff"; c.fillRect(66, 54, 124, 148);
  c.fillStyle = "#c1121f"; c.fillRect(82, 76, 92, 12);
  c.fillStyle = "#0b4f8a"; for (const y of [106, 130, 154]) c.fillRect(82, y, 92, 7);
  return canvas.toDataURL("image/png");
}

async function connect() {
  const timer = setTimeout(() => { listError.textContent = "The database is taking a while to answer. Your saved notes aren't shown yet."; }, 10000);
  try {
    db = /** @type {Db | null} */ ((await runtime?.use("db")) ?? null);
  } catch (error) {
    console.error(error);
  }
  if (!db) {
    clearTimeout(timer);
    el("count", HTMLElement).textContent = "Database not available";
    listError.textContent = "Notes can't load here. Sign in to Claude and open the app from its link.";
    return;
  }
  db.collection("notes").onSnapshot((snap) => {
    notes = new Map(snap.docs.flatMap((d) => { const n = toNote(d.data()); return n ? [/** @type {[string, Note]} */ ([d.id, n])] : []; }));
    if (!snap.metadata.fromCache) { loaded = true; clearTimeout(timer); listError.textContent = ""; }
    render();
  }, (error) => { clearTimeout(timer); listError.textContent = `Notes stopped loading. ${reason(error)}`; });
  db.doc("meta/settings").onSnapshot((snap) => {
    const saved = snap.data();
    const pristine = !editing && !title.value && !body.value && tag.value === settings.defaultTag;
    settings = { defaultTag: text(saved?.defaultTag), sort: toSort(saved?.sort) };
    if (!settingsTouched) { defaultTag.value = settings.defaultTag; sort.value = settings.sort; }
    if (pristine) tag.value = settings.defaultTag;
    render();
  }, (error) => { settingsStatus.textContent = `Settings didn't load. ${reason(error)}`; });
}

/** @param {Record<string, unknown>} saved */
function start(saved) {
  resetForm();
  if (Object.keys(saved).length) {
    title.value = text(saved.title); body.value = text(saved.body); tag.value = text(saved.tag);
    date.value = text(saved.date); search.value = text(saved.search); editing = text(saved.editing);
    showMode();
  }
  void connect();
}
if (runtime?.hot?.ready) runtime.hot.ready((d) => start(d ?? {})); else start({});

runtime?.use("desktop").then((d) => /** @type {Desktop | null} */ (d)?.app?.dock.setIcon(drawIcon())).catch(console.error);
