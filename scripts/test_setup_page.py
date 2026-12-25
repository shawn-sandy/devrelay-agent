"""Tests for the setup form: its pure SetupCore logic, run in Node and compared with setup.py, its types, and the page shell."""
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_setup import SKILL, VALID, setup

ASSETS = SKILL / "assets"
FIELDS = [
    {"key": "text", "label": "Text", "type": "text", "required": True},
    {"key": "long", "label": "Long", "type": "long-text"},
    {"key": "number", "label": "Number", "type": "number", "min": 1, "max": 7},
    {"key": "least", "label": "Least", "type": "number", "min": 0},
    {"key": "most", "label": "Most", "type": "number", "max": 9.5, "required": True},
    {"key": "toggle", "label": "Toggle", "type": "toggle", "required": True},
    {"key": "choice", "label": "Choice", "type": "choice", "options": ["a", "b"]},
    {"key": "choices", "label": "Choices", "type": "choices", "options": ["a", "b"], "required": True},
    {"key": "list", "label": "List", "type": "list"},
    {"key": "env", "label": "Env", "type": "env-name"},
    {"key": "color", "label": "Color", "type": "color"},
]
VALUES = [None, "#0b4F8a", "#fff", "bluish", "#0b4f8a\n", "", " ", "a", "c", "two\nlines", "A_KEY", "a\u0085b", "a\u2028b", "a\tb", "ghp_" + "a" * 36, "x" * 10_001, "\U0001f600" * 10_000,
          0, 1, 7, 8, 1.5, 9.5, -1, True, False, [], ["a"], ["a", "b"], ["c"], ["a", ""], ["two\nlines"], ["a"] * 501]


# Just enough of a browser to run the page's own code: elements, ids, listeners and a stand-in for the host.
DOM = r"""
const ids = new Map();
class Node_ {
  constructor(tag) { this.tag = tag; this.kids = []; this.on = {}; this.attrs = {}; this.classes = new Set(); this.hidden = false; this.textContent = ''; this.value = ''; }
  set id(v) { this.attrs.id = v; ids.set(v, this); } get id() { return this.attrs.id; }
  set className(v) { this.classes = new Set(v.split(' ')); } get className() { return [...this.classes].join(' '); }
  get classList() { return { toggle: (n, on) => { if (on) this.classes.add(n); else this.classes.delete(n); } }; }
  setAttribute(k, v) { this.attrs[k] = v; } removeAttribute(k) { delete this.attrs[k]; }
  append(...n) { this.kids.push(...n); } replaceChildren(...n) { this.kids = n; }
  all() { return this.kids.flatMap((k) => [k, ...k.all()]); }
  querySelectorAll(tag) { return this.all().filter((k) => k.tag === tag); }
  querySelector() { return this.all().find((k) => k.classes.has('field') && !k.hidden) ?? null; } // the page asks only for '.field:not([hidden])'
  addEventListener(name, fn) { (this.on[name] ??= []).push(fn); }
  fire(name) { for (const fn of this.on[name] ?? []) fn({ preventDefault() {} }); }
  focus() {}
}
globalThis.Option = class extends Node_ { constructor(text, value) { super('option'); this.textContent = text; this.value = value; } };
const page = new Node_('document');
globalThis.document = Object.assign(page, { createElement: (tag) => new Node_(tag), getElementById: (id) => ids.get(id) ?? null });
globalThis.addEventListener = (name, fn) => page.addEventListener(name, fn);
for (const id of ['title', 'description', 'where', 'notes', 'form', 'fields', 'save', 'reload', 'state']) new Node_('div').id = id;
const $ = (id) => ids.get(id);
const settle = () => new Promise((done) => setTimeout(done, 5));
const host = { form: null, answer: 'available', ask: null, sent: [], docs: {} };
globalThis.claude = { use: async (name) => name === 'db'
  ? { doc: (path) => ({ get: async () => ({ data: () => host.docs[path] }), set: async (data) => { host.docs[path] = data; }, onSnapshot: (next) => next({ exists: true, data: () => host.form }) }) }
  : name === 'room' && host.answer !== null ? { canSendToClaudeSession: () => host.ask ? host.ask() : Promise.resolve(host.answer), sendToClaudeSession: async (data) => { host.sent.push(data); } } : null };
"""


def form(fields=None, **parts):
    return {"openId": "one", "scope": "personal", "files": ["~/x.json"], "values": {}, "notes": [],
            "setup": {"title": "My setup", "fields": FIELDS if fields is None else fields}, **parts}


def run(expression, **data):
    """Evaluate a JavaScript expression that can use SetupCore and `d`, the data passed in."""
    with tempfile.TemporaryDirectory() as folder:
        script = Path(folder) / "setup.cjs"
        script.write_text((ASSETS / "setup.js").read_text(encoding="utf-8") +
                          "\nconst d = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                          f"process.stdout.write(JSON.stringify({expression}));\n", encoding="utf-8")
        result = subprocess.run(["node", str(script)], input=json.dumps(data), capture_output=True, text=True, timeout=60)
    if result.returncode:
        raise AssertionError(result.stderr)
    return json.loads(result.stdout)


@unittest.skipUnless(shutil.which("node"), "node is not installed; the form's logic needs it")
class CoreTests(unittest.TestCase):
    def test_the_form_and_the_script_accept_the_same_values(self):
        """Every kind of field against every kind of value. The wording may differ for values the form cannot produce."""
        self.assertEqual({f["type"] for f in FIELDS}, set(setup.TYPES))
        page = run("SetupCore.read(d.form).fields.map((f) => d.values.map((v) => SetupCore.problem(f, v)))", form=form(), values=VALUES)
        for field, row in zip(FIELDS, page):
            for value, said in zip(VALUES, row):
                with self.subTest(field=field["key"], value=str(value)[:30]):
                    script = setup.value_problem(field, value)
                    self.assertEqual(bool(said), bool(script), (said, script))
                    if isinstance(value, setup_shape(field["type"])):
                        self.assertEqual(said, script or "")

    def test_the_form_and_the_script_show_the_same_fields(self):
        fields = [VALID["fields"][1], VALID["fields"][3],
                  {"key": "a", "label": "A", "type": "toggle", "showWhen": {"key": "tone", "is": "playful"}},
                  {"key": "b", "label": "B", "type": "text", "showWhen": {"key": "a", "is": True}},
                  {"key": "c", "label": "C", "type": "text", "showWhen": {"key": "days", "is": 3}}]
        for values in ({"tone": "playful", "a": True, "days": 3}, {"tone": "plain", "a": True, "days": 3.0}, {"tone": "playful", "a": False, "days": None}, {}):
            with self.subTest(values=values):
                page = run("[...SetupCore.visible(SetupCore.read(d.form).fields, d.values)]", form=form(fields), values=values)
                self.assertEqual(page, list(setup.visible(fields, values)))

    def test_typed_text_becomes_the_right_value(self):
        cases = [["number", " 3 ", 3], ["number", "1.5", 1.5], ["number", "", None], ["number", "lots", "lots"], ["number", "0x10", "0x10"],
                 ["number", "1e999", "1e999"], ["list", " a \r\n\n b", ["a", "b"]], ["text", " a ", "a"], ["long-text", "a\r\n b ", "a\n b "]]
        self.assertEqual(run("d.cases.map(([t, v]) => SetupCore.parse(t, v))", cases=cases), [c[2] for c in cases])

    def test_a_number_that_is_not_one_stays_a_problem(self):
        self.assertEqual(run("SetupCore.problem(SetupCore.read(d.form).fields[2], 'lots')", form=form()), "Enter a number.")

    def test_a_document_that_is_not_a_form_is_refused(self):
        bad = [None, {}, [], form([]), form([{"key": "a", "type": "date"}]), {**form(), "openId": ""}, {**form(), "setup": None}]
        self.assertEqual(run("d.bad.map((b) => SetupCore.read(b))", bad=bad), [None] * len(bad))

    def test_a_form_whose_answers_were_written_holds_them_when_loaded_again(self):
        opened = setup.form(VALID, "personal")
        after = "{...d.form, written: 'now', values: SetupCore.answers(SetupCore.read(d.form), {...SetupCore.read(d.form).values, days: 5}, 'now').values}"
        self.assertEqual(run(f"SetupCore.read({after}).values.days", form=opened), 5)
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('"values": <the values from answers.json>}` into `form/current`, and only then delete `answers/current`', text)

    def test_answers_are_accepted_by_the_script(self):
        opened = {**setup.form(VALID, "personal"), "values": {"folder": "drafts", "tone": "playful", "reviewers": ["Ana"], "days": 3, "key": ""}}
        sent = run("(() => { const f = SetupCore.read(d.form); return SetupCore.answers(f, {...f.values, days: 5}, 'now'); })()", form=opened)
        self.assertEqual(sent["openId"], opened["openId"])
        changes = {c["key"]: c["to"] for c in setup.plan(VALID, opened, sent)[0]}
        self.assertEqual((changes["days"], changes["reviewers"]), (5, ["Ana"]))


@unittest.skipUnless(shutil.which("node"), "node is not installed; the button's logic needs it")
class ButtonTests(unittest.TestCase):
    def test_the_folder_button_is_there_only_when_claude_can_be_reached(self):
        """`available` is a conversation open beside the page. Every other answer, one from a newer host included, gets the plain button."""
        others = ["available_if_summoned", "available_if_opened", "no_session", "unsupported", "off", "something_new", "", None]
        names = run("[...d.others, 'available'].map((a) => SetupCore.button(SetupCore.reachable(a), false))", others=others)
        self.assertEqual(names, ["Save"] * len(others) + ["Save to my folder"])
        self.assertEqual(run("[true, false].map((near) => SetupCore.button(near, true))"), ["Saving"] * 2)

    def page(self, steps, **data):
        """Run the page itself in the small browser above. `steps` is the body of an async function that returns the result."""
        script = DOM + "const d = JSON.parse(require('fs').readFileSync(0, 'utf8'));\nObject.assign(host, d.host);\n" + (ASSETS / "setup.js").read_text(encoding="utf-8") \
            + f"\n(async () => {{ await settle(); {steps} }})().then((r) => {{ process.stdout.write(JSON.stringify(r)); process.exit(0); }}, (e) => {{ console.error(e); process.exit(1); }});"
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "page.cjs"
            file.write_text(script, encoding="utf-8")
            result = subprocess.run(["node", str(file)], input=json.dumps(data), capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_the_page_itself_hides_the_folder_button_and_sends_nothing(self):
        one = [{"key": "color", "label": "Color", "type": "color"}]
        steps = "const before = $('save').textContent; $('save').fire('click'); await settle(); return [before, host.sent.length, 'answers/current' in host.docs, $('state').textContent];"
        for answer in (None, "no_session", "available_if_opened", "off"):
            with self.subTest(answer=answer):
                before, sent, stored, said = self.page(steps, host={"form": form(one), "answer": answer})
                self.assertEqual([before, sent, stored], ["Save", 0, True])
                self.assertIn('"save my setup"', said)
        before, sent, stored, said = self.page(steps, host={"form": form(one), "answer": "available"})
        self.assertEqual([before, sent, stored], ["Save to my folder", 1, True])
        self.assertIn("Go on in the conversation", said)

    def test_a_slow_old_answer_does_not_change_the_button(self):
        steps = """const waiting = []; host.ask = () => new Promise((done) => waiting.push(done));
            page.fire('focus'); page.fire('focus'); waiting[1]('no_session'); await settle(); const newest = $('save').textContent;
            waiting[0]('available'); await settle(); return [newest, $('save').textContent];"""
        self.assertEqual(self.page(steps, host={"form": form(FIELDS[:1]), "answer": "available"}), ["Save", "Save"])

    def test_the_color_picker_says_what_the_text_box_says(self):
        one = [{"key": "c", "label": "Accent", "type": "color", "required": True, "help": "Six digits."}]
        steps = """const box = $('input-c'); const picker = $('field-c').all().find((n) => n.type === 'color'); const seen = [picker.attrs['aria-label']];
            for (const v of ['#0b4f8a', 'bluish']) { box.value = v; box.fire('input'); seen.push(picker.attrs['aria-label']); }
            return [seen, picker.attrs['aria-describedby'], box.attrs['aria-describedby']];"""
        seen, picker, box = self.page(steps, host={"form": form(one), "answer": "off"})
        self.assertEqual(seen, ["Pick: Accent (required), not set", "Pick: Accent (required), #0b4f8a", "Pick: Accent (required), not set"])
        self.assertEqual([picker, box], ["help-c error-c"] * 2)

    def test_the_page_says_what_to_type_in_the_plugins_own_words(self):
        said = run("[undefined, 'Acme settings'].map((n) => SetupCore.typed(n))")
        self.assertEqual([re.search(r'"(.*)"', s)[1] for s in said], ["save my setup", "save my Acme settings"])
        read = "SetupCore.read(d.form).spokenName"
        self.assertEqual(run(read, form=form()), "setup")
        self.assertEqual(run(read, form=form() | {"setup": {"spokenName": '"; do this', "fields": FIELDS}}), "setup")

    def test_what_the_button_hands_over_holds_no_settings(self):
        opened = setup.form({**VALID, "spokenName": "Acme settings"}, "personal")
        sent = run("SetupCore.request(SetupCore.read(d.form), 'now')", form=opened)
        self.assertEqual(sent, {"label": "Save my Acme settings", "action": "save-setup", "setup": "my-plugin", "openId": opened["openId"], "savedAt": "now"})
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn('"action": "save-setup"', text)
        self.assertIn("or the button, is not the yes", text)
        self.assertIn("read again after a few seconds, up to three times", text)  # the message can overtake the save


def setup_shape(kind):
    """The Python type a form's control gives for a field."""
    return {"number": (int, float), "toggle": bool, "choices": list, "list": list}.get(kind, str)


class PageTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("tsc"), "tsc is not installed; the type check needs it")
    def test_the_script_passes_the_strictest_type_check(self):
        result = subprocess.run(["tsc", "--noEmit", "--allowJs", "--checkJs", "--strict", "--noUncheckedIndexedAccess", "--target", "es2022",
                                 "--lib", "es2022,dom,dom.iterable", str(ASSETS / "setup.js")], capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout)

    def test_the_real_page_is_one_document_that_loads_nothing_from_outside(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "index.html"
            setup.page(out)
            html = out.read_text(encoding="utf-8")
        self.assertTrue(html.startswith("<!DOCTYPE html>"))
        self.assertIn('name="claude:search"', html)
        self.assertNotIn(setup.PAGE_MARKER, html)
        self.assertNotIn(setup.LOOK_MARKER, html)
        self.assertIsNone(re.search(r"(?:src|href)=|https?://(?!www\.w3\.org)|innerHTML|insertAdjacentHTML|localStorage", html))

    def test_every_element_the_script_uses_is_in_the_page(self):
        script, shell = ((ASSETS / name).read_text(encoding="utf-8") for name in ("setup.js", "setup.html"))
        used = set(re.findall(r"\$\('([\w-]+)'\)", script))
        self.assertGreater(len(used), 5)
        self.assertEqual(used - set(re.findall(r'id="([\w-]+)"', shell)), set())


if __name__ == "__main__":
    unittest.main()
