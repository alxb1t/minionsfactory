"""Find the releases a head's first-parent merges hold, through a caller's git.

The home runs no git: each site passes `git`, its own runner, and this reads the output.
Why: 0176-cloud-tag design D2.
"""

import re

from . import judged

_TAG = re.compile(r"v\d+\.\d+\.\d+")
_SUBJECT = "chore(release): "


def _read(git: judged.Git, args: list[str]) -> str:
    """Return the output of `git args`; a non-zero exit raises `GitFailed`."""
    code, output = git(args)
    if code != 0:
        raise judged.GitFailed(f"git {' '.join(args)} exit {code}")
    return output


def held(git: judged.Git, base: str) -> dict[str, str]:
    """Return `{tag: commit}` for each release `base`'s first-parent merges hold.

    A release: a second parent of the merge's tree, subject `chore(release): vX.Y.Z`.
    Why: 0176-cloud-tag design D2.
    """
    merges = _read(git, ["log", "--first-parent", "--merges", "--format=%T %P", base])
    seconds: dict[str, str] = {}
    for line in merges.splitlines():
        tree, *parents = line.split()
        if len(parents) == 2:
            seconds[parents[1]] = tree
    if not seconds:
        return {}
    released = _read(git, ["log", "--no-walk=unsorted", "--format=%H %T %s", *seconds])
    commits: dict[str, str] = {}
    for line in released.splitlines():
        commit, tree, subject = line.split(" ", 2)
        tag = subject.removeprefix(_SUBJECT)
        if tag != subject and _TAG.fullmatch(tag) and seconds[commit] == tree:
            commits.setdefault(tag, commit)
    return commits
