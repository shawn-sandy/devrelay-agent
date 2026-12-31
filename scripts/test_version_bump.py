import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from check_version_bump import check


class VersionBumpTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q")
        self.write("plugins/devrelay/skills/a.md", "one")
        self.release("1.0.0")
        self.commit()
        self.git("tag", "v1.0.0")

    def git(self, *args):
        subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false", *args], check=True)

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def release(self, version, notes=True):
        self.write("plugins/devrelay/.claude-plugin/plugin.json", json.dumps({"version": version}))
        if notes:
            self.write("CHANGELOG.md", f"## [{version}]\n\n- Change.\n")

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-qm", "change")

    def mod(self, version, text):
        self.write("plugins/your-skills/.claude-plugin/plugin.json", json.dumps({"version": version}))
        self.write("plugins/your-skills/hooks/register.tsx", text)
        self.commit()

    def test_a_new_mod_needs_no_bump(self):
        self.mod("0.1.0", "one")
        check(self.root)

    def test_mod_change_without_a_bump_fails(self):
        self.mod("0.1.0", "one")
        self.mod("0.1.0", "two")
        with self.assertRaisesRegex(ValueError, "plugins/your-skills changed.*raise the version"):
            check(self.root)

    def test_mod_change_with_a_bump_passes(self):
        self.mod("0.1.0", "one")
        self.mod("0.1.1", "two")
        check(self.root)

    def test_change_outside_the_plugin_needs_no_bump(self):
        self.write("README.md", "docs")
        self.commit()
        check(self.root)

    def test_plugin_change_without_a_bump_fails(self):
        self.write("plugins/devrelay/skills/a.md", "two")
        self.commit()
        with self.assertRaisesRegex(ValueError, "raise the version"):
            check(self.root)
        # A later commit leaves the last diff clean, so only the release tag can tell.
        self.write("README.md", "docs")
        self.commit()
        with self.assertRaisesRegex(ValueError, "already released"):
            check(self.root)

    def test_plugin_change_with_a_bump_passes(self):
        self.write("plugins/devrelay/skills/a.md", "two")
        self.release("1.0.1")
        self.commit()
        check(self.root)

    def test_second_change_before_the_release_is_tagged_fails(self):
        self.release("1.0.1")
        self.commit()
        self.write("plugins/devrelay/skills/a.md", "two")
        self.commit()
        with self.assertRaisesRegex(ValueError, "raise the version"):
            check(self.root)

    def test_lower_version_fails(self):
        self.write("plugins/devrelay/skills/a.md", "two")
        self.release("0.9.9")
        self.commit()
        with self.assertRaisesRegex(ValueError, "raise the version"):
            check(self.root)

    def test_bump_without_changelog_notes_fails(self):
        self.release("1.0.1", notes=False)
        self.commit()
        with self.assertRaisesRegex(ValueError, "no notes for 1.0.1"):
            check(self.root)


if __name__ == "__main__":
    unittest.main()
