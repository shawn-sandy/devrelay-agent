"""A stand-in GitHub for the daily log tests: a bare repository behind a fake `ssh`, and a fake `gh`.

The script under test runs unchanged. Its remote is git@github.com:acme/room.git; GIT_SSH_COMMAND sends that to the local
repository, and the `gh` put first on PATH answers the few API calls the log makes. Nothing reaches the network.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

GIT = {"GIT_AUTHOR_NAME": "Sam", "GIT_AUTHOR_EMAIL": "sam@example.com", "GIT_COMMITTER_NAME": "Sam",
       "GIT_COMMITTER_EMAIL": "sam@example.com", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}

SSH = '''#!/bin/sh
for last; do :; done
command=$(printf '%s' "$last" | sed "s/ .*//")
exec "$command" "{hub}/room.git"
'''

GH = '''#!{python}
import fcntl, json, re, subprocess, sys
from pathlib import Path
hub = Path("{hub}")
args = sys.argv[1:]
lock = open(hub / "lock", "w")
fcntl.flock(lock, fcntl.LOCK_EX)
state = json.loads((hub / "state.json").read_text())
with open(hub / "calls.log", "a") as log:
    log.write(json.dumps(args) + "\\n")

def fail(why):
    sys.stderr.write(why)
    sys.exit(1)

def shown(pull):
    sha = pull["sha"] or subprocess.run(["git", "-C", str(hub / "room.git"), "rev-parse", "refs/heads/" + pull["ref"]],
                                        capture_output=True, text=True).stdout.strip()
    return {{"number": pull["number"], "state": pull["state"], "merged_at": pull["merged_at"], "title": pull["title"],
            "merge_commit_sha": pull["merge"], "html_url": "https://github.com/acme/room/pull/%d" % pull["number"],
            "head": {{"ref": pull["ref"], "sha": sha, "repo": {{"full_name": "acme/room"}}}}}}

if args[:3] != ["api", "--hostname", "github.com"] or state["visibility"] is None:
    fail("gh: Not Found (HTTP 404)")
args = args[3:]
if args[:2] == ["-X", "POST"]:
    fields = dict(a.split("=", 1) for a in args[3:] if "=" in a)
    if any(p["ref"] == fields["head"] and p["state"] == "open" for p in state["pulls"]):
        fail("A pull request already exists (HTTP 422)")
    pull = {{"number": len(state["pulls"]) + 1, "ref": fields["head"], "state": "open", "merged_at": None, "merge": None,
            "sha": None, "title": fields["title"]}}
    state["pulls"].append(pull)
    (hub / "state.json").write_text(json.dumps(state))
    print(json.dumps(shown(pull)))
elif "/pulls?" in args[0]:
    head = re.search(r"head=acme:([^&]+)", args[0])
    print(json.dumps([shown(p) for p in state["pulls"] if (not head or p["ref"] == head[1])
                      and ("state=all" in args[0] or p["state"] == "open")]))
elif args[0] == "repos/acme/room":
    print(json.dumps({{"private": state["visibility"] != "public", "visibility": state["visibility"]}}))
else:
    fail("unexpected call")
'''


class StandInGitHub:
    def __init__(self, folder):
        self.hub = Path(folder) / "hub"
        self.hub.mkdir()
        self.bare = self.hub / "room.git"
        (self.hub / "bin").mkdir()
        for name, text in (("fake-ssh", SSH), ("gh", GH)):
            path = self.hub / "bin" / name
            path.write_text(text.format(hub=self.hub, python=sys.executable), encoding="utf-8")
            path.chmod(0o755)
        self.env = {**GIT, "GIT_SSH_COMMAND": str(self.hub / "bin/fake-ssh"),
                    "PATH": f"{self.hub / 'bin'}{os.pathsep}{os.environ['PATH']}"}
        self.save({"visibility": "private", "pulls": []})
        self.git("init", "-q", "--bare", "-b", "main", str(self.bare))
        seed = Path(folder) / "seed"
        self.git("init", "-q", "-b", "main", str(seed))
        (seed / "CLAUDE.md").write_text("# Control room\n", encoding="utf-8")
        self.git("-C", str(seed), "add", ".")
        self.git("-C", str(seed), "commit", "-qm", "start")
        self.git("-C", str(seed), "push", "-q", str(self.bare), "main")

    def git(self, *args, check=True):
        done = subprocess.run(["git", *args], capture_output=True, text=True, encoding="utf-8", env={**os.environ, **self.env})
        if check and done.returncode:
            raise AssertionError(f"git {args}: {done.stderr}")
        return done.stdout

    def clone(self, path):
        self.git("clone", "-q", "git@github.com:acme/room.git", str(path))
        return Path(path)

    def state(self):
        return json.loads((self.hub / "state.json").read_text())

    def save(self, state):
        (self.hub / "state.json").write_text(json.dumps(state))

    def visibility(self, value):
        """private, public, internal, or None for a repository gh cannot read."""
        self.save({**self.state(), "visibility": value})

    def branches(self):
        return self.git("-C", str(self.bare), "for-each-ref", "--format=%(refname:short)", "refs/heads").split()

    def file(self, path, branch="main"):
        return self.git("-C", str(self.bare), "show", f"{branch}:{path}")

    def edit(self, path, change, branch="main"):
        """A person edits a file on GitHub's website."""
        work = self.hub / "web"
        self.git("clone", "-q", "-b", branch, str(self.bare), str(work))
        target = work / path
        target.write_bytes(change(target.read_bytes().decode()).encode())
        self.git("-C", str(work), "commit", "-qam", "web edit")
        self.git("-C", str(work), "push", "-q", "origin", branch)
        subprocess.run(["rm", "-rf", str(work)], check=True)

    def close(self, branch, how="merge"):
        """Merge (`merge` or `squash`) or `close` the branch's open pull request."""
        state = self.state()
        pull = next(p for p in state["pulls"] if p["ref"] == branch and p["state"] == "open")
        pull.update(state="closed", sha=self.git("-C", str(self.bare), "rev-parse", branch).strip())
        if how != "close":
            work = self.hub / "web"
            self.git("clone", "-q", str(self.bare), str(work))
            self.git("-C", str(work), "merge", "-q", *(["--squash"] if how == "squash" else ["--no-ff", "-m", "merge"]),
                     f"origin/{branch}")
            if how == "squash":
                self.git("-C", str(work), "commit", "-qm", "squashed")
            self.git("-C", str(work), "push", "-q", "origin", "main")
            pull.update(merged_at="2027-01-02T09:00:00Z", merge=self.git("-C", str(work), "rev-parse", "HEAD").strip())
            subprocess.run(["rm", "-rf", str(work)], check=True)
        self.save(state)
