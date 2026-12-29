"""Fail when a plugin change keeps a version already used, so every plugin change ships.

Used means the last commit's first parent has it (in CI, the base branch) or its release is tagged.
"""
import json
import subprocess
import sys
from pathlib import Path

from release_notes import notes

ROOT = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


MANIFEST = "plugins/devrelay/.claude-plugin/plugin.json"


def changed(root, ref):
    code = git(root, "diff", "--quiet", ref, "HEAD", "--", "plugins/devrelay").returncode
    if code not in (0, 1):
        raise ValueError(f"git could not compare with {ref}")
    return code == 1


def check(root=ROOT):
    version = json.loads((root / MANIFEST).read_text(encoding="utf-8"))["version"]
    advice = "raise the version in plugin.json and add its CHANGELOG.md section"
    # The tag appears only once the release job has run, so the base is compared as well.
    base = git(root, "show", f"HEAD^1:{MANIFEST}")
    if not base.returncode and json.loads(base.stdout)["version"] == version and changed(root, "HEAD^1"):
        raise ValueError(f"plugins/devrelay changed but the base already has {version}: {advice}")
    if git(root, "rev-parse", "-q", "--verify", f"refs/tags/v{version}").returncode:
        notes((root / "CHANGELOG.md").read_text(encoding="utf-8"), version)  # A new version needs its release notes.
        return
    if changed(root, f"refs/tags/v{version}"):
        raise ValueError(f"plugins/devrelay changed but {version} is already released: {advice}")


if __name__ == "__main__":
    try:
        check()
    except ValueError as error:
        sys.exit(str(error))
