"""Find the releases a head's first-parent merges hold, through a caller's git.

The home runs no git: each site passes `git`, its own runner, and this reads the output.
Why: 0176-cloud-tag design D2.
"""

from . import commits, judged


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
    found: dict[str, str] = {}
    for line in released.splitlines():
        commit, tree, subject = line.split(" ", 2)
        said = commits.RELEASE.fullmatch(subject)
        if said and seconds[commit] == tree:
            found.setdefault(said[1], commit)
    return found
