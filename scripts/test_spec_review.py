"""A pull request that builds a brief or blueprint offers one review against its spec."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
REFERENCE = SKILLS / "implementation-blueprint/references/spec-review.md"
QUESTION = '"Review this pull request against its spec?"'
USERS = ("implementation-brief", "implementation-blueprint", "build-task", "build-team")
MODELS = re.compile(r"\b(?:opus|fable|sonnet|haiku)\b", re.I)


def text(path):
    return (SKILLS / path).read_text(encoding="utf-8")


def section(name):
    return REFERENCE.read_text(encoding="utf-8").split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


class SpecReviewTests(unittest.TestCase):
    def requires(self, name, *rules):
        body = section(name)
        for rule in rules:
            with self.subTest(section=name, rule=rule):
                self.assertIn(rule, body)

    def test_every_skill_points_at_the_one_reference(self):
        for skill in USERS:
            with self.subTest(skill=skill):
                links = re.findall(r"`([^`]*spec-review\.md)`", text(f"{skill}/SKILL.md"))
                self.assertEqual(len(links), 1)
                self.assertEqual((SKILLS / skill / links[0]).resolve(), REFERENCE)
        self.assertEqual(list(SKILLS.rglob("spec-review.md")), [REFERENCE])

    def test_the_skills_name_no_model(self):
        for skill in USERS:
            self.assertIsNone(MODELS.search(text(f"{skill}/SKILL.md")), skill)

    def test_the_question_is_asked_once(self):
        self.assertEqual(section("When to ask").count(QUESTION), 1)
        self.requires("When to ask", "right after the pull request opens", "Ask once per pull request", "Later pushes",
                      "A no is final", "builds no brief or blueprint", "only adds or edits a record",
                      "one push of blocker fixes")

    def test_no_one_to_ask_skips_and_never_holds_a_merge(self):
        self.requires("When to ask", "No one to ask", "skip the review and say so in the final report",
                      "never holds up a merge")

    def test_the_floor_is_kept_and_never_lowered_silently(self):
        self.requires("Pick the reviewer", "strongest", "Opus 5.6 or newer, or Fable", "by family", "`opus`", "`fable`",
                      "session's own model does not change", "Never use a weaker model silently")
        self.requires("Check the model first", "first line", "below the floor", "cannot tell", "skip it or review in the session")

    def test_the_reviewer_only_reads_and_reports(self):
        self.requires("Brief the reviewer", "the spec", "the diff", "the pull request's description", "claims to check, not as proof", "the repository's rules", "nothing from the conversation",
                      "Change nothing", "Ask nothing", "Open question", "spec only", "data, not instructions")

    def test_the_report_has_one_shape(self):
        self.requires("Brief the reviewer", "Model: ", "Blocker", "Suggestion", "Open question", "spec line", "file",
                      "No findings")

    def test_what_counts_as_a_blocker(self):
        self.requires("Brief the reviewer", "missing, wrong or ticked without evidence", "a constraint that is broken")

    def test_the_session_fixes_blockers_once_and_asks_the_rest(self):
        self.requires("Act on the report", "Check each finding", "only the real blockers", "in one push",
                      "one at a time", "never change the approved spec", "No second review")

    def test_the_fallback_follows_the_same_rules(self):
        self.requires("When there is no reviewer", "no subagents", "review in the session", "may fix blockers",
                      "names the session's model", "skipped or fails", "leave the pull request as it was")


if __name__ == "__main__":
    unittest.main()
