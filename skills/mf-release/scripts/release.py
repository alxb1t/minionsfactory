# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Check a release before the worker's fold, then cut and merge it, by fixed rules.

    release.py pre|finish|merge <change-id> [--run] [--origin held|free] | findings <f>
Why: 0152-release-script design D1, D2 and D3.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.commits
import mflib.debtfile
import mflib.findings
import mflib.halts
import mflib.judged
import mflib.layout
import mflib.line
import mflib.marks
import mflib.modelsfile
import mflib.statefile

TIMEOUT_SECONDS = 60
GATE_SECONDS = 3700
CHANGE_ID = mflib.line.CHANGE_ID
TAG = re.compile(r"v\d+\.\d+\.\d+")
RELEASE_SUBJECT = mflib.commits.RELEASE
GATE_TIME = re.compile(r"^gate: (?:green|reused) — .*? · (\d+)s", re.MULTILINE)
UNRELEASED = re.compile(r"^## \[Unreleased\][ \t]*\n(.*?)(?=^## |\Z)", re.M | re.S)
GATE_RUN = (
    Path(__file__).resolve().parents[2] / "mf-converge" / "scripts" / "gate_run.py"
)
GATE_CHECK = GATE_RUN.with_name("gate_check.py")
NEXT_TAG = Path(__file__).with_name("next_tag.py")
METRICS = Path(__file__).resolve().parents[2] / "mf-build" / "scripts" / "metrics.py"
UV = ("uv",)
GH = ("gh",)
PREVIOUS = re.compile(r"^## \[([^\]]+)\][^\n]*\n(.*?)(?=^## |\Z)", re.M | re.S)
PRIOR_GATE = re.compile(r"^Gate: (.*?)(?: · \d[\w.-]*: .*)?$", re.M)
PROJECT = re.compile(r"^\[project\][ \t]*\n(.*?)(?=^\[|\Z)", re.M | re.S)
PROJECT_VERSION = re.compile(r'^version\s*=\s*"[^"]*"', re.M)
# The git options of a run: the conductor's sandbox reaches no signer, and no hook runs.
# Why: 0152-release-script design D7.
RUN_OPTIONS = (
    *("-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"),
    *("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"),
)
ROLES = mflib.line.ROLES
SETTLED = ("verified", "accepted")
PATCH = "diff.patch"
VERSION_FILES = ("pyproject.toml", "uv.lock", "package.json", "package-lock.json")


class Stop(Exception):
    """End the command with `code`; the message is the line it prints."""

    def __init__(self, code: int, message: str) -> None:
        """Keep the exit code beside the message."""
        super().__init__(message)
        self.code = code


def halt(why: str) -> Stop:
    """Return the stop for a halt the plan or a person answers: exit 1."""
    return Stop(1, f"release: halt — {why}")


def cannot(why: str) -> Stop:
    """Return the stop for a script that could not run: exit 2."""
    return Stop(2, f"release: cannot run — {why}")


def _ok(what: str) -> None:
    """Print the line of a check that held."""
    print(f"release: ok — {what}")


def _exec(
    argv: list[str], cwd: Path, what: str, timeout: int = TIMEOUT_SECONDS
) -> subprocess.CompletedProcess[str]:
    """Return a finished command; a command that cannot start or runs long stops."""
    try:
        return subprocess.run(
            argv,
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise cannot(f"{what} timed out") from None
    except OSError as error:
        raise cannot(f"{what} could not run: {error.strerror}") from None


def _last(done: subprocess.CompletedProcess[str]) -> str:
    """Return the last line a command printed, else its exit code."""
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    return lines[-1] if lines else f"exit {done.returncode}"


class Git:
    """Run git in one folder, with the run's options under `--run`."""

    def __init__(self, cwd: Path, run: bool = False) -> None:
        """Keep the folder and whether the options of a run apply."""
        self.cwd = cwd
        self.run = run

    def argv(self, *args: str) -> list[str]:
        """Return the command line of a git call.

        e.g. under a run, "status" → git -c commit.gpgsign=false … status
        """
        return ["git", *(RUN_OPTIONS if self.run else ()), *args]

    def result(self, *args: str) -> subprocess.CompletedProcess[str]:
        """Return a finished git call, whatever its exit."""
        return _exec(self.argv(*args), self.cwd, f"git {args[0]}")

    def out(self, *args: str) -> str:
        """Return a git call's stdout; a failure stops with exit 2."""
        done = self.result(*args)
        if done.returncode != 0:
            raise cannot(f"git {args[0]} failed: {_last(done)}")
        return done.stdout

    def ok(self, *args: str) -> bool:
        """Return whether a git call exits 0."""
        return self.result(*args).returncode == 0


@dataclass(frozen=True)
class Findings:
    """A findings file's role, verdict, head, mode and cards."""

    role: str
    verdict: str
    head: str
    mode: str
    cards: list[mflib.findings.Card]


def read_findings(path: Path) -> Findings:
    """Return a findings file's role, verdict and head; a file it cannot parse stops.

    Why: 0152-release-script design D14.
    """
    try:
        text = mflib.findings.read(path)
    except OSError as error:
        raise cannot(f"{path.name} cannot be read: {error.strerror}") from None
    if text is None:
        raise cannot(f"{path.name} is missing")
    keys, body = mflib.findings.front(text)
    for key in ("type", "head"):
        if not keys.get(key):
            raise cannot(f"{path.name} has no {key}:")
    if keys.get("verdict") not in mflib.findings.VERDICTS:
        raise cannot(f"{path.name} has no verdict of clean or changes-requested")
    role = keys["type"]
    mode = keys.get("mode", "")
    cards = mflib.findings.cards(body, role)
    return Findings(role, keys["verdict"], keys["head"], mode, cards)


def findings(path: Path) -> str:
    """Return the line that says a findings file's role, verdict and head.

    e.g. "release: ok — conformance verdict clean head 81d2d09d"
    """
    found = read_findings(path)
    return f"release: ok — {found.role} verdict {found.verdict} head {found.head}"


def default_branch(git: Git) -> str:
    """Return the branch `origin/HEAD` names, else `main`."""
    named = git.result("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return named.stdout.strip().removeprefix("origin/") or "main"


@dataclass(frozen=True)
class Origin:
    """Whether `origin` holds the release's tag or commit: given, else read by hand."""

    git: Git
    default: str
    given: str | None

    def holds(self, tag: str, commit: str) -> bool:
        """Return whether `origin` holds `tag`, or `commit` on its default branch.

        No `origin` holds nothing; one that cannot be read stops.
        Why: 0152-release-script design D3.
        """
        if self.given is not None:
            return self.given == "held"
        if self.git.run:
            raise cannot("a run gives --origin held or free")
        if not self.git.ok("remote", "get-url", "origin"):
            return False
        listed = self.git.result("ls-remote", "--tags", "origin", f"refs/tags/{tag}")
        if listed.returncode != 0:
            raise cannot(f"origin cannot be read: {_last(listed)}")
        tracking = f"refs/remotes/origin/{self.default}"
        return bool(listed.stdout.strip()) or (
            self.git.ok("rev-parse", "-q", "--verify", tracking)
            and self.git.ok("merge-base", "--is-ancestor", commit, tracking)
        )


def _tag_commit(git: Git, tag: str) -> str | None:
    """Return the commit a tag is on, None when the tag does not exist."""
    done = git.result("rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    return done.stdout.strip() if done.returncode == 0 else None


def _own(git: Git, tag: str, at: str, origin: Origin) -> None:
    """Halt unless the tag on `at` is this release's own: on no branch, not on origin.

    Why: 0152-release-script design D9.
    """
    if git.ok("merge-base", "--is-ancestor", at, origin.default):
        raise halt(f"tag: {tag} is on {origin.default}")
    if git.out("for-each-ref", "--contains", at, "refs/heads/").strip():
        raise halt(f"tag: {tag} already exists")
    if origin.holds(tag, at):
        raise halt(f"tag: {tag} is on origin")
    _ok(f"tag · {tag} is own, on no branch")


def _tag_at(git: Git, tag: str, at: str | None) -> None:
    """Make the tag on `HEAD`, moving this release's own tag from its orphan commit."""
    if at == git.out("rev-parse", "HEAD").strip():
        _ok(f"tag · {tag} is on HEAD")
        return
    git.out("tag", "-a", *(["-f"] if at else []), tag, "-m", tag)
    _ok(f"tag · {tag}" + (f" · moved from {at[:8]}" if at else ""))


def _primary(git: Git) -> Path:
    """Return the primary checkout, from any worktree."""
    common = git.out("rev-parse", "--path-format=absolute", "--git-common-dir")
    return mflib.layout.primary_of(common.strip())


def _dirty(git: Git) -> list[str]:
    """Return the changed and untracked paths of the tree, sorted."""
    changed = git.out("diff", "--no-renames", "--name-only", "-z", "HEAD")
    untracked = git.out("ls-files", "--others", "--exclude-standard", "-z")
    found = {*changed.split("\0"), *untracked.split("\0")}
    return sorted(path for path in found if path)


def _derived(path: str, change: str) -> bool:
    """Return whether a path is one a release's own work writes.

    Why: 0152-release-script design D5 and D8.
    """
    return (
        path.startswith(("openspec/specs/", "openspec/changes/"))
        or path.endswith(".md")
        or path in VERSION_FILES
        or path == f"metrics/changes/{change}.json"
    )


def _save(git: Git, primary: Path, change: str) -> None:
    """Save the tree's changes and untracked files as a patch, at the first free name.

    Why: 0152-release-script design D8; 0154-marks design D7.
    """
    git.out("add", "-A", "--", ".")
    patch = git.out("diff", "--cached", "--binary", "--no-renames", "HEAD")
    taken = 1
    while mflib.marks.present(primary, change, mflib.marks.discarded(taken)):
        taken += 1
    name = mflib.marks.discarded(taken)
    try:
        mflib.marks.write(primary, change, name, patch)
    except mflib.marks.Unwritten as error:
        raise cannot(f"{name} could not be written: {error.cause.strerror}") from None
    _ok(f"saved · {name}")


def _unmark(primary: Path, change: str) -> None:
    """Remove the release's flag and mark by name; a failure halts, naming the mark.

    Why: 0154-marks design D7.
    """
    for name in (mflib.marks.RELEASE_FLAG, mflib.marks.RELEASE_PRE):
        try:
            mflib.marks.remove(primary, change, name)
        except OSError as error:
            raise halt(f"{name} cannot be removed: {error.strerror}") from None


def _uncopy(git: Git, primary: Path) -> None:
    """Take out the untracked card files whose ids the old file holds.

    They are the copies a dead release left, which the next copy writes again.
    Why: 0167-factory-folder design D12.
    """
    old = _old(primary)
    rel = mflib.layout.debt_rel()
    untracked = git.out("ls-files", "--others", "--exclude-standard", "-z", "--", rel)
    try:
        for ident in sorted(mflib.debtfile.named(untracked) & old.keys()):
            mflib.debtfile.take_out(git.cwd, ident)
    except mflib.debtfile.Unwritten as failed:
        raise cannot(f"debt: {failed.reason}") from None


def _restore(git: Git, primary: Path, change: str) -> None:
    """Put a dead release's derived work back to `HEAD`, and remove its marks.

    A dirty path outside the derived set leaves the tree as it is; `_save` keeps all.
    Why: 0152-release-script design D8.
    """
    _uncopy(git, primary)
    paths = _dirty(git)
    if paths and all(_derived(path, change) for path in paths):
        _save(git, primary, change)
        git.out("restore", "--source=HEAD", "--staged", "--worktree", "--", ".")
        archived = git.cwd / "openspec" / "changes" / "archive" / change
        shutil.rmtree(archived, ignore_errors=True)
        (git.cwd / "metrics" / "changes" / f"{change}.json").unlink(missing_ok=True)
        _ok("restore — a dead release's derived work is back at HEAD")
    _unmark(primary, change)


def _gate(git: Git, fresh: bool = False) -> int:
    """Return the seconds the gate took, green through `gate_run.py`; red halts."""
    argv = [sys.executable, str(GATE_RUN), *(["--fresh"] if fresh else [])]
    done = _exec(argv, git.cwd, "gate_run.py", GATE_SECONDS)
    if done.returncode != 0:
        raise halt(_last(done) + (" — nothing is committed" if fresh else ""))
    found = GATE_TIME.search(done.stdout)
    if found is None:
        raise cannot("gate_run.py printed no time")
    _ok(f"gate · {found[1]}s")
    return int(found[1])


def _checked(role: str, path: Path) -> Findings:
    """Return a findings file that is clean, every blocking card settled; else halt."""
    found = read_findings(path)
    if found.role != role:
        raise halt(f"{path.name}: its type is {found.role}, not {role}")
    if found.verdict != "clean":
        raise halt(f"{role}: verdict {found.verdict}")
    for card in found.cards:
        if card.blocking and card.status not in SETTLED:
            state = card.status or "unmarked"
            raise halt(f"{role}: {card.id} is {state}, not verified or accepted")
    return found


def _converge_skip(primary: Path, change: str) -> str:
    """Return the line of a converge that left no findings file; a broken plan halts.

    e.g. "converge: skipped — by plan"
    """
    try:
        data = mflib.modelsfile.read(primary, change)
    except mflib.modelsfile.Broken as error:
        raise halt(f"models.toml: {error}") from None
    planned = mflib.modelsfile.skipping(data, ("converge",))
    return "converge: skipped — " + ("by plan" if planned else "no findings files")


def _skips(primary: Path, change: str) -> list[str]:
    """Return the skip lines the release commit states, none when converge ran whole.

    e.g. ["adversarial: skipped"]
    """
    paths = {role: mflib.layout.findings_file(primary, change, role) for role in ROLES}
    held = [role for role in ROLES if os.path.lexists(paths[role])]
    if not held:
        return [_converge_skip(primary, change)]
    found = [(role, read_findings(paths[role])) for role in held]
    return [f"{role}: skipped" for role, read in found if read.mode == "skipped"]


def _runner(git: Git) -> mflib.judged.Git:
    """Return the judged module's git: a call in the checkout, to exit and output."""

    def run(args: list[str]) -> tuple[int, str]:
        done = git.result(*args)
        return done.returncode, done.stdout

    return run


def _judges(git: Git, primary: Path, heads: list[str], tip: str) -> bool:
    """Return whether findings at `heads` judge `tip`, each head resolved in full first.

    A head that names no commit judges nothing. Why: 0167-factory-folder design D8.
    """
    run = _runner(git)
    full = set()
    for each in heads:
        code, sha = run(["rev-parse", "--verify", "-q", f"{each}^{{commit}}"])
        if code != 0:
            return False
        full.add(sha.strip())
    return mflib.judged.judged(run, full, tip, mflib.marks.record(primary))


def _foreign(git: Git, primary: Path, default: str) -> None:
    """Halt when a commit of `default..HEAD` changes the debt folder, no script's own.

    Why: 0167-factory-folder design D9.
    """
    record = mflib.marks.record(primary)
    if why := mflib.judged.foreign(_runner(git), default, "HEAD", record):
        raise halt(why)


def _converge(git: Git, primary: Path, change: str, head: str) -> None:
    """Check that converge ran clean at `head`, or was skipped; else halt."""
    folder = mflib.layout.change_dir(primary, change)
    paths = {role: mflib.layout.findings_file(primary, change, role) for role in ROLES}
    held = [role for role in ROLES if os.path.lexists(paths[role])]
    if not held:
        if os.path.lexists(folder / PATCH):
            raise halt("converge froze its diff and stopped: run /mf-converge")
        _ok(_converge_skip(primary, change))
        return
    for role in ROLES:
        if role not in held:
            raise halt(f"converge ran, and {paths[role].name} is missing")
    judged = []
    for role in ROLES:
        found = _checked(role, paths[role])
        _ok(f"{role}: " + ("skipped" if found.mode == "skipped" else "clean"))
        judged.append((role, found))
    _ok("converge: ran")
    if not _judges(git, primary, [found.head for _, found in judged], head):
        role, found = next(
            (
                pair
                for pair in judged
                if not _judges(git, primary, [pair[1].head], head)
            ),
            judged[-1],
        )
        raise halt(
            f"{role}: head {found.head[:8]} is not HEAD {head[:8]}"
            f" — run /mf-converge: its catch-up round judges {found.head[:8]}..HEAD"
        )
    _ok(f"head · {head[:8]}")


def _proposal(git: Git, change: str) -> dict[str, str]:
    """Return the leading frontmatter of the change's `proposal.md`."""
    path = git.cwd / "openspec" / "changes" / change / "proposal.md"
    try:
        return _front(mflib.statefile.read(path))
    except OSError as error:
        raise cannot(f"proposal.md cannot be read: {error.strerror}") from None


def _front(text: str) -> dict[str, str]:
    r"""Return the keys of a proposal's leading `---` block, both sides stripped.

    e.g. "---\nbump: minor\n---\n" → {"bump": "minor"}
    Why: 0184-plan-files design D3.
    """
    lines = text.splitlines()
    keys: dict[str, str] = {}
    for line in lines[1:] if lines[:1] == ["---"] else []:
        if line.strip() == "---":
            break
        key, colon, value = line.partition(":")
        if colon:
            keys[key.strip()] = value.strip()
    return keys


def _items(value: str) -> list[str]:
    """Return a frontmatter list's items: `[a, b]`, or one bare value kept whole.

    e.g. "['a', b]" → ["a", "b"]; "a" → ["a"]. Why: 0184-plan-files design D3.
    """
    listed = value[1:-1].split(",") if value[:1] + value[-1:] == "[]" else [value]
    return [item for raw in listed if (item := raw.strip(" `'\""))]


def _tag(git: Git, keys: dict[str, str], origin: Origin) -> str:
    """Return the tag the release takes from its `bump:`; one not its own halts."""
    bump = keys.get("bump", "")
    if bump not in mflib.line.BUMPS:
        raise halt(f"proposal.md: bump is {bump or 'missing'}, not minor or patch")
    done = _exec([sys.executable, str(NEXT_TAG), bump], git.cwd, "next_tag.py")
    tag = done.stdout.strip()
    if done.returncode != 0 or not TAG.fullmatch(tag):
        raise cannot(f"next_tag.py: {_last(done)}")
    _ok(f"bump · {bump}")
    if (at := _tag_commit(git, tag)) is None:
        _ok(f"tag · {tag} is free")
    else:
        _own(git, tag, at, origin)
    return tag


def _entries(git: Git) -> None:
    """Halt unless `CHANGELOG.md`'s `## [Unreleased]` holds entries."""
    try:
        text = mflib.statefile.read(git.cwd / "CHANGELOG.md")
    except OSError:
        text = ""
    found = UNRELEASED.search(text)
    if found is None or not found[1].strip():
        raise halt("CHANGELOG.md: ## [Unreleased] holds no entries")
    _ok("changelog · Unreleased holds entries")


def _planned(git: Git, change: str, default: str) -> None:
    """Halt unless the gate changed only as the cut planned."""
    base = git.out("merge-base", default, "HEAD").strip()
    argv = [sys.executable, str(GATE_CHECK), "--change", change, "--base", base]
    done = _exec(argv, git.cwd, "gate_check.py")
    if done.returncode == 1:
        raise halt("gate check — " + done.stdout.strip())
    if done.returncode != 0:
        raise cannot(f"gate_check.py: {_last(done)}")
    _ok("gate check · no unplanned change")


def _shipped(git: Git, change: str, keys: dict[str, str], default: str) -> None:
    """Halt unless the default branch is merged in and each `after:` id is archived."""
    if not git.ok("merge-base", "--is-ancestor", default, "HEAD"):
        raise halt(
            f"base: {default} is not an ancestor of HEAD — run /mf-integrate {change}"
        )
    _ok(f"base · {default} is merged in")
    for named in _items(keys.get("after", "")):
        if not git.ok("cat-file", "-e", f"HEAD:openspec/changes/archive/{named}"):
            raise halt(f"after: {named} is not archived at HEAD")
    _ok("after · each dependency is archived")


def _opened(cwd: Path, change: str, run: bool) -> tuple[Git, Path]:
    """Return git at the checkout's top and the primary; a bad change id stops."""
    if not CHANGE_ID.fullmatch(change):
        raise cannot(f"{change} is no change id")
    top = Git(cwd).out("rev-parse", "--show-toplevel")
    git = Git(Path(top.strip()), run)
    return git, _primary(git)


def _read_mark(primary: Path, change: str, missing: str) -> dict[str, str]:
    """Return `release.pre`'s keys; a missing mark halts with `missing`."""
    try:
        keys = mflib.marks.release_pre(primary, change)
    except mflib.marks.Broken as error:
        raise cannot(str(error)) from None
    if keys is None:
        raise halt(missing)
    if not TAG.fullmatch(keys["tag"]) or not keys["gate"].isdigit():
        raise cannot(f"{mflib.marks.RELEASE_PRE} holds no tag or gate seconds")
    return keys


def _released(git: Git, primary: Path, change: str) -> dict[str, str] | None:
    """Return `release.pre`'s keys when `HEAD` is the release commit, else None.

    A halt: no mark, another tag, no script's commit, another parent, a code path.
    Why: 0152-release-script design D8; 0167-factory-folder design D12.
    """
    subject = git.out("log", "-1", "--format=%s", "HEAD").strip()
    if (said := RELEASE_SUBJECT.fullmatch(subject)) is None:
        return None
    pre = mflib.marks.RELEASE_PRE
    keys = _read_mark(primary, change, f"HEAD is {subject}, and {pre} is missing")
    if said[1] != keys["tag"]:
        raise halt(f"release commit: HEAD says {said[1]}, {pre} says {keys['tag']}")
    sha, *parents = git.out("rev-list", "--parents", "-n", "1", "HEAD").split()
    tree = git.out("rev-parse", "HEAD^{tree}").strip()
    record = mflib.marks.record(primary)
    if not mflib.marks.scripts_commit(record, sha, (parents or [""])[0], tree):
        raise halt(
            f"release commit: {sha[:8]} is none the scripts made — a person resets"
            f" it by hand to {pre}'s {keys['head'][:8]}"
        )
    if parents != [keys["head"]]:
        raise halt(f"release commit: its parent is not {pre}'s {keys['head'][:8]}")
    changed = git.out(
        "diff-tree", "-r", "--no-renames", "--name-only", "-z", "HEAD~1", "HEAD"
    )
    for path in (path for path in changed.split("\0") if path):
        if not _derived(path, change):
            raise halt(f"release commit: {path} is no path a release writes")
    _ok(f"release commit · HEAD is {subject}")
    return keys


def _again(
    git: Git, primary: Path, change: str, keys: dict[str, str], origin: Origin
) -> str:
    """Return the line for `HEAD` at the release commit: drop it, or resume.

    Dropped when the default branch moved past and none holds it; a held tag stays.
    Why: 0152-release-script design D8, D10; 0179-shared-main design D6.
    """
    tag, default = keys["tag"], origin.default
    if git.ok("merge-base", "--is-ancestor", default, "HEAD"):
        if dirty := _dirty(git):
            raise halt(f"tree: dirty at {dirty[0]}")
        _ok("tree · clean")
        _converge(git, primary, change, keys["head"])
        return mflib.halts.resume(tag)
    _ok(f"base · {default} moved past HEAD")
    head = git.out("rev-parse", "HEAD").strip()
    if git.ok("merge-base", "--is-ancestor", head, default):
        raise halt(f"drop: HEAD is on {default} — nothing is dropped")
    at = _tag_commit(git, tag)
    elsewhere = at not in (None, head)
    held = elsewhere and git.ok("merge-base", "--is-ancestor", str(at), default)
    if elsewhere and not held:
        raise halt(f"drop: {tag} is not on HEAD — nothing is dropped")
    if origin.holds(tag, head):
        raise halt(f"drop: origin holds {tag} or HEAD — nothing is dropped")
    if dirty := _dirty(git):
        raise halt(f"tree: dirty at {dirty[0]}")
    if at and not held:
        git.out("tag", "-d", tag)
    git.out("reset", "-q", "--hard", "HEAD~1")
    _unmark(primary, change)
    return mflib.halts.drop(tag)


def pre(cwd: Path, change: str, run: bool, given: str | None = None) -> str:
    """Check every precondition, write the mark, and return the line for the tag.

    At a release commit, return the line to resume or drop it.
    Why: 0152-release-script design D2, D4, D8 and D10.
    """
    git, primary = _opened(cwd, change, run)
    if old := mflib.layout.old_layout(primary, change):
        raise halt(f"{old} is the old layout: /mf-ship moves it")
    _ok("old layout")
    origin = Origin(git, default_branch(git), given)
    if keys := _released(git, primary, change):
        return _again(git, primary, change, keys, origin)
    if run:
        _restore(git, primary, change)
    if dirty := _dirty(git):
        raise halt(f"tree: dirty at {dirty[0]}")
    _ok("tree · clean")
    default = origin.default
    _foreign(git, primary, default)
    seconds = _gate(git)
    head = git.out("rev-parse", "HEAD").strip()
    _converge(git, primary, change, head)
    keys = _proposal(git, change)
    tag = _tag(git, keys, origin)
    _entries(git)
    _planned(git, change, default)
    _shipped(git, change, keys, default)
    version = tag.removesuffix(".0")
    mark = mflib.marks.release_pre_text(tag, version, seconds, head)
    try:
        mflib.marks.write(primary, change, mflib.marks.RELEASE_PRE, mark)
    except mflib.marks.Unwritten as error:
        said = f"{error.name} could not be written: {error.cause.strerror}"
        raise cannot(said) from None
    return f"release: tag — {tag}"


def _mark(primary: Path, change: str, head: str) -> dict[str, str]:
    """Return `release.pre`'s keys; a missing mark, or one of another head, halts.

    Why: 0152-release-script design D4.
    """
    keys = _read_mark(
        primary,
        change,
        f"{mflib.marks.RELEASE_PRE} is missing — run release.py pre {change}",
    )
    if keys["head"] != head:
        raise halt(
            f"{mflib.marks.RELEASE_PRE}: head {keys['head'][:8]} is not HEAD {head[:8]}"
            f" — run release.py pre {change}"
        )
    return keys


def _workers(git: Git) -> list[str]:
    """Return the worker's paths: those under `openspec/specs/` and Markdown files.

    Any other path, a rename, and a path of the debt folder halt naming it.
    Why: 0152-release-script design D5; 0167-factory-folder design D9.
    """
    status = git.out("status", "--porcelain", "-z", "--untracked-files=all")
    fields = iter(status.split("\0"))
    paths = []
    root = mflib.layout.FACTORY.casefold()
    for entry in fields:
        if not entry:
            continue
        code, path = entry[:2], entry[3:]
        if "R" in code or "C" in code:
            raise halt(f"paths: {next(fields, '')} → {path} is a rename")
        if path.casefold() == root or path.casefold().startswith(f"{root}/"):
            raise halt(f"paths: {path} is uncommitted, and only the scripts write it")
        if not (path.startswith("openspec/specs/") or path.endswith(".md")):
            raise halt(f"paths: {path} is no spec and no Markdown file")
        paths.append(path)
    _ok("paths · " + (", ".join(paths) or "none"))
    return paths


def _text(path: Path) -> str:
    """Return a tracked file's text, read through no link; an unreadable one stops."""
    try:
        return mflib.statefile.read(path)
    except OSError as error:
        raise cannot(f"{path.name} cannot be read: {error.strerror}") from None


def _put(path: Path, text: str) -> None:
    """Replace a tracked file with `text`, a link replaced rather than followed."""
    try:
        mflib.statefile.write(path, text)
    except mflib.statefile.WriteFailed as failed:
        raise cannot(
            f"{path.name} could not be written: {failed.error.strerror}"
        ) from None


def _archive(git: Git, change: str, version: str) -> str:
    """Write `version:` below `bump:`, then archive the change; return its new path."""
    proposal = git.cwd / "openspec" / "changes" / change / "proposal.md"
    text, found = re.subn(
        r"^bump:.*\n",
        lambda bump: f"{bump[0]}version: {version}\n",
        _text(proposal),
        count=1,
        flags=re.M,
    )
    if not found:
        raise halt("proposal.md: no bump: line to write version: below")
    _put(proposal, text)
    archived = f"openspec/changes/archive/{change}"
    (git.cwd / archived).parent.mkdir(parents=True, exist_ok=True)
    git.out("mv", f"openspec/changes/{change}", archived)
    _ok(f"archive · {archived} · version: {version}")
    return archived


def _clock(seconds: int) -> str:
    """Return seconds as minutes and seconds.

    e.g. 479 → "7m59s"
    """
    return f"{seconds // 60}m{seconds % 60}s"


def _latest_runs(text: str) -> list[tuple[int, str, str]]:
    """Return each workflow's latest run as seconds, name and short sha; junk is none.

    `gh run list` prints the newest run first. Why: 0152-release-script design D7.
    """
    try:
        latest: dict[str, dict[str, str]] = {}
        for run in json.loads(text):
            latest.setdefault(run["workflowName"], run)
        return [
            (
                round(
                    (
                        datetime.fromisoformat(run["updatedAt"])
                        - datetime.fromisoformat(run["startedAt"])
                    ).total_seconds()
                ),
                name,
                run["headSha"][:7],
            )
            for name, run in latest.items()
        ]
    except (ValueError, TypeError, KeyError, AttributeError):
        return []


def _ci(git: Git, default: str) -> str:
    """Return the `Gate:` line's CI part: the longest latest successful run, or none.

    e.g. "CI 0m12s (CI at d5162e4)". Why: 0152-release-script design D7.
    """
    if git.run:
        return "CI not read under mf-ship"
    if not git.ok("remote", "get-url", "origin"):
        return "CI none"
    argv = [*GH, "run", "list", "--branch", default, "--status", "success"]
    argv += ["--limit", "50", "--json", "workflowName,headSha,startedAt,updatedAt"]
    try:
        done = _exec(argv, git.cwd, "gh")
    except Stop:
        return "CI none"
    runs = _latest_runs(done.stdout) if done.returncode == 0 else []
    if not runs:
        return "CI none"
    seconds, name, sha = max(runs)
    return f"CI {_clock(seconds)} ({name} at {sha})"


def _changelog(git: Git, tag: str, gate: int, ci: str) -> None:
    """Rename `## [Unreleased]` to the release, seed an empty one, write `Gate:`.

    Why: 0152-release-script design D7.
    """
    path = git.cwd / "CHANGELOG.md"
    text = _text(path)
    found = UNRELEASED.search(text)
    if found is None:
        raise halt("CHANGELOG.md: no ## [Unreleased] heading")
    after = text[found.end() :]
    line = f"Gate: local {_clock(gate)} · {ci}"
    if prior := PREVIOUS.search(after):
        times = PRIOR_GATE.search(prior[2])
        line += f" · {prior[1]}: {times[1] if times else 'none'}"
    heading = f"## [{tag.removeprefix('v')}] - {date.today().isoformat()}"
    cut = f"## [Unreleased]\n\n{heading}\n\n{line}\n\n{found[1].strip()}\n"
    _put(path, text[: found.start()] + cut + (f"\n{after}" if after else ""))
    _ok(f"changelog · {heading} · {line}")


def _pyproject(git: Git, number: str) -> list[str]:
    """Set `[project]`'s first `version` and lock it; return the files bumped.

    Why: 0152-release-script design D6.
    """
    path = git.cwd / "pyproject.toml"
    if not path.is_file():
        return []
    text = _text(path)
    section = PROJECT.search(text)
    line = PROJECT_VERSION.search(section[1]) if section else None
    if section is None or line is None:
        return []
    at = section.start(1)
    _put(
        path,
        f'{text[: at + line.start()]}version = "{number}"{text[at + line.end() :]}',
    )
    if not (git.cwd / "uv.lock").is_file():
        return [path.name]
    done = _exec([*UV, "lock", "--offline"], git.cwd, "uv lock")
    if done.returncode != 0:
        raise halt(f"uv lock: {_last(done)}")
    return [path.name, "uv.lock"]


def _json(path: Path) -> dict[str, object]:
    """Return a JSON file's object; one that is no object halts naming it."""
    try:
        data = json.loads(_text(path))
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise halt(f"{path.name}: no JSON object")
    return data


def _dumped(data: dict[str, object]) -> str:
    """Return JSON as npm writes it: two spaces, a newline at the end."""
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def _package(git: Git, number: str) -> list[str]:
    """Set `package.json`'s version and its lock's own; return the files bumped.

    A lock of another shape halts naming it. Why: 0152-release-script design D6.
    """
    path = git.cwd / "package.json"
    if not path.is_file():
        return []
    package = _json(path)
    lock_path = git.cwd / "package-lock.json"
    lock = _json(lock_path) if lock_path.is_file() else None
    if lock is not None:
        packages = lock.get("packages")
        root = packages.get("") if isinstance(packages, dict) else None
        level = lock.get("lockfileVersion")
        if (
            type(level) is not int
            or "version" not in lock
            or not isinstance(root, dict)
        ):
            raise halt(f"{lock_path.name}: a lock of another shape")
        lock["version"] = root["version"] = number
    package["version"] = number
    _put(path, _dumped(package))
    if lock is None:
        return [path.name]
    _put(lock_path, _dumped(lock))
    return [path.name, lock_path.name]


def _metrics(git: Git, change: str, default: str, version: str, gate: str) -> list[str]:
    """Collect the change's data file; return its path, none with no catalogue.

    A data file of another version halts. Why: 0152-release-script design D7.
    """
    if not (git.cwd / "metrics" / "catalogue.toml").is_file():
        _ok("metrics: none — no catalogue")
        return []
    out = f"metrics/changes/{change}.json"
    base = git.out("merge-base", default, "HEAD").strip()
    argv = [sys.executable, str(METRICS), "collect", "--change", change]
    argv += ["--base", base, "--out", out, "--value", f"gate-seconds={gate}"]
    done = _exec(
        [*argv, "--model", "unidentified"], git.cwd, "metrics.py", GATE_SECONDS
    )
    if done.returncode != 0:
        raise halt(f"metrics: {_last(done)}")
    try:
        found = json.loads(_text(git.cwd / out)).get("version")
    except (ValueError, AttributeError):
        raise cannot(f"{out} holds no JSON object") from None
    if found != version:
        raise halt(f"metrics: {out} says version {found}, not {version}")
    _ok(f"metrics · {out}")
    return [out]


class Cards(NamedTuple):
    """What the card step did: the ids it wrote and took out, and its staged paths."""

    wrote: list[str]
    took: list[str]
    paths: list[str]


def _old(primary: Path) -> dict[str, str]:
    """Return the old file's cards by id; one that cannot be read halts.

    Why: 0167-factory-folder design D5, D6.
    """
    try:
        return mflib.debtfile.old_cards(primary)
    except mflib.debtfile.Unreadable as unread:
        raise halt(f"debt: {unread.reason}") from None


def _held(git: Git) -> set[str]:
    """Return the ids of the cards `HEAD` holds in its debt folder."""
    rel = mflib.layout.debt_rel()
    listing = git.out("ls-tree", "-r", "-z", "--name-only", "HEAD", rel)
    return mflib.debtfile.named(listing)


def _deleted(git: Git, default: str) -> set[str]:
    """Return the ids of the card files the default branch held and no longer holds."""
    named = mflib.debtfile.named
    rel = f"{mflib.layout.debt_rel()}/"
    listed = ("log", "--format=", "--name-only", "-z", "--diff-filter=D")
    now = named(git.out("ls-tree", "-r", "-z", "--name-only", default, "--", rel))
    return named(git.out(*listed, default, "--", rel)) - now


def _skip(git: Git, primary: Path, default: str) -> frozenset[str]:
    """Return the writer's skip set: the ids the old file must not bring back.

    Why: 0167-factory-folder design D5.
    """
    rel = f"{mflib.layout.debt_rel()}/"
    listed = ("log", "--format=", "--name-only", "-z", "--diff-filter=A")
    added = git.out(*listed, "HEAD", "--", rel)
    commits = git.out("log", "--format=%P%x00%T", f"{default}..HEAD")
    pairs = (line.split("\0") for line in commits.splitlines())
    branch = {(parents, tree) for parents, tree in pairs if len(parents.split()) == 1}
    taken = mflib.marks.taken_out(mflib.marks.record(primary), branch)
    named = mflib.debtfile.named(added)
    return mflib.debtfile.skip_set(named, _deleted(git, default), taken)


def _cards(git: Git, primary: Path, keys: dict[str, str], default: str) -> Cards:
    """Run the card step: the copy, then the paid and the dropped card files out.

    A `debt:` id with no card is `not found`; a card the default branch deleted goes.
    Why: 0167-factory-folder design D12, D13.
    """
    named = keys["debt"] if "debt" in keys else keys.get("backlog")
    paid = list(dict.fromkeys(_items(named or "")))
    old, held = _old(primary), _held(git)
    dropped = sorted((held & _deleted(git, default)) - set(paid))
    skip = _skip(git, primary, default) | set(paid)
    leaving = [ident for ident in dict.fromkeys([*paid, *dropped]) if ident in held]
    try:
        if bad := mflib.debtfile.folder_cards(git.cwd).bad:
            raise halt(f"debt: {'; '.join(bad)}")
        wrote = mflib.debtfile.copy(git.cwd, old, skip)
        for ident in leaving:
            mflib.debtfile.take_out(git.cwd, ident)
    except mflib.debtfile.Unreadable as unread:
        raise halt(f"debt: {unread.reason}") from None
    except mflib.debtfile.Unwritten as failed:
        raise cannot(f"debt: {failed.reason}") from None
    cleared = [ident for ident in paid if ident in held or ident in old]
    for ident in wrote:
        _ok(f"debt: {ident} copied")
    for ident in paid:
        _ok(f"debt: {ident} " + ("cleared" if ident in cleared else "not found"))
    for ident in dropped:
        _ok(f"debt: {ident} dropped — {default} no longer holds it")
    if not paid:
        _ok("debt: none")
    rel = mflib.layout.debt_rel()
    files = dict.fromkeys([*wrote, *leaving])
    paths = [f"{rel}/{mflib.layout.card_name(ident)}" for ident in files]
    return Cards(wrote, [*dict.fromkeys([*cleared, *dropped])], paths)


def _record(primary: Path, change: str, line: str) -> None:
    """Append a line to the change's `debt.record`; a failure stops, naming the mark.

    Why: 0167-factory-folder design D7.
    """
    try:
        mflib.marks.append(primary, change, mflib.marks.DEBT_RECORD, line)
    except mflib.marks.Unwritten as error:
        said = f"{error.name} could not be written: {error.cause.strerror}"
        raise cannot(said) from None


def _sealed(git: Git, primary: Path, change: str) -> None:
    """Append the sha of the release commit just made to the record."""
    sha = git.out("rev-parse", "HEAD").strip()
    _record(primary, change, mflib.marks.record_sha(sha))


def _committed(
    git: Git,
    primary: Path,
    paths: list[str],
    change: str,
    tag: str,
    skips: list[str],
    cards: Cards,
) -> None:
    """Stage by name, gate fresh, record and commit once; an unjudged tree halts.

    Why: 0152-release-script design D7; 0167-factory-folder design D7.
    """
    git.out("add", "--", *paths)
    _gate(git, fresh=True)
    unstaged = [
        path for path in git.out("diff", "--name-only", "-z").split("\0") if path
    ]
    if unstaged:
        raise halt(f"tree: {unstaged[0]} changed after staging — nothing is committed")
    left = git.out("ls-files", "--others", "--exclude-standard", "-z").split("\0")
    if untracked := [path for path in left if path]:
        raise halt(f"tree: {untracked[0]} is untracked — nothing is committed")
    body = "".join(f"{line}\n" for line in skips)
    subject = mflib.commits.release(tag)
    message = f"{subject}\n\n" + (f"{body}\n" if body else "")
    parent, tree = git.out("rev-parse", "HEAD").strip(), git.out("write-tree").strip()
    wrote, took = cards.wrote, cards.took
    _record(
        primary, change, mflib.marks.record_commit("release", parent, tree, wrote, took)
    )
    trailer = mflib.commits.trailer(mflib.commits.CHANGE, change)
    git.out("commit", "-q", "-m", f"{message}{trailer}")
    _sealed(git, primary, change)
    if dirty := git.out("status", "--porcelain"):
        raise halt(f"tree: dirty after the commit — {dirty.splitlines()[0].strip()}")
    _ok(f"commit · {subject}")


def _resumed(git: Git, tag: str, origin: Origin) -> None:
    """Gate the release commit's tree, then tag it.

    Why: 0152-release-script design D8 and D9.
    """
    _ok(f"resume · {tag}: every step before the tag is done")
    if dirty := _dirty(git):
        raise halt(f"tree: dirty at {dirty[0]}")
    _gate(git)
    at = _tag_commit(git, tag)
    if at not in (None, git.out("rev-parse", "HEAD").strip()):
        _own(git, tag, at, origin)
    _tag_at(git, tag, at)


def _cut(
    git: Git, primary: Path, change: str, keys: dict[str, str], origin: Origin
) -> None:
    """Archive, move the cards, cut the changelog, bump, gate, commit once and tag.

    Why: 0152-release-script design D5, D6, D7 and D9; 0167-factory-folder design D12.
    """
    tag, version, gate = keys["tag"], keys["version"], keys["gate"]
    if (at := _tag_commit(git, tag)) is not None:
        _own(git, tag, at, origin)
    workers = _workers(git)
    archived = _archive(git, change, version)
    proposal = git.cwd / archived / "proposal.md"
    cards = _cards(git, primary, _front(_text(proposal)), origin.default)
    _changelog(git, tag, int(gate), _ci(git, origin.default))
    number = tag.removeprefix("v")
    bumped = _pyproject(git, number) + _package(git, number)
    _ok("version file · " + ", ".join(bumped) if bumped else "version file: none")
    data = _metrics(git, change, origin.default, version, gate)
    moved = f"openspec/changes/{change}/"
    kept = [path for path in workers if not path.startswith(moved)]
    paths = [*dict.fromkeys([*kept, archived, "CHANGELOG.md", *bumped, *data])]
    paths += cards.paths
    _committed(git, primary, paths, change, tag, _skips(primary, change), cards)
    _tag_at(git, tag, at)


def finish(cwd: Path, change: str, run: bool, given: str | None = None) -> str:
    """Archive, cut the changelog, bump, gate, commit once and tag; pay the cards.

    At a release commit, resume at the tag. Why: 0152-release-script design D4…D9.
    """
    git, primary = _opened(cwd, change, run)
    origin = Origin(git, default_branch(git), given)
    if keys := _released(git, primary, change):
        _resumed(git, keys["tag"], origin)
    else:
        keys = _mark(primary, change, git.out("rev-parse", "HEAD").strip())
        _cut(git, primary, change, keys, origin)
    tag = keys["tag"]
    flag = mflib.layout.change_dir(primary, change) / mflib.marks.RELEASE_FLAG
    if mflib.marks.present(primary, change, mflib.marks.RELEASE_FLAG):
        raise halt(
            f"{flag.relative_to(primary)} stands — read the prose it names, then merge"
        )
    return f"release: ok — {tag} committed and tagged"


def _old_file(git: Git, primary: Path, default: str) -> tuple[list[Path], str]:
    """Return the old debt files standing, and why they stay, "" when none need to.

    Why: 0167-factory-folder design D12.
    """
    names = (mflib.layout.debt_file(primary), mflib.layout.backlog_file(primary))
    standing = [path for path in names if os.path.lexists(path)]
    if not standing:
        return [], ""
    try:
        old = mflib.debtfile.old_cards(primary)
    except mflib.debtfile.Unreadable as unread:
        return standing, unread.reason
    accounted = _held(git) | _skip(git, primary, default)
    left = [ident for ident in old if ident not in accounted]
    return standing, (
        f"{', '.join(left)} on no card file, taken out by no record" if left else ""
    )


def _take_old(primary: Path, standing: list[Path], kept: str) -> None:
    """Take out the old debt files `_old_file` found, or say why they stay."""
    if kept:
        _ok(f"old debt file · kept — {kept}")
        return
    for path in standing:
        try:
            path.unlink()
        except OSError as error:
            where = path.relative_to(primary)
            raise cannot(f"{where} cannot be removed: {error.strerror}") from None
        _ok(f"old debt file · {path.relative_to(primary)} taken out")


def merge(cwd: Path, change: str, run: bool, _given: str | None = None) -> str:
    """Merge the tagged release commit into the default branch, in the primary.

    Why: 0152-release-script design D11.
    """
    git, primary = _opened(cwd, change, run)
    keys = _released(git, primary, change)
    if keys is None:
        raise halt(f"merge: HEAD is no release commit — run release.py finish {change}")
    tag = keys["tag"]
    if _tag_commit(git, tag) != git.out("rev-parse", "HEAD").strip():
        raise halt(f"merge: {tag} is not on HEAD — run release.py finish {change}")
    _ok(f"tag · {tag} is on HEAD")
    flag = mflib.layout.change_dir(primary, change) / mflib.marks.RELEASE_FLAG
    if mflib.marks.present(primary, change, mflib.marks.RELEASE_FLAG):
        raise halt(
            f"{flag.relative_to(primary)} stands — read the prose it names, then merge"
        )
    _ok("flag · none")
    default = default_branch(git)
    if not git.ok("merge-base", "--is-ancestor", default, "HEAD"):
        raise halt(
            f"base: {default} moved past HEAD — run /mf-release {change} again:"
            " its pre drops the release"
        )
    _ok(f"base · {default} is an ancestor of HEAD")
    branch = git.out("branch", "--show-current").strip()
    there = Git(primary, run)
    if dirty := there.out("status", "--porcelain"):
        raise halt(f"primary: dirty — {dirty.splitlines()[0].strip()}")
    _ok("primary · clean")
    if primary == git.cwd:
        there.out("switch", "-q", default)
    elif (on := there.out("branch", "--show-current").strip()) != default:
        raise halt(f"primary: on {on or 'no branch'}, not {default}")
    standing, kept = _old_file(git, primary, default)
    trailer = mflib.commits.trailer(mflib.commits.CHANGE, change)
    message = ("-m", f"Merge branch '{branch}'", "-m", trailer)
    there.out("merge", "-q", "--no-ff", *message, branch)
    if not there.ok("diff", "--quiet", branch, default):
        raise halt(f"merge: {default}'s tree is not {branch}'s")
    _ok(f"trees · {default} equals {branch}")
    _take_old(primary, standing, kept)
    return f"release: ok — {branch} merged into {default}"


def main(argv: list[str] | None = None) -> int:
    """Run one subcommand; return 0 for ok, 1 for a halt, 2 for a script that cannot."""
    parser = argparse.ArgumentParser(
        description="Check and cut a release by fixed rules."
    )
    commands = parser.add_subparsers(dest="command", required=True)
    steps = {"pre": pre, "finish": finish, "merge": merge}
    helps = {
        "pre": "check the preconditions, print the tag",
        "finish": "archive, cut the changelog, gate, commit and tag",
        "merge": "merge the tagged release into the default branch",
    }
    for name, said in helps.items():
        step = commands.add_parser(name, help=said)
        step.add_argument("change", metavar="change-id")
        step.add_argument(
            "--run", action="store_true", help="a run of mf-ship: restore, unsigned git"
        )
        step.add_argument(
            "--origin",
            choices=("held", "free"),
            help="whether origin holds the release's tag or commit; by hand, read",
        )
    commands.add_parser(
        "findings", help="print a findings file's verdict"
    ).add_argument("file", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "findings":
            print(findings(args.file))
        else:
            print(steps[args.command](Path.cwd(), args.change, args.run, args.origin))
    except Stop as stop:
        print(stop)
        return stop.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
