#!/usr/bin/env python3
"""Check, measure and render an implementation blueprint spec.

Standard library only (Python 3.9+). The markdown spec is the source of
truth; this script never edits it.

  python3 blueprint.py check  plan.md            # exit 1 if any error
  python3 blueprint.py status plan.md            # progress as JSON
  python3 blueprint.py render plan.md [-o out]   # embed the spec (and its repo path) in the HTML shell
  python3 blueprint.py fingerprint plan.md       # what to record as `published:` after publishing

The same parsing and checking rules run in the browser inside
assets/blueprint.html (the `blueprint-core` script). Keep the two in step:
scripts/test_blueprint.py at the repository root compares them.
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

SHELL = Path(__file__).resolve().parents[1] / "assets" / "blueprint.html"
PLACEHOLDER = "__BLUEPRINT_SPEC__"
PATH_PLACEHOLDER = "__BLUEPRINT_PATH__"
REPO_PLACEHOLDER = "__BLUEPRINT_REPO__"
BRANCH_PLACEHOLDER = "__BLUEPRINT_BRANCH__"
# Only addresses with a host: a local-folder remote would put a folder name from this machine on the page.
REMOTE_RE = re.compile(r"^(?:(?:https?|ssh|git)://[^/]+/|(?:[\w.-]+@)?[\w.-]{2,}:(?!/))(.+?)(?:\.git)?/?$")

STATUSES = ("draft", "approved", "in-progress", "built", "done")
LEGACY_STATUS = {"todo": "draft", "in_progress": "in-progress", "completed": "done"}
TYPES = ("feature", "fix", "refactor", "docs", "chore")
# When a draft is long enough to offer a split (references/splitting.md). Keep in step with assets/blueprint.html.
MAX_STEPS = 10
MAX_LANES = 4
MAX_LANE_STEPS = 6
# When a new draft is long enough to trim (references/what-to-keep.md). Drafts made before the date are never asked.
MAX_WORDS = 2000
MAX_STEP_WORDS = 60
WORDS_FROM = "2026-12-29"
PART_RE = re.compile(r"^([1-9][0-9]*) of ([1-9][0-9]*)$")

TITLE_RE = re.compile(r"^# (?:Blueprint|Plan):\s*(.+?)\s*$")
SECTION_RE = re.compile(r"^## (.+?)\s*$")
LANE_RE = re.compile(r"^### Lane:\s*(\S+?)\s*(?:\((.*)\))?\s*$")
PHASE_RE = re.compile(r"^### Phase:\s*(.+?)\s*$")
STEP_RE = re.compile(r"^(\d+)\.\s+(?:\[([ xX])\]\s+)?(.*)$")
CHECK_RE = re.compile(r"^[-*]\s+(?:\[([ xX])\]\s+)?(.*)$")
# An unticked box at any depth and in any list style, including those the parsers fold into a parent or skip.
OPEN_BOX_RE = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\[ \][ \t]*(.*?)[ \t]*$", re.M)
BOX_RE = re.compile(r"^[ \t]*(?:[-*+]|\d+[.)])[ \t]+\[[ xX]\]")
# A closed code block. One that never closes is not matched, so a real box after it still counts as open.
FENCED_RE = re.compile(r"^[ \t]*(`{3,})(?!`)[^\n]*\n(?:[^\n]*\n)*?[ \t]*\1`*[ \t]*$", re.M)
# The developer handoff: what only a person can do, in up to three checklists.
HANDOFF = ("Before starting", "Before merging", "After merge")
HANDOFF_RE = re.compile(r"^(?:#{3,6}\s+)?(?:\*\*)?(" + "|".join(HANDOFF) + r")(?:\*\*)?:?(?:\*\*)?$", re.I)
# Why a check is still open (references/checks.md): a line of its own, so text that only mentions the marker is not a reason.
BLOCKED_RE = re.compile(r"^[*_]*Blocked[*_]*:[*_]*[ \t]+(?=\S)", re.I | re.M)
AFTER_RELEASE_RE = re.compile(r"^[*_]*After release:", re.I)
# The run that proved the finished result, start to finish: a line of its own under a check or in Verification.
RAN_RE = re.compile(r"^[ \t]*(?:[-*+][ \t]+)?[*_]*Ran[*_]*:[*_]*[ \t]+\S", re.M)
# Records made before this date never heard of the issue key or the run, so they are not asked for either.
NEW_RULES_FROM = "2026-12-25"
# Briefs made from this date on have a Verification section, and their run is noted there.
VERIFICATION_FROM = "2026-12-26"
TASK_RE = re.compile(r"^([ \t]*)(?:[-*+]|\d+[.)])[ \t]+(?:\[([ xX])\][ \t]+)?(.*)$")
LANE_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
# Best-effort: common outside addresses (including protocol-relative ones such as //localhost:3000 or
# //127.0.0.1) and common navigation. Indirect navigation can still slip past it.
PREVIEW_OUTSIDE_RE = re.compile(
    r"https?://|//[a-z0-9-]+\.[a-z]|[\"'=(]\s*//[\w\[]|\blocation\s*(?:\.|=|\[)|window\.open\s*\(", re.I)

# Accepted alternative headings, so older plan-agent specs still open.
ALIASES = {"next steps": "follow-ups", "out of scope": "follow-ups",
           "unresolved questions": "open questions"}


def open_boxes(text):
    """The first line of every unticked box in a section, with its `Blocked:` line if it has one, leaving out code examples."""
    boxes, inside = [], False
    for line in FENCED_RE.sub("", text).split("\n"):
        match, stripped = OPEN_BOX_RE.match(line), line.strip()
        if match:
            boxes.append(match[1])
            inside = True
        elif stripped and (BOX_RE.match(line) or not line.startswith((" ", "\t"))):
            inside = False
        elif stripped and inside and BLOCKED_RE.match(stripped):
            boxes[-1] += "\n" + stripped
        elif stripped and inside and "\n" in boxes[-1]:
            boxes[-1] += " " + stripped
    return boxes


def _add_line(item, line, nested):
    """Join a further line to a step or check. Its own `Blocked:` line keeps its line break, so `reason` can find it; one below
    a nested box belongs to that box. Returns whether a nested box has started."""
    nested = nested or bool(BOX_RE.match(line))
    item["text"] += ("\n" if BLOCKED_RE.match(line.strip()) and not nested else " ") + line.strip()
    return nested


def reason(text):
    """What a check's `Blocked:` line says, marker included, or "" when it has none."""
    match = BLOCKED_RE.search(text)
    return text[match.start():] if match else ""


def is_after_release(text):
    """Whether a check can only run on the installed version."""
    return bool(AFTER_RELEASE_RE.match(text))


def build_checks(criteria):
    """The checks the build itself can pass. The others start with `After release:`."""
    return [check for check in criteria if not is_after_release(check["text"])]


def next_status(spec):
    """`built` once every step and build check is ticked, `done` once nothing at all is open, otherwise ""."""
    boxes = open_boxes(spec["sections"].get("steps", "") + "\n" + spec["sections"].get("acceptance criteria", ""))
    if not spec["criteria"] or not all(item["done"] for item in spec.get("steps", []) + build_checks(spec["criteria"])) \
            or not all(map(is_after_release, boxes)):
        return ""
    return "done" if not boxes and all(item["done"] for item in spec["criteria"] + spec["handoff"]) else "built"


def _is_new(spec, since=NEW_RULES_FROM):
    made = spec["meta"].get("created", "")
    return bool(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", made)) and made >= since


def needs_verification(spec):
    """Whether this is a brief (it has no steps) made since briefs have a Verification section."""
    return "steps" not in spec and _is_new(spec, VERIFICATION_FROM)


def count_words(spec):
    """The words in a record's sections, leaving out code blocks and the developer's own tasks."""
    return sum(len(FENCED_RE.sub("", text).split()) for name, text in spec["sections"].items() if name != "developer handoff")


def check_words(spec, status, limit, add):
    """The length reminder that briefs and blueprints share: only for a new draft, and never an error."""
    if status != "draft" or not _is_new(spec, WORDS_FROM):
        return
    words = count_words(spec)
    if words > limit:
        add("warning", "wordy", f"{words} words, limit {limit}; trim what a capable builder would get right anyway")
    long = [f"{step['number']} ({len(step['text'].split())})" for step in spec.get("steps", []) if len(step["text"].split()) > MAX_STEP_WORDS]
    if long:
        add("warning", "wordy-steps", f"steps over {MAX_STEP_WORDS} words: {', '.join(long)}; name the result and leave out the method")


def issue_missing(spec, status):
    """Whether an approved record does not say how the issue question was answered."""
    return status in ("approved", "in-progress") and not spec["meta"].get("issue") and _is_new(spec)


def run_missing(spec):
    """Whether nothing in the record says that the finished result was run."""
    text = spec["sections"].get("verification", "")
    if not needs_verification(spec):  # an older brief may note it under its last check
        text = spec["sections"].get("acceptance criteria", "") + "\n" + text
    return _is_new(spec) and not RAN_RE.search(FENCED_RE.sub("", text))


def check_status(spec, status, add):
    """The rules on `built` and `done` that briefs and blueprints share."""
    open_build = [item for item in spec.get("steps", []) + build_checks(spec["criteria"]) if not item["done"]]
    open_criteria = [check for check in spec["criteria"] if not check["done"]]
    open_tasks = [task for task in spec["handoff"] if not task["done"]]
    if status == "built" and open_build:
        add("error", "built-open", f"status is built but {len(open_build)} steps or build checks are not ticked")
    if status == "done" and open_criteria:
        add("error", "done-open", f"status is done but {len(open_criteria)} acceptance criteria are not ticked")
    elif status == "done" and open_tasks:
        add("warning", "done-tasks", f"status is done but {len(open_tasks)} developer tasks are not ticked; set built")
    wanted = next_status(spec)
    if wanted and (status in ("approved", "in-progress") or status == "built" and wanted == "done"):
        add("warning", "ticked-not-done", f"{'everything' if wanted == 'done' else 'every build check'} is ticked but status is {status}; set {wanted}")
    if issue_missing(spec, status):
        add("warning", "issue-missing", "no `issue:` key; ask once whether to create an issue, then record its link or none")
    if status in ("built", "done") and run_missing(spec):
        add("warning", "run-missing", f"status is {status} but no `Ran:` line says what was run from start to finish and what it showed")


def parse_handoff(text):
    """The developer tasks in a handoff section: which checklist each is on (None outside all three), done or not, and its text.

    A box counts at any depth and in any list style, so an open one cannot be missed."""
    tasks = []
    when = None
    for line in FENCED_RE.sub("", text).split("\n"):
        stripped = line.strip()
        match = HANDOFF_RE.match(stripped)
        if match:
            when = next(name for name in HANDOFF if name.lower() == match[1].lower())
            continue
        match = TASK_RE.match(line)
        if match and (match[2] or not match[1]):
            tasks.append({"when": when, "done": (match[2] or " ").lower() == "x", "text": match[3].strip()})
        elif tasks and stripped and line.startswith((" ", "\t")):
            tasks[-1]["text"] += " " + stripped
    return tasks


def check_handoff(spec, add):
    """The handoff rules that briefs and blueprints share. A document without the section has nothing to check.

    Open tasks never hold back `done`: it describes the agent's work."""
    if "developer handoff" not in spec["sections"]:
        return
    tasks = spec["handoff"]
    if not tasks:
        add("warning", "handoff-empty", "Developer handoff has no tasks; leave the section out")
    for number, task in enumerate(tasks, 1):
        if task["when"] is None:
            add("error", "handoff-list", f"developer task {number} must be under {', '.join(HANDOFF[:2])} or {HANDOFF[2]}")


def handoff_progress(spec):
    """Developer tasks are counted apart from the build's own progress, and only when there are any."""
    tasks = spec["handoff"]
    return {"handoff": {"done": sum(task["done"] for task in tasks), "total": len(tasks)}} if tasks else {}


def release_progress(spec):
    """Checks that wait for the release are counted apart from the build's own, and only when there are any."""
    later = [check for check in spec["criteria"] if is_after_release(check["text"])]
    return {"release": {"done": sum(check["done"] for check in later), "total": len(later)}} if later else {}


def _norm(name):
    key = name.strip().lower()
    return ALIASES.get(key, key)


def parse(text):
    """Parse a blueprint spec into a plain dict."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    meta = {}
    lines = text.split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                for line in lines[1:index]:
                    if ":" in line and not line.lstrip().startswith("#"):
                        key, value = line.split(":", 1)
                        meta[key.strip()] = re.sub(r"(^|\s)#.*$", "", value).strip()
                lines = lines[index + 1:]
                break

    title = ""
    sections = {}
    order = []
    current = None
    fence = None
    for line in lines:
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
            match = SECTION_RE.match(line)
            if match:
                current = _norm(match[1])
                order.append(current)
                sections.setdefault(current, [])
                continue
        if current is not None:
            sections[current].append(line)

    spec = {"meta": meta, "title": title, "order": order,
            "sections": {k: "\n".join(v).strip("\n") for k, v in sections.items()}}
    spec["steps"], spec["lanes"], spec["phases"] = _parse_steps(sections.get("steps", []))
    spec["criteria"] = _parse_checks(sections.get("acceptance criteria", []))
    spec["handoff"] = parse_handoff(spec["sections"].get("developer handoff", ""))
    spec["previews"] = _parse_previews(sections.get("previews", []))
    return spec


def _parse_steps(lines):
    steps, lanes, phases = [], [], []
    lane = phase = None
    item = None
    fence = None
    for line in lines:
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence) and stripped.strip("`") == "":
                fence = None
            if item is not None:
                item["text"] += " " + stripped
            continue
        if stripped.startswith("```"):
            fence = stripped[: len(stripped) - len(stripped.lstrip("`"))]
            if item is not None:
                item["text"] += " " + stripped
            continue
        match = LANE_RE.match(stripped)
        if match:
            item = None
            lane = {"name": match[1], "owns": [], "after": [], "steps": [], "raw": match[2] or ""}
            for clause in (match[2] or "").split(";"):
                if ":" not in clause:
                    continue
                key, value = clause.split(":", 1)
                values = [v.strip() for v in value.split(",") if v.strip()]
                if key.strip() in ("owns", "after"):
                    lane[key.strip()] = values
            lanes.append(lane)
            phase = None
            continue
        match = PHASE_RE.match(stripped)
        if match:
            item = None
            phase = {"name": match[1], "lane": lane["name"] if lane else None, "steps": []}
            phases.append(phase)
            continue
        match = STEP_RE.match(stripped) if not line.startswith((" ", "\t")) else None
        if match:
            item = {"number": int(match[1]), "done": (match[2] or " ").lower() == "x",
                    "text": match[3], "lane": lane["name"] if lane else None,
                    "phase": phase["name"] if phase else None}
            nested = False
            steps.append(item)
            if lane:
                lane["steps"].append(item["number"])
            if phase:
                phase["steps"].append(item["number"])
            continue
        if not stripped:
            continue
        if item is not None:
            nested = _add_line(item, line, nested)
    for step in steps:
        text = step["text"]
        why = text.find("Why:")
        verify = text.find("Verify:")
        step["action"] = text[: min(i for i in (why, verify, len(text)) if i >= 0)].strip()
        step["why"] = text[why + 4: verify if verify > why else len(text)].strip() if why >= 0 else ""
        step["verify"] = text[verify + 7:].strip() if verify >= 0 else ""
    return steps, lanes, phases


def _parse_checks(lines):
    items = []
    for line in lines:
        if line.startswith((" ", "\t")):
            if items and line.strip():
                nested = _add_line(items[-1], line, nested)
            continue
        match = CHECK_RE.match(line.strip())
        if match:
            items.append({"done": (match[1] or " ").lower() == "x", "text": match[2].strip()})
            nested = False
    return items


def _parse_previews(lines):
    previews = []
    item = None
    fence = None
    body = []
    for line in lines:
        stripped = line.strip()
        if fence is not None:
            if stripped.startswith(fence) and stripped.strip("`") == "":
                fence = None
                if item is not None:
                    item["blocks"].append("\n".join(body))
                body = []
            else:
                body.append(line)
            continue
        if stripped.startswith("```"):
            fence = stripped[: len(stripped) - len(stripped.lstrip("`"))]
            continue
        if line.startswith(("- ", "* ")):
            item = {"label": line[2:].strip(), "blocks": [], "notes": []}
            previews.append(item)
        elif item is not None and stripped:
            item["notes"].append(stripped)
    for item in previews:
        item["html"] = item["blocks"][0] if len(item["blocks"]) == 1 else None
    return previews


WILD = "*?["


def _seg_match(pattern, text):
    """Match one path segment against a pattern with * and ? in linear time (no regex backtracking)."""
    pattern = re.sub(r"\*+", "*", pattern)
    p = t = 0
    star, mark = -1, 0
    while t < len(text):
        if p < len(pattern) and pattern[p] != "*" and (pattern[p] == "?" or pattern[p] == text[t]):
            p, t = p + 1, t + 1
        elif p < len(pattern) and pattern[p] == "*":
            star, mark, p = p, t, p + 1
        elif star >= 0:
            mark += 1
            p, t = star + 1, mark
        else:
            return False
    while p < len(pattern) and pattern[p] == "*":
        p += 1
    return p == len(pattern)


def _seg_meet(first, second):
    """True when two path segments could name the same folder or file (conservative)."""
    wild_first = any(c in first for c in WILD)
    wild_second = any(c in second for c in WILD)
    if not wild_first and not wild_second:
        return first == second
    if not wild_first:
        return _seg_match(second, first)
    if not wild_second:
        return _seg_match(first, second)
    cut = lambda seg: min(seg.find(c) for c in WILD if c in seg)
    tail = lambda seg: max(seg.rfind(c) for c in WILD if c in seg) + 1
    pre_a, pre_b = first[:cut(first)], second[:cut(second)]
    suf_a, suf_b = first[tail(first):], second[tail(second):]
    return ((pre_a.startswith(pre_b) or pre_b.startswith(pre_a))
            and (suf_a.endswith(suf_b) or suf_b.endswith(suf_a)))


def _meet(first, second):
    """True when two lists of segments could match the same path. `**` spans any number of folders."""
    seen = {}

    def walk(i, j):
        if (i, j) in seen:
            return seen[i, j]
        if i == len(first) or j == len(second):
            rest = first[i:] or second[j:]
            result = all(seg == "**" for seg in rest)
        elif first[i] == "**":
            result = walk(i + 1, j) or walk(i, j + 1)
        elif second[j] == "**":
            result = walk(i, j + 1) or walk(i + 1, j)
        else:
            result = _seg_meet(first[i], second[j]) and walk(i + 1, j + 1)
        seen[i, j] = result
        return result

    return walk(0, 0)


def _overlap(first, second):
    """True when two owns: entries could claim the same file.

    A plain entry whose last part has no extension (such as `docs` or `.github`) is a folder and owns everything under it.
    """
    first, second = (p[2:] if p.startswith("./") else p for p in (first, second))
    first, second = first.rstrip("/"), second.rstrip("/")
    if first == second:
        return True
    a, b = first.split("/"), second.split("/")
    for text, plain, other in ((first, a, b), (second, b, a)):
        if not any(c in text for c in WILD) and "." not in plain[-1].lstrip(".") and _meet(plain + ["**"], other):
            return True
    return _meet(a, b)


def check(spec):
    """Return a list of (level, code, message). Level is 'error' or 'warning'."""
    issues = []

    def add(level, code, message):
        issues.append((level, code, message))

    sections = spec["sections"]
    status = spec["meta"].get("status", "draft").lower()
    if status in LEGACY_STATUS:
        add("warning", "status-legacy", f"status '{status}' is a legacy word; write '{LEGACY_STATUS[status]}'")
    status = LEGACY_STATUS.get(status, status)
    if status not in STATUSES:
        add("error", "status", f"status must be one of {', '.join(STATUSES)}")
    kind = spec["meta"].get("type")
    if kind and kind not in TYPES:
        add("error", "type", f"type must be one of {', '.join(TYPES)}")
    if not spec["title"]:
        add("error", "title", "missing the '# Blueprint: <title>' line")
    objective = sections.get("objective", "")
    if not objective.strip():
        add("error", "objective", "missing ## Objective")
    elif "done when" not in objective.lower():
        add("error", "done-when", "## Objective needs a 'Done when:' check")
    if not spec["steps"]:
        add("error", "steps", "## Steps has no numbered steps")
    for step in spec["steps"]:
        if not step["why"]:
            add("error", "step-why", f"step {step['number']} has no 'Why:'")
        if not step["verify"]:
            add("error", "step-verify", f"step {step['number']} has no 'Verify:'")
    numbers = [s["number"] for s in spec["steps"]]
    if numbers and numbers != list(range(1, len(numbers) + 1)):
        add("warning", "step-numbers", "steps should be numbered 1, 2, 3... with no gaps or restarts")
    if not spec["criteria"]:
        add("error", "criteria", "## Acceptance Criteria has no checklist items")
    if not sections.get("verification", "").strip():
        add("error", "verification", "missing ## Verification")
    for phase in spec["phases"]:
        if not phase["steps"]:
            add("error", "phase-empty", f"phase '{phase['name']}' has no steps")
    _check_lanes(spec, add)
    if status == "draft":
        _check_size(spec, add)
    check_words(spec, status, MAX_WORDS, add)
    _check_part(spec, add)
    for preview in spec["previews"]:
        if preview["html"] is None or "<html" not in preview["html"].lower():
            add("error", "preview-html", f"preview '{preview['label']}' needs one ```html block with a full document")
        elif PREVIEW_OUTSIDE_RE.search(preview["html"]):
            add("warning", "preview-outside", f"preview '{preview['label']}' seems to name an outside address or navigate; "
                "previews must work offline and stay on their own page")
    for number, task in enumerate(spec["handoff"], 1):
        for label in ("Why you:", "Confirm:", *(["Blocks:"] if task["when"] == HANDOFF[0] else [])):
            if not re.search(re.escape(label) + r"\s*\S", task["text"]):
                add("error", "handoff-detail", f"developer task {number} has no '{label}'")
    check_handoff(spec, add)
    open_criteria = [c for c in spec["criteria"] if not c["done"]]
    open_steps = [s for s in spec["steps"] if not s["done"]]
    check_status(spec, status, add)
    if status == "done" and open_steps and not open_criteria:
        add("warning", "done-steps", f"status is done but {len(open_steps)} steps are not ticked")
    if status == "draft" and any(s["done"] for s in spec["steps"]):
        add("warning", "draft-ticked", "status is draft but some steps are ticked; set in-progress")
    return issues


def _check_size(spec, add):
    """Only a draft is measured: approving it settles its size, so one past draft is never nagged."""
    workers = [lane for lane in spec["lanes"] if lane["name"] != "lead"]
    if spec["lanes"]:
        if len(workers) > MAX_LANES:
            add("warning", "size-lanes", f"{len(workers)} lanes besides lead, limit {MAX_LANES}; offer to split this into parts")
        for lane in spec["lanes"]:
            if len(lane["steps"]) > MAX_LANE_STEPS:
                add("warning", "size-lane-steps", f"lane '{lane['name']}' has {len(lane['steps'])} steps, limit {MAX_LANE_STEPS}; "
                    "regroup steps that are not related, and keep related ones together")
    elif len(spec["steps"]) > MAX_STEPS:
        add("warning", "size-steps", f"{len(spec['steps'])} steps, limit {MAX_STEPS}; offer to split this into parts")


def _check_part(spec, add):
    part = spec["meta"].get("part")
    if part is None:
        return
    match = PART_RE.match(part)
    if not match or int(match[2]) < 2 or int(match[1]) > int(match[2]):
        add("warning", "part", "part must look like '1 of 2'")
    if not spec["sections"].get("parts", "").strip():
        add("warning", "parts-missing", "a blueprint that is one of several parts needs a ## Parts section linking the others")


def _check_lanes(spec, add):
    lanes = spec["lanes"]
    if not lanes:
        return
    names = [lane["name"] for lane in lanes]
    for name in sorted({n for n in names if names.count(n) > 1}):
        add("error", "lane-duplicate", f"lane '{name}' is declared twice")
    for lane in lanes:
        if not LANE_NAME_RE.match(lane["name"]):
            add("error", "lane-name", f"lane '{lane['name']}' must be kebab-case")
        if lane["name"] != "lead" and not lane["owns"]:
            add("error", "lane-owns", f"lane '{lane['name']}' needs an owns: list")
        if not lane["steps"]:
            add("error", "lane-empty", f"lane '{lane['name']}' has no steps")
        for dep in lane["after"]:
            if dep == "lead":
                add("error", "lane-after-lead", f"lane '{lane['name']}' cannot run after lead; lead runs last")
            elif dep not in names:
                add("error", "lane-after-unknown", f"lane '{lane['name']}' runs after unknown lane '{dep}'")
    outside = [s["number"] for s in spec["steps"] if s["lane"] is None]
    if outside:
        add("error", "lane-outside", "steps outside every lane: " + ", ".join(map(str, outside)))
    workers = [lane for lane in lanes if lane["name"] != "lead"]
    for index, first in enumerate(workers):
        for second in workers[index + 1:]:
            for a in first["owns"]:
                for b in second["owns"]:
                    if _overlap(a, b):
                        add("error", "lane-overlap",
                            f"lanes '{first['name']}' and '{second['name']}' both own '{a}' / '{b}'")
    graph = {lane["name"]: [d for d in lane["after"] if d in names and d != "lead"] for lane in lanes}
    state = {}

    def visit(node):
        state[node] = 1
        for dep in graph.get(node, []):
            if state.get(dep) == 1 or (dep not in state and visit(dep)):
                return True
        state[node] = 2
        return False

    if any(name not in state and visit(name) for name in graph):
        add("error", "lane-cycle", "lane after: dependencies form a cycle")
    if len(workers) >= 2 and not any(state.get(n) == 1 for n in state):
        depth = {}

        def level(node):
            if node not in depth:
                depth[node] = 0
                depth[node] = 1 + max((level(d) for d in graph.get(node, []) if d != "lead"), default=-1)
            return depth[node]

        levels = [level(w["name"]) for w in workers]
        if len(set(levels)) == len(levels):
            add("warning", "lane-serial", "every lane waits for the one before it, so nothing runs in parallel; "
                "use a plain chain (with phases if it is long) unless separate ownership matters")
    lead = next((lane for lane in lanes if lane["name"] == "lead"), None)
    if lead is not None:
        missing = [w["name"] for w in workers if w["name"] not in lead["after"]]
        if missing:
            add("error", "lead-after", "lead must run after every lane; missing: " + ", ".join(missing))


def progress(spec):
    status = spec["meta"].get("status", "draft").lower()
    status = LEGACY_STATUS.get(status, status)
    steps_done = sum(s["done"] for s in spec["steps"])
    checks = build_checks(spec["criteria"])
    criteria_done = sum(c["done"] for c in checks)
    total = len(spec["steps"]) + len(checks)
    return {
        "status": status,
        "steps": {"done": steps_done, "total": len(spec["steps"])},
        "criteria": {"done": criteria_done, "total": len(checks)},
        "percent": (200 * (steps_done + criteria_done) + total) // (2 * total) if total else 0,
        "complete": bool(checks) and criteria_done == len(checks),
        **release_progress(spec),
        **handoff_progress(spec),
    }


def fingerprint(spec_text):
    """Short hash of the spec without its own `published:` line, recorded there after each publish.

    A spec whose `published:` value differs from this has changed since its page was last published.
    Front matter is found the way parse() finds it."""
    lines = spec_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if lines and lines[0].strip() == "---":
        for index in range(1, len(lines)):
            if lines[index].strip() == "---":
                lines = [lines[0]] + [line for line in lines[1:index]
                                      if line.split(":", 1)[0].strip() != "published"] + lines[index:]
                break
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()[:12]


def repo_path(spec_path):
    """The spec's path from the root of the git repository holding it, or "" outside a repository."""
    spec_path = Path(spec_path).resolve()
    for folder in spec_path.parents:
        if (folder / ".git").exists():
            return spec_path.relative_to(folder).as_posix()
    return ""


def repo_slug(url):
    """`owner/name` from a git remote address, or "" for anything else.

    Only two plain segments pass: longer paths can be folders on a server, and odd forms can carry credentials.
    Deeper names such as GitLab subgroups go in the front matter."""
    match = REMOTE_RE.match(url.strip())
    return match[1] if match and re.fullmatch(r"[\w.-]+/[\w.-]+", match[1]) else ""


def repo_name(spec_path):
    """The `origin` repository of the checkout holding the spec, or "" when it cannot be told."""
    try:
        found = subprocess.run(["git", "-C", str(Path(spec_path).resolve().parent), "remote", "get-url", "origin"],
                               capture_output=True, text=True)
    except OSError:
        return ""
    return repo_slug(found.stdout) if found.returncode == 0 else ""


def branch_name(spec_path):
    """The branch that holds the record, for one the default branch does not have yet; "" when it does, or when git cannot tell."""
    path = Path(spec_path).resolve()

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


def embed(spec_text, shell_text, path="", repo="", branch=""):
    """Put the spec, its repository path, the repository's name and the branch (for the build prompt) into the HTML shell."""
    if PLACEHOLDER not in shell_text:
        raise ValueError("HTML shell has no spec placeholder")
    # All placeholders are replaced in one pass over the original shell, so text that was just inserted
    # (a path or a spec that happens to contain a placeholder) is never searched again.
    # An unknown value stays as the placeholder, which the view reads as "none".
    def attribute(value):
        return value.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")

    values = {PLACEHOLDER: safe_spec(spec_text), PATH_PLACEHOLDER: attribute(path) or PATH_PLACEHOLDER,
              REPO_PLACEHOLDER: attribute(repo) or REPO_PLACEHOLDER,
              BRANCH_PLACEHOLDER: attribute(branch) or BRANCH_PLACEHOLDER}
    done = set()

    def swap(match):
        token = match.group(0)
        if token in done:
            return token
        done.add(token)
        return values[token]

    return re.sub("|".join(map(re.escape, values)), swap, shell_text)


def safe_spec(spec_text):
    """Add one backslash after any "<" that leads (through backslashes) to "/script" or "!--".
    The view removes exactly one, so text that already had backslashes survives the round trip."""
    return re.sub(r"<(\\*)(/script|!--)", r"<\\\1\2", spec_text, flags=re.I)


def _report(issues, out):
    for level, code, message in issues:
        print(f"{level}: {message} [{code}]", file=out)


def warn_no_prompt(kind, status):
    """Say that the page has no build prompt. Errors stop the render, so these two are the only pages without one."""
    if status in ("built", "done"):
        print(f"warning: the page has no build prompt, because the {kind} is {status} [no-prompt]", file=sys.stderr)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "status", "render", "fingerprint"))
    parser.add_argument("spec", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--shell", type=Path, default=SHELL)
    args = parser.parse_args(argv)
    text = args.spec.read_text(encoding="utf-8")
    if args.command == "fingerprint":
        print(fingerprint(text))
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
            print(f"ok: {args.spec} ({len(issues)} warnings)")
        return 1 if errors else 0
    if errors:
        print("not rendered: fix the errors above in the markdown spec", file=sys.stderr)
        return 1
    output = args.output or args.spec.with_suffix(".html")
    if output.resolve() == args.spec.resolve() or (output.exists() and output.samefile(args.spec)):
        print("not rendered: the output path is the markdown spec itself; choose an .html path", file=sys.stderr)
        return 1
    output.write_text(embed(text, args.shell.read_text(encoding="utf-8"), repo_path(args.spec), repo_name(args.spec),
                            branch_name(args.spec)), encoding="utf-8")
    warn_no_prompt("blueprint", progress(spec)["status"])
    print(f"rendered: {output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
