# Git for Your First Team · Hands-on labs

**Prof. Dr. Ismail KIRBAS** · [academy/hightech](http://www.academyhightech.com) · [Contact](mailto:info@academyhightech.com)

Practice a shared Git workflow as Alex and Maya. Each exercise creates a new TaskFlow project, two local clones and a local remote. The Python runner generates the JavaScript files, commit history and branches for that exercise. Reviews and hosted checks are simulated. You can work offline after downloading the files.

## Quick start

Install Git 2.30+ and Python 3.10+. Node.js is optional for JavaScript checks. No Python packages or GitHub account are required.

[Download all 12 labs as a ZIP](https://github.com/academyhightech/gitForYourFirstTeamLabs/archive/refs/heads/main.zip) and extract the archive into a writable folder. Alternatively, run the following outside any work repository.

```bash
git clone https://github.com/academyhightech/gitForYourFirstTeamLabs.git
cd gitForYourFirstTeamLabs
```

Open Terminal A in the directory containing `lab.py`. If your launcher is `python3` or `py -3`, substitute it for `python`. Choose a lab below and run its start command once. In Terminal B, work in the printed Alex folder. In Terminal A, replace `ALEX_PATH` with that path when verifying. Keep the quotation marks.

Each new start creates a separate attempt. Keep the old one if you want to compare results. Never run recovery exercises in a real project.

## Check your download

You can run and modify these labs privately for learning and teaching.
Share the official repository link with students. Redistribution requires
prior written permission, subject to the exceptions in the
[Limited Educational Use License](LICENSE).

First edition · All 12 labs use this runner.
lab.py SHA-256 (LF) `0b2b1d77f03347d8201ba30c811d4170bc881cabaae6e385e55dc4bd8c8ee22c`.
Check it with
`python -c "import hashlib,pathlib;print(hashlib.sha256(pathlib.Path('lab.py').read_bytes().replace(b'\r\n',b'\n')).hexdigest())"`

## Lab 01 · Your first handoff

In terminal A run `python lab.py start 01`. It creates a new
taskflow-01-* folder holding a shared bare repository, team.git, and two
clones of TaskFlow, Alex and Maya. Both clones contain the small source file
filters.mjs and the handoff note shift.md. Maya's clone and team.git already
have the evening handoff; Alex's recorded tip is one commit behind.
In terminal B enter the printed Alex folder. Compare Alex's and Maya's
views, then fetch and inspect before applying the fast-forward.

    git ls-files
    git remote -v
    git show HEAD:shift.md
    git -C ../Maya show HEAD:shift.md
    git fetch origin
    git show origin/main:shift.md
    git show HEAD:shift.md
    git merge --ff-only origin/main
    git show HEAD:shift.md

In terminal A run `python lab.py verify 01 "ALEX_PATH"` with the printed path.
Before the merge, fetch alone should leave Alex on the morning instructions.
Afterward both clones should have the evening handoff.

Expected result

    PASS: Both clones share the same remote, commit and handoff.

The verifier checks only these local folders: a common origin, matching
main tips, clean working trees on main and the handoff file. It does not
contact any hosted service or run JavaScript.

Line endings: start 01 sets `core.autocrlf false` in both clones, so a
Windows Git that defaults to CRLF writes the same LF files the verifier
checks. Leave that setting alone; if you changed it, run start 01 again.

Only two verifier messages mean that Maya's copy is behind the shared main:

    Fetch the shared update in Maya's clone.
    Fetched. Maya's local main still needs a fast-forward.

Other messages that name Maya have different causes, and fetching fixes
none of them. Do not fetch in that case; match the start of the message:

- `Line-ending setting changed in Maya's clone.` Her remote is fine, but
  core.autocrlf no longer says false there. Run start 01 again.
- `Maya's clone is missing.` The Maya folder next to Alex was moved,
  renamed or deleted. Run start 01 again.
- `Maya's local main has commits the shared main lacks.` Her main is
  ahead, not behind: it holds a local commit on top of the shared main.
  A fast-forward merge only reports "Already up to date" and changes
  nothing. Stop and run start 01 again; do not merge or push here.
- `Maya's local main and the shared main have diverged.` Each side has
  commits the other lacks, so a fast-forward is not possible. Stop and
  run start 01 again; do not resolve it here.
- `Maya's clone has no origin remote.`, `Maya's origin ... was not found.`
  or `Maya's origin is ..., not a local folder.` Her remote is wrong.
  Run start 01 again. A bare `Both clones need the same shared repository.`
  means one origin points at another existing folder; compare both
  `git remote -v` outputs, then run start 01 again.

After either of the two messages above, first
check Maya's remote from Alex's folder. Both lines must show the same
team.git path inside this attempt that `git remote -v` shows for Alex.

    git -C ../Maya remote -v

Only if the remote matches, update Maya's clone and verify again. Fetching
alone is not enough: the verifier then reports the second message, and the
fast-forward command applies the update.

    git -C ../Maya fetch origin
    git -C ../Maya merge --ff-only origin/main

If you ran commands in the wrong terminal, run start 01 again for a fresh
attempt. If the verifier reports that your local main has commits the
shared main lacks, your main is ahead: a fast-forward merge only says
"Already up to date". If it reports that a fast-forward is not possible,
the histories have diverged. Either way, stop. Do not merge, push or
resolve anything here; start a fresh attempt.

## Lab 02 · Predict the next commit

You are Alex. In TaskFlow you added an open-task filter to filters.mjs and
a new helper, due.mjs. Earlier you also staged a temporary debug line in
tasks.mjs. Only the filter and the helper belong in the next commit; the
debug line must stay in your working tree, unstaged. Maya's clone holds the
shared history and stays untouched.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 02

In terminal B change to that directory, quoting the path. In PowerShell the
printed path uses backslashes, for example `Set-Location "C:\work\taskflow-02-abc\Alex"`;
the Git commands below are the same in Bash and PowerShell. Compare the three
places Git keeps a version of each file: HEAD, the index and the working tree.

    git status --short
    git diff
    git diff --cached

In short status the first column compares HEAD with the index and the second
compares the index with the working tree. ` M filters.mjs` (leading space) is
edited but not staged, `M  tasks.mjs` is staged, `?? due.mjs` is untracked.

Predict before you type: which file would `git commit` take right now? Which
would `git commit -a` take, and which file would both miss? Then move the
debug line out of the index without losing it, stage the two wanted files and
check the prediction before committing.

    git restore --staged tasks.mjs
    git add filters.mjs due.mjs
    git diff --cached --name-only
    git commit -m "Add open filter and due-soon helper"
    git status --short

The staged list should show only due.mjs and filters.mjs. After the commit,
`git status --short` shows ` M tasks.mjs`: the debug line is still on disk.
Compare the recorded patch and tree with what stays local.

    git show --name-status HEAD
    git ls-tree -r --name-only HEAD
    git diff

The commit adds due.mjs and modifies filters.mjs; the tree still lists
tasks.mjs without the debug line, which `git diff` shows as unstaged.

In terminal A substitute the printed path.

    python lab.py verify 02 "ALEX_PATH"

Expected result

    PASS: The commit holds the open filter and due.mjs. The debug line stays unstaged.

PASS appears only after the commit. If you verify after staging but before
committing, a correct index makes the verifier exit with a nonzero status on
purpose and print `Staged changes are still waiting in the index.` followed by
the staged paths. That message means the prediction checks out and it is time
to commit.

Two mistakes to try, each in its own fresh attempt:

- Overly broad add: `git add .` stages tasks.mjs again with the debug line.
  Before committing, `git diff --cached --name-only` lists three files and
  the verifier asks you to unstage. Recover with `git restore --staged tasks.mjs`.
  If any other file (for example a scratch notes.txt) is staged, the verifier
  names it and asks for `git restore --staged notes.txt` before any commit.
  For a name with spaces or other special characters, the verifier prints
  a quoted command for Bash and one for PowerShell, such as
  `git restore --staged -- 'my notes.txt'`. Copy the line for your shell.
  Before unstaging, check that the working copy still holds what you staged.
  If you deleted or edited the file after staging it, the staged version
  exists only in the index, and the verifier warns you first. It also prints
  a save command such as `git checkout-index --prefix=../saved/ notes.txt`
  that copies the staged version to a saved folder next to Alex.
  Otherwise, run start 02 again. The same applies to tasks.mjs: if you deleted
  or edited it after staging the debug line, the verifier no longer says the
  debug line stays on disk. It prints
  `git checkout-index --prefix=../saved/ tasks.mjs` before any unstage advice.
- Mistaken `git commit -a`: it records every tracked edit, including the
  debug line, and still skips the untracked due.mjs. Once committed, run
  start 02 again rather than rewriting the commit.

Recovery: `git restore --staged FILE` only unstages; `git restore FILE`
without --staged discards the working-tree edit. If the verifier says the
debug line entered the commit or is gone (it checks this before advising a
commit, too), that the new commit is missing
due.mjs, or that staging more would make a second commit, run start 02 again
for a fresh attempt. If filters.mjs or due.mjs changed on disk after you
staged it, the verifier does not advise a commit and changes nothing. Compare
both patches: `git diff --cached -- FILE` shows what is staged and
`git diff -- FILE` shows the later edit. To keep the later edit, copy it out
first: in Bash
`mkdir -p ../saved/later && test ! -e ../saved/later/FILE && cp FILE ../saved/later/`,
in PowerShell `if (Test-Path ..\saved\later\FILE) { 'A saved copy already exists; nothing copied.' } else { New-Item -ItemType Directory -Force ..\saved\later | Out-Null; Copy-Item FILE ..\saved\later\ }`
(PowerShell accepts the backslash path the verifier prints). Both commands
stop without copying if `../saved/later/FILE` already exists, so repeating
this recovery never overwrites an earlier saved version; the verifier also
says when such a copy is already there. Move or rename it first if you want
to keep both. Then `git restore FILE` copies the staged version back
(discarding the edit only in the clone), or run start 02 again: a fresh
attempt gets a new folder, so neither saved version is overwritten. The reverse case is different: if you staged an edited
filters.mjs or due.mjs and then put the working copy back to the setup's
version, the staged version exists only in the index. A plain commit would
record it, and `git add FILE` would replace it, so the verifier warns first and
prints `git checkout-index --prefix=../saved/ FILE` to save it before you stage
the working copy again. Do not push; leave Maya's
clone and team.git alone. Never start a lab inside another attempt.

If nothing is committed or staged yet and filters.mjs or due.mjs is missing,
changed or marked executable on disk, the verifier does not advise staging or a
commit; run start 02 again. This also applies while due.mjs is still untracked:
the verifier checks due.mjs, and filters.mjs unless the open filter is already
staged, before it suggests `git add due.mjs`. For example, after
`git restore filters.mjs` it reports the lost filter edit instead.
It runs the same executable-bit check before it suggests staging filters.mjs
or due.mjs when only one of them is staged.

The verifier compares file contents exactly; it only treats CRLF line endings
as LF, so stray blank lines or trailing spaces fail. That normalization applies
to content comparisons only: if an editor converts filters.mjs or due.mjs to
CRLF after you staged it, Git still sees an unstaged change, and the verifier
does not advise a commit until `git restore FILE` (or a fresh attempt) clears
it. Deleting a tracked file on disk is likewise not part of a plain commit
until the deletion is staged. It also compares the commit
with its parent: exactly due.mjs and filters.mjs may change, and every file must
keep mode 100644, so an executable-bit change to tasks.mjs fails as well.
Before you commit, the verifier also checks staged modes: if filters.mjs or
due.mjs is staged as 100755, it does not advise a commit. Run
`git add --chmod=-x due.mjs` (or filters.mjs) to clear the bit in the index, or
start 02 again. `git add --chmod=-x` also stages the current working file, so
the verifier only suggests it when the working file still matches the staged
version. If the file also changed on disk after staging, run start 02 again.
The verifier reads only the local folders of this attempt. It does not run
JavaScript or contact any hosted service.

## Lab 03 · Commits that communicate

You are Alex. In TaskFlow you fixed the status filter in filters.mjs (it
assigned with `=` instead of comparing with `===`) and, separately, clarified
the wording in help.mjs. Both edits are saved and neither is staged. Maya needs
the filter fix today and may want to review or undo the help wording on its
own, so each change gets its own commit: first the filter fix, then the help
text. Maya's clone holds the shared history and stays untouched.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 03

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-03-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Look at both edits first.

    git status --short
    git diff

Which edit would a plain commit take at each pause?

| Pause | Staged | Still unstaged |
|---|---|---|
| Both edits saved | Neither | Filter and help |
| Filter staged | Filter | Help |
| Filter committed | Neither | Help |
| Help staged | Help | Neither |

Stage only the filter fix, check both diffs, then commit it. The subject
names the change; the body records a constraint the diff cannot show.

    git add filters.mjs
    git diff --cached
    git diff
    git commit -m "Fix filter behavior" -m "Saved views reuse the same task objects, so filtering must never change a status."
    git status --short

Committing the filter leaves the help edit on disk: `git status --short`
still shows ` M help.mjs`. Check both diffs before staging the second file.

    git diff --cached
    git diff
    git add help.mjs
    git diff --cached
    git commit -m "Clarify help text" -m "Support asked for the exact filter names. Keep this text in sync with filters.mjs."

Check each commit independently and finish with a clean tree.

    git log --oneline
    git show --stat HEAD~1
    git show HEAD
    git diff HEAD~1 HEAD
    git status --short

The history reads Starting point, Fix filter behavior, Clarify help text
(HEAD). If the wording needs another pass, Maya opens only HEAD: comparing
HEAD with HEAD~1 shows only the help edit.

In terminal A substitute the printed path.

    python lab.py verify 03 "ALEX_PATH"

Expected result

    PASS: Filter fix and help text are separate commits with bodies. The tree is clean.

Before the commits are complete the verifier exits with a nonzero status and
names the next step. With only filters.mjs staged it prints
`Staged changes are still waiting in the index: filters.mjs.`; after the
first commit it asks you to stage help.mjs.

Mistakes to try, each in its own fresh attempt:

- Mixed staged patch: `git add .` stages both files. Catch it before
  committing: `git diff --cached --stat` lists filters.mjs and help.mjs, and
  the verifier reports that a plain commit would mix them. Before unstaging,
  run `git diff -- help.mjs`: if it prints nothing, the working copy matches
  the index and `git restore --staged help.mjs` is safe; the help edit stays
  on disk. If it prints a diff, the staged version exists only in the index
  and unstaging would lose it. Save it first with
  `git checkout-index --prefix=../saved/ help.mjs` (it writes the staged copy
  to the saved folder next to Alex), or run start 03 again.
- Mixed commit: `git commit -a` records both edits in one commit, so Maya
  cannot revert the filter fix without the wording. Run start 03 again.
- Wrong order or wrong message: committing help.mjs first, using another
  subject, or omitting the body (a single `-m`) fails. Run start 03 again.

Recovery: `git restore --staged FILE` only unstages; `git restore FILE`
without --staged discards the working-tree edit, and the verifier then
reports that the edit is gone. If a staged file changed on disk afterwards,
compare `git diff --cached -- FILE` with `git diff -- FILE`; this includes
changes only in line endings. In everyday team work, leaving a later edit
unstaged after a commit is normal Git practice. Lab 03, however, passes only
with a clean tree, so if a later edit remains, start a fresh attempt instead
of trying to tidy it up. Once a commit
exists, do not amend, reset or push here; run start 03 again for a fresh
attempt. Never start a lab inside another attempt.

The verifier checks only this attempt's local folders: two new commits after
the shared tip, each changing exactly one file with mode 100644, exact subjects
and a non-empty body, a clean tree, and unchanged team.git and Maya clone. It
treats CRLF line endings as LF, does not run JavaScript and contacts no hosted
service. See the Git manual pages git-add, git-commit and git-show.

## Lab 04 · Two features from the same base

You are Alex. TaskFlow needs two independent changes: an open-task filter in
filters.mjs and a handoff note in shift.md. Each gets its own branch, filter
and note, and both must start from the same named base, main. Maya's clone
holds the shared history and stays untouched.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 04

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-04-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Start clean: the status shows main and no
changes.

    git status --short --branch
    git switch -c filter main

Open filters.mjs in a text editor and replace its line with exactly this
single line, then save and commit on filter.

    export const filters = ["all", "open"];

Stage, commit and switch back.

    git add filters.mjs
    git commit -m "Add open filter"
    git switch main

Back on main, filters.mjs shows the original line again: switching changes
the checked-out snapshot, and the filter commit stays on its branch. Create
note from main, not from filter.

    git switch -c note main

Replace the line in shift.md with exactly this single line and save.

    Evening: review closed tickets, then hand off open tickets to Maya.

Stage, commit and switch back.

    git add shift.md
    git commit -m "Hand off open tickets"
    git switch main

Compare the two tips with their merge base and with main.

    git merge-base filter note
    git rev-parse main
    git diff --name-only main filter
    git diff --name-only main note
    git log --graph --oneline --all

Both commands in the first pair print the same commit ID, the starting commit
S. Comparing main with filter lists only filters.mjs, and comparing main with
note lists only shift.md. In the diagram labels S, F and N, the intended graph is

    S  main
    |\
    | F  filter
    N  note

In terminal A substitute the printed path.

    python lab.py verify 04 "ALEX_PATH"

Expected result

    PASS: filter and note both start from main, each with one change. main is clean.

The verifier exits with a nonzero status and names the next step until both
branches hold their commit and Alex is back on a clean main.

Mistakes to try, each in its own fresh attempt:

- Wrong start point: after committing on filter, stay there and run
  `git switch -c note` without `main`. The note branch then starts from F, so
  `git merge-base filter note` prints the tip of filter and
  `git diff --name-only main note` lists filters.mjs too. The verifier reports
  `note starts from filter instead of main`. It changes nothing, so both
  original branches stay as they are. Run start 04 again.
- Uncommitted edit across a switch: edit filters.mjs on filter, then switch
  without committing. The edit is not on any branch yet. It follows you into
  the next branch, or Git refuses the switch if the target commit holds a
  different version of that file. The verifier reports that filter has no
  commit yet and lists the uncommitted changes. If you then commit with
  `git add .` or `git commit -a` on note, that commit also changes
  filters.mjs and fails. Commit each edit on its own branch before switching.
- Commit on main: committing before `git switch -c` moves main itself. Run
  start 04 again.

Recovery: do not delete, amend or reset branches here and do not push. The
verifier reads only this attempt's local folders, expects exactly one commit
on each branch directly after main, exact file text (CRLF is treated as LF)
with mode 100644, and unchanged team.git and Maya clone. Start a fresh attempt
for every retry; never start a lab inside another attempt. See the Git manual
pages git-switch, git-branch and git-merge-base.

## Lab 05 · Resolve a rejected push without overwriting

You are Alex. Maya and you both started from the same shared commit S. Maya
added a closed-task filter in filters.mjs and already published it as M.
You clarified help.mjs as A in your own clone and have not fetched since.
The two changes touch independent files, so this lab is about history, not
conflicts. Both clones share a disposable local bare repository, team.git.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 05

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-05-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Look at your side first and confirm
where a push would go before you push anything.

    git status --short --branch
    git log --oneline --graph --all
    git remote get-url --push --all origin

The last command prints the effective push destination, after any
`pushInsteadOf` rewrite from your global or system settings. It must print
exactly one line naming this attempt's team.git. If it prints anything else,
stop: do not push, and start a fresh attempt in a folder without such a
rewrite. Only then try a normal push.

    git push origin main

Git refuses the push with `! [rejected] main -> main (fetch first)`. Nothing
moved: the rejection protects Maya's commit. Predict before you go on: which
commit would disappear from the branch if A replaced M?

```text
       A   Alex's main
      /
     S
      \
       M   shared main
```

*Figure 5.1. A has no path back to M. The rejection protects Maya's
commit. Inspect both sides of the history after fetching.*

Inspect the destination directly, then fetch and compare both tips.

    git ls-remote origin main
    git rev-parse origin/main
    git fetch origin
    git rev-parse origin/main
    git status --short --branch
    git log --oneline --graph main origin/main

`git ls-remote` asks team.git itself and shows M. Before the fetch,
origin/main still records S; afterwards it shows M, and the status line
reports `[ahead 1, behind 1]`. A fetch never changes your main or your
files. It follows the ordinary clone refspec, which you can print with
`git config --get remote.origin.fetch`:

    +refs/heads/*:refs/remotes/origin/*

Every branch on origin is copied into a matching remote-tracking branch
under origin/, so origin/main is Alex's record of the shared main. The
leading `+` lets that record follow the remote even if its history was
rewritten there; it affects only the local copy and never forces a push.

Predict again: when does the shared branch actually move? R is the merge of
A and M.

| Alex’s step | Local main | origin/main | Shared main |
|---|---|---|---|
| Before fetch | A | S | M |
| Fetch | A | M | M |
| Merge | R | M | M |
| Push succeeds | R | R | R |

*Figure 5.2. Fetch updates Alex’s record. The shared branch stays at M
until the push succeeds. Check the remote tip independently.*

With `git status --short` showing nothing, merge on your clean main and
check that both changes are there.

    git merge --no-edit origin/main
    git log --oneline --graph -3
    git show HEAD:filters.mjs
    git show HEAD:help.mjs

filters.mjs keeps Maya's line and help.mjs keeps yours:

    export const filters = ["all", "closed"];
    export const help = "Type all, open or closed to filter tasks.";

Retry the push only against this lab's origin. Confirm the destination
again: `git remote get-url --push --all origin` must still print only this
attempt's team.git, and every `(push)` line of `git remote -v` must name it.
The verifier checks every push destination too and refuses a divergent push
URL before it ever suggests a push.

    git remote get-url --push --all origin
    git remote -v
    git push origin main
    git ls-remote origin main
    git rev-parse HEAD

Both commands print the same commit ID, R. In terminal A substitute the
printed path.

    python lab.py verify 05 "ALEX_PATH"

Expected result

    PASS: The shared main merges Alex's and Maya's commits. Nothing was overwritten.

Before the push the verifier exits with a nonzero status and names the next
step: fetch, then merge with `git merge --no-edit origin/main`, then
`Merged locally: ... push with git push origin main.`

If another update lands. Someone may publish again between your fetch and
your push. The push is then rejected once more, and the verifier reports
`Another update landed on the shared main after your last fetch`. Repeat the
same loop: `git fetch origin`, compare, `git merge --no-edit origin/main`,
check both files, `git push origin main`. Each round adds one merge; nothing
is overwritten. The second merge makes a new tip, R2, which replaces R in
every final check: `git ls-remote origin main` and `git rev-parse HEAD`
must both print R2, not R. Compare the destination with Maya's latest tip
N as well:

    git -C ../Maya rev-parse HEAD
    git merge-base --is-ancestor N R2

The first command prints N; substitute the printed IDs for N and R2 in the
second, which prints nothing and succeeds because R2 contains N.

Warning, not an exercise: never force a rejected push, with or without a
lease. Forcing would replace M with A on the shared main. If that ever
happens, the verifier reports that a `forced push replaced it` and that
Maya's clone still holds her commit (`git -C ../Maya log --oneline -1`);
run start 05 again for a fresh attempt.

Mistakes to try, each in its own fresh attempt:

- Rebasing or resetting: the verifier reports that Alex's commit is no
  longer on Alex's main, or that the shared main was rebased or re-created.
  This lab keeps both histories with a merge.
- Merging the wrong way round: checking out origin/main on a detached HEAD
  and merging main into it, then moving main there, makes Maya's M the
  first parent and Alex's A the second. The verifier expects Alex's main as
  first parent. Editing filters.mjs during the merge changes Maya's file.
  Both fail. So does merging a commit you made on top of origin/main
  instead of origin/main itself: the second parent must be a commit Maya
  actually published.
- Pointing origin's push URL somewhere other than this attempt's team.git:
  the verifier names that push destination and refuses it. Check with
  `git remote -v`. The verifier reads your effective Git configuration, so a
  `pushInsteadOf` rewrite in your global or system settings counts too.
- Merging with uncommitted or untracked files in the clone: the verifier
  asks for a clean main first. An unfinished merge can be finished with
  `git commit --no-edit` or cancelled with `git merge --abort`.

Recovery: do not push anywhere except this attempt's team.git, and do not
reset, rebase or force. Leave Maya's clone alone and do not edit
lab05-tips.txt, the attempt record next to Alex. The verifier reads only
this attempt's local folders, treats CRLF as LF, does not run JavaScript and
contacts no hosted service. Start a fresh attempt for every retry; never
start a lab inside another attempt. See the Git manual pages
git-fetch, git-push, git-ls-remote and git-merge.

## Lab 06 · Merge or rebase a private branch

You are Alex. Maya and you both started from the same shared commit S. Maya
advanced the shared main to M with a closed-task filter in filters.mjs. Your
private branch help holds one commit, A, from S: clearer wording in help.mjs.
The edits do not overlap. You will integrate two independent copies of help,
one by merging and one by rebasing, keep both results for inspection and
choose one for the private branch. Nothing is pushed in this lab.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 06

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-06-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Look first, then fetch Maya's M.

    git status --short --branch
    git fetch origin
    git log --oneline --graph --all

Make the first copy of help and merge the shared main into it.

    git switch -c try-merge help
    git merge --no-edit origin/main

Make the second copy from the same A and replay it on the shared main.

    git switch -c try-rebase help
    git -c rebase.updateRefs=false rebase origin/main
    git switch help

The `-c rebase.updateRefs=false` option matters: with `rebase.updateRefs=true`
in your global or system settings, a plain `git rebase` would also move help,
which points at the same A, onto A'. Use the option every time you rebase in
this lab, including recovery practice. help itself still points at A. Both diagrams use the labels of this lab.
Which result retains A as an ancestor?

```text
Merge on Alex's private branch
    A---R  merge tip
   /   /
  S---M    origin/main
  S        Alex's local main (unchanged)

Rebase a copy of Alex's branch
  S---M---A'  replayed tip
```

*Figure 6.1. R joins A and M. Replaying the change on M creates a new
commit A′. Follow each result backward to find its parents.*

In Alex's clone M is reached as origin/main; Alex's local main stays at S
throughout this lab.

Compare the files first, then the parents.

    git diff try-merge try-rebase
    git log --oneline --graph try-merge try-rebase
    git log -1 --format=%P try-merge
    git log -1 --format=%P try-rebase
    git rev-parse help origin/main
    git branch --contains help

`git diff` prints nothing: both tips hold the same files. The parents of
try-merge are A and M, in that order; the only parent of try-rebase is M.
`git branch --contains help` lists help and try-merge, not try-rebase.

Could two different histories produce the same checkout?

| Inspect | R | A′ |
|---|---|---|
| Parents | A and M | M |
| Original A reachable | Yes | No |
| Both edits present | Yes | Yes |

*Figure 6.2. In this lab the files match while the parents differ.
Compare the trees, then inspect each tip’s parents.*

Equal files are an observation in this lab, not a guarantee. Here A and M
touch different files, so Git combines them the same way both times. With
overlapping edits, a merge resolves the conflict once in R, while a rebase
asks again for each replayed commit, and the two answers can differ. Always
compare the results with `git diff` before you trust either one.

In terminal A substitute the printed path.

    python lab.py verify 06 "ALEX_PATH"

Expected result

    PASS: try-merge keeps A as a parent of R; try-rebase replays it as A' on M. Same files, different parents.

Before both results exist the verifier exits with a nonzero status and names
the next step, for example `Run git fetch origin` or
`Alex's clone has no try-rebase branch yet.`

Choose one for the private branch. help has never left Alex's clone, so
either result is acceptable there: try-rebase gives a straight line that
hides when A was written, try-merge keeps A exactly as committed. Never
rebase a branch someone else already has: a rebase replaces commits with new
ones, and published work must not be rewritten. In this lab, keep help at A
and both copies as they are so the verifier can compare them.

Mistakes to try, each in its own fresh attempt:

- Rebasing help itself instead of a copy: the verifier reports that help
  itself was rebased and the original A is no longer on it.
- Merging on try-rebase or rebasing try-merge: the verifier reports a merge
  commit where A' belongs, or a commit that is not a merge commit R.
- Merging in the wrong direction, with M as first parent: the verifier
  reports the reversed parents.

Warning, not an exercise: never push in this lab, with or without force.
Nothing here is meant to leave Alex's clone. If a push happens anyway, the
verifier reports that the shared repository changed or that shared work was
rewritten; run start 06 again.

Recovery: each in-progress integration has its own abort operation. A merge
stopped with `git merge --no-commit origin/main` (or by a conflict) is
cancelled with `git merge --abort`; a rebase stopped by a conflict or a
failing step, for example on try-rebase before the real rebase,
`git -c rebase.updateRefs=false rebase --exec false origin/main`, is
cancelled with `git rebase --abort`. Both put the branch back where it
started. The verifier
names the right one: `A merge is still in progress.` or
`A rebase is still in progress.` After a finished but wrong integration, do
not reset or force anything; run start 06 again for a fresh attempt.

The verifier reads only this attempt's local folders: help at A, main at S,
origin/main at M, R with parents A and M, A' with parent M, both changing
only help.mjs compared with M (mode 100644, CRLF treated as LF), a clean
tree, and unchanged team.git and Maya clone. It does not run JavaScript and
contacts no hosted service. Never start a lab inside another attempt. See
the Git manual pages git-rebase, git-merge, git-diff and git-log.

## Lab 07 · Two filters, one line

You are Alex. You added an open-task filter. Maya added a closed-task filter on main.
TaskFlow must offer three filters in this order — all, open, closed.
Keep both histories so a reviewer can trace each change.

Use Git 2.30+ and Python 3.10+ from this directory. Substitute python3 for python
if needed. No account, network connection or JavaScript runtime is required.

    python lab.py start 07

Each run creates a new local team repository and two clones in a unique folder.
The setup already attempted the merge. Copy the printed Alex directory path.
In a second terminal, change to that directory, quoting the path.

    git status --short
    git diff
    git show :1:filters.mjs
    git show :2:filters.mjs
    git show :3:filters.mjs

UU means both sides modified the file and Git still needs a decision.
Compare the base, your branch and the incoming branch. Which option would
disappear if you accepted the entire incoming version?

Open filters.mjs in a text editor. Remove the conflict markers and replace
the conflicting block with exactly this single line, including spacing.

    export const filters = ["all", "open", "closed"];

Save the file, then run these commands only in the generated Alex clone.

    git add filters.mjs
    git diff --cached
    git commit -m "Keep both open and closed task filters"
    git log --graph --oneline --all

In your original terminal, replace ALEX_PATH with the same printed path.

    python lab.py verify 07 "ALEX_PATH"

Expected result

    PASS: Both parents and the agreed filter list are present.

The checker compares the committed line with the agreed format and checks
parent order and a clean workspace. It does not run a JavaScript test suite.
Do not push. The remote branches serve as the reference histories.

To abandon an unfinished merge, use git merge --abort in the generated clone.
To retry there, run git merge origin/main. To start over at any point,
repeat the start command. The previous attempt is left untouched.

## Lab 08 · Review a patch locally

You are Alex. Maya asks you to review her TaskFlow change on the branch
open-filter: "Show new tasks under Open". While she worked, Sam added a
separate commit to main, "Clarify help text". A small fixture, fixture.mjs,
holds one open task and one closed task. You review in your own clone, write
one actionable comment, then check Maya's revision. The conversation is
simulated: there is no hosted service, and you play Maya's single step
yourself from Alex's folder.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 08

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-08-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Find the common base first.

    git status --short --branch
    git log --oneline --graph --all
    git merge-base origin/main origin/open-filter
    git log -1 --format=%s origin/main~1

Both commands point at the same commit, "Start the TaskFlow open view". Which
changes belong to Maya's proposal?

```text
       T  origin/main         Clarify help text (Sam)
      /
     B  merge base            Start the TaskFlow open view
      \
       P  origin/open-filter  Show new tasks under Open (Maya)
```

*Figure 8.1. Compare B with P to isolate the proposal. T includes separate
work. Check the merge base before opening the patch.*

Compare both ways and look at the difference.

    git diff --stat origin/main origin/open-filter
    git diff --stat origin/main...origin/open-filter
    git diff origin/main...origin/open-filter
    git show origin/open-filter

The first command compares the two tips directly, so it lists filters.mjs
and help.mjs: Sam's help text appears to be undone, although Maya never
touched it. With three dots, git diff compares the merge base B with P and
lists only filters.mjs. That is Maya's proposal. `git show` prints the same
single change with her commit message.

Reproduce the defect from the fixture and the proposed filter.

    git show origin/open-filter:fixture.mjs
    git show "$(git merge-base origin/main origin/open-filter):filters.mjs"
    git show origin/open-filter:filters.mjs

Task 1, "Write release notes", has status open; task 2, "Fix login typo",
has status closed. The base kept `task.status === "open"`. The proposal keeps
every task whose status is not "done", and "closed" is not "done", so task 2
now appears under Open. If Node.js is installed you can also run the check
(optional; the lab needs no JavaScript runtime):

    git switch --detach origin/open-filter
    node check.mjs
    git switch main

Which row gives Maya a reproducible reason to change the patch?

| Open view | Expected | Proposed | Revised |
|---|---|---|---|
| Write release notes (open) | Visible | Visible | Visible |
| Fix login typo (closed) | Hidden | Visible | Hidden |

*Figure 8.2. The closed task exposes the regression. Repeat the same two
checks on the revised tip so a fix cannot simply hide every task.*

Write the comment from the failing row. In a text editor, create review.md in
the taskflow-08-* folder, next to Alex and Maya, not inside Alex's clone.
Give the location, the observation, the impact and a testable request:

    Blocking: filters.mjs line 1, openTasks
    Observation: with fixture.mjs, task 2 "Fix login typo" (status closed) appears under Open.
    Impact: completed work looks unfinished, so the Open view and its count are wrong.
    Request: hide task 2 "Fix login typo" and keep task 1 "Write release notes" visible.

Blocking marks a wrong result that you can reproduce. Keep Nit: or
Suggestion: for preferences such as naming or style, which the author may
decline. In terminal A substitute the printed path.

    python lab.py verify 08 "ALEX_PATH"

The verifier exits with a nonzero status and prints `Review written.` It
then gives Maya's simulated reply: she has already prepared a revision in her
clone. From Alex's folder publish it as Maya, fetch it as Alex, and repeat
both checks on the revised tip.

    git -C ../Maya push origin open-filter
    git fetch origin
    git diff origin/main...origin/open-filter
    git show origin/open-filter:filters.mjs

The revised filter keeps only statuses "new" and "open": task 1 stays
visible and task 2 is hidden, matching the Revised column. Verify again.

    python lab.py verify 08 "ALEX_PATH"

Expected result

    PASS: The review names the closed-task regression; the revised tip keeps the open task and hides the closed one.

A local review is not a hosted approval. Nothing in this lab records an
approval, merges open-filter or changes the shared main; on a hosting
service the approval and the merge are separate recorded steps. Here review.md
is only your written comment.

Mistakes to try, each in its own fresh attempt:

- Comparing tip with tip: a comment about help.mjs comes from
  `git diff origin/main origin/open-filter`. The verifier reports that
  help.mjs is Sam's separate work and asks for the three-dot comparison.
- Labelling the regression `Nit:` or `Suggestion:`: the verifier reports
  that a reproducible wrong result blocks the change.
- A vague request such as "Request: please fix": the verifier asks you to
  name the closed task to hide and the open task that must stay visible.
- Saving review.md inside Alex's clone: Git lists it as untracked, and the
  verifier asks you to move it to ../review.md.
- Merging the proposal into Alex's main to "approve" it: the verifier
  reports that a local review merges nothing.

Recovery: if you switched to a detached HEAD to run the check, return with
`git switch main`. An unfinished merge is cancelled with `git merge --abort`.
Edit review.md and verify again as often as you like. Do not push from Alex,
and never force open-filter; the only push is Maya's simulated step above.
After a merge or push, run start 08 again for a fresh attempt. Never start a
lab inside another attempt.

The verifier reads only this attempt's local folders: team.git with main
unchanged and open-filter at Maya's proposal or revision, Maya's clone as
prepared, Alex on a clean, unchanged main with origin/open-filter fetched,
and review.md next to Alex. It does not run JavaScript and contacts no
hosted service. See the Git manual pages
git-diff, git-merge-base and git-show.

## Lab 09 · Integrate a flagged change from a short-lived branch

You are Alex. Your TaskFlow change F adds an optional board view behind the
feature flag TASKFLOW_BOARD_VIEW. It lives on the short-lived branch
board-view, one commit after the shared main S, and Maya has already
reviewed it (its message ends with `Reviewed-by: Maya`). Maya relies on the
current view, so F must not change what she sees unless someone sets the
flag. You integrate F by fast-forwarding main, publish main to this
attempt's local team.git, let Maya fast-forward too, and check the default
and both explicit flag states on the same revision.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 09

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-09-abc\Alex"`). The Git commands below
are the same in Bash and PowerShell. Inspect the reviewed change first.

    git status --short --branch
    git log --oneline --graph --all
    git show board-view
    git show board-view:flags.mjs

flags.mjs reads the setting and names who removes the flag:

    // Flag owner: Alex. Remove this flag once the board view is the default.
    export const boardView = process.env.TASKFLOW_BOARD_VIEW === "on";

Only the exact lowercase value `on` turns the board view on. Unset, `off` or
anything else keeps the current view. Integrate F on main with a
fast-forward. `--ff-only` never makes a merge commit: if main and
board-view have diverged (main gained commits that board-view lacks), it
stops and changes nothing. Here main is still at S, an ancestor of F, so it
simply moves main forward to F.

    git switch main
    git merge --ff-only board-view
    git rev-parse main board-view

Does integrating the change turn the feature on?

```text
Before integration
S  main
 \
  F  board-view

After fast-forward
S---F  main, board-view
```

*Figure 9.1. Both names now point at F. Check their IDs. The IDs tell
you which code is present, but they cannot tell you which view a user sees.*

Both lines of `git rev-parse` print the same ID, F. Before pushing, confirm
that `git remote get-url --push --all origin` prints only this attempt's
team.git. Then publish main and bring Maya's clone to the same revision.

    git remote get-url --push --all origin
    git push origin main
    git -C ../Maya fetch origin
    git -C ../Maya merge --ff-only origin/main
    git rev-parse main
    git -C ../Maya rev-parse main

Both clones now print F. Push only main: board-view never leaves Alex's
clone. Now run the checks on that one revision. With Node.js installed you
can run check.mjs (optional; the lab needs no JavaScript runtime). Without
it, read view.mjs and flags.mjs and predict each line. Your terminal may
have inherited a setting from an earlier session, so first clear it and
confirm that it is really unset. Then run Maya's default check, with no
setting at all, then Alex's two explicit checks. In Bash, `printenv` prints
nothing and fails when the variable is unset, so the line prints `unset`; an
empty line would mean the variable exists with an empty value:

    unset TASKFLOW_BOARD_VIEW
    printenv TASKFLOW_BOARD_VIEW || echo unset
    node ../Maya/check.mjs
    TASKFLOW_BOARD_VIEW=off node check.mjs
    TASKFLOW_BOARD_VIEW=on node check.mjs

In PowerShell the setting stays in the session until you remove it.
`Test-Path` must print False before the default check:

    Remove-Item Env:TASKFLOW_BOARD_VIEW -ErrorAction SilentlyContinue
    Test-Path Env:TASKFLOW_BOARD_VIEW
    node ../Maya/check.mjs
    $env:TASKFLOW_BOARD_VIEW = "off"; node check.mjs
    $env:TASKFLOW_BOARD_VIEW = "on"; node check.mjs
    Remove-Item Env:TASKFLOW_BOARD_VIEW

What should Maya see without an explicit setting?

| Revision | Flag | Expected view |
|---|---|---|
| F | Unset | Current |
| F | Off | Current |
| F | On | New |

*Figure 9.2. Three runs use the same commit. The setting changes the
visible behavior. Verify the default as well as both explicit states.*

A stale setting misleads a reviewer. If you run the default check after
the On run in the same PowerShell session, or after
`export TASKFLOW_BOARD_VIEW=on` in Bash, it prints `View: New`. That looks as if F
turned the board view on for everyone, but the setting from the earlier run
is still in effect. Before every default check, clear the setting and
confirm that nothing is set: `printenv TASKFLOW_BOARD_VIEW || echo unset`
prints `unset` in Bash, and `Test-Path Env:TASKFLOW_BOARD_VIEW` prints False
in PowerShell. (`echo "$TASKFLOW_BOARD_VIEW"` cannot tell an unset variable
from an empty one.)

Without Node.js, label your predictions “Code reading only” in a separate
note and in your update to Maya. Skip the record, verification and branch
cleanup until you can run all three cases at F. The verifier reads your
record without running JavaScript.

Record what you saw. In a text editor, create flag-checks.txt in the
taskflow-09-* folder, next to Alex and Maya, not inside Alex's clone.
Replace F_ID with the ID that `git rev-parse main` printed.

    Revision: F_ID
    Unset: Current
    Off: Current
    On: New

In terminal A substitute the printed path.

    python lab.py verify 09 "ALEX_PATH"

Expected result

    PASS: Alex, Maya and team.git share F. Unset and off show the current view; only on shows the new one.

Until every step is done the verifier exits with a nonzero status and names
the next one, for example `Alex's main still points at S`,
`git push origin main`, `git -C ../Maya fetch origin` or
`No check record yet.`

Local-only variant. If you want to stay entirely inside the two clones,
skip `git push origin main` and the two Maya commands that use origin, in a
fresh attempt. Maya fetches main straight from Alex's clone, team.git keeps
S, and the verifier's local-only mode checks exactly that: Alex and Maya
on main at F with clean working trees, team.git holding only main at S,
and the three recorded runs.

    git -C ../Maya fetch ../Alex main
    git -C ../Maya merge --ff-only FETCH_HEAD
    git -C ../Maya rev-parse main
    python lab.py verify 09 "ALEX_PATH" --local

Expected result

    PASS (local only): Alex and Maya share F; team.git still holds S. Unset and off show the current view; only on shows the new one.

If team.git already holds F, the local-only mode tells you to use the full
check instead; the full check in turn asks for `git push origin main`
while team.git is still at S.

The branch has done its job. Keep it short-lived: delete the name now.
`git branch -d` refuses to delete a branch whose commit is not merged, so
it is safe here. Verify again with the same command you used above; the
result is still PASS. After the full route:

    git branch -d board-view
    python lab.py verify 09 "ALEX_PATH"

After the local-only route, keep `--local`; without it the full check
asks for `git push origin main`, because team.git is still at S:

    git branch -d board-view
    python lab.py verify 09 "ALEX_PATH" --local

The flag also has a short life. Its owner, Alex, removes it once the board
view becomes the default; until then every check needs all three states.
With `--local`, PASS means Alex and Maya have F on `main` while
`team.git` still has S. The full check expects F in all three repositories.
Both checks compare the observations in `flag-checks.txt` with the expected
views for F. Neither runs JavaScript. Run the three `node check.mjs`
commands above to see the views locally. A local run cannot show which setting any
deployed environment uses or what its users see.

Mistakes to try, each in its own fresh attempt:

- Stale setting: recording `Unset: New` after a run that still had
  `on` set. The verifier reports that a stale setting was still in effect.
- Merge commit instead of a fast-forward: `git merge --no-ff board-view`
  leaves main and board-view on different commits. The verifier reports
  the merge commit. An unfinished merge is cancelled with `git merge --abort`.
- Changing code instead of the setting: editing flags.mjs to try the board
  view leaves an uncommitted change. Inspect it with `git diff`, discard it
  with `git restore flags.mjs`, and use the setting instead. A committed
  change after F, for example a default of on, fails the check.
- Recording the ID of S because you checked before the fast-forward: the
  verifier asks you to run the checks again on main.
- Forgetting Maya: the verifier names the fetch or the fast-forward she
  still needs.

Recovery: do not reset, rebase or force anything, and push only main to this
attempt's team.git. After a wrong commit or push, run start 09 again for a
fresh attempt; never start a lab inside another attempt. Leave
lab09-tips.txt, the attempt record next to Alex, unchanged.

The verifier reads only this attempt's local folders: main at F in Alex's
clone, in Maya's clone and in team.git, board-view at F or deleted, clean
working trees on main, and flag-checks.txt with revision F and the three
views. With `--local` it expects the same, except that team.git keeps main at
S. It does not run JavaScript and contacts no hosted service. See the
Git manual pages git-switch, git-merge and git-rev-parse.

## Lab 10 · A local check reads the staged snapshot

You are Alex. Your TaskFlow change adds an overdue filter to filters.mjs.
You staged a version with a missing comma, then noticed it and saved the
fix in your editor, but you have not staged that fix yet. Your working file
looks correct; the staged snapshot is still broken. Alex's clone has a
transparent, offline, repository-local check: a pre-commit hook in
`.git/hooks/pre-commit` that reads the staged filters.mjs. The runner set
`core.hooksPath` to `.git/hooks` in this clone's own configuration only, so a
global setting cannot redirect it. It never changes global hook settings.

In terminal A run the following and copy the printed Alex path.

    python lab.py start 10

In terminal B change to that directory, quoting the path (in PowerShell, for
example `Set-Location "C:\work\taskflow-10-abc\Alex"`). Read the whole check
first. In Bash use `cat`, in PowerShell `Get-Content`:

    cat .git/hooks/pre-commit
    Get-Content .git/hooks/pre-commit

It reads `:filters.mjs`, the index entry, never the file on disk. Each run
appends PASS or FAIL and the staged blob ID to lab10-checks.log, next to
Alex and Maya, outside the clone. Now compare the three versions. The Git
commands below are the same in Bash and PowerShell.

    git status --short
    git diff --cached
    git diff
    git show :filters.mjs

`MM filters.mjs` means a staged change and a further unstaged change.
`git diff --cached` shows the staged defect (`"closed" "overdue"`, no
comma); `git diff` shows the saved fix waiting in the working file.

What will the hook read if Alex has saved a fix but has yet to stage it?

| Step | Working file | Index | Staged check |
|---|---|---|---|
| Stage defect | Broken | Broken | Fails |
| Save fix | Fixed | Broken | Fails |
| Stage fix | Fixed | Fixed | Passes |

*Figure 10.1. Saving the fix changes one column. Inspect the staged
snapshot before retrying the check.*

You are at the second row. Try the commit anyway and watch it be rejected:

    git commit -m "Add the overdue filter"

The hook prints `check-filters: FAIL` with the staged blob ID and the
broken line, and Git makes no commit. Stage the correction, confirm the
staged snapshot, and retry the same command:

    git add filters.mjs
    git diff --cached
    git show :filters.mjs
    git commit -m "Add the overdue filter"
    git rev-parse HEAD

This time the hook prints `check-filters: PASS` and Git records commit C.
In terminal A substitute the printed path.

    python lab.py verify 10 "ALEX_PATH"

Expected result (the second line shows your own commit ID)

    PASS: The local check rejected the staged defect, then passed the staged fix in commit C.
    Checked commit C: C_ID

Until every step is done the verifier exits with a nonzero status and names
the next one, for example `The index still holds the broken list` or
`The fix is staged.`

Which check could a teammate repeat on a different machine?

```text
Alex's clone
Index -> local check -> commit C

Conceptual CI run
Checkout C -> shared checks -> result for C
```

*Figure 10.2. A local check can stop this attempt. A CI result belongs
to the revision it tested. Match the reported ID before relying on it.*

The CI half of Figure 10.2 is conceptual: this lab runs no CI and contacts
no hosted service. Limits of the local check:

- A normal clone does not receive hooks. `.git/hooks` is not part of the
  history; Maya's clone has no pre-commit hook (check with
  `git -C ../Maya rev-parse --git-path hooks/pre-commit` and look for that
  file). A team can share the script as a tracked file, but each person
  still has to install it.
- A hook is a check, not enforcement. `git commit --no-verify` skips it,
  and anyone can edit or delete it in their own clone. It also cannot
  guarantee that the same tools exist on every machine.
- It tests only the staged snapshot of this commit, on this machine. A
  CI run checks out a specific revision and repeats shared checks
  elsewhere; its result is about that revision ID only.
- Enforcement needs a rule where everyone's changes arrive: a server-side
  hook or a protected-branch rule on the shared repository that refuses
  updates without a passing result for that exact revision.

Mistakes to try, each in its own fresh attempt:

- Committing with `--no-verify` before staging the fix: the commit records
  the broken list, and the verifier reports that the local check never
  passed it. A local hook cannot stop that.
- Staging the fix before the first commit attempt: the commit passes, but
  the verifier reports that lab10-checks.log shows no rejected attempt.
  If you run verify while the fix is staged but before any rejection, it
  says `Do not commit` and asks for a fresh attempt instead. A FAIL for a missing filters.mjs or for some other snapshot does not
  count: only the rejection of the seeded missing-comma blob does.
- Editing the hook to make it pass: the verifier reports that the local
  check was edited.
- Editing filters.mjs again after the commit: the verifier lists the
  uncommitted change.

Recovery: do not push, amend, reset or change global settings. After a
wrong commit run start 10 again for a fresh attempt; never start a lab
inside another attempt. Leave lab10-start.txt and lab10-checks.log, next
to Alex, unchanged. If filters.mjs changed on disk after you staged the
fix, `git restore filters.mjs` would discard that later edit for good:
copy the file outside the attempt first if you want to keep it, and
prefer a fresh attempt.

The verifier reads only this attempt's local folders: team.git and Maya's
clone still at S, the unchanged hook and local `core.hooksPath` in Alex's
clone, one commit C after S that changes only filters.mjs to the fixed
list, a FAIL for the seeded broken blob before a PASS for C's blob in
lab10-checks.log, and a clean
working tree. See the Git manual pages githooks, git-diff and git-show.

## Lab 11 · Find a private note and repair a shared mistake

In terminal A run the following and copy the printed Alex path.

    python lab.py start 11

Use a second terminal in the printed directory. The runner has already
removed a temporary branch in this new clone only. Inspect the evidence.

    git status --short --branch
    git log --oneline -3
    git reflog -5

Locate "Draft a filter regression check". In a fresh, untouched attempt
it is HEAD@{1}. If the selector differs, use the actual commit ID instead.
Confirm the file says “Test Closed, then switch back to All.”

    git show 'HEAD@{1}:review.md'
    git branch rescue-note 'HEAD@{1}'
    git show rescue-note:review.md

Stay on main. Confirm that the parent of the tip removed Closed and the tip
added shift.md. Only in the fresh exercise, after checking the target, run

    git show HEAD~1 -- filters.mjs
    git revert --no-edit HEAD~1
    git diff origin/main HEAD --
    git show HEAD:shift.md

Return to terminal A and substitute the printed directory.

    python lab.py verify 11 "ALEX_PATH"

The verifier expects the original rescued commit and a single correction
on local main. The expected snapshot contains both the original filters and
the later handoff, without the private note. No push is needed. Do not apply
these selectors blindly to any other clone. Start again for a fresh attempt.

Expected result

    PASS: Private tip rescued. Filters restored. Handoff preserved.

Use Bash or PowerShell. Keep the single quotes around reflog selectors in
PowerShell. Maya's clone represents a teammate who has the shared history
but never had the private note. Leave that clone unchanged.
To retry after a wrong revert use a new attempt from terminal A. Never
start a lab inside another attempt. Save any work you need before removing
individual generated taskflow-07-* or taskflow-11-* folders in a file manager.

## Lab 12 · Tag the tested revision and reproduce it

You are Alex. Maya tested one TaskFlow revision, T ("Fix the status filter
comparison"), and recorded it in `lab12-tested.txt` next to the Alex
folder. Since then main has moved on to N ("Add the due-soon helper"),
extra work nobody tested. TaskFlow 1.0.0 is already released as the
annotated tag `v1.0.0` on S. Your job: label exactly T as the release and
reproduce that snapshot in a separate clean folder, without touching your
original checkout. Nothing is published; no network is used.

    History: S---T---N  main
             |   |   |
        v1.0.0   |   Add the due-soon helper (untested)
                 Fix the status filter comparison (tested by Maya)

In terminal A run the following and copy the printed Alex path.

    python lab.py start 12

In terminal B change to that directory, quoting the path. Read Maya's
record and find T in the history. In Bash use `cat`, in PowerShell
`Get-Content`:

    cat ../lab12-tested.txt
    Get-Content ../lab12-tested.txt
    git log --oneline --decorate
    git show --stat main~1

Pick the version before tagging. The public behavior is `byStatus(tasks,
status)` in filters.mjs. In 1.0.0 the filter used `=`, an assignment
instead of a comparison, so it overwrote each task's status and returned
every task; T compares with `===` and returns only tasks with that status. The API is unchanged
and the fix is backward compatible, so under Semantic Versioning
(https://semver.org) only PATCH increases: 1.0.0 becomes 1.0.1. N adds a
new export, due.mjs; released, that would be a MINOR change, and it was
never tested. If Alex tagged the current tip, due.mjs would slip into
the release.

Create the annotated tag on T. Substitute the full ID from the
`Revision:` line for T_ID; the commands are the same in Bash and
PowerShell. `-c tag.gpgSign=false` keeps this disposable tag unsigned
even if your own Git configuration signs every tag, so no key prompt or
signing failure can interrupt the lab:

    git -c tag.gpgSign=false tag -a v1.0.1 -m "TaskFlow 1.0.1: fix the status filter" T_ID
    git cat-file -t v1.0.1
    git rev-parse "v1.0.1^{commit}"
    git show --no-patch v1.0.1

```text
History: S---T---N  main

v1.0.1  tag name
  |
  v
Annotated tag object
  |
  v
T  tested commit
```

*Figure 12.1. The tag names an object that points to tested commit T.
The branch has moved to N. Peel the tag to a commit before comparing IDs.*

`git cat-file -t v1.0.1` prints `tag`: an annotated tag is its own object
with a tagger, date and message. `git rev-parse v1.0.1` alone prints that
tag object's ID, which never equals T; `"v1.0.1^{commit}"` peels it to the
commit. That ID must match the `Revision:` line. Without a commit
argument the tag command labels HEAD, which is N.

Reproduce the snapshot in a separate clean location. Your checkout stays
on main at N:

    git clone --branch v1.0.1 . ../release-v1.0.1
    git -C ../release-v1.0.1 rev-parse HEAD
    git -C ../release-v1.0.1 status --short
    git rev-parse "v1.0.1^{tree}" "T_ID^{tree}"
    git -C ../release-v1.0.1 rev-parse "HEAD^{tree}"

The clone prints a detached HEAD note; that is expected, a tag is not a
branch. `git worktree add --detach ../release-v1.0.1 v1.0.1` is an
equally valid choice. If Node.js is installed, repeat Maya's behavior
check in the copy (optional; the verifier never runs JavaScript):

    node ../release-v1.0.1/check.mjs

Which comparison would catch a tag accidentally placed on N?

| Evidence | Expected match |
|---|---|
| Tag's target commit | Tested commit T |
| Reproduced checkout | T |
| Tracked tree | T's tree |
| Release copy's behavior check | Tested outcome |

*Figure 12.2. Check the target before checking the files. A later commit
can pass the same test and still contain extra work.*

N also prints `PASS: byStatus keeps only closed tasks`: the behavior check
alone cannot tell T from N. The ID rows can: the peeled tag target, the
reproduced checkout's HEAD and its tracked tree would all show N's IDs
instead of T's (N's tree adds due.mjs). Check the tag target first, because
it is the label everyone else will use.

In terminal A substitute the printed path.

    python lab.py verify 12 "ALEX_PATH"

Expected result (the second line shows your own T)

    PASS: Annotated tag v1.0.1 names tested commit T, ../release-v1.0.1 reproduces T, and Alex's main still holds N.
    Tag v1.0.1 -> commit T_ID

Until every step is done the verifier exits with a nonzero status and names
the next one, for example `No release tag yet.` or `The tag is right.`

Limits worth stating in the debrief:

- Equal tracked trees do not prove identical builds. Ignored and
  untracked files, line-ending and file-mode settings, tool and dependency
  versions, environment variables and the build machine all lie outside
  the tree.
- An annotated tag records who tagged what and when; it proves nothing
  about identity. A signed tag (`git tag -s`) adds a cryptographic
  signature that `git tag -v` checks against a trusted key. This lab
  uses no signing keys: every tag command here passes
  `-c tag.gpgSign=false`.
- A tag that others may have fetched is never moved or deleted: their
  copies keep the old target. If a shared tag names the wrong commit,
  leave it, announce the mistake, and release a new version (here
  v1.0.2) on the right commit.

Mistakes to try, each in its own fresh attempt:

- `git -c tag.gpgSign=false tag -a v1.0.1 -m "..."` without T_ID: the tag peels to N and the
  verifier names the untested due.mjs.
- `git -c tag.gpgSign=false tag v1.0.1 T_ID` without `-a`: a lightweight
  tag, rejected.
- `git clone . ../release-v1.0.1` without `--branch`: the copy holds N; the
  verifier asks for `git -C ../release-v1.0.1 switch --detach v1.0.1`.
- `git switch --detach v1.0.1` in Alex's clone: the verifier asks you to
  return with `git switch main`; reproduce elsewhere instead.
- Editing `../lab12-tested.txt`: the verifier rejects the changed test
  record; Maya's record is evidence, not something to adjust.

Never push the tag in this lab. If team.git somehow holds v1.0.1, the
verifier reports a published tag.

Recovery: do not push, reset, force or delete tags. After a wrong tag run
start 12 again for a fresh attempt; never start a lab inside another
attempt. Leave lab12-start.txt, lab12-tested.txt and Maya's clone
unchanged; the verifier checks every ID in lab12-start.txt against the
original S, T, N and v1.0.0 objects.

The verifier reads only this attempt's local folders and records: the
attempt record and Maya's lab12-tested.txt unchanged, team.git and Maya's
clone unchanged at N with only v1.0.0, Alex's clean main at N, v1.0.0
unchanged, exactly one new tag v1.0.1 that is an annotated tag object
pointing directly at T, and ../release-v1.0.1 as a clean checkout of T.
See the Git manual pages git-tag, git-rev-parse, git-clone and
git-worktree, and the Semantic Versioning 2.0.0 specification at
https://semver.org.
