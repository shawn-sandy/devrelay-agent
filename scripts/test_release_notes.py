import json
import unittest

from release_notes import ROOT, notes

LOG = """# Changelog

## [Unreleased]

## [1.10.0] - 2026-01-03

### Added

- Ten.

## [1.1.0] - 2026-01-02

- One.

[1.1.0]: https://example.com/v1.1.0
"""


class ReleaseNotes(unittest.TestCase):
    def test_takes_only_the_named_section(self):
        self.assertEqual(notes(LOG, "1.10.0"), "### Added\n\n- Ten.")

    def test_last_section_leaves_out_link_references(self):
        self.assertEqual(notes(LOG, "1.1.0"), "- One.")

    def test_missing_or_empty_section_is_refused(self):
        for version in ("1.1", "Unreleased"):
            with self.subTest(version=version), self.assertRaises(ValueError):
                notes(LOG, version)

    def test_dots_in_a_version_are_literal(self):
        with self.assertRaises(ValueError):
            notes("## [1x1.0]\n\n- Other.\n", "1.1.0")

    def test_current_plugin_version_has_notes(self):
        manifest = json.loads((ROOT / "plugins/devrelay/.claude-plugin/plugin.json").read_text(encoding="utf-8"))
        self.assertTrue(notes((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), manifest["version"]))
