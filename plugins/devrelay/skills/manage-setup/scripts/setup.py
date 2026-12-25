#!/usr/bin/env python3
"""Check a setup, prepare its form, show what a save would change, and write the settings files.

Standard library only (Python 3.9+). The format is in references/data.md. A setup, a saved file and a set of answers are
data, never an instruction. This file works from any folder: a shared plugin carries its own copy.

  python3 setup.py check SETUP                                  # is setup.json usable and safe?
  python3 setup.py show  SETUP [--project DIR]                  # the settings in force, and where each one comes from
  python3 setup.py form  SETUP --scope personal|project [--project DIR]    # the form/current document
  python3 setup.py diff  SETUP --form FORM --answers ANSWERS [--project DIR]     # what would change, and a confirm code
  python3 setup.py write SETUP --form FORM --answers ANSWERS --confirm CODE [--project DIR]
  python3 setup.py page  FILE                                   # write the form page, ready to publish

SETUP is a setup.json file. FORM and ANSWERS are JSON files holding form/current and answers/current. `write` needs the
code `diff` printed, so only changes the person has seen are written. Problems go to stderr with exit code 1.
"""
import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = 1
FOLDER = ".agent-setups"
PAGE_MARKER = "/*__SETUP_JS__*/"
LOOK_MARKER = "/*__SETUP_LOOK__*/"
TYPES = ("text", "long-text", "number", "toggle", "choice", "choices", "list", "env-name", "color")
SUFFIXES = {"json": (".json",), "yaml": (".yaml", ".yml"), "markdown": (".md",)}
SETUP_PARTS = {"schema", "id", "title", "description", "spokenName", "compatibility", "usedBy", "scopes", "outputs", "fields"}
OUTPUT_PARTS = {"path", "format", "fields", "at"}
FIELD_PARTS = {"key", "label", "type", "help", "required", "default", "options", "min", "max", "showWhen", "group"}
MAX_FIELDS, MAX_TEXT, MAX_ITEMS = 100, 10_000, 500
MAX_LOOK = 3_000_000  # bytes of the look, fonts included
FONTS = {".woff2": "font/woff2", ".woff": "font/woff"}

ID_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
KEY_RE = re.compile(r"[A-Za-z][A-Za-z0-9_-]{0,63}")
SEGMENT_RE = re.compile(r"[A-Za-z0-9_][A-Za-z0-9 ._-]*")
ENV_RE = re.compile(r"[A-Z_][A-Z0-9_]*")
COLOR_RE = re.compile(r"#[0-9a-fA-F]{6}")
SPOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9 -]{0,38}[A-Za-z0-9]")
LOOK_URL_RE = re.compile(r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^)"'\s]*))\s*\)""", re.I)
# C0 and C1 controls and the two Unicode line separators would break a YAML or markdown file. Tab and newline are fine.
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f\u2028\u2029]")
# Names JavaScript treats specially, which the page and a mod also read.
RESERVED_KEYS = {"__proto__", "constructor", "prototype"}
SECRET_NAME_RE = re.compile(r"\b(?:passwords?|passwd|passphrases?|passcode|secrets?|credentials?|tokens?|(?:api|access|private|secret) ?keys?)\b", re.I)
SECRET_VALUE_RE = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|sk-[A-Za-z0-9_-]{16,}|xox[abprs]-[\w-]{10,}|AKIA[A-Z0-9]{16}|AIza[\w-]{30,})|-----BEGIN [A-Z ]*PRIVATE KEY-----")


class SetupError(Exception):
    """Something the person or the developer has to settle. The message is shown as it is."""


def stamp():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and value == value and abs(value) != float("inf")


def same(a, b):
    """Equal as JSON values: true is not 1, and 2.0 is 2."""
    if is_number(a) and is_number(b):
        return a == b
    return type(a) is type(b) and a == b


def words(name):
    """`apiKey`, `api_key` and `API key` all read as `api key`."""
    return re.sub(r"[\s_-]+", " ", re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", name))


# ---- Checking values. assets/setup.js follows the same rules and scripts/test_setup_page.py compares the two.

def is_empty(value):
    return value is None or value == [] or (isinstance(value, str) and not value.strip())


def value_problem(field, value):
    """Why a value does not fit a field, or None. An empty value is checked only for `required`."""
    kind = field["type"]
    if kind == "toggle":
        return None if isinstance(value, bool) else "Choose on or off."
    if is_empty(value):
        return "This is required." if field.get("required") else None
    if kind == "number":
        if not is_number(value):
            return "Enter a number."
        low, high = field.get("min"), field.get("max")
        if (low is not None and value < low) or (high is not None and value > high):
            if low is not None and high is not None:
                return f"Enter a number from {low} to {high}."
            return f"Enter a number of at least {low}." if low is not None else f"Enter a number of at most {high}."
        return None
    if kind in ("choices", "list"):
        if not isinstance(value, list) or not all(isinstance(v, str) and v.strip() for v in value):
            return "Enter a list of values."
        if len(value) > MAX_ITEMS:
            return "This list is too long."
        texts = value
    elif isinstance(value, str):
        texts = [value]
    else:
        return "Enter text."
    if any(len(t) > MAX_TEXT for t in texts):
        return "This is too long."
    if any(CONTROL_RE.search(t) for t in texts):
        return "This has characters that cannot be saved."
    if any(SECRET_VALUE_RE.search(t) for t in texts):
        return "This looks like a secret key. Never put one here."
    if kind in ("choice", "choices") and any(t not in field["options"] for t in texts):
        return "Choose from the list."
    if kind == "env-name" and not ENV_RE.fullmatch(value):
        return "Enter the name of an environment variable, such as MAIL_API_KEY."
    if kind == "color" and not COLOR_RE.fullmatch(value):
        return "Enter a color as # and six digits, such as #0b4f8a."
    if kind != "long-text" and any("\n" in t for t in texts):
        return "Use one line."
    return None


def visible(fields, values):
    """The fields that apply for these values. A field whose condition names a hidden field is hidden too."""
    shown = {}
    for field in fields:
        when = field.get("showWhen")
        if when is None or (when["key"] in shown and same(values.get(when["key"]), when["is"])):
            shown[field["key"]] = field
    return shown


# ---- Checking a setup

def path_problem(path):
    if not isinstance(path, str) or not path or len(path) > 300:
        return "needs a path"
    parts = path.split("/")
    if any(not SEGMENT_RE.fullmatch(p) or p.endswith((" ", ".")) for p in parts):
        return f"has an unsafe path: {path!r}. Use a relative path with no hidden files or folders and no `..`"
    if parts[-1].lower() in ("agents.md", "claude.md"):
        return f"may not write agent instructions: {path!r}"
    return None


def problems(setup):
    """Everything wrong with a setup, as plain sentences. An empty list means it is usable."""
    if not isinstance(setup, dict):
        return ["The setup must be a JSON object."]
    found = [f"Unknown part: {name!r}." for name in setup if name not in SETUP_PARTS]
    if not same(setup.get("schema"), SCHEMA):
        found.append(f"`schema` must be {SCHEMA}.")
    if not isinstance(setup.get("id"), str) or not ID_RE.fullmatch(setup["id"]) or len(setup["id"]) > 64:
        found.append("`id` must be lowercase letters, digits and hyphens.")
    if not isinstance(setup.get("title"), str) or not setup["title"].strip():
        found.append("`title` is missing.")
    if not isinstance(setup.get("description", ""), str):
        found.append("`description` must be text.")
    if "spokenName" in setup and not (isinstance(setup["spokenName"], str) and SPOKEN_RE.fullmatch(setup["spokenName"])):
        found.append("`spokenName` must be 2 to 40 letters, digits, spaces and hyphens.")
    if "compatibility" in setup and not (isinstance(setup["compatibility"], str) and setup["compatibility"].strip()
                                         and len(setup["compatibility"]) <= 500 and "\n" not in setup["compatibility"] and not CONTROL_RE.search(setup["compatibility"])):
        found.append("`compatibility` must be one line of up to 500 characters.")
    if setup.get("usedBy") not in ("skill", "mod", "other"):
        found.append("`usedBy` must be skill, mod or other.")
    scopes = setup.get("scopes")
    if not isinstance(scopes, list) or not scopes or any(s not in ("personal", "project") for s in scopes) or len(set(scopes)) != len(scopes):
        found.append("`scopes` must list personal, project or both.")
        scopes = []
    fields = setup.get("fields")
    if not isinstance(fields, list) or not fields or len(fields) > MAX_FIELDS:
        found.append(f"`fields` must list 1 to {MAX_FIELDS} fields.")
        fields = []
    seen = {}
    for number, field in enumerate(fields, 1):
        found += field_problems(field, number, seen)
    outputs = setup.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        return found + ["`outputs` must list at least one file."]
    paths, written = set(), set()
    for number, output in enumerate(outputs, 1):
        name = f"Output {number}"
        if not isinstance(output, dict):
            found.append(f"{name} must be an object.")
            continue
        found += [f"{name} has an unknown part: {part!r}." for part in output if part not in OUTPUT_PARTS]
        path, kind = output.get("path"), output.get("format")
        wrong = path_problem(path)
        if wrong:
            found.append(f"{name} {wrong}.")
        elif path.lower() in paths:
            found.append(f"{name} repeats the path {path!r}.")
        elif path.lower() == "page.json":
            found.append(f"{name} may not be named page.json: the form's address is kept there.")
        else:
            paths.add(path.lower())
        if kind not in SUFFIXES:
            found.append(f"{name} needs a format: json, yaml or markdown.")
        elif isinstance(path, str) and not path.lower().endswith(SUFFIXES[kind]):
            found.append(f"{name} is {kind}, so its path must end in {' or '.join(SUFFIXES[kind])}.")
        if "at" in output and (output["at"] != "project-root" or "project" not in scopes):
            found.append(f"{name} may only use `at` as project-root, with the project scope.")
        keys = output.get("fields", list(seen))
        if not isinstance(keys, list) or not keys or any(not isinstance(k, str) or k not in seen for k in keys):
            found.append(f"{name} lists a field that does not exist.")
        else:
            written.update(keys)
    found += [f"No output holds the field {key!r}." for key in seen if key not in written]
    return found


def field_problems(field, number, seen):
    """Problems of one field. Adds it to `seen`, so a later field may refer to it."""
    name = f"Field {number}"
    if not isinstance(field, dict):
        return [f"{name} must be an object."]
    key, kind = field.get("key"), field.get("type")
    if not isinstance(key, str) or not KEY_RE.fullmatch(key) or key in RESERVED_KEYS:
        return [f"{name} needs a `key` of letters, digits, _ and -, starting with a letter."]
    name = f"Field {key!r}"
    found = [f"{name} has an unknown part: {part!r}." for part in field if part not in FIELD_PARTS]
    if key in seen:
        return found + [f"{name} is there twice."]
    if kind not in TYPES:
        return found + [f"{name} has an unknown type. Use one of: {', '.join(TYPES)}."]
    if not isinstance(field.get("label"), str) or not field["label"].strip():
        found.append(f"{name} needs a label.")
    found += [f"{name}: `{part}` must be text." for part in ("help", "group") if not isinstance(field.get(part, ""), str)]
    if not isinstance(field.get("required", False), bool):
        found.append(f"{name}: `required` must be true or false.")
    options = field.get("options")
    if kind in ("choice", "choices"):
        if (not isinstance(options, list) or not options or len(options) > MAX_ITEMS
                or any(not isinstance(o, str) or not o.strip() for o in options) or len(set(options)) != len(options)):
            return found + [f"{name} needs `options`: a list of different texts."]
    elif options is not None:
        found.append(f"{name} is not a choice, so it has no options.")
    limits = [field[part] for part in ("min", "max") if part in field]
    if limits and (kind != "number" or not all(is_number(v) for v in limits) or limits != sorted(limits)):
        return found + [f"{name}: `min` and `max` are numbers, in order, for a number field only."]
    if kind in ("text", "long-text", "list") and SECRET_NAME_RE.search(words(f"{key} | {field.get('label', '')}")):
        found.append(f"{name} seems to ask for a secret. Use type env-name, which holds the name of an environment variable.")
    if "default" in field:
        wrong = value_problem({**field, "required": False}, field["default"])
        if wrong:
            found.append(f"{name}: the default does not fit. {wrong}")
    when = field.get("showWhen")
    if when is not None:
        other = seen.get(when.get("key")) if isinstance(when, dict) and isinstance(when.get("key"), str) else None
        if other is None or set(when) != {"key", "is"}:
            found.append(f"{name}: `showWhen` needs `key`, an earlier field, and `is`, its value.")
        elif other["type"] in ("choices", "list", "long-text") or is_empty(when["is"]) or value_problem(other, when["is"]):
            found.append(f"{name}: `showWhen` cannot match that value of {other['key']!r}.")
    seen[key] = field
    return found


def unique(pairs):
    data = dict(pairs)
    if len(data) != len(pairs):
        raise ValueError("a name is there twice")
    return data


def no_constant(name):
    raise ValueError(f"{name} is not JSON")


def parse_json(text):
    return json.loads(text, object_pairs_hook=unique, parse_constant=no_constant)


def load_json(path, what):
    try:
        return parse_json(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError, RecursionError) as error:
        raise SetupError(f"{what} could not be read ({path}): {error}") from error


def load_setup(path):
    setup = load_json(path, "The setup")
    found = problems(setup)
    if found:
        raise SetupError("This setup cannot be used:\n" + "\n".join(f"- {line}" for line in found))
    return setup


# ---- Reading and editing the three file formats. Each reader returns the known settings and a function that
# puts new values in, so everything else in the file stays as it was.

def json_file(text, keys):
    data = parse_json(text) if text.strip() else {}
    if not isinstance(data, dict):
        raise ValueError("it does not hold a JSON object")

    def edit(changes):
        merged = {k: v for k, v in data.items() if k not in changes or changes[k] is not None}
        merged.update({k: v for k, v in changes.items() if v is not None})
        return json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    return {k: data[k] for k in keys if k in data}, edit


YAML_KEY_RE = re.compile(r"""(?:"([^"\\]+)"|'([^']+)'|([^\s#'"\-?:,\[\]{}&*!|>%@`][^:#]*?|-[^\s:][^:#]*?))\s*:(?:\s+(.*)|)$""")
YAML_NUMBER_RE = re.compile(r"[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?")


def yaml_line(key, value):
    """JSON text is valid YAML, so a value needs no quoting rules of its own. A key such as `on` is a boolean unless quoted."""
    name = json.dumps(key) if key.lower() in ("y", "n", "yes", "no", "on", "off", "true", "false", "null") else key
    return f"{name}: {json.dumps(value, ensure_ascii=False)}"


def yaml_scalar(text):
    """One plain, quoted or JSON-like scalar. Anything richer raises, so it is never misread."""
    text = text.strip()
    if text.startswith('"'):
        end = re.match(r'"(?:[^"\\]|\\.)*"', text)
        if not end or not re.fullmatch(r"(?:\s+#.*|\s*)", text[end.end():]):
            raise ValueError("it has a quoted value this script cannot read")
        return json.loads(end[0])
    if text.startswith("'"):
        end = re.match(r"'((?:[^']|'')*)'(?:\s+#.*|\s*)$", text)
        if not end:
            raise ValueError("it has a quoted value this script cannot read")
        return end[1].replace("''", "'")
    text = re.sub(r"(?:^|\s+)#.*$", "", text)
    if text[:1] in tuple("&*!|>{}[]%@`,") or ": " in text or text.endswith(":") or text.startswith(("- ", "? ")):
        raise ValueError("it has a value this script cannot read")
    if text in ("", "~", "null", "Null", "NULL"):
        return None
    if text.lower() in ("true", "false"):
        return text.lower() == "true"
    return (float if re.search(r"[.eE]", text) else int)(text) if YAML_NUMBER_RE.fullmatch(text) else text


def yaml_value(first, rest):
    """A value from the text after its key and the lines that belong to it."""
    rest = [line for line in rest if line.strip() and not line.lstrip().startswith("#")]
    if not rest:
        bare = first.strip()
        if bare.startswith("["):
            try:
                found, end = json.JSONDecoder(object_pairs_hook=unique, parse_constant=no_constant).raw_decode(bare)
                if not re.fullmatch(r"(?:\s+#.*|\s*)", bare[end:]):
                    raise ValueError("more follows the list")
                return found
            except ValueError:
                inner = re.fullmatch(r"\[([^\[\]{}\"']*)\](?:\s+#.*)?", bare)
                if not inner:
                    raise ValueError("it has a list this script cannot read") from None
                return [yaml_scalar(part) for part in inner[1].split(",")] if inner[1].strip() else []
        return yaml_scalar(first)
    if yaml_scalar(first) is not None or not all(re.match(r"\s*-\s+\S", line) for line in rest):
        raise ValueError("it has a value this script cannot read")
    return [yaml_scalar(re.sub(r"^\s*-\s+", "", line)) for line in rest]


def yaml_comment(first):
    """The comment after a value this script could read, with a space before it, or nothing."""
    first = first.strip()
    quoted = re.match(r"""(?:"(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|\[(?:"(?:[^"\\]|\\.)*"|[^\]"])*\])""", first)
    found = re.search(r"(?:^|\s)(#.*)$", first[quoted.end():] if quoted else first)
    return f" {found[1]}" if found else ""


def yaml_file(text, keys):
    """The top level of a YAML file, edited line by line so comments and other settings stay."""
    lines = text.split("\n")
    blocks, spans = {}, {}
    current = None
    for number, line in enumerate(lines):
        if not line.strip() or line.startswith("#"):
            continue
        if line[0] in " \t" or re.match(r"-(?:\s|$)", line):
            if line[0] == "-" and line.startswith("---") or current is None:
                raise ValueError("it is not a simple list of settings")
            spans[current][1] = number + 1
            continue
        if line.rstrip() == "---" and current is None and "---" not in blocks:
            blocks["---"] = None
            continue
        match = YAML_KEY_RE.match(line)
        if not match:
            raise ValueError(f"line {number + 1} is not a setting this script can read")
        current = match[1] or match[2] or match[3]
        if current in spans:
            raise ValueError(f"{current!r} is there twice")
        spans[current], blocks[current] = [number, number + 1], match[4] or ""
    known = {k: yaml_value(blocks[k], lines[spans[k][0] + 1:spans[k][1]]) for k in keys if k in spans}

    def edit(changes):
        out, at = [], 0
        for key, (start, end) in sorted(spans.items(), key=lambda pair: pair[1]):
            out += lines[at:start]
            if key not in changes:
                out += lines[start:end]
            elif changes[key] is not None:
                out.append(yaml_line(key, changes[key]) + yaml_comment(blocks[key]))
            if key in changes:
                out += [line for line in lines[start + 1:end] if line.lstrip().startswith("#")]
            at = end
        out += lines[at:]
        while out and not out[-1].strip():
            out.pop()
        out += [yaml_line(k, v) for k, v in changes.items() if k not in spans and v is not None]
        return "\n".join(out) + "\n"
    return known, edit


def markdown_file(text, keys):
    """The front matter of a markdown file. The body is never touched."""
    match = re.match(r"---[ \t]*\n((?:.*\n)*?)---[ \t]*(?:\n|$)", text)
    if not match and re.match(r"---[ \t]*(?:\n|$)", text):
        raise ValueError("its front matter has no end")
    known, edit = yaml_file(match[1] if match else "", keys)
    body = text[match.end():] if match else ("\n" + text if text.strip() else "")
    return known, lambda changes: f"---\n{edit(changes).lstrip()}---\n{body}"


FORMATS = {"json": json_file, "yaml": yaml_file, "markdown": markdown_file}


# ---- Finding and reading the files of a setup

def root_of(scope, project):
    if scope == "personal":
        return Path(os.path.realpath(Path.home()))
    if project is None:
        raise SetupError("This setup is for a project. Say which folder with --project.")
    root = Path(os.path.realpath(project))
    if not root.is_dir():
        raise SetupError(f"The project folder does not exist: {root}")
    return root


def place(setup, output, scope, project):
    """The full path of one output. No folder or file below the root may be a link, so nothing is written elsewhere."""
    root = root_of(scope, project)
    parts = output["path"].split("/")
    if not (scope == "project" and output.get("at") == "project-root"):
        parts = [FOLDER, setup["id"], *parts]
    path = root
    for number, part in enumerate(parts, 1):
        path = path / part
        if path.is_symlink():
            raise SetupError(f"{path} is a link, so nothing is read or written through it. Replace it with a real file or folder.")
        if path.exists() and path.is_dir() == (number == len(parts)):
            raise SetupError(f"{path} is in the way of the settings file.")
    return path


def shown_path(path, scope, project):
    root = root_of(scope, project)
    return ("~/" if scope == "personal" else "") + path.relative_to(root).as_posix()


def read_scope(setup, scope, project):
    """[(output, path, old text or None, {key: stored value}, edit)] for each file. Raises when one cannot be read."""
    files = []
    for output in setup["outputs"]:
        path = place(setup, output, scope, project)
        keys = output.get("fields") or [f["key"] for f in setup["fields"]]
        try:
            raw = path.read_bytes().decode("utf-8-sig") if path.exists() else None
            stored, edit = FORMATS[output["format"]]((raw or "").replace("\r\n", "\n"), keys)
        except (OSError, ValueError, RecursionError) as error:
            raise SetupError(f"{path} could not be read, so it was left alone: {error}") from error
        files.append((output, path, raw, stored, edit))
    return files


def usable(setup, files, notes):
    """Stored values that fit their fields. One that does not is named in `notes` and ignored."""
    good = {}
    fields = {f["key"]: f for f in setup["fields"]}
    for _, path, _, stored, _ in files:
        for key, value in stored.items():
            if value is None:
                continue
            wrong = value_problem(fields[key], value) or ("Enter a number." if fields[key]["type"] == "number" and is_empty(value) else None)
            if wrong:
                notes.append(f"{path.name}: the saved {fields[key]['label']!r} was not used. {wrong}")
            else:
                good.setdefault(key, value)
    return good


def layers(setup, project, notes, top="project"):
    """[(source, values)] from weakest to strongest: defaults, personal, then project."""
    found = [("default", {f["key"]: f["default"] for f in setup["fields"] if f.get("default") is not None})]
    for scope in ("personal", "project"):
        if scope in setup["scopes"] and not (scope == "project" and (project is None or top == "personal")):
            found.append((scope, usable(setup, read_scope(setup, scope, project), notes)))
    return found


def blank(field):
    return {"toggle": False, "number": None, "choices": [], "list": []}.get(field["type"], "")


def in_force(setup, project=None, top="project"):
    """(values, sources, notes): every field's value, where it came from, and anything saved that was not usable."""
    notes, values, sources = [], {f["key"]: blank(f) for f in setup["fields"]}, {f["key"]: "none" for f in setup["fields"]}
    for source, layer in layers(setup, project, notes, top):
        values.update(layer)
        sources.update({key: source for key in layer})
    return values, sources, notes


def settings(setup_path, project=None):
    """The settings in force, for a script that uses them. Fields that do not apply are left out."""
    setup = load_setup(setup_path)
    values, _, notes = in_force(setup, project)
    return {key: values[key] for key in visible(setup["fields"], values)}, notes


# ---- Commands

def show(setup, project=None):
    values, sources, notes = in_force(setup, project)
    keys = visible(setup["fields"], values)
    return {"id": setup["id"], "settings": {k: values[k] for k in keys}, "from": {k: sources[k] for k in keys}, "notes": notes}


def form(setup, scope, project=None):
    if scope not in setup["scopes"]:
        raise SetupError(f"This setup has no {scope} settings.")
    values, sources, notes = in_force(setup, project, top=scope)
    files = [shown_path(place(setup, o, scope, project), scope, project) for o in setup["outputs"]]
    data = {"schema": SCHEMA, "openId": uuid.uuid4().hex, "openedAt": stamp(), "scope": scope, "files": files,
            "setup": {k: setup[k] for k in ("id", "title", "description", "spokenName", "fields") if k in setup},
            "values": values, "from": sources, "notes": notes}
    if scope == "project":
        root = root_of(scope, project)
        data["project"], data["projectName"] = str(root), root.name
    return data


def showable(field, value):
    """An old value as it may be repeated. One that could be a key someone put in the file by hand is not."""
    # As JSON, so a key inside a nested value is found too.
    hidden = SECRET_VALUE_RE.search(json.dumps(value, ensure_ascii=False)) or (field["type"] == "env-name" and value_problem(field, value))
    return "(not shown: it may be a secret)" if hidden and not is_empty(value) else value


def plan(setup, opened, answers, project=None):
    """Check the answers against the form they came from. Returns (changes to show, [(path, old, new)], confirm code)."""
    if not isinstance(opened, dict) or not isinstance(answers, dict) or not opened.get("openId"):
        raise SetupError("The form or its answers are missing. Open the setup again.")
    if answers.get("openId") != opened["openId"]:
        raise SetupError("These answers are from an earlier form. Open the setup, check it and press Save again.")
    scope = opened.get("scope")
    if scope not in setup["scopes"] or not isinstance(opened.get("setup"), dict) or opened["setup"].get("id") != setup["id"]:
        raise SetupError("This form belongs to a different setup. Open the setup again.")
    if scope == "project" and str(root_of(scope, project)) != opened.get("project"):
        raise SetupError(f"This form was opened for another project: {opened.get('project')}. Nothing was written.")
    values = answers.get("values")
    if not isinstance(values, dict):
        raise SetupError("The answers are missing. Press Save in the form again.")
    fields = {f["key"]: f for f in setup["fields"]}
    # A field the person never saw must not be saved as if they had left it empty.
    asked = {f.get("key") for f in opened["setup"].get("fields") or [] if isinstance(f, dict)}
    moved = sorted(str(key) for key in (asked | set(values)) ^ set(fields))
    if moved:
        raise SetupError(f"The setup changed since the form was opened ({', '.join(moved)}). Open it again.")
    was, source = (opened.get(part) if isinstance(opened.get(part), dict) else {} for part in ("values", "from"))
    values = {**{key: blank(f) for key, f in fields.items()}, **values}
    shown = visible(setup["fields"], values)
    wrong = [f"- {f['label']}: {value_problem(f, values[key])}" for key, f in shown.items() if value_problem(f, values[key])]
    if wrong:
        raise SetupError("Nothing was written. Fix these answers:\n" + "\n".join(wrong))

    # A project file holds only what differs from the person's own settings, so those keep working in the project.
    inherited = {}
    if scope == "project" and "personal" in setup["scopes"]:
        inherited = in_force(setup, top="personal")[0]
    changes, writes = [], []
    for output, path, raw, stored, edit in read_scope(setup, scope, project):
        edits = {}
        for key in output.get("fields") or list(fields):
            new = values[key] if key in shown else None
            if inherited and key in shown and source.get(key) != "project" and key in was and same(new, was[key]):
                continue  # shown from the person's own settings and not touched, so it stays theirs
            if key not in stored:
                if new is None or (inherited and same(new, inherited[key])):
                    continue
                if is_empty(new) and not inherited and is_empty(fields[key].get("default")):
                    continue  # nothing to say: the field was and is empty
            elif new is None and stored[key] is None or same(stored[key], new):
                continue
            # Back to the person's own value: take the project's out, so the project follows them again.
            edits[key] = None if key in stored and inherited and same(new, inherited[key]) else new
            changes.append({"file": shown_path(path, scope, project), "setting": fields[key]["label"], "key": key,
                            "from": showable(fields[key], stored.get(key)), "to": new})
        if edits:
            text = edit(edits)
            # Read the result back before trusting it: a file this script cannot read again is never written.
            again, _ = FORMATS[output["format"]](text, list(edits))
            if any(not same(again.get(k), v) for k, v in edits.items()):
                raise SetupError(f"{path} could not be changed safely, so nothing was written.")
            if raw and "\r\n" in raw:
                text = text.replace("\n", "\r\n")
            writes.append((path, raw, text))
    shown_now = json.dumps([[str(p), old, new] for p, old, new in writes], ensure_ascii=False)
    return changes, writes, hashlib.sha256(shown_now.encode("utf-8", "surrogatepass")).hexdigest()[:12]


def diff(setup, opened, answers, project=None):
    changes, writes, code = plan(setup, opened, answers, project)
    return {"changes": changes, "newFiles": [str(p) for p, old, _ in writes if old is None], "confirm": code if changes else None}


def replace_file(path, data, mode):
    """Put `data` at `path` in one move, so a stop half way leaves the old file whole."""
    handle, temp = tempfile.mkstemp(dir=path.parent, prefix=".setup-")
    try:
        with os.fdopen(handle, "wb") as file:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        os.chmod(temp, mode)
        os.replace(temp, path)
    except BaseException:
        Path(temp).unlink()
        raise


def write(setup, opened, answers, confirm, project=None):
    changes, writes, code = plan(setup, opened, answers, project)
    if not writes:
        return {"written": [], "changes": []}
    if confirm != code:
        raise SetupError("The files or the answers changed since they were shown. Show the changes again before writing.")
    done = []
    try:
        for path, raw, text in writes:
            before = path.read_bytes() if raw is not None else None
            mode = path.stat().st_mode & 0o777 if raw is not None else (0o600 if opened["scope"] == "personal" else 0o644)
            path.parent.mkdir(parents=True, exist_ok=True)
            replace_file(path, text.encode("utf-8"), mode)
            done.append((path, before, mode))
    except OSError as error:
        for path, before, mode in reversed(done):  # all files or none
            if before is None:
                path.unlink()
            else:
                replace_file(path, before, mode)
        raise SetupError(f"Nothing was written: {error}") from error
    return {"written": [str(path) for path, _, _ in writes], "changes": changes}


def look(folder, names=None):
    """The plugin's own styles, look/look.css beside setup.json, with its font files put inside. Empty when there are none.

    The page may load nothing from outside, so a style that would is refused. `names`, a set, collects the files it uses."""
    file = folder / "look.css"
    if not file.exists():
        return ""
    used = 0

    def read(path):
        nonlocal used
        if path.is_symlink() or not path.is_file() or folder.resolve() not in path.resolve().parents:
            raise SetupError(f"The look uses a file that is not in its folder: {path.name}")
        used += path.stat().st_size
        if used > MAX_LOOK:
            raise SetupError(f"The look is larger than {MAX_LOOK // 1_000_000} MB with its fonts.")
        if names is not None:
            names.add(path.relative_to(folder).as_posix())
        return path.read_bytes()

    def font(match):
        name = next((part for part in match.groups() if part), "")
        kind = FONTS.get(Path(name).suffix.lower())
        if not kind or not all(SEGMENT_RE.fullmatch(part) for part in name.split("/")):
            raise SetupError(f"look.css may only load .woff2 and .woff files from its own folder, not {name[:80]!r}.")
        return f'url("data:{kind};base64,{base64.b64encode(read(folder / name)).decode("ascii")}")'
    try:
        css = re.sub(r"/\*.*?\*/", "", read(file).decode("utf-8-sig"), flags=re.S)
    except UnicodeDecodeError as error:
        raise SetupError(f"look.css could not be read: {error}") from error
    # A backslash can spell any of the refused words, and `<` can close the style element.
    if re.search(r"@import|image-set|\bsrc\(|[\\<]|/\*", css, re.I) or len(re.findall(r"url\(", css, re.I)) != len(LOOK_URL_RE.findall(css)):
        raise SetupError("look.css may not use @import, image-set, src(), a backslash or `<`, and each url() and comment must be complete.")
    return LOOK_URL_RE.sub(font, css).strip()


def page(out, assets=None):
    """Write the form page: the shell in assets/setup.html with assets/setup.js and the plugin's look put in at their markers."""
    assets = Path(assets or Path(__file__).resolve().parents[1] / "assets")
    shell, script = ((assets / name).read_text(encoding="utf-8") for name in ("setup.html", "setup.js"))
    if shell.count(PAGE_MARKER) != 1 or shell.count(LOOK_MARKER) != 1 or "</script" in script.lower():
        raise SetupError("setup.html needs one marker each for the script and the look, and setup.js must not close a script element.")
    html = shell.replace(LOOK_MARKER, look(assets.parent / "look")).replace(PAGE_MARKER, script)
    Path(out).write_text(html, encoding="utf-8")
    return {"page": str(out), "hash": hashlib.sha256(html.encode("utf-8")).hexdigest()[:12]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=("check", "show", "form", "diff", "write", "page"))
    parser.add_argument("file", type=Path, help="setup.json; for `page`, the file to write")
    parser.add_argument("--scope", choices=("personal", "project"))
    parser.add_argument("--project", type=Path)
    parser.add_argument("--form", type=Path)
    parser.add_argument("--answers", type=Path)
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    try:
        if args.command == "page":
            result = page(args.file)
        else:
            setup = load_setup(args.file)
            if args.command == "check":
                result = {"ok": True, "id": setup["id"], "fields": len(setup["fields"])}
            elif args.command == "show":
                result = show(setup, args.project)
            elif args.command == "form":
                if not args.scope and len(setup["scopes"]) > 1:
                    raise SetupError("Say which settings to open: --scope personal or --scope project.")
                result = form(setup, args.scope or setup["scopes"][0], args.project)
            else:
                if not args.form or not args.answers:
                    raise SetupError("Give both --form and --answers.")
                given = load_json(args.form, "The form"), load_json(args.answers, "The answers")
                result = diff(setup, *given, args.project) if args.command == "diff" else write(setup, *given, args.confirm, args.project)
    except SetupError as error:
        print(error, file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
