"""Briefs and blueprints carry a link to their published artifact and the path of their markdown file."""

import importlib.util
import sys
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills"
sys.path.insert(0, str(Path(__file__).parent))  # test_blueprint imports validate_marketplace
LINE = "**View:** [published page](<url>) · **Source:** `<path>`"


def text(*parts):
    return SKILLS.joinpath(*parts).read_text(encoding="utf-8")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ArtifactLinkTest(unittest.TestCase):
    def test_brief_delivery_writes_the_link(self):
        body = text("implementation-brief", "references", "delivery.md")
        self.assertIn(LINE, body)
        self.assertIn("the URL the artifact tool returns", body)

    def test_blueprint_publish_writes_the_link_before_the_fingerprint(self):
        for path in (("references", "adapters", "claude.md"), ("references", "sync.md")):
            body = text("implementation-blueprint", *path)
            self.assertIn(LINE, body, path[-1])
            self.assertIn("the URL the artifact tool returns", body, path[-1])
        sync = text("implementation-blueprint", "references", "sync.md")
        first_publish = sync.split("## First publish", 1)[1].split("\n## ", 1)[0]
        self.assertLess(first_publish.index("**View:**"), first_publish.index("published: <fingerprint>"))

    def test_checkers_accept_a_link_line_under_the_title(self):
        blueprint = load("blueprint", SKILLS / "implementation-blueprint" / "scripts" / "blueprint.py")
        tests = load("test_blueprint", Path(__file__).with_name("test_blueprint.py"))
        link = "**View:** [published page](https://claude.ai/artifact/AbC123) · **Source:** `docs/devrelay/plan.md`"
        spec = tests.VALID.replace("\n# Blueprint: Readers keep dark mode on every page\n",
                                   f"\n# Blueprint: Readers keep dark mode on every page\n\n{link}\n", 1)
        self.assertIn(link, spec)
        problems = blueprint.check(blueprint.parse(spec))
        self.assertEqual([p for p in problems if p[0] == "error"], [])


if __name__ == "__main__":
    unittest.main()
