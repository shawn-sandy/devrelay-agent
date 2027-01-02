import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from package_standalone_brief import BRIEF, package


class StandaloneBrief(unittest.TestCase):
    def test_isolated_cli(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            package(root / "brief.zip")
            with ZipFile(root / "brief.zip") as archive:
                archive.extractall(root)
            cli = root / "implementation-brief/scripts/brief.py"
            doc = root / "test.md"
            doc.write_text("# Implementation brief: Example\n\n**Goal:** Show text\n\n"
                           "**Scope:**\n- Text\n\n**Acceptance criteria:**\n- [ ] Visible\n\n"
                           "**Verification:** Read the text.\n", encoding="utf-8")
            def run(script, action):
                return subprocess.run([sys.executable, "-I", str(script), action, str(doc)],
                                      cwd=root, capture_output=True, check=True).stdout
            for action in ("check", "status", "fingerprint"):
                self.assertEqual(run(cli, action), run(BRIEF / "scripts/brief.py", action))
            run(cli, "render")
            html = doc.with_suffix(".html").read_bytes()
            run(BRIEF / "scripts/brief.py", "render")
            self.assertEqual(html, doc.with_suffix(".html").read_bytes())
            doc.write_text("invalid", encoding="utf-8")
            with self.assertRaises(subprocess.CalledProcessError):
                run(cli, "check")
