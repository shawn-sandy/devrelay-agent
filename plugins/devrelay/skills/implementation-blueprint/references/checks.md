# Running the checks, built and done, and merging unfinished work

Briefs and blueprints share these rules. Load this while drafting acceptance criteria, before a pull request opens, before a merge, and after a release.

## While drafting: who runs each check, and how

Settle how you will run each acceptance check, and write it so that you can: a command, a browser, a simulator, an app you can open, a second session with test data. Then sort it:

- **You can run it:** it is an acceptance criterion, called a build check.
- **Only a person can make it** (how something looks or sounds to them, a device with no simulator, an account you may not use): it is a task under Developer handoff, not a criterion.
- **It needs a machine or access you do not have yet** (a Windows computer, a test account): it stays a criterion, and getting you that access is a Before starting task. If it never comes, the check gets a `Blocked:` line.
- **It works only on the installed version:** it is a criterion that starts with `After release:`.

Write one thing per check, and say how it will be proven: a command, a run of the app, a rendered page.

- Split a check that packs in several outcomes, so that one failure leaves one box open.
- If the build can prove part of a check with stand-in data and the rest needs the installed app or a person, write separate checks: "Finds the shared folder and downloads nothing (stand-in folder)" and "After release: on a Mac with the model installed, choosing it downloads nothing".

Needing an app, a browser, a simulator, a sign-in that is already there or a long wait does not make a check the developer's.

## Before a pull request opens: run every open check

Do this too when you stop without a pull request. Try every open check that can run before the release, and tick it only on evidence. Fix a check that fails. One you cannot finish stays open, with an indented `Blocked:` line under it that says what you tried and what stopped it:

```markdown
- [ ] A photo taken in the app appears in the list.
  Blocked: ran the flow in two simulators; neither has a camera, and no real device is connected.
- [ ] After release: the installed plugin shows the new command.
```

"Not run yet", "needs the app" and "out of time" are not reasons: run it. Remove the line when the check passes.

If a check turns out to need a person, move that part to Before merging under Developer handoff, tell the developer at once, and keep what you can run as the criterion. Never move a check only because it is hard or fails.

## Run the finished result once

Before a record becomes `built`, run what you built once from start to finish, the way its user would, and not only its parts. This is the walk in the record's Verification section. Note briefly what you ran and what you saw there, in a `Ran:` line after a blank line. This is a brief; in a blueprint the section starts with the heading `## Verification` instead:

```markdown
**Verification:** Sign up in the running app with a test address. One welcome mail arrives, and its link opens the account.

Ran: signed up in the local app with a test address; one mail arrived and its link opened the account.
```

A brief created before 2026-12-26 may have the walk as its last build check instead; the `Ran:` line then goes under that check. If you cannot do the walk, add a build check for it, unless there is one, and leave it open with a `Blocked:` line. The check script and the hook warn about a `built` or `done` record created on or after 2026-12-25 that has no `Ran:` line, and the hook does not set either status without it.

## Built, then done

- **`built`:** every build check is ticked, and every step of a blueprint. Coding is finished and it can merge. `After release:` checks and developer tasks do not hold it back. A build check with a `Blocked:` line, or accepted at a merge, does.
- **`done`:** everything is ticked, also the `After release:` checks and the developer's tasks. A task stays unticked until the developer confirms it.

The page shows three lists: Build checks, After release, and Yours. Its bar is for the build only, with the rest counted beside it: "Built, 2 after release, 2 waiting on you".

## Before a merge: show what is unfinished

1. Read the record again, then show the developer every open build check and step with its reason, and every open Before merging task. Leave none out and do not sum them up as a number. With nothing open, say so. List the open `After release:` checks and After merge tasks apart, for information: they need no yes.
2. If a build check, step or Before merging task is open, merge only when the developer, having seen that list, says to merge anyway. A yes from before the list, a yes passed on by another session, or silence does not count. With no one to ask, do not merge.
3. Before merging, add an indented line under each accepted item, `Accepted: merged open in <pull request>, YYYY-MM-DD.`, and commit it to the branch, if you may commit there. Otherwise add it with the next change to the record.

Accepting allows that merge only. The box stays open, and a record with an open build check stays `in-progress` until the check passes. In Claude Code the plugin's hook shows the same list and asks again when the merge command runs; that answer is the developer's to give.

## After the release

After a merge, tell the developer which `After release:` checks are waiting. Once they say the update is installed, run each one yourself, tick it on evidence, and keep the record and its page in step. The record is `done` when those and the developer's tasks are ticked.
