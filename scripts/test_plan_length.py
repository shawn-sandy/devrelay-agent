"""Plans keep what a builder cannot work out, are trimmed before approval, and get a length reminder that never blocks."""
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
KEEP = (SKILLS / "implementation-blueprint/references/what-to-keep.md").read_text(encoding="utf-8")


def draft(text, date=NEW, status="draft"):
    return as_status(made(text.replace("[x]", "[ ]"), date), status)


def sized_to(module, text, section, words):
    """The record with filler in one section, so exactly this many of its words count."""
    marker = f"**{section}:**" if module is brief else f"## {section}\n"
    assert marker in text
    fill = words - blueprint.count_words(module.parse(text))
    assert fill >= 0
    return text.replace(marker, marker + "\n" + "word " * fill + "\n", 1)


def with_step(words):
    """The blueprint with its first step padded to exactly this many words."""
    text = draft(BLUEPRINT)
    have = len(blueprint.parse(text)["steps"][0]["text"].split())
    return re.sub(r"(?m)^(1\. (?:\[ \] )?)", lambda m: m[1] + "word " * (words - have), text, count=1)


BRIEF_NEW, BLUEPRINT_NEW = walked(draft(BRIEF)), draft(BLUEPRINT)
CASES = {}
for name, module, text, section, limit in (("brief", brief, BRIEF_NEW, "Constraints", 600), ("blueprint", blueprint, BLUEPRINT_NEW, "Objective", 2000)):
    over = sized_to(module, text, section, limit + 1)
    code = "```text\n" + "word " * 3000 + "\n```\n"
    end = "**Approval:**" if module is brief else "## Steps"
    tasks = (handoff.with_brief if module is brief else handoff.with_blueprint)(text).replace(handoff.PHONE, "word " * 3000)
    CASES.update({
        f"{name} at the limit": (module, sized_to(module, text, section, limit), set()),
        f"{name} over": (module, over, {"wordy"}),
        f"{name} over, made earlier": (module, made(over, "2026-12-28"), set()),
        f"{name} over, no date": (module, over.replace("created:", "made:"), set()),
        f"{name} over, approved": (module, over.replace("status: draft", "status: approved"), set()),
        f"{name} code is not counted": (module, text.replace(end, f"{code}\n{end}", 1), set()),
        f"{name} developer tasks are not counted": (module, tasks, set()),
    })
CASES["step at the limit"] = (blueprint, with_step(60), set())
CASES["step over"] = (blueprint, with_step(61), {"wordy-steps"})
CASES["step over, made earlier"] = (blueprint, made(with_step(61), "2026-12-28"), set())


class ReminderTests(unittest.TestCase):
    def test_only_a_long_new_draft_is_reminded(self):
        for name, (module, text, wanted) in CASES.items():
            with self.subTest(case=name):
                found = module.check(module.parse(text))
                self.assertEqual({(level, code) for level, code, _ in found if code.startswith("wordy")}, {("warning", code) for code in wanted})
                self.assertEqual([i for i in found if i[0] == "error"], [])

    def test_the_reminder_says_what_is_long(self):
        message = lambda name, code: next(m for _, c, m in CASES[name][0].check(CASES[name][0].parse(CASES[name][1])) if c == code)
        self.assertIn("601 words, limit 600", message("brief over", "wordy"))
        self.assertIn("2001 words, limit 2000", message("blueprint over", "wordy"))
        self.assertIn("1 (61)", message("step over", "wordy-steps"))

    def test_a_long_record_still_passes_and_renders(self):
        for name in ("brief over", "blueprint over", "step over"):
            module, text, _ = CASES[name]
            with self.subTest(case=name), tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "plan.md"
                path.write_text(text, encoding="utf-8")
                for command in ("check", "render"):
                    err = io.StringIO()
                    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                        self.assertEqual(module.main([command, str(path)]), 0)
                    self.assertIn("[wordy", err.getvalue())

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_pages_agree(self):
        for name, core, module in (("brief", "BriefCore", brief), ("blueprint", "BlueprintCore", blueprint)):
            texts = {case: text for case, (used, text, _) in CASES.items() if used is module}
            for case, found in handoff.BrowserTests.run_core(self, name, core, texts).items():
                with self.subTest(case=case):
                    self.assertEqual(found["issues"], [list(issue) for issue in module.check(module.parse(texts[case]))])


class RuleTests(unittest.TestCase):
    def test_the_same_limits_everywhere(self):
        self.assertEqual((brief.MAX_WORDS, blueprint.MAX_WORDS, blueprint.MAX_STEP_WORDS), (600, 2000, 60))
        self.assertIn("const MAX_WORDS = 600;", (SKILLS / "implementation-brief/assets/brief.js").read_text(encoding="utf-8"))
        for line in ("const MAX_WORDS = 2000;", "const MAX_STEP_WORDS = 60;", f"const WORDS_FROM = '{blueprint.WORDS_FROM}';"):
            self.assertIn(line, SHELL)
        self.assertIn("a brief is over 600 words, a blueprint is over 2,000, or a step is over 60", KEEP)

    def test_both_skills_trim_after_the_gap_check_and_before_approval(self):
        for skill, approval in (("implementation-brief", "for explicit approval"), ("implementation-blueprint", "ask about the blueprint and its issue in one question")):
            with self.subTest(skill=skill):
                body = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
                gaps = body.index("gap-check.md`")
                trim = body.index("what-to-keep.md`", gaps)
                self.assertLess(trim, body.index(approval))
                self.assertIn("in one line what was cut", body[trim:trim + 120])

    def test_what_is_never_cut(self):
        keep = KEEP.split("## Always keep\n", 1)[1].split("\n## ", 1)[0]
        for rule in ("decisions, hard limits and test findings", "keep it", "developer task", "Verification walk", "none is dropped", "security, data, money"):
            self.assertIn(rule, keep)
        self.assertIn("The reminder never blocks approval", KEEP)

    def test_shared_names_are_settled_in_the_blueprint(self):
        read = lambda path: (SKILLS / "implementation-blueprint" / path).read_text(encoding="utf-8")
        rules = read("references/lanes.md").split("## Shared names\n", 1)[1].split("\n## Handing", 1)[0]
        for rule in ("Made by:", "List names and shapes only", "what you would have to guess", "`Assumed:`"):
            self.assertIn(rule, rules)
        for path in ("SKILL.md", "assets/skeleton.md", "references/spec-format.md", "references/what-to-keep.md"):
            self.assertIn("## Shared names", read(path))
        self.assertIn("two lanes or steps must agree on", read("references/gap-check.md"))


if __name__ == "__main__":
    unittest.main()
