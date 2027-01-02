"""WCAG Guide: the checker, the bundled references, and how the build skills use the skill."""

import base64
import hashlib
import contextlib
import io
import json
import subprocess
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
SKILL = SKILLS / "wcag-guide"
sys.path.insert(0, str(SKILL / "scripts"))
import wcag

# Every A and AA criterion of WCAG 2.2, copied from https://www.w3.org/TR/WCAG22/, not from the skill's own files.
W3C = """
1.1.1 A Non-text Content
1.2.1 A Audio-only and Video-only (Prerecorded)
1.2.2 A Captions (Prerecorded)
1.2.3 A Audio Description or Media Alternative (Prerecorded)
1.2.4 AA Captions (Live)
1.2.5 AA Audio Description (Prerecorded)
1.3.1 A Info and Relationships
1.3.2 A Meaningful Sequence
1.3.3 A Sensory Characteristics
1.3.4 AA Orientation
1.3.5 AA Identify Input Purpose
1.4.1 A Use of Color
1.4.2 A Audio Control
1.4.3 AA Contrast (Minimum)
1.4.4 AA Resize Text
1.4.5 AA Images of Text
1.4.10 AA Reflow
1.4.11 AA Non-text Contrast
1.4.12 AA Text Spacing
1.4.13 AA Content on Hover or Focus
2.1.1 A Keyboard
2.1.2 A No Keyboard Trap
2.1.4 A Character Key Shortcuts
2.2.1 A Timing Adjustable
2.2.2 A Pause, Stop, Hide
2.3.1 A Three Flashes or Below Threshold
2.4.1 A Bypass Blocks
2.4.2 A Page Titled
2.4.3 A Focus Order
2.4.4 A Link Purpose (In Context)
2.4.5 AA Multiple Ways
2.4.6 AA Headings and Labels
2.4.7 AA Focus Visible
2.4.11 AA Focus Not Obscured (Minimum)
2.5.1 A Pointer Gestures
2.5.2 A Pointer Cancellation
2.5.3 A Label in Name
2.5.4 A Motion Actuation
2.5.7 AA Dragging Movements
2.5.8 AA Target Size (Minimum)
3.1.1 A Language of Page
3.1.2 AA Language of Parts
3.2.1 A On Focus
3.2.2 A On Input
3.2.3 AA Consistent Navigation
3.2.4 AA Consistent Identification
3.2.6 A Consistent Help
3.3.1 A Error Identification
3.3.2 A Labels or Instructions
3.3.3 AA Error Suggestion
3.3.4 AA Error Prevention (Legal, Financial, Data)
3.3.7 A Redundant Entry
3.3.8 AA Accessible Authentication (Minimum)
4.1.2 A Name, Role, Value
4.1.3 AA Status Messages
"""
NEW_IN_2_2 = {"2.4.11", "2.5.7", "2.5.8", "3.2.6", "3.3.7", "3.3.8"}
CRITERIA = {n: (name, level, n in NEW_IN_2_2) for n, level, name in (row.split(" ", 2) for row in W3C.strip().splitlines())}
STAMP = re.compile(r"^> WCAG 2\.2 \(W3C Recommendation, 12 December 2024\) · Source: https://www\.w3\.org/TR/WCAG22/ · "
                   r"Checked: (\d{4}-\d\d-\d\d)$", re.M)

MARKUP = """<img
  src="team.png"
  alt="The team"
/>
<div
  className="card"
  onClick={open}
>
  Open
</div>
<input type="text" name="email" />
<button type="button"><TrashIcon /></button>
"""


class CheckerCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, name, source):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(source, encoding="utf-8")
        return str(path)

    def check(self, name, source):
        return wcag.run([self.write(name, source)])[0]

    def seen(self, name, source):
        return [(f["kind"], f["criterion"], f["line"]) for f in self.check(name, source)["findings"]]


class MarkupTests(CheckerCase):
    expected = [("failure", "2.1.1", 5), ("failure", "4.1.2", 11), ("failure", "4.1.2", 12)]

    def test_the_cases_the_old_checker_got_wrong(self):
        self.assertEqual(self.seen("Card.tsx", "export const Card = () => <>" + MARKUP + "</>;"), self.expected)

    def test_astro_gives_the_same_results_and_its_script_gives_none(self):
        front = '---\nconst html = "<img src=x>";\nconst small = a <b && c> d;\n---\n'
        moved = [(kind, criterion, line + 4) for kind, criterion, line in self.expected]
        self.assertEqual(self.seen("Card.astro", front + MARKUP), moved)

    def test_html_gives_the_same_results(self):
        html = MARKUP.replace("className", "class").replace("onClick={open}", 'onclick="open()"').replace(
            "<TrashIcon />", '<svg aria-hidden="true"></svg>')
        self.assertEqual(self.seen("card.html", html), self.expected)

    def test_labels_are_found_in_every_form(self):
        for source in ('<label for="a">Name</label><input id="a">', "<label>Name <input></label>",
                       '<input aria-label="Name">', '<span id="n">Name</span><input aria-labelledby="n">',
                       '<input type="hidden">', '<input type="submit">'):
            with self.subTest(source=source):
                self.assertEqual(self.seen("a.html", source), [])
        self.assertEqual(self.seen("a.tsx", "const A = () => <><label htmlFor={id}>Name</label><input id={id} /></>;"), [])

    def test_what_another_file_may_answer_is_a_check_not_a_failure(self):
        for source in ("const A = (props) => <input {...props} />;", "const A = () => <Field label='x'><input /></Field>;",
                       "const A = () => <button><Label /></button>;", "const A = () => <input id={id} />;",
                       "const A = (props) => <img {...props} />;",
                       "const A = () => <button>{open ? <UpIcon /> : <DownIcon />}</button>;"):
            with self.subTest(source=source):
                self.assertEqual([kind for kind, _, _ in self.seen("a.tsx", source)], ["check"])

    def test_script_that_looks_like_markup_is_not_markup(self):
        for source in ('const a = "<img src=x>"; // <img src=y>\n/* <input> */ const b = `<button></button>`;',
                       "const f = useRef<HTMLInputElement>(null); const g = <T,>(x: T) => x;\nconst h = i <a && b> c;",
                       r"const r = /<img[^/]>/; const s = 'it\'s <img>';"):
            with self.subTest(source=source):
                self.assertEqual(self.seen("a.tsx", source), [])

    def test_a_comment_before_a_tag_does_not_hide_it(self):
        self.assertEqual(self.seen("a.tsx", "const A = () => (\n  // next/no-img-element\n  <img src='x' />\n);"),
                         [("failure", "1.1.1", 3)])

    def test_hidden_content_and_decoration_are_left_alone(self):
        self.assertEqual(self.seen("a.html", '<img alt="" src="x"><div aria-hidden="true"><img src="x"></div>'), [])
        self.assertEqual(self.seen("a.html", '<button aria-hidden="true">Save</button>'), [("failure", "4.1.2", 1)])

    def test_only_content_that_is_certainly_hidden_is_skipped(self):
        broken = "<img src='x' /><input />"
        both = [("failure", "1.1.1", 1), ("failure", "4.1.2", 1)]
        for shown in ("hidden={false}", "hidden={!open}", "aria-hidden={false}", "aria-hidden={!open}", "inert={busy}"):
            with self.subTest(shown=shown):
                self.assertEqual(self.seen("a.tsx", f"const A = () => <div {shown}>{broken}</div>;"), both)
        for gone in ("hidden", "hidden={true}", "inert"):
            with self.subTest(gone=gone):
                self.assertEqual(self.seen("a.tsx", f"const A = () => <div {gone}>{broken}</div>;"), [])

    def test_a_control_inside_aria_hidden_content_is_reported(self):
        wrap = '<div aria-hidden="true">{}</div>'
        for inner in ("<button>Save</button>", '<a href="/">Home</a>', '<div tabindex="0">Card</div>'):
            with self.subTest(inner=inner):
                self.assertEqual(self.seen("a.html", wrap.format(inner)), [("failure", "4.1.2", 1)])
        for inner in ('<button tabindex="-1">Save</button>', "<button disabled>Save</button>", "<div hidden><button>Save</button></div>",
                      "<span>Text</span>"):
            with self.subTest(inner=inner):
                self.assertEqual(self.seen("a.html", wrap.format(inner)), [])
        self.assertEqual(self.seen("a.tsx", "const A = () => <div aria-hidden><button tabIndex={order}>Save</button></div>;"),
                         [("check", "4.1.2", 1)])

    def test_literals_that_render_nothing_are_no_name(self):
        for nothing in ("false", "null", "undefined", '""', "``"):
            with self.subTest(nothing=nothing):
                self.assertEqual(self.seen("a.tsx", f"const A = () => <button>{{{nothing}}}</button>;"), [("failure", "4.1.2", 1)])
        for something in ("label", '"Save"', "`Save ${name}`"):
            with self.subTest(something=something):
                self.assertEqual(self.seen("a.tsx", f"const A = () => <button>{{{something}}}</button>;"), [])

    def test_page_rules(self):
        page = '<html><head><meta name="viewport" content="width=device-width, user-scalable=no"></head><body></body></html>'
        self.assertEqual({c for _, c, _ in self.seen("a.html", page)}, {"3.1.1", "1.4.4", "2.4.2"})
        self.assertEqual(self.seen("b.html", '<html lang="en"><head><title>Home</title></head><body></body></html>'), [])

    def test_dragging_counts_as_new_in_2_2(self):
        result = self.check("a.tsx", "const A = () => <li draggable>One</li>;")
        self.assertEqual([(f["kind"], f["criterion"], f["new_in_2_2"]) for f in result["findings"]], [("check", "2.5.7", True)])

    def test_a_file_that_breaks_off_is_reported_as_partly_checked(self):
        result = self.check("a.tsx", "const A = () => <div>{open(<img src='x' />")
        self.assertIn("stopped reading", result["notes"][0]["note"])
        self.assertEqual([f["criterion"] for f in result["findings"]], ["1.1.1"])


class StyleTests(CheckerCase):
    def test_removed_focus_outline(self):
        for source in ("button:focus {\n  color: red;\n  outline: none;\n}", ".btn:focus-visible { outline: 0 }",
                       "* { outline: none }", "a:focus { outline: 2px solid transparent }"):
            with self.subTest(source=source):
                self.assertIn("2.4.7", [c for _, c, _ in self.seen("a.css", source)])

    def test_replaced_focus_outline(self):
        for source in ("a:focus { outline: none; box-shadow: 0 0 0 3px #00f }",
                       "a:focus { outline: none }\na:focus-visible { outline: 2px solid #00f }",
                       "a:focus:not(:focus-visible) { outline: none }", "a:focus { outline: 2px solid }"):
            with self.subTest(source=source):
                self.assertEqual(self.seen("a.css", source), [])

    def test_contrast_is_calculated_across_lines(self):
        result = self.check("a.css", ".a {\n  color: #999;\n  background: #fff;\n}")
        self.assertEqual([(f["kind"], f["criterion"], f["line"]) for f in result["findings"]], [("failure", "1.4.3", 1)])
        self.assertIn("2.84:1", result["findings"][0]["problem"])

    def test_contrast_arithmetic(self):
        self.assertAlmostEqual(wcag.contrast((0, 0, 0), (255, 255, 255)), 21)
        self.assertAlmostEqual(wcag.contrast((118, 118, 118), (255, 255, 255)), 4.54, 2)
        for one, two in (("#fff", "white"), ("rgb(255 0 0)", "#ff0000"), ("hsl(240, 100%, 50%)", "blue")):
            self.assertEqual(wcag.color(one), wcag.color(two))

    def test_the_last_focus_rule_wins(self):
        for source in ("a:focus { outline: 2px solid blue }\na:focus { outline: none }",
                       "a:focus-visible { outline: 2px solid blue }\na:focus { outline: none }"):
            with self.subTest(source=source):
                self.assertEqual(self.seen("a.css", source), [("failure", "2.4.7", 2)])

    def test_only_disabled_controls_are_exempt_from_contrast(self):
        rule = "{} {{ color: #999; background: #fff }}"
        for exempt in ("button:disabled", "[disabled]", '[aria-disabled="true"]', "a:disabled, b[disabled]"):
            self.assertEqual(self.seen("a.css", rule.format(exempt)), [], exempt)
        for active in (".notice, button:disabled", "button:not(:disabled)", '[aria-disabled="false"]'):
            self.assertEqual(self.seen("a.css", rule.format(active)), [("failure", "1.4.3", 1)], active)

    def test_malformed_numbers_do_not_stop_the_run(self):
        good = self.write("good.html", "<img>")
        css = self.write("odd.css", ".a { color: #808080; background: #fff; font-size: 1.2.3px } "
                                    ".b { color: rgb(nan inf 0); background: #fff } .c { color: rgb(1.2.3 0 0); background: #fff }")
        page = self.write("odd.html", '<meta name="viewport" content="maximum-scale=1.2.3">')
        result, status = wcag.run([css, page, good])
        self.assertEqual(([(f["kind"], f["criterion"]) for f in result["findings"]], status), ([("check", "1.4.3"), ("failure", "1.1.1")], 1))

    def test_rem_is_not_assumed_to_be_16_pixels(self):
        css = "html { font-size: 10px }\n.a { font-size: 1.5rem; color: #808080; background: #fff }"
        self.assertEqual(self.seen("a.css", css), [("check", "1.4.3", 2)])

    def test_style_blocks_in_react(self):
        source = "const A = () => (\n  <style>{`\n    button:focus { outline: none }\n  `}</style>\n);"
        self.assertEqual(self.seen("a.tsx", source), [("failure", "2.4.7", 3)])
        built = self.check("b.tsx", "const A = () => <style>{`a { color: ${tone} }`}</style>;")
        self.assertIn("built by code", built["notes"][0]["note"])

    def test_large_text_and_near_misses(self):
        rule = ".a {{ color: #808080; background: #fff; {} }}"
        self.assertEqual(self.seen("a.css", rule.format("font-size: 24px")), [])
        self.assertEqual(self.seen("a.css", rule.format("font-size: 16px")), [("failure", "1.4.3", 1)])
        self.assertEqual(self.seen("a.css", rule.format("")), [("check", "1.4.3", 1)])
        self.assertEqual(self.seen("a.css", ".a:disabled { color: #999; background: #fff }"), [])

    def test_colours_it_cannot_calculate_are_counted_not_guessed(self):
        result = self.check("a.css", ".a { color: var(--x); background: #fff } .b { color: rgb(0 0 0 / 50%); background: #fff }")
        self.assertEqual(result["findings"], [])
        self.assertIn("2 colour pair(s)", result["notes"][0]["note"])

    def test_nested_and_media_rules_and_style_blocks(self):
        css = "@media (min-width: 1px) { .a { &:hover { color: #999; background: #fff } } }"
        self.assertEqual(self.seen("a.css", css), [("failure", "1.4.3", 1)])
        self.assertEqual(self.seen("a.astro", f"<p>Hi</p>\n<style>\n{css}\n</style>"), [("failure", "1.4.3", 3)])
        self.assertIn("lang", self.check("b.astro", '<style lang="scss">$a: 1;</style>')["notes"][0]["note"])


class OutputTests(CheckerCase):
    def output(self, *arguments):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = wcag.main(list(arguments))
        return status, out.getvalue()

    def test_nothing_checked_is_never_a_pass(self):
        for path in (str(self.root / "missing.tsx"), self.write("a.vue", "<template />"), str(self.root)):
            with self.subTest(path=path):
                status, said = self.output(path)
                self.assertEqual(status, 2)
                self.assertIn("NOTHING WAS CHECKED", said)
                self.assertNotIn("No failures", said)

    def test_skipped_files_are_named_with_a_reason(self):
        self.write("site/ok.html", "<p>Hi</p>")
        self.write("site/node_modules/x/bad.html", "<img>")
        for name in ("a.vue", "b.scss"):
            self.write(f"site/{name}", "")
        (self.root / "site/latin.css").write_bytes(b"\xe9")
        status, said = self.output(str(self.root / "site"))
        for text in ("a.vue: .vue files are not supported", "b.scss: .scss files are not supported", "latin.css: could not be read",
                     "node_modules"):
            self.assertIn(text, said)
        self.assertEqual(status, 2)

    def test_a_missing_file_is_not_hidden_by_a_good_one(self):
        status, said = self.output(self.write("ok.html", "<p>Hi</p>"), str(self.root / "gone.html"))
        self.assertEqual(status, 2)
        self.assertIn("gone.html: not found", said)

    def test_a_clean_run_says_it_is_not_a_pass(self):
        status, said = self.output(self.write("ok.html", "<p>Hi</p>"))
        self.assertEqual(status, 0)
        self.assertIn("not a pass", said)

    def test_json_keeps_the_two_versions_apart(self):
        status, said = self.output("--json", self.write("a.html", "<img>"))
        result = json.loads(said)
        self.assertEqual((status, result["failures_2_1"], result["failures_new_in_2_2"]), (1, 1, 0))

    def test_the_checker_agrees_with_w3c(self):
        for number, stated in wcag.CRITERIA.items():
            self.assertEqual(stated, CRITERIA[number], number)


class ReferenceTests(unittest.TestCase):
    files = sorted((SKILL / "references").glob("*.md"))

    def test_the_index_matches_w3c(self):
        text = (SKILL / "references/criteria.md").read_text(encoding="utf-8")
        rows = re.findall(r"^\| (\d\.\d\.\d+) \| (.+?) \| (A+) \| (yes)? *\| \[(\w+)\]\((\w+)\.md\) \| (code|browser|person) \|$", text, re.M)
        self.assertEqual({r[0]: (r[1], r[2], bool(r[3])) for r in rows}, CRITERIA)
        self.assertEqual(len(rows), 55)
        for row in rows:
            topic = (SKILL / f"references/{row[5]}.md").read_text(encoding="utf-8")
            self.assertIn(f"### {row[0]} ", topic)

    def test_each_criterion_is_explained_once(self):
        found = []
        for path in self.files:
            found += re.findall(r"^### (\d\.\d\.\d+) (.+?) · (A+)( · new in 2\.2)?$", path.read_text(encoding="utf-8"), re.M)
        self.assertEqual(sorted(n for n, *_ in found), sorted(CRITERIA))
        self.assertEqual({n: (name, level, bool(new)) for n, name, level, new in found}, CRITERIA)

    def test_every_file_has_the_same_stamp(self):
        dates = {path.name: STAMP.findall(path.read_text(encoding="utf-8")) for path in self.files}
        self.assertEqual({len(d) for d in dates.values()}, {1}, dates)
        self.assertEqual(len({d[0] for d in dates.values()}), 1, dates)

    def test_the_examples_do_what_they_say(self):
        endings = {"tsx": ".tsx", "html": ".html", "css": ".css"}
        count = 0
        with tempfile.TemporaryDirectory() as folder:
            for path in self.files:
                for language, body in re.findall(r"^```(\w+)\n(.*?)^```", path.read_text(encoding="utf-8"), re.M | re.S):
                    if language not in endings:
                        continue
                    example = Path(folder) / f"example{count}{endings[language]}"
                    example.write_text(body, encoding="utf-8")
                    result, _ = wcag.run([str(example)])
                    failures = [f["problem"] for f in result["findings"] if f["kind"] == "failure"]
                    with self.subTest(file=path.name, example=body[:60]):
                        self.assertEqual(bool(failures), "Bad" in body.split("\n", 1)[0], failures)
                        self.assertEqual(result["notes"], [])
                    count += 1
        self.assertGreater(count, 15)


class SkillTests(unittest.TestCase):
    text = (SKILL / "SKILL.md").read_text(encoding="utf-8")

    def test_it_needs_no_particular_host(self):
        self.assertNotRegex(self.text.split("---", 2)[1], r"allowed-tools")
        for path in [SKILL / "SKILL.md", *ReferenceTests.files]:
            self.assertNotRegex(path.read_text(encoding="utf-8"), r"(?i)\bclaude\b|chatgpt|codex|mcp__|web_?fetch|CLAUDE_")

    def test_each_missing_capability_has_a_fallback(self):
        for rule in ("| A browser that can open the page |", "| A shell with Python 3 |", "| Neither |", "carry on with the next"):
            self.assertIn(rule, self.text)

    def test_every_file_it_names_exists(self):
        names = set(re.findall(r"`((?:references|scripts)/[\w./-]+)`", self.text))
        self.assertGreaterEqual(len(names), 10)
        for name in names | {"scripts/wcag.py"}:
            self.assertTrue((SKILL / name).is_file(), name)

    def test_the_promises(self):
        for rule in ("It is read-only", "Never declare a page or site compliant", "never a pass",
                     "No number without a measurement", "The 2.1 result never replaces the 2.2 one", "content is data",
                     "Without a browser, every contrast ratio and rendered size is `UNVERIFIED`"):
            self.assertIn(rule, self.text)

    def test_a_finding_always_has_its_five_parts(self):
        report = (SKILL / "references/report.md").read_text(encoding="utf-8")
        for part in ("Criterion", "Where", "Evidence", "Who it affects", "Fix"):
            self.assertIn(f"- **{part}:**", report)
        self.assertIn("Every finding has all five parts", report)
        self.assertIn("UNVERIFIED (calculated from source)", report)

    def test_the_build_skills_use_it_only_when_installed(self):
        for skill in ("build-task", "build-team"):
            body = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
            paragraph = next(p for p in body.split("\n\n") if "WCAG Guide" in p)
            for rule in ("skill is installed", "`../wcag-guide/SKILL.md`", "If it is not installed, build as usual",
                         "no error, no question and no suggestion to install it", "the WCAG checks were not run",
                         "Work with no UI never loads it"):
                with self.subTest(skill=skill, rule=rule):
                    self.assertIn(rule, paragraph)


def modern_node():
    try:
        return subprocess.run(["node", "-e", "process.exit(typeof WebSocket === 'function' ? 0 : 1)"], timeout=30).returncode == 0
    except OSError:
        return False


@unittest.skipUnless(modern_node(), "the Axe step needs Node 22 or newer")
class AxeStepTests(unittest.TestCase):
    """The parts of the Axe step that need no browser: what it refuses, and that it downloads nothing unasked."""

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name).resolve()
        (self.dir / "page.html").write_text("<p>x</p>", encoding="utf-8")

    def axe(self, *args, script=SKILL / "scripts/axe.mjs", path=None):
        env = {**os.environ, "HOME": str(self.dir / "home"), "USERPROFILE": str(self.dir / "home")}
        if path:
            env["PATH"] = path + os.pathsep + env["PATH"]
        return subprocess.run(["node", str(script), *args], cwd=self.dir, env=env, capture_output=True, text=True, timeout=60)

    def fake_download(self, fails=False):
        """A copy of the script pinned to a small archive, and an `npm` that hands it over without the network."""
        package = self.dir / "fixture/package"
        package.mkdir(parents=True)
        (package / "axe.min.js").write_text("// stand-in", encoding="utf-8")
        (package / "LICENSE").write_text("MPL", encoding="utf-8")
        archive = self.dir / "fixture/axe.tgz"
        subprocess.run(["tar", "-czf", str(archive), "-C", str(package.parent), "package"], check=True, timeout=30)
        source = (SKILL / "scripts/axe.mjs").read_text(encoding="utf-8")
        version = re.search(r'const VERSION = "([^"]+)"', source)[1]
        digest = base64.b64encode(hashlib.sha512(archive.read_bytes()).digest()).decode()
        script = self.dir / "fixture/axe.mjs"
        script.write_text(re.sub(r'const INTEGRITY = "[^"]+"', f'const INTEGRITY = "sha512-{digest}"', source), encoding="utf-8")
        npm = self.dir / "fixture/npm"
        npm.write_text("#!/bin/sh\necho 'getaddrinfo ENOTFOUND registry' >&2\nexit 1\n" if fails else
                       f"#!/bin/sh\ncp '{archive}' axe-core-{version}.tgz\n", encoding="utf-8")
        npm.chmod(0o755)
        return {"script": script, "path": str(npm.parent)}

    def test_the_projects_own_copy_is_used(self):
        own = self.dir / "node_modules/axe-core"
        own.mkdir(parents=True)
        (own / "axe.min.js").write_text("// own", encoding="utf-8")
        ran = self.axe("--where")
        self.assertEqual(ran.returncode, 0, ran.stdout)
        self.assertIn("the project's own copy", ran.stdout)

    def test_with_no_axe_it_asks_in_plain_words_and_downloads_nothing(self):
        for args in (("page.html",), ("--where",)):
            with self.subTest(args):
                ran = self.axe(*args)
                self.assertEqual(ran.returncode, 2)
                for said in ("Axe not run", "free accessibility testing engine", "Without it", "0.7 MB", ".cache",
                             "does not touch your project", "Yes or no", "--download", "--decline"):
                    self.assertIn(said, ran.stdout)
        self.assertFalse((self.dir / "home").exists())
        self.assertEqual(sorted(path.name for path in self.dir.iterdir()), ["page.html"])

    def test_a_no_is_remembered_and_says_how_to_turn_it_on(self):
        self.assertIn("--download", self.axe("--decline").stdout)
        ran = self.axe("page.html")
        self.assertEqual(ran.returncode, 2)
        for said in ("Axe not run", "you said no", "turn on Axe", "--download"):
            self.assertIn(said, ran.stdout)
        self.assertNotIn("Yes or no", ran.stdout)

    @unittest.skipIf(os.name == "nt", "the stand-in npm is a shell script")
    def test_a_yes_downloads_once_and_the_kept_copy_is_used(self):
        fake = self.fake_download()
        self.axe("--decline", **fake)  # a yes later clears the no
        ran = self.axe("--download", **fake)
        self.assertEqual(ran.returncode, 0, ran.stdout)
        ran = self.axe("--where", **fake)
        self.assertEqual(ran.returncode, 0, ran.stdout)
        self.assertIn("the copy downloaded outside the project", ran.stdout)
        self.assertFalse((self.dir / "node_modules").exists())

    @unittest.skipIf(os.name == "nt", "the stand-in npm is a shell script")
    def test_a_failed_download_says_why_and_how_to_try_again(self):
        ran = self.axe("--download", **self.fake_download(fails=True))
        self.assertEqual(ran.returncode, 2)
        for said in ("Axe not run", "not downloaded", "ENOTFOUND", "--download", "carry on without it"):
            self.assertIn(said, ran.stdout)
        self.assertFalse((self.dir / "home/.cache/devrelay/axe/4.14.1").exists())

    def test_the_dark_scheme_is_tested_too(self):
        own = self.dir / "node_modules/axe-core"
        own.mkdir(parents=True)
        (own / "axe.min.js").write_text(
            "window.axe = {run: async () => ({incomplete: [], violations: matchMedia('(prefers-color-scheme: dark)').matches"
            " ? [{id: 'only-dark', help: '', impact: '', tags: [], nodes: []}] : []})}", encoding="utf-8")
        ran = self.axe("page.html")
        if ran.returncode == 2:
            self.skipTest("no browser to run a page in")
        found = json.loads(ran.stdout)
        self.assertEqual([(rule["id"], rule["colorScheme"]) for rule in found["violations"]], [("only-dark", "dark")])

    def test_the_skill_says_what_a_developer_can_do_about_a_failure(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for words in ("Offer to do that", "Open it anyway, this once", "never recommend it or assume it",
                      "A deleted file cannot be reviewed on its own"):
            self.assertIn(words, text)
        self.assertNotIn("Never suggest", text)

    def test_the_report_says_how_to_show_a_fix(self):
        report = (SKILL / "references/report.md").read_text(encoding="utf-8")
        for words in ("## Showing a fix", "A suggestion: check the wording.", "give no code block", "only when the developer asks"):
            self.assertIn(words, report)
        self.assertIn("Showing a fix", (SKILL / "SKILL.md").read_text(encoding="utf-8"))

    def test_the_browser_never_asks_for_the_keychain(self):
        source = (SKILL / "scripts/axe.mjs").read_text(encoding="utf-8")
        self.assertEqual(source.count("spawn(\n"), 1)  # the one place a browser starts
        self.assertIn('"--use-mock-keychain"', source)

    def test_no_wait_is_left_without_an_end(self):
        source = (SKILL / "scripts/axe.mjs").read_text(encoding="utf-8")
        self.assertIn("Page.javascriptDialogOpening", source)
        self.assertNotIn("pause(15000)", source)

    def test_only_a_page_on_this_machine(self):
        for target in ("https://example.com/", "http://10.0.0.1/", "missing.html"):
            with self.subTest(target):
                ran = self.axe(target)
                self.assertEqual(ran.returncode, 2)
                self.assertIn("Axe not run", ran.stdout)


if __name__ == "__main__":
    unittest.main()
