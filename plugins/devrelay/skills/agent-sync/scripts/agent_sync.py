#!/usr/bin/env python3
"""Back up, share and restore coding-agent settings. Python standard library and git only.

backup and share copy an allow list out of the agent folders; restore previews first and
writes only for the commit that was previewed. The skills agent-sync and agent-restore use it.
"""
import argparse
import datetime
import fnmatch
import getpass
import hashlib
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unicodedata
import urllib.error
import urllib.request
from pathlib import Path

try:
    import tomllib
except ImportError:  # Python 3.9 and 3.10
    tomllib = None

MARKER = ".agent-sync.json"
SKILL_LIST = "SKILLS.md"  # a backup's list of skills: for reading, never restored
MY_SKILLS = "reference/my-skills.md"  # Agent Skill Manager's list, under Claude Code's folder: backed up, never shared

# What is saved, per agent. Nothing outside these lists is ever read.
AGENTS = {
    "claude": {"files": ["settings.json", "CLAUDE.md", "AGENTS.md", "keybindings.json"],
               "dirs": ["rules", "commands", "skills", "hooks", "agents", "output-styles", "scripts", "reference"]},
    "codex": {"files": ["config.toml", "AGENTS.md", "AGENTS.override.md", "hooks.json"],
              "dirs": ["rules", "skills", "hooks", "agents", "prompts"]},
    "agents": {"files": [".skill-lock.json"], "dirs": ["skills"]},
    # The import folder holds what the developer exported by hand: text and skills only.
    "chatgpt": {"files": ["*.md", "*.txt"], "dirs": ["skills", "instructions", "gpts", "prompts"]},
}
# Never saved and never restored, even inside a listed folder.
NEVER_DIRS = {".git", ".system", ".trash", "node_modules", "__pycache__", ".venv"}
NEVER_FILES = ["auth.json", ".claude.json", ".credentials*", "credentials*.json", ".env", ".env.*", "*.env",
               "*.pem", "*.key", "*.p12", "*.pfx", "id_rsa*", "id_ed25519*", ".netrc", ".npmrc", ".pypirc",
               "*.sqlite*", "*.jsonl", "*.pyc", "*.bak", "*.swp", ".DS_Store", "conversations*.json",
               "chat.html", "user.json", "memor*.json"]
BY_HAND = ["sign-ins and API keys", "plugins (settings.json lists them)", "MCP servers kept in ~/.claude.json",
           "settings.local.json", "sessions, history and memories"]

# Pattern matching cannot catch every secret; the allow list above is the other half of the defence.
TOKENS = (
    rb"(?<![a-z0-9_-])sk-[a-z0-9_-]{16,}|sk_live_[a-z0-9]{16,}|gh[pousr]_[a-z0-9]{20,}|github_pat_[a-z0-9_]{20,}"
    rb"|glpat-[a-z0-9_-]{20,}|AKIA[0-9a-z]{16}|AIza[0-9a-z_-]{30,}|xox[abprs]-[0-9a-z-]{10,}")
# also a password in an address, when neither part could be shell syntax
TOKEN = re.compile(rb"(?i)" + TOKENS + rb"|(?<=://)[a-z0-9._~%+,=!^-]*:[a-z0-9._~%+,=!^:-]+(?=@)")
SECRET = re.compile(
    rb"(?i)" + TOKENS +
    rb"|hooks\.slack\.com/services/[a-z0-9/]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    rb"|eyJ[a-z0-9_-]{10,}\.eyJ[a-z0-9_-]{10,}\.[a-z0-9_-]{10,}|bearer\s+(?=[a-z_-]*[0-9])[a-z0-9_-]{24,}"
    rb"|://[^/\s:@'\"$<{]+:(?!password@|pass@)[^/\s:@'\"$<{*]{8,}@"
    # an assigned value: 12 or more key characters with a letter and a digit, not code such as a.b() or $VAR
    rb"|(?:secret|token|passw(?:or)?d|api[_-]?key|credential)[a-z0-9_-]*[\"']?[ \t]*[:=][ \t]*[\"']?"
    rb"(?=[a-z+/=_-]*[0-9])(?=[0-9+/=_-]*[a-z])[a-z0-9+/=_-]{12,}(?![a-z0-9+/=_.(\[-])")
MACHINE = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
RUNS = (".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".cjs", ".ts", ".rb", ".pl", ".ps1", ".bat", ".cmd")
RUN_KEYS = {"command", "apiKeyHelper", "awsAuthRefresh", "awsCredentialExport", "otelHeadersHelper"}


class Stop(Exception):
    pass


# ---------- places ----------

def config():
    try:
        return json.loads((Path.home() / MARKER).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def roots(chatgpt=None):
    home = Path.home()
    folder = chatgpt or os.environ.get("AGENT_SYNC_CHATGPT") or config().get("chatgpt") or home / "agent-sync/chatgpt"
    return {"claude": Path(os.environ.get("CLAUDE_CONFIG_DIR") or home / ".claude").expanduser(),
            "codex": Path(os.environ.get("CODEX_HOME") or home / ".codex").expanduser(),
            "agents": home / ".agents",
            "chatgpt": Path(folder).expanduser()}


def never(name):
    return any(fnmatch.fnmatch(name.lower(), pattern.lower()) for pattern in NEVER_FILES)


def listed(agent, rel):
    """Whether the allow list covers this path. Also guards what a restored repo may write."""
    parts = rel.split("/")
    if agent not in AGENTS or any(p in ("", ".", "..") or "\\" in p or ":" in p for p in parts):
        return False
    if any(p.lower() in NEVER_DIRS for p in parts[:-1]) or never(parts[-1]):
        return False
    spec = AGENTS[agent]
    if len(parts) == 1:
        return any(fnmatch.fnmatchcase(rel, pattern) for pattern in spec["files"])
    return parts[0] in spec["dirs"]


def flagged_line(data):
    """The line number of something that looks like a secret, or None."""
    for text in (data, data.replace(b"\0", b"")):  # the second reading sees through UTF-16
        found = SECRET.search(text)
        if found:
            return text.count(bytes([10]), 0, found.start()) + 1
    return None


def walk(folder, seen=()):
    """Files under a folder, following links once so a loop ends."""
    real = os.path.realpath(folder)
    if real in seen:
        return
    try:
        entries = sorted(os.scandir(folder), key=lambda e: e.name)
    except OSError:
        return
    for entry in entries:
        if entry.is_dir():
            if entry.name.lower() not in NEVER_DIRS:
                yield from walk(entry.path, (*seen, real))
        else:
            yield Path(entry.path)


# ---------- skills ----------

def synced(places, agent, rel):
    """Whether this path is, or leads into, a skill synced from the claude.ai account. Those are never copied."""
    if agent == "claude" and rel.lower().startswith("skills/synced/"):
        return True
    folder = os.path.realpath(places["claude"] / "skills/synced")
    return os.path.realpath(places[agent] / rel).startswith(folder + os.sep)


def outermost(folders):
    """The folders that are not inside another of them, so a skill's own parts are not counted as skills."""
    return {f for f in folders if not any(f.startswith(other + "/") for other in folders)}


def split_synced(files, wanted):
    """Take account-synced skills out of wanted. Returns their folders, and the folders that are copies of them.

    Before they were skipped, a link to one was saved as ordinary files under the link's name, so in a source that
    still holds synced skills a skill with exactly the same files is one of those. Only a whole skill counts: a
    matching folder inside another skill is part of that skill, which would break without it.
    """
    def skill_folders(names):
        return {n.rsplit("/", 1)[0] for n in names if n.lower().endswith("/skill.md") and n.count("/") >= 3}

    def contents(folder):
        return {n[len(folder):]: data for n, (data, _) in files.items() if n.startswith(folder + "/")}

    stored = [n for n in wanted if n.lower().startswith("claude/skills/synced/")]
    account = skill_folders(stored)
    originals = [contents(folder) for folder in account]
    for name in stored:
        del wanted[name]
    copies = {folder for folder in outermost(skill_folders(wanted)) if contents(folder) in originals}
    for name in [n for n in wanted if any(n.startswith(folder + "/") for folder in copies)]:
        del wanted[name]
    return outermost(account), sorted(copies)


def find_skills(places):
    """[(agent, name, folder on disk, synced)] for every folder under an agent's skills that holds a SKILL.md."""
    found = []
    for agent in AGENTS:
        root = places[agent]
        for path in walk(root / "skills"):
            parts = path.relative_to(root).parts
            if path.name.lower() != "skill.md" or len(parts) < 3:
                continue
            account = synced(places, agent, "/".join(parts))
            name = parts[-2] if account else "/".join(parts[1:-1])  # the account's folders are only ids
            found.append((agent, name, Path(os.path.realpath(path.parent)).as_posix(), account))
    return sorted(found)


def synced_count(skills):
    return len(outermost({folder for _, _, folder, account in skills if account}))


def install_sources(places):
    """{skill folder on disk: where it was installed from}, as far as the install record says."""
    try:
        records = json.loads((places["agents"] / ".skill-lock.json").read_text(encoding="utf-8-sig"))["skills"]
        records = records.items()
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}
    found = {}
    for name, record in records:
        source = record.get("source") or record.get("sourceUrl") if isinstance(record, dict) else None
        if isinstance(source, str):
            # keyed by the folder on disk, so a link from another agent's skills has the same source
            folder = Path(os.path.realpath(places["agents"] / "skills" / name)).as_posix()
            hidden = flagged_line(source.encode("utf-8", "replace"))
            found[folder] = "hidden, it looks like a secret" if hidden else redact(source)
    return found


def skill_list(places, skills):
    """The readable list kept in a backup. No dates, so an unchanged computer adds no commit."""
    def cell(text):
        return (text if text.isprintable() else repr(text)).replace("|", "\\|")

    sources = install_sources(places)
    rows = [f"| {cell(name)} | {agent}/skills | {cell(sources.get(folder, ''))} | {'yes' if account else ''} |"
            for agent, name, folder, account in skills]
    text = ["# Skills on this computer", "",
            "For reading only: a restore installs nothing from this list. A synced skill comes from the",
            "claude.ai account. Its files are not in the backup, and it returns when you sign in.", "",
            "| Skill | Folder | Source | Synced |", "| --- | --- | --- | --- |", *rows, ""]
    return "\n".join(text).encode("utf-8", "replace")


def collect(places):
    """Return ({repo path: (bytes, executable)}, [left out, one line each, never a value])."""
    files, left = {}, []
    for agent, spec in AGENTS.items():
        root = places[agent]
        if not root.is_dir():
            continue
        candidates = [p for p in sorted(root.iterdir()) if not p.is_dir()]
        for name in spec["dirs"]:
            if (root / name).is_dir():
                candidates += walk(root / name)
        for path in candidates:
            rel = path.relative_to(root).as_posix()
            if not listed(agent, rel) or synced(places, agent, rel):
                continue
            where = f"{agent}/{rel}"
            if never(Path(os.path.realpath(path)).name):
                left.append(f"{where} (links to a file that is never saved)")
                continue
            try:
                data = path.read_bytes()
                executable = os.name != "nt" and bool(path.stat().st_mode & 0o100)
            except OSError:
                left.append(f"{where} (could not be read)")
                continue
            found = flagged_line(data)
            if found:
                left.append(f"{where} (line {found} looks like a secret)")
                continue
            files[where] = (data, executable)
    return files, left


def show(title, items):
    if items:
        print(f"{title}:")
        for item in items:  # escaped, so a file name cannot rewrite the terminal
            print(f"  {item if item.isprintable() else repr(item)}")


# ---------- git ----------

def git(repo, *args, data=None, check=True, env=None):
    done = subprocess.run(["git", "-C", str(repo), *args], input=data, capture_output=True,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0", **(env or {})})
    if check and done.returncode:
        raise Stop(f"git {args[0]} failed: {redact(done.stderr.decode(errors='replace').strip())}")
    return done


def line(repo, *args):
    done = git(repo, *args, check=False)
    return done.stdout.decode(errors="replace").strip() if done.returncode == 0 else ""


def redact(text):
    return re.sub(r"(//)[^/\s?#'\"]*@", r"\1***@", text)


def public(url):
    """True: anyone can read it. False: they cannot. None: could not tell."""
    if url.startswith("git://"):
        return True  # that protocol has no sign-in
    web = re.match(r"(https?)://(?:[^/@]*@)?([^/]+)/(.+)", url)
    match = web or (re.match(r"(ssh)://(?:[^/@]*@)?([^/:]+)(?::\d+)?/(.+)", url)
                    or re.match(r"(?:[^/@]+@)?()([^/:]{2,}):(?!//)(.+)", url))
    if not match or url.startswith("file:"):
        return False  # a local folder
    # an ssh port says nothing about where the web side listens
    scheme, host, path = "http" if match[1] == "http" else "https", match[2], match[3].rstrip("/")
    path = path if path.endswith(".git") else path + ".git"
    request = urllib.request.Request(f"{scheme}://{host}/{path}/info/refs?service=git-upload-pack",
                                     headers={"User-Agent": "git/agent-sync"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            return "git-upload-pack" in response.headers.get("Content-Type", "")
    except urllib.error.HTTPError as error:
        return False if error.code in (401, 403, 404) else None
    except (OSError, ValueError):
        return None


# ---------- backup ----------

def slug(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:63]


def machine_name(repo, given):
    claimed = line(repo, "config", "--get", "agent-sync.branch")
    name = given or config().get("machine") or claimed[len("machines/"):] or slug(socket.gethostname().split(".")[0])
    if not MACHINE.fullmatch(name):
        raise Stop(f"Invalid machine name '{name}'. Use lowercase letters, digits and hyphens with --machine.")
    return name


def open_backup(path):
    repo = Path(path).expanduser()
    if not repo.exists() or (repo.is_dir() and not any(repo.iterdir())):
        repo.mkdir(parents=True, exist_ok=True)
        git(repo, "init", "-q")
    if not line(repo, "rev-parse", "--git-dir"):
        raise Stop(f"{repo} is not a git repository. Give an empty folder or your private backup repo.")
    if not line(repo, "config", "--get", "agent-sync.branch") and not line(
            repo, "for-each-ref", "refs/heads/machines", "refs/remotes/origin/machines"):
        other = [n for n in line(repo, "ls-tree", "--name-only", "HEAD").splitlines()
                 if not re.match(r"(?i)(readme|license|\.gitignore|\.gitattributes)", n)]
        if other:
            raise Stop(f"{repo} already holds other files. Use a repository made only for this backup.")
    return repo


def commit(repo, ref, files, message):
    """Write the files as one commit without touching any working folder. Returns False if nothing changed."""
    who = f"{line(repo, 'config', 'user.name') or 'agent-sync'} <{line(repo, 'config', 'user.email') or 'agent-sync@localhost'}>"
    now = int(datetime.datetime.now(datetime.timezone.utc).timestamp())
    parent = line(repo, "rev-parse", "-q", "--verify", ref)
    text = message.encode()
    stream = [b"commit refs/agent-sync/new\ncommitter %s %d +0000\ndata %d\n%s\n" % (who.encode(), now, len(text), text)]
    if parent:
        stream.append(f"from {parent}\n".encode())
    stream.append(b"deleteall\n")
    for name, (data, executable) in sorted(files.items()):
        quoted = '"' + name.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
        mode = "100755" if executable else "100644"
        header = f"M {mode} inline {quoted}\ndata {len(data)}\n"  # a file name need not be valid UTF-8
        stream.append(header.encode("utf-8", "surrogateescape") + data + b"\n")
    git(repo, "fast-import", "--quiet", "--force", data=b"".join(stream))
    new = line(repo, "rev-parse", "refs/agent-sync/new")
    changed = not parent or line(repo, "rev-parse", f"{new}^{{tree}}") != line(repo, "rev-parse", f"{parent}^{{tree}}")
    if changed:
        git(repo, "update-ref", ref, new)
    git(repo, "update-ref", "-d", "refs/agent-sync/new")
    return changed


def backup(args):
    places = roots(args.chatgpt)
    files, left = collect(places)
    skills = find_skills(places)
    if not files and not skills:
        raise Stop("Nothing to save: no listed file was found in any agent folder.")
    count = len(files)
    if skills:
        files[SKILL_LIST] = (skill_list(places, skills), False)
    account = synced_count(skills)
    skipped = (f"Skipped: {account} account-synced skill(s). Their files are not saved: they return when you sign "
               f"in to claude.ai. {SKILL_LIST} names them.") if account else ""
    if args.dry_run:
        show("Would save", sorted(files))
        if skipped:
            print(skipped)
        show("Left out, add back by hand", left)
        show("Never saved", BY_HAND)
        return
    path = args.repo or config().get("repo")
    if not path:
        raise Stop(f"No backup repo. Pass --repo, or set \"repo\" in ~/{MARKER}.")
    repo = open_backup(path)
    name = machine_name(repo, args.machine)
    branch = f"machines/{name}"
    ref = f"refs/heads/{branch}"
    urls = line(repo, "remote", "get-url", "--push", "--all", "origin").splitlines()
    for url in urls:
        visible = public(url)
        if visible:
            raise Stop(f"{redact(url)} is public. A backup is never pushed to a public repository. Nothing was saved.")
        if visible is None:
            print(f"Warning: could not check whether {redact(url)} is private. Check that it is.")
    if urls:
        if git(repo, "fetch", "-q", "origin", check=False).returncode:
            print("Could not fetch origin; continuing with local copies.")
    remote = line(repo, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{branch}")
    if line(repo, "config", "--get", "agent-sync.branch") != branch and (remote or line(repo, "rev-parse", "-q", "--verify", ref)):
        raise Stop(f"{branch} already exists and this clone did not make it: another machine may use the name "
                   f"'{name}'. Pass --machine with another name. If this clone is that machine, run: "
                   f"git -C \"{repo}\" config agent-sync.branch {branch}")
    if remote and not line(repo, "rev-parse", "-q", "--verify", ref):
        git(repo, "update-ref", ref, remote)
    if line(repo, "symbolic-ref", "-q", "HEAD") == ref and line(repo, "rev-parse", "-q", "--verify", ref):
        # the branch is written without checking it out, so step off it first
        if line(repo, "rev-parse", "--is-bare-repository") != "true":
            if line(repo, "status", "--porcelain"):
                raise Stop(f"{repo} has {branch} checked out with changes in it. Switch to another branch first.")
            git(repo, "checkout", "-q", "--detach")
    git(repo, "config", "agent-sync.branch", branch)
    marker = {"kind": "backup", "machine": name, "os": platform.system()}
    files[MARKER] = ((json.dumps(marker, indent=2) + "\n").encode(), False)
    changed = commit(repo, ref, files, f"backup: {name} agent settings")
    print(f"Repo: {repo}\nBranch: {branch}\nSaved: {count} files")
    print(f"Commit: {line(repo, 'rev-parse', '--short', ref) if changed else 'none, no changes'}")
    if not urls:
        print("Pushed: no, the repo has no remote")
    elif git(repo, "push", "-q", "origin", f"{ref}:{ref}", check=False).returncode:
        raise Stop(f"Push of {branch} failed or was rejected. Nothing was rewritten. If another machine backs up "
                   f"as '{name}', give one of them another --machine name.")
    else:
        print("Pushed: yes")
    if skills:
        print(f"Skill list: {SKILL_LIST}, {len(skills)} entries")
    if skipped:
        print(skipped)
    show("Left out, add back by hand", left)
    show("Never saved", BY_HAND)


# ---------- share ----------

def personal(extra):
    """Words that identify this person, longest first."""
    words = set(extra)
    for key in ("user.name", "user.email"):
        value = line(Path.home(), "config", "--get", key)
        if value:
            words.add(value)
            words.update(value.split("@")[:1] if "@" in value else value.split())
    try:
        words.add(getpass.getuser())
    except (KeyError, OSError):
        pass
    words.add(Path.home().name)
    return sorted((w for w in words if len(w) >= 3 and w.lower() not in {"user", "root", "admin", "the", "claude", "codex", "agent", "agents"}),
                  key=len, reverse=True)


def scrubber(words):
    home = Path.home()
    homes = sorted({str(home), home.as_posix(), str(home).replace("\\", "\\\\"), os.path.realpath(home)},
                   key=len, reverse=True)

    def scrub(text):
        for value in homes:
            if len(value) > 3:
                text = text.replace(value, "~")
        text = re.sub(r"(?i)(?:/Users/|/home/|[a-z]:(?:\\\\|\\|/)Users(?:\\\\|\\|/))(?!Shared\b)[\w.-]+", "~", text)
        text = re.sub(r"[\w.+-]+@(?!example\.)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}", "you@example.com", text)
        for word in words:
            text = re.sub(rf"(?i)(?<![A-Za-z0-9]){re.escape(word)}(?![A-Za-z0-9])", "you", text)
        return text

    return scrub


def clean_shared(files, words):
    """The files without personal settings, paths, names and email addresses."""
    scrub = scrubber(words)

    def rename(name):  # the agent and listed folder names must survive, or nothing can be restored
        parts = name.split("/")
        keep = 1 if parts[0] == "chatgpt" and len(parts) == 2 else 2
        clean = parts[:keep] + [scrub(p) for p in parts[keep:]]
        if len(parts) > keep:  # an address in a file name must not swallow the extension
            ext = os.path.splitext(parts[-1])[1]
            # the whole name was scrubbed; put back only an extension that holds nothing personal
            if ext == scrub(ext) and not clean[-1].endswith(ext):
                clean[-1] += ext
        return "/".join(clean)

    out, dropped = {}, []
    for name, (data, executable) in files.items():
        try:
            if b"\0" in data:
                raise UnicodeError
            text = data.decode("utf-8-sig")
        except UnicodeError:
            dropped.append(f"{name} (not UTF-8 text, so it cannot be cleaned)")
            continue
        if name in ("claude/settings.json", "codex/hooks.json"):
            try:
                value = json.loads(text)
                for key in ("permissions", "autoMode", "env", "pluginConfigs", "enabledPlugins",
                            "extraKnownMarketplaces"):
                    value.pop(key, None)
                text = json.dumps(value, indent=2) + "\n"
            except (ValueError, AttributeError):
                dropped.append(f"{name} (not valid JSON)")
                continue
        if name == "codex/config.toml":
            # these name this person's folders, private marketplaces and values
            text = "".join(row for head, row in toml_statements(text)
                           if not private_table(head) and not private_statement(head, row))
        out[rename(name)] = (scrub(text).encode("utf-8"), executable)
    return out, dropped


README = """# A shared coding-agent setup

This is a copy of someone's setup for coding agents: instructions, skills and settings.
Personal settings, plugins, sign-ins and history were removed. Read it before you use it: some
files are programs that run on your computer.

## What is in it

{contents}

## How to use it

1. Install your coding agent (for example Claude Code or Codex) and sign in.
2. Install the DevRelay skills from https://github.com/shawn-sandy/devrelay-agent
3. Ask your agent: "use agent-restore on <the address of this repository>"
4. Read the preview. Nothing is changed until you say yes.

You do not need to be a developer: you only have to ask, read and answer.
"""


def share(args):
    out = Path(args.out).expanduser().resolve()
    mine = args.repo or config().get("repo")
    if mine:
        private = Path(mine).expanduser().resolve()
        if out == private or private in out.parents or out in private.parents:
            raise Stop("The shared copy needs its own folder, apart from the private backup.")
    previous = []
    if out.exists() and any(out.iterdir()):
        try:
            marker = json.loads((out / MARKER).read_text(encoding="utf-8"))
            previous = marker["files"] if marker["kind"] == "share" else None
        except (OSError, ValueError, KeyError):
            previous = None
        if previous is None:
            raise Stop(f"{out} is not empty and is not an earlier shared copy.")
    if args.push:
        if args.name:
            raise Stop("--name only works while the copy is written. Write it again with --name, read it, then push.")
        return push_share(out, args)
    places = roots(args.chatgpt)
    account = synced_count(find_skills(places))  # the skill list itself is not shared: it can name private skills
    files, left = collect(places)
    # The list can name private skills, so neither it nor a link to it is shared.
    own = places["claude"] / MY_SKILLS
    held = local_list(places)

    def links_to_list(name):
        root, _, rest = name.partition("/")
        path = places[root] / rest
        # samefile, not the spelled path: a link can differ in case where the filesystem ignores it.
        return own.exists() and path.exists() and path.samefile(own)

    files = {name: value for name, value in files.items()
             if not holds_list(name, value[0], held) and not links_to_list(name)}
    files, dropped = clean_shared(files, personal(args.name or []))
    if not files:
        raise Stop("Nothing to share.")
    out.mkdir(parents=True, exist_ok=True)
    if not (out / ".git").is_dir():
        git(out, "init", "-q")
        git(out, "symbolic-ref", "HEAD", "refs/heads/main")
    for name in previous:
        target = out / name
        if name not in files and out in target.resolve().parents and target.is_file():
            target.unlink()
    for name in [*files, "README.md", MARKER]:
        if out not in (out / name).resolve().parents:
            raise Stop(f"{out / name} leads outside the shared folder. Remove that link first.")
    for name, (data, executable) in files.items():
        target = out / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        target.chmod(0o755 if executable else 0o644)
    groups = sorted({"/".join(n.split("/")[:2]) for n in files})
    (out / "README.md").write_text(README.format(contents="\n".join(f"- `{g}`" for g in groups)), encoding="utf-8",
                                  errors="replace")
    marker = {"kind": "share", "os": platform.system(), "files": sorted(files)}
    (out / MARKER).write_text(json.dumps(marker, indent=2) + "\n", encoding="utf-8")
    git(out, "read-tree", "--empty")
    names = "\0".join([*files, "README.md", MARKER]).encode("utf-8", "surrogateescape")
    git(out, "-c", "core.autocrlf=false", "--literal-pathspecs", "add", "-f", "--pathspec-from-file=-",
        "--pathspec-file-nul", data=names)
    commit_share(out)
    git(out, "update-ref", WRITTEN, "refs/heads/main^{tree}")
    print(f"Shared copy: {out} ({len(files)} files)")
    if account:
        print(f"Skipped: {account} account-synced skill(s). Skills from your claude.ai account are not shared.")
    show("Left out", left + dropped)
    print("Read every file before you share it: project, company and other private words are not detected.")
    print("Not pushed.")


WRITTEN = "refs/agent-sync/written"


def commit_share(out, pushed_ref=None):
    """Put the index on main as one commit on top of what that address already has, never on anything unsent."""
    tree = line(out, "write-tree")
    pushed = line(out, "rev-parse", "-q", "--verify", pushed_ref) if pushed_ref else ""
    if pushed and line(out, "rev-parse", f"{pushed}^{{tree}}") == tree:
        git(out, "update-ref", "refs/heads/main", pushed)
        return
    anyone = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER")
              for key, value in (("NAME", "agent-sync"), ("EMAIL", "agent-sync@localhost"))}
    parent = ["-p", pushed] if pushed else []
    new = git(out, "-c", "commit.gpgsign=false", "commit-tree", tree, *parent, "-m", "shared agent setup",
              env=anyone).stdout.decode().strip()
    git(out, "update-ref", "refs/heads/main", new)


def holds_list(name, data, held=b""):
    """Whether a file is Agent Skill Manager's list, under its own name or another: a restore writes a link to it as a file.

    held is this computer's list, which may have been edited past recognising.
    """
    return name.lower() == f"claude/{MY_SKILLS}" or (bool(held) and data == held) or (
        data.startswith(b"# My skills and plugins") and any(
            b"```json " + fence in data for fence in (b"agent-skill-manager", b"your-skills")))


def local_list(places):
    path = places["claude"] / MY_SKILLS
    return path.read_bytes() if path.is_file() else b""


def push_share(out, args):
    """Push the copy as it was reviewed. Nothing is built again."""
    if not (out / ".git").is_dir() or not (out / MARKER).is_file():
        raise Stop(f"{out} holds no shared copy yet. Run share without --push first.")
    if not line(out, "rev-parse", "-q", "--verify", WRITTEN):
        raise Stop(f"{out} has no record of what was written. Run share without --push again, then read it.")
    git(out, "-c", "core.autocrlf=false", "add", "-u")
    # A copy written before the list was left out can still hold it.
    held = local_list(roots(args.chatgpt))
    for name in map(os.fsdecode, git(out, "ls-files", "-z").stdout.split(b"\0")):
        if name and (out / name).is_file() and holds_list(name, (out / name).read_bytes(), held):
            raise Stop(f"{name} holds your skills list. Run share without --push to write the copy again.")
    show("Not included, not part of the copy", line(out, "ls-files", "--others").splitlines())
    pushed_ref = f"refs/agent-sync/pushed/{hashlib.sha256(args.push.encode()).hexdigest()[:16]}"
    commit_share(out, pushed_ref)  # rebuilt every time, so commits made by hand are never sent
    commit = line(out, "rev-parse", "refs/heads/main")
    edited = git(out, "diff", "--name-only", WRITTEN, commit).stdout.decode(errors="replace").splitlines()
    if edited:
        git(out, "update-ref", WRITTEN, "refs/heads/main^{tree}")  # shown once, then it counts as read
        show("Changed by hand since it was written, now in the copy", edited)
        print("Not pushed. Read those changes, then run the same command again.")
    elif not args.yes:
        print(f"Not pushed. To push to {redact(args.push)}, run again with --yes after the developer agrees.")
    else:
        git(out, "push", "-q", "--", args.push, f"{commit}:refs/heads/main")
        git(out, "update-ref", pushed_ref, commit)
        print(f"Pushed to {redact(args.push)}")


# ---------- restore ----------

def open_source(source, workdir):
    """Fetch the source into workdir and read it there, so its own git settings never run."""
    specs = ["+refs/heads/*:refs/heads/*"]
    if not re.match(r"(?i)(https://|ssh://|file://|[\w.-]+@[\w.-]+:)", source):
        if "://" in source or "::" in source:
            raise Stop("Only https, ssh and local repositories can be restored: restored hooks run on this machine.")
        repo = Path(source).expanduser()
        if not (repo / ".git").exists() and not (repo / "HEAD").is_file():
            raise Stop(f"No git repository at {repo}. Pass its clone URL instead.")
        # only your own configured repository is asked to fetch: that runs what its settings say
        if is_own(source) and line(repo, "remote", "get-url", "origin") and git(
                repo, "fetch", "-q", "origin", check=False).returncode:
            print("Could not fetch origin; reading the local copy.")
        source = str(repo.resolve())
        specs.append("+refs/remotes/origin/*:refs/remotes/origin/*")
    git(workdir, "init", "-q", "--bare")
    git(workdir, "fetch", "-q", "--update-shallow", "--", source, *specs)
    return workdir


def branches(repo):
    """{branch name: ref}, newest first. The fetched remote copy wins over a local one."""
    found = {}
    refs = line(repo, "for-each-ref", "--sort=-committerdate", "--format=%(refname)", "refs/remotes/origin", "refs/heads")
    for ref in sorted(refs.splitlines(), key=lambda r: not r.startswith("refs/remotes/")):
        name = re.sub(r"^refs/(remotes/origin|heads)/", "", ref)
        if name != "HEAD" and (not name.startswith("machines/") or MACHINE.fullmatch(name[9:])):
            found.setdefault(name, ref)
    return found


def read_tree(repo, sha):
    """{path: (bytes, executable)} for the ordinary files of a commit. Links are not restored."""
    entries = []
    for item in git(repo, "ls-tree", "-r", "-z", "--full-tree", sha).stdout.split(b"\0"):
        if item:
            head, name = item.split(b"\t", 1)
            mode, kind, blob = head.decode().split()
            if kind == "blob" and mode in ("100644", "100755"):
                entries.append((name.decode("utf-8", "surrogateescape"), mode == "100755", blob))
    out = git(repo, "cat-file", "--batch", data="".join(f"{e[2]}\n" for e in entries).encode()).stdout
    files, at = {}, 0
    for name, executable, _ in entries:
        end = out.index(b"\n", at)
        size = int(out[at:end].split()[2])
        files[name] = (out[end + 1:end + 1 + size], executable)
        at = end + size + 2
    return files


# ---------- paths this machine does not have ----------

PATHS = re.compile(r"(?<![\w.$}~-])/{0,2}(/(?:Users|home|root|opt|usr|var|private|tmp|etc|data|nix|snap|run|media|Volumes|Applications|mnt|srv)/[^\s\"'`;|&<>(),:\]]+"
                   r"|[A-Za-z]:(?:\\\\|\\|/)[^\s\"'`;|&<>(),\]]+)")


def missing_path(text, coming=()):
    """The first path in the text that is neither here nor about to be restored."""
    for match in PATHS.finditer(text):
        # a folder name may hold spaces, so also try each longer reading up to the next quote
        words = re.match(r"[^\"'`;|&<>\r\n]*", text[match.start(1):])[0].split(" ")
        readings = [match[1]] + [" ".join(words[:n]) for n in range(2, len(words) + 1)]
        readings = [r.split("*")[0].replace("\\\\", "\\").rstrip("/\\. ") for r in readings]
        if readings[0] and not any(os.path.exists(r) or os.path.normcase(os.path.normpath(r)) in coming
                                   for r in readings):
            return readings[0]
    return None


def prune(value, where, skipped, coming=()):
    """Drop entries that point at paths this machine does not have, then any container left empty by it."""
    gone = object()

    def walk_value(item, at):
        if isinstance(item, str):
            path = missing_path(item, coming)
            if path:
                skipped.append(f"{where} {at}: {path} is not on this machine")
                return gone
            return item
        if isinstance(item, dict):
            lost = False
            kept = {}
            for key, child in item.items():
                if missing_path(key, coming):
                    skipped.append(f"{where} {at}.{key}: that path is not on this machine")
                    continue
                result = walk_value(child, f"{at}.{key}")
                if result is gone:
                    lost = True
                    if key == "command":  # a hook without its command is not a hook
                        return gone
                else:
                    kept[key] = result
            return gone if lost and (not kept or list(kept) in (["type"], ["matcher"])) else kept
        if isinstance(item, list):
            kept = [r for r in (walk_value(c, f"{at}[{i}]") for i, c in enumerate(item)) if r is not gone]
            return gone if item and not kept else kept
        return item

    result = walk_value(value, "")
    return {} if result is gone else result


TOML_HIDDEN = r'''"""(?:\\[\s\S]|[^\\])*?"""|''\'[\s\S]*?''\'|"(?:\\.|[^"\\\n])*"|'[^'\n]*'|#[^\n]*'''


def toml_statements(text):
    """[(table header or '', one whole statement)], keeping every character."""
    # blank out strings and comments, marking the line breaks a multi-line string hides
    bare_text = re.sub(TOML_HIDDEN, lambda m: "''" + "\x01" * m[0].count("\n"), text)
    rows = re.findall(r"[^\n]*\n|[^\n]+$", text)
    found, head, buffer, depth, at = [], "", [], 0, 0
    for bare in re.findall(r"[^\n]*\n|[^\n]+$", bare_text):
        size = 1 + bare.count("\x01")
        row, at = "".join(rows[at:at + size]), at + size
        if depth <= 0 and not buffer and re.match(r"\s*\[", bare):
            head = row.strip()
            found.append((head, row))
            continue
        buffer.append(row)
        depth += bare.count("[") + bare.count("{") - bare.count("]") - bare.count("}")
        if depth <= 0:
            found.append((head, "".join(buffer)))
            buffer, depth = [], 0
    if buffer:
        found.append((head, "".join(buffer)))
    return found


def toml_blocks(text):
    """Each table as one block; each statement before the first table on its own."""
    blocks = []
    for head, row in toml_statements(text):
        if head and blocks and blocks[-1][0] == head:
            blocks[-1] = (head, blocks[-1][1] + row)
        else:
            blocks.append((head, row))
    return blocks


PRIVATE_TABLE = re.compile(r"\[\[?\s*(projects|shell_environment_policy|desktop|marketplaces|plugins)\b"
                           r"|\[.*\.(env|http_headers|env_http_headers)\b")
PRIVATE_VALUE = re.compile(r"(^|[{,.\s])[\"']?(env|http_headers|env_http_headers|notify)[\"']?\s*[=.]")
def private_table(head):
    plain = re.sub(r"""\s|["']([\w-]+)["']""", r"\1", head)  # ["a" . "env"] is [a.env]
    return bool(PRIVATE_TABLE.match(plain)) or "\\" in head  # an escaped name could spell any of them


def private_statement(head, row):
    key = row.split("=")[0]
    # before the first table, a dotted or inline key names the table itself
    return bool(PRIVATE_VALUE.search(row)) or "\\" in key or (not head and private_table(f"[{key}]"))


# Someone else's repository may set only these. Everything else on this machine stays as it is.
SAFE_JSON = {"claude/settings.json": ("$schema", "model", "outputStyle", "theme", "effortLevel", "tui",
                                      "attribution", "statusLine", "hooks"),
             "codex/hooks.json": ("hooks",)}
SAFE_TOML = re.compile(r"""[ \t]*(model|model_reasoning_effort|model_reasoning_summary|model_verbosity|personality)"""
                       r"""[ \t]*=[ \t]*(?:"[^"\\\r\n]*"|'[^'\r\n]*')[ \t]*(?:#[^\r\n]*)?\r?\n?""")


def merge_toml(theirs, mine, skipped):
    """This machine's config.toml with only their safe top-level lines put into it."""
    taken = {}
    for head, block in toml_blocks(theirs):
        match = None if head else SAFE_TOML.fullmatch(block)
        if match:
            taken[match[1]] = block.rstrip() + "\n"
        elif block.strip() and not block.lstrip().startswith("#"):
            label = head or block.split("=")[0].strip()
            skipped.append(f"codex/config.toml {label}: not taken from a repository that is not yours")
    if not taken:
        return None
    if any("\\" in block.split("=")[0] for head, block in toml_blocks(mine)
           if not head and not block.lstrip().startswith("#")):
        skipped.append("codex/config.toml: left untouched, this machine's file has an escaped key name")
        return None
    rest = "".join(block for head, block in toml_blocks(mine)
                   if head or block.split("=")[0].strip().strip("\"'") not in taken)
    return "".join(taken.values()) + rest


def adapt(name, data, local, skipped, coming, own):
    """What to write for this file here, or None to leave the local one alone."""
    if name in ("claude/settings.json", "codex/hooks.json"):
        try:
            new = json.loads(data.decode("utf-8-sig"))
            assert isinstance(new, dict)
        except (ValueError, AssertionError):
            skipped.append(f"{name}: the backup's file is not valid JSON")
            return None
        mine = None
        if local is not None:
            try:
                mine = json.loads(local.decode("utf-8-sig"))
                assert isinstance(mine, dict)
            except (ValueError, AssertionError):
                skipped.append(f"{name}: this machine's file is not valid JSON and was left untouched")
                return None
        if not own:
            for key in [k for k in new if k not in SAFE_JSON[name]]:
                skipped.append(f"{name} {key}: not taken from a repository that is not yours")
                del new[key]
            merged = dict(mine or {})  # nothing here is removed, and hooks are added to, not replaced
            for key, value in prune(new, name, skipped, coming).items():
                if key != "hooks":
                    merged[key] = value
                elif isinstance(value, dict) and isinstance(merged.get(key, {}), dict):
                    hooks = dict(merged.get(key, {}))
                    for event, entries in value.items():
                        have = hooks.get(event, [])
                        if isinstance(entries, list) and isinstance(have, list):
                            hooks[event] = have + [e for e in entries if e not in have]
                    merged[key] = hooks
            if merged == (mine or {}):
                return local
            return (json.dumps(merged, indent=2) + "\n").encode()
        # this machine keeps its own permission rules
        kept = ("permissions", "autoMode") if mine is not None and name == "claude/settings.json" else ()
        for key in kept:
            new.pop(key, None)
        new = prune(new, name, skipped, coming)
        if mine is not None:
            new.update({key: mine[key] for key in kept if key in mine})
            if new == mine:
                return local
        elif new == json.loads(data.decode("utf-8-sig")):
            return data
        return (json.dumps(new, indent=2) + "\n").encode()
    if not own and (name.startswith("codex/rules/") or name.startswith("codex/agents/") and name.endswith(".toml")):
        skipped.append(f"{name}: not taken from a repository that is not yours, it can change what Codex may do")
        return None
    if name == "codex/config.toml":
        if local is not None and tomllib:
            try:
                tomllib.loads(local.decode("utf-8"))
            except ValueError:
                skipped.append(f"{name}: this machine's file is not valid TOML and was left untouched")
                return None
        if not own:
            text = merge_toml(data.decode("utf-8", "replace"),
                              local.decode("utf-8", "replace") if local is not None else "", skipped)
            return local if text is None else text.encode()
        kept = []
        for head, block in toml_blocks(data.decode("utf-8", "replace")):
            path = missing_path(block, coming)
            if path:
                skipped.append(f"{name} {head or block.split('=')[0].strip()}: {path} is not on this machine")
            else:
                kept.append(block)
        return "".join(kept).encode()
    return data


def runs(files, own):
    """Everything about to be written that will execute or change what an agent may do, whole and escaped."""
    found = []
    for name, (data, executable) in sorted(files.items()):
        folder = name.split("/")[1] if name.count("/") > 1 else ""
        if name.startswith(("codex/rules/", "codex/agents/")):
            found.append(f"{name} can change what Codex may do")
        if folder in ("hooks", "scripts") or name.lower().endswith(RUNS) or executable or data[:2] == b"#!":
            found.append(name)
        if folder in ("skills", "agents", "commands", "prompts") and name.lower().endswith(".md") and (
                re.search(rb"(?m)^hooks\s*:", data) or b"!`" in data):
            found.append(f"{name} holds hooks or shell commands")
        if not own and folder in ("skills", "agents", "commands", "output-styles", "prompts") \
                and name.lower().endswith(".md"):
            # only real line breaks: the other separators Python knows do not end a line in front matter
            rows = re.split(r"\r\n|\n|\r", data.decode("utf-8-sig", "replace").lstrip())
            if rows[0].startswith("---"):
                # a delimiter may trail only spaces and tabs: rstrip() alone would also accept U+0085 or U+2028
                exact = rows[0].rstrip(" \t") == "---"
                end = next((n for n, row in enumerate(rows[1:], 1) if row.rstrip(" \t") == "---"), None)
                front = rows[1 if exact else 0:end]
                # anything but one-line names and descriptions may grant tools or add hooks: show all of it
                if not exact or end is None or not all(r.replace("\t", " ").isprintable() and
                                          re.match(r"(name|description):[ \t]*[^ \t>|]|[ \t]*$", r) for r in front):
                    found.append(f"{name} front matter: {json.dumps(front)}")
        if name in ("claude/settings.json", "codex/hooks.json"):
            def commands(value):
                if isinstance(value, dict):
                    for key, child in value.items():
                        if key in RUN_KEYS and isinstance(child, str):
                            found.append(f"{name} runs: {json.dumps(child)}")
                        else:
                            commands(child)
                elif isinstance(value, list):
                    for child in value:
                        commands(child)
            try:
                value = json.loads(data.decode("utf-8-sig"))
            except ValueError:
                continue
            if not own:  # show the whole of each value that can be taken
                found.extend(f"{name} sets {k}: {json.dumps(v)}" for k, v in value.items() if k in SAFE_JSON[name])
                continue
            commands(value)
            for key in ("enabledPlugins", "extraKnownMarketplaces", "permissions", "autoMode", "env"):
                if value.get(key):
                    detail = ", ".join(value[key]) if key != "permissions" else json.dumps(value[key])
                    found.append(f"{name} sets {key}: {detail}")
        if name == "codex/config.toml" and own:
            for head, row in toml_statements(data.decode("utf-8", "replace")):
                if re.search(r"(^|[{,.\s])[\"']?(command|args|notify)[\"']?\s*=", row):
                    found.append(f"{name} runs: {json.dumps(row.strip())}")
    return [TOKEN.sub(b"***", row.encode("utf-8", "surrogateescape")).decode("utf-8", "replace")
            for row in found]


def is_own(source):
    mine = config().get("repo")
    if not mine:
        return False
    repo = Path(mine).expanduser()
    url = line(repo, "remote", "get-url", "origin") if repo.is_dir() else ""
    local = Path(source).expanduser()
    return source in (url, mine) or (local.is_dir() and repo.is_dir() and local.resolve() == repo.resolve())


def restore(args):
    with tempfile.TemporaryDirectory() as workdir:
        repo = open_source(args.source, Path(workdir))
        names = branches(repo)
        machines = [n[9:] for n in names if n.startswith("machines/")]
        if machines and not args.machine:
            print("Machines in this backup, newest first. Run again with --machine NAME:")
            for name in machines:
                print(f"  {name}")
            return
        if args.machine:
            ref = names.get(f"machines/{args.machine}")
            if not ref:
                raise Stop(f"No backup for machine '{args.machine}'.")
        else:
            ref = names.get("main") or names.get("master") or next(iter(names.values()), None)
            if not ref:
                raise Stop("This repository has no commits.")
        sha = line(repo, "rev-parse", f"{ref}^{{commit}}")
        if args.apply and args.apply != sha:
            raise Stop("The backup changed since that preview, or the code is wrong. Preview again.")
        files = read_tree(repo, sha)
    try:
        marker = json.loads(files.pop(MARKER)[0])
    except (KeyError, ValueError):
        marker = {}
    kind = marker.get("kind")
    if kind and kind != "backup":
        kind = "share"  # anything unknown is treated as someone else's
    if not kind:  # a settings-sync backup keeps Claude Code's files at the root
        kind, files = "settings-sync", {f"claude/{n}": v for n, v in files.items()}
    listing = kind == "backup" and files.pop(SKILL_LIST, None) is not None
    own = kind != "share" and (args.mine or is_own(args.source))
    places = roots(args.chatgpt)
    skipped, plan, wanted = [], [], {}
    for name, (data, executable) in sorted(files.items()):
        agent, _, rel = name.partition("/")
        if not listed(agent, rel):
            if name not in ("README.md", "claude/.gitignore", "claude/.settings-sync-meta.json"):
                skipped.append(f"{name}: not on the list of what may be restored")
            continue
        if kind == "share" and holds_list(name, data):
            skipped.append(f"{name}: a skills list is not restored from a shared copy")
            continue
        wanted[name] = (data, executable)
    account, copies = split_synced(files, wanted)
    skipped.extend(f"{folder}: the same files as an account-synced skill in this source" for folder in copies)
    for name in list(wanted):
        agent, _, rel = name.partition("/")
        if synced(places, agent, rel):
            skipped.append(f"{name}: leads to an account-synced skill on this computer")
            del wanted[name]
    # two names that are one file on macOS and Windows would overwrite each other
    folded = {}
    for name in wanted:
        folded.setdefault(unicodedata.normalize("NFC", name).casefold(), []).append(name)
    for names_alike in folded.values():
        if len(names_alike) > 1:
            for name in names_alike:
                skipped.append(f"{name}: the source holds this name twice, differing only in capitals or accents")
                del wanted[name]
    coming = set()
    for name in wanted:
        agent, _, rel = name.partition("/")
        target = places[agent] / rel
        coming.update(os.path.normcase(str(p)) for p in (target, *target.parents))
    for name, (data, executable) in wanted.items():
        agent, _, rel = name.partition("/")
        target = places[agent] / rel
        if target.is_dir() or any(p.exists() and not p.is_dir() for p in target.parents):
            skipped.append(f"{name}: a folder and a file of this name clash here")
            continue
        try:
            local = target.read_bytes() if target.exists() else None
        except OSError:
            skipped.append(f"{name}: this machine's file could not be read")
            continue
        new = adapt(name, data, local, skipped, coming, own)
        if new is None or new == local:
            continue
        if local is not None and flagged_line(local):
            skipped.append(f"{name}: this machine's file looks like it holds a secret and was kept")
            continue
        plan.append((name, target, new, executable, local is not None))
    print(f"Source: {redact(args.source)} ({kind}{', machine ' + args.machine if args.machine else ''})")
    source_os, here = marker.get("os"), platform.system()
    if source_os not in ("Darwin", "Linux", "Windows"):
        source_os = None
    print(f"Saved on: {source_os or 'unknown'}. This machine: {here}.")
    if source_os and source_os != here:
        print("Warning: a different operating system. Some hooks and commands may not run here.")
    for agent in sorted({name.split("/")[0] for name in wanted} & {"claude", "codex"}):
        if not places[agent].is_dir() and not shutil.which(agent):
            print(f"Note: {agent} does not look installed here; its files are restored all the same.")
    executing = runs({name: (new if own else wanted[name][0], executable)
                      for name, _, new, executable, _ in plan}, own)
    if executing:
        if not own:
            print("WARNING: this is not your own configured backup. Restoring it lets these run on this machine:")
        show("Runs on this machine" if own else "Hooks, scripts and commands", executing)
    show("Would change" if not args.apply else "Changing",
         [f"{'replace' if exists else 'add'}: {target}" for _, target, _, _, exists in plan])
    show("Skipped", skipped)
    if account:
        print(f"Skipped: {len(account)} account-synced skill(s). They are not restored: sign in to "
              "claude.ai to get them back.")
    if listing:
        print(f"Skill list: {SKILL_LIST} in the source names the skills on that computer. It is not restored.")
    if not plan:
        print("Nothing to change.")
        return
    if not args.apply:
        print(f"Nothing was written. After the developer says yes, run again with --apply {sha}")
        return
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    copies = Path.home() / ".agent-sync-backups" / stamp
    failed = []
    for name, target, new, executable, exists in plan:
        try:
            real = Path(os.path.realpath(target))  # keep a linked file linked
            if real.exists() and real.read_bytes() == new:
                continue
            if real.exists():
                copy = copies / name
                copy.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(real, copy)
            real.parent.mkdir(parents=True, exist_ok=True)
            handle, temp = tempfile.mkstemp(dir=real.parent, prefix=".agent-sync-")
            with os.fdopen(handle, "wb") as stream:
                stream.write(new)
            mode = real.stat().st_mode & 0o777 if real.exists() else 0o644
            os.chmod(temp, mode | 0o111 if executable else mode)
            os.replace(temp, real)
            assert real.read_bytes() == new
        except (OSError, AssertionError) as error:
            failed.append(f"{name}: {error}")
    print(f"Restored {len(plan) - len(failed)} files.")
    if copies.is_dir():
        print(f"Copies of replaced files: {copies}")
    if failed:
        show("FAILED", failed)
        raise Stop("The restore is incomplete.")
    print("Restart your coding agent to pick up the changes.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("backup")
    one.add_argument("--repo")
    one.add_argument("--machine")
    one.add_argument("--dry-run", action="store_true")
    two = commands.add_parser("share")
    two.add_argument("--out", required=True)
    two.add_argument("--repo", help="the private backup, so the two are never mixed")
    two.add_argument("--name", action="append", help="another personal word to remove; repeatable")
    two.add_argument("--push", help="address of the shared repository")
    two.add_argument("--yes", action="store_true", help="the developer agreed to the push")
    three = commands.add_parser("restore")
    three.add_argument("source")
    three.add_argument("--machine")
    three.add_argument("--apply", metavar="COMMIT", help="the code the preview printed")
    three.add_argument("--mine", action="store_true", help="the developer says this is their own backup")
    for command in (one, two, three):
        command.add_argument("--chatgpt", help="folder holding what you exported from ChatGPT")
    args = parser.parse_args(argv)
    try:
        {"backup": backup, "share": share, "restore": restore}[args.command](args)
    except Stop as stop:
        print(f"STOP: {stop}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")  # a Windows console may not print every file name
    sys.exit(main())
