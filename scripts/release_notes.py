"""Print the CHANGELOG.md section for a version, for the release job in validate.yml."""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def notes(changelog, version):
    match = re.search(rf"^## \[{re.escape(version)}\].*?$(.*?)(?=^## \[|^\[[^\]\n]+\]: |\Z)", changelog, re.M | re.S)
    text = match.group(1).strip() if match else ""
    if not text:
        raise ValueError(f"CHANGELOG.md has no notes for {version}")
    return text


if __name__ == "__main__":
    print(notes((ROOT / "CHANGELOG.md").read_text(encoding="utf-8"), sys.argv[1]))
