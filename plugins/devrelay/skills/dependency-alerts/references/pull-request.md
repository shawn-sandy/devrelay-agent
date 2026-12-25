# The pull request

One group, one branch, one pull request, against the default branch. The branch is the group's `branch`, exactly.

Before you push, check that no open pull request has that branch. Follow the repository's own commit and pull request rules, and its template if it has one. Run its commit hooks; never skip them.

**Title:** the repository's commit style, for example `fix(deps): upgrade tar to 7.5.24 to clear 7 security alerts`.

**Body:**

```markdown
Upgrades tar from 7.5.13 to 7.5.24. It is brought in by @netlify/build; the app does not use it directly.

**Clears these alerts**

- [#224](alert link): high, <the advisory's title>

**Checked before and after**

<the table from compare.md>

<Already failing before the fix, Not checked, and each difference you looked at with the reason it is harmless>

**Pictures**

![The dashboard at computer size, before and after](link)

Other packages that moved: <from `changed`, or "none">.
Not merged automatically: this needs your review.
```

- Name only alerts that `cleared` reports as cleared. In a public repository, say nothing about the ones that remain.
- Link the alert, and use the advisory's title as plain text. Put no `@` before a person's name, and wrap package names such as `@scope/name` in backticks so that nobody is notified.
- Show the pages that matter most, at both sizes: three to six pairs. Say how many others were checked.

## Showing the pictures

GitHub has no command for attaching a picture. Put the chosen files from `compare-<group>/pairs` in a commit that is not part of the fix, and link to that commit:

1. In a new empty folder, `git init`, add the pictures, commit, and push that commit to its own branch in the same repository, `<fix branch>-pictures`. It shares no history with the app, so nothing lands in the default branch when the fix merges.
2. Link each one by its commit: `https://github.com/OWNER/REPO/blob/<commit>/<file>?raw=true`. In a private repository only people with access see them.
3. Say in the pull request that the pictures branch can be deleted after the merge.

If any branch, and not only a pull request, starts a deployment in that repository, or its rules do not allow this, leave the pictures out, say so in the pull request and give them to the developer in your reply. The pictures show sample data only; look at each before you push it.
