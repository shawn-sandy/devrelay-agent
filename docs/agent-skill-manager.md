# Agent Skill Manager

A Claude Code panel that lists your skills and plugins and installs them from the marketplace each one came from. It is for moving to another computer, such as a work machine signed in to a company account.

It is part of the `devrelay` plugin and works in Claude Code only. It can install Codex plugins too, but the panel itself does not run in Codex.

## Install

```bash
claude plugin marketplace add shawn-sandy/devrelay-agent
claude plugin install devrelay@devrelay
```

## Save your list

On the computer that has your setup, in a Claude Code session:

```
/agent-skill-manager save
```

This writes `reference/my-skills.md` in your Claude folder (`~/.claude` unless `CLAUDE_CONFIG_DIR` says otherwise): each item, where it installs from, the commands that install it, and why the others have none. Secrets, email addresses and home paths are removed. The file can still name private plugins, so keep it private. A Claude Code backup made with Agent Sync holds it, and a shared copy does not.

Your claude.ai account records only the name of a marketplace, so a source comes from the marketplaces recorded on this computer. To add those of an older computer, give its `settings.json` once. Later saves keep what it added.

```
/agent-skill-manager save ~/old-mac/settings.json
```

An upload has no source of its own. If you also publish one as a plugin, say which in `agent-skill-manager.json` in your Claude folder:

```json
{
  "matches": {
    "my-upload": { "repo": "owner/name", "marketplace": "marketplace-name", "plugin": "plugin-name" }
  }
}
```

## Get the list on the other computer

Take only the list file from your backup repository. Replace `NAME` with the branch your old computer backs up to.

```bash
git clone YOUR-BACKUP-REPOSITORY agent-backup
```

```bash
mkdir -p ~/.claude/reference && git -C agent-backup show origin/machines/NAME:claude/reference/my-skills.md > ~/.claude/reference/my-skills.md
```

Git may warn that it could not check anything out from a backup repository. That is expected: the second command reads the one file from your computer's branch.

## Use it

Say `show me skills`, or run `/agent-skill-manager`. In a terminal, press the key shown in `[ ]`. If the panel does not take the keys, press ctrl+x then Tab first.

**Install** shows the source and the exact commands, and runs nothing until you confirm. An install is for that computer only. A marketplace name that already points somewhere else on the computer is flagged and not installed from. There is no update or remove.

To read the list from another place, add `"listPath": "~/path/to/my-skills.md"` to `agent-skill-manager.json` in your Claude folder.

## Where the panel cannot run

If your company blocks mods, open `my-skills.md` as text and copy the commands. Copied commands skip the panel's marketplace check: first run `claude plugin marketplace list` (or `codex plugin marketplace list`), and if the marketplace name already points somewhere else, run neither line. If it blocks a marketplace, the refusal is shown; Agent Skill Manager does not work around it.
