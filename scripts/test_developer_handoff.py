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


RELEASED = "After release: the installed version opens the page."


def after_release(text):
    """The record with one more check, which only the installed version can pass."""
    return re.sub(r"(\*\*Acceptance criteria:\*\*\n+|## Acceptance Criteria\n+)", lambda m: f"{m[0]}- [ ] {RELEASED}\n", text, count=1)


BRIEF, BLUEPRINT = test_brief.SAMPLE, test_blueprint.VALID


def ticked_release(text):
    return after_release(text).replace(f"- [ ] {RELEASED}", f"- [x] {RELEASED}")


def as_status(text, status):
    return text.replace("in-progress", status, 1)


EMPTY = "**Developer handoff:** None.\n\n"
BRIEF_CASES = {
    "open": (with_brief(BRIEF), set()),
    "all-ticked": (with_brief(BRIEF_DONE, "xxx"), {"ticked-not-done"}),
    "build-ticked-task-open": (with_brief(BRIEF_DONE, "xx "), {"ticked-not-done"}),
    "build-ticked-release-open": (after_release(BRIEF_DONE), {"ticked-not-done"}),
    "done-with-open-tasks": (as_status(with_brief(BRIEF_DONE), "done"), {"done-tasks"}),
    "built": (as_status(after_release(with_brief(BRIEF_DONE, "x  ")), "built"), set()),
    "built-with-an-open-check": (as_status(after_release(BRIEF), "built"), {"built-open"}),
    "built-with-a-nested-open-box": (as_status(after_release(BRIEF_DONE), "built").replace("- [x] `npm", "- [x] `npm test`\n  - [ ] a sub-check\n- [x] `npm"), set()),
    "built-with-nothing-open": (as_status(ticked_release(with_brief(BRIEF_DONE, "xxx")), "built"), {"ticked-not-done"}),
    "done-with-an-open-check": (with_brief(BRIEF).replace("in-progress", "done", 1), {"done-open"}),
    "done-with-a-check-after-release": (after_release(BRIEF_DONE).replace("in-progress", "done", 1), {"done-open"}),
    "done": (with_brief(BRIEF_DONE, "xxx").replace("in-progress", "done", 1), set()),
    "empty": (BRIEF.replace("**Delivery:**", EMPTY + "**Delivery:**"), {"handoff-empty"}),
    "no-checklist": (with_brief(BRIEF).replace("Before starting:\n", ""), {"handoff-list"}),
    "bold-names": (re.sub(r"^(Before \w+|After merge):$", r"**\1:**", with_brief(BRIEF), flags=re.M), set()),
    "nested-and-plus": (with_brief(BRIEF_DONE, "xxx").replace(f"- [x] {PHONE}", f"- [x] {PHONE}\n  - [ ] and a tablet\n+ [ ] and a laptop")
                        .replace("in-progress", "done", 1), {"done-tasks"}),
    "fenced": (with_brief(BRIEF_DONE, "xxx").replace(f"- [x] {SHIP}", f"- [x] {SHIP}\n\n```\n- [ ] example\n```").replace("in-progress", "done", 1), set()),
    "windows": (with_brief(BRIEF).replace("\n", "\r\n"), set()),
}
BLUEPRINT_CASES = {
    "open": (with_blueprint(BLUEPRINT), set()),
    "all-ticked": (with_blueprint(BLUEPRINT_DONE, "xxx"), {"ticked-not-done"}),
    "build-ticked-task-open": (with_blueprint(BLUEPRINT_DONE, "xx "), {"ticked-not-done"}),
    "build-ticked-release-open": (after_release(BLUEPRINT_DONE), {"ticked-not-done"}),
    "done-with-open-tasks": (as_status(with_blueprint(BLUEPRINT_DONE), "done"), {"done-tasks"}),
    "built": (as_status(after_release(with_blueprint(BLUEPRINT_DONE, "x  ")), "built"), set()),
    "built-with-an-open-check": (as_status(BLUEPRINT_DONE.replace("- [x] Ship", "- [ ] Ship"), "built"), {"built-open"}),
    "built-with-an-open-step": (as_status(after_release(BLUEPRINT_DONE), "built").replace("4. [x]", "4. [ ]"), {"built-open"}),
    "built-with-nothing-open": (as_status(ticked_release(with_blueprint(BLUEPRINT_DONE, "xxx")), "built"), {"ticked-not-done"}),
    "done-with-an-open-check": (with_blueprint(BLUEPRINT_DONE).replace("- [x] Ship", "- [ ] Ship").replace("in-progress", "done", 1), {"done-open"}),
    "done-with-a-check-after-release": (after_release(BLUEPRINT_DONE).replace("in-progress", "done", 1), {"done-open"}),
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
            self.assertEqual(after, {**before, "handoff": {"done": 1, "total": 3}})

    def test_the_warning_names_the_next_status(self):
        for module, done, add in ((brief, BRIEF_DONE, with_brief), (blueprint, BLUEPRINT_DONE, with_blueprint)):
            for text, wanted in ((done, "done"), (add(done), "built"), (after_release(done), "built"), (as_status(add(done, "xxx"), "built"), "done")):
                (message,) = [m for _, code, m in module.check(module.parse(text)) if code == "ticked-not-done"]
                self.assertTrue(message.endswith(f"set {wanted}"), message)

    def test_an_old_done_record_with_open_tasks_only_warns(self):
        for module, text in ((brief, with_brief(BRIEF_DONE)), (blueprint, with_blueprint(BLUEPRINT_DONE))):
            self.assertEqual([level for level, _, _ in module.check(module.parse(as_status(text, "done")))], ["warning"])

    def test_checks_after_the_release_are_counted_apart(self):
        for module, plain in ((brief, BRIEF_DONE), (blueprint, BLUEPRINT_DONE)):
            before = module.progress(module.parse(plain))
            self.assertNotIn("release", before)
            self.assertEqual(module.progress(module.parse(after_release(plain))), {**before, "release": {"done": 0, "total": 1}})
            self.assertEqual(module.progress(module.parse(ticked_release(plain)))["release"], {"done": 1, "total": 1})

    def test_only_build_checks_count_toward_the_brief_size_limit(self):
        at_limit = test_brief.with_criteria(6)
        for text, flagged in ((after_release(at_limit), False), (test_brief.with_criteria(7), True)):
            self.assertEqual("oversized" in {code for _, code, _ in brief.check(brief.parse(text))}, flagged)

    def test_a_task_counts_in_any_list_style(self):
        tasks = brief.parse(BRIEF_CASES["nested-and-plus"][0])["handoff"]
        self.assertEqual([task["done"] for task in tasks], [True, True, False, False, True])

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
                 f" handoff: s.handoff, lines: s.lines, label: BlueprintCore.progressLabel({core}.progress(s)), prompt: {core}.buildPrompt(s, 'docs/devrelay/x.md') }}; }}"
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
                self.assertNotRegex(out["open"], r"do not set `status: done`")
                for prompt in out.values():  # an agent without the skill still learns how to leave a check open
                    self.assertIn("`Blocked:`", prompt)
                    self.assertIn("`After release:`", prompt)

    def test_the_words_beside_the_bar_leave_out_what_is_zero(self):
        cases = {
            "going": (lambda add, text, open_text: after_release(add(open_text, "x  ")), ", 1 after release, 2 waiting on you"),
            "built": (lambda add, text, open_text: as_status(after_release(add(text, "x  ")), "built"), "Built, 1 after release, 2 waiting on you"),
            "no tasks": (lambda add, text, open_text: as_status(after_release(text), "built"), "Built, 1 after release"),
            "done": (lambda add, text, open_text: as_status(ticked_release(add(text, "xxx")), "done"), "Done"),
            "old done": (lambda add, text, open_text: as_status(add(text, "xx "), "done"), "Done, 1 waiting on you"),
        }
        for name, core, add, text, open_text, part in (
                ("brief", "BriefCore", with_brief, BRIEF_DONE, BRIEF, "50% · 2/4 build checks"),
                ("blueprint", "BlueprintCore", with_blueprint, BLUEPRINT_DONE, BLUEPRINT, "/2 build checks")):
            out = self.run_core(name, core, {case: make(add, text, open_text) for case, (make, _) in cases.items()})
            for case, (_, wanted) in cases.items():
                with self.subTest(module=name, case=case):
                    if case == "going":
                        self.assertIn(part + wanted, out[case]["label"])
                    else:
                        self.assertEqual(out[case]["label"], wanted)
            wrong = self.run_core(name, core, {"x": as_status(open_text, "built")})["x"]["label"]
            self.assertIn("build checks", wrong)  # a status that is not true does not hide the numbers

    def test_both_pages_show_the_words_and_the_lists(self):
        for name, spec in (("brief", "brief"), ("blueprint", "spec")):
            shell = (SKILLS / f"implementation-{name}/assets/{name}.html").read_text(encoding="utf-8")
            view = shell.split(f'<script id="{name}-view">')[1]
            self.assertRegex(view, r"byId\('progress-label'\)\.textContent = \w+\.progressLabel\(prog\)")
            # The brief's page lists the same checks with their code blocks taken out, so it has them in a variable of its own.
            self.assertRegex(view, rf"\.releaseChecks\((?:{spec}\.)?criteria\)")
            self.assertRegex(view, rf"\.buildChecks\((?:{spec}\.)?criteria\)")
            for heading in ("'Build checks'", ">After release</h2>", "'Yours'"):
                self.assertIn(heading, view)
            self.assertRegex(shell, r'role="progressbar" aria-labelledby="progress-label"')

    def test_a_built_record_has_no_build_prompt(self):
        for name, core, text in (("brief", "BriefCore", BRIEF_DONE), ("blueprint", "BlueprintCore", BLUEPRINT_DONE)):
            self.assertIsNone(self.run_core(name, core, {"x": as_status(after_release(text), "built")})["x"]["prompt"])


class HookTests(HookCase):
    def before(self, command):
        event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.project)}
        done = subprocess.run(["python3", str(HOOK)], input=json.dumps(event), capture_output=True, text=True, timeout=30,
                              env={**self.env, "CLAUDE_PROJECT_DIR": str(self.project)})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout else {}

    def built(self, text, status="in-progress"):
        self.branch()
        path = self.write("a.md", text.replace("status: in-progress", f"status: {status}\nbranch: feature", 1))
        (self.project / "code.py").write_text("x = 1\n", encoding="utf-8")
        self.commit()
        return path

    def test_a_merge_names_the_open_tasks_that_come_before_it(self):
        self.built(with_brief(BRIEF_DONE, "x  "))
        reason = self.before("gh pr merge")["hookSpecificOutput"]["permissionDecisionReason"]
        self.assertIn(f"Before merging: {PHONE}", reason)
        self.assertNotIn(SHIP, reason.split("For information")[0])
        self.assertNotIn(KEY, reason)
        self.assertIn(PHONE, json.dumps(self.before("gh pr create --fill")))

    def test_after_merge_tasks_never_hold_back_a_pull_request_or_merge(self):
        for text in (with_brief(BRIEF_DONE, "xx "), with_blueprint(BLUEPRINT_DONE, "xx ")):
            with self.subTest(text=text[:80]):
                self.setUp()
                self.built(text)
                self.assertNotIn("permissionDecision", self.before("gh pr merge")["hookSpecificOutput"])
                self.assertEqual(self.before("gh pr create --fill"), {})

    def test_a_merge_lists_what_comes_after_it_without_asking(self):
        for text in (after_release(with_brief(BRIEF_DONE, "xx ")), after_release(with_blueprint(BLUEPRINT_DONE, "xx "))):
            for status in ("in-progress", "built"):
                with self.subTest(text=text[:80], status=status):
                    self.setUp()
                    self.built(text, status)
                    out = self.before("gh pr merge")
                    self.assertNotIn("permissionDecision", out["hookSpecificOutput"])
                    self.assertIn(RELEASED, out["systemMessage"])
                    self.assertIn(f"After merge: {SHIP}", out["systemMessage"])

    def test_a_merge_question_keeps_what_comes_after_it_apart(self):
        self.built(after_release(with_brief(BRIEF, "xx ")))
        reason = self.before("gh pr merge")["hookSpecificOutput"]["permissionDecisionReason"]
        needs, later = reason.split("For information", 1)
        self.assertIn("A dialog opened", needs)
        self.assertIn("2 of 4 checked", needs)
        for text in (RELEASED, SHIP):
            self.assertNotIn(text, needs)
            self.assertIn(text, later)

    def test_a_built_record_is_followed_to_the_merge_and_after_it(self):
        self.built(after_release(with_brief(BRIEF_DONE, "x  ")), "built")
        self.assertIn(PHONE, self.before("gh pr merge")["hookSpecificOutput"]["permissionDecisionReason"])
        note = self.hook("Bash", {"command": "gh pr create --fill"})
        for text in ("built, 4 of 4", RELEASED, f"After merge: {SHIP}"):
            self.assertIn(text, note)
        self.assertNotIn("Set `status:", note)
        self.assertIn(RELEASED, self.hook("Bash", {"command": "gh pr merge 3"}))

    def test_a_built_record_with_an_open_build_check_is_named(self):
        self.built(BRIEF, "built")
        self.assertIn("It says `built` with open boxes", self.hook("Bash", {"command": "git commit -m work"}))
        self.assertEqual(self.before("gh pr merge")["hookSpecificOutput"]["permissionDecision"], "ask")

    def tick(self, before, after):
        """The status the hook leaves behind when an edit turns `before` into `after`."""
        path = self.write("a.md", after)
        note = self.hook("Edit", {"file_path": str(path)}, response={"originalFile": before})
        text = path.read_text(encoding="utf-8")
        status = re.search(r"(?m)^status: (\S+)", text)[1]
        self.assertEqual(text, after.replace(re.search(r"(?m)^status: \S+", after)[0], f"status: {status}", 1))
        self.assertEqual(bool(note), text != after)
        return status

    def test_the_last_build_tick_sets_built_while_something_else_is_open(self):
        for add, text in ((with_brief, BRIEF_DONE), (with_blueprint, BLUEPRINT_DONE)):
            for finished in (add(text), after_release(text), after_release(add(text, "xxx"))):
                with self.subTest(text=finished[:90]):
                    self.assertEqual(self.tick(finished.replace("- [x] `npm", "- [ ] `npm").replace("- [x] Ship", "- [ ] Ship"), finished), "built")
            self.assertEqual(self.tick(text.replace("- [x]", "- [ ]", 1), text), "done")

    def test_the_last_tick_of_a_built_record_sets_done(self):
        for add, text in ((with_brief, BRIEF_DONE), (with_blueprint, BLUEPRINT_DONE)):
            built = as_status(add(text, "xxx"), "built")
            with self.subTest(text=text[:80]):
                self.assertEqual(self.tick(after_release(built), ticked_release(built)), "done")
                self.assertEqual(self.tick(as_status(add(text, "xx "), "built"), built), "done")
                self.assertEqual(self.tick(as_status(add(text, "x  "), "built"), as_status(add(text, "xx "), "built")), "built")
                self.assertEqual(self.tick(after_release(as_status(add(text, "xx "), "built")), after_release(built)), "built")

    def test_the_last_build_tick_counts_even_when_the_edit_adds_later_work(self):
        for add, text in ((with_brief, BRIEF_DONE), (with_blueprint, BLUEPRINT_DONE)):
            before = text.replace("- [x] `npm", "- [ ] `npm").replace("- [x] Ship", "- [ ] Ship")
            for after in (after_release(text), add(text), after_release(add(text))):
                self.assertEqual(self.tick(before, after), "built")

    def test_a_done_record_with_an_open_check_after_the_release_is_still_named(self):
        self.built(after_release(BRIEF_DONE), "done")
        self.assertIn(RELEASED, self.hook("Bash", {"command": "gh pr merge 3"}))

    def test_an_open_build_check_holds_built_back(self):
        for add, text in ((with_brief, BRIEF_DONE), (with_blueprint, BLUEPRINT_DONE)):
            still_open = add(text, "xxx").replace("- [x] `npm", "- [ ] `npm").replace("- [x] Ship", "- [ ] Ship")
            self.assertEqual(self.tick(still_open.replace("- [x]", "- [ ]", 1), still_open), "in-progress")

    def test_a_record_someone_reopened_stays_open(self):
        for text in (with_brief(BRIEF_DONE), after_release(BRIEF_DONE)):
            self.assertEqual(self.tick(as_status(text, "built"), text), "in-progress")

    def test_a_done_record_still_asks_about_what_comes_before_the_merge(self):
        self.built(with_brief(BRIEF_DONE, "x  ").replace("status: in-progress", "status: done\nbranch: feature", 1))
        out = self.before("gh pr merge")["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "ask")
        self.assertIn(f"Before merging: {PHONE}", out["permissionDecisionReason"])
        commit = self.hook("Bash", {"command": "git commit -m work"})
        self.assertIn(PHONE, commit)
        self.assertNotIn("in-progress", commit)  # it is rightly done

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
                self.assertRegex(self.read(path), r"`built`|status: built")
                self.assertNotRegex(self.read(path), r"(?i)do not hold (it back|back `done`)")

    def test_every_builder_runs_its_checks_and_shows_what_is_open_before_a_merge(self):
        for path in ("implementation-brief/SKILL.md", "implementation-blueprint/SKILL.md", "implementation-blueprint/references/sync.md",
                     "build-task/SKILL.md", "build-team/SKILL.md"):
            with self.subTest(path=path):
                self.assertIn("references/checks.md" if "sync" not in path else "`checks.md`", self.read(path))
        rules = self.read("implementation-blueprint/references/checks.md")
        for word in ("`Blocked:`", "`After release:`", "`Accepted:", "Before merging"):
            self.assertIn(word, rules)
        example = re.search(r"```markdown\n(.*?)```", rules, re.S)[1]
        found = brief.parse(BRIEF.split("**Acceptance criteria:**")[0] + "**Acceptance criteria:**\n" + example)["criteria"]
        self.assertTrue(blueprint.reason(found[0]["text"]))  # the example is one the hook accepts
        self.assertTrue(blueprint.is_after_release(found[1]["text"]))

    def test_the_examples_in_the_skills_pass_the_check(self):
        example = re.search(r"```markdown\n(\*\*Developer handoff:\*\*.*?)```", self.read("implementation-brief/SKILL.md"), re.S)[1]
        spec = brief.parse(BRIEF.replace("**Delivery:**", example + "\n**Delivery:**"))
        self.assertEqual((len(spec["handoff"]), brief.check(spec)), (3, []))
        example = re.search(r"```markdown\n(## Developer Handoff.*?)```", self.read("implementation-blueprint/references/spec-format.md"), re.S)[1]
        spec = blueprint.parse(BLUEPRINT.replace("## Steps", example + "\n## Steps", 1))
        self.assertEqual((len(spec["handoff"]), blueprint.check(spec)), (3, []))


if __name__ == "__main__":
    unittest.main()
