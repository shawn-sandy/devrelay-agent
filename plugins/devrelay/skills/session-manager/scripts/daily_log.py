#!/usr/bin/env python3
"""Keep each day as a markdown file in the control room's own repository. Session Manager and Control Room both use it.

Standard library only (Python 3.9+), plus git and the signed-in `gh` command.

  python3 daily_log.py status --repo DIR --today YYYY-MM-DD
  python3 daily_log.py on     --repo DIR [--allow STATE]
  python3 daily_log.py write  --repo DIR --today YYYY-MM-DD [--day YYYY-MM-DD] [--entries FILE] [--devlog FILE]
                              [--due FILE] [--who LOGIN] [--morning] [--allow STATE]

It never touches the checkout: commits are made from git objects and pushed straight to the day's branch, so no branch,
index, working file or ref of DIR changes. It never merges. Entries wait in DIR's git folder until they are on GitHub.
`--allow` takes public, internal or unknown, and is for a developer who was told that and said yes to this run.
`--due` takes what `due.py` printed, and keeps today's "Coming up" lines as that check has them.

`references/daily-log.md` describes the entries and the JSON it prints.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import uuid
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

_path = Path(__file__).resolve().parents[2] / "agent-sync" / "scripts" / "agent_sync.py"
_spec = importlib.util.spec_from_file_location("agent_sync", _path)
agent_sync = importlib.util.module_from_spec(_spec)
try:
    _spec.loader.exec_module(agent_sync)
except FileNotFoundError:  # this skill's folder was copied without the one that knows what a secret looks like
    sys.exit("The daily log cannot be written: this skill needs the whole devrelay plugin, not its folder alone.")

SECTIONS = ("Needs you", "Due", "Running", "Finished", "Decisions", "Notes")
FREE = ("Decisions", "Notes")  # one-off lines: they never move, and two about one issue are two lines
# When one batch names an item twice, the later of these wins.
ORDER = ("Due", "Running", "Needs you", "Finished", "Decisions", "Notes")
SWITCH = "log/README.md"
SWITCH_MARK = "<!-- devrelay daily log: on -->"
README = f"""# Daily log

{SWITCH_MARK}

One file a day, written by the DevRelay skills Session Manager and Control Room: what needs you, what is due, what is
running, what finished, and what was decided. Type in a day's file whenever you like; your lines are left alone.

While this file is on the main branch, those skills push to `daily/` branches here and open one pull request a day
without asking. A day is merged only when you say so. To turn the log off, delete this file.
"""
RETRIES = 3
COMING = "Coming up:"  # the lead of a line about work that is due soon
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November",
          "December")
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


class Stop(Exception):
    """Something the developer has to hear; nothing was pushed."""


class GitHubError(Exception):
    pass


# ---------- secrets ----------

REMOVED = "[removed]"
SECRETS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S),
    re.compile(agent_sync.SECRET.pattern.decode()),
    re.compile(r"(?i)\b(?:npm_[a-z0-9]{30,}|[sr]k_(?:live|test)_[a-z0-9]{16,}|ya29\.[a-z0-9_-]{20,}|hf_[a-z0-9]{30,}"
               r"|pypi-[a-z0-9_-]{30,}|SG\.[a-z0-9_-]{16,}\.[a-z0-9_-]{16,}|xapp-[a-z0-9-]{20,}|ASIA[0-9A-Z]{16})"),
    # said in words: "the password is ..." or "api key: ..."
    re.compile(r"(?i)\b(?:password|passphrase|passcode|secret|token|api[ _-]?key)[ \t]*(?::|=|\bis\b)[ \t]*[\"'`]?"
               r"(?=\S*[0-9])(?=\S*[a-z])\S{8,}"),
)


def redact(text):
    for pattern in SECRETS:
        text = pattern.sub(REMOVED, text)
    return text


def plain(value, limit):
    """One line of text with no hidden characters and no secrets."""
    text = "".join(c for c in str(value or "") if c.isspace() or unicodedata.category(c) not in ("Cc", "Cf", "Cs"))
    text = redact(" ".join(text.split()))
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def safe_link(value, schemes=None):
    """The link, or None if it is not one, or holds a secret."""
    link = str(value or "").strip()
    if not link or re.search(r"[\s`<>\"\\]", link):
        return None
    try:
        parts = urlsplit(link)
    except ValueError:
        return None
    if not parts.scheme or not parts.netloc or "@" in parts.netloc or (schemes and parts.scheme not in schemes):
        return None
    if redact(link) != link or redact(unquote(link)) != unquote(link):
        return None
    return link.replace("(", "%28").replace(")", "%29")


# ---------- entries ----------

def short(text):
    return hashlib.sha1(text.encode("utf-8", "replace")).hexdigest()[:12]


def clean_entry(raw, who, notes):
    """An entry as it may be saved: known fields, one line each, no secrets. Raises ValueError for an unusable one."""
    if not isinstance(raw, dict):
        raise ValueError("an entry must be an object")
    section = next((s for s in SECTIONS if s.lower() == str(raw.get("section", "")).lower()), None)
    title = plain(raw.get("title"), 200)
    if not section or not title:
        raise ValueError("an entry needs a title and one of these sections: " + ", ".join(SECTIONS))
    entry = {"section": section, "title": title}
    for name, limit in (("lead", 60), ("detail", 300), ("label", 60)):
        if raw.get(name):
            entry[name] = plain(raw[name], limit)
    if raw.get("url"):
        entry["url"] = safe_link(raw["url"], ("https",))
        if not entry["url"]:
            del entry["url"]
            notes.append(f"The link of \"{title}\" was left out: it is not an https address, or it looks like it holds a secret.")
    session = raw.get("session")
    if isinstance(session, dict):
        kept = {"name": plain(session.get("name"), 120), "link": safe_link(session.get("link")),
                "computer": plain(session.get("computer"), 60)}
        entry["session"] = {k: v for k, v in kept.items() if v}
    if isinstance(raw.get("ids"), list):  # what else says which record this is, when its link changes
        entry["ids"] = [str(mark)[:600] for mark in raw["ids"][:4]]
    person = re.sub(r"[^A-Za-z0-9_.-]+|-{2,}", "-", plain(raw.get("who") or who, 60)).strip("-")
    if person:
        entry["who"] = person
    return entry


def from_devlog(log, day):
    """The devlog's own list (enterprise:devlog, references/collect.md) as entries, so the two cannot disagree."""
    if not isinstance(log, dict) or not isinstance(log.get("items"), list):
        raise Stop("The devlog list has no items. Nothing was written.")
    if log.get("day") != day:
        raise Stop(f"The devlog list is for {log.get('day')}, not {day}. Nothing was written.")
    sections = {"done": "Finished", "waiting": "Needs you"}
    found = []
    for item in log["items"]:
        entry = {"section": sections.get(item.get("state"), "Running"), "title": item.get("title"),
                 "detail": item.get("status") or "status not read"}
        links = [{"url": item.get("url")}, *(item.get("related") or [])]
        sessions = [r for r in links if r.get("url") and not str(r["url"]).startswith("https:")]
        if item.get("url") and item["url"] not in [r["url"] for r in sessions]:
            entry["url"] = item["url"]
        if sessions:
            entry["session"] = {"name": sessions[0].get("title"), "link": sessions[0]["url"]}
        found.append(entry)
    return found


def from_due(check, today, who, notes):
    """What `due.py` printed, for `DayFile.coming_up`: the "Coming up" entries read from GitHub (`fresh`) and from the
    hub's saved copy (`saved`), the marks of what is due by now, the repositories read, and whether all was."""
    groups = ("overdue", "dueToday", "blocked", "upcoming")
    if not isinstance(check, dict) or not all(isinstance(check.get(name), list) for name in (*groups, "unread", "checked")):
        raise Stop("The due check is not what due.py prints. Nothing was written.")
    if check.get("today") != today:
        raise Stop(f"The due check is for {check.get('today')}, not {today}. Nothing was written.")
    due = {"fresh": [], "saved": [], "by_now": set()}
    for group in groups:
        for item in check[group]:
            raw = {"section": "Due", "lead": COMING, "title": item.get("title"), "url": item.get("url"),
                   "ids": item.get("ids")}
            if group == "upcoming":
                status = str(item.get("status", "unknown"))
                raw["detail"] = f"due {date_words(item['due'], year=False)}" + \
                    ("" if status == "unknown" else f"; {status.replace('-', ' ')}")
            try:
                entry = clean_entry(raw, who, notes if group == "upcoming" else [])
            except ValueError as error:
                notes.append(f"Left out: {error}.")
                continue
            if group == "upcoming":
                due["saved" if item.get("fromHubCopy") else "fresh"].append(entry)
            elif not item.get("fromHubCopy"):  # a saved copy may be out of date, so it takes no line away
                due["by_now"] |= ids(entry)
    unread = {str(missed.get("repo", "")).lower() for missed in check["unread"]}
    due["read"] = {str(repo).lower() for repo in check["checked"]} - unread
    due["whole"] = not (unread - {""}) and all(missed.get("what") != "the plan hub" for missed in check["unread"])
    return due


PULL = re.compile(r"https://github\.com/([^/]+/[^/]+)/pull/(\d+)", re.I)
ISSUE = re.compile(r"https://github\.com/([^/]+/[^/]+)/issues/(\d+)", re.I)


def ids(entry):
    """What the entry is about, as short marks: p a pull request, u another link, s a session, d a day's log, t its text."""
    if entry["section"] in FREE:
        return {"t" + short(" ".join((entry["title"] + " " + entry.get("url", "")).lower().split()))}
    found = set()
    url = entry.get("url")
    if url:
        pull, issue = PULL.match(url), ISSUE.match(url)
        if pull:
            found.add("p" + short(f"{pull[1]}#{pull[2]}".lower()))
        else:
            found.add("u" + short(f"{issue[1]}#{issue[2]}".lower() if issue else url.rstrip("/")))
    if entry.get("session", {}).get("link"):
        found.add("s" + short(entry["session"]["link"].rstrip("/")))
    found |= {"u" + short(mark) for mark in entry.get("ids", ())}  # a path's case tells two records apart
    if entry.get("logDay"):
        found.add("d" + entry["logDay"].replace("-", ""))
    return found or {"t" + short(entry["title"].lower())}


def same(old, old_section, new, new_section):
    """Whether a line with the marks `old` is about the same thing as an entry with the marks `new`."""
    if old_section in FREE or new_section in FREE:
        return old_section == new_section and bool(old & new)
    shared = {mark[0] for mark in old & new}
    if shared & set("pdt"):
        return True

    def one(marks, kinds):
        return {m for m in marks if m[0] in kinds}

    if "u" in shared:  # two sessions on one issue are two lines
        return not (one(old, "s") and one(new, "s")) or "s" in shared
    if "s" in shared:  # a session can open several pull requests, so only its running line becomes one of them
        return old_section == "Running" or not one(old, "pu")
    return False


def esc(text):
    return re.sub(r"([\\`*_\[\]<>~$|])", r"\\\1", text).replace(r"\[removed\]", REMOVED)


def date_words(day, year=True, weekday=False):
    d = datetime.date.fromisoformat(day)
    return (f"{DAYS[d.weekday()]} " if weekday else "") + f"{d.day} {MONTHS[d.month - 1]}" + (f" {d.year}" if year else "")


def render(entry):
    """The visible text of an entry's line."""
    title, url, session = esc(entry["title"]), entry.get("url"), entry.get("session")
    detail = esc(entry.get("detail", ""))
    if entry["section"] in FREE:
        text = title + (f": {detail}" if detail else "")
        if url:
            number = PULL.match(url) or ISSUE.match(url)
            kind = "pull request" if PULL.match(url) else "issue"
            text += f" ([{esc(entry.get('label') or (f'{kind} {number[2]}' if number else 'link'))}]({url}))"
    else:
        text = (esc(entry["lead"]) + " " if entry.get("lead") else "") + (f"[{title}]({url})" if url else title)
        parts = [detail] if detail else []
        if session:
            about = "session" + (f" \"{esc(session['name'])}\"" if session.get("name") else "")
            if session.get("link"):  # GitHub removes app links, so it is text to copy
                where = session.get("computer") or (f"{entry['who']}'s computer" if entry.get("who") else "the computer it runs on")
                about += f", `{session['link']}` ({esc(where)})"
            parts.append(about)
        if parts:
            text += (", " if entry["section"] == "Due" else ": ") + ", ".join(parts)
    if entry.get("lateFrom"):
        text += f" (from {date_words(entry['lateFrom'], year=False)})"
    return re.sub(r"^(\d*)([#+=.)-])", r"\1\\\2", text)  # a title such as "# 1" or "2. Ship" starts no heading or list


# ---------- the day's file ----------

MARK = re.compile(r"^- (?P<text>.*) <!-- log (?P<ids>(?:[pustd][0-9a-f]+ )+)(?:@(?P<who>\S+) )?(?:\+(?P<at>\d+) )?=(?P<hash>[0-9a-f]{8}) -->\s*$")


def now():
    return time.time_ns() // 1_000_000


def marked(text, marks, who, at):
    """A line with its hidden mark: what it is about, whose it is, when it was news, and a check of its wording."""
    return f"- {text} <!-- log {' '.join(sorted(marks))} {f'@{who} ' if who else ''}+{at} ={short(text)[:8]} -->"


class DayFile:
    """A day's markdown. Lines the script did not write, or that were reworded since, are never changed."""

    def __init__(self, text, day):
        if text is None:
            head = f"# Daily log · {date_words(day, weekday=True)}\n"
            text = head + "".join(f"\n## {name}\n" for name in SECTIONS)
        self.end = "\r" if "\r\n" in text else ""
        self.lines = text.split("\n")

    def text(self):
        return "\n".join(self.lines)

    def sections(self):
        """{section: (heading line, first line after the section)}"""
        heads = [(i, line.strip()[2:].strip().lower()) for i, line in enumerate(self.lines) if re.match(r"##?\s", line)]
        found = {}
        for n, (i, name) in enumerate(heads):
            section = next((s for s in SECTIONS if s.lower() == name.lstrip("# ")), None)
            if section and section not in found:
                found[section] = (i, heads[n + 1][0] if n + 1 < len(heads) else len(self.lines))
        return found

    def entries(self):
        """Every line the script once wrote: its place, section, marks, and whether it is still as written."""
        found = []
        for section, (start, stop) in self.sections().items():
            for i in range(start + 1, stop):
                match = MARK.match(self.lines[i])
                if match:
                    nested = i + 1 < stop and re.match(r"\s+\S", self.lines[i + 1])  # notes typed under it
                    found.append({"section": section, "ids": set(match["ids"].split()), "who": match["who"],
                                  "at": i, "time": int(match["at"] or 0), "text": match["text"],
                                  "own": not nested and short(match["text"])[:8] == match["hash"]})
        return found

    def typed(self, section, url):
        """Whether a line typed by a person in this section already links to the address."""
        start, stop = self.sections().get(section, (0, 0))
        return bool(url) and any(re.search(re.escape(url) + r"(?![\w/-])", line) and not MARK.match(line)
                                 for line in self.lines[start:stop])

    def add(self, section, line):
        places = self.sections()
        if section not in places:  # its heading was deleted: put it back in its usual order
            later = [places[s][0] for s in SECTIONS[SECTIONS.index(section):] if s in places]
            at = min(later) if later else len(self.lines)
            if not later and self.lines[-1].strip():
                self.lines.append("")
                at += 1
            self.lines[at:at] = [f"## {section}{self.end}", self.end, *([] if later else [""])]
            places = self.sections()
        start, stop = places[section]
        at = stop
        while at > start + 1 and not self.lines[at - 1].strip():
            at -= 1
        new = [line + self.end]
        if at == start + 1:
            new.insert(0, self.end)  # a blank line under the heading
        if at == len(self.lines):
            new.append("")
        self.lines[at:at] = new

    def drop(self, entries):
        for e in reversed(entries):
            del self.lines[e["at"]]
            if not self.lines[e["at"] - 1].strip() and not "".join(self.lines[e["at"]:e["at"] + 1]).strip():
                del self.lines[e["at"] - 1]  # the blank line that stood above it

    def put(self, entry, at, late=False, busy=frozenset()):
        """Add an entry, update its line, or move it to its new section.

        `at` is when it was news: it never undoes a line with newer news. Nor does `late` news, from a day that is over,
        except to finish something. `busy` marks sessions that still run: their running line stays when one
        of their pull requests is finished.
        """
        entry, marks, section = dict(entry), ids(entry), entry["section"]
        matches = []
        for e in self.entries():
            shared = e["ids"] & marks
            if section != "Running" and e["section"] == "Running" and shared and shared <= busy:
                continue
            # Newer news is matched the other way round too: a line that this entry has since become.
            if same(e["ids"], e["section"], marks, section) or \
                    ((late or e["time"] > at) and same(marks, section, e["ids"], e["section"])):
                matches.append(e)
        own = [e for e in matches if e["own"]]
        if matches and section not in FREE:
            finishes = section == "Finished" and all(e["section"] != "Finished" for e in matches)
            if any(e["time"] > at for e in matches) or (late and not finishes) or (section == "Due" and all(e["section"] != "Due" for e in matches)):
                return
        if any(e["section"] == section and not e["own"] for e in matches):  # reworded here: their wording stands
            self.drop(own)
            return
        if not matches and self.typed(section, entry.get("url")):
            return
        for e in own:
            marks |= e["ids"]
            entry.setdefault("who", e["who"])
            link = re.search(r"\]\((https://[^)\s]+)\)", e["text"])
            if link and not entry.get("url"):
                entry["url"] = link[1]
        text, who = render(entry), entry.get("who")
        line = marked(text, marks, who, at)
        if len(own) == 1 and own[0]["section"] == section:
            if own[0]["text"] in (text, f"{text} ({who})") and (own[0]["ids"], own[0]["who"]) == (marks, who) \
                    and at <= own[0]["time"]:
                return  # nothing new; the same news again at a later time is saved with that time
            self.lines[own[0]["at"]] = line + self.end
            return
        self.drop(own)
        self.add(section, line)

    def coming_up(self, due, today, at):
        """Keep the "Coming up" lines as the due check (`from_due`) has them, last in Due and soonest first.

        A line stays when its record's repository was not read. A saved copy is older news than any read from GitHub, so
        it never rewrites such a line. Only lines still as the script wrote them are touched."""
        self.put_all([(due["fresh"], at, False), (due["saved"], 0, False)])
        current = {mark for entry in (*due["fresh"], *due["saved"]) for mark in ids(entry)}

        def mine():
            return [e for e in self.entries()
                    if e["section"] == "Due" and e["own"] and e["text"].startswith(COMING + " ")]

        def missed(text):
            link = re.search(r"\]\(https://github\.com/([^/)]+/[^/)]+)/", text)
            if link:
                return link[1].lower() not in due["read"]
            return not (due["whole"] and due["read"])

        self.drop([e for e in mine()
                   if e["ids"] & due["by_now"] or not (e["ids"] & current or missed(e["text"]))])
        month = datetime.date.fromisoformat(today).month

        def due_day(e):
            found = re.findall(rf"due (\d\d?) ({'|'.join(MONTHS)})", e["text"])
            day, name = found[-1] if found else (99, MONTHS[month - 1])
            return (MONTHS.index(name) + 1 - month) % 12, int(day)

        listed = mine()
        if not listed:
            return
        start, stop = self.sections()["Due"]
        last = [i for i in range(start + 1, stop) if self.lines[i].strip()][-len(listed):]
        ordered = sorted(listed, key=due_day)
        if ordered != listed or last != [e["at"] for e in listed]:
            lines = [self.lines[e["at"]].rstrip("\r") for e in ordered]
            self.drop(listed)
            for line in lines:
                self.add("Due", line)

    def name_people(self, writer=None):
        """Once two people are in the file, counting the one who writes it, every line that is still ours says who."""
        entries = self.entries()
        if len({e["who"] for e in entries if e["who"]} | ({writer} if writer else set())) < 2:
            return
        for e in entries:
            named = e["who"] and (e["text"].endswith(f"({e['who']})") or f"({esc(e['who'])}'s computer)" in e["text"])
            if e["own"] and e["who"] and not named:
                self.lines[e["at"]] = marked(f"{e['text']} ({e['who']})", e["ids"], e["who"], e["time"]) + self.end

    def put_all(self, batches):
        for entries, at, late in batches:
            busy = {m for e in entries if e["section"] == "Running" for m in ids(e) if m[0] == "s"}
            for entry in sorted(entries, key=lambda e: ORDER.index(e["section"])):
                self.put(entry, at, late, busy)

    def holds(self, batches, writer, due=None, today=None, at=0):
        """Whether every entry, or newer news of it, is in the file: putting them in again changes nothing."""
        again = DayFile(self.text(), None)
        again.put_all(batches)
        if due:
            again.coming_up(due, today, at)
        again.name_people(writer)
        return [(e["section"], e["text"]) for e in sorted(again.entries(), key=lambda e: (e["section"], e["text"]))] == \
            [(e["section"], e["text"]) for e in sorted(self.entries(), key=lambda e: (e["section"], e["text"]))]


# ---------- git and GitHub ----------

def run(command, timeout=120, stdin=None, env=None):
    clean = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX")}
    clean.update(GIT_TERMINAL_PROMPT="0", GH_PROMPT_DISABLED="1", LC_ALL="C", **(env or {}))
    give = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
    try:
        return subprocess.run(command, capture_output=True, timeout=timeout, env=clean, **give)
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(command, 127, b"", str(error).encode())


def gh(*args):
    done = run(["gh", "api", "--hostname", "github.com", *args])
    if done.returncode:
        raise GitHubError(redact(done.stderr.decode("utf-8", "replace").strip()) or "gh failed")
    try:
        return json.loads(done.stdout)
    except ValueError as error:
        raise GitHubError("gh gave an answer that could not be read") from error


def slug_of(url):
    """owner/name of a github.com address, or None."""
    found = re.fullmatch(r"(?:https://(?:[^@/]+@)?github\.com/|(?:ssh://)?git@(?:ssh\.)?github\.com(?::443)?[:/])"
                         r"([\w.-]+/[\w.-]+?)(?:\.git)?/?", url)
    return found[1] if found else None


class Room:
    """The control room's repository, read and written without touching its checkout."""

    def __init__(self, folder):
        self.folder = Path(folder).expanduser().resolve()
        top = self.git("rev-parse", "--show-toplevel", check=False)
        self.why = None
        if top.returncode:
            self.why = "the folder is not a git repository"
        elif Path(top.stdout.decode().strip()).resolve() != self.folder:
            self.why = "the folder is inside another repository"
        elif self.git("remote", "get-url", "origin", check=False).returncode:
            self.why = "the repository has no remote named origin"
        if self.why:
            return
        common = self.git("rev-parse", "--git-common-dir").stdout.decode().strip()
        self.kept = (self.folder / common).resolve() / "devrelay-daily-log"
        urls = [u for u in self.git("remote", "get-url", "--push", "--all", "origin").stdout.decode().split("\n") if u]
        self.slugs = [slug_of(u) for u in urls]
        self.address = urls[0]
        fetch = slug_of(self.git("remote", "get-url", "origin").stdout.decode().strip())
        self.slug = fetch if self.slugs and all(s and fetch and s.lower() == fetch.lower() for s in self.slugs) else None
        self.default, self.main, self.days, self.refused, self.writer = None, None, {}, "", None
        self.on = None

    def git(self, *args, check=True, stdin=None, env=None):
        done = run(["git", "-C", str(self.folder), *args], stdin=stdin, env=env)
        if check and done.returncode:
            raise Stop(f"git {args[0]} failed: {redact(done.stderr.decode('utf-8', 'replace').strip())}")
        return done

    def refresh(self):
        """Read the main branch and the day branches from origin. Objects only: no ref of the checkout moves."""
        listed = self.git("ls-remote", "--symref", "origin", "HEAD", "refs/heads/*", check=False)
        if listed.returncode:
            return False
        heads, default = {}, None
        for row in listed.stdout.decode("utf-8", "replace").splitlines():
            left, _, name = row.partition("\t")
            if left.startswith("ref: refs/heads/") and name == "HEAD":
                default = left[len("ref: refs/heads/"):]
            elif name.startswith("refs/heads/"):
                heads[name[len("refs/heads/"):]] = left
        if default not in heads:
            return False
        self.default, self.main = default, heads[default]
        self.days = {name[6:]: sha for name, sha in heads.items() if re.fullmatch(r"daily/\d{4}-\d\d-\d\d", name)}
        return self.fetch(default)

    def fetch(self, *branches):
        # No FETCH_HEAD either: another job's `git pull` may be between its fetch and its merge.
        return not self.git("fetch", "-q", "--no-tags", "--refmap=", "--no-write-fetch-head", "origin",
                            *(f"refs/heads/{b}" for b in branches), check=False).returncode

    def read(self, commit, path):
        done = self.git("cat-file", "blob", f"{commit}:{path}", check=False)
        return None if done.returncode else done.stdout.decode("utf-8", "surrogateescape")

    def within(self, commit, other):
        return not self.git("merge-base", "--is-ancestor", commit, other, check=False).returncode

    def commit(self, base, parents, path, text, message):
        """A commit of `base`'s files with one file changed, made in a scratch index."""
        blob = self.git("hash-object", "-w", "--stdin", stdin=text.encode("utf-8", "surrogateescape")).stdout.decode().strip()
        with tempfile.TemporaryDirectory() as folder:
            env = {"GIT_INDEX_FILE": str(Path(folder) / "index")}
            self.git("read-tree", base, env=env)
            self.git("update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", env=env)
            tree = self.git("write-tree", env=env).stdout.decode().strip()
        flags = [part for parent in parents for part in ("-p", parent)]
        return self.git("commit-tree", tree, *flags, "-m", message).stdout.decode().strip()

    def visibility(self):
        """private, public, internal or unknown, asked again before every push."""
        if not self.slug:
            return "unknown"
        try:
            data = gh(f"repos/{self.slug}")
        except GitHubError:
            return "unknown"
        if data.get("private") is not True:
            return "public" if data.get("private") is False else "unknown"
        return data.get("visibility") if data.get("visibility") in ("private", "internal") else "unknown"

    def push(self, commit, branch, allow):
        """True when pushed, False when someone else pushed first. Raises Stop when it must not or cannot be pushed."""
        seen = self.visibility()
        if seen != "private" and seen != allow:
            raise Stop({"public": "the repository is public",
                        "internal": "the repository is open to everyone in its organization",
                        "unknown": "it could not be checked that the repository is private"}[seen])
        # Through a remote that exists for this command only. A push to "origin", or in newer git to its address,
        # would move the checkout's own record of that branch.
        done = self.git("-c", "push.followTags=false", "-c", f"remote.devrelay-log.url={self.address}",
                        "push", "--porcelain", "devrelay-log", f"{commit}:refs/heads/{branch}", check=False)
        if not done.returncode:
            return True
        refused = re.search(r"^!\t[^\t]*\t(.*)$", done.stdout.decode("utf-8", "replace"), re.M)
        if refused:
            self.refused = redact(refused[1])
            return False
        raise Stop(f"the push failed: {redact(done.stderr.decode('utf-8', 'replace').strip())[:300]}")

    # the switch

    def is_on(self):
        """True or False from the main branch on origin. None when it cannot be reached and was never seen on."""
        if self.why:
            return False
        memory = self.kept / "on"
        if not self.refresh():
            return True if memory.exists() else None
        on = SWITCH_MARK in (self.read(self.main, SWITCH) or "")
        if on and not memory.exists():
            self.kept.mkdir(parents=True, exist_ok=True)
            memory.write_text("The daily log was on when origin was last read.\n", encoding="utf-8")
        elif not on and memory.exists():
            memory.unlink()
        return on

    # pull requests

    def pulls(self, day):
        """The day's pull requests, newest first, or None when GitHub cannot say."""
        if not self.slug:
            return None
        try:
            found = gh(f"repos/{self.slug}/pulls?head={self.slug.split('/')[0]}:daily/{day}&state=all&per_page=100")
        except GitHubError:
            return None
        return sorted((p for p in found if p["head"]["ref"] == f"daily/{day}"), key=lambda p: -p["number"])

    def state(self, day):
        """Where the day stands: open (still being written), merged or closed, with its branch tip and pull request."""
        path, tip = f"log/{day}.md", self.days.get(day)
        if tip and not self.fetch(f"daily/{day}"):
            raise Stop("the day's branch could not be fetched")
        pulls = self.pulls(day)
        newest = pulls[0] if pulls else None
        in_main = self.read(self.main, path)
        if newest and newest["state"] == "open" and tip:
            where = "open"
        elif newest and newest.get("merged_at"):
            # A commit that already builds on the merge is a new start of the same day.
            again = tip and tip != newest["head"]["sha"] and self.within(newest.get("merge_commit_sha") or "-", tip) \
                and not self.within(tip, self.main)
            where = "open" if again else "merged"
        elif newest and newest["state"] != "open":
            where = "closed"
        elif in_main is not None and (not tip or self.within(tip, self.main)):
            where = "merged"
        else:
            where = "open"
        text = in_main if where == "merged" or not tip else self.read(tip, path)
        pull = newest if newest and (where != "open" or newest["state"] == "open") else None
        return {"where": where, "tip": tip, "text": text, "pull": pull, "asked": pulls is not None}

    def open_pull(self, day):
        """Open the day's pull request, or find the one another writer just opened."""
        words = date_words(day)
        try:
            return gh("-X", "POST", f"repos/{self.slug}/pulls", "-f", f"title=Daily log · {words}",
                      "-f", f"head=daily/{day}", "-f", f"base={self.default}",
                      "-f", f"body=The control room's log of {words}, in `log/{day}.md`. It is written to until you merge it.")
        except GitHubError as error:
            found = [p for p in self.pulls(day) or [] if p["state"] == "open"]
            if found:
                return found[0]
            raise Stop(f"the day is pushed, but its pull request could not be opened: {error}") from error

    def open_days(self):
        """Every day with an open pull request in this repository, or None when GitHub cannot say."""
        found, page = set(), 1
        while self.slug:
            try:
                pulls = gh(f"repos/{self.slug}/pulls?state=open&per_page=100&page={page}")
            except GitHubError:
                return None
            found |= {p["head"]["ref"][6:] for p in pulls if p["head"]["ref"].startswith("daily/")
                      and ((p["head"].get("repo") or {}).get("full_name") or "").lower() == self.slug.lower()}
            if len(pulls) < 100:
                return found
            page += 1
        return None

    def unmerged(self, today):
        """Days before today that still wait for a merge, oldest first."""
        found, waiting = [], self.open_days() or set()
        for day in sorted(d for d in self.days if d < today):
            if day not in waiting and self.read(self.main, f"log/{day}.md") is not None:
                continue  # merged; its branch is kept, so this is most of them
            state = self.state(day)
            if state["where"] == "open":
                pull = state["pull"]
                found.append({"day": day, "number": pull and pull["number"], "url": pull["html_url"] if pull else self.link(day)})
        return found

    def link(self, day, merged=False):
        if not self.slug:
            return None
        branch = self.default if merged else f"daily/{day}"
        return f"https://github.com/{self.slug}/blob/{quote(branch)}/log/{day}.md"

    # entries that wait

    def keep(self, day, entries):
        self.kept.mkdir(parents=True, exist_ok=True)
        path = self.kept / f"{time.time_ns()}-{uuid.uuid4().hex[:8]}.json"
        half = path.with_suffix(".part")
        half.write_text(json.dumps({"day": day, "at": now(), "entries": entries}), encoding="utf-8")
        os.replace(half, path)
        return path

    def waiting(self, notes):
        """Entries not yet on GitHub, oldest first: [(file, day, entries, when)]. They were cleaned before they were kept."""
        found = []
        for path in sorted(self.kept.glob("*.json")) if self.kept.is_dir() else []:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                datetime.date.fromisoformat(data["day"])
                [(ids(e), render(e)) for e in data["entries"]]
                found.append((path, data["day"], data["entries"], int(data["at"])))
            except FileNotFoundError:
                continue  # another run on this computer has just added it
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                notes.append(f"Entries kept in {path} could not be read.")
        return found


# ---------- commands ----------

def log_entries(unmerged, today):
    """A Needs you line for every day that waits for a merge."""
    yesterday = (datetime.date.fromisoformat(today) - datetime.timedelta(days=1)).isoformat()
    for item in unmerged:
        whose = "yesterday's log" if item["day"] == yesterday else f"the log of {date_words(item['day'], year=item['day'][:4] != today[:4])}"
        entry = {"section": "Needs you", "lead": f"Merge {whose}:", "logDay": item["day"],
                 "title": f"pull request {item['number']}" if item["number"] else "no pull request yet"}
        if item["url"]:
            entry["url"] = item["url"]
        yield entry


def settle_merged(room, page, unmerged):
    """A day's log that was waiting this morning and is merged now has finished."""
    still = {"d" + item["day"].replace("-", "") for item in unmerged}
    for e in page.entries():
        days = {m for m in e["ids"] if m[0] == "d"}
        if e["section"] == "Needs you" and days and not days & still:
            digits = min(days)[1:]
            day = f"{digits[:4]}-{digits[4:6]}-{digits[6:]}"
            page.put({"section": "Finished", "title": f"Daily log of {date_words(day, year=False)}", "logDay": day,
                      "detail": "closed without merging" if room.read(room.main, f"log/{day}.md") is None else "merged"}, now())


def record(room, day, batches, today, allow, notes, morning=False, due=None):
    """Put the batches, [(entries, when, late)], in the day's file on GitHub.

    `due` is what `from_due` gave, for today's file. Its lines are not kept for later: the next check says them anew.

    Returns (pull request or None, None), or (None, state) when the day is over and the entries belong in today's file.
    """
    branch, path = f"daily/{day}", f"log/{day}.md"
    for attempt in range(RETRIES + 1):
        if attempt:
            time.sleep(random.uniform(0.1, 0.6) * attempt)
        if not room.refresh():
            raise Stop("the repository on GitHub could not be reached")
        if SWITCH_MARK not in (room.read(room.main, SWITCH) or ""):
            raise Stop("the daily log was turned off")
        state = room.state(day)
        if state["where"] != "open" and day != today:
            return None, state
        if state["where"] == "closed":
            raise Stop("today's pull request was closed without merging, so the entries wait for tomorrow's file")
        before = state["text"]
        page = DayFile(before, day)
        if day == today:
            unmerged = room.unmerged(today)
            settle_merged(room, page, unmerged)
            page.put_all([(list(log_entries(unmerged, today)), now(), False)] if morning else [])
        page.put_all(batches)
        coming, at = due if day == today else None, now()
        if coming:
            page.coming_up(coming, today, at)
        page.name_people(room.writer)
        if page.text() != before:
            again = state["where"] == "merged"
            base = room.main if again or not state["tip"] else state["tip"]
            parents = [*([state["tip"]] if state["tip"] else []), *([room.main] if again or not state["tip"] else [])]
            commit = room.commit(base, parents, path, page.text(), f"docs: daily log for {day}")
            if not room.push(commit, branch, allow):
                continue
            # Someone may have merged the day, or started it again, while this was being pushed.
            if not room.refresh():
                raise Stop("the day was pushed, but GitHub could not be reached to check it")
            state = room.state(day)
            if state["where"] == "closed" or \
                    not DayFile(state["text"], day).holds(batches, room.writer, coming, today, at):
                continue
        if state["where"] == "open" and not state["pull"]:
            if not state["asked"]:
                notes.append(f"{day} is pushed, but GitHub could not be asked about its pull request, so none was opened.")
                return {}, None
            state["pull"] = room.open_pull(day)
        return state["pull"] or {}, None
    raise Stop(f"GitHub refused the day after {RETRIES} more tries: {room.refused or 'someone else wrote to it each time'}")


def late(entries, day, state):
    """Entries for a day that is over, for today's file, without those the day's own file already has."""
    page = DayFile(state["text"], day)

    def there(entry):
        marks, section = ids(entry), entry["section"]
        return page.typed(section, entry.get("url")) or any(
            e["section"] == section and (marks <= e["ids"] or same(e["ids"], section, marks, section)) for e in page.entries())

    return [{**e, "lateFrom": e.get("lateFrom") or day} for e in entries if not there(e)]


def write(room, args, notes):
    room.on = room.is_on()
    out = {"on": room.on, "written": [], "link": None, "unmerged": [], "kept": 0, "why": None, "notes": notes}
    if not out["on"]:
        out["why"] = room.why or ("the main branch on GitHub could not be read" if out["on"] is None else "the daily log is off")
        return out
    room.writer = args.who
    raw = []
    if args.devlog:
        raw += from_devlog(load(args.devlog), args.day)
    if args.entries:
        listed = load(args.entries)
        if not isinstance(listed, list):
            raise Stop("The entries must be a JSON list. Nothing was written.")
        raw += listed
    try:
        due = from_due(load(args.due), args.today, args.who, notes) if args.due else None
    except (AttributeError, KeyError, TypeError, ValueError) as error:  # a field is missing or is not what it should be
        raise Stop("The due check is not what due.py prints. Nothing was written.") from error
    fresh = []
    for item in raw:
        try:
            fresh.append(clean_entry(item, args.who, notes))
        except ValueError as error:
            notes.append(f"Left out: {error}.")
    if fresh:
        room.keep(args.day, fresh)  # before anything can fail

    groups = {}
    for path, day, entries, at in room.waiting(notes):
        groups.setdefault(day, []).append((path, entries, at, False))
    todays = groups.pop(args.today, [])

    def save(day, files, morning=False):
        """Write one day. Returns its state when the day is over, and its entries still need a place."""
        covered = day == args.day  # a yes was for one day's file, also when that day is over and its entries move on
        try:
            pull, ended = record(room, day, [batch[1:] for batch in files], args.today, args.allow if covered else None,
                                 notes, morning, due)
        except Stop as error:
            other = "" if covered or not args.allow else f" (this is about {day}; --allow covered only {args.day})"
            out["why"] = out["why"] or f"{error}{other}"
            return None
        if ended:
            return ended
        out["written"].append({"day": day, "link": room.link(day, merged=bool(pull.get("merged_at"))),
                               "pull": pull.get("html_url")})
        for path, *_ in files:
            path.unlink(missing_ok=True)
        return None

    over = []
    for day in sorted(groups):
        ended = save(day, groups[day])
        for path, entries, at, _ in groups[day] if ended else []:
            entries = late(entries, day, ended)
            if entries:
                over.append((path, entries, at, True))
            else:
                path.unlink(missing_ok=True)
    if over or todays or args.morning or due:
        save(args.today, over + todays, args.morning)
    out["link"] = next((w["link"] for w in out["written"] if w["day"] == args.today), None)
    out["kept"] = sum(len(entries) for _, _, entries, _ in room.waiting([]))
    out["unmerged"] = list_unmerged(room, args.today, notes)
    return out


def list_unmerged(room, today, notes):
    try:
        return room.unmerged(today) if room.main else []
    except Stop as error:
        notes.append(f"The days that wait for a merge could not be listed: {error}.")
        return []


def status(room, args, notes):
    on = room.is_on()
    out = {"on": on, "why": room.why or ("the main branch on GitHub could not be read" if on is None else None)}
    if on:
        out.update(visibility=room.visibility(), unmerged=list_unmerged(room, args.today, notes),
                   kept=sum(len(entries) for _, _, entries, _ in room.waiting(notes)), notes=notes)
    return out


def turn_on(room, args, notes):
    if room.why:
        raise Stop(f"The log needs the control room to have its own private GitHub repository: {room.why}.")
    for attempt in range(RETRIES + 1):
        if not room.refresh():
            raise Stop("The main branch on GitHub could not be read. Nothing was changed.")
        now = room.read(room.main, SWITCH)
        if now is not None:
            if SWITCH_MARK in now:
                return {"on": True, "why": "it was already on", "notes": notes}
            raise Stop(f"{SWITCH} is already there and is not this log's. Nothing was changed.")
        commit = room.commit(room.main, [room.main], SWITCH, README, "docs: turn on the daily log")
        try:
            if room.push(commit, room.default, args.allow):
                return {"on": room.is_on(), "why": None, "notes": notes,
                        "link": f"https://github.com/{room.slug}/blob/{quote(room.default)}/{SWITCH}" if room.slug else None}
        except Stop as error:
            raise Stop(f"The log was not turned on: {error}.") from error
    raise Stop(f"The log was not turned on: {room.default} refused the commit: {room.refused}")


def load(path):
    try:
        return json.loads(sys.stdin.read() if path == "-" else Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Stop(f"{path} could not be read as JSON. Nothing was written.") from error


def a_day(value):
    try:
        if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
            return datetime.date.fromisoformat(value).isoformat()
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("give a date as YYYY-MM-DD")


def main(argv=None):
    parser = argparse.ArgumentParser(description="The control room's daily log.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("status", "on", "write"):
        sub = commands.add_parser(name)
        sub.add_argument("--repo", required=True, help="the control room's folder")
        if name != "on":
            sub.add_argument("--today", required=True, type=a_day, help="the developer's date")
        if name != "status":
            sub.add_argument("--allow", choices=("public", "internal", "unknown"),
                             help="only after the developer was told this about the repository and said yes")
        if name == "write":
            sub.add_argument("--day", type=a_day, help="the day the entries belong to; today unless given")
            sub.add_argument("--entries", help="a JSON list of entries, or - for standard input")
            sub.add_argument("--devlog", help="the list the devlog skill collected for that day")
            sub.add_argument("--due", help="what due.py printed today, for the Coming up lines")
            sub.add_argument("--who", help="whose work it is, where an entry does not say")
            sub.add_argument("--morning", action="store_true", help="start today's file and list the days that wait for a merge")
    args = parser.parse_args(argv)
    if args.command == "write":
        args.day = args.day or args.today
        if args.day > args.today:
            parser.error("--day is after --today")
    notes, room = [], None
    try:
        room = Room(args.repo)
        out = {"status": status, "on": turn_on, "write": write}[args.command](room, args, notes)
    except Stop as error:
        out = {"on": getattr(room, "on", None), "why": str(error), "notes": notes}
        print(json.dumps(out, indent=2, ensure_ascii=False))
        return 1
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 1 if out.get("on") and out.get("why") and args.command == "write" else 0


if __name__ == "__main__":
    sys.exit(main())
