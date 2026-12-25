#!/usr/bin/env python3
"""Put a setup into a plugin or beside a skill, so the people it is shared with do not need DevRelay.

Standard library only (Python 3.9+). It copies the manage-setup skill, which must sit beside this skill's folder.

  python3 bundle.py TARGET --setup FILE               # what would be written, as JSON; nothing is changed
  python3 bundle.py TARGET --setup FILE --write       # write it
  python3 bundle.py TARGET --setup FILE --look FOLDER --write      # and give the form the plugin's own look
  python3 bundle.py TARGET --write                    # update the copy to this DevRelay version, and keep its setup.json and look

TARGET is a plugin's folder, a skill's folder, or a folder of skills. In a plugin the copy is called `setup`; beside a lone
skill it is `<skill>-setup`. `--name` picks another name. A setup for a mod also gets a typed reader, `setup-settings.ts`,
at `--reader` or in the plugin's hooks folder.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[2] / "manage-setup"
MARK = "copied-from.json"
FILES = ("SKILL.md", "LICENSE.txt", "assets/icon.svg", "assets/setup.html", "assets/setup.js", "references/data.md", "scripts/setup.py")
MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json")
NAME_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


class BundleError(Exception):
    """Something the developer has to settle. The message is shown as it is."""


def load_script():
    if not all((SOURCE / name).is_file() for name in FILES):
        raise BundleError("The manage-setup skill is missing beside create-setup. Install the whole DevRelay plugin, or put both skill folders side by side.")
    spec = importlib.util.spec_from_file_location("manage_setup", SOURCE / "scripts/setup.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    return script


def digest(data):
    return hashlib.sha256(data).hexdigest()


def manifest_of(folder):
    """The plugin's name, or None when the folder is not a plugin."""
    for name in MANIFESTS:
        if (folder / name).is_file():
            try:
                found = json.loads((folder / name).read_text(encoding="utf-8")).get("name")
            except (ValueError, AttributeError):
                found = None
            if not isinstance(found, str) or not found:
                raise BundleError(f"{folder / name} could not be read, or has no name.")
            return found
    return None


def locate(target, name=None):
    """(folder for the copy, plugin folder or None, what the setup belongs to)"""
    target = Path(target).resolve()
    if not target.is_dir():
        raise BundleError(f"There is no folder at {target}.")
    for folder in (target, target.parent, target.parent.parent):
        plugin = manifest_of(folder)
        if plugin and (folder == target or (target / "SKILL.md").is_file() or target.name == "skills"):
            return folder / "skills" / (name or "setup"), folder, plugin
    if (target / "SKILL.md").is_file():
        return target.parent / (name or f"{target.name}-setup"), None, target.name
    if name and list(target.glob("*/SKILL.md")):
        return target / name, None, name
    raise BundleError(f"{target} is not a plugin or a skill. Give the plugin's folder or the skill's folder.")


def skill_text(source, name, owner, title, spoken=None, compatibility=None):
    """manage-setup's instructions under the copy's own name. Only the front matter, the heading and the words people say change."""
    description = (f'Open, change, save or show the settings of {owner}. Use for "open setup", "open {owner} setup", "update setup", '
                   f'"change a {owner} setting", "save my setup" or "show my setup".')
    if spoken:  # the plugin has another skill that answers to "setup"
        description = (f'Open, change, save or show the settings of {owner}. Use for "open {spoken}", "update {spoken}", "change my {spoken}", '
                       f'"save my {spoken}" or "show my {spoken}".')
        source = re.sub(r'(?<=")((?:open|update|[Ss]ave my|show my)) setup\b', lambda found: f"{found[1]} {spoken}", source)
    # Single-quoted, because some plugins' own checks ask for that.
    extra = "compatibility: '" + compatibility.replace("'", "''") + "'\n" if compatibility else ""
    text, count = re.subn(r"\A---\n.*?\n---\n\n# [^\n]*\n",
                          lambda _: f"---\nname: {name}\ndescription: {json.dumps(description, ensure_ascii=False)}\n{extra}---\n\n# {title}\n", source, flags=re.S)
    if count != 1:
        raise BundleError("manage-setup's SKILL.md does not start as expected.")
    return text


def openai_text(name, title, owner, spoken=None):
    quote = json.dumps
    opens = f"the {spoken}" if spoken else "the setup"
    return ("interface:\n"
            f"  display_name: {quote(title, ensure_ascii=False)}\n"
            f"  short_description: {quote(f'Change {owner} settings in a form or by asking', ensure_ascii=False)}\n"
            f"  default_prompt: {quote(f'Use ${name} to open {opens} so I can change the settings.', ensure_ascii=False)}\n"
            "  icon_small: assets/icon.svg\n  icon_large: assets/icon.svg\n"
            "policy:\n  allow_implicit_invocation: true\n")


def version():
    try:
        return json.loads((SOURCE.parents[1] / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))["version"]
    except (OSError, ValueError, KeyError):
        return "unknown"


# ---- The typed reader for a mod

READER_HEAD = """// Made by DevRelay create-setup from setup.json. Do not edit: run create-setup again after changing the setup.
// Reads the settings a person saved with this plugin's setup. Everything in a file is data and is checked here.

%(type)s

/** What the reader needs. Claude Code passes a mod an object that has these. */
export type SettingsHost = {
  env: { get(name: string): Promise<string | undefined> }
  fs: { exists(path: string): Promise<boolean>; read(path: string): Promise<unknown> }
}

type Saved = { path: string; data: Record<string, unknown> }

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === 'object' && value !== null && !Array.isArray(value)
%(guards)s

/** The settings in force: a project value wins over a personal one, and anything missing or unusable is the default.
 *  Read them each time they are needed, so a change counts at once. `problems` names files and settings that were not used. */
export async function readSetup(host: SettingsHost, project?: string): Promise<{ settings: SetupSettings; problems: string[] }> {
  const problems: string[] = []
  const saved: Saved[] = []
  const load = async (path: string, keys: readonly string[]): Promise<void> => {
    try {
      if (!(await host.fs.exists(path))) return
      const data: unknown = JSON.parse(String(await host.fs.read(path)))
      if (!isObject(data)) throw new Error('it does not hold settings')
      // Only the settings this file holds: the same name elsewhere in it belongs to something else.
      saved.push({ path, data: Object.fromEntries(Object.entries(data).filter(([key]) => keys.includes(key))) })
    } catch (error) {
      problems.push(`${path} was not used: ${error instanceof Error ? error.message : String(error)}`)
    }
  }
  const pick = <T>(key: string, fits: (value: unknown) => value is T, fallback: T): T => {
    for (const { path, data } of saved) {
      const value = Object.hasOwn(data, key) ? data[key] : undefined
      if (value === undefined || value === null) continue
      if (fits(value)) return value
      problems.push(`${path}: ${key} was not used, because its value does not fit`)
    }
    return fallback
  }
"""


# The same rules as value_problem in setup.py. Only the checks a setup needs go in, because an unused one fails a strict project's type check.
GUARDS = {
    'CONTROL': 'const CONTROL = /[\\x00-\\x08\\x0b-\\x1f\\x7f-\\x9f\\u2028\\u2029]/',
    'SECRET': 'const SECRET = /%s/',
    'isText': "const isText = (required: boolean) => (value: unknown): value is string =>\n  typeof value === 'string' && [...value].length <= 10000 && !CONTROL.test(value) && !SECRET.test(value) && (!required || value.trim() !== '')",
    'isLine': "const isLine = (required: boolean) => (value: unknown): value is string => isText(required)(value) && (value.trim() === '' || !value.includes('\\n'))",
    'isEnvName': "const isEnvName = (required: boolean) => (value: unknown): value is string => isText(required)(value) && (value.trim() === '' || /^[A-Z_][A-Z0-9_]*$/.test(value))",
    'isColor': "const isColor = (required: boolean) => (value: unknown): value is string => isText(required)(value) && (value.trim() === '' || /^#[0-9a-fA-F]{6}$/.test(value))",
    'isList': 'const isList = (required: boolean) => (value: unknown): value is string[] =>\n  Array.isArray(value) && value.length <= 500 && (!required || value.length > 0) && value.every(isLine(true))',
    'isToggle': "const isToggle = (value: unknown): value is boolean => typeof value === 'boolean'",
    'isNumber': "const isNumber = (min: number, max: number) => (value: unknown): value is number => typeof value === 'number' && value >= min && value <= max",
    'isOneOf': 'const isOneOf = <T extends string>(options: readonly T[]) => (value: unknown): value is T => options.some(option => option === value)',
    'isSomeOf': 'const isSomeOf = <T extends string>(options: readonly T[], required: boolean) => (value: unknown): value is T[] =>\n  Array.isArray(value) && (!required || value.length > 0) && value.every(isOneOf(options))',
}
NEEDS = {"isText": ("CONTROL", "SECRET"), "isLine": ("isText",), "isEnvName": ("isText",), "isColor": ("isText",), "isList": ("isLine",), "isSomeOf": ("isOneOf",)}


def reader_text(setup, script):
    """TypeScript that reads this setup's JSON files with exact types."""
    if any(o["format"] != "json" for o in setup["outputs"]):
        raise BundleError("A mod reads JSON, so every output must have the format json.")
    fields = setup["fields"]
    types, lines = [], []
    names = {f["key"]: f"value{i}" for i, f in enumerate(fields)}
    js = lambda value: json.dumps(value, ensure_ascii=False)
    for field in fields:
        kind, key, default = field["type"], field["key"], field.get("default")
        fallback = js(default if default is not None else script.blank(field))
        required = js(bool(field.get("required")))
        options = " | ".join(js(o) for o in field.get("options", []))
        if kind == "number":
            shown, fits = "number", f"isNumber({js(field['min']) if 'min' in field else '-Infinity'}, {js(field['max']) if 'max' in field else 'Infinity'})"
            if default is None:
                shown += " | null"
        elif kind == "toggle":
            shown, fits = "boolean", "isToggle"
        elif kind == "choice":
            allowed = list(field["options"])
            if not (field.get("required") and default):  # it may be empty
                allowed.append("")
                options += ' | ""'
            shown, fits = options, f"isOneOf<{options}>({js(allowed)})"
        elif kind == "choices":
            shown, fits = f"({options})[]", f"isSomeOf<{options}>({js(field['options'])}, {required})"
        elif kind == "list":
            shown, fits = "string[]", f"isList({required})"
        else:
            shown, fits = "string", f"{ {'long-text': 'isText', 'env-name': 'isEnvName', 'color': 'isColor'}.get(kind, 'isLine') }({required})"
        when = field.get("showWhen")
        types.append(f"  /** {field['label'].replace('*/', '* /')} */\n  {js(key)}{'?' if when else ''}: {shown}")
        value = f"pick<{shown}>({js(key)}, {fits}, {fallback})"
        if when:
            value = f"{names[when['key']]} === {js(when['is'])} ? {value} : undefined"
        lines.append(f"  const {names[key]} = {value}")
    paths = []
    keys_of = lambda output: js(output.get("fields") or [f["key"] for f in fields])
    if "project" in setup["scopes"]:
        for output in setup["outputs"]:
            place = output["path"] if output.get("at") == "project-root" else f"{script.FOLDER}/{setup['id']}/{output['path']}"
            paths.append(f"  if (project) await load(`${{project}}/{place}`, {keys_of(output)})")
    if "personal" in setup["scopes"]:
        paths.append("  const home = (await host.env.get('HOME')) ?? (await host.env.get('USERPROFILE'))")
        paths += [f"  if (home) await load(`${{home}}/{script.FOLDER}/{setup['id']}/{o['path']}`, {keys_of(o)})" for o in setup["outputs"]]
    result = []
    for field in fields:
        name = names[field["key"]]
        result.append(f"      ...({name} !== undefined && {{ {js(field['key'])}: {name} }})," if field.get("showWhen") else f"      {js(field['key'])}: {name},")
    head = READER_HEAD.replace("%(type)s", "export type SetupSettings = {\n" + "\n".join(types) + "\n}")
    checks = "\n".join(lines)
    needed = {name for name in GUARDS if re.search(rf"\b{name}\b", checks)}
    for name in reversed(list(GUARDS)):  # a check comes after those it uses
        needed |= set(NEEDS.get(name, ())) if name in needed else set()
    head = head.replace("%(guards)s", "\n".join(text.replace("%s", script.SECRET_VALUE_RE.pattern) for name, text in GUARDS.items() if name in needed))
    return (head + "\n".join(paths) + "\n" + "\n".join(lines) + "\n  return {\n    settings: {\n" + "\n".join(result) + "\n    },\n    problems,\n  }\n}\n")


# ---- Making the copy

def look_files(folder, script):
    """The files a look uses, as {path in the copy: bytes}, and the names of the others, which stay behind."""
    folder = Path(folder)
    if not (folder / "look.css").is_file():
        raise BundleError(f"There is no look.css in {folder}.")
    every = sorted(folder.rglob("*"))
    links = [p.relative_to(folder).as_posix() for p in every if p.is_symlink()]
    if links:  # a link could put a private file from elsewhere into a shared plugin
        raise BundleError(f"The look may not hold links: {', '.join(links)}. Put the real files there.")
    used = set()
    script.look(folder, used)
    rest = [p.relative_to(folder).as_posix() for p in every if p.is_file() and not p.name.startswith(".")]
    return {"look/" + n: (folder / n).read_bytes() for n in sorted(used)}, [n for n in rest if n not in used]


def bundle(target, setup_file=None, name=None, reader=None, write=False, look=None):
    script = load_script()
    if name is not None and not NAME_RE.fullmatch(name):
        raise BundleError("The name must be lowercase letters, digits and hyphens.")
    folder, plugin, owner = locate(target, name)
    if folder == SOURCE or SOURCE in folder.parents:
        raise BundleError("This is DevRelay's own setup. Edit its setup.json instead of copying it.")
    old = None
    if folder.is_symlink():
        raise BundleError(f"{folder} is a link, so nothing is written through it.")
    if folder.exists():
        try:
            old = json.loads((folder / MARK).read_text(encoding="utf-8"))
            if old.get("skill") != "devrelay:manage-setup" or not isinstance(old.get("files"), dict):
                old = None
        except (OSError, ValueError, AttributeError):
            old = None
        if old is None:
            raise BundleError(f"{folder} already exists and was not made by create-setup, so it was left alone. Choose another name with --name.")
        edited = [n for n, was in old["files"].items() if n in FILES + ("agents/openai.yaml",) and (folder / n).is_file() and digest((folder / n).read_bytes()) != was]
        if edited:
            raise BundleError(f"These files in {folder} were edited by hand: {', '.join(edited)}. Move those changes elsewhere, delete the files, and run this again.")
    if setup_file is None and old is None:
        raise BundleError("Give the setup with --setup.")
    raw = Path(setup_file or folder / "setup.json")
    try:
        setup = script.load_setup(raw)
    except script.SetupError as error:
        raise BundleError(str(error)) from error

    try:
        # A look is refused here, not when someone opens their form.
        style, left = look_files(look, script) if look else ({}, [])
        if not look:
            script.look(folder / "look")
    except script.SetupError as error:
        raise BundleError(str(error)) from error
    spoken = setup.get("spokenName")
    files = {n: (SOURCE / n).read_bytes() for n in FILES if n != "SKILL.md"}
    files["SKILL.md"] = skill_text((SOURCE / "SKILL.md").read_text(encoding="utf-8"), folder.name, owner, setup["title"], spoken, setup.get("compatibility")).encode("utf-8")
    files["agents/openai.yaml"] = openai_text(folder.name, setup["title"], owner, spoken).encode("utf-8")
    mark = {"skill": "devrelay:manage-setup", "version": version(), "source": "https://github.com/shawn-sandy/devrelay-agent",
            "note": "Copied by create-setup. Change setup.json and the look folder, not the other files; create-setup replaces them on an update.",
            "files": {n: digest(data) for n, data in sorted(files.items())}}
    files["setup.json"] = raw.read_bytes()
    files.update(style)
    out = {folder / n: data for n, data in files.items()}
    if setup["usedBy"] == "mod":
        if not reader and old and isinstance(old.get("reader"), str):
            reader = folder / old["reader"]  # where the last run put it
        place = Path(reader).resolve() if reader else (plugin / "hooks/setup-settings.ts" if plugin else None)
        if place is None:
            raise BundleError("Say where the mod's reader goes with --reader.")
        if place.suffix != ".ts":
            raise BundleError("The reader is TypeScript, so --reader must end in .ts.")
        if place.exists() and "Made by DevRelay create-setup" not in place.read_text(encoding="utf-8", errors="replace"):
            raise BundleError(f"{place} already exists and was not made by create-setup, so it was left alone.")
        out[place] = reader_text(setup, script).encode("utf-8")
        mark["reader"] = Path(os.path.relpath(place, folder)).as_posix()
    elif reader:
        raise BundleError("Only a setup with usedBy mod gets a reader.")
    out[folder / MARK] = (json.dumps(mark, indent=2) + "\n").encode("utf-8")
    result = {"name": folder.name, "belongsTo": owner, "folder": str(folder), "version": mark["version"],
              "was": old.get("version") if old else None, "files": sorted(str(p) for p in out), "written": write}
    if left:
        result["notCopied"] = left  # files in the look folder that look.css does not use
    if write:
        folder.parent.mkdir(parents=True, exist_ok=True)
        # Build it beside its place and swap it in, so a stop half way never leaves a broken skill.
        temp = Path(tempfile.mkdtemp(dir=folder.parent, prefix=".setup-"))
        outside = {path: path.read_bytes() if path.exists() else None for path in out if folder not in path.parents}
        try:
            fresh = temp / "new"
            if folder.exists():
                shutil.copytree(folder, fresh)  # keeps files the developer added
                if look:
                    shutil.rmtree(fresh / "look", ignore_errors=True)  # the new look replaces the whole old one
            for path, data in out.items():
                if path not in outside:
                    place = fresh / path.relative_to(folder)
                    place.parent.mkdir(parents=True, exist_ok=True)
                    place.write_bytes(data)
            for path in outside:
                path.parent.mkdir(parents=True, exist_ok=True)
                script.replace_file(path, out[path], 0o644)
            if folder.exists():
                folder.rename(temp / "old")
            fresh.rename(folder)
        except BaseException:
            if (temp / "old").exists() and not folder.exists():
                (temp / "old").rename(folder)
            for path, before in outside.items():
                if before is None:
                    path.unlink(missing_ok=True)
                elif path.read_bytes() != before:
                    script.replace_file(path, before, 0o644)
            raise
        finally:
            shutil.rmtree(temp, ignore_errors=True)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("target", type=Path)
    parser.add_argument("--setup", type=Path)
    parser.add_argument("--name")
    parser.add_argument("--reader", type=Path)
    parser.add_argument("--look", type=Path, help="a folder with look.css and its fonts")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    try:
        print(json.dumps(bundle(args.target, args.setup, args.name, args.reader, args.write, args.look), indent=2))
    except BundleError as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
