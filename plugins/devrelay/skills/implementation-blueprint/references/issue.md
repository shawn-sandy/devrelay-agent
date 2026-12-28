# Offering an issue for an approved record

Load this before you ask for approval of an implementation brief or blueprint, and again when you build from a record whose `issue:` is a link. Both skills and every builder follow the same rules. The issue is a short summary with a link; the markdown record is the only full copy and stays the source of truth.

## When to ask

Ask as part of the approval question, so nothing can take its place. Offer three answers: "Approve and create an issue in owner/name, at Medium priority", "Approve only" and "Request changes". The first is a yes to both; save the approved record, push it (see Push the spec first), then create the issue. "Approve only" is a no to the issue. After a plain "approved", ask once on its own, as soon as the record is saved and before any question about building or merging. The check and the plugin's hook warn about an approved record with no `issue:` key, if it was created on or after 2026-12-25.

Offer the approval alone, with no issue:

- about a draft that is not ready for approval, or after the developer asked for changes;
- when the front matter already has `issue:`, whether a link or `none`;
- when the work started from an existing issue. Record that issue as below and skip the question. Do not edit its title or body.

Look up the record's own repository (its `repo:` key, or the origin remote) and whether it is public. Take the record's `priority:` as the suggestion, or pick one if it has none (see Priority). `priority: none` means the developer wants none: suggest none, and ask without it. When the issue is asked about on its own, ask in whatever way the host asks questions: "Create an issue for this in owner/name, at Medium priority? <why, in a few words>" Add that a yes also pushes the spec, and only that file, so the issue can link to it. If the repository is public, add that anyone will be able to read the issue and the spec. If you cannot tell, say so.

When a blueprint was split into parts, ask once for all of them ("Create an issue for each of the 2 parts in owner/name, at Medium priority?"), create one issue per part, and record each in its own part.

A plain approval is not a yes to the issue. If the developer approved and asked to build in one go, ask, and start building without waiting for the answer.

- **Yes:** push the spec, create the issue at the suggested priority, then record it.
- **Yes, with another priority** ("make it high"): save it as `priority:` before creating the issue, so it is kept if creating fails. "No priority" creates the issue without one and saves `priority: none`.
- **No:** set `issue: none` in the front matter, so no later session asks again. Commit and push nothing.
- **No answer, or no one to ask:** create nothing and leave `issue:` out. Do not ask again in this session.

## Priority

Suggest one priority, never a list: Urgent, High, Medium or Low. It is saved as `priority:` with the first draft, whether or not an issue follows.

- **Urgent:** something people rely on is broken, unsafe or losing data now.
- **High:** it blocks other work or has a near deadline.
- **Medium:** wanted soon, and nothing waits on it. Use this when the record does not point elsewhere.
- **Low:** nice to have.

Go by the record and what the developer said, and give that as the reason. If the repository has its own names (such as `P1` or `priority: high`), suggest the closest one by its own name.

Set the chosen priority where the repository already keeps it, trying these in order and stopping at the first that works:

1. Its Priority field on issues, if it has one and the host's tool can set it.
2. Its existing priority label.

Never create a priority field, an option or a label. If there is neither, or setting it fails, create the issue anyway, keep the priority in the record, and say so in one line. On a public repository, a field may be hidden from people outside it; do not add a label to make up for that.

## Push the spec first

The issue is only as good as its link, so the spec goes to the host before the issue is created. The yes to the issue covers this and nothing more: one file, on the branch the work will be built on, never the default branch.

First see where you are. On the default branch, or on no branch, make the work branch, named the way the repository names its branches. On the branch this work will be built on, stay there. Then:

```sh
git fetch origin &&
test "$(git rev-list --count HEAD --not --remotes=origin FETCH_HEAD)" = 0 &&
git switch -c <branch> &&
git add -- <spec> &&
git commit --only -m "docs: approve the spec for <title>" -- <spec> &&
git push -u origin HEAD &&
git rev-parse HEAD
```

- Each line runs only if the one before it worked. If you run them one at a time, stop at the first that fails.
- The `test` line stops when there are unpushed commits: they are someone's work, and they would go up too. Push nothing then. (`FETCH_HEAD` covers a clone that does not track the remote's branches.)
- Leave out `git switch` when you stay on a branch. It keeps uncommitted changes where they are.
- `--only` commits the spec and leaves every other change alone, staged or not. For a blueprint in parts, give every part's file: all of them go in one commit on the first part's branch.
- The last line is the commit to link.

**On a branch for other work,** do not mix the two. Make the work branch in a temporary worktree (`git worktree add -b <branch> <temporary folder> origin/<default branch>`), move the spec to the same path there (and any before screenshot it names, which stays uncommitted), and run the commands from `git add` on in that folder. Remove the worktree once the issue is recorded, and tell the developer which branch holds the spec.

**It cannot be pushed** (no remote, no permission, unpushed commits, an ignored folder, or no git): say why in one line, create the issue with the path as plain text, and leave the rest of the repository as it was. Never force a push or change a setting to get a link.

If the push itself was refused, the commit and the new branch already exist. Undo them; the spec and every other change stay as they were:

```sh
git reset --soft HEAD~1 &&
git restore --staged -- <spec> &&
git switch - &&
git branch -D <branch>
```

Leave out the last two lines when you stayed on a branch.

## Create it

Use the issue tool the host has (a connector, or a command-line tool such as `gh` or `glab`), in the repository named in the question. Before creating, search its open issues for the same title; if one is there, ask whether to link that one instead. Create one issue, never one per lane or step.

- **Title:** the record's title, without `Implementation brief:` or `Blueprint:`.
- **Body:** a short summary and the links, nothing else:

```markdown
<two to four plain sentences: what will change, for whom, and why>

**Brief:** <link to the markdown file; write **Blueprint:** for a blueprint>
**Page:** [artifact page](<url>). It is private unless shared; to see it, comment here to ask <developer> for access.
```

- **Summary:** write it from the goal or objective, for someone who has not seen the spec. Leave out the scope list, steps, constraints and acceptance criteria: they are one link away, and a copy goes out of date.
- **Spec link:** link the file at the pushed commit (`https://<host>/owner/name/blob/<commit>/<path>` on GitHub), because a branch link breaks when the branch is deleted. If it could not be pushed, write the path as plain text, and after the push that contains it, edit the issue to replace the path with that link.
- **Page line:** only when the record has an artifact page; use the address on its `**View:**` line. `<developer>` is the name or login of the person who owns the page, without an `@`. Creating the issue never shares the page.
- Put nothing in the issue that is not in the record.

If there is no issue tool, or creating fails, give the title and body in one copy-ready block, say why, and carry on. Leave `issue:` out; when the developer gives you the address of the issue they made, record it.

## Record it

1. Set `issue: <url>` in the front matter, and make `priority: <name>` match the priority chosen, even if it could not be set on the issue.
2. Put `**Issue:** [#<number>](<url>)` under the title, below the `**View:**` line if there is one, with a blank line between them.
3. If the spec was pushed, commit this change the same way (`git add`, `git commit --only`, `git push`, that one file), so the pushed spec names its issue.
4. Refresh the view the way this record is always refreshed (`sync.md` for a blueprint, the brief skill's `references/delivery.md` for a brief). For `issue: none`, refresh with the next update.
5. If building has already started when the issue is recorded, catch up now: add the in-progress label, and add the issue line to the description of every open pull request that builds the record, as While building describes. If the record is already `built` or `done`, skip the label.

## While building

This applies only when `issue:` is a link. If any of it fails, say so in one line and keep building.

- **Where to build:** on the branch that already holds the spec, if approval pushed it, so the spec and the work arrive in one pull request. Read scope and criteria from the spec, never from the issue.
- **Building starts** (`status: in-progress`): add the repository's own in-progress label to the issue. Look for one first, in any spelling (`in progress`, `in-progress`, `status: in progress`); create `in progress` only when there is none.
- **Pull requests:** every pull request that builds the record names the issue in its description from the moment it opens: `Refs #<number>` while any step or build check is open, `Closes #<number>` once the record is `built`. When that happens after the pull request opened, change `Refs` to `Closes` in its description. If the work spans several pull requests, only the last one says `Closes`. If the issue is in another repository, write `owner/name#<number>`. A host closes the issue only when the pull request merges into the default branch; for any other base, say that the issue has to be closed by hand.
- **Parked or finished** (`branch:` removed, or `status: built` or `done`): remove the label.

The priority is set once, when the issue is created: do not change it later, and do not add one to an issue that already existed. Apart from it and the in-progress label, add no labels and set no fields. Do not copy ticks to the issue, assign people or change project boards.
