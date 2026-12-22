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

    def test_rule_covers_running_ticking_and_asking(self):
        rule = self.section()
        for word in ("`verify:`", "build", "type check", "tests", "same commit", "confirm", "unticked"):
            self.assertIn(word, rule)

    def test_rule_comes_before_the_artifact_gate(self):
        # "When it applies" skips blueprints with no published page; proving a step never may be skipped.
        text = SYNC.read_text(encoding="utf-8")
        self.section()
        self.assertLess(text.index("## Prove a step before ticking it"), text.index("## When it applies"))


if __name__ == "__main__":
    unittest.main()
