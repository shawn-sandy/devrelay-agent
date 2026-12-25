"""Tests for manage-setup's script: which setups it accepts, what a form holds, and what a save writes."""
import contextlib
import copy
import importlib.util
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

from validate_marketplace import ROOT

SKILL = ROOT / "plugins/devrelay/skills/manage-setup"
spec = importlib.util.spec_from_file_location("setup_script", SKILL / "scripts/setup.py")
setup = importlib.util.module_from_spec(spec)
spec.loader.exec_module(setup)

VALID = {
    "schema": 1, "id": "my-plugin", "title": "My Plugin setup", "usedBy": "skill", "scopes": ["personal", "project"],
    "outputs": [{"path": "settings.json", "format": "json"}],
    "fields": [
        {"key": "folder", "label": "Drafts folder", "type": "text", "required": True, "default": "drafts"},
        {"key": "tone", "label": "Tone", "type": "choice", "options": ["plain", "playful"], "default": "plain"},
        {"key": "reviewers", "label": "Reviewers", "type": "list", "showWhen": {"key": "tone", "is": "playful"}},
        {"key": "days", "label": "Days", "type": "number", "min": 1, "max": 7, "default": 3},
        {"key": "key", "label": "Mail key", "type": "env-name"},
    ],
}


def changed(**parts):
    return {**copy.deepcopy(VALID), **parts}


def with_field(**parts):
    return changed(fields=[{"key": "a", "label": "A", "type": "text", **parts}])


class CheckTests(unittest.TestCase):
    def refused(self, data, words):
        self.assertIn(words, "\n".join(setup.problems(data)))

    def test_the_documented_example_and_a_full_setup_are_accepted(self):
        text = (SKILL / "references/data.md").read_text(encoding="utf-8")
        self.assertEqual(setup.problems(json.loads(text.split("```json\n")[1].split("```")[0])), [])
        self.assertEqual(setup.problems(VALID), [])

    def test_unsafe_paths_are_refused(self):
        for path in ("/etc/x.json", "../x.json", "a/../../x.json", ".git/x.json", "a/.claude/x.json", ".x.json", "~/x.json", "C:/x.json",
                     "a\\x.json", "a//x.json", "./x.json", "", "a /x.json", "a./x.json", "x.json\n", None, 3):
            with self.subTest(path=path):
                self.assertTrue(setup.problems(changed(outputs=[{"path": path, "format": "json"}])))
        for path in ("AGENTS.md", "docs/claude.md"):
            self.refused(changed(outputs=[{"path": path, "format": "markdown"}]), "agent instructions")
        self.refused(changed(outputs=[{"path": "page.json", "format": "json"}]), "page.json")
        self.refused(changed(outputs=[{"path": "run.sh", "format": "json"}]), "must end in")

    def test_unknown_or_repeated_parts_are_refused(self):
        self.refused(changed(extra=1), "Unknown part")
        self.refused(with_field(typo=1), "unknown part")
        self.refused(with_field(type="date"), "unknown type")
        self.refused(changed(fields=VALID["fields"] + [VALID["fields"][0]]), "there twice")
        self.refused(changed(outputs=VALID["outputs"] * 2), "repeats the path")
        self.refused(changed(schema=True), "schema")
        self.refused(changed(id="../x"), "`id`")
        self.refused(changed(scopes=[]), "`scopes`")
        self.refused(changed(outputs=[{"path": "a.json", "format": "json", "fields": ["folder"]}]), "No output holds")
        self.refused(with_field(key="__proto__"), "needs a `key`")
        self.assertTrue(setup.problems([]))

    def test_values_in_a_setup_must_fit_their_fields(self):
        self.refused(with_field(type="number", default="3"), "default does not fit")
        self.refused(with_field(type="choice"), "needs `options`")
        self.refused(with_field(type="choice", options=["x"], default="y"), "default does not fit")
        self.refused(with_field(type="number", min=5, max=1), "in order")
        fields = copy.deepcopy(VALID["fields"])
        fields[2]["showWhen"] = {"key": "days", "is": True}  # true is not a number
        self.refused(changed(fields=[fields[3], fields[2]]), "cannot match")
        self.refused(changed(fields=fields), "an earlier field")

    def test_secrets_are_refused_as_a_question_and_as_a_value(self):
        for parts in ({"label": "API key"}, {"key": "apiKey"}, {"key": "db_password"}, {"key": "authToken"}, {"label": "Client secret", "type": "list"}):
            with self.subTest(parts=parts):
                self.refused(with_field(**parts), "env-name")
        self.assertEqual(setup.problems(with_field(key="maxTokens", type="number")), [])
        self.assertEqual(setup.problems(with_field(key="keyboard", label="Keyboard layout")), [])
        self.refused(with_field(default="ghp_" + "a" * 36), "secret key")
        self.assertIn("secret", setup.value_problem(VALID["fields"][4], "AKIA" + "A" * 16))

    def test_the_optional_words_are_checked(self):
        self.assertEqual(setup.problems(changed(spokenName="Acme settings", compatibility="Needs it's own Python")), [])
        for name in ("", "a", 'say "x"', "<b>", "x" * 41, "two\nlines", 3):
            self.refused(changed(spokenName=name), "spokenName")
        for line in ("", " ", "two\nlines", "x" * 501, 3):
            self.refused(changed(compatibility=line), "compatibility")

    def test_a_repeated_name_in_the_file_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "setup.json"
            file.write_text('{"id": "a", "id": "b"}', encoding="utf-8")
            with self.assertRaisesRegex(setup.SetupError, "twice"):
                setup.load_setup(file)


class FileCase(unittest.TestCase):
    """A clean home and two projects."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        for name in ("home", "one", "two"):
            (self.root / name).mkdir()
        self.home, self.one, self.two = (self.root / n for n in ("home", "one", "two"))
        patch = mock.patch.object(setup.Path, "home", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)

    def put(self, root, text, name="settings.json"):
        path = root / ".agent-setups/my-plugin" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((text if isinstance(text, str) else json.dumps(text)).encode("utf-8"))
        return path

    def save(self, values, data=VALID, scope="personal", project=None):
        """Open the form, change some values, and write. Returns what `write` returned."""
        opened = setup.form(data, scope, project)
        answers = {"openId": opened["openId"], "values": {**opened["values"], **values}}
        code = setup.diff(data, opened, answers, project)["confirm"]
        return setup.write(data, opened, answers, code, project)


class FormTests(FileCase):
    def test_defaults_then_personal_then_project(self):
        self.assertEqual(setup.form(VALID, "personal")["values"], {"folder": "drafts", "tone": "plain", "reviewers": [], "days": 3, "key": ""})
        self.put(self.home, {"tone": "playful", "days": 5})
        self.assertEqual(setup.form(VALID, "personal")["values"]["days"], 5)
        self.put(self.one, {"days": 7})
        opened = setup.form(VALID, "project", self.one)
        self.assertEqual((opened["values"]["tone"], opened["values"]["days"], opened["values"]["folder"]), ("playful", 7, "drafts"))
        self.assertEqual((opened["from"]["tone"], opened["from"]["days"], opened["from"]["folder"]), ("personal", "project", "default"))
        self.assertEqual(setup.form(VALID, "personal", self.one)["values"]["days"], 5)  # a personal form ignores the project
        self.assertEqual(opened["files"], [".agent-setups/my-plugin/settings.json"])
        self.assertEqual(setup.form(VALID, "personal")["files"], ["~/.agent-setups/my-plugin/settings.json"])

    def test_project_only(self):
        self.put(self.one, {"tone": "playful"})
        self.assertEqual(setup.show(changed(scopes=["project"]), self.one)["settings"]["tone"], "playful")
        with self.assertRaisesRegex(setup.SetupError, "no personal"):
            setup.form(changed(scopes=["project"]), "personal")

    def test_a_file_that_cannot_be_read_is_reported_and_left_alone(self):
        for text in ("{broken", "[1]", '{"days": NaN}', '{"a": 1, "a": 2}'):
            with self.subTest(text=text):
                path = self.put(self.home, text)
                with self.assertRaisesRegex(setup.SetupError, "left alone"):
                    setup.form(VALID, "personal")
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_a_saved_value_that_does_not_fit_is_named_and_the_default_used(self):
        self.put(self.home, {"days": "many", "tone": "loud"})
        opened = setup.form(VALID, "personal")
        self.assertEqual((opened["values"]["days"], opened["values"]["tone"]), (3, "plain"))
        self.assertEqual(len(opened["notes"]), 2)
        self.put(self.home, {"days": "", "folder": " ", "key": ""})  # blank is not a number, and a required setting is not blank
        opened = setup.form(VALID, "personal")
        self.assertEqual((opened["values"]["days"], opened["values"]["folder"], len(opened["notes"])), (3, "drafts", 2))

    def test_show_leaves_out_fields_that_do_not_apply(self):
        self.assertNotIn("reviewers", setup.show(VALID)["settings"])
        self.put(self.home, {"tone": "playful"})
        self.assertIn("reviewers", setup.show(VALID)["settings"])


class WriteTests(FileCase):
    def test_unknown_settings_survive_and_only_changes_are_written(self):
        path = self.put(self.home, {"mine": {"deep": [1]}, "tone": "plain", "folder": "drafts", "days": 3})
        result = self.save({"tone": "playful", "reviewers": ["Ana", "Zoë"]})
        self.assertEqual({c["key"] for c in result["changes"]}, {"tone", "reviewers"})
        self.assertEqual(json.loads(path.read_text(encoding="utf-8")),
                         {"mine": {"deep": [1]}, "tone": "playful", "folder": "drafts", "days": 3, "reviewers": ["Ana", "Zoë"]})
        self.assertEqual(self.save({}), {"written": [], "changes": []})

    def test_a_hidden_setting_is_not_required_and_is_removed(self):
        data = changed()
        data["fields"][2]["required"] = True
        path = self.put(self.home, {"tone": "playful", "reviewers": ["Ana"]})
        self.save({"tone": "plain"}, data)
        self.assertNotIn("reviewers", json.loads(path.read_text(encoding="utf-8")))
        with self.assertRaisesRegex(setup.SetupError, "Reviewers: This is required"):
            self.save({"tone": "playful"}, data)

    def test_a_project_file_holds_only_what_differs(self):
        self.put(self.home, {"tone": "playful"})
        self.save({"days": 6}, scope="project", project=self.one)
        self.assertEqual(json.loads((self.one / ".agent-setups/my-plugin/settings.json").read_text(encoding="utf-8")), {"days": 6})
        # Changed back to the person's own value, it leaves the project file, and the project follows them again.
        changes = self.save({"days": 3}, scope="project", project=self.one)["changes"]
        self.assertEqual([(c["from"], c["to"]) for c in changes], [(6, 3)])
        self.assertEqual(json.loads((self.one / ".agent-setups/my-plugin/settings.json").read_text(encoding="utf-8")), {})
        self.put(self.home, {"days": 5})
        self.assertEqual(setup.show(VALID, self.one)["settings"]["days"], 5)
        # A person can also blank a setting for one project.
        self.put(self.home, {"key": "MAIL_KEY"})
        self.save({"key": ""}, scope="project", project=self.one)
        self.assertEqual(setup.show(VALID, self.one)["settings"]["key"], "")

    def test_a_personal_change_after_the_project_form_opened_does_not_become_the_projects(self):
        opened = setup.form(VALID, "project", self.one)
        self.put(self.home, {"tone": "playful", "days": 6})
        answers = {"openId": opened["openId"], "values": {**opened["values"], "folder": "notes"}}
        self.assertEqual([c["key"] for c in setup.diff(VALID, opened, answers, self.one)["changes"]], ["folder"])

    def test_a_secret_put_in_a_file_by_hand_is_not_repeated(self):
        for key, value in (("folder", "ghp_" + "a" * 36), ("key", "hunter2"), ("folder", {"deep": [{"ghp_" + "b" * 36: 1}]})):
            with self.subTest(key=key):
                self.put(self.home, {key: value})
                changes = self.save({"folder": "x", "key": "MAIL_KEY"})["changes"]
                self.assertNotIn(json.dumps(value), json.dumps(changes))
                self.assertIn("not shown", json.dumps(changes))

    def test_answers_for_another_form_or_project_are_refused(self):
        opened = setup.form(VALID, "project", self.one)
        answers = {"openId": opened["openId"], "values": {**opened["values"], "days": 5}}
        with self.assertRaisesRegex(setup.SetupError, "earlier form"):
            setup.diff(VALID, opened, {**answers, "openId": "other"}, self.one)
        with self.assertRaisesRegex(setup.SetupError, "another project"):
            setup.diff(VALID, opened, answers, self.two)
        with self.assertRaisesRegex(setup.SetupError, "different setup"):
            setup.diff(changed(id="other"), opened, answers, self.one)
        with self.assertRaisesRegex(setup.SetupError, "changed since"):
            setup.diff(VALID, opened, {**answers, "values": {"gone": 1}}, self.one)
        more = changed(fields=VALID["fields"] + [{"key": "new", "label": "New", "type": "toggle", "default": True}])
        with self.assertRaisesRegex(setup.SetupError, "changed since.*new"):
            setup.diff(more, opened, answers, self.one)  # a field the person never saw
        self.assertEqual([*self.one.iterdir(), *self.two.iterdir()], [])

    def test_invalid_answers_write_nothing(self):
        for values in ({"folder": " "}, {"days": 9}, {"days": "3"}, {"days": True}, {"tone": "loud"}, {"key": "my key"}, {"folder": "a\nb"},
                       {"folder": "a\x00"}, {"tone": "playful", "reviewers": "Ana"}, {"tone": "playful", "reviewers": [""]}):
            with self.subTest(values=values), self.assertRaisesRegex(setup.SetupError, "Nothing was written"):
                self.save(values)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_only_shown_changes_can_be_written(self):
        opened = setup.form(VALID, "personal")
        answers = {"openId": opened["openId"], "values": {**opened["values"], "days": 5}}
        code = setup.diff(VALID, opened, answers)["confirm"]
        for wrong in (None, "", "000000000000"):
            with self.assertRaisesRegex(setup.SetupError, "Show the changes again"):
                setup.write(VALID, opened, answers, wrong)
        self.put(self.home, {"other": 1})  # someone else edits the file in between
        with self.assertRaisesRegex(setup.SetupError, "Show the changes again"):
            setup.write(VALID, opened, answers, code)

    def test_links_are_never_followed(self):
        outside = self.root / "outside"
        outside.mkdir()
        try:
            (self.one / ".agent-setups").symlink_to(outside, target_is_directory=True)
        except OSError:
            self.skipTest("links cannot be made here")
        with self.assertRaisesRegex(setup.SetupError, "is a link"):
            self.save({"days": 5}, scope="project", project=self.one)
        folder = self.two / ".agent-setups/my-plugin"
        folder.mkdir(parents=True)
        (folder / "settings.json").symlink_to(outside / "x.json")
        with self.assertRaisesRegex(setup.SetupError, "is a link"):
            self.save({"days": 5}, scope="project", project=self.two)
        self.assertEqual(list(outside.iterdir()), [])

    def test_a_stopped_write_leaves_every_old_file_whole(self):
        data = changed(outputs=[{"path": "a.json", "format": "json"}, {"path": "b.yaml", "format": "yaml"}])
        first, second = self.put(self.home, {"days": 1}, "a.json"), self.put(self.home, "days: 1\n", "b.yaml")
        before = first.read_bytes(), second.read_bytes()
        real, calls = os.replace, []

        def fail_second(source, target):
            calls.append(target)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(source, target)
        with mock.patch.object(setup.os, "replace", fail_second), self.assertRaisesRegex(setup.SetupError, "Nothing was written"):
            self.save({"days": 5}, data)
        self.assertEqual((first.read_bytes(), second.read_bytes()), before)
        self.assertEqual(sorted(p.name for p in first.parent.iterdir()), ["a.json", "b.yaml"])

    @unittest.skipIf(os.name == "nt", "file modes")
    def test_a_personal_file_is_private_and_an_existing_mode_is_kept(self):
        self.save({})
        path = self.home / ".agent-setups/my-plugin/settings.json"
        self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        path.chmod(0o640)
        self.save({"days": 5})
        self.assertEqual(path.stat().st_mode & 0o777, 0o640)

    def test_project_root_output(self):
        data = changed(scopes=["project"], outputs=[{"path": "docs/settings.json", "format": "json", "at": "project-root"}])
        self.save({}, data, "project", self.one)
        self.assertTrue((self.one / "docs/settings.json").is_file())


class FormatTests(FileCase):
    YAML = changed(outputs=[{"path": "s.yaml", "format": "yaml"}])
    MARKDOWN = changed(outputs=[{"path": "s.md", "format": "markdown"}])

    def test_yaml_keeps_comments_and_other_settings(self):
        path = self.put(self.home, "# mine\ntone: plain # quiet\nnested:\n  deep: [1, 2]\n  text: |\n    tone: loud\n\n# list\nreviewers:\n- 'Ana'\n- Bo\nfolder: \"a: b\"\n", "s.yaml")
        self.save({"tone": "playful", "days": 4}, self.YAML)
        text = path.read_text(encoding="utf-8")
        self.assertIn("# mine\n", text)
        self.assertIn('tone: "playful" # quiet\n', text)
        self.assertEqual(setup.show(self.YAML)["settings"]["tone"], "playful")
        self.assertIn("  text: |\n    tone: loud\n", text)
        self.assertEqual(yaml.safe_load(text), {"tone": "playful", "nested": {"deep": [1, 2], "text": "tone: loud\n"}, "reviewers": ["Ana", "Bo"], "folder": "a: b", "days": 4})

    def test_comments_of_a_changed_setting_stay(self):
        path = self.put(self.home, "folder: \"a # b\" # one\nreviewers: # two\n  - Ana\n  # three\n  - Bo\ntone: 'playful' # four\n", "s.yaml")
        for names in (["Cy"], ["Dee", "a # b"]):  # the second change reads what the first one wrote
            self.save({"folder": names[0], "reviewers": names}, self.YAML)
        text = path.read_text(encoding="utf-8")
        self.assertEqual([text.count(c) for c in ("# one", "# two", "# three", "# four")], [1, 1, 1, 1])
        self.assertEqual({k: yaml.safe_load(text)[k] for k in ("folder", "reviewers")}, {"folder": "Dee", "reviewers": ["Dee", "a # b"]})

    def test_what_is_written_reads_back_the_same_in_a_real_yaml_parser(self):
        for value in ("yes", "3", "a: b # c", "- x", 'q"\\', "Zoë 🎉", "{a}", "null", "'", "2026-01-01"):
            with self.subTest(value=value):
                self.save({"folder": value, "tone": "playful", "reviewers": [value, "x, y"]}, self.YAML)
                text = (self.home / ".agent-setups/my-plugin/s.yaml").read_text(encoding="utf-8")
                saved = yaml.safe_load(text)
                self.assertEqual((saved["folder"], saved["reviewers"]), (value, [value, "x, y"]))
                self.assertEqual(setup.show(self.YAML)["settings"]["folder"], value)

    def test_a_key_yaml_would_read_as_true_is_quoted(self):
        data = changed(outputs=[{"path": "s.yaml", "format": "yaml"}], fields=[{"key": "on", "label": "On", "type": "toggle"}])
        self.save({"on": True}, data)
        self.assertEqual(yaml.safe_load((self.home / ".agent-setups/my-plugin/s.yaml").read_text(encoding="utf-8")), {"on": True})
        self.assertIs(setup.show(data)["settings"]["on"], True)

    def test_yaml_it_cannot_read_is_left_alone(self):
        for text in ("- a\n- b\n", "{tone: plain}\n", "tone: &x plain\n", "tone: |\n  plain\n", "tone: plain\ntone: playful\n", "folder: a\n  b\n",
                     "tone: plain\n---\ntone: playful\n", "tone: {a: 1}\n", "reviewers:\n  - a: 1\n", "tone: \"plain\n"):
            with self.subTest(text=text):
                path = self.put(self.home, text, "s.yaml")
                with self.assertRaisesRegex(setup.SetupError, "left alone"):
                    self.save({"days": 5}, self.YAML)
                self.assertEqual(path.read_text(encoding="utf-8"), text)

    def test_markdown_body_and_line_endings_stay(self):
        body = "# Notes\r\n\r\n---\r\ntone: loud\r\n"
        path = self.put(self.home, "---\r\ntone: plain\r\nother: x\r\n---\r\n" + body, "s.md")
        self.save({"tone": "playful"}, self.MARKDOWN)
        text = path.read_bytes().decode("utf-8")
        self.assertTrue(text.endswith("---\r\n" + body))
        self.assertNotIn("\n", text.replace("\r\n", ""))
        self.assertEqual(setup.show(self.MARKDOWN)["settings"]["tone"], "playful")
        self.assertIn("other: x", text)

    def test_markdown_without_front_matter_gets_one_and_a_broken_one_is_left_alone(self):
        path = self.put(self.home, "# Notes\n", "s.md")
        self.save({"days": 5}, self.MARKDOWN)
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n") and text.endswith("---\n\n# Notes\n"))
        self.put(self.home, "---\ntone: plain\n# Notes\n", "s.md")
        with self.assertRaisesRegex(setup.SetupError, "no end"):
            setup.show(self.MARKDOWN)


class CommandTests(FileCase):
    def run_main(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = setup.main([str(a) for a in args])
        return code, out.getvalue(), err.getvalue()

    def test_the_whole_walk_from_the_command_line(self):
        file, form, answers = (self.root / n for n in ("setup.json", "form.json", "answers.json"))
        file.write_text(json.dumps(VALID), encoding="utf-8")
        self.assertEqual(self.run_main("check", file)[0], 0)
        self.assertIn("--scope", self.run_main("form", file)[2])
        form.write_text(self.run_main("form", file, "--scope", "project", "--project", self.one)[1], encoding="utf-8")
        opened = json.loads(form.read_text(encoding="utf-8"))
        answers.write_text(json.dumps({"openId": opened["openId"], "values": {**opened["values"], "days": 6}}), encoding="utf-8")
        common = (file, "--form", form, "--answers", answers, "--project", self.one)
        shown = json.loads(self.run_main("diff", *common)[1])
        self.assertEqual([(c["setting"], c["to"]) for c in shown["changes"]], [("Days", 6)])
        self.assertEqual(self.run_main("write", *common)[0], 1)
        self.assertEqual(self.run_main("write", *common, "--confirm", shown["confirm"])[0], 0)
        self.assertEqual(json.loads(self.run_main("show", file, "--project", self.one)[1])["settings"]["days"], 6)

    def test_page_joins_two_files_into_one_document(self):
        assets = self.root / "assets"
        assets.mkdir()
        (assets / "setup.html").write_text("<!DOCTYPE html><style>/*__SETUP_LOOK__*/</style><script>/*__SETUP_JS__*/</script>", encoding="utf-8")
        (assets / "setup.js").write_text("let a = '\\\\1';", encoding="utf-8")
        result = setup.page(self.root / "out.html", assets)
        self.assertEqual((self.root / "out.html").read_text(encoding="utf-8"), "<!DOCTYPE html><style></style><script>let a = '\\\\1';</script>")
        self.assertEqual(len(result["hash"]), 12)
        (assets / "setup.js").write_text("'</SCRIPT>'", encoding="utf-8")
        with self.assertRaises(setup.SetupError):
            setup.page(self.root / "out.html", assets)

    def test_a_look_is_put_in_the_page_with_its_fonts(self):
        folder = self.root / "look"
        (folder / "fonts").mkdir(parents=True)
        self.assertEqual(setup.look(folder), "")
        (folder / "fonts/a.woff2").write_bytes(b"font")
        (folder / "look.css").write_text("/* url(x) */ @font-face { src: url('fonts/a.woff2') format('woff2'); }\n:root { --radius: 2px; }", encoding="utf-8")
        css = setup.look(folder)
        self.assertIn('url("data:font/woff2;base64,Zm9udA==") format', css)
        self.assertIn("--radius: 2px", css)
        (self.root / "assets").mkdir()
        for name in ("setup.html", "setup.js"):
            (self.root / "assets" / name).write_bytes((SKILL / "assets" / name).read_bytes())
        plain = setup.page(self.root / "plain.html")["hash"]
        styled = setup.page(self.root / "styled.html", self.root / "assets")
        self.assertNotEqual(styled["hash"], plain)
        html = (self.root / "styled.html").read_text(encoding="utf-8")
        self.assertLess(html.index("--radius: 8px"), html.index("--radius: 2px"))

    def test_a_look_that_reaches_outside_is_refused(self):
        folder = self.root / "look"
        folder.mkdir()
        (self.root / "secret.woff2").write_bytes(b"x")
        (folder / "link.woff2").symlink_to(self.root / "secret.woff2")
        for css in ("@import 'a.css';", "a{background:url(https://x.test/a.woff2)}", "a{background:url(//x.test/a.woff2)}", "a{src:url(../secret.woff2)}",
                    "a{src:url(link.woff2)}", "a{src:url(none.woff2)}", "a{background:url(a.png)}", "a{background:u\\72l(https://x.test)}", "</style><script>",
                    "a{background:url('a.woff2' x)}", "a{background:image-set('https://x.test/a.png' 1x)}", "a{} /* open", "a{src:url()}"):
            with self.subTest(css=css), self.assertRaises(setup.SetupError):
                (folder / "look.css").write_text(css, encoding="utf-8")
                setup.look(folder)


if __name__ == "__main__":
    unittest.main()
