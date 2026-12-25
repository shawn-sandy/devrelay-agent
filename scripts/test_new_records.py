"""Rules that start with new records: the issue question is answered, the finished result was run once, and a brief has Verification."""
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


WALK = "**Verification:** Open the dialog from the menu in the running app, close it, and see focus return."


def walked(text, walk=WALK):
    """The brief with a Verification section after its acceptance criteria."""
    return text.replace("**Delivery:**", f"{walk}\n\n**Delivery:**", 1)


# name: (text, whether the check calls Verification missing)
VERIFICATION = {
    "new, none": (made(BRIEF, "2026-12-26"), True),
    "new, empty": (walked(made(BRIEF, "2026-12-26"), "**Verification:**"), True),
    "new, blank lines only": (walked(made(BRIEF, "2026-12-26"), "**Verification:**\n\n  "), True),
    "new, only in a code example": (walked(made(BRIEF, "2026-12-26"), "```markdown\n**Verification:** Do it.\n```"), True),
    "new, one line": (walked(made(BRIEF, "2026-12-26")), False),
    "new, steps below the label": (walked(made(BRIEF, "2026-12-26"), "**Verification:**\n\n1. Open it.\n2. Close it."), False),
    "new draft, none": (as_status(made(BRIEF.replace("[x]", "[ ]"), "2026-12-26"), "draft"), True),
    "made the day before the rule": (made(BRIEF, "2026-12-25"), False),
    "no date": (BRIEF.replace("created:", "made:"), False),
    "odd date": (made(BRIEF, "soon"), False),
}


class VerificationTests(unittest.TestCase):
    def test_a_new_brief_needs_verification_and_an_older_one_does_not(self):
        for name, (text, missing) in VERIFICATION.items():
            with self.subTest(case=name):
                found = [level for level, code, _ in brief.check(brief.parse(text)) if code == "verification"]
                self.assertEqual(found, ["error"] if missing else [])

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_the_page_agrees(self):
        texts = {case: text for case, (text, _) in VERIFICATION.items()}
        for case, found in handoff.BrowserTests.run_core(self, "brief", "BriefCore", texts).items():
            with self.subTest(case=case):
                self.assertEqual(found["issues"], [list(issue) for issue in brief.check(brief.parse(texts[case]))])

    def test_the_section_is_not_part_of_the_last_check(self):
        plain, with_walk = brief.parse(BRIEF), brief.parse(walked(BRIEF))
        self.assertEqual(with_walk["criteria"], plain["criteria"])
        self.assertIn("see focus return", with_walk["sections"]["verification"])
        self.assertEqual(brief.progress(with_walk), brief.progress(plain))

    def test_a_run_under_verification_counts(self):
        done = as_status(made(BRIEF_DONE, "2026-12-26", LINK), "done")
        noted = WALK + "\n\nRan: the app; focus returned."
        for name, (text, missing) in {
            "nowhere": (walked(done), True),
            "under Verification": (walked(done, noted), False),
            "only under a check": (walked(ran(done)), True),
            "only under a check, older brief": (walked(ran(made(done, "2026-12-25"))), False),
        }.items():
            with self.subTest(case=name):
                self.assertEqual("run-missing" in [code for _, code, _ in brief.check(brief.parse(text))], missing)
                if shutil.which("node"):
                    page = handoff.BrowserTests.run_core(self, "brief", "BriefCore", {name: text})[name]["issues"]
                    self.assertEqual(page, [list(issue) for issue in brief.check(brief.parse(text))])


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

    def test_a_run_under_a_briefs_verification_sets_the_status(self):
        done = walked(made(BRIEF_DONE, "2026-12-26", LINK))
        note = self.save(done, done.replace("- [x] `npm", "- [ ] `npm"))
        self.assertIn("`Ran:`", note)
        self.assertNotIn("set its `status:", note)
        misplaced = self.save(ran(done), done.replace("- [x] `npm", "- [ ] `npm"))
        self.assertNotIn("set its `status:", misplaced)
        self.assertIn("No `Ran:` line under Verification says", misplaced)
        noted = done.replace(WALK, WALK + "\n\nRan: the app; focus returned.")
        self.assertIn("set its `status: done`", self.save(noted, done))
        # With a check left for after the release, the same steps stop at `built`.
        later = lambda text: text.replace(f"\n\n{WALK}", f"\n- [ ] After release: it works in the installed app.\n\n{WALK}")
        self.assertNotEqual(later(done), done)
        self.assertNotIn("set its `status:", self.save(later(done), later(done).replace("- [x] `npm", "- [ ] `npm")))
        self.assertIn("set its `status: built`", self.save(later(noted), later(done)))

    def test_a_status_the_session_set_itself_is_checked_too(self):
        before, after = made(BRIEF_DONE.replace("- [x] `npm", "- [ ] `npm"), extra=LINK), as_status(made(BRIEF_DONE, extra=LINK), "done")
        self.assertIn("`Ran:`", self.save(after, before))
        self.assertEqual(self.save(after + "\n", after), "")
        self.assertEqual(self.save(ran(after), before), "")

    def test_a_commit_that_says_set_the_status_asks_for_the_run(self):
        self.branch()
        self.write("a-brief.md", made(BRIEF_DONE, extra=LINK).replace("status:", "branch: feature\nstatus:", 1))
        told = self.code()
        self.assertIn("No `Ran:` line under Verification or the last build check says", told)
        self.assertNotIn("Set `status:", told)


    def test_a_commit_names_a_done_record_that_still_waits_for_the_release(self):
        self.branch()
        done = as_status(handoff.after_release(BRIEF_DONE), "done").replace("status:", "branch: feature\nstatus:", 1)
        self.write("a-brief.md", done)
        self.assertIn("Set `status: built`", self.code())
        self.write("a-brief.md", done.replace("- [ ] After release:", "- [x] After release:"))
        self.assertNotIn("Set `status: built`", self.code())


class TextTests(unittest.TestCase):
    def test_a_brief_has_a_verification_section(self):
        skill = self.read("implementation-brief/SKILL.md")
        order = [skill.index(f"\n**{label}:**") for label in ("Acceptance criteria", "Verification", "Delivery")]
        self.assertEqual(order, sorted(order))
        self.assertNotIn("The last build check is one run", skill)
        self.assertIn("Its Verification", self.read("implementation-blueprint/references/spec-format.md").split("## From a brief")[1])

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
        example = re.search(r"```markdown\n(\*\*Verification:\*\*.*?)```", rules, re.S)[1]
        self.assertTrue(blueprint.RAN_RE.search(example))
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/references/sync.md", "implementation-blueprint/references/spec-format.md"):
            self.assertIn("`Ran:`", self.read(path))


if __name__ == "__main__":
    unittest.main()
