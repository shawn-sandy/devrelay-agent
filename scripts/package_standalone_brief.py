"""Build an isolated Brief zip without changing the bundled plugin."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import argparse
import re

SKILLS = Path(__file__).resolve().parents[1] / "plugins/devrelay/skills"
BRIEF = SKILLS / "implementation-brief"
BLUEPRINT = SKILLS / "implementation-blueprint"


def package(target):
    # Only the exported copy uses the bundled dependency.
    files = {p.relative_to(BRIEF).as_posix(): p.read_bytes()
             for p in BRIEF.rglob("*") if p.is_file() and not p.is_symlink()
             and p.suffix in {".py", ".md", ".html", ".js", ".json", ".svg", ".yaml"}}
    if "SKILL.md" not in files:
        raise ValueError("Missing Brief entry point")
    script = files["scripts/brief.py"].decode()
    old = 'HERE.parent / "implementation-blueprint" / "scripts" / "blueprint.py"'
    if script.count(old) != 1:
        raise ValueError("Brief import changed. Review packaging before release.")
    files["scripts/brief.py"] = script.replace(old, 'HERE / "scripts" / "blueprint.py"').encode()
    files["scripts/blueprint.py"] = (BLUEPRINT / "scripts/blueprint.py").read_bytes()
    files["assets/blueprint.html"] = (BLUEPRINT / "assets/blueprint.html").read_bytes()
    for path, data in list(files.items()):
        if path.endswith(".md"):
            files[path] = re.sub(rb'(?:\.\./)+implementation-blueprint/references/',
                                 (b"blueprint/" if path.startswith("references/") else b"references/blueprint/"), data)
    for p in (BLUEPRINT / "references").rglob("*.md"):
        files["references/blueprint/" + p.relative_to(BLUEPRINT / "references").as_posix()] = p.read_bytes()
    with ZipFile(target, "w", ZIP_DEFLATED) as out:
        for path, data in sorted(files.items()):
            out.writestr("implementation-brief/" + path, data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    package(parser.parse_args().output)
