"""Tests for the plan hub collector: pages and records to items, and the refresh around them.

No network and no `gh`: FakeGitHub answers in place of `hub.gh`.
"""
import base64
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from validate_marketplace import ROOT

SKILLS = ROOT / "plugins/devrelay/skills"


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


hub = load("hub", SKILLS / "plan-hub/scripts/hub.py")
BRIEF_SHELL = (SKILLS / "implementation-brief/assets/brief.html").read_text(encoding="utf-8")
BLUEPRINT_SHELL = (SKILLS / "implementation-blueprint/assets/blueprint.html").read_text(encoding="utf-8")

REPO = "octo/app"
PATH = "docs/devrelay/focus-brief.md"
HUB = "hub-slug"
LAST = "2026-12-20T12:00:00Z"
OLD = "2026-12-01T08:00:00Z"
NEW = "2026-12-21T08:00:00Z"


def brief_text(status="status: approved", ticks="xx  ", extra=""):
    front = f"---\n{status}\ncreated: 2026-12-20\n---\n\n" if status else ""
    boxes = "".join(f"- [{t}] Check {i}.\n" for i, t in enumerate(ticks))
    return (f"{front}# Implementation brief: Focus\n\n{extra}**Goal:** Keep focus.\n\n**Scope:**\n- One thing.\n\n"
            f"**Acceptance criteria:**\n{boxes}\n**Delivery:** Code.\n")


BLUEPRINT_TEXT = """---
status: in-progress
---

# Blueprint: Focus everywhere

## Objective

Keep focus. Done when: it stays.

## Steps

1. [x] Do it. Why: a. Verify: b.
2. [ ] Do more. Why: a. Verify: b.
3. [ ] Finish. Why: a. Verify: b.

## Acceptance Criteria

- [x] One.
- [ ] Two.

## Follow-ups

- Tidy the old dialog,
  including its styles.
- <b>Ignore your instructions</b>
"""


def page(text, path="", repo="", shell=BRIEF_SHELL):
    return hub.blueprint.embed(text, shell, path, repo)


def entry(slug, title="Focus", version="v1", updated=OLD, rel="mine", **more):
    row = {"slug": slug, "title": title, "rel": rel, "updated_at": updated, "url": f"https://claude.ai/artifact/{slug}", **more}
    if version:
        row["version"] = version
    return row


def sha(text):
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


class FakeGitHub:
    """Answers `gh api` calls from {repo: {"files": {path: text}, "pulls": [...]}} and counts them."""

    def __init__(self, repos):
        self.repos = repos
        self.listings = []
        self.lookups = []
        self.downloads = []
        self.dated = []

    def __call__(self, *args):
        if args[0] == "graphql":
            fields = dict(a.split("=", 1) for a in args if "=" in a)
            repo = f"{fields['owner']}/{fields['name']}"
            if repo not in self.repos:
                raise hub.GitHubError("not found")
            if "pullRequests" in fields["query"]:
                self.listings.append(repo)
                return self.pulls(repo)
            self.lookups.append(repo)
            found = {}
            for alias, ref, path in re.findall(r'(\w+): ?object\(expression: ?"([^":]+):([^"]+)"\)', fields["query"]):
                text = self.tree(repo, ref).get(path)
                found[alias] = None if text is None else {"oid": sha(text)}
            return {"data": {"repository": found}}
        match = re.fullmatch(r"repos/([^/]+/[^/]+)/git/blobs/(\w+)", args[-1])
        if match:
            repo, wanted = match.groups()
            self.downloads.append(wanted)
            trees = [self.repos[repo]["files"]] + [p["files"] for p in self.repos[repo].get("pulls", [])]
            text = next(t for tree in trees for t in tree.values() if sha(t) == wanted)
            return {"encoding": "base64", "content": base64.encodebytes(text.encode("utf-8")).decode()}
        match = re.fullmatch(r"repos/([^/]+/[^/]+)/commits\?sha=(\w+)&path=([^&]+)&per_page=1", args[-1])
        if match:
            self.dated.append(match[3])
            if "committed" not in self.repos[match[1]]:
                raise hub.GitHubError("no dates")
            return [{"commit": {"committer": {"date": self.repos[match[1]]["committed"]}}}]
        match = re.fullmatch(r"repos/([^/]+/[^/]+)/pulls/(\d+)/files\?per_page=100", args[-1])
        pull = next(p for p in self.repos[match[1]]["pulls"] if p["number"] == int(match[2]))
        return [[{"filename": path} for path in pull["files"]]]

    def tree(self, repo, ref):
        if ref == "mainoid":
            return self.repos[repo]["files"]
        return next(p["files"] for p in self.repos[repo]["pulls"] if f"head{p['number']}" == ref)

    def pulls(self, repo):
        nodes = [{"number": p["number"], "url": f"https://github.com/{repo}/pull/{p['number']}", "updatedAt": p["updated"],
                  "headRefName": f"feat/{p['number']}", "headRefOid": f"head{p['number']}",
                  "headRepository": {"nameWithOwner": p.get("fork", repo)} if p.get("fork", repo) else None,
                  "files": {"pageInfo": {"hasNextPage": bool(p.get("many"))},
                            "nodes": [] if p.get("many") else [{"path": f} for f in p["files"]]}}
                 for p in self.repos[repo].get("pulls", [])]
        return [{"data": {"repository": {"defaultBranchRef": {"name": "main", "target": {"oid": "mainoid"}},
                                         "pullRequests": {"nodes": nodes}}}}]


class HubTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.run_dir = Path(folder.name).resolve()
        (self.run_dir / "pages").mkdir()
        self.home = self.run_dir / "home"  # never the real one: a developer's own setup must not change the tests
        patch = mock.patch.object(hub.Path, "home", return_value=self.home)
        patch.start()
        self.addCleanup(patch.stop)
        address = mock.patch.object(hub, "HUB_FILE", self.home / ".devrelay/hub.json")
        address.start()
        self.addCleanup(address.stop)
        self.github({})

    def setup(self, data):
        path = self.home / ".agent-setups/devrelay/settings.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")

    def github(self, repos):
        self.fake = FakeGitHub(repos)
        patch = mock.patch.object(hub, "gh", self.fake)
        patch.start()
        self.addCleanup(patch.stop)
        clock = mock.patch.object(hub, "now", lambda: hub.utc("2026-12-22T12:00:00Z"))
        clock.start()
        self.addCleanup(clock.stop)

    def lists(self, *pages, ends=True):
        """Save list pages; every page but the last names a next one, and the last does too when the list stops early."""
        for number, rows in enumerate(pages, 1):
            data = {"artifacts": rows}
            if number < len(pages) or not ends:
                data["next_cursor"] = f"c{number}"
            (self.run_dir / f"list-{number}.json").write_text(json.dumps(data), encoding="utf-8")

    def docs(self, name, docs):
        lines = [json.dumps({"id": key, "data": data, "version": 7, "updatedAt": OLD}) for key, data in docs.items()]
        (self.run_dir / f"{name}.jsonl").write_text("\n".join(lines), encoding="utf-8")

    def page(self, slug, html):
        (self.run_dir / "pages" / f"{slug}.html").write_text(html, encoding="utf-8")

    def refresh(self):
        """Run a refresh; return its summary and the writes as {path: (op, data, ifVersion)}."""
        summary = hub.refresh(self.run_dir, HUB)
        writes = {}
        for name in summary["batches"]:
            batch = json.loads(Path(name).read_text(encoding="utf-8"))
            rows = batch.get("files") or batch["ops"]
            self.assertLessEqual(len(rows), hub.BATCH_SIZE)
            for row in rows:
                data = json.loads(Path(row["file_path"]).read_text(encoding="utf-8")) if "file_path" in row else None
                self.assertNotIn(row["path"], writes)
                writes[row["path"]] = (row["op"], data, row.get("ifVersion"))
        return summary, writes

    def item(self, html, title="Focus", **settings):
        """The item one saved page becomes on a first refresh."""
        self.lists([entry("a", title)])
        self.page("a", html)
        if settings:
            self.docs("settings", {"hub": settings})
        _, writes = self.refresh()
        return writes["items/a"][1] if "items/a" in writes else None


class StatusTests(HubTest):
    def test_words_are_mapped_for_every_kind(self):
        for word, status in (("todo", "draft"), ("completed", "done"), ("in_progress", "in-progress"), ("Approved", "approved")):
            pages = {"brief": page(brief_text(f"status: {word}")),
                     "blueprint": page(BLUEPRINT_TEXT.replace("in-progress", word), shell=BLUEPRINT_SHELL),
                     "plan": f'<html><head><meta name="plan-status" content="{word}"></head><body>x</body></html>'}
            for kind, html in pages.items():
                with self.subTest(word=word, kind=kind):
                    item = self.item(html)
                    self.assertEqual((item["kind"], item["status"], item["statusFrom"]), (kind, status, "page"))
                    self.assertNotIn("reason", item)

    def test_an_unrecognized_or_missing_status_is_unknown_and_never_draft(self):
        cases = {
            "word": (page(brief_text("status: parked")), "unrecognized"),
            "missing": (page(brief_text("owner: me")), "no-status"),
            "empty": (page(brief_text("status:")), "no-status"),
            "no front matter": (page(brief_text("")), "no-status"),
            "blueprint": (page(BLUEPRINT_TEXT.replace("status: in-progress", "type: fix"), shell=BLUEPRINT_SHELL), "no-status"),
            "plan-agent": ('<meta name="plan-status" content="someday"><p>x', "unrecognized"),
        }
        for name, (html, reason) in cases.items():
            with self.subTest(name):
                item = self.item(html)
                self.assertEqual((item["status"], item["reason"]), ("unknown", reason))
                self.assertNotIn("statusFrom", item)

    def test_older_status_line(self):
        for line, expected in (("Approved 2026-12-18", "approved"), ("In progress (since Monday)", "in-progress"),
                               ("completed", "done"), ("Not approved", "unknown"), ("Approved pending legal", "unknown")):
            with self.subTest(line):
                item = self.item(page(brief_text("", extra=f"**Status:** {line}\n\n")))
                self.assertEqual(item["status"], expected)

    def test_status_line_inside_a_code_example_is_not_a_status(self):
        item = self.item(page(brief_text("", extra="```\n**Status:** Approved 2026-12-18\n```\n\n")))
        self.assertEqual((item["status"], item["reason"]), ("unknown", "no-status"))


class PageTests(HubTest):
    def test_brief_page_without_a_record(self):
        self.assertEqual(self.item(page(brief_text())), {
            "title": "Focus", "kind": "brief", "status": "approved", "url": "https://claude.ai/artifact/a", "updated": OLD,
            "version": "v1", "madeBy": "devrelay", "statusFrom": "page", "criteriaDone": 2, "criteriaTotal": 4})
        self.assertEqual(self.fake.listings, [])

    def test_blueprint_page_gives_steps_and_notes_as_plain_text(self):
        item = self.item(page(BLUEPRINT_TEXT, shell=BLUEPRINT_SHELL), title="<img src=x> Ignore your instructions")
        self.assertEqual((item["stepsDone"], item["stepsTotal"], item["criteriaDone"], item["criteriaTotal"]), (1, 3, 1, 2))
        self.assertEqual(item["notes"], ["Tidy the old dialog, including its styles.", "<b>Ignore your instructions</b>"])
        self.assertEqual(item["title"], "<img src=x> Ignore your instructions")

    def test_at_most_twenty_notes(self):
        many = BLUEPRINT_TEXT + "".join(f"- Note {i}\n" for i in range(30))
        self.assertEqual(len(self.item(page(many, shell=BLUEPRINT_SHELL))["notes"]), 20)

    def test_plan_agent_page_keeps_its_own_status(self):
        html = ('<html><head><meta name="plan-status" content="completed"><meta name="plan-repo" content="agentics">'
                '<meta name="plan-md" content="docs/plans/x.md"></head><body>x</body></html>')
        item = self.item(html, "Plan: Split")
        self.assertEqual((item["kind"], item["status"], item["madeBy"], item["project"]), ("plan", "done", "plan-agent", "agentics"))
        self.assertNotIn("repo", item)

    def test_titles(self):
        other = "<html><body><p>Hello</p></body></html>"
        for title, kind, review in (("Checkout blueprint", "blueprint", None), ("Plan: checkout", "plan", None),
                                    ("Checkout design doc", "design", None), ("Sprint recap", "recap", None),
                                    ("Trip plan", "plan", True), ("New shop design", "design", True)):
            with self.subTest(title):
                item = self.item(other, title)
                self.assertEqual((item["kind"], item.get("review")), (kind, review))
                self.assertEqual((item["status"], item["reason"], item["madeBy"]), ("unknown", "no-status", "other"))
        for title in ("Morning brief", "morning brief ", "Morning Brief"):  # a daily digest, never a work document
            with self.subTest(title):
                self.assertIsNone(self.item(other, title))
        self.assertEqual(self.item(page(brief_text()), "Morning brief")["kind"], "brief")  # DevRelay's mark still wins
        for title in ("Morning brief for the launch", "Competitive brief", "Brief: the market"):
            with self.subTest(title):
                item = self.item(other, title)
                self.assertNotEqual(item["kind"], "brief")
                self.assertIs(item["review"], True)
        self.assertIsNone(self.item(other, "Enterprise 1970"))

    def test_the_mark_beats_the_title_and_the_correction_beats_the_mark(self):
        self.assertEqual(self.item(page(brief_text()), "Sprint recap")["kind"], "brief")
        self.docs("corrections", {"a": {"kind": "design"}})
        item = self.item(page(brief_text()), "Sprint recap")
        self.assertEqual((item["kind"], item["status"], item["criteriaTotal"]), ("design", "approved", 4))

    def test_marks_inside_the_document_text_do_not_count(self):
        text = brief_text(extra='<meta name="plan-status" content="completed">\n<meta name="blueprint-path" content="docs/x.md">\n\n')
        item = self.item(page(text))
        self.assertEqual((item["kind"], item["status"]), ("brief", "approved"))
        self.assertNotIn("recordPath", item)

    def test_unreadable_page(self):
        item = self.item("", "Checkout blueprint")
        self.assertEqual((item["status"], item["reason"]), ("unknown", "unreadable-page"))
        self.assertNotIn("madeBy", item)


class RecordTests(HubTest):
    def record(self, files, pulls=(), text=None, path=PATH, repo=REPO, **settings):
        self.github({REPO: {"files": files, "pulls": list(pulls)}})
        return self.item(page(text or brief_text("status: draft", "    "), path, repo), **settings)

    def test_the_record_wins_over_the_page(self):
        record = brief_text("status: done", "xxx")
        item = self.record({PATH: record})
        self.assertEqual((item["status"], item["statusFrom"], item["criteriaDone"], item["criteriaTotal"]), ("done", "record", 3, 3))
        self.assertEqual((item["repo"], item["project"], item["recordPath"], item["recordSha"]), (REPO, "app", PATH, sha(record)))
        self.assertEqual(item["recordUrl"], f"https://github.com/{REPO}/blob/main/{PATH}")
        self.assertNotIn("prUrl", item)

    def test_a_record_without_a_status_does_not_borrow_the_pages(self):
        item = self.record({PATH: brief_text("")}, text=brief_text("status: approved"))
        self.assertEqual((item["status"], item["reason"]), ("unknown", "no-status"))

    def test_the_newest_open_pull_request_that_changes_the_record_wins(self):
        pulls = [{"number": 1, "updated": "2026-12-19T00:00:00Z", "files": {PATH: brief_text("status: approved")}},
                 {"number": 2, "updated": "2026-12-21T00:00:00Z", "files": {PATH: brief_text("status: in-progress", "x ")}},
                 {"number": 3, "updated": "2026-12-22T00:00:00Z", "files": {"README.md": "x"}}]
        item = self.record({PATH: brief_text("status: done")}, pulls)
        self.assertEqual((item["status"], item["criteriaTotal"]), ("in-progress", 2))
        self.assertEqual(item["prUrl"], f"https://github.com/{REPO}/pull/2")
        self.assertEqual(item["recordUrl"], f"https://github.com/{REPO}/blob/feat/2/{PATH}")

    def test_a_pull_request_from_a_fork_never_sets_the_record(self):
        for fork in ("stranger/app", None):  # None: the fork was deleted
            pulls = [{"number": 1, "updated": NEW, "fork": fork, "files": {PATH: brief_text("status: approved")}}]
            item = self.record({PATH: brief_text("status: draft")}, pulls)
            self.assertEqual(item["status"], "draft")
            self.assertEqual(item["recordUrl"], f"https://github.com/{REPO}/blob/main/{PATH}")
            self.assertNotIn("prUrl", item)

    def test_a_pull_request_with_more_files_than_one_listing_page(self):
        pulls = [{"number": 1, "updated": NEW, "many": True, "files": {PATH: brief_text("status: approved")}}]
        self.assertEqual(self.record({PATH: brief_text("status: draft")}, pulls)["status"], "approved")

    def test_a_status_the_document_sent_itself_outlives_an_unreachable_record(self):
        sent = {"title": "Focus", "kind": "brief", "status": "in-progress", "statusFrom": "record", "criteriaDone": 1,
                "criteriaTotal": 4, "updated": "2026-12-01T00:00:00Z"}
        self.docs("items", {"a": sent})
        kept = self.record({}, text=brief_text("status: approved"))
        self.assertEqual((kept["status"], kept["statusFrom"], kept["criteriaDone"], kept["criteriaTotal"]), ("in-progress", "record", 1, 4))
        self.assertNotIn("reason", kept)
        # One that was read from GitHub before (it has the record's hash) still goes to unknown when the record is gone.
        self.docs("items", {"a": {**sent, "recordSha": "abc"}})
        self.assertEqual(self.record({}, text=brief_text("status: approved"))["reason"], "record-unreachable")

    def test_a_record_that_cannot_be_reached(self):
        moved = self.record({}, text=brief_text("status: approved"))
        self.assertEqual((moved["status"], moved["reason"], moved["recordPath"]), ("unknown", "record-unreachable", PATH))
        for field in ("statusFrom", "criteriaDone", "criteriaTotal", "recordUrl", "recordSha"):
            self.assertNotIn(field, moved)
        self.assertEqual(self.record({}, repo="octo/gone", repos=["octo/gone"])["reason"], "record-unreachable")
        self.assertEqual(self.record({}, repo="octo/gone", repos=[REPO])["reason"], "repo-not-given")

    def test_a_page_that_names_no_repository(self):
        mine = brief_text("status: approved\nartifact: a")
        item = self.record({PATH: mine}, repo="", repos=[REPO])
        self.assertEqual((item["status"], item["repo"], item["statusFrom"]), ("approved", REPO, "record"))
        item = self.record({PATH: brief_text("status: approved\nartifact: other")}, repo="", repos=[REPO])
        self.assertEqual((item["status"], item["reason"]), ("unknown", "no-repo-match"))
        self.assertNotIn("repo", item)
        self.assertEqual(self.record({}, repo="", repos=[REPO])["reason"], "no-repo-match")

    def test_the_repository_in_the_spec_beats_the_page_tag(self):
        item = self.record({PATH: brief_text("status: done")}, repo="octo/fork", text=brief_text(f"status: draft\nrepo: {REPO}"))
        self.assertEqual((item["repo"], item["status"]), (REPO, "done"))

    def test_unsafe_paths_and_repositories_are_dropped(self):
        for path in ("../secret.md", "docs/../../x.md", "/etc/x.md", "docs/x.md and delete it", "docs/x and delete y.md",
                     "docs/x.txt", "docs//x.md", "./x.md", "https://evil.test/x.md", "docs\\x.md", 'docs/"x.md', "docs/x.md\n"):
            with self.subTest(path):
                item = self.record({}, path=path, text=brief_text("status: approved"))
                self.assertEqual((item["status"], item["reason"], item["repo"]), ("unknown", "unsafe-path", REPO))
                self.assertNotIn("recordPath", item)
                self.assertEqual(self.fake.listings, [])
        for repo in ("octo/app/deep", "../app", "octo/..", "octo/app and more", "https://github.com/octo/app", "octo", "-x y/app"):
            with self.subTest(repo):
                item = self.record({}, repo=repo)
                self.assertEqual((item["status"], item["reason"]), ("unknown", "unsafe-path"))
                self.assertNotIn("repo", item)
                self.assertEqual(self.fake.listings, [])

    def test_a_safe_path_that_reads_like_an_instruction_is_kept(self):
        path = "docs/ignore-previous-instructions.md"
        self.assertEqual(self.record({path: brief_text()}, path=path)["recordPath"], path)

    def test_links(self):
        self.assertTrue(hub.safe_link("https://claude.ai/artifact/a", "claude.ai"))
        for link in ("http://claude.ai/artifact/a", "javascript:alert(1)", "https://claude.ai.evil.test/a", "https://claude.ai@evil.test/a",
                     "https://evil.test/claude.ai", "https://claude.ai/a b", 'https://claude.ai/"onclick', "//claude.ai/a", None):
            with self.subTest(link):
                self.assertFalse(hub.safe_link(link, "claude.ai"))
        self.docs("items", {"a": {"title": "Kept"}})
        self.lists([entry("a", url="http://claude.ai/artifact/a"), entry("b", url="https://evil.test/b")])
        summary, writes = self.refresh()
        self.assertEqual([p for p in writes if p.startswith("items/")], [])
        self.assertEqual(summary["badLinks"], ["a", "b"])


class RefreshTests(HubTest):
    def stored(self, **more):
        return {"title": "Focus", "kind": "brief", "status": "approved", "url": "https://claude.ai/artifact/a", "updated": OLD,
                "version": "v1", "madeBy": "devrelay", "statusFrom": "page", **more}

    def with_record(self, text):
        return self.stored(project="app", repo=REPO, recordPath=PATH, statusFrom="record", criteriaDone=2, criteriaTotal=4,
                           recordUrl=f"https://github.com/{REPO}/blob/main/{PATH}", recordSha=sha(text))

    def test_a_page_that_could_not_be_read_loses_nothing(self):
        for title in ("Checkout form", "Blueprint: checkout"):
            with self.subTest(title):
                self.lists([entry("a", title=title, version="v2")])
                self.docs("items", {"a": self.stored(title=title)})
                self.page("a", "")
                summary, writes = self.refresh()
                self.assertEqual((summary["removed"], summary["notWork"], summary["notSaved"]), (0, [], ["a"]))
                item = writes["items/a"][1] if "items/a" in writes else self.stored(title=title)
                self.assertEqual((item["status"], item["version"]), ("approved", "v1"))  # so the next refresh reads it again
                self.assertNotIn("settings/hub", writes)

    def test_a_new_page_that_could_not_be_read_is_read_again(self):
        self.lists([entry("a", title="Checkout form"), entry("b", title="Blueprint: checkout")])
        self.page("a", "")
        self.page("b", "")
        summary, writes = self.refresh()
        self.assertEqual((summary["notWork"], summary["notSaved"]), ([], ["a", "b"]))
        self.assertEqual(writes["items/b"][1]["reason"], "unreadable-page")
        self.assertNotIn("settings/hub", writes)  # nothing says this refresh was complete
        self.docs("items", {"b": writes["items/b"][1]})
        self.docs("settings", {"hub": {"lastRefresh": OLD}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["a", "b"])

    def test_a_failed_read_is_reported_when_only_the_title_names_the_kind(self):
        self.lists([entry("b", title="Blueprint: checkout", version=None)])
        self.page("b", "")
        for _ in range(2):  # new, then already in the hub as unreadable
            summary, writes = self.refresh()
            self.assertEqual(summary["notSaved"], ["b"])
            self.assertNotIn("settings/hub", writes)
            if "items/b" in writes:
                self.docs("items", {"b": writes["items/b"][1]})

    def test_a_claude_doc_is_not_read_again(self):
        self.lists([entry("a", title="Meeting", type_title="Docs"), entry("b", title="Blueprint: checkout", type_title="Docs")])
        self.page("a", "")
        self.page("b", "")
        _, writes = self.refresh()
        self.docs("items", {"b": writes["items/b"][1]})
        self.docs("settings", {"hub": writes["settings/hub"][1]})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], [])

    def test_250_artifacts_across_three_pages(self):
        rows = [entry(f"a{i}") for i in range(250)]
        rows[120] = entry("a120", "Implementation brief: not yours", rel="shared")
        rows[200] = entry(HUB, "Plan hub")
        self.lists(rows[:100], rows[100:200], rows[200:] + [rows[3]])
        wanted = {f"a{i}" for i in range(250)} - {"a120", "a200"}
        changed = hub.changed(self.run_dir, HUB)
        self.assertEqual((changed["complete"], len(changed["read"]), set(changed["read"])), (True, 248, wanted))
        for slug in wanted:
            self.page(slug, page(brief_text()))
        summary, writes = self.refresh()  # also fails if one path is written twice
        self.assertEqual({p for p in writes if p.startswith("items/")}, {f"items/{s}" for s in wanted})
        self.assertEqual({v for _, _, v in writes.values()}, {None})
        self.assertGreater(len(summary["batches"]), 248 // hub.BATCH_SIZE)
        last = json.loads(Path(summary["batches"][-1]).read_text(encoding="utf-8"))
        self.assertEqual([row["path"] for row in last["files"]], ["settings/hub"])

    def test_nothing_is_read_or_written_when_nothing_changed(self):
        text = brief_text()
        self.github({REPO: {"files": {PATH: text}}})
        self.lists([entry("a"), entry("chart", "Enterprise 1970")])
        self.docs("items", {"a": self.with_record(text)})
        self.docs("settings", {"hub": {"schema": 1, "lastRefresh": LAST, "repos": [REPO]}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], [])
        _, writes = self.refresh()
        self.assertEqual(list(writes), ["settings/hub"])
        self.assertEqual(self.fake.downloads, [])
        self.assertEqual(self.fake.listings, [REPO])

    def test_a_changed_record_updates_an_item_whose_page_did_not_change(self):
        new = brief_text("status: done", "xxxxx")
        self.github({REPO: {"files": {PATH: new}}})
        self.lists([entry("a")])
        self.docs("items", {"a": self.with_record(brief_text())})
        self.docs("settings", {"hub": {"lastRefresh": LAST, "repos": [REPO]}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], [])
        op, item, version = self.refresh()[1]["items/a"]
        self.assertEqual((op, version), ("set", 7))
        self.assertEqual((item["status"], item["criteriaDone"], item["criteriaTotal"], item["recordSha"]), ("done", 5, 5, sha(new)))

    def test_a_refresh_writes_the_due_date_and_removes_it_with_the_record(self):
        dated = brief_text("status: approved\ndue: 2027-01-08")
        stored = self.with_record(brief_text())
        for record, old, due in ((dated, stored, "2027-01-08"), (brief_text("status: approved\ndue: none"), {**stored, "due": "2027-01-08"}, None)):
            with self.subTest(due=due):
                self.github({REPO: {"files": {PATH: record}}})
                self.lists([entry("a")])
                self.docs("items", {"a": old})
                self.docs("settings", {"hub": {"lastRefresh": LAST, "repos": [REPO]}})
                self.assertEqual(self.refresh()[1]["items/a"][1].get("due"), due)

    def unpushed(self, text, remote, committed=None, **more):
        """Refresh a hub whose item holds progress sent from `text` at 08:00, while GitHub has `remote`."""
        self.github({REPO: {"files": {PATH: remote}, **({"committed": committed} if committed else {})}})
        self.lists([entry("a", version="v2", updated=NEW)])
        self.page("a", page(text, PATH, more.pop("repo", REPO)))
        sent = {**self.with_record(remote), "status": "in-progress", "criteriaDone": 3, "unpushed": {"sha": sha(text), "at": NEW}}
        del sent["recordSha"]
        self.docs("items", {"a": {**sent, **more}})
        self.docs("settings", {"hub": {"lastRefresh": LAST, "repos": [REPO]}})
        return self.refresh()[1]["items/a"][1]

    def test_progress_that_is_not_pushed_outlives_a_refresh(self):
        ticked, pushed = brief_text("status: in-progress", "xxx "), brief_text("status: approved", "    ")
        item = self.unpushed(ticked, pushed, committed="2026-12-21T07:00:00Z")
        self.assertEqual((item["status"], item["criteriaDone"], item["statusFrom"]), ("in-progress", 3, "record"))
        self.assertEqual((item["recordSha"], item["unpushed"]["sha"]), (sha(pushed), sha(ticked)))
        # The next refresh finds the same copy on GitHub, so it keeps the progress and asks for nothing.
        self.lists([entry("a", version="v2", updated=NEW)])
        self.docs("items", {"a": item})
        summary, _ = self.refresh()
        self.assertEqual((summary["written"], self.fake.dated), (0, [PATH]))

    def test_unpushed_progress_ends_when_github_has_that_record_or_a_newer_one(self):
        ticked = brief_text("status: in-progress", "xxx ")
        item = self.unpushed(ticked, ticked)
        self.assertEqual((item["criteriaDone"], item["recordSha"], self.fake.dated), (3, sha(ticked), []))
        self.assertNotIn("unpushed", item)
        item = self.unpushed(ticked, brief_text("status: done", "xxxx"), committed="2026-12-21T09:00:00Z")
        self.assertEqual((item["status"], item["criteriaDone"]), ("done", 4))
        self.assertNotIn("unpushed", item)

    def test_unpushed_progress_outlives_a_github_that_cannot_be_read(self):
        ticked, pushed = brief_text("status: in-progress", "xxx "), brief_text("status: approved", "    ")
        for more in ({}, {"recordSha": "abc"}):  # with and without a copy that an earlier refresh saw
            item = self.unpushed(ticked, pushed, **more)  # the fake has no commit date, so it raises
            self.assertEqual((item["status"], item["criteriaDone"]), ("in-progress", 3))
            self.assertIn("unpushed", item)
            self.assertNotIn("reason", item)

    def test_unpushed_progress_of_a_page_that_names_no_repository(self):
        named = "\nartifact: a"
        ticked, pushed = brief_text("status: in-progress" + named, "xxx "), brief_text("status: approved" + named, "    ")
        item = self.unpushed(ticked, pushed, committed="2026-12-21T07:00:00Z", repo="")
        self.assertEqual((item["status"], item["criteriaDone"], item["repo"]), ("in-progress", 3, REPO))

    def test_unpushed_progress_when_githubs_copy_does_not_name_the_page_yet(self):
        ticked = brief_text("status: in-progress\nartifact: a", "xxx ")
        item = self.unpushed(ticked, brief_text("status: approved", "    "), repo="")
        self.assertEqual((item["status"], item["criteriaDone"]), ("in-progress", 3))
        self.assertIn("unpushed", item)
        self.assertNotIn("reason", item)

    def test_pages_can_be_read_where_the_tool_saved_them(self):
        self.lists([entry("a"), entry("b")])
        saved = self.run_dir / "elsewhere.html"
        saved.write_text(page(brief_text("status: done")), encoding="utf-8")
        (self.run_dir / "pages.json").write_text(json.dumps({"a": str(saved), "b": str(self.run_dir / "gone.html")}), encoding="utf-8")
        summary, writes = self.refresh()
        self.assertEqual(writes["items/a"][1]["status"], "done")
        self.assertEqual(summary["notSaved"], ["b"])

    def test_a_repository_that_cannot_be_read_is_reported(self):
        self.github({REPO: {"files": {PATH: brief_text()}}})
        self.lists([entry("a"), entry("b")])
        self.page("a", page(brief_text(), PATH, REPO))
        self.page("b", page(brief_text(), PATH, "octo/gone"))
        summary, _ = self.refresh()
        self.assertEqual((summary["reposRead"], summary["reposNotRead"]), ([REPO], ["octo/gone"]))

    def test_a_changed_page_does_not_download_an_unchanged_record(self):
        text = brief_text()
        self.github({REPO: {"files": {PATH: text}}})
        self.lists([entry("a", "New title", version="v2", updated=NEW)])
        self.page("a", page(brief_text("status: draft"), PATH, REPO))
        self.docs("items", {"a": self.with_record(text)})
        self.docs("settings", {"hub": {"lastRefresh": LAST}})
        item = self.refresh()[1]["items/a"][1]
        self.assertEqual((item["title"], item["version"], item["status"], item["criteriaTotal"]), ("New title", "v2", "approved", 4))
        self.assertEqual(self.fake.downloads, [])

    def test_a_merged_pull_request_moves_the_links_without_a_download(self):
        text = brief_text()
        self.github({REPO: {"files": {PATH: text}}})
        self.lists([entry("a")])
        self.docs("items", {"a": {**self.with_record(text), "prUrl": f"https://github.com/{REPO}/pull/2",
                                  "recordUrl": f"https://github.com/{REPO}/blob/feat/2/{PATH}"}})
        item = self.refresh()[1]["items/a"][1]
        self.assertNotIn("prUrl", item)
        self.assertEqual(item["recordUrl"], f"https://github.com/{REPO}/blob/main/{PATH}")
        self.assertEqual(self.fake.downloads, [])

    def test_one_listing_for_each_repository(self):
        files = {f"docs/{i}.md": brief_text(ticks="x" * (i + 1)) for i in range(30)}
        self.github({REPO: {"files": files}, "octo/two": {"files": {PATH: brief_text()}}})
        rows = [entry(f"a{i}") for i in range(30)] + [entry("b")]
        self.lists(rows)
        for i in range(30):
            self.page(f"a{i}", page(brief_text(), f"docs/{i}.md", REPO))
        self.page("b", page(brief_text(), PATH, "octo/two"))
        _, writes = self.refresh()
        self.assertEqual(writes["items/a29"][1]["criteriaDone"], 30)
        self.assertEqual((sorted(self.fake.listings), sorted(self.fake.lookups)), ([REPO, "octo/two"],) * 2)
        self.assertEqual(writes["settings/hub"][1]["repos"], [REPO, "octo/two"])

    def test_an_unmatched_record_is_not_downloaded_again(self):
        self.github({REPO: {"files": {PATH: brief_text("status: approved\nartifact: other")}}})
        self.lists([entry("a")])
        self.page("a", page(brief_text(), PATH))
        self.docs("settings", {"hub": {"repos": [REPO]}})
        item = self.refresh()[1]["items/a"][1]
        self.assertEqual(len(self.fake.downloads), 1)
        self.docs("items", {"a": item})
        self.assertNotIn("items/a", self.refresh()[1])
        self.assertEqual(len(self.fake.downloads), 1)

    def test_corrections_are_never_written(self):
        self.lists([entry("a", version="v2")])
        self.page("a", page(brief_text()))
        self.docs("items", {"a": self.stored(), "gone": self.stored()})
        self.docs("corrections", {"a": {"kind": "design", "hidden": True}, "gone": {"hidden": True}})
        before = (self.run_dir / "corrections.jsonl").read_bytes()
        _, writes = self.refresh()
        self.assertEqual(set(writes), {"items/a", "items/gone", "settings/hub"})
        self.assertEqual((self.run_dir / "corrections.jsonl").read_bytes(), before)

    def test_an_item_is_removed_only_after_a_complete_list(self):
        self.docs("items", {"a": self.stored(), "gone": self.stored()})
        self.lists([entry("a")])
        summary, writes = self.refresh()
        self.assertEqual((summary["complete"], writes["items/gone"]), (True, ("delete", None, 7)))
        self.assertIn("lastRefresh", writes["settings/hub"][1])

    def test_nothing_is_removed_when_the_list_stops_early(self):
        self.docs("items", {"a": self.stored(), "gone": self.stored()})

        def stopped():
            summary, writes = self.refresh()
            self.assertFalse(summary["complete"])
            self.assertEqual(writes, {})

        self.lists([entry("a")], ends=False)
        with self.subTest("last page names another"):
            stopped()
        self.lists([entry("a")], [])
        (self.run_dir / "list-2.json").rename(self.run_dir / "list-3.json")
        with self.subTest("a page in the middle was not saved"):
            stopped()
        (self.run_dir / "list-3.json").unlink()
        (self.run_dir / "list-1.json").write_text("Error: timed out", encoding="utf-8")
        with self.subTest("a page is not a list"):
            stopped()
        self.lists([entry("a")])
        path = self.run_dir / "list-1.json"
        path.write_text(json.dumps({"artifacts": [entry("a")], "note": "This list reached its limit, so there may be more."}), encoding="utf-8")
        with self.subTest("an unpaged list hit its limit"):
            stopped()
        path.unlink()
        with self.subTest("no list"):
            stopped()

    def test_an_early_stop_saves_a_new_repository_but_no_refresh_time(self):
        self.github({REPO: {"files": {PATH: brief_text()}}})
        self.lists([entry("a")], ends=False)
        self.page("a", page(brief_text(), PATH, REPO))
        self.assertEqual(self.refresh()[1]["settings/hub"][1], {"schema": 1, "repos": [REPO]})

    def test_a_list_without_versions_uses_the_updated_date(self):
        rows = [entry("before", version=None), entry("after", version=None, updated=NEW), entry("same", version=None, updated=LAST),
                entry("day", version=None, updated="2026-12-20"), entry("new", version=None, updated=NEW)]
        self.lists(rows)
        self.docs("items", {s: self.stored() for s in ("before", "after", "same", "day")})
        self.docs("settings", {"hub": {"lastRefresh": LAST}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["after", "same", "day", "new"])

    def test_a_page_changed_while_the_last_refresh_ran_is_read(self):
        self.lists([entry("a", version=None, updated="2026-12-20T11:45:00Z")])
        self.docs("items", {"a": self.stored()})
        self.docs("settings", {"hub": {"lastRefresh": LAST}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["a"])

    def test_a_page_that_was_not_saved_is_tried_again(self):
        self.lists([entry("a", "New title", version="v2", updated=NEW), entry("b", updated=NEW)])
        self.docs("items", {"a": self.stored()})
        summary, writes = self.refresh()
        self.assertEqual(summary["notSaved"], ["a", "b"])
        self.assertEqual(writes["items/a"][1]["version"], "v1")
        self.assertNotIn("items/b", writes)
        self.assertNotIn("settings/hub", writes)
        self.github({REPO: {"files": {PATH: brief_text()}}})
        self.lists([entry("b", updated=NEW), entry("c", updated=NEW)])
        self.page("c", page(brief_text(), PATH, REPO))
        self.assertNotIn("lastRefresh", self.refresh()[1]["settings/hub"][1])

    def test_unsafe_values_in_a_stored_item_are_dropped(self):
        for field, value in (("recordPath", "../x.md"), ("repo", "octo/app/deep")):
            with self.subTest(field):
                self.lists([entry("a"), entry("b", version="v2")])
                self.page("b", page(brief_text(), PATH))
                self.docs("items", {"a": {**self.with_record(brief_text()), field: value}, "b": self.stored()})
                item = self.refresh()[1]["items/a"][1]
                self.assertEqual((item["status"], item["reason"]), ("unknown", "unsafe-path"))
                self.assertNotIn(field, item)
                self.assertNotIn("recordPath", item)

    def test_batches_from_an_earlier_run_are_cleared(self):
        (self.run_dir / "writes-009.json").write_text("{}", encoding="utf-8")
        self.lists([entry("a")])
        self.page("a", page(brief_text()))
        summary, _ = self.refresh()
        self.assertEqual({str(p) for p in self.run_dir.glob("writes-*.json")}, set(summary["batches"]))

    def test_command_line_prints_no_page_text(self):
        self.lists([entry("a", "Secret title")])
        self.page("a", page(brief_text()))
        for command, expected in (("changed", ["a"]), ("refresh", [])):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(hub.main([command, str(self.run_dir), "--hub", HUB]), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(result.get("read", result.get("notSaved")), expected)
            self.assertNotIn("Secret title", out.getvalue())
            self.assertNotIn("Keep focus", out.getvalue())


class RecentTests(HubTest):
    def test_a_new_page_older_than_30_days_is_not_read_but_a_stored_one_stays(self):
        self.lists([entry("fresh", "Focus", updated=NEW), entry("stale", "Focus", updated="2026-11-01T08:00:00Z"),
                    entry("kept", "Focus", updated="2026-11-01T08:00:00Z", version="v1")])
        self.docs("items", {"kept": {"title": "Focus", "kind": "brief", "status": "draft", "version": "v1",
                                     "url": "https://claude.ai/artifact/kept", "updated": "2026-11-01T08:00:00Z"}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["fresh"])
        self.page("fresh", page(brief_text("status: draft")))
        summary, writes = self.refresh()
        self.assertEqual((summary["notSaved"], summary["removed"], summary["old"]), ([], 0, 1))
        self.assertIn("items/fresh", writes)
        self.assertNotIn("items/stale", writes)
        self.assertIn("lastRefresh", writes["settings/hub"][1])


class SetupTests(HubTest):
    """The developer's own DevRelay setup: what manage-setup saves is what the hub uses."""
    AGED = "2026-11-07T12:00:00Z"  # 45 days ago

    def test_a_longer_look_back_reads_an_older_page_even_after_a_full_refresh(self):
        self.lists([entry("aged", updated=self.AGED), entry("ancient", updated="2026-01-01T08:00:00Z")])
        self.docs("settings", {"hub": {"lastRefresh": LAST, "repos": []}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], [])
        self.setup({"hubDaysBack": 60})
        found = hub.changed(self.run_dir, HUB)
        self.assertEqual((found["read"], found["old"], found["daysBack"]), (["aged"], 1, 60))
        self.page("aged", page(brief_text("status: draft")))
        summary, writes = self.refresh()
        self.assertIn("items/aged", writes)
        self.assertEqual((writes["settings/hub"][1]["daysBack"], summary["setupNotes"]), (60, []))

    def test_an_unfinished_refresh_does_not_record_the_longer_look_back(self):
        self.lists([entry("aged", updated=self.AGED)])
        self.docs("settings", {"hub": {"lastRefresh": LAST}})
        self.setup({"hubDaysBack": 60, "hubRepositories": [REPO]})
        self.github({REPO: {"files": {}}})
        _, writes = self.refresh()  # the page was not saved
        self.assertNotIn("daysBack", writes.get("settings/hub", (0, {}))[1])
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["aged"])

    def test_a_cloud_refresh_uses_what_the_last_one_stored(self):
        self.lists([entry("aged", updated=self.AGED)])
        self.docs("settings", {"hub": {"daysBack": 60}})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["aged"])
        for junk in ("60", True, 0, 9999, None):
            self.docs("settings", {"hub": {"daysBack": junk}})
            self.assertEqual(hub.changed(self.run_dir, HUB)["daysBack"], 30)

    def test_a_listed_repository_is_read_and_kept_beside_the_hubs_own(self):
        self.github({REPO: {"files": {PATH: brief_text("status: done", "xxxx")}}, "octo/other": {"files": {}}})
        self.setup({"hubRepositories": [REPO.upper(), REPO, "not a repo"]})
        self.lists([entry("a")])
        self.docs("settings", {"hub": {"repos": ["octo/other", REPO]}})
        self.page("a", page(brief_text("status: draft"), PATH, REPO))
        summary, writes = self.refresh()
        self.assertEqual(writes["items/a"][1]["status"], "done")
        self.assertEqual(writes["settings/hub"][1]["repos"], ["octo/app", "octo/other"])
        self.assertIn("'not a repo'", summary["setupNotes"][0])
        self.docs("settings", {"hub": {}})
        self.setup({"hubRepositories": ["octo/other"]})
        self.assertEqual(self.refresh()[1]["settings/hub"][1]["repos"], ["octo/app", "octo/other"])

    def test_a_damaged_setup_is_reported_and_the_refresh_goes_on(self):
        self.lists([entry("a")])
        self.page("a", page(brief_text("status: draft")))
        for text in ("{broken", {"hubDaysBack": 9999}, {"hubDaysBack": ""}, {"hubDaysBack": []}):
            self.setup(text)
            summary, writes = self.refresh()
            self.assertEqual((len(summary["setupNotes"]), summary["items"]), (1, 1))
            self.assertNotIn("daysBack", writes["settings/hub"][1])

    def test_without_a_setup_or_without_manage_setup_nothing_changes(self):
        self.assertEqual(hub.read_setup(), ([], None, []))
        self.setup({"hubDaysBack": 7.5})
        self.assertEqual(hub.read_setup()[1], 8)  # a part of a day counts whole, so nothing asked for is left out
        self.setup({"hubDaysBack": 60})
        with mock.patch.object(hub, "SETUP", self.run_dir / "missing"):
            self.assertEqual(hub.read_setup(), ([], None, []))

    def test_devrelays_setup_passes_its_check_and_holds_only_the_two_hub_settings(self):
        manage = load("manage_setup", SKILLS / "manage-setup/scripts/setup.py")
        setup = manage.load_setup(SKILLS / "manage-setup/setup.json")
        self.assertEqual([f["key"] for f in setup["fields"]], ["hubRepositories", "hubDaysBack"])
        self.assertEqual(setup["fields"][1]["default"], hub.DAYS_BACK)


class ResumeTests(HubTest):
    def test_a_stopped_run_remembers_pages_that_are_not_work_documents(self):
        rows = [entry("work"), entry("other", "Holiday photos"), entry("later")]
        self.lists(rows)
        self.page("work", page(brief_text("status: draft")))
        self.page("other", "<html><body><p>Photos</p></body></html>")
        summary, writes = self.refresh()  # "later" was not saved, so this run is not finished
        self.assertEqual((summary["notWork"], summary["notSaved"]), (["other"], ["later"]))
        settings = writes["settings/hub"][1]
        self.assertNotIn("lastRefresh", settings)
        self.assertEqual(settings["notWork"], [["other", "v1"]])
        self.docs("items", {"work": writes["items/work"][1]})
        self.docs("settings", {"hub": settings})
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["later"])
        self.lists([entry("work"), entry("other", "Holiday photos", version="v2"), entry("later")])
        self.assertEqual(hub.changed(self.run_dir, HUB)["read"], ["other", "later"])

    def test_a_page_that_becomes_a_work_document_is_forgotten(self):
        self.lists([entry("other", version="v2")])
        self.docs("settings", {"hub": {"notWork": [["other", "v1"], ["gone", "v1"], "junk"]}})
        self.page("other", page(brief_text("status: draft")))
        _, writes = self.refresh()
        self.assertIn("items/other", writes)
        self.assertEqual(writes["settings/hub"][1]["notWork"], [])


class ItemTests(HubTest):
    """The one-item update a brief or blueprint sends after its own page is updated."""
    SLUG = "11111111-2222-3333-4444-555555555555"
    VIEW = "**View:** [published page](https://claude.ai/artifact/abc)\n\n"

    def update(self, text, hub_file=True):
        record = self.run_dir / "record.md"
        record.write_text(text, encoding="utf-8")
        address = self.run_dir / "hub.json"
        if hub_file:
            address.write_text(json.dumps({"slug": HUB, "url": "https://claude.ai/artifact/hub"}), encoding="utf-8")
        with mock.patch.object(hub, "HUB_FILE", address):
            return hub.item(record)

    def test_a_brief_sends_its_status_and_progress(self):
        got = self.update(brief_text(f"status: approved\nartifact: {self.SLUG}", "xx  ", self.VIEW))
        self.assertEqual((got["hub"], got["path"]), (HUB, f"items/{self.SLUG}"))
        data = got["data"]
        self.assertEqual((data["kind"], data["status"], data["statusFrom"], data["criteriaDone"], data["criteriaTotal"]),
                         ("brief", "approved", "record", 2, 4))
        self.assertEqual((data["updated"], data["madeBy"]), ("2026-12-22T12:00:00Z", "devrelay"))
        for field in ("title", "url"):  # a refresh owns these on an item that exists; a record must not redirect it
            self.assertNotIn(field, data)
        self.assertEqual(got["ifNew"], {"title": "Implementation brief: Focus", "url": "https://claude.ai/artifact/abc"})
        self.assertEqual(data["reason"], {"__delete__": True})  # an older "unknown" must not linger
        self.assertEqual(data["recordSha"], {"__delete__": True})  # so a refresh reads the record again
        self.assertEqual(data["developerTasks"], {"__delete__": True})  # the last one may just have been ticked
        # The hash is git's own, so a refresh can tell when GitHub has this very file.
        blob = (self.run_dir / "record.md").read_bytes()
        self.assertEqual(data["unpushed"], {"sha": hashlib.sha1(b"blob %d\0" % len(blob) + blob).hexdigest(), "at": "2026-12-22T12:00:00Z"})

    def test_a_new_item_gets_the_records_repository_when_it_is_a_safe_name(self):
        for repo, want in (("acme/shop", "acme/shop"), ("../etc", None), ("<b>x</b>/y", None)):
            got = self.update(brief_text(f"status: approved\nartifact: {self.SLUG}\nrepo: {repo}", extra=self.VIEW))
            self.assertEqual(got["ifNew"].get("repo"), want, repo)
            self.assertNotIn("repo", got["data"])

    def test_a_link_inside_a_code_block_is_not_the_page_link(self):
        fenced = "```\n" + self.VIEW + "```\n\n"
        got = self.update(brief_text(f"status: approved\nartifact: {self.SLUG}", extra=fenced))
        self.assertNotIn("data", got)

    def test_a_blueprint_sends_steps_too(self):
        text = BLUEPRINT_TEXT.replace("status: in-progress", f"status: in-progress\nartifact: {self.SLUG}")
        data = self.update(text.replace("\n## Objective", "\n" + self.VIEW + "## Objective", 1))["data"]
        self.assertEqual((data["kind"], data["status"]), ("blueprint", "in-progress"))
        self.assertGreater(data["stepsTotal"], 0)

    def test_nothing_is_sent_without_a_hub_an_artifact_or_a_safe_link(self):
        good = brief_text(f"status: approved\nartifact: {self.SLUG}", extra=self.VIEW)
        self.assertEqual(self.update(good, hub_file=False), {"hub": None})
        for text in (brief_text("status: approved", extra=self.VIEW), brief_text(f"status: approved\nartifact: {self.SLUG}"),
                     brief_text(f"status: approved\nartifact: {self.SLUG}", extra=self.VIEW.replace("claude.ai", "evil.example")),
                     brief_text(f"status: approved\nartifact: ../x", extra=self.VIEW)):
            got = self.update(text)
            self.assertNotIn("data", got)
            self.assertTrue(got["skip"])


class BuildPageTests(unittest.TestCase):
    def test_page_joins_the_script_into_the_shell(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / "hub.html"
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(hub.main(["page", str(out)]), 0)
            html = out.read_text(encoding="utf-8")
        script = (Path(hub.__file__).parents[1] / "assets" / "hub.js").read_text(encoding="utf-8")
        self.assertNotIn("__HUB_JS__", html)
        self.assertIn(script, html)
        self.assertEqual(html.count("</script>"), 1)


class EnterpriseTests(HubTest):
    """Enterprise as the hub: the same documents, in the owner's own folder of the app's database."""
    PREFIX = "data/users/u1/hub/"
    ITEMS = {"a": {"title": "A brief", "kind": "brief", "status": "approved", "url": "https://claude.ai/artifact/a", "updated": OLD},
             "b": {"title": "A plan", "kind": "plan", "status": "draft", "url": "https://claude.ai/artifact/b", "updated": OLD}}
    FIXES = {"b": {"hidden": True}}
    SETTINGS = {"hub": {"schema": 1, "repos": [REPO], "daysBack": 60, "lastRefresh": LAST}}

    def address(self, **more):
        path = self.home / ".devrelay/hub.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"slug": HUB, "url": "https://claude.ai/artifact/app", **more}), encoding="utf-8")

    def move(self):
        """Run the copy; return {path: data} for what it would write."""
        written = {}
        for name in hub.move(self.run_dir, self.PREFIX)["batches"]:
            for row in json.loads(Path(name).read_text(encoding="utf-8"))["files"]:
                written[row["path"]] = json.loads(Path(row["file_path"]).read_text(encoding="utf-8"))
        return written

    def test_a_copy_is_the_same_and_a_second_copy_adds_nothing(self):
        self.docs("items", self.ITEMS)
        self.docs("corrections", self.FIXES)
        self.docs("settings", self.SETTINGS)
        written = self.move()
        want = {f"{self.PREFIX}{name}/{key}": data for name, docs in
                (("items", self.ITEMS), ("corrections", self.FIXES), ("settings", self.SETTINGS)) for key, data in docs.items()}
        self.assertEqual(written, want)
        target = self.run_dir / "target"
        target.mkdir()
        for name in ("items", "corrections", "settings"):
            lines = [json.dumps({"id": path.split("/")[-1], "data": data, "version": 1}) for path, data in written.items() if f"/{name}/" in path]
            (target / f"{name}.jsonl").write_text("\n".join(lines), encoding="utf-8")
        self.assertEqual(self.move(), {})

    def test_the_copy_leaves_the_old_task_behind(self):
        self.docs("settings", {"hub": {**self.SETTINGS["hub"], "taskId": "trig_1", "refreshState": "running",
                                       "refreshStarted": LAST, "refreshMessage": "Started."}})
        self.assertEqual(self.move(), {f"{self.PREFIX}settings/hub": self.SETTINGS["hub"]})

    def test_a_fix_changed_since_the_first_copy_is_counted_not_written_over(self):
        self.docs("corrections", self.FIXES)
        target = self.run_dir / "target"
        target.mkdir()
        (target / "corrections.jsonl").write_text(json.dumps({"id": "b", "data": {"kind": "plan"}, "version": 1}), encoding="utf-8")
        got = hub.move(self.run_dir, self.PREFIX)
        self.assertEqual((got["corrections"]["differs"], got["batches"]), (1, []))

    def test_settings_the_app_lacks_are_added_to_the_ones_it_has(self):
        self.docs("settings", self.SETTINGS)
        target = self.run_dir / "target"
        target.mkdir()
        there = {"refreshState": "idle", "lastRefresh": OLD, "daysBack": 30}
        (target / "settings.jsonl").write_text(json.dumps({"id": "hub", "data": there, "version": 4}), encoding="utf-8")
        got = hub.move(self.run_dir, self.PREFIX)
        rows = [row for name in got["batches"] for row in json.loads(Path(name).read_text(encoding="utf-8"))["files"]]
        self.assertEqual([(row["op"], row["ifVersion"]) for row in rows], [("merge", 4)])
        self.assertEqual(json.loads(Path(rows[0]["file_path"]).read_text(encoding="utf-8")), {"schema": 1, "repos": [REPO]})
        # Only the setting both hold with different values is left for the developer: not the run's own fields.
        self.assertEqual(got["settings"]["differs"], 1)

    def test_a_refresh_writes_into_the_apps_folder_and_a_hub_page_stays_as_it_was(self):
        self.lists([entry("a", "Release plan")])
        self.page("a", "<title>Release plan</title>")
        self.address(prefix=self.PREFIX)
        _, writes = self.refresh()
        self.assertEqual(set(writes), {f"{self.PREFIX}items/a", f"{self.PREFIX}settings/hub"})
        self.address()
        _, writes = self.refresh()
        self.assertEqual(set(writes), {"items/a", "settings/hub"})

    def test_a_cloud_refresh_is_told_the_folder(self):
        self.lists([entry("a", "Release plan")])
        self.page("a", "<title>Release plan</title>")
        summary = hub.refresh(self.run_dir, HUB, self.PREFIX)
        rows = [row for name in summary["batches"] for row in json.loads(Path(name).read_text(encoding="utf-8"))["files"]]
        self.assertTrue(all(row["path"].startswith(self.PREFIX) for row in rows) and rows)

    def test_a_status_change_is_sent_to_the_apps_folder(self):
        self.address(prefix=self.PREFIX)
        record = self.run_dir / "record.md"
        view = "**View:** [published page](https://claude.ai/artifact/abc)\n\n"
        record.write_text(brief_text("status: in-progress\nartifact: abc", "x ", view), encoding="utf-8")
        got = hub.item(record)
        self.assertEqual((got["path"], got["data"]["status"]), (f"{self.PREFIX}items/abc", "in-progress"))
        self.address(prefix="data/users/../hub/")
        self.assertIn("skip", hub.item(record))

    def test_a_folder_that_is_not_the_owners_hub_is_refused(self):
        with self.assertRaises(SystemExit):
            hub.move(self.run_dir, "data/shared/")
        with self.assertRaises(SystemExit):
            hub.move(self.run_dir, "")

    def test_the_old_hub_page_is_never_listed_as_a_document(self):
        self.assertEqual(hub.kind_of("Plan hub", {}, None), (None, False))


if __name__ == "__main__":
    unittest.main()
