"""Rules that start with records made after 0.19.0: the issue question is answered, and the finished result was run once."""
import json
import re
import shutil
import unittest

import test_developer_handoff as handoff
from test_blueprint import blueprint
from test_brief import brief
from test_completion import BLUEPRINT_DONE, BRIEF_DONE, FlowCase
from test_developer_handoff import BLUEPRINT, BRIEF, SKILLS, as_status

LINK = "issue: https://github.com/octo/app/issues/42"
RECORDS = ((brief, BRIEF, BRIEF_DONE), (blueprint, BLUEPRINT, BLUEPRINT_DONE))


def made(text, date="2026-12-25", extra=""):
    text = re.sub(r"(?m)^created: .*$", f"created: {date}", text, count=1)
    return text.replace("---\n", f"---\n{extra}\n", 1) if extra else text


def ran(text, line="Ran: the app from start to finish; saw the dialog return focus."):
    return re.sub(r"(?m)^(- \[x\] .*)$", lambda m: f"{m[1]}\n  {line}", text, count=1)


CASES = {}
for module, text, finished in RECORDS:
    name = module.__name__
    CASES.update({
        f"{name} approved": (module, as_status(made(text.replace("[x]", "[ ]")), "approved"), {"issue-missing"}),
        f"{name} going": (module, made(text), {"issue-missing"}),
        f"{name} link": (module, made(text, extra=LINK), set()),
        f"{name} none": (module, made(text, extra="issue: none"), set()),
        f"{name} empty": (module, made(text, extra="issue:"), {"issue-missing"}),
        f"{name} draft": (module, as_status(made(text), "draft"), set()),
        f"{name} older": (module, made(text, "2026-12-24"), set()),
        f"{name} no date": (module, text.replace("created:", "made:"), set()),
        f"{name} odd date": (module, made(text, "soon"), set()),
        f"{name} built, not run": (module, as_status(handoff.after_release(made(finished)), "built"), {"run-missing"}),
        f"{name} done, not run": (module, as_status(made(finished), "done"), {"run-missing"}),
        f"{name} built and run": (module, as_status(handoff.after_release(ran(made(finished))), "built"), set()),
        f"{name} bold run": (module, as_status(ran(made(finished), "**Ran**: the app; it opened."), "done"), set()),
        f"{name} empty run": (module, as_status(ran(made(finished), "Ran:"), "done"), {"run-missing"}),
        f"{name} older built": (module, as_status(handoff.after_release(finished), "built"), set()),
    })
CASES["blueprint run under Verification"] = (
    blueprint, as_status(made(BLUEPRINT_DONE), "done").replace("## Verification\n", "## Verification\n\nRan: every page; saw dark mode kept.\n", 1), set())


class CheckTests(unittest.TestCase):
    def test_new_records_warn_and_older_ones_do_not(self):
        for name, (module, text, wanted) in CASES.items():
            with self.subTest(case=name):
                found = [(level, code) for level, code, _ in module.check(module.parse(text)) if code in ("issue-missing", "run-missing")]
                self.assertEqual(found, [("warning", code) for code in wanted])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_pages_agree(self):
        for name, core, module in (("brief", "BriefCore", brief), ("blueprint", "BlueprintCore", blueprint)):
            texts = {case: text for case, (used, text, _) in CASES.items() if used is module}
            for case, found in handoff.BrowserTests.run_core(self, name, core, texts).items():
                with self.subTest(case=case):
                    self.assertEqual(found["issues"], [list(issue) for issue in module.check(module.parse(texts[case]))])


class HookTests(FlowCase):
    def save(self, after, before=None, name="a-brief.md"):
        path = self.write(name, after)
        out = self.event("PostToolUse", tool_name="Write" if before is None else "Edit", tool_input={"file_path": str(path)}, tool_response={"originalFile": before})
        self.assertNotIn("permissionDecision", json.dumps(out))
        return out["hookSpecificOutput"]["additionalContext"] if out else ""

    def test_saving_an_approved_record_asks_for_the_issue_once(self):
        approved = as_status(made(BRIEF.replace("[x]", "[ ]")), "approved")
        self.assertIn("`issue:`", self.save(approved))
        self.assertIn("`issue:`", self.save(approved, as_status(approved, "approved").replace("status: approved", "status: draft")))
        self.assertEqual(self.save(approved + "\n", approved), "")
        for quiet in (made(approved, extra="issue: none"), made(approved, extra=LINK), made(approved, "2026-12-24"), approved.replace("status: approved", "status: draft")):
            self.assertEqual(self.save(quiet), "")

    def test_a_code_commit_on_a_linked_record_says_it_once(self):
        self.branch()
        self.write("a-brief.md", made(BRIEF).replace("status:", "branch: feature\nstatus:", 1))
        self.assertIn("no `issue:`", self.code())
        self.assertNotIn("no `issue:`", self.code())

    def test_the_status_waits_for_the_run(self):
        done, open_ = made(BRIEF_DONE, extra=LINK), lambda text: text.replace("- [x] `npm", "- [ ] `npm")
        note = self.save(done, open_(done))
        self.assertIn("`Ran:`", note)
        self.assertNotIn("set its `status:", note)
        self.assertIn("status: in-progress", (self.records / "a-brief.md").read_text(encoding="utf-8"))
        self.assertEqual(self.save(done + "\n", done), "")
        for after, before in ((ran(done), done), (ran(done), open_(done)), (BRIEF_DONE, open_(BRIEF_DONE))):
            note = self.save(after, before)
            self.assertIn("set its `status: done`", note)
            self.assertNotIn("`Ran:`", note)

    def test_a_status_the_session_set_itself_is_checked_too(self):
        before, after = made(BRIEF_DONE.replace("- [x] `npm", "- [ ] `npm"), extra=LINK), as_status(made(BRIEF_DONE, extra=LINK), "done")
        self.assertIn("`Ran:`", self.save(after, before))
        self.assertEqual(self.save(after + "\n", after), "")
        self.assertEqual(self.save(ran(after), before), "")

    def test_a_commit_that_says_set_the_status_asks_for_the_run(self):
        self.branch()
        self.write("a-brief.md", made(BRIEF_DONE, extra=LINK).replace("status:", "branch: feature\nstatus:", 1))
        told = self.code()
        self.assertIn("`Ran:`", told)
        self.assertNotIn("Set `status:", told)


    def test_a_commit_names_a_done_record_that_still_waits_for_the_release(self):
        self.branch()
        done = as_status(handoff.after_release(BRIEF_DONE), "done").replace("status:", "branch: feature\nstatus:", 1)
        self.write("a-brief.md", done)
        self.assertIn("Set `status: built`", self.code())
        self.write("a-brief.md", done.replace("- [ ] After release:", "- [x] After release:"))
        self.assertNotIn("Set `status: built`", self.code())


class TextTests(unittest.TestCase):
    def read(self, path):
        return (SKILLS / path).read_text(encoding="utf-8")

    def test_approval_and_issue_are_one_question(self):
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/SKILL.md", "implementation-blueprint/references/issue.md"):
            with self.subTest(path=path):
                text = self.read(path)
                for choice in ("Approve and create an issue", "Approve only", "Request changes"):
                    self.assertIn(choice, text)

    def test_the_finished_result_is_run_before_built(self):
        rules = self.read("implementation-blueprint/references/checks.md")
        self.assertIn("start to finish", rules)
        example = re.search(r"```markdown\n(- \[x\].*?)```", rules, re.S)[1]
        self.assertTrue(blueprint.RAN_RE.search(example))
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/references/sync.md", "implementation-blueprint/references/spec-format.md"):
            self.assertIn("`Ran:`", self.read(path))


if __name__ == "__main__":
    unittest.main()
