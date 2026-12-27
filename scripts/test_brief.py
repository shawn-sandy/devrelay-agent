"""Tests for the implementation-brief checker, renderer and HTML view."""
import contextlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from validate_marketplace import ROOT

SKILL = ROOT / "plugins/devrelay/skills/implementation-brief"
BLUEPRINT = ROOT / "plugins/devrelay/skills/implementation-blueprint"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


brief = load("brief", SKILL / "scripts/brief.py")
SHELL = (SKILL / "assets/brief.html").read_text(encoding="utf-8")

SAMPLE = """---
status: in-progress
created: 2026-12-20
---

# Implementation brief: Dialog restores focus

**Goal:** Closing the dialog returns focus to the button that opened it.

**Scope:**
- Restore focus on close.
- Keep the public API unchanged.

**Constraints:** No new dependencies. Non-goal: restyling the dialog.

**Acceptance criteria:**
- [x] Closing with Escape returns focus to the opener.
- [x] Closing with the close button returns focus to the opener.
- [ ] A dialog opened from a menu item returns focus to the menu.
- [ ] `npm test` exits 0.

**Delivery:** Working changes with test output.

**Approval:** Approved 2026-12-20.
"""


def without(label):
    return re.sub(r"^\*\*" + label + r":\*\*.*?(?=^\*\*|\Z)", "", SAMPLE, flags=re.S | re.M)


CASES = {
    "valid": (SAMPLE, []),
    "no-goal": (without("Goal"), ["goal"]),
    "no-scope": (without("Scope"), ["scope"]),
    "no-criteria": (without("Acceptance criteria"), ["criteria"]),
    "bad-status": (SAMPLE.replace("in-progress", "started"), ["status"]),
    "done-open": (SAMPLE.replace("in-progress", "done"), ["done-open"]),
    "no-title": (SAMPLE.replace("# Implementation brief: Dialog restores focus", ""), ["title"]),
    "plain-bullets": (re.sub(r"\[[ x]\] ", "", SAMPLE), []),
    "bom": ("\ufeff" + SAMPLE.replace("in-progress", "done"), ["done-open"]),
    "combined": (re.sub(r"\*\*Goal:\*\*(.*?)\*\*Scope:\*\*", r"**Goal and Scope:**\1", SAMPLE, flags=re.S), []),
    "no-front-matter": (SAMPLE.split("---\n\n", 1)[1], []),
    "ticked": (SAMPLE.replace("[ ]", "[x]"), []),
    "ticked-nested-open": (SAMPLE.replace("[ ]", "[x]").replace("- [x] `npm", "  - [ ] sub\n- [x] `npm"), []),
    "ticked-fenced-example": (SAMPLE.replace("[ ]", "[x]").replace("- [x] `npm", "  ```\n  - [ ] example\n  ```\n- [x] `npm"), []),
    "ticked-unclosed-fence": (SAMPLE.replace("[ ]", "[x]").replace("- [x] `npm", "  ```\n  - [ ] sub\n- [x] `npm"), []),
    "ticked-approved": (SAMPLE.replace("[ ]", "[x]").replace("in-progress", "approved"), []),
    "ticked-done": (SAMPLE.replace("[ ]", "[x]").replace("in-progress", "done"), []),
    "ticked-draft": (SAMPLE.replace("[ ]", "[x]").replace("in-progress", "draft"), []),
}


def padded(lines):
    """SAMPLE with note lines added at the end so it is exactly this many lines long."""
    base = SAMPLE.count("\n")
    return SAMPLE + "".join(f"Note {i}.\n" for i in range(lines - base))


def with_scope(count, marker="- ", extra=""):
    items = "".join(f"{marker}Deliverable {i}.\n{extra}" for i in range(count))
    return re.sub(r"(\*\*Scope:\*\*\n).*?(?=\n\*\*Constraints)", lambda m: m[1] + items, SAMPLE, flags=re.S)


def with_criteria(count):
    items = "".join(f"- [ ] Check {i}.\n" for i in range(count))
    return re.sub(r"(\*\*Acceptance criteria:\*\*\n).*?(?=\n\*\*Delivery)", lambda m: m[1] + items, SAMPLE, flags=re.S)


# name: (text, expected size warning). Warnings never count as errors, so CASES gives them an empty error list.
SIZE_CASES = {
    "lines-at-limit": (padded(200), False),
    "lines-over-limit": (padded(201), True),
    "scope-at-limit": (with_scope(5), False),
    "scope-over-limit": (with_scope(6), True),
    "scope-plus-markers": (with_scope(6, "+ "), True),
    "scope-indented": (with_scope(6, "  - "), True),
    "scope-nested-not-counted": (with_scope(5, "- ", "  - Sub-point.\n"), False),
    "scope-fenced-example": (with_scope(1) .replace("- Deliverable 0.\n", "- Deliverable 0.\n```\n" + "- example\n" * 6 + "```\n"), False),
    "criteria-at-limit": (with_criteria(6), False),
    "criteria-over-limit": (with_criteria(7), True),
    "sample": (SAMPLE, False),
}
CASES["verification"] = (SAMPLE.replace("**Delivery:**", "**Verification:**\n\n1. Open it.\n2. Close it.\n\nRan: both; focus returned.\n\n**Delivery:**"), [])
CASES.update({name: (text, []) for name, (text, _) in SIZE_CASES.items()})


def codes(issues):
    return [code for level, code, _ in issues if level == "error"]


class CheckTests(unittest.TestCase):
    def test_cases(self):
        for name, (text, expected) in CASES.items():
            with self.subTest(case=name):
                self.assertEqual(codes(brief.check(brief.parse(text))), expected)

    def test_all_ticked_but_not_done_warns(self):
        for name in ("valid", "ticked-nested-open", "ticked-fenced-example", "ticked-unclosed-fence", "ticked", "ticked-approved", "ticked-done", "ticked-draft"):
            with self.subTest(case=name):
                found = [level for level, code, _ in brief.check(brief.parse(CASES[name][0])) if code == "ticked-not-done"]
                self.assertEqual(found, ["warning"] if name in ("ticked", "ticked-approved", "ticked-fenced-example") else [])

    def test_size_limit_warns_only_when_crossed(self):
        for name, (text, flagged) in SIZE_CASES.items():
            with self.subTest(case=name):
                found = [m for level, code, m in brief.check(brief.parse(text)) if (level, code) == ("warning", "oversized")]
                self.assertEqual(bool(found), flagged)

    def test_size_warning_gives_the_reason_and_the_blueprint_offer(self):
        reasons = {"lines-over-limit": "201 lines", "scope-over-limit": "6 scope items", "criteria-over-limit": "7 build checks"}
        for name, reason in reasons.items():
            with self.subTest(case=name):
                (message,) = [m for _, c, m in brief.check(brief.parse(SIZE_CASES[name][0])) if c == "oversized"]
                self.assertIn(reason, message)
                self.assertIn("blueprint", message)
                self.assertNotIn("\n", message)

    def test_limits_are_named_values(self):
        self.assertEqual((brief.MAX_LINES, brief.MAX_SCOPE_ITEMS, brief.MAX_CRITERIA), (200, 5, 6))

    def test_oversized_brief_still_passes_check(self):
        with tempfile.TemporaryDirectory() as folder:
            md = Path(folder) / "big-brief.md"
            md.write_text(SIZE_CASES["scope-over-limit"][0], encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                code = brief.main(["check", str(md)])
        self.assertEqual(code, 0)
        self.assertIn("warning: ", err.getvalue())
        self.assertIn("[oversized]", err.getvalue())

    def test_missing_section_is_named(self):
        message = {c: m for _, c, m in brief.check(brief.parse(CASES["no-goal"][0]))}["goal"]
        self.assertIn("Goal", message)
        message = {c: m for _, c, m in brief.check(brief.parse(CASES["no-criteria"][0]))}["criteria"]
        self.assertIn("Acceptance criteria", message)

    def test_progress_matches_ticks(self):
        progress = brief.progress(brief.parse(SAMPLE))
        self.assertEqual((progress["percent"], progress["criteria"], progress["status"]),
                         (50, {"done": 2, "total": 4}, "in-progress"))
        self.assertEqual(brief.progress(brief.parse(CASES["plain-bullets"][0]))["percent"], 0)
        self.assertEqual(brief.progress(brief.parse(SAMPLE.replace("[ ]", "[x]")))["percent"], 100)
        self.assertEqual(brief.progress(brief.parse(CASES["no-front-matter"][0]))["status"], "draft")

    def test_sections_are_parsed_whole(self):
        spec = brief.parse(SAMPLE)
        self.assertEqual(spec["title"], "Dialog restores focus")
        self.assertIn("Keep the public API unchanged.", spec["sections"]["scope"])
        self.assertIn("Non-goal", spec["sections"]["constraints"])
        self.assertEqual(len(spec["criteria"]), 4)

    def test_code_fence_is_not_read_as_a_label(self):
        text = SAMPLE.replace("- Restore focus on close.", "```\n**Goal:** fake\n```\n- Restore focus on close.")
        self.assertIn("fake", brief.parse(text)["sections"]["scope"])
        self.assertNotIn("fake", brief.parse(text)["sections"]["goal"])


class RenderTests(unittest.TestCase):
    def test_shell_is_in_step_with_the_blueprint_shell(self):
        self.assertEqual(SHELL, brief.build_shell())

    def test_shell_loads_nothing_from_the_network(self):
        self.assertEqual(SHELL.count(brief.blueprint.PLACEHOLDER), 1)
        for pattern in (r"<(?:link|img|script|iframe|source)\b[^>]*\b(?:src|href)=[\"']?(?:https?:)?//", r"@import",
                        r"url\(", r"\bfetch\(", r"XMLHttpRequest", r"WebSocket", r"sendBeacon"):
            with self.subTest(pattern=pattern):
                self.assertIsNone(re.search(pattern, SHELL))
        self.assertIn('<meta name="blueprint-path" content="__BLUEPRINT_PATH__">', SHELL)

    def test_embed_escapes_and_round_trips(self):
        text = SAMPLE + "\nSneaky </script><!-- end\n"
        html = brief.embed(text, SHELL)
        body = re.search(r'<script type="text/markdown" id="blueprint-spec">(.*?)</script>', html, re.S)[1]
        self.assertNotIn("</script", body.lower())
        self.assertEqual(re.sub(r"<\\(\\*)(/script|!--)", r"<\1\2", body, flags=re.I).lstrip("\n"), text.lstrip("\n"))

    def test_cli(self):
        with tempfile.TemporaryDirectory() as folder:
            md = Path(folder) / "a-brief.md"
            md.write_text(SAMPLE, encoding="utf-8")
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                self.assertEqual(brief.main(["check", str(md)]), 0)
                self.assertEqual(json.loads(self.run_cli(["status", str(md)]))["percent"], 50)
                self.assertEqual(brief.main(["render", str(md)]), 0)
            html = md.with_suffix(".html").read_text(encoding="utf-8")
            self.assertIn("Closing with Escape returns focus", html)
            self.assertEqual(md.read_text(encoding="utf-8"), SAMPLE)
            md.write_text(CASES["no-goal"][0], encoding="utf-8")
            md.with_suffix(".html").unlink()
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                self.assertEqual(brief.main(["check", str(md)]), 1)
                self.assertEqual(brief.main(["render", str(md)]), 1)
            self.assertIn("Goal", err.getvalue())
            self.assertFalse(md.with_suffix(".html").exists())

    def run_cli(self, argv):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            brief.main(argv)
        return buffer.getvalue()


@unittest.skipUnless(shutil.which("node"), "node is not installed; the browser parity check needs it")
class BrowserParityTests(unittest.TestCase):
    def test_view_matches_python(self):
        core = re.search(r'<script id="blueprint-core">(.*?)</script>', SHELL, re.S)[1]
        view = re.search(r'<script id="brief-view">(.*?)</script>', SHELL, re.S)[1]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "parity.cjs"
            script.write_text(core + "\n" + view +
                              "\nconst cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                              "const out = {};\n"
                              "for (const [k, t] of Object.entries(cases)) { const s = BriefCore.parse(t);"
                              " out[k] = { issues: BriefCore.check(s).map(i => [i.level, i.code, i.message]),"
                              " progress: BriefCore.progress(s), sections: s.sections, title: s.title }; }\n"
                              "process.stdout.write(JSON.stringify(out));\n", encoding="utf-8")
            texts = {name: text for name, (text, _) in CASES.items()}
            result = subprocess.run(["node", str(script)], input=json.dumps(texts), capture_output=True,
                                    text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        browser = json.loads(result.stdout)
        for name, text in texts.items():
            with self.subTest(case=name):
                spec = brief.parse(text)
                self.assertEqual([list(i) for i in brief.check(spec)], browser[name]["issues"])
                self.assertEqual(brief.progress(spec), browser[name]["progress"])
                self.assertEqual(spec["sections"], browser[name]["sections"])
                self.assertEqual(spec["title"], browser[name]["title"])


@unittest.skipUnless(shutil.which("node"), "node is not installed; the build prompt check needs it")
class BuildPromptTests(unittest.TestCase):
    def prompts(self, cases):
        core = re.search(r'<script id="blueprint-core">(.*?)</script>', SHELL, re.S)[1]
        view = re.search(r'<script id="brief-view">(.*?)</script>', SHELL, re.S)[1]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "prompt.cjs"
            script.write_text(core + "\n" + view +
                              "\nconst cases = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                              "const out = {};\n"
                              "for (const [k, [t, p, r = '', b = '']] of Object.entries(cases)) out[k] = BriefCore.buildPrompt(BriefCore.parse(t), p, r, b);\n"
                              "process.stdout.write(JSON.stringify(out));\n", encoding="utf-8")
            result = subprocess.run(["node", str(script)], input=json.dumps(cases), capture_output=True,
                                    text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def run_core(self, expression, value):
        """The value of a BriefCore expression, with `input` holding this value."""
        core = re.search(r'<script id="blueprint-core">(.*?)</script>', SHELL, re.S)[1]
        view = re.search(r'<script id="brief-view">(.*?)</script>', SHELL, re.S)[1]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "core.cjs"
            script.write_text(core + "\n" + view + "\nconst input = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                              f"process.stdout.write(JSON.stringify({expression}));\n", encoding="utf-8")
            result = subprocess.run(["node", str(script)], input=json.dumps(value), capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_prompt_names_the_repository_when_known(self):
        path = "docs/devrelay/2026-12-20-dialog-brief.md"
        out = self.prompts({
            "repo": [SAMPLE, path, "octo/app"],
            "no-repo": [SAMPLE, path, ""],
        })
        self.assertIn("\nRepository: octo/app.\n", out["repo"])
        self.assertNotIn("Repository:", out["no-repo"])

    def test_cli_fingerprint_matches_what_the_merge_reminder_compares(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "x-brief.md"
            path.write_text(SAMPLE, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(brief.main(["fingerprint", str(path)]), 0)
        self.assertEqual(out.getvalue().strip(), brief.blueprint.fingerprint(SAMPLE))

    def test_prompt_asks_for_the_page_only_when_there_is_one(self):
        paged = SAMPLE.replace("---\n", "---\nartifact: slug-1\n", 1)
        path = "docs/devrelay/2026-12-20-dialog-brief.md"
        out = self.prompts({"page": [paged, path], "none": [SAMPLE, path]})
        self.assertIn("references/delivery.md", out["page"])
        self.assertNotIn("slug-1", out["page"])
        self.assertNotIn("delivery.md", out["none"])

    def test_prompt_asks_for_the_walk_only_when_there_is_one(self):
        path = "docs/devrelay/2026-12-20-dialog-brief.md"
        walked = SAMPLE.replace("**Delivery:**", "**Verification:** Open and close the dialog.\n\n**Delivery:**")
        out = self.prompts({"walk": [walked, path], "none": [SAMPLE, path]})
        self.assertIn("walk under Verification once", out["walk"])
        self.assertNotIn("Verification", out["none"])

    def test_prompt_with_a_known_path_is_unchanged_word_for_word(self):
        path = "docs/devrelay/2026-12-20-dialog-brief.md"
        text = SAMPLE.replace("**Delivery:**", "**Verification:** Open and close it.\n\n**Delivery:**").replace("---\n", "---\nartifact: slug-1\n", 1)
        before = """Build the implementation brief at `docs/devrelay/2026-12-20-dialog-brief.md`: "Dialog restores focus".
Repository: octo/app.
Goal: Closing the dialog returns focus to the button that opened it.
Read it all first; it is the working contract.
%sImplement within scope and test against the acceptance criteria. Set `status: in-progress` when you start, and tick a criterion (`- [x]`) in the markdown only after it passes.
Run every check yourself. Leave one you cannot finish open, with an indented `Blocked:` line: what you tried, what stopped it. `After release:` checks wait.
Then do the walk under Verification once, and add a `Ran:` line there saying what you ran and what you saw.
Keep its published page (`artifact:` in the front matter) in step: after every tick and status change, republish it as the implementation-brief skill's references/delivery.md says.
Stop before committing, pushing or merging, and report what passed and what did not."""
        out = self.prompts({"open": [text, path, "octo/app"], "draft": [text.replace("in-progress", "draft"), path, "octo/app"]})
        self.assertEqual(out["open"], before % "")
        self.assertEqual(out["draft"], before % "It is still a draft: summarize it and get my approval before changing any code.\n")

    def test_prompt_names_the_branch_only_when_the_default_branch_lacks_the_brief(self):
        def git(folder, *args):
            subprocess.run(["git", "-C", str(folder), "-c", "user.name=t", "-c", "user.email=t@example.com", *args], check=True, capture_output=True)

        def shown(md):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(brief.main(["render", str(md)]), 0)
            return re.search(r'name="blueprint-branch" content="([^"]*)"', md.with_suffix(".html").read_text(encoding="utf-8"))[1]

        none = "__BLUEPRINT_BRANCH__"
        with tempfile.TemporaryDirectory() as folder:
            origin, repo = Path(folder) / "origin", Path(folder) / "repo"
            (origin / "docs").mkdir(parents=True)
            (origin / "docs/old-brief.md").write_text(SAMPLE, encoding="utf-8")
            git(origin, "init", "-q")
            git(origin, "symbolic-ref", "HEAD", "refs/heads/trunk")  # a default branch that is not called main
            git(origin, "add", ".")
            git(origin, "commit", "-qm", "one")
            git(folder, "clone", "-q", str(origin), str(repo))
            old, new = repo / "docs/old-brief.md", repo / "docs/new-brief.md"
            new.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(shown(new), none)  # on the default branch
            git(repo, "switch", "-qc", "feat/a&b")
            self.assertEqual(shown(new), "feat/a&amp;b")
            self.assertEqual(shown(old), none)  # the default branch has this one
            git(repo, "checkout", "-q", "--detach")
            self.assertEqual(shown(new), none)
            outside = Path(folder) / "draft-brief.md"
            outside.write_text(SAMPLE, encoding="utf-8")
            self.assertEqual(shown(outside), none)
        path = "docs/new-brief.md"
        out = self.prompts({"branch": [SAMPLE, path, "octo/app", "feat/x"], "plain": [SAMPLE, path, "octo/app"], "no-path": [SAMPLE, "", "octo/app", "feat/x"]})
        line = "Branch: `feat/x`. The brief is not on the default branch yet, so switch to this one before you look for it, and build there.\n"
        self.assertIn("Repository: octo/app.\n" + line, out["branch"])
        self.assertEqual(out["branch"].replace(line, ""), out["plain"])
        self.assertNotIn("Branch:", out["no-path"])

    def test_a_branch_name_cannot_pull_the_brief_into_the_page_as_html(self):
        tag = '<meta name="blueprint-branch" content="__BLUEPRINT_BRANCH__">'
        text = SAMPLE + '\n"><img src=x onerror=alert(1)>\n' + tag + "\n"
        for branch in (*(f"feat/__BLUEPRINT_{name}__" for name in ("SPEC", "PATH", "REPO", "BRANCH")), "feat/x"):
            with self.subTest(branch=branch):
                page = brief.embed(text, SHELL, "__BLUEPRINT_BRANCH__", "octo/app", branch)
                head, rest = page.split('<script type="text/markdown" id="blueprint-spec">')
                self.assertIn(f'<meta name="blueprint-branch" content="{branch}">', head)
                self.assertIn('<meta name="blueprint-path" content="__BLUEPRINT_BRANCH__">', head)
                self.assertNotIn("onerror", head)
                self.assertTrue(rest.startswith(text))

    def test_render_warns_when_it_leaves_the_prompt_out(self):
        ticked = SAMPLE.replace("[ ]", "[x]")
        with tempfile.TemporaryDirectory() as folder:
            md = Path(folder) / "x-brief.md"
            for status in ("draft", "approved", "in-progress", "built", "done"):
                with self.subTest(status=status):
                    closed = status in ("built", "done")
                    md.write_text((ticked if closed else SAMPLE.replace("[x]", "[ ]")).replace("in-progress", status), encoding="utf-8")
                    err = io.StringIO()
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                        self.assertEqual(brief.main(["render", str(md)]), 0)
                    self.assertEqual(f"no build prompt, because the brief is {status} [no-prompt]" in err.getvalue(), closed)
                    self.assertEqual("[no-prompt]" in err.getvalue(), closed)

    def test_a_brief_without_a_path_is_copied_whole_with_its_prompt(self):
        text = (SAMPLE.replace("in-progress", "draft").replace("[x]", "[ ]")
                .replace("**Delivery:** ", "**Delivery:**\n\n```html\n<script>go()</script><!-- x -->\n```\n\n````md\n```\ninner\n```\n````\n\n"))
        with tempfile.TemporaryDirectory() as folder:
            md = Path(folder) / "draft-brief.md"
            md.write_text(text, encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(brief.main(["render", str(md)]), 0)
            html = md.with_suffix(".html").read_text(encoding="utf-8")
        self.assertIn('name="blueprint-path" content="__BLUEPRINT_PATH__"', html)
        # What the page reads back from its own embedded copy.
        body = re.search(r'<script type="text/markdown" id="blueprint-spec">(.*?)</script>', html, re.S)[1]
        shown = re.sub(r"<\\(\\*)(/script|!--)", r"<\1\2", body, flags=re.I)
        out = self.prompts({"draft": [shown, ""]})["draft"]
        self.assertIsNotNone(out)
        copied = self.run_core("BriefCore.withBrief(...input)", [out, shown])
        self.assertIn("get my approval before changing any code", copied)
        self.assertTrue(copied.startswith('Build the implementation brief at the end of this prompt: "Dialog restores focus".'))
        self.assertTrue(copied.endswith("\n`````markdown\n" + text + "`````"), copied[-900:])
        self.assertNotIn("**Scope:**", out)
        self.assertNotIn("at ``", out)

    def test_blocks_in_a_checklist_are_lifted_out_whole(self):
        lifted = self.run_core("BlueprintCore.liftBlocks(input)", "- [ ] Run it.\n  ```sh\n  npm test\n    --all\n  ```\n- [ ] Next.\n  ```\n  open\n- [ ] Last.")
        self.assertEqual(lifted["codes"], ["npm test\n  --all"])
        # An unclosed fence hides nothing: every check after it is still listed.
        self.assertEqual(lifted["text"].count("- [ ]"), 3)
        self.assertNotIn("npm", lifted["text"])

    def test_prompt_follows_the_brief(self):
        path = "docs/devrelay/2026-12-20-dialog-brief.md"
        out = self.prompts({
            "ok": [SAMPLE, path],
            "draft": [SAMPLE.replace("in-progress", "draft"), path],
            "done": [SAMPLE.replace("in-progress", "done").replace("[ ]", "[x]"), path],
            "broken": [CASES["no-goal"][0], path],
            "no-path-done": [SAMPLE.replace("in-progress", "done").replace("[ ]", "[x]"), ""],
            "no-path-broken": [CASES["no-goal"][0], ""],
        })
        ok = out["ok"]
        self.assertTrue(ok.startswith(f'Build the implementation brief at `{path}`: "Dialog restores focus".'))
        self.assertIn("Goal: Closing the dialog returns focus to the button that opened it.", ok)
        self.assertIn("working contract", ok)
        self.assertIn("test against the acceptance criteria", ok)
        self.assertIn("only after it passes", ok)
        self.assertTrue(ok.endswith("Stop before committing, pushing or merging, and report what passed and what did not."))
        self.assertNotIn("draft", ok)
        self.assertNotIn("open questions", ok.lower())
        self.assertIn("It is still a draft", out["draft"])
        self.assertIsNone(out["done"])
        self.assertIsNone(out["broken"])
        self.assertIsNone(out["no-path-done"])
        self.assertIsNone(out["no-path-broken"])

    def test_render_records_the_repository_path_only_inside_a_repository(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder) / "repo"
            (repo / ".git").mkdir(parents=True)
            (repo / "docs").mkdir()
            inside, outside = repo / "docs" / "x-brief.md", Path(folder) / "y-brief.md"
            for md in (inside, outside):
                md.write_text(SAMPLE, encoding="utf-8")
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(brief.main(["render", str(md)]), 0)
            self.assertIn('name="blueprint-path" content="docs/x-brief.md"', inside.with_suffix(".html").read_text(encoding="utf-8"))
            self.assertIn('name="blueprint-path" content="__BLUEPRINT_PATH__"', outside.with_suffix(".html").read_text(encoding="utf-8"))

    def test_prose_measure_cap_leaves_cards_full_width(self):
        # Step cards are <li class="card step">; capping every li squeezed them narrower than the other sections.
        for name, shell in (("brief", SHELL), ("blueprint", brief.blueprint.SHELL.read_text(encoding="utf-8"))):
            with self.subTest(view=name):
                rules = re.findall(r"([^{}]+)\{[^}]*max-width:\s*\d+ch", shell)
                self.assertTrue(rules, "no ch-based measure cap found")
                for selector in rules:
                    self.assertIn(":not(.card)", selector, selector.strip())

    def test_long_title_words_cannot_push_the_toggle_off_screen(self):
        # A flex item keeps its longest word's width unless it may shrink (min-width: 0) and break that word.
        for name, shell in (("brief", SHELL), ("blueprint", brief.blueprint.SHELL.read_text(encoding="utf-8"))):
            with self.subTest(view=name):
                rule = re.search(r"\.title-row h1 \{([^}]*)\}", shell)[1]
                self.assertRegex(rule, r"min-width:\s*0\b")
                self.assertRegex(rule, r"overflow-wrap:\s*(anywhere|break-word)")

    def test_views_offer_a_dark_mode_toggle_that_survives_sandboxed_frames(self):
        for name, shell in (("brief", SHELL), ("blueprint", brief.blueprint.SHELL.read_text(encoding="utf-8"))):
            with self.subTest(view=name):
                self.assertIn('id="theme" aria-pressed="false"', shell)
                self.assertIn(":root[data-theme=\"dark\"]", shell)
                # Artifact pages are sandboxed frames where localStorage throws; every access must be guarded.
                self.assertEqual(len(re.findall(r"localStorage\.", shell)),
                                 len(re.findall(r"try \{[^}]*localStorage\.", shell)))

    def test_view_copies_the_prompt_and_hides_download_when_framed(self):
        self.assertIn("copyOn('copy-prompt', known ? prompt : BriefCore.withBrief(prompt, text))", SHELL)
        self.assertIn("document.execCommand('copy')", SHELL)
        self.assertIn("(framed ? '' : '<button type=\"button\" id=\"download\">", SHELL)
        self.assertIn("'__BLUEPRINT' + '_PATH__'", SHELL)


@unittest.skipUnless(shutil.which("node"), "node is not installed; the inline check needs it")
class InlineTests(unittest.TestCase):
    def test_link_destination_is_not_rewritten_by_emphasis(self):
        core = re.search(r'<script id="blueprint-core">(.*?)</script>', SHELL, re.S)[1]
        view = re.search(r'<script id="brief-view">(.*?)</script>', SHELL, re.S)[1]
        cases = ["[spec](https://example.org/?q=**literal**&a=1)", "[**bold** link](https://e.org) and **b**", "`**x**` <b>"]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "inline.cjs"
            script.write_text(core + "\n" + view + "\nconst c = " + json.dumps(cases) +
                              ";process.stdout.write(JSON.stringify(c.map(t => BriefCore.inline(t))));\n", encoding="utf-8")
            result = subprocess.run(["node", str(script)], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        out = json.loads(result.stdout)
        # The view destructures its helpers from BriefCore, so a missing export blanks the whole page.
        self.assertIn("const { esc, inline } = BriefCore;", view)
        self.assertRegex(view, r"return \{[^}]*\besc\b[^}]*\binline\b[^}]*\};")
        self.assertEqual(out[0], '<a href="https://example.org/?q=**literal**&amp;a=1" rel="noopener noreferrer">spec</a>')
        self.assertEqual(out[1], '<a href="https://e.org" rel="noopener noreferrer"><strong>bold</strong> link</a> and <strong>b</strong>')
        self.assertEqual(out[2], "<code>**x**</code> &lt;b&gt;")


class SectionAndFocusTests(unittest.TestCase):
    def test_combined_goal_and_scope_renders_and_is_one_section(self):
        spec = brief.parse(CASES["combined"][0])
        self.assertEqual(brief.check(spec), [])
        self.assertIn("Closing the dialog returns focus", spec["sections"]["goal and scope"])
        self.assertNotIn("goal", spec["sections"])
        self.assertIn("goal and scope", SHELL)

    def test_file_chooser_focus_is_visible_in_the_brief_shell_only(self):
        self.assertIn(".drop:focus-within { outline: 3px solid var(--accent)", SHELL)
        self.assertNotIn(":focus-within", (BLUEPRINT / "assets/blueprint.html").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
