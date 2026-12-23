"""Briefs and blueprints link to their published artifact, and the published view names the markdown file."""

import importlib.util
import sys
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills"
sys.path.insert(0, str(Path(__file__).parent))  # test_blueprint imports validate_marketplace
LINE = "**View:** [published page](<url>)"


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
        # The page is republished after the line is added, and only then is the fingerprint recorded.
        view = first_publish.index("**View:**")
        republish = first_publish.index("updates the same artifact")
        self.assertLess(view, republish)
        self.assertLess(republish, first_publish.index("published: <fingerprint>"))
        self.assertNotIn("needs no republish", first_publish)

    def test_brief_republishes_after_adding_the_link(self):
        body = text("implementation-brief", "references", "delivery.md")
        self.assertLess(body.index("**View:**"), body.index("republish once"))
        # The merge reminder compares this value, so it is recorded only once the page has the change.
        self.assertLess(body.index("republish once"), body.index("published: <fingerprint>"))

    def test_both_views_show_the_markdown_path(self):
        shells = (text("implementation-blueprint", "assets", "blueprint.html"),
                  text("implementation-brief", "assets", "brief.js"),
                  text("implementation-brief", "assets", "brief.html"))
        for shell in shells:
            self.assertIn("This page is a view of <code>${esc(known)}</code>", shell)

    def test_checkers_accept_a_link_line_under_the_title(self):
        blueprint = load("blueprint", SKILLS / "implementation-blueprint" / "scripts" / "blueprint.py")
        tests = load("test_blueprint", Path(__file__).with_name("test_blueprint.py"))
        link = "**View:** [published page](https://claude.ai/artifact/AbC123)"
        spec = tests.VALID.replace("\n# Blueprint: Readers keep dark mode on every page\n",
                                   f"\n# Blueprint: Readers keep dark mode on every page\n\n{link}\n", 1)
        self.assertIn(link, spec)
        problems = blueprint.check(blueprint.parse(spec))
        self.assertEqual([p for p in problems if p[0] == "error"], [])


if __name__ == "__main__":
    unittest.main()
