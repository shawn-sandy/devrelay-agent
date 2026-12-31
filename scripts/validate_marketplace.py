"""Validate the DevRelay package layout without installing an agent."""
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


class UniqueKeySafeLoader(yaml.SafeLoader):
    """Reject mappings that would silently overwrite an earlier setting."""

    def construct_mapping(self, node, deep=False):
        mapping = super().construct_mapping(node, deep=deep)
        keys = set()
        for key_node, _ in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in keys:
                raise yaml.constructor.ConstructorError(
                    "while constructing a mapping", node.start_mark,
                    f"duplicate key {key!r}", key_node.start_mark)
            keys.add(key)
        return mapping


def require(condition, message):
    if not condition:
        raise ValueError(message)


VERSION = r"(\d+\.\d+\.\d+)"
PLUGINS = ("devrelay", "your-skills")
# Where each document states the current version; an Unreleased changelog section has no number, so it is skipped.
DOCUMENTED_VERSIONS = {
    "README.md": rf"^Version {VERSION}(?!\S)",
    "CHANGELOG.md": rf"^## \[{VERSION}\]",
    "docs/usage-guide.md": rf"\bDevRelay v{VERSION} provides\b",
}


def validate(root):
    market = json.loads((root / ".claude-plugin/marketplace.json").read_text(encoding="utf-8"))
    require(market.get("name") == "devrelay", "Unexpected marketplace name")
    require([entry["name"] for entry in market["plugins"]] == list(PLUGINS), f"Expected the plugins {', '.join(PLUGINS)}")
    plugins, manifests = {}, {}
    for entry in market["plugins"]:
        name = entry["name"]
        folder = (root / entry["source"]).resolve()
        require(folder.is_relative_to(root.resolve()), "Plugin source escapes root")
        found = json.loads((folder / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        require(found["name"] == name, f"{name}: plugin name mismatch")
        require(bool(re.fullmatch(r"\d+\.\d+\.\d+", found["version"])), f"{name}: invalid version")
        plugins[name], manifests[name] = folder, found
    hooks = json.loads((plugins["your-skills"] / "hooks/hooks.json").read_text(encoding="utf-8"))
    under = (plugins["your-skills"] / "hooks").resolve()
    require(bool(hooks.get("modules")) and all((under / module).resolve().is_relative_to(under) and (under / module).is_file()
                                               for module in hooks["modules"]),
            "your-skills: hooks.json must name a module that exists")
    # The documents state devrelay's version; the mod has its own.
    plugin, manifest = plugins["devrelay"], manifests["devrelay"]
    for document, pattern in DOCUMENTED_VERSIONS.items():
        stated = re.search(pattern, (root / document).read_text(encoding="utf-8"), re.M)
        require(stated is not None, f"{document}: no current version found")
        require(stated[1] == manifest["version"],
                f"{document}: says {stated[1]} but plugin.json is {manifest['version']}")
    skills = {p.parent.name: p for p in (plugin / "skills").glob("*/SKILL.md")}
    require(set(skills) == {"agent-restore", "agent-sync", "build-task", "build-team", "control-room", "create-setup", "dependency-alerts", "implementation-blueprint", "implementation-brief",
                                "live-verification", "manage-setup", "plan-hub", "repository-security", "wcag-guide"}, "Unexpected skill set")
    for name, file in skills.items():
        content = file.read_text(encoding="utf-8")
        match = re.match(r"^---\n(.*?)\n---\n", content, re.S)
        require(match is not None, f"{name}: missing front matter")
        require(bool(re.search(r"^name: " + re.escape(name) + r"$", match[1], re.M)), f"{name}: name mismatch")
        require(bool(re.search(r"^description: \S", match[1], re.M)), f"{name}: missing description")
        meta = (file.parent / "agents/openai.yaml").read_text(encoding="utf-8")
        try:
            metadata = yaml.load(meta, Loader=UniqueKeySafeLoader)
        except yaml.YAMLError as error:
            raise ValueError(f"{name}: invalid agents/openai.yaml") from error
        require(isinstance(metadata, dict), f"{name}: metadata must be a mapping")
        if "policy" in metadata:
            policy = metadata["policy"]
            require(isinstance(policy, dict), f"{name}: policy must be a mapping")
            require(set(policy) <= {"allow_implicit_invocation"},
                    f"{name}: policy may contain only allow_implicit_invocation")
            if "allow_implicit_invocation" in policy:
                require(type(policy["allow_implicit_invocation"]) is bool,
                        f"{name}: policy.allow_implicit_invocation must be a boolean")
        for key in ("icon_small", "icon_large"):
            icon = re.search(r"^\s+" + key + r": (.+?)$", meta, re.M)
            require(icon is not None, f"{name}: missing {key}")
            value = icon[1].strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
                value = value[1:-1]
            path = (file.parent / value).resolve()
            require(path.is_relative_to(file.parent.resolve()) and path.is_file(), f"{name}: missing or unsafe icon")
    print("DevRelay marketplace structure validated; runtime compatibility not tested.")


if __name__ == "__main__":
    validate(ROOT)
