"""A long blueprint draft is offered as linked parts, and each part stands on its own."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from validate_marketplace import ROOT
from test_blueprint import PARTS, SHELL, blueprint, sized
from test_completion import HookCase

SKILL = ROOT / "plugins/devrelay/skills/implementation-blueprint"


def text(path):
    return (SKILL / path).read_text(encoding="utf-8")


def section(name):
    body = re.sub(r"```.*?```", "", text("references/splitting.md"), flags=re.S)  # the example has a heading of its own
    return body.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


class LimitTests(unittest.TestCase):
    def test_the_same_limits_everywhere(self):
        for name, limit in (("MAX_STEPS", 10), ("MAX_LANES", 4), ("MAX_LANE_STEPS", 6)):
            self.assertEqual(getattr(blueprint, name), limit)
            self.assertIn(f"const {name} = {limit};", SHELL)
        limits = section("The limits")
        for row in ("| No lanes | 10 steps |", "| With lanes | 4 lanes, not counting `lead` |", "| Any one lane | 6 steps |"):
            self.assertIn(row, limits)

    def test_size_is_never_an_error(self):
        for lanes in (40, [9, 9, 9, 9, 9, 9]):
            self.assertNotIn("error", [level for level, _, _ in blueprint.check(blueprint.parse(sized(lanes)))])


class RuleTests(unittest.TestCase):
    def test_the_offer_comes_after_the_gap_check_and_before_approval(self):
        body = text("SKILL.md")
        order = [body.index(mark) for mark in ("Follow `references/gap-check.md`", "Follow `references/splitting.md`",
                                               'ask about the blueprint and its issue in one question')]
        self.assertEqual(order, sorted(order))
        self.assertIn("make one offer before asking for approval", section("Offer the split"))
        self.assertIn("say nothing more about size", section("Offer the split"))

    def test_related_work_stays_together(self):
        lane = section("A long lane: regroup it first")
        self.assertIn("not by the number", lane)
        self.assertIn("Steps that all belong together stay together", lane)
        self.assertIn("never through one", section("Where to cut"))
        self.assertIn("Never get under a limit by merging steps", section("The limits"))

    def test_nothing_is_lost_and_all_parts_are_written_now(self):
        write = section("Write the parts")
        for rule in ("Rename the draft's own file to part 1", "Write every part in full now", "exactly one part, word for word", "nothing lost, repeated or reworded",
                     "approval of all the parts in one question",
                     "that part's own number and the real total", "`part: 2 of 2` in the second"):
            self.assertIn(rule, write)

    def test_a_later_part_is_checked_before_it_is_built(self):
        build = section("Build the parts")
        for rule in ("its own branch, pull request and issue", "`built` or `done`, and merged", "Compare it with what they delivered", "ask for approval again"):
            self.assertIn(rule, build)
        # Build Task and Build Team are sent to "Prove a step" in sync.md, so the rule has to come before it.
        before_proving = text("references/sync.md").split("## Prove a step before ticking it", 1)[0]
        self.assertIn("`splitting.md`", before_proving)
        self.assertIn("`part:`", before_proving)
        self.assertIn("one issue per part", text("references/issue.md"))

    def test_the_view_shows_the_part_and_its_links(self):
        self.assertIn("Part ${part.number} of ${part.total}", SHELL)
        self.assertRegex(SHELL, r"SHOWN = \['objective', 'parts',")


class PartStatusTests(HookCase):
    def test_finishing_part_one_leaves_part_two_alone(self):
        done = re.sub(r"^(\d+)\. Do", r"\1. [x] Do", sized(3, "in-progress", "\npart: 1 of 2", PARTS), flags=re.M).replace("- [ ]", "- [x]")
        two = sized(3, "approved", "\npart: 2 of 2", PARTS)
        first = self.write("a-part-1-blueprint.md", done)
        second = self.write("a-part-2-blueprint.md", two)
        self.hook("Edit", {"file_path": str(first), "old_string": "- [ ]", "new_string": "- [x]"})
        self.assertIn("status: done", first.read_text(encoding="utf-8"))
        self.assertEqual(second.read_text(encoding="utf-8"), two)


if __name__ == "__main__":
    unittest.main()
