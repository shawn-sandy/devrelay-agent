#!/usr/bin/env python3
"""Check, measure and render an implementation brief.

Standard library only (Python 3.9+). The markdown brief is the source of truth; this script never edits it.
It reuses the implementation-blueprint skill's front matter parser, checkbox parser, embedding and HTML shell
(both skills ship in the same plugin), so there is one copy of each.

  python3 brief.py check  brief.md            # exit 1 if any error
  python3 brief.py status brief.md            # progress as JSON
  python3 brief.py render brief.md [-o out]   # embed the brief in the HTML shell
  python3 brief.py shell  [-o assets/brief.html]   # rebuild the shell from the blueprint shell and assets/brief.js

The same rules run in the browser inside assets/brief.html (the `brief-view` script). Keep the two in step:
scripts/test_brief.py at the repository root compares them.
"""
import argparse
import html
import importlib.util
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
SHELL = HERE / "assets" / "brief.html"
VIEW_JS = HERE / "assets" / "brief.js"

_path = HERE.parent / "implementation-blueprint" / "scripts" / "blueprint.py"
_spec = importlib.util.spec_from_file_location("blueprint", _path)
blueprint = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(blueprint)

# The size rule: a brief past any of these is flagged and a blueprint is offered. Change them here and in assets/brief.js.
MAX_LINES = 200
MAX_SCOPE_ITEMS = 5
MAX_CRITERIA = 6

BRANCH_PLACEHOLDER = "__BRIEF_BRANCH__"
STATUSES = blueprint.STATUSES
TITLE_RE = re.compile(r"^# (?:Implementation brief|Brief):\s*(.+?)\s*$", re.I)
ITEM_RE = re.compile(r"^(?:[-*+]|\d+[.)])\s+\S")
LABEL_RE = re.compile(r"^\*\*(Goal and Scope|Goal|Scope|Constraints|Developer handoff|Acceptance criteria|Verification|Delivery|Approval):\*\*[ \t]*(.*)$", re.I)


def _body(text):
    """The lines after the front matter block, if there is one."""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                return lines[index + 1:]
    return lines


def count_items(scope):
    """Top-level list items in a section: the shallowest indent wins, so nested points and fenced examples are not counted."""
    indents = []
    fence = None
    for line in scope.split("\n"):
        stripped = line.strip()
        if fence is None and stripped.startswith("```"):
            fence = stripped[: len(stripped) - len(stripped.lstrip("`"))]
        elif fence is not None and stripped.startswith(fence) and stripped.strip("`") == "":
            fence = None
        elif fence is None and ITEM_RE.match(line.lstrip()):
            indents.append(len(line) - len(line.lstrip()))
    return indents.count(min(indents)) if indents else 0


def parse(text):
    """Parse a brief into a plain dict: meta, title, sections (by lower-case label) and criteria."""
    text = text.lstrip("\ufeff")  # a UTF-8 byte order mark, as some editors write, must not hide the front matter
    raw = {}
    title = ""
    current = None
    fence = None
    for line in _body(text):
        stripped = line.strip()
        if fence is None and stripped.startswith("```"):
            fence = stripped[: len(stripped) - len(stripped.lstrip("`"))]
        elif fence is not None and stripped.startswith(fence) and stripped.strip("`") == "":
            fence = None
        elif fence is None:
            match = TITLE_RE.match(line)
            if match and not title and current is None:
                title = match[1]
                continue
            match = LABEL_RE.match(line)
            if match:
                current = match[1].lower()
                raw.setdefault(current, []).append(match[2])
                continue
        if current is not None:
            raw[current].append(line)
    sections = {key: "\n".join(lines).strip("\n") for key, lines in raw.items()}
    scope = sections.get("scope", sections.get("goal and scope", ""))
    # The developer handoff does not count toward the size limit, so its lines are taken off.
    handoff = "\n".join(raw["developer handoff"]).rstrip("\n").count("\n") + 1 if "developer handoff" in raw else 0
    return {"meta": blueprint.parse(text)["meta"], "title": title, "sections": sections,
            "lines": len(text.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n").split("\n")) - handoff,
            "handoff": blueprint.parse_handoff(sections.get("developer handoff", "")),
            "scope_items": count_items(scope),
            "criteria": blueprint._parse_checks(raw.get("acceptance criteria", []))}


def _status(spec):
    return spec["meta"].get("status", "draft").lower()


def check(spec):
    """Return a list of (level, code, message). Level is 'error' or 'warning'."""
    issues = []
    status = _status(spec)
    if status not in STATUSES:
        issues.append(("error", "status", f"status must be one of {', '.join(STATUSES)}"))
    if not spec["title"]:
        issues.append(("error", "title", "missing the '# Implementation brief: <title>' line"))
    both = spec["sections"].get("goal and scope", "").strip()  # SKILL.md lets a simple brief combine the two
    if not both and not spec["sections"].get("goal", "").strip():
        issues.append(("error", "goal", "missing Goal (a '**Goal:**' paragraph)"))
    if not both and not spec["sections"].get("scope", "").strip():
        issues.append(("error", "scope", "missing Scope (a '**Scope:**' list)"))
    if not spec["criteria"]:
        issues.append(("error", "criteria", "missing Acceptance criteria (a '**Acceptance criteria:**' list of '- [ ]' items)"))
    if blueprint.needs_verification(spec) and not spec["sections"].get("verification", "").strip():
        issues.append(("error", "verification", "missing Verification (a '**Verification:**' walk of the finished result, start to finish)"))
    blueprint.check_handoff(spec, lambda *issue: issues.append(issue))
    blueprint.check_status(spec, status, lambda *issue: issues.append(issue))
    if status == "draft" and any(c["done"] for c in spec["criteria"]):
        issues.append(("warning", "draft-ticked", "status is draft but some criteria are ticked; set in-progress"))
    over = [f"{n} {what} (limit {cap})" for n, what, cap in (
        (spec["lines"], "lines", MAX_LINES), (spec["scope_items"], "scope items", MAX_SCOPE_ITEMS),
        (len(blueprint.build_checks(spec["criteria"])), "build checks", MAX_CRITERIA)) if n > cap]
    if over:
        issues.append(("warning", "oversized", f"brief is too big for one screen: {', '.join(over)}; offer an implementation blueprint instead"))
    return issues


def progress(spec):
    checks = blueprint.build_checks(spec["criteria"])
    done, total = sum(c["done"] for c in checks), len(checks)
    return {"status": _status(spec), "criteria": {"done": done, "total": total},
            "percent": (200 * done + total) // (2 * total) if total else 0,
            "complete": bool(total) and done == total,
            **blueprint.release_progress(spec),
            **blueprint.handoff_progress(spec)}


def build_shell():
    """The blueprint's HTML shell (styles, layout, core script) with the brief view in place of the blueprint view."""
    shell = blueprint.SHELL.read_text(encoding="utf-8")
    view = re.search(r'<script id="blueprint-view">.*?</script>', shell, re.S)
    if view is None:
        raise ValueError("blueprint shell has no view script to replace")
    script = '<script id="brief-view">\n' + VIEW_JS.read_text(encoding="utf-8") + "</script>"
    shell = shell[: view.start()] + script + shell[view.end():]
    # The file chooser is visually hidden, so show its focus on the drop area (brief view only).
    # A code block inside a checklist item must scroll within it instead of widening the page.
    shell = shell.replace("</style>", ".drop:focus-within { outline: 3px solid var(--accent); outline-offset: 2px; }\n"
                          "ul.checks li > div { flex: 1; min-width: 0; }\npre + div { margin-bottom: .75rem; }\n</style>", 1)
    for old, new in (
        ('<meta name="blueprint-repo" content="__BLUEPRINT_REPO__">',
         f'<meta name="blueprint-repo" content="__BLUEPRINT_REPO__">\n<meta name="brief-branch" content="{BRANCH_PLACEHOLDER}">'),
        ('content="DevRelay implementation-blueprint"', 'content="DevRelay implementation-brief"'),
        ("<title>Implementation blueprint</title>", "<title>Implementation brief</title>"),
        ("An implementation blueprint: a build plan shown from its markdown spec, with an objective, numbered steps that each "
         "have a why and a verify, acceptance criteria as checkboxes, and a status chip with a progress bar. Lanes and phases "
         "group the steps. Also called a project plan or implementation plan.",
         "An implementation brief: a short development request shown from its markdown, with a goal, scope, constraints, "
         "developer tasks, acceptance criteria as checkboxes, a verification walk, delivery, and a status chip with a progress bar."),
        ("Open an implementation blueprint", "Open an implementation brief"),
        ("This page shows a blueprint's markdown spec.", "This page shows a brief's markdown."),
        ("Show blueprint", "Show brief"),
    ):
        if old not in shell:
            raise ValueError(f"blueprint shell changed: {old[:40]!r} not found")
        shell = shell.replace(old, new)
    return shell


def branch_name(brief_path):
    """The branch that holds the brief, for a brief the default branch does not have yet; "" when it does, or when git cannot tell."""
    path = Path(brief_path).resolve()

    def git(*args):
        try:
            found = subprocess.run(["git", "-C", str(path.parent), *args], capture_output=True, encoding="utf-8", errors="replace")
        except OSError:
            return None
        return found.stdout.strip() if found.returncode == 0 else None

    branch = git("symbolic-ref", "--quiet", "--short", "HEAD")
    if not branch:  # no repository, or no branch checked out
        return ""
    default = git("symbolic-ref", "--quiet", "refs/remotes/origin/HEAD")
    for ref in ([default] if default else []) + [f"refs/{place}/{name}" for place in ("remotes/origin", "heads") for name in ("main", "master")]:
        if git("rev-parse", "--verify", "--quiet", ref + "^{commit}") is None:
            continue
        name = re.sub(r"^refs/(?:remotes/origin|heads)/", "", ref)
        # A path that starts with ./ is read from the folder git runs in.
        return "" if branch == name or git("cat-file", "-e", f"{ref}:./{path.name}") is not None else branch
    return ""


def embed(text, shell_text, path="", repo="", branch=""):
    page = blueprint.embed(text, shell_text, path, repo)
    # The branch goes in last, so a name that contains another placeholder is never searched for one. The whole tag is
    # matched, and only once: it comes before the brief, and the escaped path and name before it cannot contain a tag.
    # An unknown branch stays as the placeholder, which the view reads as "no branch".
    tag = '<meta name="brief-branch" content="{}">'
    return page.replace(tag.format(BRANCH_PLACEHOLDER), tag.format(html.escape(branch)), 1) if branch else page


def _report(issues, out):
    for level, code, message in issues:
        print(f"{level}: {message} [{code}]", file=out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "status", "render", "fingerprint", "shell"))
    parser.add_argument("brief", type=Path, nargs="?")
    parser.add_argument("-o", "--output", type=Path)
    args = parser.parse_args(argv)
    if args.command == "shell":
        (args.output or SHELL).write_text(build_shell(), encoding="utf-8")
        return 0
    if args.brief is None:
        parser.error("a brief path is required")
    text = args.brief.read_text(encoding="utf-8")
    if args.command == "fingerprint":  # what to record as `published:` after publishing
        print(blueprint.fingerprint(text))
        return 0
    spec = parse(text)
    issues = check(spec)
    errors = [i for i in issues if i[0] == "error"]
    if args.command == "status":
        print(json.dumps(progress(spec), indent=2))
        return 0
    _report(issues, sys.stderr)
    if args.command == "check":
        if not errors:
            print(f"ok: {args.brief} ({len(issues)} warnings)")
        return 1 if errors else 0
    if errors:
        print("not rendered: fix the errors above in the markdown brief", file=sys.stderr)
        return 1
    output = args.output or args.brief.with_suffix(".html")
    if output.resolve() == args.brief.resolve() or (output.exists() and output.samefile(args.brief)):
        print("not rendered: the output path is the markdown brief itself; choose an .html path", file=sys.stderr)
        return 1
    output.write_text(embed(text, SHELL.read_text(encoding="utf-8"), blueprint.repo_path(args.brief),
                            blueprint.repo_name(args.brief), branch_name(args.brief)), encoding="utf-8")
    if _status(spec) in ("built", "done"):  # errors stop the render, so this is the only page without a prompt
        print(f"warning: the page has no build prompt, because the brief is {_status(spec)} [no-prompt]", file=sys.stderr)
    print(f"rendered: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
