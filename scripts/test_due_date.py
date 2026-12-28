"""Due dates on briefs and blueprints: the check, the overdue rule, both pages' chip and the plan hub.

A whole refresh writing and removing `due` is tested in test_hub.py."""
import importlib.util
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, SKILLS / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


brief = load("due_brief", "implementation-brief/scripts/brief.py")
hub = load("due_hub", "plan-hub/scripts/hub.py")
blueprint = brief.blueprint


def brief_text(due=None, status="approved"):
    line = "" if due is None else f"due: {due}\n"
    return (f"---\nstatus: {status}\nartifact: abc\n{line}---\n# Implementation brief: T\n\n"
            "**View:** [published page](https://claude.ai/artifact/ABC)\n\n**Goal:** g\n\n**Scope:** s\n\n"
            "**Acceptance criteria:**\n\n- [ ] c\n")


def plan_text(due=None):
    line = "" if due is None else f"due: {due}\n"
    return (f"---\n{line}---\n# Blueprint: T\n\n## Objective\n\nDone when: x\n\n## Steps\n\n"
            "1. Do. Why: w. Verify: v\n\n## Acceptance Criteria\n\n- [ ] c\n\n## Verification\n\nwalk\n")


BAD = ["2027-02-30", "1/8/2027", "2027-1-8", "20270108", "Friday", "2027-01-08T00:00:00Z", ""]
GOOD = [None, "none", "None", "2027-01-08", "2028-02-29"]


class CheckTests(unittest.TestCase):
    def codes(self, module, text):
        return [code for level, code, _ in module.check(module.parse(text)) if level == "error"]

    def test_only_a_real_date_none_or_no_key_passes(self):
        for module, make in ((brief, brief_text), (blueprint, plan_text)):
            for due in BAD:
                with self.subTest(module=module.__name__, due=due):
                    self.assertIn("due", self.codes(module, make(due)))
            for due in GOOD:
                with self.subTest(module=module.__name__, due=due):
                    self.assertNotIn("due", self.codes(module, make(due)))


class HubRecordTests(unittest.TestCase):
    def test_a_refresh_reads_the_date_and_drops_it_with_the_record(self):
        for make, kind in ((brief_text, "brief"), (plan_text, "blueprint")):
            self.assertEqual(hub.read_document(make("2027-01-08"), kind)["due"], "2027-01-08")
            for due in (None, "none", "2027-02-30"):
                self.assertNotIn("due", hub.read_document(make(due), kind))
        self.assertIn("due", hub.DOC_FIELDS)  # replaced as a whole with the rest of what a document says

    def test_the_building_update_writes_the_date_and_removes_it(self):
        with tempfile.TemporaryDirectory() as folder:
            record, saved = Path(folder) / "r.md", Path(folder) / "hub.json"
            saved.write_text(json.dumps({"slug": "hubslug"}), encoding="utf-8")
            old, hub.HUB_FILE = hub.HUB_FILE, saved
            try:
                record.write_text(brief_text("2027-01-08"), encoding="utf-8")
                self.assertEqual(hub.item(record)["data"]["due"], "2027-01-08")
                record.write_text(brief_text("none"), encoding="utf-8")
                self.assertEqual(hub.item(record)["data"]["due"], {"__delete__": True})
            finally:
                hub.HUB_FILE = old


# One row per rule: (due, status, today, overdue)
OVERDUE = [["2027-01-08", status, "2027-01-09", flagged] for status, flagged in
           (("draft", True), ("approved", True), ("in-progress", True), ("built", False), ("done", False), ("unknown", False))]
OVERDUE += [["2027-01-08", "draft", "2027-01-08", False], ["2027-01-08", "draft", "2027-01-07", False],
            ["2027-02-30", "draft", "2027-03-09", False], ["none", "draft", "2027-01-09", False], ["", "draft", "2027-01-09", False]]


@unittest.skipUnless(shutil.which("node"), "node is not installed; the page logic needs it")
class PageTests(unittest.TestCase):
    def run_node(self, script):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "t.js"
            path.write_text(script, encoding="utf-8")
            # Behind UTC, where reading "2027-01-08" as a moment would give January 7.
            done = subprocess.run(["node", str(path)], capture_output=True, text=True, timeout=60,
                                  env={**os.environ, "TZ": "America/New_York"})
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def core(self):
        html = blueprint.SHELL.read_text(encoding="utf-8")
        return html.split('<script id="blueprint-core">')[1].split("</script>")[0]

    def test_brief_and_blueprint_pages_flag_by_the_rule(self):
        got = self.run_node(self.core() + f"\nconsole.log(JSON.stringify({json.dumps(OVERDUE)}.map((r) => BlueprintCore.overdue(r[0], r[1], r[2]))));")
        self.assertEqual(got, [row[3] for row in OVERDUE])

    def test_the_chip_shows_the_same_day_and_says_overdue_in_words(self):
        got = self.run_node(self.core() + """
console.log(JSON.stringify([BlueprintCore.dueChips('2027-01-08', 'draft', '2027-01-09'), BlueprintCore.dueChips('2027-01-08', 'done', '2027-01-09'),
  BlueprintCore.dueChips('none', 'draft', '2027-01-09'), BlueprintCore.dueChips(undefined, 'draft', '2027-01-09'),
  BlueprintCore.localDate(new Date(2027, 0, 8, 23, 30))]));""")
        self.assertIn("Due: 2027-01-08", got[0][0])
        self.assertIn(">Overdue<", got[0][1])
        self.assertEqual(len(got[1]), 1)
        self.assertEqual(got[2:], [[], [], "2027-01-08"])
        for view, script in ((SKILLS / "implementation-brief/assets/brief.html", "brief-view"), (blueprint.SHELL, "blueprint-view")):
            self.assertIn("dueChips(", view.read_text(encoding="utf-8").split(f'id="{script}">')[1], view.name)

    def test_the_page_check_agrees_with_the_script(self):
        texts = [plan_text(due) for due in BAD + GOOD]
        got = self.run_node(self.core() + f"\nconsole.log(JSON.stringify({json.dumps(texts)}.map((t) => BlueprintCore.check(BlueprintCore.parse(t)).filter((i) => i.code === 'due').length)));")
        self.assertEqual(got, [1] * len(BAD) + [0] * len(GOOD))

    def test_the_hub_page_keeps_the_date_and_flags_by_the_same_rule(self):
        source = (SKILLS / "plan-hub/assets/hub.js").read_text(encoding="utf-8")
        rows = [{"id": str(n), "data": {"title": "t", "kind": "brief", "status": status, "due": due}} for n, (due, status, _, _) in enumerate(OVERDUE)]
        rows.append({"id": "undated", "data": {"title": "t", "kind": "brief", "status": "draft"}})
        got = self.run_node(source + f"""
const list = module.exports.items({json.dumps(rows)}, {{}}).shown;
const days = {json.dumps([row[2] for row in OVERDUE] + ["2027-01-09"])};
console.log(JSON.stringify(list.map((i, n) => [i.due, module.exports.overdue(i, days[n])])));""")
        real = lambda due: due if due == "2027-01-08" else ""
        self.assertEqual(got, [[real(r[0]), r[3]] for r in OVERDUE] + [["", False]])


if __name__ == "__main__":
    unittest.main()
