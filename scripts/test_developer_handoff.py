"""Developer handoff: work only a person can do, set apart in briefs and blueprints and followed by everything that reads them."""
import json
import re
import shutil
import subprocess
import unittest

import test_brief
import test_blueprint
import test_hub
from test_blueprint import blueprint
from test_brief import brief
from test_completion import BLUEPRINT_DONE, BRIEF_DONE, HOOK, HookCase
from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
hub = test_hub.hub
KEY = "Create the mail account and add its key as `MAIL_API_KEY`."
PHONE = "Check the sign-up page on a real phone."
SHIP = "Publish the release."


def brief_handoff(marks="   "):
    a, b, c = marks
    return (f"**Developer handoff:**\n\nBefore starting:\n\n- [{a}] {KEY}\n\nBefore merging:\n\n- [{b}] {PHONE}\n\n"
            f"After merge:\n\n- [{c}] {SHIP}\n\n")


def blueprint_handoff(marks="   "):
    a, b, c = marks
    return (f"## Developer Handoff\n\n### Before starting\n\n- [{a}] {KEY} Why you: it needs your card. Blocks: step 3. Confirm: say the key is set up.\n\n"
            f"### Before merging\n\n- [{b}] {PHONE}\n  Why you: no phone here. Confirm: the button shows.\n\n"
            f"### After merge\n\n- [{c}] {SHIP} Why you: only you may publish. Confirm: it is on the releases page.\n\n")


def with_brief(text, marks="   "):
    return text.replace("**Acceptance criteria:**", brief_handoff(marks) + "**Acceptance criteria:**")


def with_blueprint(text, marks="   "):
    return text.replace("## Steps", blueprint_handoff(marks) + "## Steps", 1)


BRIEF, BLUEPRINT = test_brief.SAMPLE, test_blueprint.VALID
EMPTY = "**Developer handoff:** None.\n\n"
BRIEF_CASES = {
    "open": (with_brief(BRIEF), set()),
    "all-ticked": (with_brief(BRIEF_DONE, "xxx"), {"ticked-not-done"}),
    "build-ticked-task-open": (with_brief(BRIEF_DONE, "xx "), set()),
    "done-with-open-task": (with_brief(BRIEF_DONE, "xx ").replace("in-progress", "done", 1), {"done-handoff"}),
    "done": (with_brief(BRIEF_DONE, "xxx").replace("in-progress", "done", 1), set()),
    "empty": (BRIEF.replace("**Delivery:**", EMPTY + "**Delivery:**"), {"handoff-empty"}),
    "no-checklist": (with_brief(BRIEF).replace("Before starting:\n", ""), {"handoff-list"}),
    "bold-names": (re.sub(r"^(Before \w+|After merge):$", r"**\1:**", with_brief(BRIEF), flags=re.M), set()),
    "nested-and-plus": (with_brief(BRIEF_DONE, "xxx").replace(f"- [x] {PHONE}", f"- [x] {PHONE}\n  - [ ] and a tablet\n+ [ ] and a laptop")
                        .replace("in-progress", "done", 1), {"done-handoff"}),
    "fenced": (with_brief(BRIEF_DONE, "xxx").replace(f"- [x] {SHIP}", f"- [x] {SHIP}\n\n```\n- [ ] example\n```").replace("in-progress", "done", 1), set()),
    "windows": (with_brief(BRIEF).replace("\n", "\r\n"), set()),
}
BLUEPRINT_CASES = {
    "open": (with_blueprint(BLUEPRINT), set()),
    "all-ticked": (with_blueprint(BLUEPRINT_DONE, "xxx"), {"ticked-not-done"}),
    "build-ticked-task-open": (with_blueprint(BLUEPRINT_DONE, "xx "), set()),
    "done-with-open-task": (with_blueprint(BLUEPRINT_DONE, "xx ").replace("in-progress", "done", 1), {"done-handoff"}),
    "no-why": (with_blueprint(BLUEPRINT).replace("Why you: only you may publish. ", ""), {"handoff-detail"}),
    "no-confirm": (with_blueprint(BLUEPRINT).replace(" Confirm: the button shows.", ""), {"handoff-detail"}),
    "no-blocks": (with_blueprint(BLUEPRINT).replace("Blocks: step 3. ", ""), {"handoff-detail"}),
    "empty": (BLUEPRINT.replace("## Steps", "## Developer Handoff\n\nNone.\n\n## Steps", 1), {"handoff-empty"}),
    "no-checklist": (with_blueprint(BLUEPRINT).replace("### Before starting\n", ""), {"handoff-list"}),
}


class CheckTests(unittest.TestCase):
    def test_tasks_land_on_their_checklist_in_both(self):
        for module, text in ((brief, with_brief(BRIEF)), (blueprint, with_blueprint(BLUEPRINT))):
            tasks = module.parse(text)["handoff"]
            self.assertEqual([task["when"] for task in tasks], ["Before starting", "Before merging", "After merge"])
            self.assertIn(KEY, tasks[0]["text"])  # word for word when a brief becomes a blueprint
            self.assertIn(PHONE, tasks[1]["text"])

    def test_rules(self):
        for module, cases in ((brief, BRIEF_CASES), (blueprint, BLUEPRINT_CASES)):
            for name, (text, expected) in cases.items():
                with self.subTest(module=module.__name__, case=name):
                    self.assertEqual({code for _, code, _ in module.check(module.parse(text))}, expected)

    def test_tasks_are_counted_apart_from_the_build(self):
        for module, plain, text in ((brief, BRIEF_DONE, with_brief(BRIEF_DONE, "x  ")), (blueprint, BLUEPRINT_DONE, with_blueprint(BLUEPRINT_DONE, "x  "))):
            before, after = module.progress(module.parse(plain)), module.progress(module.parse(text))
            self.assertNotIn("handoff", before)
            self.assertTrue(before["complete"])
            self.assertEqual(after, {**before, "complete": False, "handoff": {"done": 1, "total": 3}})

    def test_tasks_do_not_count_toward_the_brief_size_limit(self):
        at_limit = test_brief.padded(200)
        self.assertEqual(brief.parse(with_brief(at_limit))["lines"], 200 + 1)  # only the blank line before the next label
        last = BRIEF.rstrip("\n") + "\n\n" + brief_handoff().rstrip("\n") + "\n"
        self.assertEqual(brief.parse(last)["lines"], brief.parse(BRIEF)["lines"] + 1)


@unittest.skipUnless(shutil.which("node"), "node is not installed; the browser checks need it")
class BrowserTests(unittest.TestCase):
    def run_core(self, name, core, texts):
        shell = (SKILLS / f"implementation-{name}/assets/{name}.html").read_text(encoding="utf-8")
        code = re.search(r'<script id="blueprint-core">(.*?)</script>', shell, re.S)[1]
        if name == "brief":
            code += re.search(r'<script id="brief-view">(.*?)</script>', shell, re.S)[1]
        code += ("\nconst out = {}; for (const [k, t] of Object.entries(JSON.parse(require('fs').readFileSync(0, 'utf8')))) {"
                 f" const s = {core}.parse(t); out[k] = {{ issues: {core}.check(s).map((i) => [i.level, i.code, i.message]), progress: {core}.progress(s),"
                 f" handoff: s.handoff, lines: s.lines, prompt: {core}.buildPrompt(s, 'docs/devrelay/x.md') }}; }}"
                 " process.stdout.write(JSON.stringify(out));")
        done = subprocess.run(
            ["node", "-e", code], input=json.dumps(texts), capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_the_page_agrees_with_python(self):
        for name, core, module, cases in (("brief", "BriefCore", brief, BRIEF_CASES), ("blueprint", "BlueprintCore", blueprint, BLUEPRINT_CASES)):
            texts = {case: text for case, (text, _) in cases.items()}
            for case, found in self.run_core(name, core, texts).items():
                with self.subTest(module=name, case=case):
                    spec = module.parse(texts[case])
                    self.assertEqual(found["issues"], [list(issue) for issue in module.check(spec)])
                    self.assertEqual(found["progress"], module.progress(spec))
                    self.assertEqual(found["handoff"], spec["handoff"])
                    if name == "brief":
                        self.assertEqual(found["lines"], spec["lines"])

    def test_the_build_prompt_asks_for_what_the_build_needs_first(self):
        for name, core, plain, add in (("brief", "BriefCore", BRIEF, with_brief), ("blueprint", "BlueprintCore", BLUEPRINT, with_blueprint)):
            with self.subTest(module=name):
                out = {k: v["prompt"] for k, v in self.run_core(name, core, {"none": plain, "open": add(plain), "ready": add(plain, "x  ")}).items()}
                self.assertNotIn("Developer handoff", out["none"])
                self.assertIn("Before building, ask me about these tasks", out["open"])
                self.assertIn(KEY, out["open"])
                self.assertNotIn(PHONE, out["open"])
                self.assertNotIn("Before building, ask me", out["ready"])
                self.assertIn("only when I confirm it", out["ready"])


class HookTests(HookCase):
    def before(self, command):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.project)}
        done = subprocess.run(["python3", str(HOOK)], input=json.dumps(event), capture_output=True, text=True, timeout=30,
                              env={**self.env, "CLAUDE_PROJECT_DIR": str(self.project)})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout else {}

    def built(self, text):
        self.branch()
        path = self.write("a.md", text.replace("status: in-progress", "status: in-progress\nbranch: feature", 1))
        (self.project / "code.py").write_text("x = 1\n", encoding="utf-8")
        self.commit()
        return path

    def test_a_merge_names_the_open_tasks_that_come_before_it(self):
        self.built(with_brief(BRIEF_DONE, "x  "))
        reason = self.before("gh pr merge")["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn(f"Before merging: {PHONE}", reason)
        self.assertNotIn(SHIP, reason)
        self.assertNotIn(KEY, reason)
        self.assertIn(PHONE, json.dumps(self.before("gh pr create --fill")))

    def test_after_merge_tasks_never_hold_back_a_pull_request_or_merge(self):
        for text in (with_brief(BRIEF_DONE, "xx "), with_blueprint(BLUEPRINT_DONE, "xx ")):
            with self.subTest(text=text[:80]):
                self.setUp()
                self.built(text)
                self.assertEqual(self.before("gh pr merge"), {})
                self.assertEqual(self.before("gh pr create --fill"), {})

    def test_done_waits_for_the_last_developer_task(self):
        for add, text in ((with_brief, BRIEF_DONE), (with_blueprint, BLUEPRINT_DONE)):
            path = self.write("a.md", add(text, "xx "))
            self.assertEqual(self.hook("Edit", {"file_path": str(path)}), "")
            before = path.read_text(encoding="utf-8")
            path = self.write("a.md", add(text, "xxx"))
            self.assertIn("a.md", self.hook("Edit", {"file_path": str(path)}, response={"originalFile": before}))
            self.assertIn("status: done", path.read_text(encoding="utf-8"))

    def test_the_pull_request_note_and_the_commit_check_name_the_tasks(self):
        self.built(with_brief(BRIEF_DONE, "x  "))
        commit = self.hook("Bash", {"command": "git commit -m work"})
        self.assertIn(f"Before merging: {PHONE}", commit)
        self.assertIn("only when the developer confirms it", commit)
        self.assertNotIn(SHIP, commit)
        note = self.hook("Bash", {"command": "gh pr create --fill"})
        self.assertIn("Waiting on the developer:", note)
        self.assertIn(f"After merge: {SHIP}", note)

    def test_a_built_record_with_only_after_merge_tasks_is_not_offered_to_new_work(self):
        self.branch()
        self.write("a.md", with_brief(BRIEF_DONE, "xx "))
        (self.project / "code.py").write_text("x = 1\n", encoding="utf-8")
        self.git("checkout", "-q", "main")
        self.commit("merged")
        self.git("checkout", "-qb", "next")
        (self.project / "more.py").write_text("y = 1\n", encoding="utf-8")
        self.commit()
        self.assertEqual(self.hook("Bash", {"command": "git commit -m work"}), "")
        self.assertEqual(self.before("gh pr merge"), {})


class HubTests(unittest.TestCase):
    def test_open_tasks_reach_the_hub_and_ticked_ones_do_not(self):
        for kind, text in (("brief", with_brief(BRIEF_DONE, "x  ")), ("blueprint", with_blueprint(BLUEPRINT_DONE, "x  "))):
            tasks = hub.read_document(text, kind)["developerTasks"]
            self.assertEqual(len(tasks), 2)
            self.assertTrue(tasks[0].startswith(f"Before merging: {PHONE}"))
            self.assertTrue(tasks[1].startswith(f"After merge: {SHIP}"))
        self.assertNotIn("developerTasks", hub.read_document(BRIEF, "brief"))
        self.assertIn("developerTasks", hub.DOC_FIELDS)  # replaced as a whole when the record is read


class SkillTextTests(unittest.TestCase):
    def read(self, path):
        return (SKILLS / path).read_text(encoding="utf-8")

    def test_descriptions_say_which_spec_is_which_and_keep_their_triggers(self):
        wanted = {"brief": ("short spec", "implementation-blueprint, the full spec", '"create a brief"', '"scope this task"'),
                  "blueprint": ("full spec", "implementation-brief, the short spec", '"create a blueprint"', '"plan this build"')}
        for name, words in wanted.items():
            description = re.search(r"(?m)^description: (.+)$", self.read(f"implementation-{name}/SKILL.md"))[1]
            for word in words:
                self.assertIn(word, description)
            self.assertLessEqual(len(description), 1024)

    def test_every_builder_follows_the_handoff(self):
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/SKILL.md", "build-task/SKILL.md", "build-team/SKILL.md"):
            with self.subTest(path=path):
                text = self.read(path)
                self.assertIn("Before starting", text)
                self.assertRegex(text, r"If one is not ready, build")
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/SKILL.md", "build-task/SKILL.md", "build-team/references/sources/blueprint.md"):
            with self.subTest(path=path):
                self.assertRegex(self.read(path), r"(?i)tick a (developer )?task only when the developer confirms")
                self.assertIn("no developer task is open", self.read(path))

    def test_the_examples_in_the_skills_pass_the_check(self):
        example = re.search(r"```markdown\n(\*\*Developer handoff:\*\*.*?)```", self.read("implementation-brief/SKILL.md"), re.S)[1]
        spec = brief.parse(BRIEF.replace("**Delivery:**", example + "\n**Delivery:**"))
        self.assertEqual((len(spec["handoff"]), brief.check(spec)), (3, []))
        example = re.search(r"```markdown\n(## Developer Handoff.*?)```", self.read("implementation-blueprint/references/spec-format.md"), re.S)[1]
        spec = blueprint.parse(BLUEPRINT.replace("## Steps", example + "\n## Steps", 1))
        self.assertEqual((len(spec["handoff"]), blueprint.check(spec)), (3, []))


if __name__ == "__main__":
    unittest.main()
