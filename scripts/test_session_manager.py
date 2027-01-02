"""Session Manager: which records the rundown calls due.

No network and no `gh`: FakeGitHub answers in place of `hub.gh`, and its records are stand-ins."""
import base64
import hashlib
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from validate_marketplace import ROOT

_spec = importlib.util.spec_from_file_location("due", ROOT / "plugins/devrelay/skills/session-manager/scripts/due.py")
due = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(due)
hub = due.hub

REPO = "octo/app"
TODAY = "2026-12-31"
BLOCKED = "- [ ] After release: the app shows it.\n  Blocked: the app is not updated.\n"


def record(title, status="approved", day=None, checks="- [ ] It works.\n", artifact=""):
    front = f"status: {status}\ncreated: 2026-12-20\n"
    front += f"due: {day}\n" if day else ""
    front += f"artifact: {artifact}\n" if artifact else ""
    return f"---\n{front}---\n\n# Implementation brief: {title}\n\n**Acceptance criteria:**\n\n{checks}"


class FakeGitHub:
    """Records on the default branch, {path: text}, and files of open pull requests."""

    def __init__(self, records, pulls=(), broken=False):
        self.records, self.pulls, self.broken = records, list(pulls), broken

    def __call__(self, *args):
        if self.broken:
            raise hub.GitHubError("no access")
        query = next((a for a in args if a.startswith("query=")), "")
        if "pullRequests" in query:
            nodes = [{"number": i, "url": f"https://github.com/{REPO}/pull/{i}", "updatedAt": "2026-12-30T00:00:00Z",
                      "headRefName": f"b{i}", "headRefOid": f"head{i}", "headRepository": {"nameWithOwner": pull["from"]},
                      "files": {"pageInfo": {"hasNextPage": False}, "nodes": [{"path": p} for p in pull["files"]]}}
                     for i, pull in enumerate(self.pulls, 1)]
            page = {"data": {"repository": {"defaultBranchRef": {"name": "main", "target": {"oid": "main"}},
                                            "pullRequests": {"pageInfo": {"hasNextPage": False, "endCursor": None},
                                                             "nodes": nodes}}}}
            return [page] if "--paginate" in args else page
        found = {}
        for alias, folder in re.findall(r'(f\d+):object\(expression:"HEAD:([^"]+)"\)', query):
            names = [p.rsplit("/", 1)[1] for p in self.records if p.rsplit("/", 1)[0] == folder]
            found[alias] = {"entries": [{"name": n, "type": "blob"} for n in names]} if names else None
        for alias, where in re.findall(r'(a\d+):object\(expression:"([^"]+)"\)', query):
            commit, path = where.split(":", 1)
            text = self.text(commit, path)
            found[alias] = {"oid": self.sha(text)} if text is not None else None
        for alias, sha in re.findall(r'(b\d+):object\(oid:"([^"]+)"\)', query):
            text = next(t for t in self.everything() if self.sha(t) == sha)
            found[alias] = {"text": text, "isTruncated": False}
        if "git/blobs" in args[0]:
            sha = args[0].rsplit("/", 1)[1]
            text = next(t for t in self.everything() if self.sha(t) == sha)
            return {"content": base64.b64encode(text.encode()).decode()}
        return {"data": {"repository": found}}

    def everything(self):
        return [*self.records.values(), *(t for p in self.pulls for t in p["files"].values())]

    def text(self, commit, path):
        if commit == "main":
            return self.records.get(path)
        return self.pulls[int(commit[4:]) - 1]["files"].get(path)

    @staticmethod
    def sha(text):
        return hashlib.sha1(text.encode()).hexdigest()


class AloneTest(unittest.TestCase):
    def test_the_folder_on_its_own_says_what_it_needs(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "skills" / "session-manager"
            shutil.copytree(ROOT / "plugins/devrelay/skills/session-manager", copy)
            done = subprocess.run([sys.executable, str(copy / "scripts/due.py"), folder, "--today", TODAY],
                                  capture_output=True, text=True)
        self.assertEqual(done.returncode, 1)
        self.assertIn("needs the whole devrelay plugin", done.stderr)
        self.assertNotIn("Traceback", done.stderr)


class ModelQuestionTest(unittest.TestCase):
    def setUp(self):
        text = (ROOT / "plugins/devrelay/skills/session-manager/SKILL.md").read_text()
        self.text = text
        self.step = text.split("## 1. Ask which model\n")[1].split("\n## 2.")[0]

    def test_it_asks_first_and_keeping_the_current_model_is_the_easy_answer(self):
        self.assertIn('"You\'re on Sonnet. Keep it, or switch to Opus or Fable?"', self.step)
        self.assertIn("Any answer that does not name another model keeps this one.", self.step)
        self.assertLess(self.text.index("## 1. Ask which model"), self.text.index("## 2. Record yesterday"))

    def test_nobody_there_means_no_question(self):
        self.assertIn("Ask nothing about models when nobody is there to answer", self.step)
        self.assertIn("This run is unattended, so ask nothing.", self.text)

    def test_the_switch_is_this_session_only_and_never_a_default(self):
        self.assertIn('`set_session_model` with "self"', self.step)
        self.assertIn("`s` on the model", self.step)
        self.assertIn("Never change a default model, a settings file, the effort level or another session's model.", self.step)

    def test_an_unknown_id_is_retried_from_the_list_the_tool_gives(self):
        self.assertIn("that refusal is not a no, so call again once with the right id from the list", self.step)

    def test_a_host_without_the_tool_or_the_models_still_runs(self):
        self.assertIn("say in one line how to switch by hand, and carry on", self.step)
        self.assertIn("a host that offers none of Sonnet, Opus and Fable", self.step)


class SessionNameTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT / "plugins/devrelay/skills/session-manager/SKILL.md").read_text()
        self.step = self.text.split("## First, name the session\n")[1].split("\n## 1.")[0]

    def test_a_first_run_of_the_day_gets_the_date_and_the_time(self):
        self.assertIn("title it with the date and the time the session started, in the developer's time zone: "
                      "`Session · December 31, 2026 · 8:01 AM`. The time is always there", self.step)
        for gone in ("list_sessions", "include_archived", "More than one today", "Start of day ·"):
            self.assertNotIn(gone, self.text)

    def test_an_unattended_run_is_named_too(self):
        self.assertIn("scheduled and unattended runs are named too", self.step)

    def test_a_name_the_developer_gives_is_used_as_it_is(self):
        self.assertIn("`--name <text>`", self.step)
        self.assertIn("title it with exactly that text, with no date or time added", self.step)

    def test_a_second_run_in_the_same_session_keeps_its_name(self):
        self.assertIn("**Already named** with today's date and a time, and no name asked for: keep the name.", self.step)

    def test_a_host_that_cannot_rename_or_refuses_still_runs(self):
        self.assertIn("Never rename another session.", self.step)
        self.assertIn("Without such a tool, or if the rename is refused or fails, carry on and say nothing.", self.step)


class DevlogLinkTest(unittest.TestCase):
    def setUp(self):
        text = (ROOT / "plugins/devrelay/skills/session-manager/SKILL.md").read_text()
        self.step = text.split("## 5. Say it\n")[1].split("\n## ")[0]

    def test_the_devlog_line_links_where_the_day_was_saved(self):
        self.assertIn("end the devlog line with a link to it", self.step)
        self.assertIn("the Enterprise app when the day was saved there, otherwise the Devlog page", self.step)
        self.assertIn("without being asked", self.step)
        self.assertIn("never read it aloud", self.step)
        self.assertNotIn("claude.ai/", self.step)


class DailyLogWordingTest(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "plugins/devrelay/skills/session-manager"
        self.skill = (folder / "SKILL.md").read_text()
        self.rules = (folder / "references/daily-log.md").read_text()
        self.say = self.skill.split("## 5. Say it\n")[1].split("\n## ")[0]

    def test_with_the_log_off_nothing_changes_and_nothing_is_said(self):
        self.assertIn('Unless it says `"on": true`, leave the log out of everything below and do not mention it.', self.skill)
        self.assertIn('Unless it prints `"on": true`, the log is off: write nothing, say nothing about it', self.rules)
        for step in ("write today's file now", "the rundown gets no longer"):
            self.assertIn(f"**With the daily log on,** {step}", self.skill)

    def test_no_old_sentence_says_only_the_devlog_changes(self):
        for name in ("plugins/devrelay/skills/session-manager/SKILL.md", "docs/usage-guide.md", "README.md"):
            for found in re.findall(r"[^.\n]*(?:devlog is the only thing|nothing but the devlog)[^.\n]*", (ROOT / name).read_text()):
                self.assertIn("daily log", found, name)
        self.assertIn("Apart from the daily log's own branches and pull requests, nothing is posted or published.", self.skill)
        self.assertNotIn("Apart from the devlog link", self.skill)

    def test_the_rundown_stays_short_and_gives_one_link(self):
        self.assertIn("in place of the devlog's link, and it is the only link given unasked", self.say)
        self.assertIn("one line under Needs you, however many there are", self.say)
        self.assertIn("Running and Finished stop at three", self.say)

    def test_it_says_when_it_writes_and_uses_the_devlogs_own_list(self):
        self.assertIn("finish yesterday's file from the list this step collected", self.skill)
        self.assertIn("the same file, so the two cannot disagree", self.rules)
        self.assertIn("Without the devlog skill, collect yesterday's pull requests", self.rules)

    def test_every_merge_has_its_own_yes_and_unattended_runs_have_none(self):
        self.assertIn("Never merge a day without its own yes", self.rules)
        self.assertIn("An unattended run merges nothing and asks nothing.", self.rules)
        self.assertIn("With nobody to ask, push nothing and say why.", self.rules)
        self.assertIn("Nothing is merged", self.skill)

    def test_turning_on_takes_one_yes_and_never_edits_the_instruction_file(self):
        self.assertIn("Only when the developer asks.", self.rules)
        self.assertIn("Never edit that file unasked", self.rules)

    def test_the_example_entries_are_ones_the_script_takes(self):
        spec = importlib.util.spec_from_file_location("daily_log", ROOT / "plugins/devrelay/skills/session-manager/scripts/daily_log.py")
        log = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(log)
        notes = []
        for entry in json.loads(re.search(r"```json\n(.*?)```", self.rules, re.S)[1]):
            log.render(log.clean_entry(entry, None, notes))
        self.assertEqual(notes, [])


class ComingUpWordingTest(unittest.TestCase):
    def setUp(self):
        folder = ROOT / "plugins/devrelay/skills/session-manager"
        self.skill = (folder / "SKILL.md").read_text()
        self.say = self.skill.split("## 5. Say it\n")[1].split("\n## ")[0]
        self.rules = (folder / "references/daily-log.md").read_text()

    def test_the_rundown_says_one_line_and_the_rest_is_never_cut(self):
        self.assertIn("one line saying how many are coming up in the next two weeks, naming the nearest with its date", self.say)
        self.assertIn("With nothing coming up, say nothing about it.", self.say)
        self.assertIn("**Needs you and Due are never cut**", self.say)

    def test_the_log_takes_the_lines_from_the_due_check(self):
        self.assertIn("--due <due.json>", self.rules)
        self.assertIn("`--due`", self.skill)


class DueTest(unittest.TestCase):
    def run_due(self, records, items=None, github=None, corrections=None, settings=True):
        with tempfile.TemporaryDirectory() as folder:
            run = Path(folder)

            def save(name, docs):
                lines = [json.dumps({"id": key, "data": data, "version": 1}) for key, data in docs.items()]
                (run / f"{name}.jsonl").write_text("\n".join(lines), encoding="utf-8")

            save("items", items or {})
            save("corrections", corrections or {})
            if settings:
                save("settings", {"hub": {"repos": [REPO], "lastRefresh": "2026-12-29T08:00:00Z"}})
            with mock.patch.object(hub, "gh", github or FakeGitHub(records)), \
                    mock.patch.object(hub, "read_setup", return_value=([], None, [])):
                return due.due(run, TODAY)

    @staticmethod
    def item(path, title, **fields):
        return {"title": title, "kind": "brief", "status": "approved", "repo": REPO, "recordPath": path, **fields}

    @staticmethod
    def titles(out, group):
        return [entry["title"] for entry in out[group]]

    def test_each_kind_of_due_record_is_listed_and_no_other(self):
        records = {f"docs/devrelay/{name}.md": text for name, text in {
            "late": record("Late", day="2026-12-30"),
            "built-late": record("Built late", "built", "2026-12-30", "- [ ] After release: it shows.\n"),
            "today": record("Today", day=TODAY),
            "blocked-later": record("Blocked later", "built", "2027-01-09", BLOCKED),
            "blocked-undated": record("Blocked undated", "built", checks=BLOCKED),
            "waiting": record("Only waiting", "built", checks="- [ ] After release: it shows.\n"),
            "done": record("Done", "done", "2026-12-01", "- [x] It works.\n"),
            "next-week": record("Next week", day="2027-01-07"),
            "example": record("Example only", "built", checks="```\n" + BLOCKED + "```\n"),
        }.items()}
        out = self.run_due(records)
        self.assertEqual(self.titles(out, "overdue"), ["Built late", "Late"])
        self.assertEqual(self.titles(out, "dueToday"), ["Today"])
        self.assertEqual(sorted(self.titles(out, "blocked")), ["Blocked later", "Blocked undated"])
        self.assertTrue(out["complete"])
        self.assertEqual(out["checked"], [REPO])

    def test_github_wins_over_the_hubs_saved_copy_and_hidden_items_are_left_out(self):
        records = {"docs/devrelay/a.md": record("A", day=TODAY), "docs/devrelay/b.md": record("B", day=TODAY, artifact="s2")}
        out = self.run_due(records, items={"s1": self.item("docs/devrelay/a.md", "A in hub", status="done"),
                                           "s2": self.item("docs/devrelay/b.md", "B in hub")},
                           corrections={"s2": {"hidden": True}})
        self.assertEqual(self.titles(out, "dueToday"), ["A in hub"])

    def test_progress_the_hub_has_and_github_does_not_yet_is_kept(self):
        records = {"docs/devrelay/a.md": record("A", day=TODAY)}
        sent = self.item("docs/devrelay/a.md", "A", status="done", recordSha=FakeGitHub.sha(records["docs/devrelay/a.md"]),
                         unpushed={"sha": "newer", "at": "2026-12-31T00:00:00Z"})
        github = FakeGitHub(records)

        def answer(*args):
            if "/commits?" in args[0]:
                return [{"commit": {"committer": {"date": "2026-12-30T00:00:00Z"}}}]
            return github(*args)

        del sent["recordSha"]
        self.assertEqual(self.run_due(records, items={"s1": sent}, github=answer)["dueToday"], [])

    def test_a_status_written_in_the_body_still_counts(self):
        old = f"---\ndue: {TODAY}\n---\n\n# Implementation brief: Older\n\n**Status:** approved\n"
        out = self.run_due({"docs/devrelay/older.md": old, "docs/devrelay/notes.md": "# Notes\n"})
        self.assertEqual(self.titles(out, "dueToday"), ["Older"])
        self.assertEqual(out["blocked"], [])

    def test_done_in_newer_hub_progress_drops_the_blocked_check(self):
        text = record("A", "built", checks=BLOCKED)
        sent = {"title": "A", "kind": "brief", "status": "done", "repo": REPO, "recordPath": "docs/devrelay/a.md",
                "unpushed": {"sha": "newer", "at": "2026-12-31T00:00:00Z"}}
        github = FakeGitHub({"docs/devrelay/a.md": text})

        def answer(*args):
            if "/commits?" in args[0]:
                return [{"commit": {"committer": {"date": "2026-12-30T00:00:00Z"}}}]
            return github(*args)

        self.assertEqual(self.run_due({}, items={"s1": sent}, github=answer)["blocked"], [])

    def test_a_page_that_names_no_repository_finds_its_record_in_any_folder(self):
        item = {"title": "Elsewhere", "kind": "brief", "status": "draft", "recordPath": "specs/a.md"}
        out = self.run_due({"specs/a.md": record("A", day=TODAY, artifact="s1")}, items={"s1": item})
        self.assertEqual(self.titles(out, "dueToday"), ["Elsewhere"])
        self.assertTrue(out["complete"])

    def test_a_record_only_in_an_open_pull_request_counts_but_not_one_from_a_fork(self):
        pulls = [{"from": REPO, "files": {"docs/devrelay/new.md": record("New", day=TODAY)}},
                 {"from": "stranger/app", "files": {"docs/devrelay/fake.md": record("Fake", day=TODAY)}}]
        out = self.run_due({}, github=FakeGitHub({}, pulls))
        self.assertEqual(self.titles(out, "dueToday"), ["New"])

    def test_what_cannot_be_read_is_named_and_never_counts_as_nothing_due(self):
        item = {"s1": self.item("docs/devrelay/gone.md", "Gone", due="2026-12-30")}
        missing = self.run_due({}, items=item)
        self.assertEqual(missing["unread"], [{"what": "the record of Gone"}])
        self.assertEqual(self.titles(missing, "overdue"), ["Gone"])
        self.assertTrue(missing["overdue"][0]["fromHubCopy"])
        self.assertFalse(missing["complete"])
        broken = self.run_due({}, github=FakeGitHub({}, broken=True))
        self.assertEqual(broken["unread"], [{"what": f"the records in {REPO}", "repo": REPO}])
        self.assertFalse(broken["complete"])
        nothing = self.run_due({}, settings=False)
        self.assertIn({"what": "the plan hub"}, nothing["unread"])
        self.assertFalse(nothing["complete"])

    def test_a_page_or_record_link_the_hub_could_not_use_is_named(self):
        items = {f"s{n}": {"title": title, "kind": "brief", "status": "unknown", "reason": reason}
                 for n, (title, reason) in enumerate((("Blank", "unreadable-page"), ("Odd", "unsafe-path")))}
        out = self.run_due({}, items=items)
        self.assertEqual(out["unread"], [{"what": "the record of Blank"}, {"what": "the record of Odd"}])
        self.assertFalse(out["complete"])

    def test_a_date_that_is_not_a_date_is_named(self):
        out = self.run_due({"docs/devrelay/typo.md": record("Typo", day="2026-12-32")})
        self.assertEqual(out["unread"], [{"what": "the due date of Typo"}])
        self.assertFalse(out["complete"])

    def test_upcoming_is_the_next_14_days_in_date_order(self):
        records = {f"docs/devrelay/{name}.md": record(name, day=day) for name, day in (
            ("day-15", "2027-01-15"), ("day-14", "2027-01-14"), ("tomorrow", "2027-01-01"), ("today", TODAY))}
        records["docs/devrelay/undated.md"] = record("undated")
        records["docs/devrelay/done.md"] = record("done", "done", "2027-01-03", "- [x] It works.\n")
        out = self.run_due(records)
        self.assertEqual(self.titles(out, "upcoming"), ["tomorrow", "day-14"])
        self.assertEqual(out["upcoming"][0]["due"], "2027-01-01")
        self.assertEqual(out["upcoming"][0]["url"], "https://github.com/octo/app/blob/main/docs/devrelay/tomorrow.md")

    def test_a_record_is_in_one_group_only(self):
        records = {f"docs/devrelay/{name}.md": text for name, text in {
            "late": record("Late", day="2026-12-30"), "today": record("Today", day=TODAY),
            "blocked": record("Blocked", "built", "2027-01-02", BLOCKED), "soon": record("Soon", day="2027-01-02")}.items()}
        out = self.run_due(records)
        listed = [t for group in ("overdue", "dueToday", "blocked", "upcoming") for t in self.titles(out, group)]
        self.assertEqual(sorted(listed), ["Blocked", "Late", "Soon", "Today"])
        self.assertEqual(self.titles(out, "upcoming"), ["Soon"])

    def test_a_hub_item_with_no_record_path_is_the_record_that_names_it(self):
        records = {"docs/devrelay/a.md": record("Export", day="2027-01-05", artifact="s1")}
        item = {"title": "Implementation brief: Export", "kind": "brief", "status": "in-progress", "repo": REPO,
                "due": "2027-01-05", "url": "https://claude.ai/artifact/abc"}
        for fields in (item, {k: v for k, v in item.items() if k != "repo"}):
            with self.subTest(repo="repo" in fields):
                out = self.run_due(records, items={"s1": fields})
                self.assertEqual(self.titles(out, "upcoming"), ["Export"])  # one line, under the record's heading
                self.assertNotIn("fromHubCopy", out["upcoming"][0])
                self.assertEqual(out["upcoming"][0]["url"], "https://github.com/octo/app/blob/main/docs/devrelay/a.md")

    def test_two_records_with_similar_titles_both_stay(self):
        records = {"docs/devrelay/a.md": record("Export", day="2027-01-05", artifact="s1")}
        other = {"title": "Implementation brief: Export", "kind": "brief", "status": "approved", "repo": REPO,
                 "due": "2027-01-05", "url": "https://claude.ai/artifact/abc"}
        out = self.run_due(records, items={"s2": other})  # same title, project and date, but another page
        self.assertEqual(sorted(self.titles(out, "upcoming")), ["Export", "Implementation brief: Export"])
        saved = next(e for e in out["upcoming"] if e.get("fromHubCopy"))
        self.assertEqual(saved["url"], "https://claude.ai/artifact/abc")

    def test_when_two_records_name_one_page_nothing_is_merged(self):
        records = {f"docs/devrelay/{n}.md": record(n, day="2027-01-05", artifact="s1") for n in ("a", "b")}
        item = {"title": "Saved", "kind": "brief", "status": "approved", "repo": REPO, "due": "2027-01-05",
                "url": "https://claude.ai/artifact/abc"}
        out = self.run_due(records, items={"s1": item})
        self.assertEqual(sorted(self.titles(out, "upcoming")), ["Saved", "a", "b"])
        self.assertNotIn("page:s1", [i for e in out["upcoming"] if not e.get("fromHubCopy") for i in e["ids"]])

    def test_a_saved_copy_never_shares_a_page_mark_that_another_record_claims(self):
        records = {"docs/devrelay/a.md": record("A", day="2027-01-05", artifact="s1")}
        item = self.item("docs/devrelay/gone.md", "Gone", due="2027-01-06", url="https://claude.ai/artifact/abc")
        out = self.run_due(records, items={"s1": item})
        marks = [set(e["ids"]) for e in out["upcoming"]]
        self.assertEqual(len(marks), 2)
        self.assertFalse(marks[0] & marks[1])

    def test_an_unread_repository_is_named_so_its_lines_are_not_dropped(self):
        broken = self.run_due({}, github=FakeGitHub({}, broken=True))
        self.assertEqual(broken["unread"], [{"what": f"the records in {REPO}", "repo": REPO}])

    def test_today_must_be_a_date(self):
        with self.assertRaises(SystemExit), mock.patch("sys.stderr"):
            due.main([".", "--today", "today"])


if __name__ == "__main__":
    unittest.main()
