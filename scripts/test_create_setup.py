"""Tests for create-setup's script: the copy it puts in a plugin, and the typed reader it writes for a mod."""
import copy
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

import yaml

from test_setup import VALID
from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
spec = importlib.util.spec_from_file_location("bundle", SKILLS / "create-setup/scripts/bundle.py")
bundle = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bundle)
script = bundle.load_script()


class BundleCase(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.plugin = self.root / "greeter"
        (self.plugin / ".claude-plugin").mkdir(parents=True)
        (self.plugin / ".claude-plugin/plugin.json").write_text('{"name": "greeter", "version": "1.0.0"}', encoding="utf-8")
        self.skill = self.plugin / "skills/greet"
        self.skill.mkdir(parents=True)
        (self.skill / "SKILL.md").write_text("---\nname: greet\ndescription: Greets.\n---\n", encoding="utf-8")
        self.file = self.root / "setup.json"
        self.put()

    def put(self, **parts):
        self.data = {**copy.deepcopy(VALID), **parts}
        self.file.write_text(json.dumps(self.data), encoding="utf-8")

    def tree(self, folder):
        return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*") if p.is_file()}


class CopyTests(BundleCase):
    def test_nothing_is_written_without_write(self):
        before = self.tree(self.root)
        result = bundle.bundle(self.plugin, self.file)
        self.assertEqual((result["name"], result["written"], self.tree(self.root)), ("setup", False, before))

    def test_the_copy_runs_with_no_devrelay_beside_it(self):
        for target in (self.plugin, self.skill, self.plugin / "skills"):
            with self.subTest(target=target.name):
                shutil.rmtree(self.plugin / "skills/setup", ignore_errors=True)
                self.assertEqual(bundle.bundle(target, self.file, write=True)["folder"], str(self.plugin / "skills/setup"))
        moved, home = self.root / "elsewhere", self.root / "home"
        shutil.move(self.plugin / "skills/setup", moved)
        home.mkdir()
        env = {**os.environ, "HOME": str(home), "USERPROFILE": str(home)}

        def run(*args):
            done = subprocess.run([sys.executable, "-I", "scripts/setup.py", *map(str, args)], cwd=moved, env=env, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            return json.loads(done.stdout)
        opened = run("form", "setup.json", "--scope", "personal")
        form, answers = self.root / "form.json", self.root / "answers.json"
        form.write_text(json.dumps(opened), encoding="utf-8")
        answers.write_text(json.dumps({"openId": opened["openId"], "values": {**opened["values"], "days": 6}}), encoding="utf-8")
        given = ("setup.json", "--form", form, "--answers", answers)
        run("write", *given, "--confirm", run("diff", *given)["confirm"])
        self.assertEqual(run("show", "setup.json")["settings"]["days"], 6)
        self.assertIn("html", (Path(run("page", self.root / "page.html")["page"])).read_text(encoding="utf-8"))

    def test_the_copy_is_a_valid_skill_with_its_own_name(self):
        self.put(title='Greeter "setup": notes')
        bundle.bundle(self.plugin, self.file, write=True)
        folder = self.plugin / "skills/setup"
        text = (folder / "SKILL.md").read_text(encoding="utf-8")
        front = yaml.safe_load(re.match(r"---\n(.*?)\n---\n", text, re.S)[1])
        self.assertEqual(front["name"], "setup")
        self.assertIn("open greeter setup", front["description"])
        self.assertNotIn("DevRelay", text)
        body = (SKILLS / "manage-setup/SKILL.md").read_text(encoding="utf-8").split("\n# Manage Setup\n")[1]
        self.assertTrue(text.endswith(body))
        meta = yaml.safe_load((folder / "agents/openai.yaml").read_text(encoding="utf-8"))
        self.assertEqual(meta["interface"]["display_name"], 'Greeter "setup": notes')
        self.assertTrue((folder / meta["interface"]["icon_small"]).is_file())
        for name in re.findall(r"`((?:references|scripts|assets)/[\w./-]+)`", text):
            self.assertTrue((folder / name).is_file(), name)
        mark = json.loads((folder / bundle.MARK).read_text(encoding="utf-8"))
        self.assertEqual(mark["version"], json.loads((ROOT / "plugins/devrelay/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"])

    def test_the_license_travels_with_the_copy(self):
        self.assertEqual((SKILLS / "manage-setup/LICENSE.txt").read_bytes(), (ROOT / "LICENSE").read_bytes())
        self.assertIn("LICENSE.txt", bundle.FILES)

    def test_every_shared_file_of_manage_setup_is_copied(self):
        own = {"setup.json", "agents/openai.yaml"}  # DevRelay's own setup, and a file made anew
        there = {p.relative_to(SKILLS / "manage-setup").as_posix() for p in (SKILLS / "manage-setup").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        self.assertEqual(there - own, set(bundle.FILES))

    def test_a_setup_skill_made_by_someone_else_is_never_replaced(self):
        folder = self.plugin / "skills/setup"
        folder.mkdir()
        (folder / "SKILL.md").write_text("mine", encoding="utf-8")
        before = self.tree(self.root)
        with self.assertRaisesRegex(bundle.BundleError, "left alone.*--name"):
            bundle.bundle(self.plugin, self.file, write=True)
        self.assertEqual(self.tree(self.root), before)
        self.assertEqual(bundle.bundle(self.plugin, self.file, name="settings-form", write=True)["name"], "settings-form")

    def test_a_skill_outside_a_plugin_gets_its_own_named_setup(self):
        alone = self.root / "lone/notes"
        alone.mkdir(parents=True)
        (alone / "SKILL.md").write_text("x", encoding="utf-8")
        result = bundle.bundle(alone, self.file, write=True)
        self.assertEqual((result["name"], result["folder"]), ("notes-setup", str(self.root / "lone/notes-setup")))
        with self.assertRaisesRegex(bundle.BundleError, "not a plugin or a skill"):
            bundle.bundle(self.root / "lone", self.file)

    def test_an_update_replaces_the_copy_and_keeps_the_setup(self):
        bundle.bundle(self.plugin, self.file, write=True)
        folder = self.plugin / "skills/setup"
        kept = (folder / "setup.json").read_bytes()
        (folder / "extra.md").write_text("theirs", encoding="utf-8")
        mark = json.loads((folder / bundle.MARK).read_text(encoding="utf-8"))
        # As if an older DevRelay had made it.
        (folder / "scripts/setup.py").write_bytes(b"old")
        mark["files"]["scripts/setup.py"], mark["version"] = bundle.digest(b"old"), "0.0.1"
        (folder / bundle.MARK).write_text(json.dumps(mark), encoding="utf-8")
        self.assertEqual(bundle.bundle(self.plugin, write=True)["was"], "0.0.1")
        self.assertEqual((folder / "setup.json").read_bytes(), kept)
        self.assertEqual((folder / "scripts/setup.py").read_bytes(), (SKILLS / "manage-setup/scripts/setup.py").read_bytes())
        self.assertEqual((folder / "extra.md").read_text(encoding="utf-8"), "theirs")
        self.assertEqual([p.name for p in folder.parent.iterdir() if p.name.startswith(".")], [])
        (folder / "SKILL.md").write_text("edited", encoding="utf-8")
        with self.assertRaisesRegex(bundle.BundleError, "edited by hand: SKILL.md"):
            bundle.bundle(self.plugin, write=True)

    def test_a_plugin_with_its_own_setup_skill_gets_other_words(self):
        self.put(spokenName="Greeter settings", compatibility="Needs Python; it's optional")
        bundle.bundle(self.plugin, self.file, name="settings", write=True)
        text = (self.plugin / "skills/settings/SKILL.md").read_text(encoding="utf-8")
        front = re.match(r"---\n(.*?)\n---\n", text, re.S)[1]
        self.assertIn("compatibility: 'Needs Python; it''s optional'", front)
        self.assertEqual(yaml.safe_load(front)["compatibility"], "Needs Python; it's optional")
        self.assertIn('"save my Greeter settings"', yaml.safe_load(front)["description"])
        for words in ("open setup", "update setup", "save my setup", "show my setup"):
            self.assertNotIn(f'"{words}', text.lower())

    def test_a_look_travels_with_the_copy_and_survives_an_update(self):
        look = self.root / "look"
        look.mkdir()
        (look / "look.css").write_text("@font-face { src: url(a.woff2) }", encoding="utf-8")
        with self.assertRaisesRegex(bundle.BundleError, "not in its folder"):
            bundle.bundle(self.plugin, self.file, look=look, write=True)
        self.assertFalse((self.plugin / "skills/setup").exists())
        (look / "a.woff2").write_bytes(b"font")
        bundle.bundle(self.plugin, self.file, look=look, write=True)
        folder = self.plugin / "skills/setup"
        bundle.bundle(self.plugin, write=True)
        self.assertEqual(self.tree(folder / "look"), self.tree(look))
        (look / "a.woff2").unlink()
        (look / "look.css").write_text(":root { --radius: 0 }", encoding="utf-8")
        bundle.bundle(self.plugin, look=look, write=True)
        self.assertEqual(list(self.tree(folder / "look")), ["look.css"])

    def test_only_the_files_a_look_uses_are_copied(self):
        look = self.root / "look"
        (look / "fonts").mkdir(parents=True)
        (look / "look.css").write_text("@font-face { src: url(fonts/a.woff2) }", encoding="utf-8")
        for name in ("fonts/a.woff2", "fonts/unused.woff2", "notes.txt", ".hidden"):
            (look / name).write_bytes(b"x")
        done = bundle.bundle(self.plugin, self.file, look=look, write=True)
        self.assertEqual(sorted(self.tree(self.plugin / "skills/setup/look")), ["fonts/a.woff2", "look.css"])
        self.assertEqual(done["notCopied"], ["fonts/unused.woff2", "notes.txt"])

    def test_a_look_with_a_link_is_refused(self):
        look = self.root / "look"
        look.mkdir()
        (look / "look.css").write_text(":root { --radius: 0 }", encoding="utf-8")
        (self.root / "private.txt").write_text("private", encoding="utf-8")
        (look / "unused.woff2").symlink_to(self.root / "private.txt")
        with self.assertRaisesRegex(bundle.BundleError, "may not hold links: unused.woff2"):
            bundle.bundle(self.plugin, self.file, look=look, write=True)
        self.assertFalse((self.plugin / "skills/setup").exists())

    def test_a_setup_that_fails_its_check_is_refused(self):
        self.put(outputs=[{"path": "../x.json", "format": "json"}])
        with self.assertRaisesRegex(bundle.BundleError, "unsafe path"):
            bundle.bundle(self.plugin, self.file, write=True)
        self.assertFalse((self.plugin / "skills/setup").exists())

    def test_devrelays_own_setup_is_not_a_target(self):
        with self.assertRaisesRegex(bundle.BundleError, "DevRelay's own"):
            bundle.bundle(SKILLS / "manage-setup", self.file, name="manage-setup")


class ReaderTests(BundleCase):
    FIELDS = [
        {"key": "tone", "label": "Tone */ x", "type": "choice", "options": ["plain", "playful"], "required": True, "default": "plain"},
        {"key": "place", "label": "Place", "type": "choice", "options": ["a", "b"]},
        {"key": "reviewers", "label": "Reviewers", "type": "list", "showWhen": {"key": "tone", "is": "playful"}},
        {"key": "days", "label": "Days", "type": "number", "min": 1, "max": 7, "default": 3},
        {"key": "limit", "label": "Limit", "type": "number"},
        {"key": "on-air", "label": "On air", "type": "toggle", "default": True},
        {"key": "where", "label": "Where", "type": "choices", "options": ["x", "y"], "default": ["x"]},
        {"key": "mail", "label": "Mail", "type": "env-name"},
        {"key": "accent", "label": "Accent", "type": "color"},
        {"key": "class", "label": "Class", "type": "text", "default": "it's `${a}`"},
        {"key": "note", "label": "Note", "type": "long-text", "showWhen": {"key": "on-air", "is": True}},
    ]

    RUNNER = ("import { existsSync, readFileSync } from 'node:fs'\nimport { readSetup } from './setup-settings.mjs'\n"
              "const [home, project] = process.argv.slice(2)\n"
              "const host = { env: { get: async n => (n === 'HOME' ? home : undefined) }, fs: { exists: async p => existsSync(p), read: async p => readFileSync(p, 'utf8') } }\n"
              "process.stdout.write(JSON.stringify(await readSetup(host, project)))\n")

    def setUp(self):
        super().setUp()
        self.put(usedBy="mod", fields=self.FIELDS)

    def make(self):
        bundle.bundle(self.plugin, self.file, write=True)
        return self.plugin / "hooks/setup-settings.ts"

    def compile(self, use, *options):
        reader = self.make()
        file = reader.parent / "use.ts"
        file.write_text("import { readSetup, type SetupSettings, type SettingsHost } from './setup-settings'\n" + use, encoding="utf-8")
        return subprocess.run(["tsc", "--strict", "--noUncheckedIndexedAccess", "--exactOptionalPropertyTypes", "--noUnusedLocals", "--target", "es2022", "--lib", "es2022,dom",
                               "--module", "esnext", "--moduleResolution", "bundler", *(options or ["--noEmit"]), str(file)], capture_output=True, text=True, timeout=120)

    def test_only_a_mods_setup_gets_a_reader_and_only_for_json(self):
        self.put(usedBy="skill")
        self.assertFalse(any(f.endswith(".ts") for f in bundle.bundle(self.plugin, self.file)["files"]))
        self.put(usedBy="mod", outputs=[{"path": "a.yaml", "format": "yaml"}])
        with self.assertRaisesRegex(bundle.BundleError, "must have the format json"):
            bundle.bundle(self.plugin, self.file)

    def test_someone_elses_file_is_not_replaced_and_its_own_is(self):
        reader = self.make()
        self.make()
        reader.write_text("mine", encoding="utf-8")
        with self.assertRaisesRegex(bundle.BundleError, "left alone"):
            self.make()

    @unittest.skipUnless(shutil.which("tsc"), "tsc is not installed; the type check needs it")
    def test_a_mod_that_uses_it_is_checked_against_the_real_names_and_types(self):
        good = self.compile("export const f = async (h: SettingsHost): Promise<number> => (await readSetup(h, '/p')).settings.days\n"
                            "export const g = (s: SetupSettings): 'plain' | 'playful' => s.tone\n"
                            "export const h = (s: SetupSettings): string[] | undefined => s.reviewers\n")
        self.assertEqual(good.returncode, 0, good.stdout)
        for wrong in ("s.day", "s.reviewers.length", "s.tone === 'loud'", "s.limit + 1"):
            with self.subTest(wrong=wrong):
                self.assertNotEqual(self.compile(f"export const f = (s: SetupSettings) => {wrong}\nexport {{ readSetup }}\nexport type A = SettingsHost\n").returncode, 0)

    def test_an_update_finds_a_reader_that_was_put_elsewhere(self):
        elsewhere = self.plugin / "lib/greeter.ts"
        bundle.bundle(self.plugin, self.file, reader=elsewhere, write=True)
        elsewhere.write_text("// Made by DevRelay create-setup\n", encoding="utf-8")
        bundle.bundle(self.plugin, write=True)
        self.assertIn("readSetup", elsewhere.read_text(encoding="utf-8"))
        self.assertFalse((self.plugin / "hooks").exists())

    def test_a_stopped_write_leaves_the_old_copy_and_reader_whole(self):
        self.make()
        before = self.tree(self.plugin)
        self.put(usedBy="mod", fields=self.FIELDS[:1])
        real = Path.rename

        def fail(path, target):
            if path.name == "new":
                raise OSError("disk full")
            return real(path, target)
        with unittest.mock.patch.object(Path, "rename", fail), self.assertRaises(OSError):
            self.make()
        self.assertEqual(self.tree(self.plugin), before)

    @unittest.skipUnless(shutil.which("tsc"), "tsc is not installed; the type check needs it")
    def test_a_reader_for_one_field_has_nothing_unused(self):
        for field in self.FIELDS:
            with self.subTest(key=field["key"]):
                self.put(usedBy="mod", fields=[{k: v for k, v in field.items() if k != "showWhen"}])
                done = self.compile("export { readSetup }\nexport type A = SettingsHost\nexport type B = SetupSettings\n")
                self.assertEqual(done.returncode, 0, done.stdout)

    @unittest.skipUnless(shutil.which("tsc") and shutil.which("node"), "tsc and node are needed to run the reader")
    def test_it_reads_the_same_settings_as_the_script(self):
        built = self.compile("export { readSetup }\nexport type A = SettingsHost\nexport type B = SetupSettings\n", "--outDir", str(self.root / "out"))
        self.assertEqual(built.returncode, 0, built.stdout)
        home, project = self.root / "home", self.root / "project"
        runner = self.root / "out/run.mjs"
        shutil.copy(self.root / "out/setup-settings.js", self.root / "out/setup-settings.mjs")
        runner.write_text(self.RUNNER, encoding="utf-8")
        cases = [
            (None, None, 0),
            ({"tone": "playful", "reviewers": ["Ana"], "days": 5, "limit": 2, "where": []}, {"days": 7, "on-air": False}, 0),
            ({"mail": "not a name", "class": "a\nb", "tone": "playful", "reviewers": ["Ana", " "], "where": [], "note": "a\nb"}, {"mail": "ghp_" + "a" * 36, "place": ""}, 4),
            ({"class": "a\u0085", "note": "x" * 10_001, "days": "", "accent": "bluish"}, {"accent": "#0b4f8a"}, 3),
            ({"days": 99, "tone": "loud", "where": ["z"]}, {"class": 3, "accent": "#0b4"}, 5),
        ]
        for personal, own, problems in cases:
            with self.subTest(personal=personal, project=own):
                for root, data in ((home, personal), (project, own)):
                    file = root / ".agent-setups/my-plugin/settings.json"
                    file.parent.mkdir(parents=True, exist_ok=True)
                    file.unlink(missing_ok=True)
                    if data is not None:
                        file.write_text(json.dumps(data), encoding="utf-8")
                done = subprocess.run(["node", str(runner), str(home), str(project)], capture_output=True, text=True, timeout=60)
                self.assertEqual(done.returncode, 0, done.stderr)
                found = json.loads(done.stdout)
                with unittest.mock.patch.object(script.Path, "home", return_value=home):
                    self.assertEqual(found["settings"], script.show(self.data, project)["settings"])
                self.assertEqual(len(found["problems"]), problems)
        # With two files, each setting comes only from the file that holds it.
        self.put(usedBy="mod", fields=[{"key": k, "label": k, "type": "text"} for k in "ab"],
                 outputs=[{"path": f"{k}.json", "format": "json", "fields": [k]} for k in "ab"])
        self.assertEqual(self.compile("export { readSetup }\nexport type A = SettingsHost\nexport type B = SetupSettings\n", "--outDir", str(self.root / "two")).returncode, 0)
        shutil.copy(self.root / "two/setup-settings.js", self.root / "out/setup-settings.mjs")
        for name, data in (("a", {"a": "1", "b": "not this one"}), ("b", {"b": "2"})):
            (home / f".agent-setups/my-plugin/{name}.json").write_text(json.dumps(data), encoding="utf-8")
        found = json.loads(subprocess.run(["node", str(runner), str(home), str(project)], capture_output=True, text=True, timeout=60).stdout)
        self.assertEqual(found, {"settings": {"a": "1", "b": "2"}, "problems": []})

    @unittest.skipUnless(shutil.which("tsc") and shutil.which("node"), "tsc and node are needed to run the reader")
    def test_a_damaged_file_is_named_and_not_used(self):
        self.assertEqual(self.compile("export { readSetup }\nexport type A = SettingsHost\nexport type B = SetupSettings\n", "--outDir", str(self.root / "out")).returncode, 0)
        home, project, runner = self.root / "home", self.root / "project", self.root / "out/run.mjs"
        shutil.copy(self.root / "out/setup-settings.js", self.root / "out/setup-settings.mjs")
        runner.write_text(self.RUNNER, encoding="utf-8")
        (home / ".agent-setups/my-plugin").mkdir(parents=True)
        (home / ".agent-setups/my-plugin/settings.json").write_text("{broken", encoding="utf-8")
        found = json.loads(subprocess.run(["node", str(runner), str(home), str(project)], capture_output=True, text=True, timeout=60).stdout)
        self.assertEqual(found["settings"]["days"], 3)
        self.assertIn("was not used", found["problems"][0])


if __name__ == "__main__":
    unittest.main()
