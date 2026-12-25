"""Approved briefs and blueprints offer an issue once, and their views link to it."""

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
URL = "https://github.com/octo/app/issues/42"


def text(path):
    return (SKILLS / path).read_text(encoding="utf-8")


ISSUE = text("implementation-blueprint/references/issue.md")


def section(name):
    return ISSUE.split(f"## {name}\n", 1)[1].split("\n## ", 1)[0]


class IssueRuleTests(unittest.TestCase):
    def test_both_skills_ask_after_the_record_is_saved(self):
        for skill, saved in (("implementation-brief", "save the final brief as a markdown record"),
                             ("implementation-blueprint", "set `status: approved` and save the record")):
            with self.subTest(skill=skill):
                body = text(f"{skill}/SKILL.md")
                self.assertEqual(body.count('"Create an issue for this in owner/name, at Medium priority?"'), 1)
                self.assertLess(body.index(saved), body.index('"Create an issue for this in owner/name, at Medium priority?"'))
                self.assertIn("references/issue.md", body)
                self.assertIn("without waiting", body)
                self.assertIn("is not a yes to the issue", body)

    def test_the_link_from_the_brief_skill_resolves(self):
        path = re.search(r"`(\.\./[^`]*issue\.md)`", text("implementation-brief/SKILL.md"))[1]
        self.assertTrue((SKILLS / "implementation-brief" / path).resolve().is_file())

    def test_when_not_to_ask_and_how_answers_are_kept(self):
        ask = section("When to ask")
        for rule in ("about a draft", "already has `issue:`", "started from an existing issue", "`issue: none`",
                     "No answer, or no one to ask:** create nothing", "whether it is public"):
            self.assertIn(rule, ask)

    def test_the_issue_is_a_summary_and_not_a_copy(self):
        body = re.search(r"```markdown\n(.*?)```", section("Create it"), re.S)[1]
        self.assertIn("two to four plain sentences", body)
        for copied in ("Scope", "Acceptance", "Steps", "- [ ]", "**Goal:**"):
            self.assertNotIn(copied, body)
        self.assertIn("never from the issue", section("While building"))

    def test_the_question_names_the_push_and_who_can_read_it(self):
        ask = section("When to ask")
        self.assertIn("a yes also pushes the spec, and only that file", ask)
        self.assertIn("anyone will be able to read the issue and the spec", ask)
        self.assertIn("Commit and push nothing", ask)
        for skill, name in (("implementation-brief", "brief"), ("implementation-blueprint", "blueprint")):
            body = text(f"{skill}/SKILL.md")
            self.assertIn(f"a yes also pushes the {name}, and only that file", body)
            self.assertIn(f"the issue and the {name} can then be read by anyone", body)

    def test_issue_holds_both_links_and_the_access_note(self):
        create = section("Create it")
        for rule in ("**Brief:**", "**Blueprint:**", "**Page:**", "private unless shared", "comment here to ask <developer> for access",
                     "never shares the page", "blob/<commit>/<path>", "write the path as plain text",
                     "one copy-ready block", "Create one issue"):
            self.assertIn(rule, create)

    def test_building_labels_and_closes(self):
        building = section("While building")
        for rule in ("in-progress label", "`Refs #<number>`", "`Closes #<number>`", "remove the label",
                     "only the last one says `Closes`", "keep building"):
            self.assertIn(rule, building)

    def test_an_issue_recorded_mid_build_catches_up(self):
        record = section("Record it")
        for rule in ("already started", "add the in-progress label", "every open pull request", "already `built` or `done`, skip the label"):
            self.assertIn(rule, record)

    def test_every_builder_follows_the_issue_rules(self):
        for path in ("build-task/SKILL.md", "build-team/references/sources/blueprint.md",
                     "implementation-blueprint/references/sync.md"):
            self.assertIn("issue.md`", text(path), path)

    def test_the_key_and_link_line_change_no_check(self):
        for value in (URL, "none"):
            for module, record in ((brief, SAMPLE), (blueprint, VALID)):
                with self.subTest(value=value, module=module.__name__):
                    linked = record.replace("---\n", f"---\nissue: {value}\n", 1)
                    linked = re.sub(r"^(# .*)$", rf"\1\n\n**Issue:** [#42]({URL})", linked, count=1, flags=re.M)
                    before, after = module.parse(record), module.parse(linked)
                    self.assertEqual(after["meta"]["issue"], value)
                    self.assertEqual(module.check(before), module.check(after))
                    self.assertEqual(module.progress(before), module.progress(after))


@unittest.skipUnless(shutil.which("git") and shutil.which("sh"), "git or sh is not installed")
class PushTests(unittest.TestCase):
    """Runs the commands issue.md gives, in a throwaway repository."""

    SPEC = "docs/devrelay/2026-12-26-greet-brief.md"

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.remote, self.repo = Path(folder.name, "remote.git"), Path(folder.name, "work")
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)
        for key, value in (("user.name", "Test"), ("user.email", "test@example.com"), ("commit.gpgsign", "false")):
            self.git("config", key, value)
        for name in ("app.py", "notes.md"):
            (self.repo / name).write_text("one\n", encoding="utf-8")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        self.git("remote", "add", "origin", str(self.remote))
        self.git("push", "-q", "-u", "origin", "main")
        (self.repo / self.SPEC).parent.mkdir(parents=True)
        (self.repo / self.SPEC).write_text("# Implementation brief: Greet\n", encoding="utf-8")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()

    def commands(self, starts="git fetch"):
        lines = re.search(rf"```sh\n({starts}.*?)```", section("Push the spec first"), re.S)[1].strip().splitlines()
        fill = {"<branch>": "feat/greet", "<spec>": self.SPEC, "<title>": "Greet"}
        return [re.sub(r"<\w+>", lambda found: fill[found[0]], line) for line in lines]

    def sh(self, *lines):
        return subprocess.run(["sh", "-ec", "\n".join(lines)], cwd=self.repo, capture_output=True, text=True)

    def test_only_the_spec_goes_up_and_other_changes_stay(self):
        (self.repo / "app.py").write_text("staged\n", encoding="utf-8")
        self.git("add", "app.py")
        (self.repo / "notes.md").write_text("not staged\n", encoding="utf-8")
        result = self.sh(*self.commands())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.git("diff", "--name-only", "origin/main", "origin/feat/greet"), self.SPEC)
        self.assertEqual(self.git("rev-parse", "origin/feat/greet"), result.stdout.strip().splitlines()[-1])
        self.assertEqual(self.git("diff", "--cached", "--name-only"), "app.py")
        self.assertEqual(self.git("diff", "--name-only"), "notes.md")
        self.assertEqual(self.git("ls-remote", "origin", "main").split()[0], self.git("rev-parse", "main"))

    def state(self):
        return [self.git(*args) for args in (("rev-parse", "HEAD"), ("branch", "--list"), ("status", "--short", "-uall"),
                                             ("ls-remote", "--heads", "origin"))]

    def test_someone_elses_unpushed_commits_stop_it(self):
        self.git("commit", "-q", "--allow-empty", "-m", "mine, not pushed")
        before = self.state()
        self.assertNotEqual(self.sh(*self.commands()).returncode, 0)
        self.assertEqual(self.state(), before)

    @unittest.skipIf(sys.platform == "win32", "needs a hook that can run")
    def test_a_rejected_push_can_be_undone(self):
        hook = self.remote / "hooks/pre-receive"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
        hook.chmod(0o755)
        (self.repo / "app.py").write_text("staged\n", encoding="utf-8")
        self.git("add", "app.py")
        (self.repo / "notes.md").write_text("not staged\n", encoding="utf-8")
        before = self.state()
        self.assertNotEqual(self.sh(*self.commands()).returncode, 0)
        self.assertNotEqual(self.state(), before)
        undone = self.sh(*self.commands("git reset"))
        self.assertEqual(undone.returncode, 0, undone.stderr)
        self.assertEqual(self.state(), before)

    def test_a_clone_that_tracks_no_remote_branches_can_still_push(self):
        self.git("config", "--unset-all", "remote.origin.fetch")
        self.git("update-ref", "-d", "refs/remotes/origin/main")
        result = self.sh(*self.commands())
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("feat/greet", self.git("ls-remote", "--heads", "origin"))

    def test_without_a_remote_nothing_is_committed(self):
        self.git("remote", "remove", "origin")
        before = self.git("rev-parse", "HEAD")
        self.assertNotEqual(self.sh(*self.commands()).returncode, 0)
        self.assertEqual((self.git("rev-parse", "HEAD"), self.git("branch", "--show-current")), (before, "main"))
        for rule in ("It cannot be pushed", "with the path as plain text", "Never force a push"):
            self.assertIn(rule, section("Push the spec first"))


class IssueViewTests(unittest.TestCase):
    def test_both_views_show_the_issue(self):
        for path in ("implementation-blueprint/assets/blueprint.html", "implementation-brief/assets/brief.html"):
            self.assertIn('<a href="${esc(issue.url)}"', text(path), path)

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_only_web_addresses_become_links(self):
        core = re.search(r'<script id="blueprint-core">(.*?)</script>',
                         text("implementation-blueprint/assets/blueprint.html"), re.S)[1]
        cases = [URL, "https://gitlab.com/o/a/-/issues/7", URL + "#note", "https://example.com/x", "none", "", None,
                 "javascript:alert(1)", 'https://x.test/"onload=1']
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "issue.cjs"
            script.write_text(core + "\nconst c = JSON.parse(require('fs').readFileSync(0, 'utf8'));\n"
                              "process.stdout.write(JSON.stringify(c.map((v) => module.exports.issueLink(v === null ? undefined : v))));\n",
                              encoding="utf-8")
            result = subprocess.run(["node", str(script)], input=json.dumps(cases), capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        labels = [link and link["label"] for link in json.loads(result.stdout)]
        self.assertEqual(labels, ["Issue #42", "Issue #7", "Issue #42", "Issue", None, None, None, None, None])


if __name__ == "__main__":
    unittest.main()
