"""Synthetic handoff checks. These do not invoke a host or model."""
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"
FOCUS = "The React Save button shows visible keyboard focus."


def instructions(skill):
    return (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")


class PortableHandoff(unittest.TestCase):
    def test_plan_export(self):
        for kind, body in (
            ("brief", f"""# Implementation brief: Save

**Goal:** Save a form.

**Scope:** Add a Save button.

**Acceptance criteria:**
- [ ] {FOCUS}
"""),
            ("blueprint", f"""# Blueprint: Save

## Objective

Add a Save button. Done when: {FOCUS}

## Steps

1. Style Button.tsx. Why: show focus. Verify: Tab to Save and inspect the outline.

## Acceptance Criteria

- [ ] {FOCUS}

## Verification

Tab to Save and inspect the outline.
"""),
        ):
            script = SKILLS / ("implementation-" + kind) / "scripts" / (kind + ".py")
            for state in ("draft", "approved"):
                with self.subTest(kind=kind, state=state), tempfile.TemporaryDirectory() as tmp:
                    md = Path(tmp) / "save.md"
                    html = md.with_suffix(".html")
                    md.write_text(f"---\nstatus: {state}\ntype: feature\ncreated: 2026-12-21\n---\n\n" + body,
                                  encoding="utf-8")
                    for args in (["check", md], ["render", md, "-o", html]):
                        result = subprocess.run([sys.executable, script, *args],
                                                capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    view = html.read_text(encoding="utf-8")
                    self.assertIn(f"status: {state}", view)
                    self.assertIn("- [ ] " + FOCUS, view)

    def test_example_patch(self):
        patch = re.search(r"```diff\n(.*?)```", instructions("build-task"), re.S)[1]
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp) / "Button.tsx"
            original = "export function Button() {\n  return <button>Save</button>\n}\n"
            target.write_text(original, encoding="utf-8")
            def apply_check():
                return subprocess.run(["git", "apply", "--check", "-"], cwd=tmp,
                                      input=patch, text=True, capture_output=True).returncode
            self.assertEqual(apply_check(), 0)
            self.assertEqual(target.read_text(encoding="utf-8"), original)
            target.write_text(original.replace("Save", "Cancel"), encoding="utf-8")
            self.assertNotEqual(apply_check(), 0)

    def test_instruction_boundaries(self):
        for skill, required in {
            "implementation-brief": ["A decline stops work", "status: draft", "status: approved"],
            "implementation-blueprint": ["A decline stops work", "status: draft", "status: approved"],
            "build-task": ["Ask for the exact source", "List unrun checks"],
            "build-team": ["same approved spec", "one owner per file"],
            "live-verification": ["visible focus unverified", "without writes"],
            "repository-security": ["branch protection unverified", "zero writes"],
        }.items():
            for phrase in required:
                self.assertIn(phrase, instructions(skill))
