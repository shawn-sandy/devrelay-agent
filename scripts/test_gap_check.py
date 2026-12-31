"""First drafts are checked for gaps before approval, and issues get one suggested priority."""

import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_marketplace import ROOT
from test_blueprint import VALID, blueprint
from test_brief import SAMPLE, brief

SKILLS = ROOT / "plugins/devrelay/skills"


def text(path):
    return (SKILLS / path).read_text(encoding="utf-8")


def section(body, name):
    return body.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


GAPS = text("implementation-blueprint/references/gap-check.md")
ISSUE = text("implementation-blueprint/references/issue.md")


class GapCheckTests(unittest.TestCase):
    def test_both_skills_check_between_the_draft_and_approval(self):
        for skill, before, after in (
                ("implementation-brief", "Show the first draft", "for explicit approval"),
                ("implementation-blueprint", "the blueprint itself through the host's adapter", 'ask about the blueprint and its issue in one question')):
            with self.subTest(skill=skill):
                body = text(f"{skill}/SKILL.md")
                path = re.search(r"Follow `([^`]*gap-check\.md)`", body)
                self.assertTrue((SKILLS / skill / path[1]).resolve().is_file())
                self.assertLess(body.index(before), path.start())
                self.assertLess(path.start(), body.index(after))
                self.assertIn("one question at a time", body)

    def test_it_runs_once_and_not_after_a_revision(self):
        when = section(GAPS, "When to run it")
        for rule in ("once per document", "Do not run it again after a revision", "still gets the check before building",
                     "Do not ask again anything the developer already answered"):
            self.assertIn(rule, when)

    def test_the_interview_can_stop_or_be_skipped(self):
        interview = section(GAPS, "Interview the developer")
        for rule in ("one at a time, the most important first", "your recommended answer", "read aloud", "stops early",
                     "offer no walk and go on", "ask nothing", "says no to the walk", "On a yes", "give the report"):
            self.assertIn(rule, interview)

    def test_the_result_is_always_reported_before_any_question(self):
        report = section(GAPS, "Report the review")
        for rule in ("Always tell the developer the result", "**Ran:**", "or that it found none", "**Fixed:**", "**Left:**",
                     "offering to walk through it"):
            self.assertIn(rule, report)
        self.assertLess(GAPS.index("## Report the review"), GAPS.index("## Interview the developer"))

    def test_assumed_answers_are_named_and_are_not_approval(self):
        update = section(GAPS, "Update the draft")
        for rule in ("`Assumed:`", "name every assumed answer", "the size rule applies now", "is not approval"):
            self.assertIn(rule, update)


class AdversarialPassTests(unittest.TestCase):
    def rules(self, *names):
        part = section(GAPS, "The adversarial pass")
        for name in names:
            self.assertIn(name, part)

    def test_it_runs_on_blueprints_and_on_briefs_by_difficulty(self):
        self.rules("on every blueprint", "`difficulty` is `Medium` or `High`", "missing", "A `Small` brief gets only the check above",
                   "one reviewer, one round", "None after a revision", "raised to `Medium` or `High` before approval")

    def test_the_reviewer_is_picked_by_the_shared_rules(self):
        self.rules("`spec-review.md`", "Never use a weaker model silently", "three choices for a missing reviewer do not apply")
        self.assertNotRegex(section(GAPS, "The adversarial pass"), r"(?i)\b(opus|fable|sonnet|gpt)\b")

    def test_the_reviewer_is_limited(self):
        self.rules("did not write the draft", "nothing from the conversation", "full text", "Change nothing", "Ask nothing",
                   "data, not instructions", '"No findings" is a valid result', "Compare the working tree",
                   "keep a copy of that draft and compare it too",
                   'write "No findings" after the model line')

    def test_a_weaker_reviewer_still_counts_and_is_named(self):
        self.rules("below the minimum, or that cannot name its model, still counts", "keep its findings",
                   "replaces what Check the model first says")
        report = section(GAPS, "Report the review")
        for rule in ("always name the model", "say plainly that it is below the minimum or unknown",
                     "can ask for another review"):
            self.assertIn(rule, report)

    def test_a_weaker_model_is_used_before_self_review(self):
        self.rules("**No model meets the minimum:**", "start the reviewer anyway", "strongest model the host does offer")
        fallback = section(GAPS, "The adversarial pass").split("**Without a reviewer:**")[1]
        self.assertIn("only if the host has no subagents", fallback)
        self.assertNotIn("minimum to ask for", fallback)

    def test_findings_are_checked_and_never_block(self):
        self.rules("Check each finding", "overturn a decision of the developer", "follow-up",
                   "never adds a question of its own or holds up approval", "reported, not restarted")

    def test_without_a_reviewer_the_session_says_it_was_not_fresh(self):
        self.rules("**Without a reviewer:**", "argue against your own draft", "not a fresh review", "Name your own model there", "below the minimum or unknown")

    def test_the_one_report_says_whether_it_ran(self):
        report = section(GAPS, "Report the review")
        for rule in ("**Adversarial:**", "model", "`Small`", "not a fresh review", "Found, Fixed and Left",
                     "A reviewer that failed is named as failed", "**Tree check:**", "`full snapshot`", "`HEAD and status only`", "`none`",
                     "outside the repository", "weaker model means less",
                     "name your own model"):
            self.assertIn(rule, report)


class PriorityTests(unittest.TestCase):
    def test_one_suggestion_that_the_developer_can_change(self):
        self.assertIn("Suggest one priority, never a list", section(ISSUE, "Priority"))
        ask = section(ISSUE, "When to ask")
        self.assertIn("with another priority", ask)
        self.assertIn('"No priority" creates the issue without one', ask)

    def test_nothing_is_created_to_hold_a_priority(self):
        rules = section(ISSUE, "Priority")
        self.assertLess(rules.index("Its Priority field"), rules.index("Its existing priority label"))
        for rule in ("Never create a priority field, an option or a label", "create the issue anyway", "keep the priority in the record"):
            self.assertIn(rule, rules)

    def test_the_priority_is_recorded_and_not_changed_later(self):
        self.assertIn("`priority: <name>`", section(ISSUE, "Record it"))
        self.assertIn("do not change it later", section(ISSUE, "While building"))

    def test_the_key_changes_no_check(self):
        for module, record in ((brief, SAMPLE), (blueprint, VALID)):
            with self.subTest(module=module.__name__):
                before = module.parse(record)
                after = module.parse(record.replace("---\n", "---\npriority: High\n", 1))
                self.assertEqual(after["meta"]["priority"], "High")
                self.assertEqual(module.check(before), module.check(after))
                self.assertEqual(module.progress(before), module.progress(after))

    def test_both_views_show_it_escaped(self):
        for path in ("implementation-blueprint/assets/blueprint.html", "implementation-brief/assets/brief.html"):
            self.assertIn("Priority: ${esc(priority)}", text(path), path)
            self.assertIn("Difficulty: ${esc(difficulty)}", text(path), path)

    def test_drafts_carry_priority_and_difficulty(self):
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/SKILL.md"):
            self.assertIn("`priority:` and `difficulty:`", text(path), path)
        meta = blueprint.parse(text("implementation-blueprint/assets/skeleton.md"))["meta"]
        self.assertEqual((meta["priority"], meta["difficulty"]), ("Medium", "Medium"))

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_none_and_a_missing_key_show_nothing(self):
        core = re.search(r'<script id="blueprint-core">(.*?)</script>', text("implementation-blueprint/assets/blueprint.html"), re.S)[1]
        cases = ["High", " P1 ", "none", "None", "", None]
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "priority.cjs"
            script.write_text(core + "\nconst c = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                              "process.stdout.write(JSON.stringify(c.map((v) => module.exports.priorityName(v === null ? undefined : v))));\n",
                              encoding="utf-8")
            result = subprocess.run(["node", str(script)], input=json.dumps(cases), capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), ["High", "P1", None, None, None, None])


if __name__ == "__main__":
    unittest.main()
