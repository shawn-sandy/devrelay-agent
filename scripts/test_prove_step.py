"""Both build skills must follow the one rule for proving and ticking a blueprint step."""

import re
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills"
SYNC = SKILLS / "implementation-blueprint" / "references" / "sync.md"
BUILDERS = (
    SKILLS / "build-task" / "SKILL.md",
    SKILLS / "build-team" / "SKILL.md",
    SKILLS / "build-team" / "references" / "sources" / "blueprint.md",
)


class ProveStepTest(unittest.TestCase):
    def section(self):
        found = re.search(r"(?ms)^## Prove a step before ticking it\n(.*?)(?=^## |\Z)", SYNC.read_text(encoding="utf-8"))
        self.assertIsNotNone(found, "sync.md has no section on proving a step")
        return found[1].lower()

    def test_every_builder_points_to_the_rule(self):
        for path in BUILDERS:
            text = path.read_text(encoding="utf-8")
            self.assertIn("sync.md", text, path)
            self.assertIn("Prove a step before ticking it", text, path)

    def item(self, number):
        """One numbered item of the rule, so a word elsewhere in the section cannot stand in for it."""
        found = re.search(rf"(?ms)^{number}\. (.*?)(?=^\d+\. |^$|\Z)", self.section())
        self.assertIsNotNone(found, f"the rule has no item {number}")
        return found[1]

    def test_each_part_of_the_rule_is_there(self):
        required = {
            1: ("`verify:`", "developer"),
            2: ("`verify:`", "build", "type check", "tests", "baseline", "expected failure"),
            3: ("tick the step", "same commit", "once", "pushing or merging"),
            4: ("failed", "unticked", "`blocked:`"),
            5: ("unticked", "ask", "confirm", "if you may commit"),
        }
        for number, words in required.items():
            for word in words:
                with self.subTest(item=number, word=word):
                    self.assertIn(word, self.item(number))

    def test_built_needs_every_step_as_well_as_every_build_check(self):
        # An open step must hold the blueprint open even when the criteria are all ticked.
        for path in (SYNC, BUILDERS[0], BUILDERS[2], SKILLS / "implementation-blueprint" / "SKILL.md"):
            with self.subTest(path=path.name):
                self.assertRegex(path.read_text(encoding="utf-8"), r"`(?:status: )?built`[^.]*every step and build check")

    def test_other_ways_to_build_follow_the_rule(self):
        lanes = (SKILLS / "implementation-blueprint" / "references" / "lanes.md").read_text(encoding="utf-8")
        self.assertIn("Prove a step before ticking it", lanes)
        view = (SKILLS / "implementation-blueprint" / "assets" / "blueprint.html").read_text(encoding="utf-8")
        prompt = view[view.index("function buildPrompt("):view.index("return { parse, check, progress")]
        self.assertRegex(prompt, r"only after its Verify passes")
        self.assertIn("CHECKS_PROMPT", prompt)

    def test_a_lane_keeps_the_evidence_of_an_expected_failure(self):
        # Once a lane is integrated its RED step passes, so only the worker's saved output can prove it.
        lanes = re.search(r"(?ms)^## Parallel lanes\n(.*?)(?=^## |\Z)", SYNC.read_text(encoding="utf-8"))
        self.assertIsNotNone(lanes)
        self.assertRegex(lanes[1], r"expected failure[^.]*worker[^.]*output")
        handoff = (SKILLS / "build-team" / "references" / "handoff.md").read_text(encoding="utf-8")
        note = handoff[handoff.index("## Handoff note for each part"):handoff.index("## Token rules")]
        self.assertRegex(note, r"expects a failure[^.]*output")

    def test_rule_comes_before_the_artifact_gate(self):
        # "When it applies" skips blueprints with no published page; proving a step never may be skipped.
        text = SYNC.read_text(encoding="utf-8")
        self.section()
        self.assertLess(text.index("## Prove a step before ticking it"), text.index("## When it applies"))


if __name__ == "__main__":
    unittest.main()
