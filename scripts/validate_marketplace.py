"""Validate the DevRelay package layout without installing an agent."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(root):
    market = json.loads((root / ".claude-plugin/marketplace.json").read_text())
    require(market.get("name") == "devrelay", "Unexpected marketplace name")
    require(len(market["plugins"]) == 1, "Expected one plugin")
    entry = market["plugins"][0]
    plugin = (root / entry["source"]).resolve()
    require(plugin.is_relative_to(root.resolve()), "Plugin source escapes root")
    manifest = json.loads((plugin / ".claude-plugin/plugin.json").read_text())
    require(manifest["name"] == entry["name"] == "devrelay", "Plugin name mismatch")
    require(bool(re.fullmatch(r"\d+\.\d+\.\d+", manifest["version"])), "Invalid version")
    skills = {p.parent.name: p for p in (plugin / "skills").glob("*/SKILL.md")}
    require(set(skills) == {"implementation-brief", "live-verification"}, "Unexpected skill set")
    for name, file in skills.items():
        content = file.read_text()
        match = re.match(r"^---\n(.*?)\n---\n", content, re.S)
        require(match is not None, f"{name}: missing front matter")
        require(bool(re.search(r"^name: " + re.escape(name) + r"$", match[1], re.M)), f"{name}: name mismatch")
        require(bool(re.search(r"^description: \S", match[1], re.M)), f"{name}: missing description")
        meta = (file.parent / "agents/openai.yaml").read_text()
        for key in ("icon_small", "icon_large"):
            icon = re.search(r"^\s+" + key + r": (\S+)$", meta, re.M)
            require(icon is not None, f"{name}: missing {key}")
            path = (file.parent / icon[1]).resolve()
            require(path.is_relative_to(file.parent.resolve()) and path.is_file(), f"{name}: missing or unsafe icon")
    print("DevRelay marketplace structure validated; runtime compatibility not tested.")


if __name__ == "__main__":
    validate(ROOT)
