"""Offline TaskFlow lab. Requires Python 3.10+ and Git 2.30+."""

import argparse
import os
import re
import shlex
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import url2pathname

BASE = 'export const filters = ["all"];'
ALEX = BASE.replace("]", ', "open"]')
MAYA = BASE.replace("]", ', "closed"]')
RESULT = ALEX.replace("]", ', "closed"]')
FILE = "filters.mjs"


GIT_TIMEOUT = 120  # seconds; every lab Git command is local and finishes far sooner.


def run_git(argv, folder, env, data=None):
    """Run one Git command offline, never waiting on stdin and never hanging forever."""
    try:
        return subprocess.run(
            argv,
            cwd=folder,
            input=data.encode("utf-8") if data else None,
            # No inherited stdin: a Git prompt can never wait for input that will not come.
            stdin=None if data else subprocess.DEVNULL,
            capture_output=True,
            env=env,
            timeout=GIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise SystemExit(
            f"{' '.join(argv)} did not finish within {GIT_TIMEOUT} seconds in {folder}."
        ) from None


def git(folder, *args, data=None, expect=(0,)):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")
    proc = run_git(["git", *args], folder, env, data)
    if proc.returncode not in expect:
        raise SystemExit(
            (proc.stderr or proc.stdout or b"Git command failed").decode("utf-8", errors="replace")
        )
    return proc.stdout.decode("utf-8", errors="replace").strip()


def attempt_dir(parent, number):
    parent = parent.resolve()
    for folder in (parent, *parent.parents):
        if folder.name.startswith("taskflow-") and (folder / "team.git").is_dir():
            raise SystemExit("Start from Terminal A outside the existing exercise.")
    return Path(tempfile.mkdtemp(prefix=f"taskflow-{number}-", dir=parent))


def start(parent):
    root = attempt_dir(parent, "07")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = ""
    for mark, branch, name, line in [
        (1, "main", "Sam", BASE),
        (2, "main", "Maya", MAYA),
        (3, "alex", "Alex", ALEX),
    ]:
        stream += f"commit refs/heads/{branch}\nmark :{mark}\n"
        stream += f"committer {name} <{name.lower()}@example.org> 170000000{mark} +0000\n"
        stream += f"data <<END\n{name} updates the filter list\nEND\n"
        if mark != 1:
            stream += "from :1\n"
        stream += f"M 100644 inline {FILE}\ndata <<END\n{line}\nEND\n\n"
    git(origin, "fast-import", "--quiet", data=stream)
    for person, branch in [("Alex", "alex"), ("Maya", "main")]:
        git(root, "clone", "--branch", branch, str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
    alex = root / "Alex"
    git(alex, "merge", "origin/main", expect=(1,))
    if git(alex, "status", "--short") != f"UU {FILE}":
        raise SystemExit("Expected a conflict in the filter list")
    print(alex)
    return alex


def verify(alex):
    if not (alex / ".git").is_dir():
        raise SystemExit("Pass the path to Alex's clone.")
    status = git(alex, "status", "--porcelain", "--untracked-files=all")
    if status and all(line.startswith("?? ") for line in status.splitlines()):
        raise SystemExit("Untracked files in the clone. Move them outside and retry:\n" + status)
    if status:
        raise SystemExit("Resolve the conflict, stage the file and finish the merge.")
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit(
            "Git reports that a merge is still in progress. Inspect git status before "
            "doing anything else; do not create another commit on top of an existing "
            "merge commit. If you are unsure, run start 07 again for a fresh scratch attempt."
        )
    parents = git(alex, "show", "-s", "--format=%P", "HEAD").split()
    expected = [git(alex, "rev-parse", "origin/" + ref) for ref in ("alex", "main")]
    if parents != expected:
        raise SystemExit("Expected a merge of origin/main into Alex's branch.")
    if git(alex, "show", "HEAD:" + FILE) != RESULT:
        raise SystemExit(
            'Keep exactly "all", "open", "closed" in that order using the original format.'
        )
    print("PASS: Both parents and the agreed filter list are present.")


def start_recovery(parent):
    root = attempt_dir(parent, "11")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = ""
    for n, (subject, filename, line) in enumerate(
        [
            ("Offer all three filters", FILE, RESULT),
            ("Simplify the menu", FILE, ALEX),
            ("Document the handoff", "shift.md", "Review closed tickets at handoff."),
        ],
        1,
    ):
        stream += f"commit refs/heads/main\nmark :{n}\n"
        stream += f"committer Maya <maya@example.org> 170000000{n} +0000\n"
        stream += f"data <<END\n{subject}\nEND\n"
        if n > 1:
            stream += f"from :{n - 1}\n"
        stream += f"M 100644 inline {filename}\ndata <<END\n{line}\nEND\n\n"
    git(origin, "fast-import", "--quiet", data=stream)
    for name in ("Alex", "Maya"):
        git(root, "clone", str(origin), name)
    alex = root / "Alex"
    git(alex, "config", "user.name", "Alex")
    git(alex, "config", "user.email", "alex@example.org")
    git(alex, "config", "core.autocrlf", "false")
    git(alex, "switch", "-c", "draft-note")
    (alex / "review.md").write_text(
        "Test Closed, then switch back to All.\n", encoding="utf-8", newline="\n"
    )
    git(alex, "add", "review.md")
    git(alex, "commit", "-m", "Draft a filter regression check")
    tip = git(alex, "rev-parse", "HEAD")
    git(alex, "switch", "main")
    # Remove only the synthetic ref just created here, guarded by its exact tip.
    git(alex, "update-ref", "-d", "refs/heads/draft-note", tip)
    (root / "private-tip.txt").write_text(tip + "\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def verify_recovery(alex):
    record = alex.parent / "private-tip.txt"
    if not (alex / ".git").is_dir() or not record.is_file() or alex.name != "Alex":
        raise SystemExit("Use the Alex folder printed by start 11.")
    status = git(alex, "status", "--porcelain", "--untracked-files=all")
    if status and all(line.startswith("?? ") for line in status.splitlines()):
        raise SystemExit("Untracked files in the clone. Move them outside and retry:\n" + status)
    if status:
        raise SystemExit("Inspect git status. The exercise needs a clean working tree.")
    if git(alex, "branch", "--show-current") != "main":
        raise SystemExit("Return to main in the practice clone.")
    tip = git(alex, "rev-parse", "--verify", "--quiet", "refs/heads/rescue-note", expect=(0, 1))
    if tip != record.read_text(encoding="utf-8").strip():
        raise SystemExit("Point rescue-note at the original private commit.")
    shared = git(alex.parent / "team.git", "rev-parse", "refs/heads/main")
    if git(alex, "show", "-s", "--format=%P", "HEAD") != shared:
        raise SystemExit("Expected one new commit directly after the shared tip.")
    expected = [
        git(alex, "ls-tree", shared + "~2", "--", FILE),
        git(alex, "ls-tree", shared, "--", "shift.md"),
    ]
    if git(alex, "ls-tree", "HEAD").splitlines() != expected:
        raise SystemExit("Restore all filters, keep shift.md and leave review.md private.")
    print("PASS: Private tip rescued. Filters restored. Handoff preserved.")


def start_intro(parent):
    root = attempt_dir(parent, "01")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    for step, (subject, line) in enumerate(
        [
            ("Open the morning shift", "Morning: check open tickets."),
            ("Add the evening handoff", "Evening: review closed tickets."),
        ]
    ):
        stream = (
            "commit refs/heads/main\n"
            f"committer Maya <maya@example.org> 170000000{step} +0000\n"
            f"data <<END\n{subject}\nEND\n"
        )
        if step:
            stream += "from refs/heads/main^0\n"
        else:
            # A small TaskFlow source file; later commits inherit it unchanged.
            stream += f"M 100644 inline {FILE}\ndata <<END\n{BASE}\nEND\n"
        stream += f"M 100644 inline shift.md\ndata <<END\n{line}\nEND\n\n"
        git(origin, "fast-import", "--quiet", data=stream)
        git(root, "clone", str(origin), "Maya" if step else "Alex")
    for person in ("Alex", "Maya"):
        # Local config overrides a system or global core.autocrlf=true (the Git
        # for Windows default), so the reader's Git and the verifier agree on LF.
        git(root / person, "config", "core.autocrlf", "false")
    print(root / "Alex")
    return root / "Alex"


def check_remote(clone, origin):
    """Fail with guidance unless the clone's origin is the shared bare repository."""
    same = "Both clones need the same shared repository."
    url = git(clone, "remote", "get-url", "origin", expect=(0, 2))
    if not url:
        raise SystemExit(f"{clone.name}'s clone has no origin remote. {same}")
    check_remote_url(clone, url, origin, f"{clone.name}'s origin", same)


def check_push_remote(clone, origin, number="05"):
    """Fail unless every push destination of origin is this attempt's shared repository.

    git push origin main uses remote.origin.pushurl (all of them) when set, otherwise
    every remote.origin.url; get-url --push --all also applies pushInsteadOf rewrites,
    including ones from the reader's global or system configuration.
    """
    same = (
        "Push only to this attempt's team.git. List the destinations with git remote -v; "
        f"do not push until every push line for origin names team.git. Run start {number} "
        "again for a fresh attempt."
    )
    urls = effective_push_urls(clone)
    if not urls:
        raise SystemExit(f"{clone.name}'s clone has no origin remote. {same}")
    for url in urls.splitlines():
        check_remote_url(clone, url.strip(), origin, f"{clone.name}'s push destination", same)


# Variables that only relocate the repository; the verifier always inspects the clone
# itself. Everything else (GIT_CONFIG_GLOBAL, GIT_CONFIG_SYSTEM, GIT_CONFIG_NOSYSTEM,
# GIT_CONFIG_COUNT/KEY/VALUE, HOME, XDG_CONFIG_HOME) is kept so the reader's
# effective configuration applies, exactly as it does to their own git push.
REPO_LOCATION_VARS = {
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
    "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE",
    "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
}


def effective_push_urls(clone):
    """Push URLs of origin as the reader's own git push would see them.

    Unlike git(), this does not suppress global or system configuration, so a
    url.<base>.pushInsteadOf (or insteadOf) rewrite set globally is applied too.
    """
    env = {k: v for k, v in os.environ.items() if k not in REPO_LOCATION_VARS}
    env["LC_ALL"] = "C"
    proc = run_git(["git", "remote", "get-url", "--push", "--all", "origin"], clone, env)
    if proc.returncode not in (0, 2):
        raise SystemExit(
            (proc.stderr or proc.stdout or b"Git command failed").decode("utf-8", errors="replace")
        )
    return proc.stdout.decode("utf-8", errors="replace").strip()


def check_remote_url(clone, url, origin, label, same):
    """Fail with guidance unless url resolves to the shared bare repository origin."""
    if url.startswith("file://"):
        url_path = url2pathname(urlsplit(url).path)
    elif "://" in url:
        raise SystemExit(f"{label} is {url}, not a local folder. {same}")
    else:
        url_path = url
    target = Path(url_path)
    if not target.is_absolute():
        # Git resolves relative remote paths from the clone, not from our cwd.
        target = clone / target
    try:
        found = target.exists()
        matches = found and target.samefile(origin)
    except (OSError, ValueError):
        found = matches = False
    if not found:
        raise SystemExit(f"{label} {url} was not found. {same}")
    if not matches:
        if label.endswith("'s origin"):
            raise SystemExit(same)
        raise SystemExit(f"{label} {url} is not this attempt's team.git. {same}")


def verify_intro(alex):
    root = alex.parent
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-01-")
        or not (alex / ".git").is_dir()
    ):
        raise SystemExit("Use the Alex folder printed by start 01.")
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 01 again.")
    tip = git(origin, "rev-parse", "refs/heads/main")
    for clone in [alex, root / "Maya"]:
        if not (clone / ".git").is_dir():
            raise SystemExit(f"{clone.name}'s clone is missing. Run start 01 again.")
        check_remote(clone, origin)
        if git(clone, "config", "--get", "core.autocrlf", expect=(0, 1)) != "false":
            raise SystemExit(
                f"Line-ending setting changed in {clone.name}'s clone. "
                "Keep core.autocrlf false, or run start 01 again for a fresh attempt."
            )
        if git(clone, "branch", "--show-current") != "main" or git(clone, "status", "--porcelain", "--untracked-files=all"):
            raise SystemExit("Check that both clones are on main with a clean working tree.")
        seen = git(clone, "rev-parse", "--verify", "--quiet", "origin/main", expect=(0, 1))
        if seen != tip:
            raise SystemExit(f"Fetch the shared update in {clone.name}'s clone.")
        head = git(clone, "rev-parse", "HEAD")
        if head != tip:
            owner = "Your" if clone == alex else f"{clone.name}'s"
            # Exit 1 with no output means no common ancestor: treat it as divergence.
            base = git(clone, "merge-base", "HEAD", tip, expect=(0, 1))
            if base == tip:
                # Ahead only: Git would say "Already up to date", yet the tips differ.
                raise SystemExit(
                    f"{owner} local main has commits the shared main lacks. "
                    "It is ahead, not behind, so git merge --ff-only origin/main "
                    'reports "Already up to date" and changes nothing. '
                    "Stop: do not merge or push here. Start a fresh attempt."
                )
            if base != head:
                raise SystemExit(
                    f"{owner} local main and the shared main have diverged. "
                    "Each has commits the other lacks. "
                    "Stop: a fast-forward is not possible. Start a fresh attempt."
                )
            raise SystemExit(f"Fetched. {owner} local main still needs a fast-forward.")
        handoff = (clone / "shift.md").read_bytes().decode("utf-8", errors="replace")
        if handoff.replace("\r\n", "\n").strip() != "Evening: review closed tickets.":
            raise SystemExit("The handoff file should show the evening shift.")
    print("PASS: Both clones share the same remote, commit and handoff.")


TASKS = "export const tasks = [];"
DEBUG = 'console.log("tasks loaded", tasks.length);'
TASKS_DEBUG = TASKS + "\n" + DEBUG
DUE = "export const dueSoon = (task) => task.daysLeft <= 2;"
DUE_FILE = "due.mjs"
TASKS_FILE = "tasks.mjs"


def status_lines(folder):
    """Porcelain status entries; the branch header keeps the first entry's leading space."""
    return git(folder, "status", "--porcelain", "--untracked-files=all", "--branch").splitlines()[1:]


def write_lf(path, text):
    path.write_text(text + "\n", encoding="utf-8", newline="\n")


def lf(text):
    """Exact file text with one deliberate normalization: CRLF line endings become LF."""
    return text.replace("\r\n", "\n")


def committed(folder, spec):
    """Raw, unstripped blob text for spec (for example HEAD:tasks.mjs), or None if absent."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")
    proc = run_git(["git", "cat-file", "blob", spec], folder, env)
    if proc.returncode:
        return None
    return lf(proc.stdout.decode("utf-8", errors="replace"))


SAFE_NAME = re.compile(r"[A-Za-z0-9._/+=-]+")


def staged_names(folder):
    """Raw staged paths (NUL-separated, never C-quoted or whitespace-stripped)."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")
    proc = run_git(["git", "diff", "--cached", "--no-renames", "--name-only", "-z"], folder, env)
    if proc.returncode:
        raise SystemExit(proc.stderr.decode("utf-8", errors="replace") or "Git command failed")
    return [n for n in proc.stdout.decode("utf-8", errors="replace").split("\0") if n]


def shell_commands(command, names, pathspec=True):
    """Copyable `command NAME` lines; quoted per shell when a name needs it."""
    if all(SAFE_NAME.fullmatch(n) and not n.startswith("-") for n in names):
        return [f"{command} {n}" for n in names]

    def spec(name):
        # Glob characters or a leading colon would be read as pathspec magic.
        if pathspec and (name.startswith(":") or set(name) & set("*?[\\")):
            return ":(literal)" + name
        return name

    def powershell(text):
        for quote in "'\u2018\u2019\u201a\u201b":
            text = text.replace(quote, quote * 2)
        return f"'{text}'"

    lines = ["In Bash:"]
    lines += [f"{command} -- {shlex.quote(spec(n))}" for n in names]
    lines.append("In PowerShell:")
    lines += [f"{command} -- {powershell(spec(n))}" for n in names]
    return lines


def unstage_commands(names):
    """Copyable git restore --staged lines; quoted per shell when a name needs it."""
    return shell_commands("git restore --staged", names)


SAVE_COMMAND = "git checkout-index --prefix=../saved/"


def save_commands(names):
    """Copy staged versions into the attempt's saved folder (no shell redirection,
    so PowerShell cannot re-encode the bytes). checkout-index takes plain names."""
    return shell_commands(SAVE_COMMAND, names, pathspec=False)


def staged_only(folder, name):
    """True when the working copy of name is gone or differs from its staged version,
    so unstaging would leave the staged content without a readily accessible copy."""
    staged = committed(folder, f":0:{name}")
    if staged is None:
        return False
    path = folder / name
    if not path.is_file():
        return True
    return lf(path.read_bytes().decode("utf-8", errors="replace")) != staged


def working_differs_from_index(folder, name):
    """True when the working bytes of name differ from its staged blob (or either is
    missing). Compares raw bytes, so staging the working file would change the content."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", LC_ALL="C")
    proc = run_git(["git", "cat-file", "blob", f":0:{name}"], folder, env)
    path = folder / name
    if proc.returncode or not path.is_file():
        return True
    return path.read_bytes() != proc.stdout


def require_debug_kept(alex):
    """Before advising a commit: the unstaged debug line must still be in tasks.mjs."""
    path = alex / TASKS_FILE
    text = lf(path.read_bytes().decode("utf-8", errors="replace")) if path.is_file() else ""
    if DEBUG not in text:
        raise SystemExit(
            "The debug line is gone from tasks.mjs. git restore --staged keeps your edit; "
            "git restore without --staged discards it. Do not commit; run start 02 again "
            "for a fresh attempt."
        )
    if text != TASKS_DEBUG + "\n":
        raise SystemExit(
            "tasks.mjs no longer matches the setup apart from the debug line. "
            "Do not commit; run start 02 again for a fresh attempt."
        )


def start_stage(parent):
    root = attempt_dir(parent, "02")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000001 +0000\n"
        "data <<END\nStart the TaskFlow list\nEND\n"
        f"M 100644 inline {FILE}\ndata <<END\n{BASE}\nEND\n"
        f"M 100644 inline {TASKS_FILE}\ndata <<END\n{TASKS}\nEND\n\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex = root / "Alex"
    # Alex staged a temporary debug line, then kept working without staging.
    write_lf(alex / TASKS_FILE, TASKS_DEBUG)
    git(alex, "add", TASKS_FILE)
    write_lf(alex / FILE, ALEX)
    write_lf(alex / DUE_FILE, DUE)
    expected = {f" M {FILE}", f"M  {TASKS_FILE}", f"?? {DUE_FILE}"}
    if set(status_lines(alex)) != expected:
        raise SystemExit("Unexpected starting state in Alex's clone.")
    print(alex)
    return alex


def working_mode_problem(repo, path):
    """Return why git add would stage a non-100644 mode for path, or None."""
    if (
        path.stat().st_mode & 0o111
        and git(repo, "config", "--bool", "core.fileMode", expect=(0, 1)) != "false"
    ):
        # git add would stage mode 100755 here, which the final check rejects.
        return "is marked executable on disk"
    return None


def verify_stage(alex):
    root = alex.parent
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-02-")
        or not (alex / ".git").is_dir()
    ):
        raise SystemExit("Use the Alex folder printed by start 02.")
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 02 again.")
    pushed = "The shared repository changed. Do not push in this lab. Run start 02 again."
    if git(origin, "rev-list", "--count", "refs/heads/main", expect=(0, 128)) != "1":
        raise SystemExit(pushed)
    if git(origin, "for-each-ref", "--format=%(refname)") != "refs/heads/main":
        raise SystemExit(pushed)
    shared = git(origin, "rev-parse", "refs/heads/main")
    maya = root / "Maya"
    if not (maya / ".git").is_dir():
        raise SystemExit("Leave Maya's clone unchanged. Run start 02 again.")
    # Maya never fetches in this lab, so her origin/main records the original shared tip.
    seed = git(maya, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main", expect=(0, 1))
    if seed != shared:
        raise SystemExit(pushed)
    if git(alex, "branch", "--show-current") != "main":
        raise SystemExit("Stay on main in Alex's clone.")
    head = git(alex, "rev-parse", "HEAD")
    if head != shared:
        if not git(alex, "ls-tree", "--name-only", "HEAD", "--", TASKS_FILE):
            raise SystemExit(
                "tasks.mjs is missing from the commit. Keep it tracked and "
                "run start 02 again for a fresh attempt."
            )
        head_tasks = committed(alex, f"HEAD:{TASKS_FILE}") or ""
        if DEBUG in head_tasks:
            raise SystemExit(
                "The debug line from tasks.mjs entered the commit. "
                "Run start 02 again and unstage it with git restore --staged tasks.mjs "
                "before you commit."
            )
        if head_tasks != TASKS + "\n":
            raise SystemExit(
                "tasks.mjs in the commit differs from the shared version. "
                "Run start 02 again for a fresh attempt."
            )
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    tasks_staged = bool(git(alex, "diff", "--cached", "--name-only", "--", TASKS_FILE))
    if tasks_staged and staged_only(alex, TASKS_FILE):
        # The working tasks.mjs was deleted or edited after staging, so unstaging would
        # drop the only readily accessible copy of the staged version: warn first.
        unstage = (
            "Warning: the staged version of tasks.mjs exists only in the index, because the "
            "working copy was deleted or edited after staging. Unstaging would leave that "
            "staged content without an easy copy. Save it first; this writes it to the "
            "saved folder next to Alex:\n"
            + "\n".join(save_commands([TASKS_FILE]))
            + "\nThe index still holds a change to tasks.mjs, so a plain git commit would "
            "record it. Only after saving, unstage it with git restore --staged tasks.mjs. "
            "Or run start 02 again for a fresh attempt."
        )
    elif DEBUG in lf(
        (alex / TASKS_FILE).read_bytes().decode("utf-8", errors="replace")
        if (alex / TASKS_FILE).is_file() else ""
    ):
        unstage = (
            "The index still holds a change to tasks.mjs, so a plain git commit would record "
            "it. Unstage it with git restore --staged tasks.mjs; the debug line stays on disk."
        )
    else:
        # For example git rm tasks.mjs: the deletion is staged and the working file is
        # gone, so neither the index nor the disk holds the debug line any more.
        unstage = (
            "The index still holds a change to tasks.mjs, so a plain git commit would record "
            "it. The debug line is no longer in the working tasks.mjs (the file was deleted "
            "or edited), and git restore --staged tasks.mjs only resets the index entry; it "
            "does not bring the debug line back. Do not commit; run start 02 again for a "
            "fresh attempt."
        )
    if head != shared and (
        f"?? {DUE_FILE}" in untracked or committed(alex, f"HEAD:{DUE_FILE}") is None
    ):
        # Staging due.mjs now would need a second commit, which this lab rejects.
        raise SystemExit(
            "The new commit is missing due.mjs. Adding it now would need a second commit, "
            "but the filter and helper belong in one commit. Do not amend or reset here; "
            "run start 02 again and stage filters.mjs and due.mjs together before committing."
        )
    if head != shared and [line for line in status if line[0] not in " ?"]:
        raise SystemExit(
            "A new commit already exists, so committing these staged changes would make a "
            "second commit. Run start 02 again and check git diff --cached before committing:\n"
            + "\n".join(line for line in status if line[0] not in " ?")
        )
    if f"?? {DUE_FILE}" in untracked:
        # Check the working file before advising git add: staging an edited or
        # executable due.mjs would record content or mode that the final check rejects.
        due_path = alex / DUE_FILE
        if lf(due_path.read_bytes().decode("utf-8", errors="replace")) != DUE + "\n":
            due_problem = "no longer matches the setup"
        else:
            due_problem = working_mode_problem(alex, due_path)
        if due_problem:
            raise SystemExit(
                f"due.mjs {due_problem} and is still untracked, so staging and committing "
                "it would fail verification. Do not stage or commit; run start 02 again for a "
                "fresh attempt."
            )
        # Both wanted files must still be usable before staging advice: if the open filter
        # is neither staged nor on disk (for example after git restore filters.mjs), adding
        # due.mjs alone can only lead to an incomplete commit.
        filter_path = alex / FILE
        if committed(alex, f":{FILE}") != ALEX + "\n":
            if not filter_path.is_file():
                filter_problem = "is missing from the working tree"
            elif lf(filter_path.read_bytes().decode("utf-8", errors="replace")) != ALEX + "\n":
                filter_problem = "no longer matches the setup"
            else:
                filter_problem = working_mode_problem(alex, filter_path)
            if filter_problem:
                raise SystemExit(
                    f"filters.mjs {filter_problem}, so the open filter edit is neither staged "
                    "nor on disk, and due.mjs is still untracked. Staging due.mjs now would only "
                    "lead to an incomplete commit. Do not stage or commit; run start 02 again "
                    "for a fresh attempt."
                )
        message = (
            "due.mjs is still untracked. A commit only takes what the index holds; "
            "stage it with git add due.mjs."
        )
        raise SystemExit(message + (" " + unstage if tasks_staged else ""))
    if tasks_staged:
        raise SystemExit(unstage)
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    staged = [line for line in status if line[0] not in " ?"]
    if staged:
        # Any other staged path would enter the commit and fail the exact-tree check below.
        expected = {FILE, DUE_FILE}
        extra = [name for name in staged_names(alex) if name not in expected]
        if extra:
            message = (
                "The index also holds paths that do not belong in this commit, so a plain "
                "git commit would record them. Unstage each one before committing:\n"
                + "\n".join(unstage_commands(extra))
            )
            at_risk = [name for name in extra if staged_only(alex, name)]
            if at_risk:
                # Unstaging would drop the only readily accessible copy of these versions.
                message = (
                    "Warning: the staged version of these paths exists only in the index, "
                    "because the working copy was deleted or edited after staging:\n"
                    + "\n".join(at_risk)
                    + "\nUnstaging would leave that staged content without an easy copy. "
                    "Save it first; this writes it to the saved folder next to Alex:\n"
                    + "\n".join(save_commands(at_risk))
                    + "\nOr run start 02 again for a fresh attempt.\n"
                    + message
                )
            raise SystemExit(message)
        # Only recommend a commit when the index holds both required entries exactly.
        # Staged changes alone are not enough: due.mjs without the filter is incomplete.
        for name, text in ((FILE, ALEX), (DUE_FILE, DUE)):
            path = alex / name
            work = lf(path.read_bytes().decode("utf-8", errors="replace")) if path.is_file() else ""
            if committed(alex, f":{name}") == text + "\n":
                # The final check rejects any committed mode other than 100644, so a
                # staged executable entry must be fixed before a commit is recommended.
                mode = (git(alex, "ls-files", "-s", "--", name).split() or [""])[0]
                if mode != "100644" and working_differs_from_index(alex, name):
                    # git add --chmod=-x would also stage the later working edit and
                    # replace the reviewed staged content, so do not recommend it here.
                    raise SystemExit(
                        f"The index holds {name} with file mode {mode} instead of 100644, and "
                        "the file also changed on disk after you staged it (see git diff). "
                        f"git add --chmod=-x {name} would stage that later edit too and replace "
                        "the reviewed staged content. Do not stage or commit; run start 02 "
                        "again for a fresh attempt."
                    )
                if mode != "100644":
                    raise SystemExit(
                        f"The index holds {name} with file mode {mode} instead of 100644, so a "
                        "plain git commit would record it as executable and fail verification. "
                        f"Do not commit yet: git add --chmod=-x {name} clears the executable "
                        "bit in the index, or run start 02 again for a fresh attempt."
                    )
                if work == text + "\n" and not git(alex, "diff", "--name-only", "--", name):
                    continue
                # The index is right, but a later disk edit would stay behind unstaged
                # and fail the final check, so a commit must not be recommended here.
                # Both commands refuse to replace an earlier backup of the same name,
                # so repeating this recovery never overwrites a previously saved version.
                backup = alex.parent / "saved" / "later" / name
                existing = (
                    (
                        f"\nA saved copy already exists at ../saved/later/{name}. The "
                        "commands below will not overwrite it; move or rename that copy "
                        "first if you also want to keep this edit."
                    )
                    if backup.exists()
                    else ""
                )
                keep = (
                    (
                        "\nTo keep the later edit, copy the working file before anything "
                        "overwrites it; this writes it to saved/later next to Alex and "
                        "stops without copying if a saved copy of that name already exists:\n"
                        "In Bash:\n"
                        f"mkdir -p ../saved/later && test ! -e ../saved/later/{name} "
                        f"&& cp {name} ../saved/later/\n"
                        "In PowerShell:\n"
                        f"if (Test-Path ..\\saved\\later\\{name}) "
                        "{ 'A saved copy already exists; nothing copied.' } else { "
                        "New-Item -ItemType Directory -Force ..\\saved\\later | Out-Null; "
                        f"Copy-Item {name} ..\\saved\\later\\ }}"
                        + existing
                    )
                    if path.is_file()
                    else ""
                )
                raise SystemExit(
                    f"The index holds {name} as the setup left it, but the file changed on "
                    "disk after you staged it (see git diff). A commit would leave that edit "
                    "unstaged and fail verification. Do not commit yet. Compare both "
                    f"patches first: git diff --cached -- {name} shows what is staged, and "
                    f"git diff -- {name} shows the later edit on disk."
                    + keep
                    + f"\nThen git restore {name} copies the staged version back and discards "
                    "the later edit in this folder, or run start 02 again for a fresh attempt "
                    "(a new folder; the saved copy stays where it is)."
                )
            if work == text + "\n" and committed(alex, f":{name}") != committed(alex, f"HEAD:{name}"):
                # The index holds a different version than both HEAD and the working copy,
                # so git add would replace the only readily accessible copy of it, and a
                # plain commit would record that version rather than leave the file out.
                raise SystemExit(
                    f"Warning: the index holds a different version of {name} than the setup "
                    "left, and that staged version exists only in the index, because the "
                    "working copy now matches the setup (compare git diff --cached and "
                    f"git diff for {name}). A plain git commit would record that staged "
                    "version and fail verification. Do not commit yet. Staging the working "
                    "copy would replace the staged version, so save it first; this writes it "
                    "to the saved folder next to Alex:\n"
                    + "\n".join(save_commands([name]))
                    + f"\nThen stage the working copy with git add {name}, check git diff "
                    "--cached, and commit only when filters.mjs and due.mjs are both staged. "
                    "Or run start 02 again for a fresh attempt."
                )
            if work == text + "\n":
                # The index still holds HEAD's version, so the change is simply unstaged.
                # git add would stage an executable bit that the final check rejects.
                problem = working_mode_problem(alex, path)
                if problem:
                    raise SystemExit(
                        f"The index does not hold {name} as the setup left it, and {name} "
                        f"{problem}, so staging and committing it would fail verification. "
                        "Do not stage or commit; run start 02 again for a fresh attempt."
                    )
                raise SystemExit(
                    f"The index still holds the committed version of {name}, so a plain git "
                    f"commit would leave this change out. Stage it with git add {name}, check git diff --cached, "
                    "and commit only when filters.mjs and due.mjs are both staged."
                )
            raise SystemExit(
                f"{name} no longer matches the setup, so the index cannot hold the expected "
                "change. Do not commit; run start 02 again for a fresh attempt."
            )
        # The commit would pass only if the unstaged debug line is still on disk.
        require_debug_kept(alex)
        raise SystemExit(
            "Staged changes are still waiting in the index. Check git diff --cached, "
            "then commit:\n" + "\n".join(staged)
        )
    if head == shared:
        require_debug_kept(alex)
        # Only advise staging when both wanted working files still hold the setup's text.
        for name, text in ((FILE, ALEX), (DUE_FILE, DUE)):
            path = alex / name
            if not path.is_file():
                problem = "is missing from the working tree"
            elif lf(path.read_bytes().decode("utf-8", errors="replace")) != text + "\n":
                problem = "no longer matches the setup"
            else:
                problem = working_mode_problem(alex, path)
                if not problem:
                    continue
            raise SystemExit(
                f"No new commit yet, and {name} {problem}, so staging and committing it "
                "would fail verification. Do not commit; run start 02 again for a fresh attempt."
            )
        raise SystemExit("No new commit yet. Stage the open filter and due.mjs, then commit.")
    if git(alex, "show", "-s", "--format=%P", "HEAD") != shared:
        raise SystemExit("Expected one new commit directly after the shared tip. Run start 02 again.")
    # Exact contents: only CRLF is normalized, so stray blank lines or spaces fail.
    if committed(alex, f"HEAD:{FILE}") != ALEX + "\n":
        # Restaging the filter now would need a second commit, which this lab rejects.
        raise SystemExit(
            "The open filter is not in the commit as the setup left it. Fixing it now would "
            "need a second commit; do not amend or reset here. Run start 02 again for a "
            "fresh attempt and leave filters.mjs unedited before staging it."
        )
    if committed(alex, f"HEAD:{DUE_FILE}") != DUE + "\n":
        raise SystemExit(
            "due.mjs is not in the commit as the setup left it. Fixing it now would need a "
            "second commit; do not amend or reset here. Run start 02 again for a fresh attempt."
        )
    names = sorted(git(alex, "ls-tree", "--name-only", "HEAD").splitlines())
    if names != sorted([DUE_FILE, FILE, TASKS_FILE]):
        raise SystemExit("The commit should hold only due.mjs, filters.mjs and tasks.mjs.")
    # Content checks ignore file modes, so compare modes and the changed paths directly.
    for entry in git(alex, "ls-tree", "HEAD").splitlines():
        mode, name = entry.split()[0], entry.split("\t", 1)[1]
        if mode != "100644":
            raise SystemExit(
                f"The commit records {name} with file mode {mode} instead of 100644. "
                "Fixing it now would need a second commit; do not amend or reset here. "
                "Run start 02 again for a fresh attempt."
            )
    changed = git(alex, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
                  shared, "HEAD").splitlines()
    if sorted(changed) != sorted([DUE_FILE, FILE]):
        raise SystemExit(
            "The commit should change exactly due.mjs and filters.mjs compared with the "
            "shared tip, but it changes:\n" + "\n".join(sorted(changed))
            + "\nRun start 02 again for a fresh attempt."
        )
    tasks_path = alex / TASKS_FILE
    work = tasks_path.read_bytes().decode("utf-8", errors="replace") if tasks_path.is_file() else ""
    work = lf(work)
    if DEBUG not in work:
        raise SystemExit(
            "The debug line is gone from tasks.mjs. git restore --staged keeps your edit; "
            "git restore without --staged discards it. Run start 02 again."
        )
    if work != TASKS_DEBUG + "\n" or status != [f" M {TASKS_FILE}"]:
        raise SystemExit(
            "Only the unstaged debug line in tasks.mjs should differ from the commit:\n"
            + "\n".join(status)
        )
    if (
        git(maya, "rev-parse", "HEAD") != shared
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
    ):
        raise SystemExit("Leave Maya's clone unchanged. Run start 02 again.")
    print("PASS: The commit holds the open filter and due.mjs. The debug line stays unstaged.")


HELP_FILE = "help.mjs"
FILTER_BUG = (
    "export const byStatus = (tasks, status) => tasks.filter((task) => task.status = status);"
)
FILTER_FIX = (
    "export const byStatus = (tasks, status) => tasks.filter((task) => task.status === status);"
)
HELP_OLD = 'export const help = "Type a filter.";'
HELP_NEW = 'export const help = "Type all, open or closed to filter tasks.";'
START_SUBJECT = "Starting point"
FIX_SUBJECT = "Fix filter behavior"
HELP_SUBJECT = "Clarify help text"
# (path, starting text, edited text, expected subject, label), in the required commit order.
SPLIT_STEPS = (
    (FILE, FILTER_BUG, FILTER_FIX, FIX_SUBJECT, "filter fix"),
    (HELP_FILE, HELP_OLD, HELP_NEW, HELP_SUBJECT, "help edit"),
)
RESTART_03 = "Do not amend or reset here; run start 03 again for a fresh attempt."


def read_lf(path):
    """Working text with CRLF normalized to LF, or None when the file is missing."""
    return lf(path.read_bytes().decode("utf-8", errors="replace")) if path.is_file() else None


def start_commits(parent):
    root = attempt_dir(parent, "03")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000003 +0000\n"
        f"data <<END\n{START_SUBJECT}\nEND\n"
        f"M 100644 inline {FILE}\ndata <<END\n{FILTER_BUG}\nEND\n"
        f"M 100644 inline {HELP_FILE}\ndata <<END\n{HELP_OLD}\nEND\n\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex = root / "Alex"
    # Alex saved two unrelated edits; neither is staged yet.
    write_lf(alex / FILE, FILTER_FIX)
    write_lf(alex / HELP_FILE, HELP_NEW)
    if set(status_lines(alex)) != {f" M {FILE}", f" M {HELP_FILE}"}:
        raise SystemExit("Unexpected starting state in Alex's clone.")
    print(alex)
    return alex


def check_split_commit(alex, commit, index):
    """One new commit must hold exactly one step: right file, content, mode and message."""
    name, _old, new, subject, label = SPLIT_STEPS[index]
    short = git(alex, "rev-parse", "--short", commit)
    parents = git(alex, "show", "-s", "--format=%P", commit).split()
    if len(parents) != 1:
        raise SystemExit(f"Commit {short} is a merge, not a single edit. {RESTART_03}")
    changed = sorted(
        git(alex, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
            parents[0], commit).splitlines()
    )
    if changed == sorted([FILE, HELP_FILE]):
        raise SystemExit(
            f"Commit {short} records both filters.mjs and help.mjs, so Maya cannot review or "
            f"revert the filter fix without the help edit. {RESTART_03} Stage only "
            "filters.mjs for the first commit and check git diff --cached before committing."
        )
    if changed != [name]:
        if index == 0 and changed == [HELP_FILE]:
            raise SystemExit(
                "The first new commit holds the help edit, not the filter fix. Maya needs the "
                f"filter fix today, so commit filters.mjs before help.mjs. {RESTART_03}"
            )
        raise SystemExit(
            f"Commit {short} should change only {name}, but it changes:\n"
            + ("\n".join(changed) or "(nothing)") + f"\n{RESTART_03}"
        )
    if committed(alex, f"{commit}:{name}") != new + "\n":
        raise SystemExit(
            f"{name} in commit {short} is not the {label} as the setup left it. {RESTART_03}"
        )
    for entry in git(alex, "ls-tree", commit).splitlines():
        mode, path = entry.split()[0], entry.split("\t", 1)[1]
        if mode != "100644":
            raise SystemExit(
                f"Commit {short} records {path} with file mode {mode} instead of 100644. "
                + RESTART_03
            )
    got = git(alex, "show", "-s", "--format=%s", commit)
    if got != subject:
        raise SystemExit(
            f'Commit {short} has the subject "{got}". The subject names the change; this lab '
            f'expects exactly "{subject}". {RESTART_03}'
        )
    if not git(alex, "show", "-s", "--format=%b", commit):
        raise SystemExit(
            f"Commit {short} has no body. After the subject, add a body that records a "
            "constraint the diff cannot show, for example with a second -m. " + RESTART_03
        )


def verify_commits(alex):
    root = alex.parent
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-03-")
        or not (alex / ".git").is_dir()
    ):
        raise SystemExit("Use the Alex folder printed by start 03.")
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 03 again.")
    pushed = "The shared repository changed. Do not push in this lab. Run start 03 again."
    if git(origin, "rev-list", "--count", "refs/heads/main", expect=(0, 128)) != "1":
        raise SystemExit(pushed)
    if git(origin, "for-each-ref", "--format=%(refname)") != "refs/heads/main":
        raise SystemExit(pushed)
    shared = git(origin, "rev-parse", "refs/heads/main")
    maya = root / "Maya"
    leave_maya = "Leave Maya's clone unchanged. Run start 03 again."
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    seed = git(maya, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main", expect=(0, 1))
    if seed != shared:
        raise SystemExit(pushed)
    if (
        git(maya, "rev-parse", "HEAD") != shared
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
    ):
        raise SystemExit(leave_maya)
    if git(alex, "branch", "--show-current") != "main":
        raise SystemExit("Stay on main in Alex's clone.")
    if git(alex, "merge-base", "HEAD", shared, expect=(0, 1)) != shared:
        raise SystemExit(f"Alex's main no longer builds on the starting point. {RESTART_03}")
    commits = git(alex, "rev-list", "--reverse", f"{shared}..HEAD").split()
    if len(commits) > 2:
        raise SystemExit(
            f"Expected two new commits, the filter fix and then the help text, but found "
            f"{len(commits)}. {RESTART_03}"
        )
    for index, commit in enumerate(commits):
        check_split_commit(alex, commit, index)
    done = SPLIT_STEPS[: len(commits)]
    pending = SPLIT_STEPS[len(commits):]
    pending_names = [step[0] for step in pending]
    staged = staged_names(alex)
    unstaged = git(alex, "diff", "--name-only", "--no-renames").splitlines()
    for name, _old, _new, _subject, label in done:
        if name in staged or name in unstaged:
            raise SystemExit(
                f"{name} changed after you committed the {label} (see git status). The "
                "recorded commit is fine, but this lab expects the working files intact. "
                + RESTART_03
            )
    extra = [n for n in staged if n not in pending_names and n not in (FILE, HELP_FILE)]
    if extra:
        message = (
            "The index also holds paths that do not belong in this lab, so a plain git commit "
            "would record them. Unstage each one before committing:\n"
            + "\n".join(unstage_commands(extra))
        )
        at_risk = [n for n in extra if staged_only(alex, n)]
        if at_risk:
            message = (
                "Warning: the staged version of these paths exists only in the index, because "
                "the working copy was deleted or edited after staging:\n"
                + "\n".join(at_risk)
                + "\nSave it first; this writes it to the saved folder next to Alex:\n"
                + "\n".join(save_commands(at_risk))
                + "\nOr run start 03 again for a fresh attempt.\n"
                + message
            )
        raise SystemExit(message)
    for name, old, new, _subject, label in pending:
        work = read_lf(alex / name)
        index_text = committed(alex, f":{name}")
        if work == new + "\n":
            if name in staged and index_text != new + "\n":
                raise SystemExit(
                    f"The index holds a different version of {name} than the {label}, so a "
                    "plain git commit would record it. Do not commit; run start 03 again for "
                    "a fresh attempt."
                )
            # Text matches after CRLF normalization, but Git compares raw bytes: a
            # line-ending-only change after staging would leave the tree dirty.
            # A mode-only difference (index 100755, disk 100644) is not a byte change;
            # the file-mode check below gives the git add --chmod=-x advice for it.
            if name in staged and name in unstaged and git(
                alex, "-c", "core.fileMode=false", "diff", "--name-only", "--no-renames",
                "--", name,
            ):
                raise SystemExit(
                    f"The index holds the {label}, but {name} on disk still differs from the "
                    f"staged version (for example only in line endings; see git diff -- {name}). "
                    "A commit now would leave the working tree dirty. Do not commit yet. "
                    f"git restore {name} copies the staged version back and discards the later "
                    "change, or run start 03 again for a fresh attempt."
                )
            continue
        if name in staged and index_text == new + "\n":
            raise SystemExit(
                f"The index holds the {label}, but {name} changed on disk after you staged it. "
                f"Do not commit yet. Compare git diff --cached -- {name} (staged) with "
                f"git diff -- {name} (the later edit). git restore {name} copies the staged "
                "version back and discards the later edit, or run start 03 again."
            )
        if work is None:
            raise SystemExit(
                f"{name} is missing from the working tree, so the {label} is lost. "
                "Do not commit; run start 03 again for a fresh attempt."
            )
        if work == old + "\n":
            raise SystemExit(
                f"The {label} is gone from {name}. git restore --staged only unstages; "
                "git restore without --staged discards the working-tree edit. "
                "Do not commit; run start 03 again for a fresh attempt."
            )
        raise SystemExit(
            f"{name} no longer matches the {label} from the setup. "
            "Do not commit; run start 03 again for a fresh attempt."
        )
    for name in pending_names:
        if name in staged:
            mode = (git(alex, "ls-files", "-s", "--", name).split() or [""])[0]
            if mode != "100644":
                raise SystemExit(
                    f"The index holds {name} with file mode {mode} instead of 100644, so a "
                    f"plain git commit would record it as executable. Do not commit yet: "
                    f"git add --chmod=-x {name} clears the bit in the index, or run start 03 "
                    "again for a fresh attempt."
                )
        else:
            problem = working_mode_problem(alex, alex / name)
            if problem:
                raise SystemExit(
                    f"{name} {problem}, so staging and committing it would fail verification. "
                    "Do not stage or commit; run start 03 again for a fresh attempt."
                )
    if not commits:
        if FILE in staged and HELP_FILE in staged:
            raise SystemExit(
                "The index holds both filters.mjs and help.mjs, so a plain git commit would mix "
                "the filter fix and the help edit. Unstage the help edit with "
                "git restore --staged help.mjs; the edit stays on disk. Check git diff --cached "
                "again before committing."
            )
        if HELP_FILE in staged:
            raise SystemExit(
                "The index holds only help.mjs, but the filter fix comes first. Unstage it with "
                "git restore --staged help.mjs (the edit stays on disk), then stage the filter "
                "fix with git add filters.mjs."
            )
        if FILE in staged:
            raise SystemExit(
                "Staged changes are still waiting in the index: filters.mjs. Check "
                f'git diff --cached, then commit with the subject "{FIX_SUBJECT}" and a body.'
            )
        raise SystemExit(
            "No new commit yet. Both edits are unstaged. Stage only the filter fix with "
            "git add filters.mjs."
        )
    if len(commits) == 1:
        if HELP_FILE in staged:
            raise SystemExit(
                "Staged changes are still waiting in the index: help.mjs. Check "
                f'git diff --cached, then commit with the subject "{HELP_SUBJECT}" and a body.'
            )
        raise SystemExit(
            "The filter fix is committed. The help edit is still unstaged: stage it with "
            "git add help.mjs, check git diff --cached, then commit."
        )
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if status:
        raise SystemExit(
            "Both commits are in place, but Git still reports changes:\n" + "\n".join(status)
            + f"\n{RESTART_03}"
        )
    print("PASS: Filter fix and help text are separate commits with bodies. The tree is clean.")


NOTE_FILE = "shift.md"
NOTE_OLD = "Evening: review closed tickets."
NOTE_NEW = "Evening: review closed tickets, then hand off open tickets to Maya."
BRANCH_BASE_SUBJECT = "Start the TaskFlow handoff"
# (branch, path, starting text, edited text, label): one distinct change per branch.
BRANCH_STEPS = (
    ("filter", FILE, BASE, ALEX, "open filter"),
    ("note", NOTE_FILE, NOTE_OLD, NOTE_NEW, "handoff note"),
)
RESTART_04 = "Keep this attempt as evidence and run start 04 again for a fresh attempt."


def start_branches(parent):
    root = attempt_dir(parent, "04")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000004 +0000\n"
        f"data <<END\n{BRANCH_BASE_SUBJECT}\nEND\n"
        f"M 100644 inline {FILE}\ndata <<END\n{BASE}\nEND\n"
        f"M 100644 inline {NOTE_FILE}\ndata <<END\n{NOTE_OLD}\nEND\n\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex = root / "Alex"
    if git(alex, "branch", "--show-current") != "main" or status_lines(alex):
        raise SystemExit("Unexpected starting state in Alex's clone.")
    print(alex)
    return alex


def branch_tip(folder, name):
    """Commit ID of a local branch, or an empty string when the branch does not exist."""
    return git(
        folder, "rev-parse", "--verify", "--quiet", f"refs/heads/{name}^{{commit}}", expect=(0, 1)
    )


def pending_changes(alex):
    """Explain uncommitted edits, which belong to no branch and follow a switch."""
    status = status_lines(alex)
    if not status:
        return ""
    return (
        "\nGit status shows uncommitted changes:\n" + "\n".join(status)
        + "\nUncommitted edits belong to no branch yet. They stay in the working tree and "
        "follow you across git switch, or make Git refuse to switch. Commit each edit on "
        "its own branch before you switch."
    )


def verify_branches(alex):
    root = alex.parent
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-04-")
        or not (alex / ".git").is_dir()
    ):
        raise SystemExit("Use the Alex folder printed by start 04.")
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 04 again.")
    pushed = "The shared repository changed. Do not push in this lab. Run start 04 again."
    if git(origin, "rev-list", "--count", "refs/heads/main", expect=(0, 128)) != "1":
        raise SystemExit(pushed)
    if git(origin, "for-each-ref", "--format=%(refname)") != "refs/heads/main":
        raise SystemExit(pushed)
    shared = git(origin, "rev-parse", "refs/heads/main")
    maya = root / "Maya"
    leave_maya = "Leave Maya's clone unchanged. Run start 04 again."
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    seed = git(maya, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main", expect=(0, 1))
    if seed != shared:
        raise SystemExit(pushed)
    if (
        git(maya, "rev-parse", "HEAD") != shared
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
    ):
        raise SystemExit(leave_maya)
    main = branch_tip(alex, "main")
    if main != shared:
        if main and git(alex, "merge-base", shared, main, expect=(0, 1)) == shared:
            raise SystemExit(
                "Alex's main has new commits, so a change landed on main instead of on its own "
                "branch (git log --oneline origin/main..main lists them). " + RESTART_04
                + " There, create each branch before you commit, for example "
                "git switch -c filter main."
            )
        raise SystemExit("Alex's main no longer points at the starting commit. " + RESTART_04)
    tips = {}
    for branch, _name, _old, _new, label in BRANCH_STEPS:
        tip = branch_tip(alex, branch)
        if not tip:
            raise SystemExit(
                f"Alex's clone has no {branch} branch yet. Create it from main with "
                f"git switch -c {branch} main, then commit the {label} there."
                + pending_changes(alex)
            )
        if tip == shared:
            raise SystemExit(
                f"The {branch} branch still points at main's tip: no commit on {branch} yet. "
                f"Switch to it with git switch {branch}, then commit the {label} there."
                + pending_changes(alex)
            )
        if git(alex, "merge-base", shared, tip, expect=(0, 1)) != shared:
            raise SystemExit(f"The {branch} branch does not start from main. {RESTART_04}")
        tips[branch] = tip
    base = git(alex, "merge-base", tips["filter"], tips["note"], expect=(0, 1))
    for inner, outer in (("filter", "note"), ("note", "filter")):
        if base == tips[inner]:
            carried = dict((s[0], s) for s in BRANCH_STEPS)[inner]
            raise SystemExit(
                f"{outer} starts from {inner} instead of main, so it also carries the "
                f"{carried[4]}: git diff --name-only main {outer} lists {carried[1]}, and "
                f"git merge-base filter note prints the tip of {inner} rather than main. "
                f"Both branches are preserved here. {RESTART_04} There, create {outer} with "
                f"git switch -c {outer} main."
            )
    if base != shared:
        raise SystemExit(
            "filter and note should both start from main, so git merge-base filter note "
            "should print the tip of main. " + RESTART_04
        )
    for branch, name, _old, new, label in BRANCH_STEPS:
        tip = tips[branch]
        count = git(alex, "rev-list", "--count", f"{shared}..{tip}")
        if count != "1" or git(alex, "show", "-s", "--format=%P", tip) != shared:
            raise SystemExit(
                f"The {branch} branch should hold exactly one commit directly after main, but "
                f"git log --oneline main..{branch} lists {count} commits. Do not amend or "
                "reset here. "
                + RESTART_04
            )
        changed = sorted(
            git(alex, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
                shared, tip).splitlines()
        )
        if changed != [name]:
            raise SystemExit(
                f"The commit on {branch} should change only {name}, but it changes:\n"
                + ("\n".join(changed) or "(nothing)")
                + "\nAn uncommitted edit follows you across git switch, so a commit made after "
                "switching can pick it up. Commit each edit on its own branch. " + RESTART_04
            )
        text = committed(alex, f"{tip}:{name}")
        if text is None or text.lstrip("\ufeff") != new + "\n":
            raise SystemExit(
                f"{name} on {branch} is not the {label} as the lab gives it. The file should "
                f"hold exactly this single line:\n{new}\n{RESTART_04}"
            )
        for entry in git(alex, "ls-tree", tip).splitlines():
            mode, path = entry.split()[0], entry.split("\t", 1)[1]
            if mode != "100644":
                raise SystemExit(
                    f"The {branch} branch records {path} with file mode {mode} instead of "
                    f"100644. {RESTART_04}"
                )
    current = git(alex, "branch", "--show-current")
    if current != "main":
        where = f"on {current}" if current else "on a detached HEAD"
        raise SystemExit(
            f"Both branches are in place, but Alex's clone is {where}. Switch back with "
            "git switch main." + pending_changes(alex)
        )
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if status:
        raise SystemExit(
            "Both branches are in place, but Git still reports uncommitted changes on main:\n"
            + "\n".join(status)
            + "\nThey belong to no branch. Inspect them with git diff. " + RESTART_04
        )
    print("PASS: filter and note both start from main, each with one change. main is clean.")


REMOTE_BASE_SUBJECT = "Start the TaskFlow filters"
MAYA_SUBJECT = "Add closed filter"
SEED_05 = "lab05-tips.txt"
RESTART_05 = "Keep this attempt as evidence and run start 05 again for a fresh attempt."


def start_remotes(parent):
    """S on the shared main; Maya publishes M, Alex commits A locally from the same S."""
    root = attempt_dir(parent, "05")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000005 +0000\n"
        f"data <<END\n{REMOTE_BASE_SUBJECT}\nEND\n"
        f"M 100644 inline {FILE}\ndata <<END\n{BASE}\nEND\n"
        f"M 100644 inline {HELP_FILE}\ndata <<END\n{HELP_OLD}\nEND\n\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    base = git(origin, "rev-parse", "refs/heads/main")
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    maya, alex = root / "Maya", root / "Alex"
    # Maya publishes M with a normal push: the shared main moves from S to M.
    write_lf(maya / FILE, MAYA)
    git(maya, "add", FILE)
    git(maya, "commit", "-q", "-m", MAYA_SUBJECT)
    git(maya, "push", "-q", "origin", "main")
    # Alex commits A on the same S in an independent file and has not fetched since.
    write_lf(alex / HELP_FILE, HELP_NEW)
    git(alex, "add", HELP_FILE)
    git(alex, "commit", "-q", "-m", HELP_SUBJECT)
    m = git(maya, "rev-parse", "HEAD")
    a = git(alex, "rev-parse", "HEAD")
    if (
        git(origin, "rev-parse", "refs/heads/main") != m
        or git(alex, "rev-parse", "refs/remotes/origin/main") != base
        or status_lines(alex)
    ):
        raise SystemExit("Unexpected starting state in Alex's clone.")
    (root / SEED_05).write_text(f"{base}\n{m}\n{a}\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def is_ancestor(folder, older, newer):
    """True when older is newer or one of its ancestors; unknown objects count as False."""
    return bool(older) and git(folder, "merge-base", older, newer, expect=(0, 1, 128)) == older


def check_merge_05(folder, commit, a, m, where, origin, published):
    """commit must merge the fetched shared line (second parent) into Alex's main.

    The second parent must be a tip Maya actually published: M itself or a later
    commit of hers that is on team.git, an ancestor of Maya's pushed tip. A private
    descendant of M (for example one that removes Maya's filter) is refused.
    """
    short = git(folder, "rev-parse", "--short", commit)
    parents = git(folder, "show", "-s", "--format=%P", commit).split()
    if len(parents) != 2:
        raise SystemExit(
            f"{where} ends in {short}, a commit with {len(parents)} parent(s), not a merge. "
            "This lab keeps both histories with git merge origin/main. " + RESTART_05
        )
    first, second = parents
    if not is_ancestor(folder, a, first) or is_ancestor(folder, a, second) or not is_ancestor(
        folder, m, second
    ):
        raise SystemExit(
            f"The merge {short} should have Alex's main as first parent and the fetched "
            "origin/main as second parent. Merge on Alex's main with "
            "git merge --no-edit origin/main. " + RESTART_05
        )
    # Checked inside team.git: an unpublished commit is unknown there and fails too.
    if not is_ancestor(origin, second, published):
        raise SystemExit(
            f"The merge {short} brings in {second[:7]}, which is not a commit Maya "
            "published on the shared main. Merge exactly the fetched origin/main with "
            "git merge --no-edit origin/main, not a commit made on top of it. " + RESTART_05
        )
    changed = sorted(
        git(folder, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
            second, commit).splitlines()
    )
    mode = (git(folder, "ls-tree", commit, "--", HELP_FILE).split() or [""])[0]
    if (
        changed != [HELP_FILE]
        or committed(folder, f"{commit}:{HELP_FILE}") != HELP_NEW + "\n"
        or mode != "100644"
    ):
        raise SystemExit(
            f"The merge {short} should keep Maya's files exactly and add only Alex's help "
            "text, but compared with origin/main it changes:\n"
            + ("\n".join(changed) or "(nothing)") + "\n" + RESTART_05
        )


def verify_remotes(alex):
    root = alex.parent
    seed = root / SEED_05
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-05-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 05.")
    tips = seed.read_text(encoding="utf-8").split()
    if len(tips) != 3:
        raise SystemExit(f"The attempt record {SEED_05} changed. Run start 05 again.")
    base, m, a = tips
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 05 again.")
    check_remote(alex, origin)
    # Every message below may recommend git push origin main, so every push
    # destination (pushurl, extra url, pushInsteadOf) must be this attempt's team.git.
    check_push_remote(alex, origin)
    refs = git(origin, "for-each-ref", "--format=%(refname)").splitlines()
    if refs != ["refs/heads/main"]:
        extra = [r for r in refs if r != "refs/heads/main"] or ["(main is missing)"]
        raise SystemExit(
            "The shared repository should hold only main, but it shows:\n" + "\n".join(extra)
            + "\nPush only main in this lab. " + RESTART_05
        )
    shared = git(origin, "rev-parse", "refs/heads/main")
    if not is_ancestor(origin, m, shared):
        raise SystemExit(
            f'Maya\'s commit "{MAYA_SUBJECT}" is no longer on the shared main: a forced push '
            "replaced it, so A took the place of M. A normal push is rejected instead. Do not "
            "push again. Maya's clone still holds her commit (git -C ../Maya log --oneline -1). "
            + RESTART_05 + " There, let the normal push fail, then fetch and merge."
        )
    maya = root / "Maya"
    leave_maya = (
        "Leave Maya's clone on main as the setup left it, apart from later pushes of her own. "
        "Run start 05 again."
    )
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    maya_head = git(maya, "rev-parse", "HEAD")
    if (
        git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
        or not is_ancestor(maya, m, maya_head)
        or not is_ancestor(origin, maya_head, shared)
    ):
        raise SystemExit(leave_maya)
    published = is_ancestor(origin, a, shared)
    if not published and shared != maya_head:
        raise SystemExit(
            "The shared main moved past Maya's work without Alex's original commit: it was "
            "rebased or re-created, which rewrites the history this lab keeps. This lab "
            "expects git merge origin/main. " + RESTART_05
        )
    if git(alex, "branch", "--show-current") != "main":
        raise SystemExit("Stay on main in Alex's clone. This lab merges into main and pushes main.")
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit(
            "A merge is still in progress. Check git status, then finish it with "
            "git commit --no-edit, or cancel it with git merge --abort."
        )
    if status:
        raise SystemExit(
            "Alex's working tree has uncommitted changes:\n" + "\n".join(status)
            + "\nMerge and push only from a clean main. Inspect them with git diff. " + RESTART_05
        )
    head = git(alex, "rev-parse", "HEAD")
    seen = git(alex, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main", expect=(0, 1))
    if not published:
        if not is_ancestor(alex, a, head):
            raise SystemExit(
                f'Alex\'s commit "{HELP_SUBJECT}" is no longer on Alex\'s main. Do not reset, '
                "rebase or discard it here. " + RESTART_05
            )
        if seen != shared:
            if seen == base:
                raise SystemExit(
                    "The shared main has moved to Maya's commit, but Alex's origin/main still "
                    "records the starting commit. A normal git push origin main is rejected "
                    "here, which protects Maya's work. Run git fetch origin, then compare main "
                    "with origin/main."
                )
            raise SystemExit(
                "Another update landed on the shared main after your last fetch, so "
                "origin/main is out of date and a push is rejected again. Run git fetch origin "
                "again, then merge origin/main into main before you push."
            )
        if not is_ancestor(alex, seen, head):
            raise SystemExit(
                "Fetched: origin/main has commits that main lacks. On this clean main run "
                "git merge --no-edit origin/main, then check both files."
            )
        check_merge_05(alex, head, a, m, "Alex's main", origin, maya_head)
        raise SystemExit(
            "Merged locally: main holds both changes. Check both files, then push with "
            "git push origin main. The shared main moves only when the push succeeds."
        )
    check_merge_05(origin, shared, a, m, "The shared main", origin, maya_head)
    if head != shared:
        if is_ancestor(alex, shared, head):
            raise SystemExit(
                "Alex's main has commits that are not on the shared main "
                "(git log --oneline origin/main..main). This lab ends right after the push. "
                + RESTART_05
            )
        raise SystemExit(
            "Alex's main and the shared main differ after the push. Compare git rev-parse HEAD "
            "with git ls-remote origin main. " + RESTART_05
        )
    if seen != shared:
        raise SystemExit(
            "Alex's origin/main does not match the shared main. Run git fetch origin and "
            "compare it with git ls-remote origin main."
        )
    print("PASS: The shared main merges Alex's and Maya's commits. Nothing was overwritten.")


INTEGRATE_BASE_SUBJECT = "Start the TaskFlow help"
SEED_06 = "lab06-tips.txt"
PRIVATE_06 = "help"
MERGE_COPY = "try-merge"
REBASE_COPY = "try-rebase"
# rebase.updateRefs=true would also move help (it points at the same A) onto A'.
REBASE_CMD_06 = "git -c rebase.updateRefs=false rebase origin/main"
RESTART_06 = "Keep this attempt as evidence and run start 06 again for a fresh attempt."
PASS_06 = (
    "PASS: try-merge keeps A as a parent of R; try-rebase replays it as A' on M. "
    "Same files, different parents."
)


def start_integration(parent):
    """S on the shared main; Maya publishes M; Alex commits private A on help from S."""
    root = attempt_dir(parent, "06")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000006 +0000\n"
        f"data <<END\n{INTEGRATE_BASE_SUBJECT}\nEND\n"
        f"M 100644 inline {FILE}\ndata <<END\n{BASE}\nEND\n"
        f"M 100644 inline {HELP_FILE}\ndata <<END\n{HELP_OLD}\nEND\n\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    base = git(origin, "rev-parse", "refs/heads/main")
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    maya, alex = root / "Maya", root / "Alex"
    # Maya advances the shared main from S to M in filters.mjs only.
    write_lf(maya / FILE, MAYA)
    git(maya, "add", FILE)
    git(maya, "commit", "-q", "-m", MAYA_SUBJECT)
    git(maya, "push", "-q", "origin", "main")
    # Alex's private change A starts from S on help and touches help.mjs only.
    git(alex, "switch", "-q", "-c", PRIVATE_06)
    write_lf(alex / HELP_FILE, HELP_NEW)
    git(alex, "add", HELP_FILE)
    git(alex, "commit", "-q", "-m", HELP_SUBJECT)
    m = git(maya, "rev-parse", "HEAD")
    a = git(alex, "rev-parse", "HEAD")
    if (
        git(origin, "rev-parse", "refs/heads/main") != m
        or git(alex, "rev-parse", "refs/remotes/origin/main") != base
        or git(alex, "rev-parse", "refs/heads/main") != base
        or status_lines(alex)
    ):
        raise SystemExit("Unexpected starting state in Alex's clone.")
    (root / SEED_06).write_text(f"{base}\n{m}\n{a}\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def integration_in_progress(alex):
    """Name the matching abort command when a merge or rebase has stopped halfway."""
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit(
            "A merge is still in progress. Finish it with git commit --no-edit, or cancel it "
            "with git merge --abort, which returns the branch and files to where they were."
        )
    for name in ("rebase-merge", "rebase-apply"):
        path = Path(git(alex, "rev-parse", "--git-path", name))
        if not path.is_absolute():
            path = alex / path
        if path.exists():
            raise SystemExit(
                "A rebase is still in progress. Cancel it with git rebase --abort, which puts "
                "the branch back on its original commit, or finish it with git rebase --continue."
            )


def check_copy_tree(alex, tip, m, label):
    """Compared with M, the result may change only help.mjs, to Alex's text, mode 100644."""
    changed = sorted(
        git(alex, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
            m, tip).splitlines()
    )
    mode = (git(alex, "ls-tree", tip, "--", HELP_FILE).split() or [""])[0]
    if (
        changed != [HELP_FILE]
        or committed(alex, f"{tip}:{HELP_FILE}") != HELP_NEW + "\n"
        or mode != "100644"
    ):
        raise SystemExit(
            f"{label} should keep Maya's files exactly and add only Alex's help text, but "
            "compared with origin/main it changes:\n"
            + ("\n".join(changed) or "(nothing)") + "\n" + RESTART_06
        )


def verify_integration(alex):
    root = alex.parent
    seed = root / SEED_06
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-06-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 06.")
    tips = seed.read_text(encoding="utf-8").split()
    if len(tips) != 3:
        raise SystemExit(f"The attempt record {SEED_06} changed. Run start 06 again.")
    base, m, a = tips
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 06 again.")
    refs = git(origin, "for-each-ref", "--format=%(refname)").splitlines()
    shared = git(origin, "rev-parse", "--verify", "--quiet", "refs/heads/main", expect=(0, 1))
    if refs != ["refs/heads/main"] or shared != m:
        if shared and not is_ancestor(origin, m, shared):
            raise SystemExit(
                "Maya's commit M is no longer on the shared main: shared work was rewritten. "
                "Never force or rebase a published branch. Maya's clone still holds M "
                "(git -C ../Maya log --oneline -1). " + RESTART_06
            )
        raise SystemExit(
            "The shared repository changed. Do not push in this lab: both results stay in "
            "Alex's clone for inspection. " + RESTART_06
        )
    maya = root / "Maya"
    if (
        not (maya / ".git").is_dir()
        or git(maya, "rev-parse", "HEAD") != m
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
    ):
        raise SystemExit("Leave Maya's clone unchanged. Run start 06 again.")
    integration_in_progress(alex)
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if status:
        raise SystemExit(
            "Alex's working tree has uncommitted changes:\n" + "\n".join(status)
            + "\nInspect them with git diff. Integrate only from a clean tree. " + RESTART_06
        )
    help_tip = branch_tip(alex, PRIVATE_06)
    if help_tip != a:
        if not help_tip:
            raise SystemExit(
                "The help branch is gone. It holds Alex's original private commit A, which "
                "both copies are compared with. " + RESTART_06
            )
        parents = git(alex, "show", "-s", "--format=%P", help_tip).split()
        if len(parents) == 2:
            how = "help itself received a merge"
        elif not is_ancestor(alex, a, help_tip):
            how = (
                "help itself was rebased or reset, so the original A is no longer on it "
                "(with rebase.updateRefs=true a plain rebase of try-rebase moves help too; "
                f"always rebase with {REBASE_CMD_06})"
            )
        else:
            how = "help has new commits after A"
        raise SystemExit(
            f"{how}. Keep help at A and integrate only the copies try-merge and try-rebase. "
            + RESTART_06
        )
    if branch_tip(alex, "main") != base:
        raise SystemExit(
            "Alex's main moved. This lab integrates only copies of help and leaves main at S. "
            + RESTART_06
        )
    seen = git(alex, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main", expect=(0, 1))
    if seen != m:
        if seen == base:
            raise SystemExit(
                "Alex's origin/main still records S, so Maya's M is not in this clone yet. "
                "Run git fetch origin, then compare help with origin/main."
            )
        raise SystemExit(
            "Alex's origin/main does not record Maya's M. Run git fetch origin. " + RESTART_06
        )
    # Result 1: a merge commit R with parents A and M.
    r = branch_tip(alex, MERGE_COPY)
    if not r:
        raise SystemExit(
            "Alex's clone has no try-merge branch yet. Copy help with "
            "git switch -c try-merge help, then run git merge --no-edit origin/main there."
        )
    if r == a:
        raise SystemExit(
            "try-merge still points at A, the same commit as help. On try-merge run "
            "git merge --no-edit origin/main."
        )
    short = git(alex, "rev-parse", "--short", r)
    parents = git(alex, "show", "-s", "--format=%P", r).split()
    if len(parents) != 2:
        raise SystemExit(
            f"try-merge ends in {short}, a commit with {len(parents)} parent(s), not a merge "
            "commit R. A merge records both A and M as parents; a rebase does not. "
            + RESTART_06
        )
    if parents != [a, m]:
        if sorted(parents) == sorted([a, m]):
            raise SystemExit(
                f"The merge {short} has M as first parent and A as second. Merge on try-merge "
                "so A comes first: git merge --no-edit origin/main. " + RESTART_06
            )
        raise SystemExit(
            f"The merge {short} should join A and M directly: its parents should be help's "
            "tip A and origin/main M. " + RESTART_06
        )
    check_copy_tree(alex, r, m, f"The merge {short} on try-merge")
    # Result 2: a replayed commit A' whose only parent is M.
    replayed = branch_tip(alex, REBASE_COPY)
    if not replayed:
        raise SystemExit(
            "Alex's clone has no try-rebase branch yet. Copy help with "
            f"git switch -c try-rebase help, then run {REBASE_CMD_06} there."
        )
    if replayed == a:
        raise SystemExit(
            "try-rebase still points at A, the same commit as help. On try-rebase run "
            f"{REBASE_CMD_06}."
        )
    short = git(alex, "rev-parse", "--short", replayed)
    parents = git(alex, "show", "-s", "--format=%P", replayed).split()
    if len(parents) != 1:
        raise SystemExit(
            f"try-rebase ends in {short}, a merge commit. Replay A on M with "
            f"{REBASE_CMD_06} instead. " + RESTART_06
        )
    if is_ancestor(alex, a, replayed):
        raise SystemExit(
            "try-rebase still contains the original A. A rebase replays A as a new commit A' "
            "whose parent is M. " + RESTART_06
        )
    if parents != [m]:
        raise SystemExit(
            f"try-rebase should hold exactly one replayed commit directly on M, but its tip "
            f"{short} has another parent. Rebase only with {REBASE_CMD_06}. " + RESTART_06
        )
    if git(alex, "show", "-s", "--format=%s", replayed) != HELP_SUBJECT:
        raise SystemExit(
            f'A\' should keep A\'s message "{HELP_SUBJECT}". Replay it with '
            f"{REBASE_CMD_06}. " + RESTART_06
        )
    check_copy_tree(alex, replayed, m, f"The replayed commit {short} on try-rebase")
    if git(alex, "rev-parse", f"{r}^{{tree}}") != git(alex, "rev-parse", f"{replayed}^{{tree}}"):
        raise SystemExit("try-merge and try-rebase hold different files. " + RESTART_06)
    print(PASS_06)


# Lab 08: review Maya's proposal locally against the merge base, then recheck a revision.
REVIEW_BRANCH = "open-filter"
REVIEW_NOTE = "review.md"
SEED_08 = "lab08-tips.txt"
FIXTURE_FILE = "fixture.mjs"
CHECK_FILE = "check.mjs"
OPEN_BASE = 'export const openTasks = (tasks) => tasks.filter((task) => task.status === "open");'
OPEN_PROPOSED = (
    'export const openTasks = (tasks) => tasks.filter((task) => task.status !== "done");'
)
OPEN_REVISED = (
    'export const openTasks = (tasks) => tasks.filter((task) => ["new", "open"].includes(task.status));'
)
OPEN_TASK = "Write release notes"
CLOSED_TASK = "Fix login typo"
FIXTURE = "\n".join([
    "export const tasks = [",
    f'  {{ id: 1, title: "{OPEN_TASK}", status: "open" }},',
    f'  {{ id: 2, title: "{CLOSED_TASK}", status: "closed" }},',
    "];",
])
CHECK = "\n".join([
    'import { tasks } from "./fixture.mjs";',
    'import { openTasks } from "./filters.mjs";',
    "const shown = openTasks(tasks);",
    "for (const task of tasks) {",
    '  const view = shown.includes(task) ? "Visible" : "Hidden";',
    "  console.log(`${task.title} (${task.status}): ${view}`);",
    "}",
])
REVIEW_BASE_SUBJECT = "Start the TaskFlow open view"
PROPOSAL_SUBJECT = "Show new tasks under Open"
REVISION_SUBJECT = "Keep closed tasks out of Open"
MAYA_PUSH_08 = "git -C ../Maya push origin open-filter"
RESTART_08 = "Keep this attempt as evidence and run start 08 again for a fresh attempt."
PASS_08 = (
    "PASS: The review names the closed-task regression; the revised tip keeps the open task "
    "and hides the closed one."
)
REVIEW_LABELS = ("blocking", "observation", "impact", "request")
PREFERENCE_LABELS = ("nit", "non-blocking", "suggestion", "optional", "preference")
CLOSED_WORDS = ("closed", "completed", CLOSED_TASK.lower(), "task 2", "id 2", "#2")
OPEN_WORDS = ("open task", OPEN_TASK.lower(), "task 1", "id 1", "#1")


def start_review(parent):
    """B on main; Sam adds T on main; Maya publishes proposal P on open-filter from B
    and keeps a revision P2 unpushed in her clone for the simulated reply."""
    root = attempt_dir(parent, "08")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))

    def blob(name, text):
        return f"M 100644 inline {name}\ndata <<END\n{text}\nEND\n"

    stream = (
        "commit refs/heads/main\nmark :1\n"
        "committer Maya <maya@example.org> 1700000008 +0000\n"
        f"data <<END\n{REVIEW_BASE_SUBJECT}\nEND\n"
        + blob(CHECK_FILE, CHECK) + blob(FILE, OPEN_BASE) + blob(FIXTURE_FILE, FIXTURE)
        + blob(HELP_FILE, HELP_OLD) + "\n"
        "commit refs/heads/main\nmark :2\n"
        "committer Sam <sam@example.org> 1700000108 +0000\n"
        f"data <<END\n{HELP_SUBJECT}\nEND\nfrom :1\n"
        + blob(HELP_FILE, HELP_NEW) + "\n"
        f"commit refs/heads/{REVIEW_BRANCH}\nmark :3\n"
        "committer Maya <maya@example.org> 1700000208 +0000\n"
        f"data <<END\n{PROPOSAL_SUBJECT}\nEND\nfrom :1\n"
        + blob(FILE, OPEN_PROPOSED) + "\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    maya, alex = root / "Maya", root / "Alex"
    # Maya's prepared answer to the review: one commit on open-filter, not yet pushed.
    revision = (
        f"commit refs/heads/{REVIEW_BRANCH}\n"
        "committer Maya <maya@example.org> 1700000308 +0000\n"
        f"data <<END\n{REVISION_SUBJECT}\nEND\n"
        f"from refs/remotes/origin/{REVIEW_BRANCH}^0\n"
        + blob(FILE, OPEN_REVISED) + "\n"
    )
    git(maya, "fast-import", "--quiet", data=revision)
    git(maya, "switch", "-q", REVIEW_BRANCH)
    base = git(origin, "rev-parse", "refs/heads/main~1")
    t = git(origin, "rev-parse", "refs/heads/main")
    p1 = git(origin, "rev-parse", f"refs/heads/{REVIEW_BRANCH}")
    p2 = git(maya, "rev-parse", "HEAD")
    if (
        git(alex, "branch", "--show-current") != "main"
        or git(alex, "rev-parse", f"refs/remotes/origin/{REVIEW_BRANCH}") != p1
        or git(alex, "merge-base", "origin/main", f"origin/{REVIEW_BRANCH}") != base
        or git(maya, "show", "-s", "--format=%P", p2) != p1
        or status_lines(alex)
        or status_lines(maya)
    ):
        raise SystemExit("Unexpected starting state in the TaskFlow clones.")
    (root / SEED_08).write_text(f"{base}\n{t}\n{p1}\n{p2}\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def read_note(path):
    """Review text as LF; accepts UTF-8 (with or without BOM) and UTF-16 with BOM,
    which PowerShell redirection writes."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        text = data.decode("utf-16", errors="replace")
    else:
        text = data.decode("utf-8", errors="replace")
    return lf(text).lstrip("\ufeff")


def review_fields(text):
    """First value of each `Label: value` line; list bullets, quotes and bold are ignored."""
    fields = {}
    for raw in text.splitlines():
        line = raw.replace("**", "").strip().lstrip("-*>#").strip()
        label, sep, value = line.partition(":")
        label = label.strip().lower()
        if sep and label and label not in fields:
            fields[label] = value.strip()
    return fields


def check_review_note(path):
    """The comment needs location, observation, impact and a testable request, labeled Blocking."""
    template = (
        "Use four lines: Blocking: (location), Observation:, Impact: and Request:."
    )
    if not path.is_file():
        raise SystemExit(
            "No review comment yet. Write it in review.md next to the Alex folder "
            f"(../review.md from Alex's clone). {template}"
        )
    text = read_note(path)
    if "help.mjs" in text.lower():
        raise SystemExit(
            "The review mentions help.mjs, but that change is Sam's separate work on main, not "
            "part of Maya's proposal. git diff origin/main origin/open-filter compares with the "
            "moving main; compare with the merge base instead: "
            "git diff origin/main...origin/open-filter. Remove the help.mjs remark from review.md."
        )
    fields = review_fields(text)
    if "blocking" not in fields:
        if any(label in fields for label in PREFERENCE_LABELS):
            raise SystemExit(
                "The review labels the closed-task regression as a preference. A reproducible "
                "wrong result in the Open view blocks the change: label it Blocking: and keep "
                "Nit: or Suggestion: for style choices."
            )
        raise SystemExit(f"review.md has no Blocking: line. {template}")
    missing = [label.capitalize() + ":" for label in REVIEW_LABELS if not fields.get(label)]
    if missing:
        raise SystemExit(
            "review.md needs a non-empty line for each part of the comment. Missing: "
            + ", ".join(missing) + f". {template}"
        )
    if "filters.mjs" not in fields["blocking"].lower():
        raise SystemExit(
            "The Blocking: line should name the location, for example filters.mjs line 1 "
            "(openTasks), so Maya knows where to look."
        )
    if not any(word in fields["observation"].lower() for word in CLOSED_WORDS):
        raise SystemExit(
            "The Observation: line should say what you saw with the fixture: the closed task 2 "
            f'"{CLOSED_TASK}" appears under Open.'
        )
    request = fields["request"].lower()
    if not any(word in request for word in CLOSED_WORDS):
        raise SystemExit(
            "The Request: line should be testable: name the closed task that must be hidden "
            f'(task 2, "{CLOSED_TASK}").'
        )
    if not any(word in request for word in OPEN_WORDS):
        raise SystemExit(
            "The Request: line should also keep the open task visible (task 1, "
            f'"{OPEN_TASK}"), so a fix cannot simply hide every task.'
        )


def verify_review(alex):
    root = alex.parent
    seed = root / SEED_08
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-08-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 08.")
    tips = seed.read_text(encoding="utf-8").split()
    if len(tips) != 4:
        raise SystemExit(f"The attempt record {SEED_08} changed. Run start 08 again.")
    base, t, p1, p2 = tips
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 08 again.")
    expected_refs = ["refs/heads/main", f"refs/heads/{REVIEW_BRANCH}"]
    refs = sorted(git(origin, "for-each-ref", "--format=%(refname)").splitlines())
    if refs != expected_refs:
        extra = [r for r in refs if r not in expected_refs] or ["(a branch is missing)"]
        raise SystemExit(
            "The shared repository should hold only main and open-filter, but it shows:\n"
            + "\n".join(extra) + "\nA local review pushes nothing. " + RESTART_08
        )
    if git(origin, "rev-parse", "refs/heads/main") != t:
        raise SystemExit(
            "The shared main changed. A local review merges and pushes nothing; approval and "
            "merge happen in the team's hosted workflow, which this lab does not simulate. "
            + RESTART_08
        )
    shared_review = git(origin, "rev-parse", f"refs/heads/{REVIEW_BRANCH}")
    if shared_review not in (p1, p2):
        raise SystemExit(
            "open-filter on team.git is neither Maya's proposal nor her revision. Only Maya's "
            f"own push publishes the revision: {MAYA_PUSH_08}. Never force a review branch. "
            + RESTART_08
        )
    maya = root / "Maya"
    if (
        not (maya / ".git").is_dir()
        or git(maya, "branch", "--show-current") != REVIEW_BRANCH
        or git(maya, "rev-parse", "HEAD") != p2
        or status_lines(maya)
    ):
        raise SystemExit(
            "Leave Maya's clone as the setup left it; the only Maya step is "
            f"{MAYA_PUSH_08}. Run start 08 again."
        )
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit(
            "A merge is still in progress in Alex's clone. A review merges nothing: cancel it "
            "with git merge --abort."
        )
    current = git(alex, "branch", "--show-current")
    if current != "main":
        where = f"on {current}" if current else "on a detached HEAD"
        raise SystemExit(
            f"Alex's clone is {where}. Inspecting a proposal there is fine; switch back with "
            "git switch main before you verify."
        )
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if f"?? {REVIEW_NOTE}" in untracked:
        raise SystemExit(
            "review.md is inside Alex's clone, where Git lists it as untracked. The comment is "
            "not part of the code: move it next to the Alex folder, to ../review.md."
        )
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if status:
        raise SystemExit(
            "Alex's working tree has uncommitted changes:\n" + "\n".join(status)
            + "\nA review reads the proposal; it does not edit it. Inspect them with git diff. "
            + RESTART_08
        )
    main_tip = branch_tip(alex, "main")
    if main_tip != t:
        if is_ancestor(alex, p1, main_tip):
            raise SystemExit(
                "Alex's main contains Maya's proposal. A local review merges nothing and records "
                "no approval; that is a separate step in the team's hosted workflow. "
                + RESTART_08
            )
        raise SystemExit("Alex's main moved. A review adds no commits to main. " + RESTART_08)
    seen_main = git(alex, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main",
                    expect=(0, 1))
    if seen_main != t:
        raise SystemExit("Alex's origin/main does not record the shared main. Run git fetch origin.")
    check_review_note(root / REVIEW_NOTE)
    if shared_review == p1:
        raise SystemExit(
            "Review written. In this simulated conversation Maya answers with a revision she "
            f"already prepared. From Alex's folder run {MAYA_PUSH_08}, then git fetch origin."
        )
    seen_review = git(alex, "rev-parse", "--verify", "--quiet",
                      f"refs/remotes/origin/{REVIEW_BRANCH}", expect=(0, 1))
    if seen_review != p2:
        raise SystemExit(
            "Maya published a revision. Run git fetch origin, then repeat both checks on "
            "origin/open-filter."
        )
    print(PASS_08)


# Lab 09: integrate one reviewed, flagged change from a short-lived branch by fast-forward,
# then check the default and both explicit flag states on the same revision.
FLAG_BRANCH = "board-view"
FLAG_NAME = "TASKFLOW_BOARD_VIEW"
FLAGS_FILE = "flags.mjs"
VIEW_FILE = "view.mjs"
SEED_09 = "lab09-tips.txt"
CHECKS_09 = "flag-checks.txt"
TRUNK_BASE_SUBJECT = "Start the TaskFlow view"
FLAG_SUBJECT = "Add board view behind a flag"
FLAG_BODY = f"Off unless {FLAG_NAME}=on.\n\nReviewed-by: Maya <maya@example.org>"
VIEW_BASE = 'export const pickView = () => "Current";'
VIEW_FLAGGED = "\n".join([
    'import { boardView } from "./flags.mjs";',
    'export const pickView = () => (boardView ? "New" : "Current");',
])
FLAGS = "\n".join([
    "// Flag owner: Alex. Remove this flag once the board view is the default.",
    f'export const boardView = process.env.{FLAG_NAME} === "on";',
])
VIEW_CHECK = "\n".join([
    'import { pickView } from "./view.mjs";',
    "console.log(`View: ${pickView()}`);",
])
FLAG_RUNS = ("unset", "off", "on")
RESTART_09 = "Keep this attempt as evidence and run start 09 again for a fresh attempt."
FF_09 = "git merge --ff-only board-view"
MAYA_FETCH_09 = "git -C ../Maya fetch origin"
MAYA_FF_09 = "git -C ../Maya merge --ff-only origin/main"
PASS_09 = (
    "PASS: Alex, Maya and team.git share F. Unset and off show the current view; "
    "only on shows the new one."
)
# Local-only variant: nothing is pushed; Maya fast-forwards straight from Alex's clone.
LOCAL_FLAG_09 = "--local"
MAYA_LOCAL_FETCH_09 = "git -C ../Maya fetch ../Alex main"
MAYA_LOCAL_FF_09 = "git -C ../Maya merge --ff-only FETCH_HEAD"
PASS_09_LOCAL = (
    "PASS (local only): Alex and Maya share F; team.git still holds S. Unset and off show "
    "the current view; only on shows the new one."
)


def fast_import_blob(name, text):
    return f"M 100644 inline {name}\ndata <<END\n{text}\nEND\n"


def start_trunk(parent):
    """S on the shared main; Alex holds one reviewed commit F on the short-lived board-view."""
    root = attempt_dir(parent, "09")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000009 +0000\n"
        f"data <<END\n{TRUNK_BASE_SUBJECT}\nEND\n"
        + fast_import_blob(CHECK_FILE, VIEW_CHECK)
        + fast_import_blob(FILE, BASE)
        + fast_import_blob(VIEW_FILE, VIEW_BASE)
        + "\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex, maya = root / "Alex", root / "Maya"
    # Alex's reviewed change F: one commit from S, flag off unless explicitly set to on.
    feature = (
        f"commit refs/heads/{FLAG_BRANCH}\n"
        "committer Alex <alex@example.org> 1700000109 +0000\n"
        f"data <<END\n{FLAG_SUBJECT}\n\n{FLAG_BODY}\nEND\n"
        "from refs/remotes/origin/main^0\n"
        + fast_import_blob(FLAGS_FILE, FLAGS)
        + fast_import_blob(VIEW_FILE, VIEW_FLAGGED)
        + "\n"
    )
    git(alex, "fast-import", "--quiet", data=feature)
    git(alex, "switch", "-q", FLAG_BRANCH)
    s = git(origin, "rev-parse", "refs/heads/main")
    f = git(alex, "rev-parse", "HEAD")
    if (
        git(alex, "rev-parse", "refs/heads/main") != s
        or git(alex, "show", "-s", "--format=%P", f) != s
        or git(maya, "rev-parse", "HEAD") != s
        or status_lines(alex)
        or status_lines(maya)
    ):
        raise SystemExit("Unexpected starting state in the TaskFlow clones.")
    (root / SEED_09).write_text(f"{s}\n{f}\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def run_view(value):
    """Current or New from a recorded run, or None when neither (or both) is named."""
    words = set(re.findall(r"[a-z]+", value.lower()))
    found = [view for view in ("current", "new") if view in words]
    return found[0] if len(found) == 1 else None


def check_flag_record(path, s, f):
    """The record names revision F and the view seen with the flag unset, off and on."""
    template = (
        "Use four lines: Revision: (the ID from git rev-parse main), then Unset:, Off: and "
        "On:, each with the view that run showed, Current or New."
    )
    if not path.is_file():
        raise SystemExit(
            f"No check record yet. Write {CHECKS_09} next to the Alex folder "
            f"(../{CHECKS_09} from Alex's clone). {template}"
        )
    fields = review_fields(read_note(path))
    labels = ("revision",) + FLAG_RUNS
    missing = [label.capitalize() + ":" for label in labels if not fields.get(label)]
    if missing:
        raise SystemExit(
            f"{CHECKS_09} needs a non-empty line for each part. Missing: "
            + ", ".join(missing) + f". {template}"
        )
    found = re.search(r"\b[0-9a-f]{7,40}\b", fields["revision"].lower())
    revision = found.group(0) if found else ""
    if not revision:
        raise SystemExit(
            "The Revision: line should hold the commit ID that git rev-parse main prints "
            "(at least 7 hexadecimal characters)."
        )
    if s.startswith(revision):
        raise SystemExit(
            "The Revision: line records S, the commit before integration. Checks on S cannot "
            "show the flag at all. Run all three checks again on main after the fast-forward "
            "and record git rev-parse main."
        )
    if not f.startswith(revision):
        raise SystemExit(
            "The Revision: line does not match the integrated main. Record the ID that "
            "git rev-parse main prints in both clones."
        )
    views = {run: run_view(fields[run]) for run in FLAG_RUNS}
    unclear = [run.capitalize() + ":" for run in FLAG_RUNS if views[run] is None]
    if unclear:
        raise SystemExit(
            "Record each run as exactly one of Current or New. Unclear: " + ", ".join(unclear)
        )
    if views["unset"] == "new":
        raise SystemExit(
            "Unset: New means a stale setting was still in effect: an earlier "
            f"{FLAG_NAME}=on stayed in the terminal session, so the run without a typed "
            "setting still saw it. With the variable truly unset, F shows the current view. "
            f"Clear it (Bash: unset {FLAG_NAME}; PowerShell: Remove-Item Env:{FLAG_NAME}) "
            "and run the default check again."
        )
    if views["off"] == "new":
        raise SystemExit(
            f"Off: New is not what F does: {FLAG_NAME}=off keeps the current view, because "
            "only the exact lowercase value on turns the board view on. Check the value you "
            "set and run the off check again."
        )
    if views["on"] == "current":
        raise SystemExit(
            f"On: Current means the setting did not reach the run. Set {FLAG_NAME} to exactly "
            "lowercase on in the same command (Bash) or session (PowerShell), then run the "
            "on check again."
        )


def verify_trunk(alex, local=False):
    """Full check: team.git and both clones at F. local=True: both clones at F, team.git at S."""
    root = alex.parent
    seed = root / SEED_09
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-09-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 09.")
    tips = seed.read_text(encoding="utf-8").split()
    if len(tips) != 2:
        raise SystemExit(f"The attempt record {SEED_09} changed. Run start 09 again.")
    s, f = tips
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 09 again.")
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit(
            "A merge is still in progress in Alex's clone. This lab needs no merge commit: "
            f"cancel it with git merge --abort, then fast-forward with {FF_09}."
        )
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if f"?? {CHECKS_09}" in untracked:
        raise SystemExit(
            f"{CHECKS_09} is inside Alex's clone, where Git lists it as untracked. The record "
            f"is not part of the code: move it next to the Alex folder, to ../{CHECKS_09}."
        )
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    if status:
        raise SystemExit(
            "Alex's working tree has uncommitted changes:\n" + "\n".join(status)
            + f"\nThe reviewed change is already committed. To try a flag state, change the "
            f"setting {FLAG_NAME}, not the code. Inspect the edit with git diff; "
            "git restore FILE discards it."
        )
    main = branch_tip(alex, "main")
    feature = branch_tip(alex, FLAG_BRANCH)
    if feature and feature != f:
        raise SystemExit(
            "board-view no longer points at the reviewed commit F. Integrate exactly the "
            "change that was reviewed; a new commit would need a new review. " + RESTART_09
        )
    if main == s:
        if not feature:
            raise SystemExit(
                "board-view was deleted before its commit reached main. git branch -d refuses "
                "that; only a forced delete removes an unmerged branch. " + RESTART_09
            )
        raise SystemExit(
            "Alex's main still points at S, so F is not integrated yet. Run git switch main, "
            f"then {FF_09}, and compare git rev-parse main board-view."
        )
    if main != f:
        if not main:
            raise SystemExit("Alex's main branch is gone. " + RESTART_09)
        parents = git(alex, "show", "-s", "--format=%P", main).split()
        short = git(alex, "rev-parse", "--short", main)
        if len(parents) == 2 and f in parents:
            raise SystemExit(
                f"Alex's main ends in a merge commit {short}, so main and board-view point at "
                f"different commits. Here main had no new commits, so {FF_09} simply moves "
                "main to F. " + RESTART_09
            )
        if is_ancestor(alex, f, main):
            raise SystemExit(
                "Alex's main has commits after the reviewed F (git log --oneline "
                "board-view..main). Integration adds no new commits, and it must not change "
                "the flag's default. " + RESTART_09
            )
        raise SystemExit("Alex's main no longer contains the reviewed F. " + RESTART_09)
    current = git(alex, "branch", "--show-current")
    if current != "main":
        where = f"on {current}" if current else "on a detached HEAD"
        raise SystemExit(
            f"Alex's main holds F, but the clone is {where}. Switch back with git switch main."
        )
    refs = git(origin, "for-each-ref", "--format=%(refname)").splitlines()
    if refs != ["refs/heads/main"]:
        extra = [r for r in refs if r != "refs/heads/main"] or ["(main is missing)"]
        raise SystemExit(
            "The shared repository should hold only main, but it shows:\n" + "\n".join(extra)
            + "\nPush only main; board-view stays a local, short-lived branch. " + RESTART_09
        )
    shared = git(origin, "rev-parse", "refs/heads/main")
    if local:
        verify_trunk_local(root, shared, s, f)
        return
    if shared == s:
        # The next step is a push, so every push destination must be this team.git.
        check_push_remote(alex, origin, "09")
        raise SystemExit(
            "Alex's main holds F, but the shared main is still at S. Publish the "
            "fast-forward with git push origin main."
        )
    if shared != f:
        raise SystemExit(
            "The shared main is neither S nor the reviewed F. Push only Alex's fast-forwarded "
            "main and never force. " + RESTART_09
        )
    maya = root / "Maya"
    leave_maya = (
        "Keep Maya's clone on a clean main: she only fetches and fast-forwards. " + RESTART_09
    )
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    if git(maya, "branch", "--show-current") != "main" or status_lines(maya):
        raise SystemExit(leave_maya)
    maya_head = git(maya, "rev-parse", "HEAD")
    if maya_head == s:
        seen = git(maya, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main",
                   expect=(0, 1))
        if seen == f:
            raise SystemExit(
                f"Maya fetched F, but her main still points at S. From Alex's folder run "
                f"{MAYA_FF_09}."
            )
        raise SystemExit(
            f"Maya's clone has not fetched F yet. From Alex's folder run {MAYA_FETCH_09}, "
            f"then {MAYA_FF_09}."
        )
    if maya_head != f:
        raise SystemExit(leave_maya)
    check_flag_record(root / CHECKS_09, s, f)
    print(PASS_09)


def verify_trunk_local(root, shared, s, f):
    """Local-only mode: nothing is published. team.git keeps S; Maya takes F from Alex's clone."""
    if shared == f:
        raise SystemExit(
            "team.git main already holds F, so this attempt published the change. The local-only "
            "check expects team.git to stay at S. Use the full check, without --local: "
            'python lab.py verify 09 "ALEX_PATH"'
        )
    if shared != s:
        raise SystemExit(
            "The shared main is neither S nor the reviewed F. The local-only path pushes "
            "nothing. " + RESTART_09
        )
    maya = root / "Maya"
    leave_maya = (
        "Keep Maya's clone on a clean main: she only fetches and fast-forwards. " + RESTART_09
    )
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    if git(maya, "branch", "--show-current") != "main" or status_lines(maya):
        raise SystemExit(leave_maya)
    maya_head = git(maya, "rev-parse", "HEAD")
    if maya_head == s:
        fetched = git(maya, "rev-parse", "--verify", "--quiet", "FETCH_HEAD^{commit}",
                      expect=(0, 1))
        if fetched == f:
            raise SystemExit(
                f"Maya fetched F from Alex, but her main still points at S. From Alex's folder "
                f"run {MAYA_LOCAL_FF_09}."
            )
        raise SystemExit(
            f"Maya's clone has not fetched F from Alex yet. From Alex's folder run "
            f"{MAYA_LOCAL_FETCH_09}, then {MAYA_LOCAL_FF_09}."
        )
    if maya_head != f:
        raise SystemExit(leave_maya)
    check_flag_record(root / CHECKS_09, s, f)
    print(PASS_09_LOCAL)


SEED_10 = "lab10-start.txt"
LOG_10 = "lab10-checks.log"
HOOK_10 = "pre-commit"
HOOKS_PATH_10 = ".git/hooks"
PROTECT_BASE_SUBJECT = "Offer the three TaskFlow filters"
FILTERS_FIXED = 'export const filters = ["all", "open", "closed", "overdue"];'
# The defect: one missing comma. It is easy to miss by eye and breaks the module.
FILTERS_BROKEN = 'export const filters = ["all", "open", "closed" "overdue"];'
RESTART_10 = "Keep this attempt as evidence and run start 10 again for a fresh attempt."
PASS_10 = (
    "PASS: The local check rejected the staged defect, then passed the staged fix in commit C."
)
# The whole check, readable with cat or Get-Content. It lives in Alex's .git/hooks only,
# so a normal clone (Maya's) never receives it. It reads the index, never the working file.
HOOK_TEXT_10 = r"""#!/bin/sh
# TaskFlow Lab 10: repository-local pre-commit check (Alex's clone only).
# It reads the STAGED filters.mjs (the index), not the working file.
# Each run appends PASS or FAIL and the staged blob ID to ../lab10-checks.log.
log="$(git rev-parse --show-toplevel)/../lab10-checks.log"
blob=$(git rev-parse --verify --quiet :filters.mjs) || {
  echo "check-filters: FAIL, filters.mjs is not in the index" >&2
  echo "FAIL missing" >> "$log"
  exit 1
}
pattern='export const filters = \["[a-z]+"(, "[a-z]+")*\];'
if git cat-file blob "$blob" | tr -d '\r' | grep -Evxq "$pattern" ||
   ! git cat-file blob "$blob" | tr -d '\r' | grep -Exq "$pattern"; then
  echo "check-filters: FAIL, staged filters.mjs $blob is not a valid filter list:" >&2
  git cat-file blob "$blob" >&2
  echo "FAIL $blob" >> "$log"
  exit 1
fi
echo "check-filters: PASS, staged filters.mjs $blob"
echo "PASS $blob" >> "$log"
"""


def start_protect(parent):
    """S on the shared main; Alex staged a broken list, then saved (not staged) the fix."""
    root = attempt_dir(parent, "10")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\n"
        "committer Maya <maya@example.org> 1700000010 +0000\n"
        f"data <<END\n{PROTECT_BASE_SUBJECT}\nEND\n"
        + fast_import_blob(FILE, RESULT)
        + "\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex, maya = root / "Alex", root / "Maya"
    # Repository-local only: this clone's own config names its own hooks folder, so a
    # global core.hooksPath cannot redirect it. Global settings are never touched.
    git(alex, "config", "--local", "core.hooksPath", HOOKS_PATH_10)
    hook = alex / ".git" / "hooks" / HOOK_10
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(HOOK_TEXT_10, encoding="utf-8", newline="\n")
    hook.chmod(0o755)
    # Figure 10.1, rows 1 and 2: stage the defect, then save the fix without staging it.
    write_lf(alex / FILE, FILTERS_BROKEN)
    git(alex, "add", FILE)
    write_lf(alex / FILE, FILTERS_FIXED)
    s = git(origin, "rev-parse", "refs/heads/main")
    if (
        status_lines(alex) != [f"MM {FILE}"]
        or git(alex, "rev-parse", "HEAD") != s
        or git(maya, "rev-parse", "HEAD") != s
        or status_lines(maya)
        or (maya / ".git" / "hooks" / HOOK_10).exists()
    ):
        raise SystemExit("Unexpected starting state in the TaskFlow clones.")
    (root / SEED_10).write_text(s + "\n", encoding="utf-8", newline="\n")
    print(alex)
    return alex


def check_log_10(root):
    """PASS/FAIL entries the hook appended, as (result, blob) pairs in run order."""
    path = root / LOG_10
    if not path.is_file():
        return []
    entries = []
    for line in read_lf(path).splitlines():
        parts = line.split()
        if len(parts) == 2 and parts[0] in ("PASS", "FAIL"):
            entries.append((parts[0], parts[1]))
    return entries


def verify_protect(alex):
    root = alex.parent
    seed = root / SEED_10
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-10-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 10.")
    s = seed.read_text(encoding="utf-8").strip()
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 10 again.")
    pushed = "The shared repository changed. Do not push in this lab. " + RESTART_10
    if git(origin, "for-each-ref", "--format=%(refname)") != "refs/heads/main":
        raise SystemExit(pushed)
    if git(origin, "rev-parse", "refs/heads/main") != s:
        raise SystemExit(pushed)
    maya = root / "Maya"
    leave_maya = (
        "Leave Maya's clone unchanged: it shows what a normal clone receives, and that "
        "includes no hook. " + RESTART_10
    )
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    if (
        git(maya, "rev-parse", "HEAD") != s
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
        or (maya / ".git" / "hooks" / HOOK_10).exists()
        or git(maya, "config", "--local", "--get", "core.hooksPath", expect=(0, 1))
    ):
        raise SystemExit(leave_maya)
    hook = alex / ".git" / "hooks" / HOOK_10
    if read_lf(hook) != HOOK_TEXT_10:
        raise SystemExit(
            "The local check in .git/hooks/pre-commit is missing or was edited. Weakening "
            "a check to get a commit through proves nothing about the snapshot. " + RESTART_10
        )
    if git(alex, "config", "--local", "--get", "core.hooksPath", expect=(0, 1)) != HOOKS_PATH_10:
        raise SystemExit(
            "core.hooksPath in Alex's clone no longer names .git/hooks, so the local check "
            "may not run. Change only this clone's setting, never a global one. " + RESTART_10
        )
    if os.name != "nt" and not os.access(hook, os.X_OK):
        # Git skips a non-executable hook without a word, so a commit would log no PASS.
        raise SystemExit(
            "The local check .git/hooks/pre-commit is not executable, so Git would skip it "
            "silently. Restore it with chmod +x .git/hooks/pre-commit, then run verify again."
        )
    if git(alex, "branch", "--show-current") != "main":
        raise SystemExit("Stay on main in Alex's clone.")
    status = status_lines(alex)
    untracked = [line for line in status if line.startswith("?? ")]
    if untracked:
        raise SystemExit(
            "Untracked files in the clone. Move them outside and retry:\n" + "\n".join(untracked)
        )
    log = check_log_10(root)
    # The rejection that counts is the one for the seeded missing-comma snapshot: a
    # "FAIL missing" or a FAIL for some other blob does not show the check reading it.
    broken_blob = git(alex, "hash-object", "--stdin", data=FILTERS_BROKEN + "\n")
    head = git(alex, "rev-parse", "HEAD")
    if head == s:
        other = [n for n in staged_names(alex) if n != FILE]
        if other:
            raise SystemExit(
                "The index also holds paths that do not belong in this commit:\n"
                + "\n".join(other) + "\n" + RESTART_10
            )
        staged_entry = git(alex, "ls-files", "-s", "--", FILE).split()
        if staged_entry and staged_entry[0] != "100644":
            # git add keeps an executable bit where core.fileMode is false, so a commit
            # from this index would record the wrong mode and fail verify.
            raise SystemExit(
                f"The index records filters.mjs with file mode {staged_entry[0]} instead of "
                "100644 (git ls-files -s filters.mjs). Do not commit: commit C would record "
                "that mode. " + RESTART_10
            )
        index_text = committed(alex, f":{FILE}")
        work = read_lf(alex / FILE)
        if index_text == FILTERS_BROKEN + "\n":
            if work != FILTERS_FIXED + "\n":
                raise SystemExit(
                    "filters.mjs on disk no longer holds the saved fix, and the index still "
                    "holds the broken list. Do not commit. " + RESTART_10
                )
            if ("FAIL", broken_blob) not in log:
                # First-time readers must see the rejection before staging: advising
                # git add first would lead to a commit that verify then rejects.
                raise SystemExit(
                    "No commit yet. The index still holds the broken list (git diff --cached); "
                    "the fix exists only in the working file (git diff). Do not stage the fix "
                    "yet. Try it once first: git commit -m \"Add the overdue filter\" is "
                    "rejected, because the check reads the index, not the file you saved. "
                    "Only after that rejection, stage the fix with git add filters.mjs, check "
                    "git diff --cached, then commit again."
                )
            raise SystemExit(
                "No commit yet. The index still holds the broken list (git diff --cached); "
                "the fix exists only in the working file (git diff). The rejection is "
                "recorded. Stage the fix with git add filters.mjs, check git diff --cached, "
                "then commit again."
            )
        if index_text == FILTERS_FIXED + "\n":
            if work != FILTERS_FIXED + "\n" or git(alex, "diff", "--name-only"):
                raise SystemExit(
                    "The index holds the fix, but filters.mjs changed on disk after you "
                    "staged it (see git diff). Do not commit. To keep that later edit, copy "
                    "filters.mjs to a folder outside this attempt first. Prefer a fresh "
                    "attempt: " + RESTART_10[0].lower() + RESTART_10[1:] + " Only once the "
                    "edit is saved elsewhere, git restore filters.mjs copies the staged "
                    "version back; it discards the later unstaged edit for good."
                )
            if ("FAIL", broken_blob) not in log:
                raise SystemExit(
                    "The fix is staged, but " + LOG_10 + " shows no rejected attempt for the "
                    f"staged broken list (blob {broken_blob[:12]}). Do not commit: this "
                    "attempt can no longer show the check reading the index, and a commit "
                    "now would not pass verify. " + RESTART_10 + " Then commit once before "
                    "staging the fix."
                )
            raise SystemExit(
                "The fix is staged. Commit it with git commit -m \"Add the overdue filter\"; "
                "the check reads this staged snapshot."
            )
        raise SystemExit(
            "The index holds neither the broken list nor the saved fix. Do not commit. "
            + RESTART_10
        )
    parents = git(alex, "show", "-s", "--format=%P", "HEAD").split()
    if parents != [s]:
        raise SystemExit(
            "Expected exactly one new commit C directly after the shared tip S. " + RESTART_10
        )
    changed = git(alex, "diff-tree", "--no-commit-id", "--name-only", "-r", "--no-renames",
                  s, "HEAD").splitlines()
    if changed != [FILE]:
        raise SystemExit(
            "Commit C should change only filters.mjs, but it changes:\n"
            + ("\n".join(changed) or "(nothing)") + "\n" + RESTART_10
        )
    blob = git(alex, "rev-parse", f"HEAD:{FILE}")
    passed = [i for i, (r, b) in enumerate(log) if r == "PASS" and b == blob]
    content = committed(alex, f"HEAD:{FILE}")
    if content == FILTERS_BROKEN + "\n" or not passed:
        what = "the broken list" if content == FILTERS_BROKEN + "\n" else "a snapshot"
        raise SystemExit(
            f"Commit C holds {what} that the local check never passed ({LOG_10} has no PASS "
            f"for blob {blob[:12]}). git commit --no-verify skips the hook: a local hook is a "
            "check the committer can bypass, not enforcement. Only a rule on the shared "
            "server can enforce. " + RESTART_10
        )
    if content != FILTERS_FIXED + "\n":
        raise SystemExit(
            "Commit C passed the check, but filters.mjs is not the saved fix "
            '"all", "open", "closed", "overdue". A passing check only shows the rule it '
            "tests. " + RESTART_10
        )
    mode = git(alex, "ls-tree", "HEAD", "--", FILE).split()[0]
    if mode != "100644":
        raise SystemExit(
            f"Commit C records filters.mjs with file mode {mode} instead of 100644. " + RESTART_10
        )
    # Same rule the pre-commit advice uses: the seeded rejection must come before the
    # PASS that let commit C through (the latest one), not before every earlier PASS.
    if ("FAIL", broken_blob) not in log[: passed[-1]]:
        raise SystemExit(
            f"{LOG_10} shows no rejected attempt before the passing one for the staged broken "
            f"list (blob {broken_blob[:12]}). A FAIL for a missing file or a different snapshot "
            "does not count. This lab is about seeing the check read the index: commit once "
            "before staging the fix. " + RESTART_10
        )
    if status:
        raise SystemExit(
            "Commit C is in place, but Git still reports changes:\n" + "\n".join(status)
            + "\n" + RESTART_10
        )
    print(PASS_10)
    print(f"Checked commit C: {head}")


SEED_12 = "lab12-start.txt"
TESTED_12 = "lab12-tested.txt"
TAG_12 = "v1.0.1"
OLD_TAG_12 = "v1.0.0"
RELEASE_12 = "release-v1.0.1"
TAG_MESSAGE_12 = "TaskFlow 1.0.1: fix the status filter"
CLONE_12 = f"git clone --branch {TAG_12} . ../{RELEASE_12}"
RELEASE_BASE_SUBJECT = "Release the TaskFlow status filter"
RELEASE_FIX_SUBJECT = "Fix the status filter comparison"
RELEASE_NEXT_SUBJECT = "Add the due-soon helper"
RESTART_12 = "Keep this attempt as evidence and run start 12 again for a fresh attempt."
PASS_12 = (
    "PASS: Annotated tag v1.0.1 names tested commit T, ../release-v1.0.1 reproduces T, "
    "and Alex's main still holds N."
)
# A tiny behavior check for Node.js (optional for readers; the verifier never runs it).
RELEASE_CHECK = "\n".join([
    'import { byStatus } from "./filters.mjs";',
    'const tasks = [{ status: "open" }, { status: "closed" }];',
    'const closed = byStatus(tasks, "closed");',
    'if (closed.length === 1 && closed[0].status === "closed") {',
    '  console.log("PASS: byStatus keeps only closed tasks");',
    "} else {",
    '  console.log("FAIL: byStatus returned " + closed.length + " tasks for closed");',
    "  process.exitCode = 1;",
    "}",
])


def tested_record_12(t):
    """Maya's handoff record; start writes it and verify requires it unchanged."""
    return (
        f"Tested by: Maya\nRevision: {t}\nCheck: node check.mjs\n"
        "Result: PASS: byStatus keeps only closed tasks\n"
    )


def start_release(parent):
    """S (tagged v1.0.0) -> T (Maya tested it) -> N (Alex's later work) on the shared main."""
    root = attempt_dir(parent, "12")
    origin = root / "team.git"
    git(root, "init", "--bare", "--initial-branch=main", str(origin))
    stream = (
        "commit refs/heads/main\nmark :1\n"
        "committer Maya <maya@example.org> 1700000012 +0000\n"
        f"data <<END\n{RELEASE_BASE_SUBJECT}\nEND\n"
        + fast_import_blob(CHECK_FILE, RELEASE_CHECK)
        + fast_import_blob(FILE, FILTER_BUG)
        + "\n"
        f"tag {OLD_TAG_12}\nfrom :1\n"
        "tagger Maya <maya@example.org> 1700000112 +0000\n"
        "data <<END\nTaskFlow 1.0.0\nEND\n\n"
        "commit refs/heads/main\nmark :2\n"
        "committer Maya <maya@example.org> 1700000212 +0000\n"
        f"data <<END\n{RELEASE_FIX_SUBJECT}\nEND\n"
        "from :1\n"
        + fast_import_blob(FILE, FILTER_FIX)
        + "\n"
        "commit refs/heads/main\nmark :3\n"
        "committer Alex <alex@example.org> 1700000312 +0000\n"
        f"data <<END\n{RELEASE_NEXT_SUBJECT}\nEND\n"
        "from :2\n"
        + fast_import_blob(DUE_FILE, DUE)
        + "\n"
    )
    git(origin, "fast-import", "--quiet", data=stream)
    for person in ("Alex", "Maya"):
        git(root, "clone", str(origin), person)
        git(root / person, "config", "user.name", person)
        git(root / person, "config", "user.email", f"{person.lower()}@example.org")
        git(root / person, "config", "core.autocrlf", "false")
    alex, maya = root / "Alex", root / "Maya"
    n = git(origin, "rev-parse", "refs/heads/main")
    t = git(origin, "rev-parse", "refs/heads/main~1")
    s = git(origin, "rev-parse", "refs/heads/main~2")
    old_tag = git(origin, "rev-parse", f"refs/tags/{OLD_TAG_12}")
    if (
        git(origin, "rev-parse", f"{OLD_TAG_12}^{{commit}}") != s
        or git(alex, "rev-parse", "HEAD") != n
        or git(maya, "rev-parse", "HEAD") != n
        or git(alex, "rev-parse", f"refs/tags/{OLD_TAG_12}") != old_tag
        or status_lines(alex)
        or status_lines(maya)
    ):
        raise SystemExit("Unexpected starting state in the TaskFlow clones.")
    (root / SEED_12).write_text(f"{s}\n{t}\n{n}\n{old_tag}\n", encoding="utf-8", newline="\n")
    # Maya's test record: the revision she tested, the check she ran and its outcome.
    (root / TESTED_12).write_text(tested_record_12(t), encoding="utf-8", newline="\n")
    print(alex)
    return alex


def reader_git(folder, *args):
    """Run git with the reader's own configuration (for example a global core.autocrlf),
    so status in a checkout the reader created matches what the reader sees."""
    env = {k: v for k, v in os.environ.items() if k not in REPO_LOCATION_VARS}
    env["LC_ALL"] = "C"
    proc = run_git(["git", *args], folder, env)
    return proc.returncode, proc.stdout.decode("utf-8", errors="replace").strip()


SHA_RE_12 = re.compile(r"[0-9a-f]{40}|[0-9a-f]{64}")


def seed_ids_12(root):
    """S, T, N and the v1.0.0 tag object from lab12-start.txt, checked byte for byte and
    against the objects start 12 created, so no recorded ID can be swapped unnoticed."""
    changed = f"The attempt record {SEED_12} changed. Run start 12 again."
    with open(root / SEED_12, encoding="utf-8", errors="replace", newline="") as handle:
        text = handle.read()
    ids = text.split("\n")[:-1]
    if len(ids) != 4 or text != "".join(f"{i}\n" for i in ids) or not all(
        SHA_RE_12.fullmatch(i) for i in ids
    ):
        raise SystemExit(changed)
    s, t, n, old_tag = ids
    origin = root / "team.git"
    if not origin.is_dir():
        raise SystemExit("The shared repository team.git is missing. Run start 12 again.")

    def peel(spec):
        return git(origin, "rev-parse", "--verify", "--quiet", spec, expect=(0, 1, 128))

    def subject(commit):
        return git(origin, "log", "-1", "--format=%s", commit, expect=(0, 128))

    # Original history: S (root, bug) <- T (fix) <- N (extra), v1.0.0 an annotated tag on S.
    if (
        peel(f"{n}^1") != t
        or peel(f"{t}^1") != s
        or peel(f"{s}^1")
        or peel(f"{n}^2") or peel(f"{t}^2")
        or subject(s) != RELEASE_BASE_SUBJECT
        or subject(t) != RELEASE_FIX_SUBJECT
        or subject(n) != RELEASE_NEXT_SUBJECT
        or git(origin, "cat-file", "-t", old_tag, expect=(0, 128)) != "tag"
        or peel(f"{old_tag}^{{commit}}") != s
    ):
        raise SystemExit(changed)
    return s, t, n, old_tag


# Explicitly unsigned: a reader's tag.gpgSign=true must not prompt for or fail on a key.
TAG_COMMAND_12 = f'git -c tag.gpgSign=false tag -a {TAG_12} -m "{TAG_MESSAGE_12}"'


def tag_advice_12(t):
    return (
        f"Create the annotated tag on the tested commit T: {TAG_COMMAND_12} {t}, "
        f'then confirm git rev-parse "{TAG_12}^{{commit}}" prints {t}.'
    )


def check_release_12(root, t, n):
    """The separate release checkout must hold exactly T and stay untouched."""
    release = root / RELEASE_12
    if not release.exists():
        raise SystemExit(
            f"The tag is right. Now reproduce it in a separate clean location, leaving Alex's "
            f"checkout on main: {CLONE_12}"
        )
    if not release.is_dir():
        raise SystemExit(f"../{RELEASE_12} is not a folder. {RESTART_12}")
    if not any(release.iterdir()):
        # git clone accepts an existing empty folder, so the same advice still works.
        raise SystemExit(
            f"../{RELEASE_12} is empty. Reproduce the tagged snapshot there: {CLONE_12}"
        )
    code, top = reader_git(release, "rev-parse", "--show-toplevel")
    if code or Path(top).resolve() != release.resolve():
        raise SystemExit(
            f"../{RELEASE_12} exists but is not a Git checkout of its own, so git clone "
            f"cannot use it. {RESTART_12}"
        )
    code, status = reader_git(release, "status", "--porcelain", "--untracked-files=all")
    if code:
        raise SystemExit(f"Git cannot read ../{RELEASE_12}. {RESTART_12}")
    if status:
        raise SystemExit(
            f"The release checkout ../{RELEASE_12} has changes, so it no longer reproduces "
            "the tagged snapshot:\n" + status + "\nLeave the reproduced copy untouched. "
            + RESTART_12
        )
    _, head = reader_git(release, "rev-parse", "--verify", "--quiet", "HEAD^{commit}")
    if head == t:
        return
    _, tagged = reader_git(release, "rev-parse", "--verify", "--quiet", f"{TAG_12}^{{commit}}")
    if head == n and tagged == t:
        raise SystemExit(
            f"../{RELEASE_12} holds N, the current tip, not the tested T: the clone was made "
            f"without --branch {TAG_12}. Its copy of the tag is right, so check out the tag "
            f"there: git -C ../{RELEASE_12} switch --detach {TAG_12}"
        )
    raise SystemExit(
        f"../{RELEASE_12} does not hold the tested commit T. {RESTART_12}"
    )


def verify_release(alex):
    root = alex.parent
    seed = root / SEED_12
    if (
        alex.name != "Alex"
        or not root.name.startswith("taskflow-12-")
        or not (alex / ".git").is_dir()
        or not seed.is_file()
    ):
        raise SystemExit("Use the Alex folder printed by start 12.")
    s, t, n, old_tag = seed_ids_12(root)
    tested = root / TESTED_12
    if not tested.is_file():
        raise SystemExit(
            f"Maya's test record ../{TESTED_12} is missing, so nothing shows which revision "
            "was tested. " + RESTART_12
        )
    # newline="" keeps CRLF visible: the record must be byte-for-byte what Maya handed over.
    with open(tested, encoding="utf-8", errors="replace", newline="") as handle:
        record = handle.read()
    if record != tested_record_12(t):
        raise SystemExit(
            f"Maya's test record ../{TESTED_12} changed. It is evidence of what she tested; "
            "never edit it to match a tag. " + RESTART_12
        )
    origin = root / "team.git"
    shared_refs = git(origin, "for-each-ref", "--format=%(refname) %(objectname)").splitlines()
    if any(line.startswith(f"refs/tags/{TAG_12} ") for line in shared_refs):
        raise SystemExit(
            f"team.git now holds {TAG_12}, so the tag was published. This lab keeps the "
            "release tag local. Never move or delete a tag others may have fetched. "
            + RESTART_12
        )
    if sorted(shared_refs) != sorted(
        [f"refs/heads/main {n}", f"refs/tags/{OLD_TAG_12} {old_tag}"]
    ):
        raise SystemExit("The shared repository changed. Do not push in this lab. " + RESTART_12)
    maya = root / "Maya"
    leave_maya = "Leave Maya's clone unchanged: she already tested T. " + RESTART_12
    if not (maya / ".git").is_dir():
        raise SystemExit(leave_maya)
    if (
        git(maya, "rev-parse", "HEAD") != n
        or git(maya, "branch", "--show-current") != "main"
        or status_lines(maya)
        or git(maya, "for-each-ref", "--format=%(refname) %(objectname)", "refs/tags")
        != f"refs/tags/{OLD_TAG_12} {old_tag}"
    ):
        raise SystemExit(leave_maya)
    # The original checkout stays intact: main still at N, nothing changed on disk.
    if branch_tip(alex, "main") != n:
        raise SystemExit(
            "Alex's main no longer points at N. Tagging labels a commit; it never needs "
            "a reset, commit or merge. " + RESTART_12
        )
    if git(alex, "rev-parse", "-q", "--verify", "MERGE_HEAD", expect=(0, 1)):
        raise SystemExit("A merge is in progress in Alex's clone. " + RESTART_12)
    status = status_lines(alex)
    if status:
        raise SystemExit(
            "Alex's original checkout has changes:\n" + "\n".join(status)
            + "\nThe release is reproduced elsewhere; this checkout stays intact. " + RESTART_12
        )
    current = git(alex, "branch", "--show-current")
    if current != "main":
        where = f"on {current}" if current else "on a detached HEAD"
        raise SystemExit(
            f"Alex's clone is {where}. Keep the original checkout on main and reproduce the "
            "release in a separate folder. Return with git switch main."
        )
    tags = git(alex, "for-each-ref", "--format=%(refname:strip=2)", "refs/tags").splitlines()
    if git(alex, "rev-parse", "--verify", "--quiet", f"refs/tags/{OLD_TAG_12}",
           expect=(0, 1)) != old_tag:
        raise SystemExit(
            f"{OLD_TAG_12} no longer names the original release tag. A released tag is "
            "never moved or recreated. " + RESTART_12
        )
    extra = [name for name in tags if name not in (OLD_TAG_12, TAG_12)]
    if extra:
        raise SystemExit(
            "Unexpected tags in Alex's clone: " + ", ".join(extra)
            + f". This release is named exactly {TAG_12} (lowercase v, then MAJOR.MINOR.PATCH). "
            + RESTART_12
        )
    if TAG_12 not in tags:
        raise SystemExit("No release tag yet. " + tag_advice_12(t))
    kind = git(alex, "cat-file", "-t", f"refs/tags/{TAG_12}")
    if kind != "tag":
        raise SystemExit(
            f"{TAG_12} is a lightweight tag: it points straight at a commit and records no "
            "tagger, date or message. A release needs an annotated tag "
            f"({TAG_COMMAND_12} T_ID). "
            "Do not rewrite the tag here. " + RESTART_12
        )
    # The tag object's own header: the object it names directly, its type and tag name.
    header = git(alex, "cat-file", "tag", f"refs/tags/{TAG_12}").split("\n\n", 1)[0]
    fields = dict(line.split(" ", 1) for line in header.splitlines() if " " in line)
    target, target_type, inner = fields.get("object"), fields.get("type"), fields.get("tag")
    if target_type != "commit" or inner != TAG_12:
        raise SystemExit(
            f"{TAG_12} should be an annotated tag object named {TAG_12} that points directly "
            "at a commit. " + RESTART_12
        )
    if target != t:
        if target == n:
            what = (
                "N, the current tip of main. That release would also ship due.mjs from "
                f'"{RELEASE_NEXT_SUBJECT}", which Maya never tested'
            )
        elif target == s:
            what = f"S, the commit already released as {OLD_TAG_12}, without the fix"
        else:
            what = "a commit that is not the tested T"
        raise SystemExit(
            f"{TAG_12} peels to {what}. Do not move the tag: once a tag may have been "
            "fetched, the safe response is a new version on the right commit. " + RESTART_12
        )
    check_release_12(root, t, n)
    print(PASS_12)
    print(f"Tag {TAG_12} -> commit {t}")


LABS = {
    "01": (start_intro, verify_intro),
    "02": (start_stage, verify_stage),
    "03": (start_commits, verify_commits),
    "04": (start_branches, verify_branches),
    "05": (start_remotes, verify_remotes),
    "06": (start_integration, verify_integration),
    "07": (start, verify),
    "08": (start_review, verify_review),
    "09": (start_trunk, verify_trunk),
    "10": (start_protect, verify_protect),
    "11": (start_recovery, verify_recovery),
    "12": (start_release, verify_release),
}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=["start", "verify"])
    cli.add_argument("lab", choices=LABS)
    cli.add_argument("clone", nargs="?", type=Path)
    cli.add_argument("--local", action="store_true",
                     help="lab 09 only: verify both clones at F while team.git stays at S")
    opts = cli.parse_args()
    if opts.local and (opts.action != "verify" or opts.lab != "09"):
        cli.error("--local applies only to verify 09")
    if opts.action == "start":
        LABS[opts.lab][0](Path.cwd())
    elif opts.clone and opts.local:
        verify_trunk(opts.clone.resolve(), local=True)
    elif opts.clone:
        LABS[opts.lab][1](opts.clone.resolve())
    else:
        cli.error("verify requires the path to Alex's clone")
