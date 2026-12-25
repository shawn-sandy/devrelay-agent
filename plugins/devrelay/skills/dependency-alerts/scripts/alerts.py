#!/usr/bin/env python3
"""Read a repository's open Dependabot alerts, group the npm ones into small fixes, and account for every alert.

Reads GitHub with GET requests only. It never changes the repository, an alert or a pull request.
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+\Z")
SEVERITY = {"critical": 0, "high": 1, "medium": 2, "low": 3}
MAX_PULLS = 3
MAX_PAGES = 20
BRANCH_PREFIX = "fix/alerts-"
LOCK = "package-lock.json"


# --- versions -------------------------------------------------------------

def parse(version):
    """Return a sortable key for a semantic version, or None if it is not one."""
    match = re.fullmatch(r"v?(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-([0-9A-Za-z.-]+))?(?:\+.*)?", str(version).strip())
    if not match:
        return None
    pre = [(0, int(p), "") if p.isdigit() else (1, 0, p) for p in match[4].split(".")] if match[4] else []
    return (int(match[1]), int(match[2] or 0), int(match[3] or 0), 0 if pre else 1, pre)


def in_range(version, vulnerable):
    """True if version is in a GitHub range such as '>= 7.0.0, < 7.3.8'. A range we cannot read counts as a hit."""
    have = parse(version)
    if have is None:
        return True
    for part in str(vulnerable).split(","):
        match = re.fullmatch(r"\s*(>=|<=|>|<|=)?\s*(\S+)\s*", part)
        want = parse(match[2]) if match else None
        if want is None:
            return True
        ok = {">=": have >= want, "<=": have <= want, ">": have > want, "<": have < want}.get(match[1], have == want)
        if not ok:
            return False
    return True


def breaking(old, new):
    """True if npm's caret rule would not allow the step: a new major, or a new minor below 1.0."""
    a, b = parse(old), parse(new)
    if a is None or b is None:
        return True
    if a[0] or b[0]:
        return a[0] != b[0]
    return a[1] != b[1] or (a[1] == 0 and a[2] != b[2])


# --- lockfiles ------------------------------------------------------------

def installed(lock_text):
    """Return {package: {path: version}} from a package-lock.json of version 2 or 3."""
    data = json.loads(lock_text)
    if not isinstance(data.get("packages"), dict):
        raise ValueError("only package-lock.json version 2 or 3 is supported")
    found = {}
    for path, entry in data["packages"].items():
        if "node_modules/" not in path or not isinstance(entry, dict) or entry.get("link") or "version" not in entry:
            continue
        name = entry.get("name") or path.rsplit("node_modules/", 1)[1]
        found.setdefault(name, {})[path] = entry["version"]
    return found


def hits(alert, packages):
    """The installed versions an alert applies to, oldest first."""
    versions = {v for v in packages.get(alert["package"], {}).values() if in_range(v, alert["range"])}
    return sorted(versions, key=lambda v: parse(v) or ())


def lock_path(manifest):
    folder = manifest.rsplit("/", 1)[0] + "/" if "/" in manifest else ""
    return folder + LOCK


# --- GitHub ---------------------------------------------------------------

def gh(path, raw=False):
    command = ["gh", "api", "--method", "GET", path]
    if raw:
        command += ["-H", "Accept: application/vnd.github.raw+json"]
    done = subprocess.run(command, capture_output=True, text=True, timeout=90, check=False)
    if done.returncode:
        code = re.search(r"HTTP (\d{3})", done.stderr)
        # Never echo the response: it can hold details of a private repository.
        raise RuntimeError(f"GitHub answered {code[1] if code else 'with an error'} for {path.split('?')[0]}")
    return done.stdout if raw else json.loads(done.stdout)


def gh_all(path):
    """Every row of a list. Alerts page by cursor, so follow the last alert instead of a page number."""
    done = subprocess.run(["gh", "api", "--method", "GET", "--paginate", "--slurp", path],
                          capture_output=True, text=True, timeout=300, check=False)
    if done.returncode:
        code = re.search(r"HTTP (\d{3})", done.stderr)
        raise RuntimeError(f"GitHub answered {code[1] if code else 'with an error'} for {path.split('?')[0]}")
    return [row for page in json.loads(done.stdout) for row in page]


def collect(repository, prefix):
    """Read everything plan() needs. A host without gh can write the same shape by hand and pass it with --from."""
    base = "repos/" + repository
    info = gh(base)
    if info.get("full_name", "").lower() != repository.lower():
        raise RuntimeError("the repository's identity could not be confirmed")
    alerts = []
    for row in gh_all(base + "/dependabot/alerts?state=open&per_page=100"):
        weak = row["security_vulnerability"]
        alerts.append({"number": row["number"], "url": row["html_url"], "ecosystem": weak["package"]["ecosystem"],
                       "package": weak["package"]["name"], "manifest": row["dependency"]["manifest_path"],
                       "scope": row["dependency"].get("scope") or "unknown", "severity": weak["severity"],
                       "range": weak["vulnerable_version_range"],
                       "patched": (weak.get("first_patched_version") or {}).get("identifier"),
                       "advisory": row["security_advisory"]["ghsa_id"], "summary": row["security_advisory"]["summary"]})
    locks = sorted({lock_path(a["manifest"]) for a in alerts if a["ecosystem"] == "npm"})
    pulls = []
    for row in gh_all(base + "/pulls?state=open&per_page=100"):
        pull = pull_row(row, info["full_name"])
        if not relevant(pull, prefix):
            continue
        pull["locks"] = {}
        for path in locks:
            try:
                pull["locks"][path] = gh(f"{base}/contents/{quote(path)}?ref={row['head']['sha']}", raw=True)
            except RuntimeError as error:
                # Without the file the pull request clears nothing there. Any other error must stop the run, or its fix is made twice.
                if "answered 404 " not in str(error):
                    raise
        pulls.append(pull)
    closed = []
    for page in range(1, MAX_PAGES + 1):
        rows = gh(f"{base}/pulls?state=closed&sort=created&direction=desc&per_page=100&page={page}")
        closed += [p for p in (pull_row(r, info["full_name"]) for r in rows) if p["branch"].startswith(prefix)]
        if len(rows) < 100:
            break
    return {"repository": info["full_name"], "defaultBranch": info["default_branch"],
            "public": info.get("visibility", "public") == "public", "alerts": alerts, "pulls": pulls + closed}


def pull_row(row, full_name):
    head = row["head"].get("repo") or {}
    return {"number": row["number"], "url": row["html_url"], "title": row["title"], "branch": row["head"]["ref"],
            "author": row["user"]["login"], "state": row["state"], "merged": bool(row.get("merged_at")),
            "sameRepository": head.get("full_name", "").lower() == full_name.lower()}


def relevant(pull, prefix):
    """Only Dependabot's pull requests and ours. A fork can copy a branch name, so it never counts."""
    return pull["sameRepository"] and (pull["author"] == "dependabot[bot]" or pull["branch"].startswith(prefix))


# --- the plan -------------------------------------------------------------

def family(name):
    """Packages released together share a family: vitest and @vitest/browser, astro and @astrojs/node."""
    base = name[1:].split("/", 1)[0] if name.startswith("@") else name
    return base[:-2] if base.endswith("js") and len(base) > 4 and name.startswith("@") else base


def plan(source, locks, prefix=BRANCH_PREFIX):
    """Give every alert exactly one group. `locks` maps a lockfile path to the text on the default branch."""
    packages = {path: installed(text) for path, text in locks.items()}
    groups, left = [], []

    def add(status, alerts, reason, **more):
        if alerts:
            groups.append(describe(status, alerts, packages, reason, **more))

    by_reason = {}
    for alert in source["alerts"]:
        lock = lock_path(alert["manifest"])
        if alert["ecosystem"] != "npm":
            by_reason.setdefault(("not-covered", f"{alert['ecosystem']} is not covered yet, only npm is"), []).append(alert)
        elif lock not in packages:
            by_reason.setdefault(("not-covered", f"there is no {lock}, and only npm's own lockfile is covered yet"), []).append(alert)
        elif not hits(alert, packages[lock]):
            by_reason.setdefault(("already-clear", "the default branch no longer installs an affected version; GitHub has not caught up"), []).append(alert)
        else:
            left.append(alert)
    for (status, reason), alerts in by_reason.items():
        add(status, alerts, reason)

    # An alert that an open pull request clears belongs to that pull request. Ours come first, then the one clearing most.
    ours = lambda p: p["branch"].startswith(prefix) and p["author"] != "dependabot[bot]"
    open_pulls = [p for p in source["pulls"] if p["state"] == "open" and relevant(p, prefix)]
    cleared = {}
    for pull in open_pulls:
        seen = {path: installed(text) for path, text in pull.get("locks", {}).items()}
        cleared[pull["number"]] = [a["number"] for a in left if lock_path(a["manifest"]) in seen
                                   and not hits(a, seen[lock_path(a["manifest"])])]
    claimed_packages = {}
    for pull in sorted(open_pulls, key=lambda p: (not ours(p), -len(cleared[p["number"]]), p["number"])):
        mine = [a for a in left if a["number"] in cleared[pull["number"]]]
        left = [a for a in left if a not in mine]
        if ours(pull):
            for alert in mine:
                claimed_packages.setdefault((lock_path(alert["manifest"]), alert["package"]), pull)
            add("in-pull-request", mine, f"#{pull['number']} already clears it and waits for review", pull=pull)
        else:
            add("test-pull-request", mine, f"Dependabot already opened #{pull['number']}: test that one", pull=pull)

    fixable, unfixable = [], []
    for alert in left:
        waiting = claimed_packages.get((lock_path(alert["manifest"]), alert["package"]))
        if not alert["patched"]:
            unfixable.append(alert)
        elif waiting:
            add("waiting", [alert], f"#{waiting['number']} already changes this package; fix the rest after it merges", pull=waiting)
        else:
            fixable.append(alert)
    add("no-fix", unfixable, "no fixed version has been released")

    for alerts in related(fixable, packages):
        group = describe("to-do", alerts, packages, "")
        group["branch"] = prefix + slug(group)
        refused = next((p for p in source["pulls"] if p["state"] == "closed" and not p["merged"] and p["sameRepository"]
                        and p["branch"] == group["branch"]), None)
        if refused:
            group.update(status="declined", pull=short(refused), reason=f"#{refused['number']} proposed exactly this and was closed without merging")
        groups.append(group)

    order = {"test-pull-request": 0, "to-do": 0}
    groups.sort(key=lambda g: (order.get(g["status"], 1), SEVERITY.get(g["severity"], 9), g["major"], g["scope"] != "runtime",
                               -len(g["alerts"]), g["id"]))
    names = {}
    for group in groups:
        names[group["id"]] = names.get(group["id"], 0) + 1
        if names[group["id"]] > 1:
            group["id"] += f"-{names[group['id']]}"
    counted = sorted(n for g in groups for n in g["alerts"])
    if counted != sorted(a["number"] for a in source["alerts"]):
        raise AssertionError("an alert was lost or counted twice")
    return {"repository": source["repository"], "defaultBranch": source["defaultBranch"], "public": source["public"],
            "maxPullRequests": MAX_PULLS, "groups": groups, "alerts": source["alerts"]}


def related(alerts, packages):
    """Join alerts of one family or one advisory. Steps that can break an app are kept apart from those that should not."""
    parent = {a["number"]: a["number"] for a in alerts}

    def find(n):
        while parent[n] != n:
            n = parent[n]
        return n

    first = {}
    for alert in alerts:
        lock = lock_path(alert["manifest"])
        big = is_major(alert, packages[lock])
        for key in ((lock, big, "family", family(alert["package"])), (lock, big, "advisory", alert["advisory"])):
            other = first.setdefault(key, alert["number"])
            parent[find(alert["number"])] = find(other)
    joined = {}
    for alert in alerts:
        joined.setdefault(find(alert["number"]), []).append(alert)
    return list(joined.values())


def is_major(alert, packages):
    return bool(alert["patched"]) and any(breaking(v, alert["patched"]) for v in hits(alert, packages))


def describe(status, alerts, packages, reason, pull=None):
    steps = {}
    for alert in alerts:
        for version in hits(alert, packages.get(lock_path(alert["manifest"]), {})) or [None]:
            key = (lock_path(alert["manifest"]), alert["package"], version)
            if alert["patched"] and (not steps.get(key) or parse(alert["patched"]) > parse(steps[key])):
                steps[key] = alert["patched"]
            else:
                steps.setdefault(key, alert["patched"])
    upgrades = [{"lockfile": k[0], "package": k[1], "from": k[2], "to": v,
                 "installedAt": sorted(p for p, have in packages.get(k[0], {}).get(k[1], {}).items() if have == k[2])}
                for k, v in sorted(steps.items(), key=lambda s: (s[0][0], s[0][1], parse(s[0][2]) or ()))]
    names = sorted({a["package"] for a in alerts})
    major = any(u["from"] and u["to"] and breaking(u["from"], u["to"]) for u in upgrades)
    head = f"pr-{pull['number']}" if pull and status != "waiting" else family(names[0]) if status == "to-do" else status
    group = {"id": head + ("-major" if major and status == "to-do" else ""), "status": status, "reason": reason, "packages": names, "major": major,
             "severity": min((a["severity"] for a in alerts), key=lambda s: SEVERITY.get(s, 9)),
             "scope": "runtime" if any(a["scope"] == "runtime" for a in alerts) else "development",
             "alerts": sorted(a["number"] for a in alerts), "upgrades": upgrades}
    if pull:
        group["pull"] = short(pull)
    return group


def short(pull):
    return {k: pull[k] for k in ("number", "url", "title", "branch")}


def slug(group):
    """The same fix always gets the same branch name, so a second run finds the first one's pull request."""
    versions = []
    for step in group["upgrades"]:
        if step["to"] not in versions:
            versions.append(step["to"])
    folder = group["upgrades"][0]["lockfile"].rpartition("/")[0]
    name = "-".join([p for p in (folder.replace("/", "-"), group["id"]) if p] + versions[:4])
    return re.sub(r"[^A-Za-z0-9._-]+", "-", name).strip("-.")


# --- after the fix --------------------------------------------------------

def cleared(plan_data, group_id, before, after):
    """Check a fix in two checkouts, against every lockfile the group names. `before` and `after` map a lockfile to its text."""
    group = find_group(plan_data, group_id)
    total = {}
    for lock in dict.fromkeys(step["lockfile"] for step in group["upgrades"]):
        for key, value in cleared_in(plan_data, group, lock, before[lock], after[lock]).items():
            total[key] = total.get(key, []) + value
    return {"group": group_id, **total}


def cleared_in(plan_data, group, lock, before, after):
    """Compare one lockfile before and after: which alerts of the group are gone, and what else moved."""
    old, new = installed(before), installed(after)
    alerts = {a["number"]: a for a in plan_data["alerts"]}
    mine = [n for n in group["alerts"] if lock_path(alerts[n]["manifest"]) == lock]
    done = [n for n in mine if not hits(alerts[n], new)]
    here = [a for a in plan_data["alerts"] if a["ecosystem"] == "npm" and lock_path(a["manifest"]) == lock]
    moved = []
    for name in sorted(set(old) | set(new)):
        a, b = sorted(set(old.get(name, {}).values())), sorted(set(new.get(name, {}).values()))
        if a != b:
            gone, came = [v for v in a if v not in b], [v for v in b if v not in a]
            moved.append({"package": name, "from": gone, "to": came,
                          "major": bool(gone and came) and any(all(breaking(g, c) for g in gone) for c in came)})
    return {"cleared": done, "remaining": [n for n in mine if n not in done],
            "alsoCleared": [a["number"] for a in here if a["number"] not in group["alerts"] and hits(a, old) and not hits(a, new)],
            "nowAffected": [a["number"] for a in here if not hits(a, old) and hits(a, new)], "changed": moved,
            "unexpectedMajor": [m["package"] for m in moved if m["major"] and m["package"] not in group["packages"]]}


def find_group(plan_data, group_id):
    for group in plan_data["groups"]:
        if group["id"] == group_id:
            return group
    raise ValueError(f"no group {group_id!r} in the plan")


# --- the report -----------------------------------------------------------

RESULTS = {"opened": ("Pull request opened", ("url",)), "tested": ("Dependabot's pull request tested: safe to review", ("url",)),
           "breaks": ("Not fixed: it breaks something", ("reason", "recommendation")),
           "unproven": ("Not fixed: it could not be proven safe", ("reason", "recommendation")),
           "later": ("Left for the next run", ("reason",))}
STATUS_TEXT = {"in-pull-request": "Already in a pull request", "waiting": "Waiting for a pull request", "no-fix": "No fix exists yet",
               "not-covered": "Not covered yet", "already-clear": "Already fixed on the default branch", "declined": "You closed this fix before"}


def report(plan_data, outcomes):
    """A markdown report with every alert in it. Raises if one has no result, so nothing is dropped silently."""
    problems, rows, total = [], [], 0
    known = {g["id"] for g in plan_data["groups"]}
    problems += [f"{name}: no such group" for name in outcomes if name not in known]
    opened = 0
    for group in plan_data["groups"]:
        outcome = outcomes.get(group["id"])
        if outcome:
            text, needed = RESULTS.get(outcome.get("result"), (None, ()))
            if text is None:
                problems.append(f"{group['id']}: result must be one of {', '.join(RESULTS)}")
                continue
            problems += [f"{group['id']}: {key} is missing" for key in needed if not outcome.get(key)]
            opened += outcome["result"] == "opened"
            why = " ".join(filter(None, [outcome.get("url"), outcome.get("reason"),
                                         outcome.get("recommendation") and "Recommended: " + outcome["recommendation"]]))
        elif group["status"] in STATUS_TEXT:
            text, why = STATUS_TEXT[group["status"]], group["reason"]
        else:
            problems.append(f"{group['id']}: {len(group['alerts'])} alert(s) have no result")
            continue
        total += len(group["alerts"])
        rows.append((text, group, why))
    if problems:
        raise ValueError("\n".join(problems))
    lines = [f"{total} open alerts in {plan_data['repository']}, {opened} pull request(s) opened.", ""]
    for text in dict.fromkeys(r[0] for r in rows):
        mine = [r for r in rows if r[0] == text]
        lines += [f"**{text}** ({sum(len(r[1]['alerts']) for r in mine)} alerts)", ""]
        for _, group, why in mine:
            numbers = ", ".join(f"#{n}" for n in group["alerts"])
            lines.append(f"- {', '.join(group['packages'])} ({group['severity']}; alerts {numbers}): {why}")
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    p = commands.add_parser("plan", help="read the alerts and group them; prints JSON")
    p.add_argument("repository", help="owner/name")
    p.add_argument("--root", default=".", help="a clean checkout of the default branch")
    p.add_argument("--from", dest="source", help="JSON gathered another way, in place of gh")
    p.add_argument("--branch-prefix", default=BRANCH_PREFIX)
    p = commands.add_parser("cleared", help="check a fix against its group; exit code 1 if an alert remains")
    p.add_argument("plan")
    p.add_argument("group")
    p.add_argument("before", help="the checkout of the default branch")
    p.add_argument("after", help="the checkout with the fix")
    p = commands.add_parser("report", help="account for every alert; prints markdown")
    p.add_argument("plan")
    p.add_argument("outcomes", help='JSON: {"group id": {"result": "...", "url": "...", "reason": "...", "recommendation": "..."}}')
    args = parser.parse_args(argv)
    read = lambda name: Path(name).read_text(encoding="utf-8")
    try:
        if args.command == "plan":
            if not REPO.fullmatch(args.repository) or args.repository.split("/")[1] in {".", ".."}:
                parser.error("expected owner/name")
            source = json.loads(read(args.source)) if args.source else collect(args.repository, args.branch_prefix)
            if source["repository"].lower() != args.repository.lower():
                raise ValueError(f"the data is for {source['repository']}, not {args.repository}")
            locks = {}
            for path in {lock_path(a["manifest"]) for a in source["alerts"] if a["ecosystem"] == "npm"}:
                file = (Path(args.root) / path).resolve()
                if file.is_relative_to(Path(args.root).resolve()) and file.is_file():
                    locks[path] = file.read_text(encoding="utf-8")
            print(json.dumps(plan(source, locks, args.branch_prefix), indent=2))
        elif args.command == "cleared":
            data = json.loads(read(args.plan))
            locks = {step["lockfile"] for step in find_group(data, args.group)["upgrades"]}
            result = cleared(data, args.group, *({lock: read(Path(root) / lock) for lock in locks} for root in (args.before, args.after)))
            print(json.dumps(result, indent=2))
            return 1 if result["remaining"] or result["nowAffected"] else 0
        else:
            print(report(json.loads(read(args.plan)), json.loads(read(args.outcomes))))
    except (RuntimeError, ValueError, OSError, KeyError, subprocess.TimeoutExpired) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
