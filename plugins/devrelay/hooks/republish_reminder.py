#!/usr/bin/env python3
"""After `gh pr merge` in a session, remind it to republish blueprint pages that are out of date.

Reminds only: a hook cannot call the artifact tool. Offline: no network, git or gh. A spec is out of
date when it names an `artifact:` and its `published:` fingerprint is missing or no longer matches.
Silent (no output, exit 0) whenever nothing applies.
"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills/implementation-blueprint/scripts"))
import blueprint  # noqa: E402

# Spec text reaches the session as hook context, so only a plain slug and file name are passed on.
SAFE = re.compile(r"[A-Za-z0-9._-]{1,100}")
# `gh pr merge` as a command (start of line or after ; & |), not text that only mentions it.
MERGE = re.compile(r"(?:^|[;&|\n])\s*gh\s+pr\s+merge\b")


def plans_folders(project):
    """The configured plansDirectory (as the Claude adapter resolves it) and docs/devrelay/."""
    folders = []
    for settings in (project / ".claude/settings.local.json", project / ".claude/settings.json",
                     Path.home() / ".claude/settings.json"):
        try:
            value = json.loads(settings.read_text(encoding="utf-8")).get("plansDirectory")
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(value, str) and value:
            folders.append(project / Path(value).expanduser())
            break
    folders.append(project / "docs/devrelay")
    root = project.resolve()
    return [f for f in dict.fromkeys(f.resolve() for f in folders) if f.is_relative_to(root)]


def stale(project):
    for folder in plans_folders(project):
        for path in sorted(folder.glob("*.md")):
            try:
                text = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if not text.startswith("---") or "artifact:" not in text:
                continue
            spec = blueprint.parse(text)
            if not spec["title"]:  # not a blueprint (a published brief, for example)
                continue
            meta = spec["meta"]
            slug = meta.get("artifact", "")
            if not (SAFE.fullmatch(slug) and SAFE.fullmatch(path.name)):
                continue
            if meta.get("published") != blueprint.fingerprint(text):
                yield path, slug


def main():
    try:
        event = json.load(sys.stdin)
        command = event["tool_input"]["command"]
    except (ValueError, KeyError, TypeError):
        return 0
    if not isinstance(command, str) or not MERGE.search(command):
        return 0
    project = Path(os.environ.get("CLAUDE_PROJECT_DIR") or event.get("cwd") or ".")
    found = list(stale(project))
    if not found:
        return 0
    lines = [f"- {path.relative_to(project.resolve())} (artifact {slug})" for path, slug in found]
    message = ("A pull request was merged. These blueprint specs changed since their published page was built:\n"
               + "\n".join(lines) + "\nRepublish each one as the implementation-blueprint skill's "
               "references/sync.md says under 'When the work is finished': check, render, update the artifact, "
               "then record the new published: fingerprint. Do not change any status to do it.")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": message}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
