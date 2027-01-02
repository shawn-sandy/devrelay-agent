"""The daily log script, run unchanged against a local stand-in for GitHub (see stand_in_github.py)."""
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from stand_in_github import StandInGitHub
from validate_marketplace import ROOT

SCRIPT = ROOT / "plugins/devrelay/skills/session-manager/scripts/daily_log.py"
_spec = importlib.util.spec_from_file_location("daily_log", SCRIPT)
log = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(log)

DAY, NEXT = "2027-01-01", "2027-01-02"
SHOP = "https://github.com/acme/shop"
# Made here, in pieces, so that no scanner takes this file for a leak.
KEYS = ["gh" + "p_" + "a1B2" * 9, "sk-" + "ant-" + "x9Y8" * 8, "AK" + "IA" + "ABCD1234EFGH5678", "np" + "m_" + "q7W6" * 9,
        "sk" + "_live_" + "z5X4" * 6, "xo" + "xb-" + "123456789012-abcdef", "eyJ" + "hbGciOiJI" * 2 + ".eyJ" + "zdWIiOiIx" * 2 + ".c2ln" + "bmF0dXJl",
        "-----BEGIN " + "PRIVATE KEY-----\nMIIEvQ" + "IBADANBg\n-----END " + "PRIVATE KEY-----"]


def finished(number, title="Fix it", **more):
    return {"section": "Finished", "title": title, "url": f"{SHOP}/pull/{number}", "detail": "merged", **more}


def visible(text):
    return re.sub(r" <!-- log .*? -->", "", text)


class RoomCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        self.hub = StandInGitHub(self.root)
        patch = mock.patch.dict(os.environ, self.hub.env)
        patch.start()
        self.addCleanup(patch.stop)
        sleep = mock.patch.object(log.time, "sleep")
        sleep.start()
        self.addCleanup(sleep.stop)
        self.room = self.hub.clone(self.root / "room")

    def call(self, *args, room=None):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            log.main([args[0], "--repo", str(room or self.room), *args[1:]])
        return json.loads(out.getvalue())

    def turn_on(self):
        self.assertTrue(self.call("on")["on"])

    def write(self, entries=(), *args, today=DAY, room=None, name="entries"):
        path = self.root / f"{name}.json"
        path.write_text(json.dumps(list(entries)), encoding="utf-8")
        return self.call("write", "--today", today, "--entries", str(path), *args, room=room)

    def page(self, day=DAY, branch=None):
        return self.hub.file(f"log/{day}.md", branch or f"daily/{day}")

    def part(self, section, day=DAY, branch=None):
        text = visible(self.page(day, branch))
        return [line for line in text.split(f"## {section}\n")[1].split("\n## ")[0].splitlines() if line.strip()]

    def checkout(self):
        """Everything the script must leave alone in the control room's folder."""
        git = lambda *args: self.hub.git("-C", str(self.room), *args)  # noqa: E731
        files = {p.relative_to(self.room).as_posix(): p.read_bytes() for p in self.room.rglob("*")
                 if p.is_file() and ".git" not in p.relative_to(self.room).parts}
        index = (self.room / ".git/index").read_bytes()
        return git("symbolic-ref", "HEAD"), git("status", "--porcelain"), git("show-ref"), files, index


class SwitchTest(RoomCase):
    def test_off_until_turned_on_and_off_writes_nothing_anywhere(self):
        before = self.checkout()
        self.assertEqual(self.call("status", "--today", DAY), {"on": False, "why": None})
        out = self.write([finished(1)], "--morning")
        self.assertFalse(out["on"])
        self.assertEqual(out["written"], [])
        self.assertEqual(self.hub.branches(), ["main"])
        self.assertEqual(self.checkout(), before)
        self.assertFalse((self.room / ".git/devrelay-daily-log").exists())

    def test_turning_on_commits_one_file_to_main_and_not_to_the_checkout(self):
        before = self.checkout()
        self.turn_on()
        names = self.hub.git("-C", str(self.hub.bare), "diff", "--name-only", "main~1", "main").split()
        self.assertEqual(names, ["log/README.md"])
        after = self.checkout()
        self.assertEqual(after, before)
        self.assertIn("already on", self.call("on")["why"])

    def test_the_switch_is_read_from_the_fetched_main_branch(self):
        other = self.hub.clone(self.root / "other")
        self.call("on", room=other)
        self.assertTrue(self.call("status", "--today", DAY)["on"])  # this checkout has never pulled
        self.hub.edit("log/README.md", lambda text: text.replace(log.SWITCH_MARK, ""))
        self.assertFalse(self.call("status", "--today", DAY)["on"])
        self.assertEqual(self.write([finished(1)])["written"], [])

    def test_a_readme_that_is_not_the_logs_is_neither_the_switch_nor_replaced(self):
        (self.room / "log").mkdir()
        (self.room / "log/README.md").write_text("My own notes\n")
        self.hub.git("-C", str(self.room), "add", ".")
        self.hub.git("-C", str(self.room), "commit", "-qm", "mine")
        self.hub.git("-C", str(self.room), "push", "-q")
        self.assertFalse(self.call("status", "--today", DAY)["on"])
        self.assertIn("not this log's", self.call("on")["why"])
        self.assertEqual(self.hub.file("log/README.md"), "My own notes\n")

    def test_a_folder_without_its_own_repository_is_off(self):
        plain = self.root / "plain"
        plain.mkdir()
        self.assertFalse(self.call("status", "--today", DAY, room=plain)["on"])
        inner = self.room / "inner"
        inner.mkdir()
        self.assertIn("inside another repository", self.call("status", "--today", DAY, room=inner)["why"])


class CheckoutTest(RoomCase):
    def test_writing_leaves_the_checkout_alone_and_it_still_fast_forwards(self):
        self.turn_on()
        self.hub.git("-C", str(self.room), "pull", "-q", "--ff-only")
        (self.room / "draft.txt").write_text("not committed")
        before = self.checkout()
        self.write([finished(1)], "--morning")
        self.write([finished(2)])
        self.assertEqual(self.checkout(), before)
        self.assertFalse((self.room / ".git/FETCH_HEAD").read_text().count("daily/"))
        self.hub.close(f"daily/{DAY}")
        self.hub.git("-C", str(self.room), "pull", "-q", "--ff-only")
        self.assertIn("pull/2", (self.room / f"log/{DAY}.md").read_text())

    def test_it_works_while_the_checkout_is_on_another_branch_with_staged_work(self):
        self.turn_on()
        self.hub.git("-C", str(self.room), "switch", "-qc", "mine")
        (self.room / "CLAUDE.md").write_text("# Control room\nstaged\n")
        self.hub.git("-C", str(self.room), "add", ".")
        before = self.checkout()
        self.write([finished(1)])
        self.assertEqual(self.checkout(), before)
        self.assertNotIn("staged", self.hub.file("CLAUDE.md", f"daily/{DAY}"))


class WritersTest(RoomCase):
    def setUp(self):
        super().setUp()
        self.turn_on()
        self.other = self.hub.clone(self.root / "other")

    def racing(self, action, times=1):
        """Run `action` between this writer's read and its push, like a second computer would."""
        real, left = log.Room.push, [times]

        def push(room, *args):
            if room.folder == self.room and left[0]:
                left[0] -= 1
                action(left[0])
            return real(room, *args)

        return mock.patch.object(log.Room, "push", push)

    def test_two_writers_from_the_same_commit_both_end_up_once_each(self):
        for first in (True, False):  # the day's branch is new, then it exists
            mine, theirs = (1, 2) if first else (3, 4)
            both = finished(9, "Both saw this")
            with self.racing(lambda _: self.write([finished(theirs), both], room=self.other, name="other")):
                out = self.write([finished(mine), both])
            self.assertIsNone(out["why"])
            text = self.page()
            for number in (mine, theirs, 9):
                self.assertEqual(text.count(f"/pull/{number})"), 1, text)
        self.assertEqual(len(self.hub.state()["pulls"]), 1)
        self.assertEqual(self.call("status", "--today", DAY)["kept"], 0)

    def test_many_real_processes_at_once_lose_and_repeat_nothing(self):
        rooms = [self.room, self.other, self.hub.clone(self.root / "third")]
        jobs = []
        for n, room in enumerate(rooms, 1):
            path = self.root / f"job{n}.json"
            path.write_text(json.dumps([finished(n), finished(50, "Shared")]))
            jobs.append(subprocess.Popen([sys.executable, str(SCRIPT), "write", "--repo", str(room), "--today", DAY,
                                          "--entries", str(path)], stdout=subprocess.PIPE, stderr=subprocess.PIPE))
        for job in jobs:
            _, errors = job.communicate(timeout=120)
            self.assertEqual(errors, b"")
        for room in rooms:  # whatever was kept after three retries goes in with that computer's next run
            self.assertEqual(self.write(room=room)["kept"], 0)
        text = self.page()
        for n in (1, 2, 3, 50):
            self.assertEqual(text.count(f"/pull/{n})"), 1, text)

    def test_a_push_that_keeps_losing_is_kept_reported_and_added_next_time(self):
        pushes = []

        def beat(left):
            pushes.append(left)
            self.write([finished(100 + left)], room=self.other, name="other")

        with self.racing(beat, times=99):
            out = self.write([finished(1)])
        self.assertEqual(len(pushes), 4)  # one try and three retries
        self.assertEqual((out["written"], out["kept"]), ([], 1))
        self.assertIn("3 more tries", out["why"])
        self.assertNotIn("/pull/1)", self.page())
        self.assertEqual(self.checkout()[1], "")
        self.assertEqual(self.write([finished(2)])["kept"], 0)
        self.assertEqual(self.page().count("/pull/1)"), 1)

    def test_a_kept_update_still_moves_the_line_it_is_newer_than(self):
        session = {"name": "Tax", "link": "claude://x/local_1"}
        self.write([{"section": "Running", "title": "Tax", "session": session}])
        self.hub.visibility("public")
        self.assertEqual(self.write([{"section": "Needs you", "title": "Tax", "session": session}])["kept"], 1)
        self.assertEqual(self.call("write", "--today", DAY, "--allow", "public")["kept"], 0)
        self.assertEqual((len(self.part("Running")), len(self.part("Needs you"))), (0, 1))

    def offline(self, entries):
        with mock.patch.dict(os.environ, {"GIT_SSH_COMMAND": "false"}):
            self.assertEqual(self.write(entries)["kept"], len(entries))

    def test_a_kept_pull_request_is_not_lost_to_another_from_its_session(self):
        session = {"name": "Tax", "link": "claude://x/local_1"}
        self.write([finished(1)])
        self.offline([finished(45, session=session)])
        self.write([finished(46, session=session)], room=self.other)
        self.write()
        self.assertEqual(len(self.part("Finished")), 3)

    def test_the_same_news_again_counts_from_the_later_time(self):
        running = {"section": "Running", "title": "Tax", "session": {"name": "Tax", "link": "claude://x/local_1"}}
        self.write([running])
        self.offline([{**running, "section": "Needs you"}])
        self.write([running], room=self.other)
        self.write()
        self.assertEqual((len(self.part("Running")), len(self.part("Needs you"))), (1, 0))

    def test_yesterday_merged_during_its_last_update_sends_the_update_to_today(self):
        session = {"name": "Tax", "link": "claude://x/local_1"}
        self.write([{"section": "Running", "title": "Tax", "session": session}])
        with self.racing(lambda _: self.hub.close(f"daily/{DAY}")):
            out = self.write([{"section": "Finished", "title": "Tax", "session": session}], "--day", DAY, today=NEXT)
        self.assertEqual((out["why"], out["kept"]), (None, 0))
        self.assertIn("(from 1 January)", self.part("Finished", NEXT)[0])

    def test_status_stays_on_when_a_day_cannot_be_fetched(self):
        self.write([finished(1)])
        real = log.Room.fetch
        with mock.patch.object(log.Room, "fetch", lambda room, *b: b == ("main",) and real(room, *b)):
            out = self.call("status", "--today", NEXT)
        self.assertTrue(out["on"])
        self.assertIn("could not be listed", out["notes"][0])

    def test_a_push_github_refuses_says_githubs_own_reason(self):
        hook = self.hub.bare / "hooks/pre-receive"
        hook.write_text("#!/bin/sh\nexit 1\n")
        hook.chmod(0o755)
        out = self.write([finished(1)])
        self.assertIn("pre-receive hook declined", out["why"])
        self.assertEqual(out["kept"], 1)

    def test_entries_written_with_no_connection_are_kept_and_never_undo_newer_news(self):
        running = {"section": "Running", "title": "Fix tax", "session": {"name": "Tax", "link": "claude://x/local_1"}}
        self.write()  # the log has been seen on
        with mock.patch.dict(os.environ, {"GIT_SSH_COMMAND": "false"}):
            out = self.write([running])
        self.assertEqual((out["on"], out["kept"]), (True, 1))
        self.assertIn("could not be reached", out["why"])
        self.write([finished(1, session=running["session"])], room=self.other)
        self.write()
        self.assertEqual(self.part("Running"), [])
        self.assertEqual(len(self.part("Finished")), 1)

    def test_a_merge_during_the_push_loses_nothing(self):
        for how, day in (("merge", "2027-01-01"), ("squash", "2027-01-02")):
            self.write([finished(1)], today=day)
            with self.racing(lambda _: self.hub.close(f"daily/{day}", how)):
                out = self.write([finished(2)], today=day)
            self.assertIsNone(out["why"])
            text = self.page(day)
            self.assertEqual((text.count("/pull/1)"), text.count("/pull/2)")), (1, 1))
            self.assertEqual([p["state"] for p in self.hub.state()["pulls"] if p["ref"] == f"daily/{day}"], ["closed", "open"])


class TypedLinesTest(RoomCase):
    def setUp(self):
        super().setUp()
        self.turn_on()

    def edit(self, old, new, day=DAY):
        self.hub.edit(f"log/{day}.md", lambda text: text.replace(old, new), f"daily/{day}")

    def test_typed_and_reworded_lines_survive_and_are_not_listed_again(self):
        self.write([finished(1), {"section": "Running", "title": "Old words", "url": f"{SHOP}/issues/5"}])
        self.edit("## Notes\n", f"Some prose.\n\n## Notes\n\n- I typed this, [by hand]({SHOP}/issues/8)\n* and this\n")
        self.edit("Old words", "My own words")
        self.edit("## Finished\n", f"## Finished\n- typed: {SHOP}/pull/7\n")
        self.write([finished(1, detail="merged today"), finished(7), {"section": "Running", "title": "Old words", "url": f"{SHOP}/issues/5"},
                    {"section": "Notes", "title": "From a session"}])
        text = visible(self.page())
        for kept in ("Some prose.\n", "- I typed this, [by hand]", "\n* and this\n", f"- typed: {SHOP}/pull/7\n", "[My own words]"):
            self.assertIn(kept, text)
        self.assertNotIn("Old words", text)
        self.assertEqual(text.count("/pull/7"), 1)
        self.assertIn("merged today", text)  # a line that is still the script's is updated in place

    def test_a_reworded_line_stays_and_its_finish_is_still_recorded(self):
        session = {"name": "Tax", "link": "claude://x/local_1"}
        self.write([{"section": "Running", "title": "Tax", "session": session}])
        self.edit("- Tax:", "- Tax (Kim is helping):")
        for _ in range(2):
            self.write([finished(3, session=session)])
        self.assertIn("Kim is helping", self.part("Running")[0])
        self.assertEqual(len(self.part("Finished")), 1)

    def test_a_note_typed_under_a_line_keeps_that_line_in_place(self):
        self.write([{"section": "Running", "title": "Tax", "url": f"{SHOP}/issues/5"}])
        self.edit(" -->\n", " -->\n  - ask Kim first\n")
        self.write([{"section": "Finished", "title": "Tax", "url": f"{SHOP}/issues/5"}])
        self.assertEqual(len(self.part("Running")), 2)
        self.assertEqual(self.part("Running")[1], "  - ask Kim first")

    def test_windows_line_ends_and_a_deleted_heading_are_handled(self):
        self.write([finished(1)])
        self.hub.edit(f"log/{DAY}.md", lambda t: t.replace("## Running\n", "").replace("\n", "\r\n"), f"daily/{DAY}")
        self.write([{"section": "Running", "title": "New"}])
        raw = subprocess.run(["git", "-C", str(self.hub.bare), "show", f"daily/{DAY}:log/{DAY}.md"], capture_output=True).stdout
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
        self.assertLess(raw.index(b"## Due"), raw.index(b"## Running"))
        self.assertLess(raw.index(b"## Running"), raw.index(b"## Finished"))


class EntriesTest(RoomCase):
    def setUp(self):
        super().setUp()
        self.turn_on()

    def test_an_item_moves_on_and_is_listed_once(self):
        session = {"name": "Tax rounding", "link": "claude://x/local_1"}
        self.write([{"section": "Running", "title": "Fix tax", "url": f"{SHOP}/issues/44", "session": session}])
        self.assertEqual(self.part("Running"), [f"- [Fix tax]({SHOP}/issues/44): session \"Tax rounding\", "
                                                "`claude://x/local_1` (the computer it runs on)"])
        self.write([{"section": "Needs you", "lead": "Merge", "title": "Fix tax", "url": f"{SHOP}/pull/45", "session": session}])
        self.assertEqual(self.part("Running"), [])
        self.assertNotIn("\n\n\n", self.page())
        self.write([finished(45, "Fix tax")])
        self.assertEqual(self.part("Needs you"), [])
        self.assertEqual(self.part("Finished"), [f"- [Fix tax]({SHOP}/pull/45): merged"])

    def test_different_things_are_never_joined(self):
        one, two = ({"name": n, "link": f"claude://x/{n}"} for n in ("a", "b"))
        self.write([finished(45, "First", session=one), finished(46, "Second", session=one),
                    {"section": "Running", "title": "A", "url": f"{SHOP}/issues/44", "session": one},
                    {"section": "Running", "title": "B", "url": f"{SHOP}/issues/44", "session": two},
                    {"section": "Decisions", "title": "CSV first", "url": f"{SHOP}/issues/40"},
                    {"section": "Decisions", "title": "No PDF", "url": f"{SHOP}/issues/40"}])
        self.assertEqual([len(self.part(s)) for s in ("Finished", "Running", "Decisions")], [2, 2, 2])
        self.assertIn(f"- CSV first ([issue 40]({SHOP}/issues/40))", self.part("Decisions"))

    def test_people_are_named_once_there_are_two(self):
        self.write([finished(1)], "--who", "sam")
        self.assertNotIn("(sam)", self.page())
        self.write([finished(2)], "--who", "alex")
        self.assertEqual(self.part("Finished"), [f"- [Fix it]({SHOP}/pull/1): merged (sam)", f"- [Fix it]({SHOP}/pull/2): merged (alex)"])

    def test_someone_elses_work_is_named_even_alone(self):
        self.write([finished(2, who="alex")], "--who", "sam")
        self.assertEqual(self.part("Finished"), [f"- [Fix it]({SHOP}/pull/2): merged (alex)"])

    def test_titles_are_text_and_bad_entries_are_named(self):
        out = self.write([{"section": "Notes", "title": "# not a heading\n## Running <!-- x --> [a](b) `c`"},
                          {"section": "Nowhere", "title": "x"}, {"section": "Notes"},
                          {"section": "Finished", "title": "Bad link", "url": "javascript:alert(1)"}])
        self.assertEqual(self.part("Notes"), ["- \\# not a heading ## Running \\<!-- x --\\> \\[a\\](b) \\`c\\`"])
        self.assertEqual(self.part("Finished"), ["- Bad link"])
        self.assertEqual(len(out["notes"]), 3)

    def test_planted_keys_never_reach_the_file_or_this_computer(self):
        entries = []
        for n, key in enumerate(KEYS):
            entries += [finished(n + 1, f"Rotate {key} now", detail=f"used {key}", lead=key[:200]),
                        {"section": "Notes", "title": f"note {n}: {key[:3]}\u200b{key[3:]}"},
                        {"section": "Decisions", "title": f"Decision {n}", "url": f"https://example.com/?t={key.split()[0]}", "label": key},
                        {"section": "Running", "title": f"Run {n}", "session": {"name": key, "link": f"claude://x/{key.split()[0]}"}}]
        entries.append({"section": "Notes", "title": "the password is hunter2hunter2"})
        entries.append({"section": "Notes", "title": "db at postgres://sam:s3cretpass99@db.example.com"})
        with mock.patch.dict(os.environ, {"GIT_SSH_COMMAND": "false"}):
            (self.room / ".git/devrelay-daily-log").mkdir(exist_ok=True)
            self.write(entries)
        kept = "".join(p.read_text() for p in (self.room / ".git/devrelay-daily-log").glob("*.json"))
        self.write()
        text = self.page()
        for where in (kept, text):
            self.assertIn("removed", where)
            for key in [*KEYS, "hunter2hunter2", "s3cretpass99"]:
                for piece in key.split():
                    if len(piece) > 12:
                        self.assertNotIn(piece, where)
        self.assertEqual(len(self.part("Finished")), len(KEYS))  # the entry stays, without the key


class VisibilityTest(RoomCase):
    def setUp(self):
        super().setUp()
        self.turn_on()

    def pushed(self):
        return {b: self.hub.git("-C", str(self.hub.bare), "rev-parse", b) for b in self.hub.branches()}

    def test_nothing_goes_to_a_repository_that_is_public_or_cannot_be_checked(self):
        self.write([finished(1)])  # private for the first push, and changed after it
        before = self.pushed()
        for state, why in (("public", "is public"), (None, "could not be checked"), ("internal", "its organization")):
            self.hub.visibility(state)
            out = self.write([finished(2)], "--morning")
            self.assertIn(why, out["why"])
            self.assertEqual(self.pushed(), before)
            self.assertEqual(out["written"], [])
        self.hub.visibility("private")
        self.write()
        self.assertEqual(self.page().count("/pull/2)"), 1)

    def test_it_cannot_be_turned_on_there_either(self):
        self.hub.edit("log/README.md", lambda text: text.replace(log.SWITCH_MARK, "off"))
        self.hub.git("-C", str(self.hub.bare), "update-ref", "refs/heads/main", "main~2")
        before = self.pushed()
        for state in ("public", None):
            self.hub.visibility(state)
            self.assertIn("was not turned on", self.call("on")["why"])
            self.assertEqual(self.pushed(), before)

    def test_a_yes_covers_only_what_was_said(self):
        self.hub.visibility("public")
        self.assertEqual(self.write([finished(1)], "--allow", "unknown")["written"], [])
        self.assertEqual(len(self.write([finished(1)], "--allow", "public")["written"]), 1)

    def test_a_yes_for_today_leaves_other_waiting_days_waiting(self):
        self.hub.visibility("public")
        self.write([finished(1)], today=DAY)
        self.write([finished(2)], today=NEXT)
        out = self.call("write", "--today", NEXT, "--allow", "public")
        self.assertEqual(([w["day"] for w in out["written"]], out["kept"]), ([NEXT], 1))
        self.assertIn(f"this is about {DAY}", out["why"])
        self.assertNotIn(f"daily/{DAY}", self.hub.branches())
        self.assertNotIn("/pull/1)", self.page(NEXT))

    def yes_for_a_day_that_is_over(self, how):
        self.write([finished(1)])
        self.hub.close(f"daily/{DAY}", how)
        self.hub.visibility("public")
        self.write([finished(2)], "--day", DAY, today=NEXT)
        out = self.call("write", "--today", NEXT, "--day", DAY, "--allow", "public")
        self.assertEqual((out["written"], out["kept"]), ([], 1))
        self.assertIn(f"this is about {NEXT}", out["why"])
        self.assertNotIn(f"daily/{NEXT}", self.hub.branches())
        out = self.call("write", "--today", NEXT, "--allow", "public")  # its own yes
        self.assertEqual((out["why"], out["kept"]), (None, 0))
        self.assertIn("/pull/2)", self.page(NEXT))

    def test_a_yes_for_a_merged_day_does_not_push_todays_file(self):
        self.yes_for_a_day_that_is_over("merge")

    def test_a_yes_for_a_closed_day_does_not_push_todays_file(self):
        self.yes_for_a_day_that_is_over("close")

    def test_it_is_checked_again_for_every_retry(self):
        other = self.hub.clone(self.root / "other")
        self.write([finished(1)])
        real = log.Room.visibility

        def turned(room):
            seen = real(room)
            if room.folder == self.room and self.hub.state()["visibility"] == "private":
                self.write([finished(3)], room=other, name="other")  # beats this push, and then it turns public
                self.hub.visibility("public")
            return seen

        with mock.patch.object(log.Room, "visibility", turned):
            out = self.write([finished(2)])
        self.assertIn("is public", out["why"])
        self.assertNotIn("/pull/2)", self.page())

    def test_a_second_push_address_is_not_trusted(self):
        self.hub.git("-C", str(self.room), "remote", "set-url", "--add", "--push", "origin", "git@github.com:acme/room.git")
        self.hub.git("-C", str(self.room), "remote", "set-url", "--add", "--push", "origin", "git@github.com:someone/else.git")
        before = self.pushed()
        self.assertIn("could not be checked", self.write([finished(1)])["why"])
        self.assertEqual(self.pushed(), before)


class DaysTest(RoomCase):
    DEVLOG = {"day": DAY, "items": [
        {"kind": "Pull request", "title": "Export button", "url": f"{SHOP}/pull/41", "status": "Merged", "state": "done"},
        {"kind": "Pull request", "title": "Totals", "url": f"{SHOP}/pull/42", "status": "Open, checks passing", "state": "waiting"},
        {"kind": "Pull request", "title": "Draft", "url": f"{SHOP}/pull/43", "status": "Draft", "state": "unfinished",
         "related": [{"title": "Draft chat", "url": "claude://x/local_1"}]}]}

    def setUp(self):
        super().setUp()
        self.turn_on()

    def finish(self, devlog=None, today=NEXT):
        path = self.root / "devlog.json"
        path.write_text(json.dumps(devlog or self.DEVLOG))
        return self.call("write", "--today", today, "--day", DAY, "--devlog", str(path))

    def test_a_morning_completes_yesterday_from_the_devlogs_own_list_and_starts_today(self):
        self.write([{"section": "Running", "title": "Draft", "session": {"name": "Draft", "link": "claude://x/local_1"}}])
        self.finish()
        out = self.write([{"section": "Due", "lead": "Today:", "title": "Totals", "url": f"{SHOP}/issues/38", "detail": "due 2 January"}],
                         "--morning", today=NEXT)
        self.assertEqual(self.part("Finished"), [f"- [Export button]({SHOP}/pull/41): Merged"])
        self.assertEqual(self.part("Needs you"), [f"- [Totals]({SHOP}/pull/42): Open, checks passing"])
        self.assertEqual(len(self.part("Running")), 1)
        self.assertIn(f"{SHOP}/pull/43", self.part("Running")[0])
        self.assertIn('session "Draft chat"', self.part("Running")[0])
        self.assertTrue(self.page(NEXT).startswith("# Daily log · Saturday 2 January 2027\n"))
        self.assertEqual(self.part("Due", NEXT), [f"- Today: [Totals]({SHOP}/issues/38), due 2 January"])
        self.assertEqual(self.part("Needs you", NEXT), ["- Merge yesterday's log: [pull request 1](https://github.com/acme/room/pull/1)"])
        self.assertEqual(out["link"], f"https://github.com/acme/room/blob/daily/{NEXT}/log/{NEXT}.md")
        again = visible(self.page(NEXT))
        self.finish()
        self.write([], "--morning", today=NEXT)
        self.assertEqual(visible(self.page(NEXT)), again)

    def test_a_devlog_of_another_day_is_refused(self):
        out = self.finish({**self.DEVLOG, "day": NEXT})
        self.assertIn("not 2027-01-01", out["why"])
        self.assertTrue(out["on"])  # a mistake in the list must not read as a log that is off

    def test_every_unmerged_day_is_listed_oldest_first_and_a_merged_one_finishes(self):
        for day in ("2026-12-30", "2026-12-28", DAY):
            self.write([finished(1)], today=day)
        out = self.write([], "--morning", today=NEXT)
        self.assertEqual([u["day"] for u in out["unmerged"]], ["2026-12-28", "2026-12-30", DAY])
        self.assertEqual([re.search(r"^- Merge (.*?):", line)[1] for line in self.part("Needs you", NEXT)],
                         ["the log of 28 December 2026", "the log of 30 December 2026", "yesterday's log"])
        self.hub.close("daily/2026-12-30", "squash")
        self.call("write", "--today", NEXT, "--morning")  # as the skill does after a merge
        self.assertEqual(len(self.part("Needs you", NEXT)), 2)
        self.assertEqual(self.part("Finished", NEXT), ["- [Daily log of 30 December](https://github.com/acme/room/pull/1): merged"])

    def test_late_work_for_a_merged_day_goes_in_todays_file_with_its_date(self):
        for how in ("merge", "squash", "close"):
            with self.subTest(how):
                self.write([finished(1)], today=DAY)
                self.hub.close(f"daily/{DAY}", how)
                tip = self.hub.git("-C", str(self.hub.bare), "rev-parse", f"daily/{DAY}")
                devlog = {"day": DAY, "items": [{"title": "Fix it", "url": f"{SHOP}/pull/1", "status": "Merged", "state": "done"},
                                                {"title": "Late", "url": f"{SHOP}/pull/2", "status": "Merged", "state": "done"}]}
                for _ in range(2):
                    self.finish(devlog)
                self.assertEqual(self.part("Finished", NEXT), [f"- [Late]({SHOP}/pull/2): Merged (from 1 January)"])
                self.assertEqual(self.hub.git("-C", str(self.hub.bare), "rev-parse", f"daily/{DAY}"), tip)
            self.doCleanups()
            self.setUp()

    def test_a_late_pull_request_is_not_lost_to_another_from_its_session(self):
        session = {"name": "Tax", "link": "claude://x/local_1"}
        self.write([finished(45, session=session)])
        self.hub.close(f"daily/{DAY}")
        self.write([finished(45, session=session), finished(46, session=session)], "--day", DAY, today=NEXT)
        self.assertEqual(len(self.part("Finished", NEXT)), 1)
        self.assertIn("/pull/46)", self.part("Finished", NEXT)[0])

    def test_a_day_merged_early_goes_on_in_the_same_file(self):
        for how in ("merge", "squash"):
            self.write([finished(1)])
            self.hub.close(f"daily/{DAY}", how)
            self.write([finished(2)])
            self.write([finished(3)])
            self.assertEqual(len(self.part("Finished")), 3)
            self.assertEqual(self.hub.state()["pulls"][-1]["state"], "open")
            self.hub.close(f"daily/{DAY}", "merge")
            self.assertIn("/pull/3)", self.hub.file(f"log/{DAY}.md"))
            self.doCleanups()
            self.setUp()

    def test_the_script_has_no_way_to_merge(self):
        self.write([finished(1)], "--morning")
        self.write([], "--morning", today=NEXT)
        calls = [json.loads(line) for line in (self.hub.hub / "calls.log").read_text().splitlines()]
        self.assertEqual({c[c.index("-X") + 2] for c in calls if "-X" in c}, {"repos/acme/room/pulls"})
        self.assertFalse([c for c in calls if any("/merge" in part for part in c)])
        self.assertEqual({p["state"] for p in self.hub.state()["pulls"]}, {"open"})


def coming(title, day, name=None, status="in-progress", **more):
    name = name or title.lower().replace(" ", "-")
    return {"title": title, "project": "shop", "status": status, "due": day,
            "url": f"{SHOP}/blob/main/docs/{name}.md", "ids": [f"record:acme/shop/docs/{name}.md"], **more}


class ComingUpTest(RoomCase):
    def setUp(self):
        super().setUp()
        self.turn_on()

    def morning(self, upcoming, entries=(), unread=(), today=DAY, checked=("acme/shop", "acme/other"), **groups):
        path = self.root / "due.json"
        path.write_text(json.dumps({"today": today, "overdue": [], "dueToday": [], "blocked": [], "upcoming": upcoming,
                                    "unread": list(unread), "checked": list(checked), "complete": not unread, **groups}))
        return self.write(entries, "--morning", "--due", str(path), today=today)

    def test_the_lines_follow_the_other_due_lines_in_the_approved_format(self):
        overdue = {"section": "Due", "lead": "Overdue:", "title": "Totals", "url": f"{SHOP}/issues/1", "detail": "due 30 December"}
        self.morning([coming("Export", "2027-01-05"), coming("Search", "2027-01-08", status="unknown")], [overdue])
        expected = [f"- Overdue: [Totals]({SHOP}/issues/1), due 30 December",
                    f"- Coming up: [Export]({SHOP}/blob/main/docs/export.md), due 5 January; in progress",
                    f"- Coming up: [Search]({SHOP}/blob/main/docs/search.md), due 8 January"]
        self.assertEqual(self.part("Due"), expected)
        late = {**overdue, "title": "Tax", "url": f"{SHOP}/issues/2"}
        self.morning([coming("Export", "2027-01-05"), coming("Search", "2027-01-08", status="unknown")], [overdue, late])
        self.assertEqual(self.part("Due"), [expected[0], f"- Overdue: [Tax]({SHOP}/issues/2), due 30 December", *expected[1:]])

    def test_a_second_run_updates_and_adds_no_duplicate(self):
        first = [coming("Export", "2027-01-05"), coming("Search", "2027-01-08")]
        self.morning(first)
        page = visible(self.page())
        self.morning(first)
        self.assertEqual(visible(self.page()), page)
        self.morning([coming("Earlier", "2027-01-03"), coming("Export", "2027-01-06", status="built"), first[1]])
        self.assertEqual([re.search(r"\[(.*?)\].*, (.*)$", line).groups() for line in self.part("Due")],
                         [("Earlier", "due 3 January; in progress"), ("Export", "due 6 January; built"),
                          ("Search", "due 8 January; in progress")])

    def test_what_is_no_longer_coming_up_does_not_stay(self):
        items = [coming("Today", "2027-01-02"), coming("Late", "2027-01-03"), coming("Done", "2027-01-04"),
                 coming("Stays", "2027-01-05")]
        self.morning(items)
        due_today = {"section": "Due", "lead": "Today:", "title": "Today", "url": items[0]["url"], "detail": "due 2 January"}
        self.morning([items[3]], [due_today], dueToday=[items[0]], overdue=[items[1]])
        self.assertEqual(self.part("Due"), [f"- Today: [Today]({items[0]['url']}), due 2 January",
                                            f"- Coming up: [Stays]({items[3]['url']}), due 5 January; in progress"])

    def test_a_link_that_moved_updates_its_line(self):
        old = {**coming("Export", "2027-01-05"), "url": f"{SHOP}/blob/claude/x/docs/export.md"}
        for unread in ((), [{"what": "the record of Something"}]):
            with self.subTest(unread=bool(unread)):
                self.morning([old])
                self.morning([coming("Export", "2027-01-05")], unread=unread)
                self.assertEqual(self.part("Due"), [f"- Coming up: [Export]({SHOP}/blob/main/docs/export.md), due 5 January; in progress"])

    def test_an_unread_repository_keeps_its_lines_and_no_other(self):
        elsewhere = {**coming("Elsewhere", "2027-01-06"), "url": "https://github.com/acme/other/blob/main/a.md", "ids": ["record:acme/other/a.md"]}
        self.morning([coming("Export", "2027-01-05"), elsewhere])
        self.morning([], unread=[{"what": "the records in acme/other", "repo": "acme/other"}])
        self.assertEqual(self.part("Due"), [f"- Coming up: [Elsewhere]({elsewhere['url']}), due 6 January; in progress"])
        self.morning([], unread=[{"what": "the plan hub"}], checked=[])
        self.assertEqual(len(self.part("Due")), 1)
        self.morning([])
        self.assertEqual(self.part("Due"), [])

    def test_without_a_hub_a_line_for_a_repository_that_was_read_still_goes(self):
        self.morning([coming("Export", "2027-01-05")])
        self.morning([], unread=[{"what": "the plan hub"}], checked=["acme/shop"])
        self.assertEqual(self.part("Due"), [])

    def test_a_saved_copy_neither_takes_away_nor_rewrites_a_line_from_github(self):
        item = coming("Export", "2027-01-05")
        self.morning([item])
        before = self.part("Due")
        unread = [{"what": "the records in acme/shop", "repo": "acme/shop"}]
        saved = {**item, "fromHubCopy": True}
        self.morning([], unread=unread, overdue=[{**saved, "due": "2026-12-30"}])
        self.assertEqual(self.part("Due"), before)
        self.morning([{**saved, "due": "2027-01-09", "title": "Old name"}], unread=unread)
        self.assertEqual(self.part("Due"), before)

    def test_a_merge_during_the_push_does_not_lose_the_lines(self):
        self.morning([coming("Export", "2027-01-05")])
        real, left = log.Room.push, [1]

        def push(room, *args):
            if left[0]:
                left[0] = 0
                self.hub.close(f"daily/{DAY}", "merge")
            return real(room, *args)

        with mock.patch.object(log.Room, "push", push):
            out = self.morning([coming("Export", "2027-01-05"), coming("Search", "2027-01-08")])
        self.assertIsNone(out["why"])
        self.assertEqual(len(self.part("Due")), 2)
        self.assertEqual([p["state"] for p in self.hub.state()["pulls"]], ["closed", "open"])

    def test_paths_that_differ_only_in_case_are_two_records(self):
        upper = coming("Upper", "2027-01-05", name="A")
        lower = coming("Lower", "2027-01-06", name="a")
        for _ in range(2):
            self.morning([upper, lower])
        self.assertEqual(len(self.part("Due")), 2)

    def test_a_due_check_with_a_missing_or_bad_field_is_refused(self):
        item = coming("Export", "2027-01-05")
        for bad in ({k: v for k, v in item.items() if k != "due"}, {**item, "due": "soon"}, "not a record"):
            with self.subTest(bad=bad):
                out = self.morning([bad])
                self.assertIn("not what due.py prints", out["why"])

    def test_typed_and_reworded_lines_are_left_alone(self):
        self.morning([coming("Export", "2027-01-05")])
        self.hub.edit(f"log/{DAY}.md", lambda text: text.replace("[Export]", "[Export, mine]"), f"daily/{DAY}")
        self.morning([coming("Export", "2027-01-05")])
        self.assertEqual(len(self.part("Due")), 1)
        self.assertIn("Export, mine", self.part("Due")[0])
        self.morning([])
        self.assertEqual(len(self.part("Due")), 1)

    def test_a_list_for_another_day_is_refused_and_old_lines_are_not_carried_over(self):
        out = self.morning([coming("Export", "2027-01-05")], today=DAY)
        self.assertIsNone(out["why"])
        path = self.root / "due.json"
        out = self.write([], "--morning", "--due", str(path), today=NEXT)
        self.assertIn("not 2027-01-02", out["why"])


if __name__ == "__main__":
    unittest.main()
