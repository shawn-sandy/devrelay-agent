"""Tests for the automatic handoff between Build Task and Build Team."""

import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills"
TASK = (SKILLS / "build-task" / "SKILL.md").read_text(encoding="utf-8")
TEAM = (SKILLS / "build-team" / "SKILL.md").read_text(encoding="utf-8")


class BuildHandoffTest(unittest.TestCase):
    def test_each_skill_hands_over_instead_of_suggesting(self):
        for name, text, other in (("build-task", TASK, "Build Team"), ("build-team", TEAM, "Build Task")):
            self.assertNotIn(f"suggest {other} instead", text, name)
            self.assertIn(f"hand it to {other}", text, name)

    def test_handoff_is_stated_in_one_line(self):
        self.assertIn("is taking it from here", TASK)
        self.assertIn("is taking it from here", TEAM)

    def test_handoff_carries_findings(self):
        for text in (TASK, TEAM):
            self.assertIn("so it does not start over", text)

    def test_handed_over_job_is_never_handed_back(self):
        self.assertIn("handed over from Build Team is never handed back", TASK)
        self.assertIn("handed over from Build Task is never handed back", TEAM)

    def test_approval_gate_survives_handoff(self):
        self.assertIn("Build Team still asks its question round and gets its spec approved before any code", TASK)
        self.assertIn("Build Task still asks its questions and gets its spec approved before any code", TEAM)

    def test_both_skills_stay_within_500_lines(self):
        for text in (TASK, TEAM):
            self.assertLessEqual(len(text.splitlines()), 500)


if __name__ == "__main__":
    unittest.main()
