import contextlib
import io
from pathlib import Path
import shutil
import tempfile
import unittest

from validate_marketplace import ROOT, validate


class MarketplaceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for directory in (".claude-plugin", "plugins"):
            shutil.copytree(ROOT / directory, self.root / directory)

    def check(self):
        with contextlib.redirect_stdout(io.StringIO()):
            validate(self.root)

    def set_policy(self, skill, policy):
        path = self.root / "plugins/devrelay/skills" / skill / "agents/openai.yaml"
        interface = path.read_text(encoding="utf-8").split("\npolicy:", 1)[0]
        path.write_text(interface.rstrip() + "\n" + policy, encoding="utf-8")

    def test_bundled_metadata_is_valid(self):
        self.check()

    def test_products_are_rejected_for_each_skill(self):
        for skill in ("build-task", "build-team", "implementation-blueprint", "implementation-brief",
                      "live-verification", "repository-security"):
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
