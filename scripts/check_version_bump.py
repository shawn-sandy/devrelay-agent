"""Fail when the plugin differs from the release that carries its version, so every plugin change ships."""
import json
import subprocess
import sys
from pathlib import Path

from release_notes import notes

ROOT = Path(__file__).resolve().parents[1]


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)


def check(root=ROOT):
    version = json.loads((root / "plugins/devrelay/.claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    if git(root, "rev-parse", "-q", "--verify", f"refs/tags/v{version}").returncode:
        notes((root / "CHANGELOG.md").read_text(encoding="utf-8"), version)  # A new version needs its release notes.
        return
    changed = git(root, "diff", "--quiet", f"refs/tags/v{version}", "HEAD", "--", "plugins/devrelay").returncode
    if changed == 1:
        raise ValueError(f"plugins/devrelay changed but {version} is already released: raise the version in "
                         "plugin.json and add its CHANGELOG.md section")
    if changed:
        raise ValueError(f"git could not compare with v{version}")


if __name__ == "__main__":
    try:
        check()
    except ValueError as error:
        sys.exit(str(error))
