"""Fail when a plugin change does not raise the version, so every plugin change ships.

The version must be above the one on the last commit's first parent (in CI, the base branch) and not yet tagged.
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


def number(version):
    return tuple(int(part) for part in version.split("."))


def check(root=ROOT):
    version = json.loads((root / MANIFEST).read_text(encoding="utf-8"))["version"]
    advice = "raise the version in plugin.json and add its CHANGELOG.md section"
    # The tag appears only once the release job has run, so the base is compared as well.
    base = git(root, "show", f"HEAD^1:{MANIFEST}")
    if not base.returncode and changed(root, "HEAD^1"):
        previous = json.loads(base.stdout)["version"]
        if number(version) <= number(previous):
            raise ValueError(f"plugins/devrelay changed and the base has {previous}, not below {version}: {advice}")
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
