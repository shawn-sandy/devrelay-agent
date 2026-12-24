# Refreshing these references

> WCAG 2.2 (W3C Recommendation, 12 December 2024) · Source: https://www.w3.org/TR/WCAG22/ · Checked: 2026-12-23

For the people who maintain this skill. A normal build or review reads the bundled files and never needs this.

Refresh when W3C publishes a new version or edition of WCAG, or once a year.

1. Open https://www.w3.org/TR/WCAG22/ and compare its date with the stamp above. For a newer version, start at https://www.w3.org/WAI/standards-guidelines/wcag/.
2. Compare the A and AA criteria with `criteria.md`: numbers, names, levels, additions and removals. The source files are at https://github.com/w3c/wcag/tree/main/guidelines/sc; its main branch can be ahead of the published version, and the published version wins.
3. Update the topic files. Each criterion is one heading, `### <number> <name> · <level>`, with ` · new in 2.2` where that is true. State the requirement in your own words, with its exceptions.
4. For a new version, add its criteria, mark which version each came in, and decide with the maintainers which version is the minimum and which is the target.
5. Put the new version, address and date in the stamp of every file in this folder, on the same day.
6. In the DevRelay repository, update the list in `scripts/test_wcag_guide.py` from W3C, not from these files, and run it.
