# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Print a conformance count: `trailer`, `minions` or `amends`.

Why: 0030-change-impact design D7.
"""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills"))
import mflib.commits
import mflib.git

TIMEOUT_SECONDS = 600


def _git(root: Path, *args: str) -> str:
    """Return a git command's stdout; a failure raises."""
    try:
        done = mflib.git.run(root, *args, timeout=TIMEOUT_SECONDS)
    except mflib.git.Unavailable as error:
        raise OSError(str(error)) from None
    done.check_returncode()
    return done.stdout


def count(root: Path, kind: str, change: str, base: str, head: str) -> int:
    """Return the `kind` count for the change's commits over `base..head`."""
    span = f"{base}..{head}"
    if kind == "minions":
        return len(_git(root, "ls-files", "--", ".minions").splitlines())
    if kind == "amends":
        subject = mflib.commits.amend(change)
        return _git(root, "log", "--format=%s", span).splitlines().count(subject)
    form = (
        mflib.commits.trailers(mflib.commits.CHANGE, valueonly=True, separator="%x2C")
        + "%x1e"
    )
    trailers = _git(root, "log", form, span).split("\x1e")[:-1]
    return sum(value.strip() != change for value in trailers)


if __name__ == "__main__":
    env = os.environ
    print(
        count(
            Path.cwd(),
            sys.argv[1],
            env["MF_METRICS_CHANGE"],
            env["MF_METRICS_BASE"],
            env["MF_METRICS_HEAD"],
        )
    )
