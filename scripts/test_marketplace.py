import contextlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from validate_marketplace import ROOT, validate


MAX_SKILL_LINES = 500  # Anthropic's skill guidance: keep SKILL.md under 500 lines


def oversized_skills(skills_dir, limit=MAX_SKILL_LINES):
    """Return (name, line count) for each SKILL.md with more than `limit` lines."""
    counts = [(f.parent.name, len(f.read_text(encoding="utf-8").splitlines())) for f in sorted(skills_dir.glob("*/SKILL.md"))]
    return [(name, n) for name, n in counts if n > limit]


class SkillLineCapTests(unittest.TestCase):
    skills_dir = ROOT / "plugins/devrelay/skills"

    def test_every_skill_is_within_the_line_cap(self):
        self.assertEqual(len(list(self.skills_dir.glob("*/SKILL.md"))), 14)
        self.assertEqual(oversized_skills(self.skills_dir), [])

    def test_an_oversized_skill_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "big"
            skill.mkdir()
            (skill / "SKILL.md").write_text("line\n" * (MAX_SKILL_LINES + 1), encoding="utf-8")
            (Path(tmp) / "ok").mkdir()
            (Path(tmp) / "ok/SKILL.md").write_text("line\n" * MAX_SKILL_LINES, encoding="utf-8")
            self.assertEqual(oversized_skills(Path(tmp)), [("big", MAX_SKILL_LINES + 1)])


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for directory in (".claude-plugin", "plugins"):
            shutil.copytree(ROOT / directory, self.root / directory)
        (self.root / "docs").mkdir()
        for document in ("README.md", "CHANGELOG.md", "docs/usage-guide.md"):
            shutil.copy(ROOT / document, self.root / document)

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            validate(self.root)

    def set_policy(self, skill, policy):
        path = self.root / "plugins/devrelay/skills" / skill / "agents/openai.yaml"
        interface = path.read_text(encoding="utf-8").split("\npolicy:", 1)[0]
        path.write_text(interface.rstrip() + "\n" + policy, encoding="utf-8")

    def test_bundled_metadata_is_valid(self):
        self.check()

    def test_version_drift_is_rejected_in_each_document(self):
        version = json.loads((ROOT / "plugins/devrelay/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
        for document in ("README.md", "CHANGELOG.md", "docs/usage-guide.md"):
            path = self.root / document
            original = path.read_text(encoding="utf-8")
            for text in (original.replace(version, "0.0.1"), original.replace(version, version + "-rc.1"), "No version here.\n"):
                with self.subTest(document=document, text=text[:120]):
                    path.write_text(text, encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, document):
                        self.check()
            path.write_text(original, encoding="utf-8")

    def change_json(self, name, change):
        path = self.root / name
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    def test_an_unlisted_or_extra_plugin_is_rejected(self):
        for change in (lambda market: market["plugins"].pop(), lambda market: market["plugins"].append(market["plugins"][0])):
            original = (self.root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
            self.change_json(".claude-plugin/marketplace.json", change)
            with self.assertRaisesRegex(ValueError, "Expected the plugins"):
                self.check()
            (self.root / ".claude-plugin/marketplace.json").write_text(original, encoding="utf-8")

    def test_the_mod_needs_its_own_name_and_version(self):
        for key, value, message in (("name", "other", "plugin name mismatch"), ("version", "0.1", "invalid version")):
            with self.subTest(key=key):
                path = self.root / "plugins/your-skills/.claude-plugin/plugin.json"
                original = path.read_text(encoding="utf-8")
                self.change_json("plugins/your-skills/.claude-plugin/plugin.json", lambda data: data.update({key: value}))
                with self.assertRaisesRegex(ValueError, f"your-skills: {message}"):
                    self.check()
                path.write_text(original, encoding="utf-8")

    def test_a_mod_without_its_module_is_rejected(self):
        (self.root / "plugins/your-skills/hooks/register.tsx").unlink()
        with self.assertRaisesRegex(ValueError, "module that exists"):
            self.check()

    def test_a_module_outside_the_hooks_folder_is_rejected(self):
        path = self.root / "plugins/your-skills/hooks/hooks.json"
        path.write_text('{"modules": ["../.claude-plugin/plugin.json"]}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "module that exists"):
            self.check()

    def test_unreleased_changelog_section_is_ignored(self):
        path = self.root / "CHANGELOG.md"
        text = path.read_text(encoding="utf-8")
        if "## [Unreleased]" not in text:
            text = text.replace("## [", "## [Unreleased]\n\n- Pending.\n\n## [", 1)
            path.write_text(text, encoding="utf-8")
        self.check()

    def test_products_are_rejected_for_each_skill(self):
        for skill in ("build-task", "build-team", "control-room", "create-setup", "dependency-alerts", "implementation-blueprint", "implementation-brief",
                      "live-verification", "manage-setup", "plan-hub", "repository-security", "wcag-guide"):
            with self.subTest(skill=skill):
                self.set_policy(skill, "policy:\n  products: [chatgpt, codex, api, atlas]\n  allow_implicit_invocation: true\n")
                with self.assertRaisesRegex(ValueError, f"{skill}: policy may contain only"):
                    self.check()
                self.set_policy(skill, "")

    def test_optional_policy_and_boolean_values(self):
        for policy in ("", "policy: {}\n", "policy:\n  allow_implicit_invocation: true\n",
                       "policy:\n  allow_implicit_invocation: false\n"):
            with self.subTest(policy=policy):
                self.set_policy("implementation-brief", policy)
                self.check()

    def test_duplicate_policy_is_rejected(self):
        self.set_policy("implementation-brief",
                        "policy: {products: [codex]}\n"
                        "policy: {allow_implicit_invocation: true}\n")
        with self.assertRaisesRegex(ValueError, "invalid agents/openai.yaml") as error:
            self.check()
        self.assertIn("duplicate key 'policy'", str(error.exception.__cause__))

    def test_duplicate_invocation_is_rejected(self):
        for first_value in ('"false"', "false", "true"):
            with self.subTest(first_value=first_value):
                self.set_policy("implementation-brief",
                                f"policy:\n  allow_implicit_invocation: {first_value}\n"
                                "  allow_implicit_invocation: true\n")
                with self.assertRaisesRegex(ValueError, "invalid agents/openai.yaml") as error:
                    self.check()
                self.assertIn("duplicate key 'allow_implicit_invocation'",
                              str(error.exception.__cause__))

    def test_non_boolean_invocation_is_rejected(self):
        for value in ('"true"', '"false"', "1", "0", "null", "[]", "{}"):
            with self.subTest(value=value):
                self.set_policy("implementation-brief", f"policy:\n  allow_implicit_invocation: {value}\n")
                with self.assertRaisesRegex(ValueError, "must be a boolean"):
                    self.check()

    def test_non_mapping_policy_is_rejected(self):
        for value in ("null", "[]", "true", '"policy"'):
            with self.subTest(value=value):
                self.set_policy("implementation-brief", f"policy: {value}\n")
                with self.assertRaisesRegex(ValueError, "policy must be a mapping"):
                    self.check()


if __name__ == "__main__":
    unittest.main()
