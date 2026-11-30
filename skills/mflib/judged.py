"""Judge a head, and find a foreign commit to the debt folder, through a caller's git.

The home runs no git: each site passes `git`, its own runner, and this reads the output.
Why: 0167-factory-folder design D8 and D9.
"""

from collections.abc import Callable, Collection
from typing import NamedTuple

from . import layout, marks

# A site's git: the arguments after `git`, to the exit status and the standard output.
type Git = Callable[[list[str]], tuple[int, str]]

_LOG = "--format=%H%x00%P%x00%T"
_PATHS = ["-r", "-z", "--no-renames", "--no-commit-id", "--name-only"]


class GitFailed(Exception):
    """Say a git call the home asked for exited non-zero."""


class Commit(NamedTuple):
    """Hold a commit's sha, its parents' shas and its tree."""

    sha: str
    parents: tuple[str, ...]
    tree: str


def _run(git: Git, args: list[str]) -> str:
    """Return the output of `git args`; a non-zero exit raises `GitFailed`."""
    code, output = git(args)
    if code != 0:
        raise GitFailed(f"git {' '.join(args)} exit {code}")
    return output


def commits(git: Git, span: str) -> list[Commit]:
    """Return the commits of the range `span`, oldest first.

    e.g. "main..HEAD" → [Commit(sha, (parent,), tree), …]
    """
    output = _run(git, ["log", "--reverse", _LOG, span])
    found: list[Commit] = []
    for line in output.splitlines():
        sha, parents, tree = line.split("\0")
        found.append(Commit(sha, tuple(parents.split()), tree))
    return found


def _paths(git: Git, parent: str | None, sha: str) -> set[str]:
    """Return the paths `sha` changes against `parent`, or against nothing for None."""
    args = [
        "diff-tree",
        *_PATHS,
        *(["--root", sha] if parent is None else [parent, sha]),
    ]
    return {path for path in _run(git, args).split("\0") if path}


def _changed(git: Git, commit: Commit) -> set[str]:
    """Return the paths a commit changes: those that differ from every parent.

    A merge's paths are those every parent's call lists. A root commit changes
    all it holds.
    """
    sides = commit.parents or (None,)
    return set.intersection(*(_paths(git, side, commit.sha) for side in sides))


def card_commit(git: Git, commit: Commit, record: str) -> bool:
    """Return whether the commit is the scripts': no merge, recorded, folder alone.

    `record` is `marks.record`'s text; the paths are compared case-exactly.
    """
    if len(commit.parents) != 1:
        return False
    if not marks.scripts_commit(record, commit.sha, commit.parents[0], commit.tree):
        return False
    prefix = f"{layout.debt_rel()}/"
    return all(path.startswith(prefix) for path in _changed(git, commit))


def judged(git: Git, heads: Collection[str], tip: str, record: str) -> bool:
    """Return whether the findings at `heads` judge `tip`, every sha a full one.

    Two heads stay unjudged. The head is `tip`, or its ancestor with each commit past
    it a card commit of the scripts. e.g. findings at a1, recorded card commit b2 → b2
    """
    if len(set(heads)) != 1:
        return False
    head = next(iter(heads))
    if head == tip:
        return True
    code, _ = git(["merge-base", "--is-ancestor", head, tip])
    if code != 0:
        return False
    try:
        return all(card_commit(git, c, record) for c in commits(git, f"{head}..{tip}"))
    except GitFailed:
        return False


def foreign(git: Git, base: str, tip: str, record: str) -> str | None:
    """Return the halt text of the first foreign commit of `base..tip`, else None.

    A commit is foreign when it changes a path under `.factory`, compared case-folded,
    and no script made it; a merge counts by the paths that differ from every parent.
    """
    root = layout.FACTORY.casefold()
    try:
        for commit in commits(git, f"{base}..{tip}"):
            ours = len(commit.parents) == 1 and marks.scripts_commit(
                record, commit.sha, commit.parents[0], commit.tree
            )
            for path in sorted(set() if ours else _changed(git, commit)):
                folded = path.casefold()
                if folded == root or folded.startswith(f"{root}/"):
                    return _halt(commit.sha, path)
    except GitFailed as failed:
        return str(failed)
    return None


def _halt(sha: str, path: str) -> str:
    """Return the halt text for the commit `sha` that changes `path`."""
    return (
        f"commit {sha} changes {path}, and no script made it: only the scripts write"
        f" the debt cards. A person takes the commit off the branch, or makes a merge"
        f" again, taking each card file whole from one parent; a revert does not"
        f" answer it"
    )
