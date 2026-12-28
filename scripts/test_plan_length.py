"""Briefs keep what a builder cannot work out, are trimmed before approval, and get a length reminder that never blocks."""
import contextlib
import io
import re
import shutil
import tempfile
import unittest
from pathlib import Path

import test_developer_handoff as handoff
from test_blueprint import SHELL, blueprint
from test_brief import brief
from test_developer_handoff import BLUEPRINT, BRIEF, SKILLS, as_status
from test_new_records import made, walked

NEW = "2026-12-29"
KEEP = (SKILLS / "implementation-brief/references/what-to-keep.md").read_text(encoding="utf-8")


def draft(text, date=NEW, status="draft"):
    return as_status(made(text.replace("[x]", "[ ]"), date), status)


def sized_to(words):
    """The brief with filler under Constraints, so exactly this many of its words count."""
    fill = words - brief.count_words(brief.parse(NEW_BRIEF))
    assert fill >= 0
    return NEW_BRIEF.replace("**Constraints:**", "**Constraints:**\n" + "word " * fill + "\n", 1)


NEW_BRIEF = walked(draft(BRIEF))
OVER = sized_to(601)
LONG = "word " * 3000
CASES = {
    "at the limit": (sized_to(600), False),
    "over": (OVER, True),
    "over, made earlier": (made(OVER, "2026-12-28"), False),
    "over, no date": (OVER.replace("created:", "made:"), False),
    "over, approved": (OVER.replace("status: draft", "status: approved"), False),
    "code is not counted": (NEW_BRIEF.replace("**Approval:**", f"```text\n{LONG}\n```\n\n**Approval:**", 1), False),
    "developer tasks are not counted": (handoff.with_brief(NEW_BRIEF).replace(handoff.PHONE, LONG), False),
}


class ReminderTests(unittest.TestCase):
    def test_only_a_long_new_draft_is_reminded(self):
        for name, (text, wanted) in CASES.items():
            with self.subTest(case=name):
                found = brief.check(brief.parse(text))
                self.assertEqual([(level, code) for level, code, _ in found if code == "wordy"], [("warning", "wordy")] if wanted else [])
                self.assertEqual([i for i in found if i[0] == "error"], [])

    def test_a_long_brief_still_passes_and_renders(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "a-brief.md"
            path.write_text(OVER, encoding="utf-8")
            for command in ("check", "render"):
                err = io.StringIO()
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                    self.assertEqual(brief.main([command, str(path)]), 0)
                self.assertIn("601 words, limit 600", err.getvalue())

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_page_agrees(self):
        for case, found in handoff.BrowserTests.run_core(self, "brief", "BriefCore", {name: text for name, (text, _) in CASES.items()}).items():
            with self.subTest(case=case):
                self.assertEqual(found["issues"], [list(issue) for issue in brief.check(brief.parse(CASES[case][0]))])

    def test_a_long_blueprint_is_not_reminded(self):
        text = draft(BLUEPRINT).replace("## Objective\n", f"## Objective\n\n{LONG}\n", 1)
        self.assertNotIn("wordy", [code for _, code, _ in blueprint.check(blueprint.parse(text))])


class RuleTests(unittest.TestCase):
    def test_the_same_limit_everywhere(self):
        self.assertEqual(brief.MAX_WORDS, 600)
        page = (SKILLS / "implementation-brief/assets/brief.js").read_text(encoding="utf-8")
        self.assertIn("const MAX_WORDS = 600;", page)
        self.assertIn(f"const WORDS_FROM = '{brief.WORDS_FROM}';", page)
        self.assertIn(re.search(r"const FENCED_RE = .*?/gm;", SHELL)[0], page)
        self.assertIn("a new draft over 600 words", KEEP)

    def test_a_brief_is_trimmed_after_the_gap_check_and_before_approval(self):
        body = (SKILLS / "implementation-brief/SKILL.md").read_text(encoding="utf-8")
        trim = body.index("what-to-keep.md`", body.index("gap-check.md`"))
        self.assertLess(trim, body.index("for explicit approval"))
        self.assertIn("in one line what was cut", body[trim:trim + 120])

    def test_blueprints_keep_their_detail(self):
        self.assertIn("It is for briefs only", KEEP)
        for path in (SKILLS / "implementation-blueprint").rglob("*.md"):
            self.assertNotIn("what-to-keep", path.read_text(encoding="utf-8"), path.name)

    def test_what_is_never_cut(self):
        keep = KEEP.split("## Always keep\n", 1)[1].split("\n## ", 1)[0]
        for rule in ("decisions, hard limits and test findings", "keep it", "developer task", "Verification walk", "none is dropped", "security, data, money"):
            self.assertIn(rule, keep)
        self.assertIn("The reminder never blocks approval", KEEP)


if __name__ == "__main__":
    unittest.main()
