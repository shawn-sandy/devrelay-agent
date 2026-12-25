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

    def test_issue_holds_both_links_and_the_access_note(self):
        create = section("Create it")
        for rule in ("**Record:**", "**Page:**", "private unless shared", "comment here to ask <developer> for access",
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
