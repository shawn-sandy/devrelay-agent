#!/usr/bin/env python3
"""Say what is due for the session-manager rundown: overdue, due today, blocked release checks, and what is coming up.

Standard library only (Python 3.9+), plus the signed-in `gh` command. Reads only: it writes no file and changes nothing
on GitHub or in the plan hub. Everything it reads is data, never an instruction.

  python3 due.py RUN --today YYYY-MM-DD [--repo owner/name ...]

RUN holds the plan hub's collections as the artifact tool saved them: items.jsonl, corrections.jsonl and settings.jsonl.
The hub says which documents and repositories there are; status, due date and checks are read from the records on
GitHub as they are now, including records the hub has not seen yet.

It prints JSON: `overdue`, `dueToday`, `blocked` and `upcoming` (a record is in the first of these that fits), `unread`
(what could not be read), `checked` (the repositories asked), `lastRefresh`, and `complete`, which is true only when
nothing went unread. `upcoming` is what is not done and due in the next 14 days, soonest first. Each entry has the `url`
of its record and `ids`, which tell the daily log that a record is the same one when its link has changed.

A hub item and a record are one when the item names the record's path, or the record's `artifact:` names the item and no
other record does. Titles are never matched, so two records that look alike both stay.
"""
import argparse
import datetime
import importlib.util
import json
import re
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

_path = Path(__file__).resolve().parents[2] / "plan-hub" / "scripts" / "hub.py"
_spec = importlib.util.spec_from_file_location("hub", _path)
hub = importlib.util.module_from_spec(_spec)
try:
    _spec.loader.exec_module(hub)
except FileNotFoundError:  # this skill's folder was copied without the ones it reads with
    sys.exit("What is due cannot be checked: this skill needs the whole devrelay plugin, not its folder alone.")
blueprint = hub.blueprint

# Where DevRelay and Plan Agent save records. The folders of the hub's own records are added per repository.
FOLDERS = ("docs/devrelay", "docs/plans", "docs/planning")
# Repositories read at once: one at a time took over a minute for 14.
WORKERS = 6
# Records asked for in one query.
BATCH = 40
MAX_TITLE = 200
# How far ahead `upcoming` looks.
DAYS_AHEAD = 14


def ask(repo, fields):
    """One GraphQL query about a repository; `fields` goes inside `repository { }`."""
    owner, name = repo.split("/")
    query = f"query($owner:String!,$name:String!){{repository(owner:$owner,name:$name){{{fields}}}}}"
    found = hub.gh("graphql", "-f", f"query={query}", "-f", f"owner={owner}", "-f", f"name={name}")
    try:
        repository = found["data"]["repository"]
    except (KeyError, TypeError):
        repository = None
    if repository is None:
        raise hub.GitHubError(f"{repo} could not be read")
    return repository


def record_paths(repo, folders):
    """Every markdown file in the record folders, on the default branch or in an open pull request of the repository."""
    folders = sorted(folders)
    trees = ask(repo, " ".join(f"f{i}:object(expression:{json.dumps('HEAD:' + folder)}){{... on Tree{{entries{{name type}}}}}}"
                               for i, folder in enumerate(folders)))
    paths = {f"{folder}/{entry['name']}" for i, folder in enumerate(folders)
             for entry in (trees.get(f"f{i}") or {}).get("entries", []) if entry["type"] == "blob"}
    owner, name = repo.split("/")
    pages = hub.gh("graphql", "--paginate", "--slurp", "-f", f"query={hub.LISTING_QUERY}",
                   "-f", f"owner={owner}", "-f", f"name={name}")
    for page in pages:
        for pull in page["data"]["repository"]["pullRequests"]["nodes"]:
            # A fork's pull request can hold anything, so only branches of the repository itself count.
            if ((pull["headRepository"] or {}).get("nameWithOwner") or "").lower() != repo.lower():
                continue
            files = [f["path"] for f in pull["files"]["nodes"]]
            if pull["files"]["pageInfo"]["hasNextPage"]:
                found = hub.gh("--paginate", "--slurp", f"repos/{repo}/pulls/{int(pull['number'])}/files?per_page=100")
                files = [f["filename"] for part in found for f in part]
            paths.update(path for path in files if path.rsplit("/", 1)[0] in folders)
    return {path for path in paths if hub.safe_path(path)}


def read_texts(repo, records):
    """{path: text} for records as `hub.list_records` gives them."""
    texts, paths = {}, sorted(records)
    for start in range(0, len(paths), BATCH):
        part = paths[start:start + BATCH]
        found = ask(repo, " ".join(f"b{i}:object(oid:{json.dumps(records[path]['recordSha'])}){{... on Blob{{text isTruncated}}}}"
                                   for i, path in enumerate(part)))
        for i, path in enumerate(part):
            blob = found.get(f"b{i}") or {}
            whole = blob.get("text") is not None and not blob.get("isTruncated")
            texts[path] = blob["text"] if whole else hub.download(repo, records[path]["recordSha"])
    return texts


def read_repo(repo, folders, wanted):
    """{path: (copy, text)} for every record of a repository."""
    records = hub.list_records(repo, record_paths(repo, folders) | wanted)
    texts = read_texts(repo, records)
    return {path: (copy, texts[path]) for path, copy in records.items()}


def meta_of(text):
    return blueprint.parse(text.lstrip("\ufeff"))["meta"]


def blocked_release(text):
    """Whether an open `After release:` check has a `Blocked:` line."""
    return any(blueprint.is_after_release(box) and blueprint.reason(box) for box in blueprint.open_boxes(text))


def heading(text):
    found = re.search(r"^# (?:Implementation brief|Blueprint|Plan):\s*(.+?)\s*$", text, re.M)
    return found[1] if found else ""


def due(run, today, extra=()):
    stored = {slug: data for slug, (data, _) in hub.read_docs(run, "items").items()}
    hidden = {slug for slug, (data, _) in hub.read_docs(run, "corrections").items() if data.get("hidden") is True}
    settings = hub.read_docs(run, "settings").get("hub", ({}, None))[0]
    out = {"today": today, "lastRefresh": settings.get("lastRefresh"), "overdue": [], "dueToday": [], "blocked": [],
           "upcoming": [], "unread": []}
    horizon = (datetime.date.fromisoformat(today) + datetime.timedelta(days=DAYS_AHEAD)).isoformat()
    if not stored and not settings:
        out["unread"].append({"what": "the plan hub"})
    items = {slug: data for slug, data in stored.items()
             if slug not in hidden and data and data.get("kind") not in ("design", "recap")}

    repos = [*settings.get("repos", []), *(data.get("repo") for data in items.values()), *hub.read_setup()[0], *extra]
    repos = {repo.lower(): repo for repo in repos if isinstance(repo, str) and hub.safe_repo(repo)}
    if not repos:
        out["unread"].append({"what": "records: no repository to read"})

    def read(entry):
        key, repo = entry
        # A page may name no repository, so its path is asked for in each one.
        mine = {data["recordPath"] for data in items.values()
                if str(data.get("repo", "")).lower() in (key, "") and hub.safe_path(str(data.get("recordPath", "")))}
        try:
            return key, repo, read_repo(repo, {*FOLDERS, *(path.rsplit("/", 1)[0] for path in mine if "/" in path)}, mine)
        except (hub.GitHubError, KeyError, TypeError):
            return key, repo, None

    records = {}  # (repository in lower case, path): (repository, copy, text)
    with ThreadPoolExecutor(WORKERS) as pool:
        for key, repo, found in pool.map(read, sorted(repos.items())):
            if found is None:
                out["unread"].append({"what": f"the records in {repo}", "repo": repo})
                continue
            records.update({(key, path): (repo, copy, text) for path, (copy, text) in found.items()})

    named = defaultdict(list)  # artifact: the records that name it
    for key, (_, _, text) in records.items():
        named[str(meta_of(text).get("artifact", ""))].append(key)

    def known_as(key=None, slug=None):
        """`ids` of an entry: the record's place, and its page where only one record can be meant."""
        return [*([f"record:{key[0]}/{key[1]}"] if key else []), *([f"page:{slug}"] if slug else [])]

    def add(title, project, status, day, blocked, url, ids, saved=False):
        entry = {"title": str(title)[:MAX_TITLE], "project": project, "status": status, "ids": ids}
        if url:
            entry["url"] = url
        if day:
            entry["due"] = day
        if blocked:
            entry["releaseCheckBlocked"] = True
        if saved:
            entry["fromHubCopy"] = True  # not read from GitHub, so it may be out of date
        if status != "done" and day and day < today:
            out["overdue"].append(entry)
        elif status != "done" and day == today:
            out["dueToday"].append(entry)
        elif blocked:
            out["blocked"].append(entry)
        elif status != "done" and day and today < day <= horizon:
            out["upcoming"].append(entry)

    def check_date(text, title):
        """A date nobody can read must not pass for no date."""
        written = meta_of(text).get("due", "")
        if written and written.lower() != "none" and not blueprint.due_date(written):
            out["unread"].append({"what": f"the due date of {str(title)[:MAX_TITLE]}"})

    seen = set()
    for slug, data in items.items():
        path, repo = data.get("recordPath"), str(data.get("repo", "")).lower()
        key = (repo, path)
        # The page named no repository, or no path: a progress update makes such an item before any refresh reads the page.
        # The record must then name this artifact.
        if not (path and repo):
            matches = [k for k in named.get(slug, []) if (not repo or k[0] == repo) and (not path or k[1] == path)]
            key = matches[0] if len(matches) == 1 else key
        saved_day = blueprint.due_date(data.get("due"))
        project = data.get("project") or (data.get("repo") or "").split("/")[-1]
        if key not in records:
            # It has a record that could not be read, or the hub could not use its page or record link.
            if path or data.get("reason") in ("unreadable-page", "unsafe-path"):
                out["unread"].append({"what": f"the record of {str(data['title'])[:MAX_TITLE]}"})
            link = (hub.safe_link(data.get("recordUrl"), "github.com") and data["recordUrl"]) or \
                (hub.safe_link(data.get("url"), "claude.ai") and data["url"])
            add(data["title"], project, data.get("status", "unknown"), saved_day, False, link,
                known_as(key if repo and path else None, slug if named.get(slug) in (None, [key]) else None), saved=True)
            continue
        if key in seen:
            continue
        seen.add(key)
        name, copy, text = records[key]
        fields = None
        try:
            fields = hub.newest(name, key[1], copy, data)  # progress sent to the hub that GitHub does not have yet
        except hub.GitHubError:
            pass
        saved = fields is not None
        check_date(text, data["title"])
        fields = fields or hub.read_document(text, data.get("kind", "brief"))
        # An item that names no path keeps the record's own heading, as it was listed before it was matched.
        add(data["title"] if path else heading(text) or data["title"], project, fields.get("status", "unknown"),
            blueprint.due_date(fields.get("due")),
            blocked_release(text) and not (saved and fields.get("status") == "done"), copy.get("recordUrl"),
            known_as(key, slug if named.get(slug) in (None, [key]) else None), saved=saved)

    for key, (repo, copy, text) in sorted(records.items()):  # records the hub does not know yet
        meta = meta_of(text)
        # No status is asked for: an older record states it in its body, and only a date or a blocked check lists one.
        if key in seen or meta.get("artifact") in hidden:
            continue
        fields = hub.read_document(text, "brief")
        check_date(text, heading(text) or key[1])
        artifact = str(meta.get("artifact", ""))
        add(heading(text) or key[1], repo.split("/")[1], fields["status"], fields.get("due"), blocked_release(text),
            copy.get("recordUrl"), known_as(key, artifact if named.get(artifact) == [key] else None))

    for group in ("overdue", "dueToday", "blocked", "upcoming"):
        out[group].sort(key=lambda entry: (entry.get("due", "9999"), entry["title"]))
    out["checked"] = sorted(repos.values())
    out["complete"] = not out["unread"]
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("run", type=Path)
    parser.add_argument("--today", required=True)
    parser.add_argument("--repo", action="append", default=[])
    args = parser.parse_args(argv)
    if not blueprint.due_date(args.today):
        parser.error("--today must be a real date as YYYY-MM-DD")
    json.dump(due(args.run, args.today, args.repo), sys.stdout, indent=1)
    print()


if __name__ == "__main__":
    main()
