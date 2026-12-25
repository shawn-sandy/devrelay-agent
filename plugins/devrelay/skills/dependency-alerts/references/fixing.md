# The smallest upgrade that clears a group

`upgrades` in the plan lists each affected copy: the version now, the lowest version that clears its alerts, and where it is installed. Work in the group's own worktree, in the folder that holds the `lockfile`, after `npm ci --ignore-scripts`.

**Use the npm that wrote the lockfile.** An older one drops fields it does not know, such as `libc`, or crashes. If `git diff` shows lines removed that have nothing to do with the package, undo it and repeat with a newer npm, without installing it: `npx npm@11 update <package> --ignore-scripts`. The change to the lockfile should be a few lines per package.

Try these in order and stop at the first that makes `alerts.py cleared` exit with 0.

1. **Dependabot's pull request** (`test-pull-request`): `git fetch origin pull/<number>/head`, check it out, merge the default branch into it locally if it is behind, and run `npm ci --ignore-scripts`. Do not push that merge.
2. **A direct dependency:** `npm install <package>@<version> --ignore-scripts`, with the exact version from the plan. A range such as `^<version>` would fetch the newest one instead. Keep it in `dependencies` or `devDependencies`, and keep the project's style of pinning.
3. **A package something else brought in, when the versions its parents allow include the fix:** `npm update <package> --ignore-scripts`. Only the lockfile changes. npm takes the newest version the parents allow, so read what it chose.
4. **Its parents hold it back:** `npm explain <package>` shows them. Upgrade the nearest parent that allows the fixed version, to the lowest version that does.
5. **No parent allows it yet:** an `overrides` entry in `package.json`, limited to the parent that needs it: `"overrides": { "<parent>": { "<package>": "<version>" } }`. This runs the parent with a version its authors did not test, so treat it as a step that can break, and say so in the pull request.

Then:

- Run `npm ci --ignore-scripts` once more, so the lockfile is proven to install from nothing.
- `git diff --stat` shows only `package.json` and the lockfile. If the fix needs any other file, such as code for a new major version, it is not this skill's to make: go to step 6 and recommend the change.
- Read `changed` from `cleared`. npm may move other packages along. If one of them makes a major step, undo and name exact versions.
- Never use `npm audit fix --force`, `--legacy-peer-deps` or `--force`. A peer dependency conflict is a finding: the packages must move together, or the upgrade is not possible yet.
- Never regenerate the whole lockfile. That upgrades everything at once and proves nothing about this fix.

A major upgrade is always alone in its group, with only the packages that must move with it.
