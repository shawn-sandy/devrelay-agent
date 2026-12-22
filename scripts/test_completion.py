"""Tests for the hook that keeps a finished brief or blueprint's status in step with its ticks."""
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_blueprint import VALID as BLUEPRINT
from test_brief import SAMPLE as BRIEF
from validate_marketplace import ROOT

HOOK = ROOT / "plugins/devrelay/hooks/completion.py"
BRIEF_DONE = BRIEF.replace("- [ ]", "- [x]")
BLUEPRINT_DONE = BLUEPRINT.replace("- [ ]", "- [x]").replace("3. Mount", "3. [x] Mount").replace("4. Add", "4. [x] Add")


class HookCase(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.dir = Path(temporary.name).resolve()
        self.project = self.dir / "project"
        self.records = self.project / "docs/devrelay"
        self.records.mkdir(parents=True)
        (self.dir / "home").mkdir()
        self.env = {"HOME": str(self.dir / "home"), "PATH": os.environ["PATH"], "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                    "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"}

    def write(self, name, text):
        path = self.records / name
        path.write_bytes(text.encode("utf-8"))
        return path

    def hook(self, tool, tool_input, project=None, cwd=None, response=None):
        payload = {"hook_event_name": "PostToolUse", "tool_name": tool, "tool_input": tool_input, "tool_response": response,
                   "cwd": str(cwd or self.project)}
        result = subprocess.run(["python3", str(HOOK)], input=json.dumps(payload), capture_output=True, text=True, timeout=30,
                                env={**self.env, "CLAUDE_PROJECT_DIR": str(project or self.project)})
        self.assertEqual((result.returncode, result.stderr), (0, ""))
        return json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"] if result.stdout else ""

    def git(self, *args):
        subprocess.run(["git", *args], cwd=self.project, env=self.env, check=True, capture_output=True)

    def commit(self, message="work"):
        self.git("add", "-A")
        self.git("commit", "-qm", message)

    def branch(self):
        """A repository with one commit on main, then a feature branch."""
        self.git("init", "-qb", "main")
        (self.project / "README.md").write_text("x\n", encoding="utf-8")
        self.commit("start")
        self.git("checkout", "-qb", "feature")


class EditTests(HookCase):
    def edit(self, path, tool="Edit", before=None):
        return self.hook(tool, {"file_path": str(path)}, response={"originalFile": before})

    def test_the_last_tick_sets_done_and_changes_nothing_else(self):
        for name, text in (("a-brief.md", BRIEF_DONE), ("a-blueprint.md", BLUEPRINT_DONE)):
            for status in ("in-progress", "approved"):
                with self.subTest(name=name, status=status):
                    path = self.write(name, text.replace("in-progress", status, 1))
                    self.assertIn(name, self.edit(path))
                    self.assertEqual(path.read_bytes().decode(), text.replace("in-progress", "done", 1))

    def test_a_box_in_a_code_example_is_not_open_work(self):
        example = "   ```md\n   - [ ] template\n   ```\n"
        for name, text in (("a-brief.md", BRIEF_DONE.replace("- [x] `npm", example + "- [x] `npm")),
                           ("a-blueprint.md", BLUEPRINT_DONE.replace("4. [x]", example + "4. [x]"))):
            with self.subTest(name=name):
                path = self.write(name, text)
                self.edit(path)
                self.assertEqual(path.read_bytes().decode(), text.replace("in-progress", "done", 1))

    def test_line_endings_byte_order_mark_and_comment_survive(self):
        text = "\ufeff" + BRIEF_DONE.replace("status: in-progress", "status: in-progress  # draft or done").replace("\n", "\r\n")
        path = self.write("a-brief.md", text)
        self.edit(path, "Write")
        self.assertEqual(path.read_bytes().decode(), text.replace("in-progress", "done", 1))

    def test_only_the_front_matter_status_changes(self):
        text = BRIEF_DONE.replace("**Delivery:**", "```\nstatus: in-progress\n```\n\n**Delivery:**")
        path = self.write("a-brief.md", text)
        self.edit(path)
        self.assertEqual(path.read_bytes().decode(), text.replace("in-progress", "done", 1))

    def test_records_that_are_not_finished_are_left_alone(self):
        cases = {
            "open criterion": BRIEF_DONE.replace("- [x] `npm", "- [ ] `npm"),
            "draft": BRIEF_DONE.replace("in-progress", "draft", 1),
            "no status": BRIEF_DONE.replace("status: in-progress\n", ""),
            "already done": BRIEF_DONE.replace("in-progress", "done", 1),
            "open step": BLUEPRINT_DONE.replace("4. [x]", "4. [ ]"),
            "open blueprint criterion": BLUEPRINT_DONE.replace("- [x] Ship", "- [ ] Ship"),
            "unrelated": "---\nstatus: in-progress\n---\n\n# Notes\n\n- [x] a\n",
            "another plugin's plan": BLUEPRINT_DONE.replace("# Blueprint:", "# Plan:"),
            "nested open box": BRIEF_DONE.replace("- [x] `npm", "  - [ ] a sub-check\n- [x] `npm"),
            "open box after an unclosed fence": BRIEF_DONE.replace("- [x] `npm", "  ```\n  - [ ] a sub-check\n- [x] `npm"),
            "plus open box": BRIEF_DONE.replace("- [x] `npm", "+ [ ] another list\n- [x] `npm"),
            "numbered open box": BRIEF_DONE.replace("- [x] `npm", "1. [ ] numbered\n- [x] `npm"),
            "open box worded like a ticked one": BLUEPRINT_DONE.replace("- [x] Ship gates", "  - [ ] Toggling once\n- [x] Ship gates"),
            "open sub-step": BLUEPRINT_DONE.replace("4. [x]", "   1. [ ] a sub-step\n4. [x]"),
            "another plugin's plan quoting a blueprint": BLUEPRINT_DONE.replace("# Blueprint:", "# Plan:")
            .replace("## Verification", "## Verification\n\n```\n# Blueprint: example\n```"),
            "no criteria": BRIEF_DONE.split("**Acceptance")[0],
        }
        for name, text in cases.items():
            with self.subTest(case=name):
                path = self.write("a-brief.md", text)
                self.assertEqual(self.edit(path), "")
                self.assertEqual(path.read_bytes().decode(), text)

    def test_only_the_last_tick_counts_so_a_record_can_be_reopened(self):
        path = self.write("a-brief.md", BRIEF_DONE)
        self.assertEqual(self.edit(path, before=BRIEF_DONE.replace("in-progress", "done", 1)), "")
        self.assertEqual(path.read_text(encoding="utf-8"), BRIEF_DONE)
        self.assertIn("a-brief.md", self.edit(path, before=BRIEF))

    def test_an_indented_front_matter_end_does_not_expose_the_body(self):
        text = BRIEF_DONE.replace("20\n---\n", "20\n  ---\n") + "\nstatus: keep\n\n---\n"
        path = self.write("a-brief.md", text)
        self.edit(path)
        self.assertEqual(path.read_bytes().decode(), text.replace("in-progress", "done", 1))

    def test_a_record_outside_the_records_folder_is_left_alone(self):
        path = self.project / "a-brief.md"
        path.write_text(BRIEF_DONE, encoding="utf-8")
        self.assertEqual(self.edit(path), "")
        self.assertEqual(path.read_text(encoding="utf-8"), BRIEF_DONE)

    def test_a_worktree_entered_after_the_session_started_is_covered(self):
        self.branch()
        path = self.write("a-brief.md", BRIEF_DONE)
        other = self.dir / "other"
        other.mkdir()
        self.assertIn("a-brief.md", self.hook("Edit", {"file_path": str(path)}, project=other))

    def test_bad_input_is_silent(self):
        for tool_input in ({}, {"file_path": None}, {"file_path": str(self.records / "gone.md")}, None):
            with self.subTest(tool_input=tool_input):
                self.assertEqual(self.hook("Edit", tool_input), "")


class PullRequestTests(HookCase):
    def run_command(self, command, **kwargs):
        return self.hook("Bash", {"command": command}, **kwargs)

    def test_open_boxes_are_named_and_ticks_are_unchanged(self):
        self.branch()
        brief, plan = self.write("a-brief.md", BRIEF), self.write("a-blueprint.md", BLUEPRINT)
        self.commit()
        out = self.run_command("gh pr create --fill")
        for text in ("a-brief.md", "2 of 4", "A dialog opened from a menu item", "a-blueprint.md", "Mount the provider", "Ship gates pass"):
            self.assertIn(text, out)
        self.assertNotIn("Closing with Escape", out)
        self.assertEqual((brief.read_text(encoding="utf-8"), plan.read_text(encoding="utf-8")), (BRIEF, BLUEPRINT))

    def test_ticked_but_not_done_is_flagged(self):
        self.branch()
        self.write("a-brief.md", BRIEF_DONE)
        self.commit()
        self.assertIn("Set `status: done`", self.run_command("git push"))
        self.write("a-brief.md", BRIEF_DONE.replace("in-progress", "done", 1))
        self.commit()
        out = self.run_command("git push")
        self.assertIn("4 of 4", out)
        self.assertNotIn("Set `status: done`", out)

    def test_uncommitted_record_changes_are_flagged(self):
        self.branch()
        self.write("a-brief.md", BRIEF)
        self.commit()
        self.assertNotIn("not committed", self.run_command("git push"))
        self.write("a-brief.md", BRIEF_DONE.replace("in-progress", "done", 1))
        self.assertIn("not committed", self.run_command("git push"))

    def test_a_record_never_added_to_git_is_flagged(self):
        self.branch()
        self.write("a-brief.md", BRIEF)
        self.assertIn("not committed", self.run_command("git push"))

    def test_nested_open_boxes_are_named_and_block_the_done_prompt(self):
        self.branch()
        self.write("a-brief.md", BRIEF_DONE.replace("- [x] `npm", "  - [ ] a sub-check\n- [x] `npm"))
        self.commit()
        out = self.run_command("git push")
        self.assertIn("  - a sub-check", out)
        self.assertNotIn("Set `status: done`", out)

    def test_a_damaged_memory_file_is_ignored(self):
        self.branch()
        self.write("a-brief.md", BRIEF)
        self.commit()
        for text in ("[]", "null", "{"):
            with self.subTest(text=text):
                (self.project / ".git/devrelay-completion.json").write_text(text, encoding="utf-8")
                self.assertTrue(self.run_command("git push"))

    def test_repeat_pushes_are_silent_until_the_record_changes(self):
        self.branch()
        self.write("a-brief.md", BRIEF)
        self.commit()
        self.assertTrue(self.run_command("git push -u origin feature"))
        self.assertTrue(self.run_command("gh pr create --fill"), "the note cannot be posted before the PR exists")
        self.assertEqual(self.run_command("git push"), "")
        (self.project / "code.txt").write_text("x", encoding="utf-8")
        self.commit()
        self.assertEqual(self.run_command("git push"), "")
        self.write("a-brief.md", BRIEF.replace("- [ ] `npm", "- [x] `npm"))
        self.commit()
        self.assertIn("3 of 4", self.run_command("git push"))
        self.git("status")
        self.assertEqual(subprocess.run(["git", "status", "--porcelain"], cwd=self.project, env=self.env,
                                        capture_output=True, text=True).stdout, "", "the memory must stay out of the work tree")

    def test_silent_without_changed_records(self):
        self.assertEqual(self.run_command("git push"), "", "not a repository")
        self.write("old-brief.md", BRIEF)
        self.branch()
        self.assertEqual(self.run_command("git push"), "")
        self.write("draft-brief.md", BRIEF.replace("in-progress", "draft", 1))
        self.write("notes.md", "# Notes\n")
        self.commit()
        self.assertEqual(self.run_command("gh pr create"), "")

    def test_only_a_push_or_a_new_pull_request_counts(self):
        self.branch()
        self.write("a-brief.md", BRIEF)
        self.commit()
        for command in ("git status", 'git commit -m "then git push"', "echo gh pr create", "gh pr view 3", "git pushy"):
            with self.subTest(command=command):
                self.assertEqual(self.run_command(command), "")
        self.assertTrue(self.run_command("git add -A && git push"))
        self.assertTrue(self.run_command(f"git -C '{self.project}' push; gh pr create", cwd=self.dir))

    def test_the_default_branch_comes_from_origin(self):
        self.branch()
        self.git("branch", "-m", "main", "trunk")
        self.git("update-ref", "refs/remotes/origin/trunk", "trunk")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.write("a-brief.md", BRIEF)
        self.commit()
        self.assertIn("a-brief.md", self.run_command("git push"))

    def test_record_text_cannot_mention_people_or_break_the_note(self):
        self.branch()
        self.write("a-brief.md", BRIEF.replace("`npm test` exits 0.", "Ask @someone <!-- ![x](http://e.com/x.png) o/r#12 " + "long " * 100))
        self.commit()
        out = self.run_command("git push")
        for text in ("@someone", "<!-- !", "![x]", "r#12"):
            self.assertNotIn(text, out)
        self.assertLess(max(map(len, out.split("\n"))), 500)


class PluginTests(unittest.TestCase):
    def test_plugin_ships_the_hook(self):
        entries = json.loads((ROOT / "plugins/devrelay/hooks/hooks.json").read_text(encoding="utf-8"))["hooks"]["PostToolUse"]
        matchers = "|".join(e["matcher"] for e in entries for h in e["hooks"] if "/hooks/completion.py" in h["command"]).split("|")
        self.assertEqual(sorted(matchers), ["Bash", "Edit", "Write"])


if __name__ == "__main__":
    unittest.main()
