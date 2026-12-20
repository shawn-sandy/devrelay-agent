"""Structure tests for the Build Team skill and its per-source references."""

import re
import unittest
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[1] / "plugins" / "devrelay" / "skills" / "build-team"
SKILL = SKILL_DIR / "SKILL.md"
SOURCES = ("prototype", "blueprint", "design", "web-page")
PLATFORM_TOOLS = re.compile(r"\b(AskUserQuestion|TaskCreate|TodoWrite|SendUserMessage|Artifact|WebFetch|Agent tool)\b")


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


class BuildTeamSkillTest(unittest.TestCase):
    def test_skill_fits_in_8_kb(self):
        self.assertLessEqual(len(SKILL.read_bytes()), 8192)

    def test_every_referenced_file_exists(self):
        for ref in re.findall(r"`(references/[\w/.-]+\.md)`", read(SKILL)):
            self.assertTrue((SKILL_DIR / ref).is_file(), ref)

    def test_one_reference_per_source(self):
        body = read(SKILL)
        for source in SOURCES:
            ref = SKILL_DIR / "references" / "sources" / f"{source}.md"
            self.assertTrue(ref.is_file(), source)
            self.assertIn(f"references/sources/{source}.md", body)
            self.assertRegex(read(ref), r"(?m)^## Checks it adds$|^## Map it to the spec$")

    def test_description_names_every_source_and_both_ends(self):
        description = re.search(r"(?m)^description: (.+)$", read(SKILL))[1]
        for word in ("prototype", "blueprint", "design", "web page", "back end"):
            self.assertIn(word, description)
        self.assertLessEqual(len(description), 1024)

    def test_portable(self):
        for path in [SKILL, *SKILL_DIR.joinpath("references").rglob("*.md")]:
            self.assertIsNone(PLATFORM_TOOLS.search(read(path)), path.name)

    def test_prototype_path_keeps_its_rules(self):
        text = read(SKILL) + read(SKILL_DIR / "references" / "sources" / "prototype.md")
        for rule in (
            "Read the prototype once",
            "Each region of the prototype is a part",
            "The prototype is the scope limit",
            "matches its prototype excerpt in layout and content",
            "The spec cannot be approved while this list has entries",
            "Present it for approval before writing any code",
            "up to two retries per part",
        ):
            self.assertIn(rule, text)

    def test_blueprint_maps_without_replanning(self):
        text = read(SKILL_DIR / "references" / "sources" / "blueprint.md")
        for rule in ("Do not re-plan", "`owns:`", "`after:`", "`Verify:`", "draft", "Gaps go back to the blueprint",
                     "asks no prototype or layout questions"):
            self.assertIn(rule, text)

    def test_web_page_asks_about_rights(self):
        text = read(SKILL_DIR / "references" / "sources" / "web-page.md")
        self.assertIn("## Rights first", text)
        self.assertIn("owns the page", text)
        self.assertIn("Do not sign in", text)
        self.assertIn("rebuild it in the repository's own stack", text)

    def test_back_end_parts_use_repo_tests(self):
        self.assertIn("Back-end parts are proven by the repository's own tests", read(SKILL))
        self.assertIn("Back-end parts skip this", read(SKILL_DIR / "references" / "readiness.md"))


if __name__ == "__main__":
    unittest.main()
