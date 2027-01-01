"""Control Room is instructions, so these tests guard the rules that keep a developer in charge.

How an agent behaves with them is checked by running the skill; see the brief's Verification section.
"""
from pathlib import Path
import re
import unittest

SKILL = Path(__file__).resolve().parents[1] / "plugins/devrelay/skills/control-room/SKILL.md"


def section(title):
    text = SKILL.read_text(encoding="utf-8")
    found = re.search(r"^(#+) " + re.escape(title) + r"\n(.*?)(?=^#{1,%d} |\Z)" % 3, text, re.S | re.M)
    if not found:
        raise AssertionError(f"no section: {title}")
    return found[2]


class ControlRoomRules(unittest.TestCase):
    def test_every_risky_action_still_asks(self):
        rules = section("Ask me first")
        for action in ("merging a pull request", "publishing or posting", "updating an installed app", "deleting a branch or a file"):
            self.assertIn(action, rules)
        self.assertIn("A yes for one does not cover the next", rules)

    def test_risk_never_replaces_the_yes(self):
        rules = section("Say how risky it is")
        self.assertIn("every merge still needs their yes", rules)
        never_low = rules[rules.index("These are never low"):]
        for kind in ("CLAUDE.md", "SKILL.md", "briefs and blueprints", "settings", "workflows", "dependencies", "publishes or deploys"):
            self.assertIn(kind, never_low)

    def test_work_goes_back_at_most_twice_and_only_to_a_nested_session(self):
        rules = section("Send it back")
        self.assertIn("At most two returns", rules)
        self.assertIn("Return 1 of 2", rules)
        self.assertIn("message the nested session", rules)
        self.assertIn("give the developer the text to paste", rules)

    def test_pasted_output_and_missing_checks_are_not_proof(self):
        rules = section("Check results")
        self.assertIn("so is output pasted into it", rules)
        self.assertIn("are not a pass", rules)

    def test_a_split_job_waits_for_a_yes_and_for_shared_files(self):
        rules = section("Split a big job")
        self.assertIn("before starting anything", rules)
        self.assertIn("only after the first one's pull request is merged", rules)
        self.assertIn("overlap check again right before each start", rules)

    def test_new_control_rooms_get_the_same_rules(self):
        template = re.search(r"```markdown\n(# Control room\n.*?)```", SKILL.read_text(encoding="utf-8"), re.S)[1]
        self.assertIn("at most twice", template)
        self.assertIn("Ask me before merging", template)

    def test_the_daily_log_is_off_unless_turned_on_and_never_merges_by_itself(self):
        rules = section("Daily log")
        self.assertIn("Off unless the developer turned it on", rules)
        self.assertIn('Unless the script says `"on": true`, carry on and do not mention the log', rules)
        for moment in ("start a session", "check a result", "told a decision"):
            self.assertIn(moment, rules)
        self.assertIn("Each day is merged only on its own yes", rules)
        self.assertIn("Give its link only when asked", rules)
        self.assertIn('"What\'s going on?" never writes to it', rules)
        self.assertIn("This reads and changes nothing", section('"What\'s going on?"'))

    def test_only_the_logs_own_pushes_are_excepted_from_asking(self):
        rules = section("Ask me first")
        self.assertIn("publishing or posting anything, except the daily log's own branches and pull requests once it is on", rules)
        self.assertIn("- merging a pull request\n", rules)


if __name__ == "__main__":
    unittest.main()
