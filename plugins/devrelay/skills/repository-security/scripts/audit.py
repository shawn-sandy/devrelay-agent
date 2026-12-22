#!/usr/bin/env python3
"""Read-only GitHub.com metadata and bounded alert samples; no secret contents emitted."""
import argparse
import datetime
import json
import re
import subprocess
import sys
from urllib.parse import quote

REPO = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+\Z")

def get(path):
    try:
        p = subprocess.run(["gh", "api", "--hostname", "github.com", "--method", "GET", path],
                           capture_output=True, text=True, timeout=45, check=False)
        if p.returncode:
            # Never echo raw stderr or response body.
            match = re.search(r"HTTP (\d{3})", p.stderr)
            return {"status": "unknown", "reason": "HTTP " + match[1] if match else "request failed"}
        return {"status": "verified", "data": json.loads(p.stdout)}
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return {"status": "unknown", "reason": "CLI unavailable, timed out, or invalid JSON"}

def select(result, fields):
    if result["status"] != "verified":
        return result
    d = result["data"]
    if not isinstance(d, dict):
        return {"status": "unknown", "reason": "unexpected response shape"}
    return {"status": "verified", "observed": {k: d[k] for k in fields if k in d}}

def sample(result):
    if result["status"] != "verified":
        return result
    d = result["data"]
    if not isinstance(d, list):
        return {"status": "unknown", "reason": "unexpected response shape"}
    return {"status": "verified", "open_alert_sample_count": len(d),
            "complete": len(d) < 100, "note": "At most first 100 open alerts; no alert contents retained."}

def rows(result, fields, limit=100):
    if result["status"] != "verified":
        return result
    d = result["data"]
    if not isinstance(d, list):
        return {"status": "unknown", "reason": "unexpected response shape"}
    return {"status": "verified", "sample": [{k: x[k] for k in fields if k in x} for x in d if isinstance(x, dict)],
            "complete": len(d) < limit}

def recent_runs(result, limit):
    if result["status"] != "verified":
        return result
    d = result["data"]
    runs = d.get("workflow_runs") if isinstance(d, dict) else None
    if not isinstance(runs, list):
        return {"status": "unknown", "reason": "unexpected response shape"}
    # A fork's branch can share this branch's name, so pull request runs say nothing about this branch.
    own = [x for x in runs if isinstance(x, dict) and not str(x.get("event", "")).startswith("pull_request")]
    out = rows({"status": "verified", "data": own}, ["name", "event", "status", "conclusion", "head_sha", "created_at"])
    out["complete"] = len(runs) < limit
    return out

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo")
    args = parser.parse_args()
    if not REPO.fullmatch(args.repo) or args.repo.split("/")[1] in {".", ".."}:
        parser.error("expected OWNER/REPO on github.com")
    base = "repos/" + args.repo
    repo = select(get(base), ["full_name", "default_branch", "visibility", "permissions", "security_and_analysis", "archived"])
    data = repo.get("observed", {})
    if data.get("full_name", "").lower() != args.repo.lower() or not data.get("default_branch"):
        print(json.dumps({"repository": args.repo, "status": "blocked", "reason": "repository identity or default branch unverified"}))
        return 2
    branch = quote(data["default_branch"], safe="")
    checks = {"account": select(get("user"), ["login"]),
              "repository": repo,
              "default_branch": select(get(base + "/branches/" + branch), ["name", "protected"]),
              "classic_protection": select(get(base + "/branches/" + branch + "/protection"),
                  ["required_status_checks", "required_pull_request_reviews", "enforce_admins", "allow_force_pushes", "allow_deletions"]),
              "actions_policy": select(get(base + "/actions/permissions"), ["enabled", "allowed_actions"]),
              "workflow_token": select(get(base + "/actions/permissions/workflow"), ["default_workflow_permissions", "can_approve_pull_request_reviews"]),
              "code_scanning_setup": select(get(base + "/code-scanning/default-setup"), ["state", "languages", "query_suite"])}
    checks["rulesets"] = rows(get(base + "/rulesets?includes_parents=true&per_page=100"),
                              ["id", "name", "target", "enforcement", "source_type"])
    checks["default_branch_rules"] = rows(get(base + "/rules/branches/" + branch + "?per_page=100"),
                                          ["type", "ruleset_source_type", "ruleset_source", "ruleset_id", "parameters"])
    checks["recent_runs"] = recent_runs(get(base + "/actions/runs?branch=" + branch + "&per_page=20"), 20)
    checks["code_scanning_analyses"] = rows(
        get(base + "/code-scanning/analyses?ref=refs%2Fheads%2F" + branch + "&per_page=20"),
        ["commit_sha", "created_at", "category", "results_count", "error", "warning"], 20)
    for key, endpoint in [("dependabot", "dependabot/alerts"), ("code_scanning", "code-scanning/alerts")]:
        checks[key] = sample(get(base + "/" + endpoint + "?state=open&per_page=100"))
    checks["secret_scanning_alerts"] = {"status": "unknown", "reason": "Raw alert endpoint may expose secret values; use an authorized redacted count or UI summary."}
    print(json.dumps({"repository": data["full_name"], "collected_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
                      "mode": "read-only", "checks": checks,
                      "limitations": ["Inspect release branches, ruleset bypasses and workflow files separately. Recent runs and analyses cover the default branch only."]}, indent=2))
    return 0

if __name__ == "__main__":
    sys.exit(main())
