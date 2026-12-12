import contextlib
import importlib.util
import io
import json
from pathlib import Path
import re
import tempfile
import unittest

from validate_marketplace import ROOT

SKILL = ROOT / "plugins/devrelay/skills/implementation-plan"
spec = importlib.util.spec_from_file_location("build_plan_page", SKILL / "scripts/build_plan_page.py")
build_plan_page = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build_plan_page)


class ImplementationPlanTests(unittest.TestCase):
    def test_template_has_one_placeholder_and_no_runtime_dependency(self):
        template = (SKILL / "assets/plan-template.html").read_text(encoding="utf-8")
        self.assertEqual(template.count(build_plan_page.PLACEHOLDER), 1)
        self.assertTrue(template.startswith("<!DOCTYPE html>"))
        # Self-contained: no external scripts or stylesheets to fetch.
        self.assertNotRegex(template, r'<script[^>]+src=')
        self.assertNotRegex(template, r'<link[^>]+rel="stylesheet"')
        self.assertIn("PlanRenderer", template)

    def test_inline_spec_round_trips_and_cannot_close_the_script(self):
        template = (SKILL / "assets/plan-template.html").read_text(encoding="utf-8")
        markdown = "# Plan: Tricky\n\nText with </script><script>alert(1)</script> and <!-- a comment -->\n"
        page = build_plan_page.inline_spec(template, markdown)
        element = re.search(r'<script type="application/json" id="plan-spec">(.*?)</script>', page, re.S)
        self.assertIsNotNone(element)
        self.assertEqual(json.loads(element[1]), markdown)
        self.assertNotIn("</script><script>alert", page)

    def test_missing_placeholder_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "placeholder"):
            build_plan_page.inline_spec("<html></html>", "# Plan: X")

    def test_cli_writes_page_beside_the_plan(self):
        with tempfile.TemporaryDirectory() as folder:
            plan = Path(folder) / "add-thing.md"
            plan.write_text((SKILL / "assets/plan-starter.md").read_text(encoding="utf-8"), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(build_plan_page.main([str(plan)]), 0)
            self.assertTrue((Path(folder) / "add-thing.html").is_file())

    def test_skill_stays_short_and_calm(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(len(text.split()), 1200)
        self.assertIsNone(re.search(r"\b(IMPORTANT|MUST|CRITICAL)\b", text))
        # The core skill names no single host's tools; delivery.md does that.
        self.assertIsNone(re.search(r"AskUserQuestion|ChatGPT|claude\.ai|CLAUDE_PLUGIN_ROOT", text))


if __name__ == "__main__":
    unittest.main()
