"""Run a local git command through one runner: no hook, no fsmonitor, no lazy fetch.

Why: 0185-git-runner design D1, D4, D11.
"""

import os
import subprocess
from pathlib import Path

from . import line

# A worker can write the common directory, and the conductor runs outside its sandbox.
# These stop a directory's hooks only; the conductor's `CONFIG_PLAIN` stops a `hook.*`
# key's.
NO_HOOKS = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
# The git options of a run: the conductor's sandbox reaches no signer, and no hook runs.
# Why: 0152-release-script design D7; 0167-factory-folder design D11.
RUN_OPTIONS = (
    *("-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"),
    *("-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"),
)


class Unavailable(Exception):
    """Git could not run: it or `cwd` is missing, or it timed out; the text says."""


def run(
    cwd: Path,
    *args: str,
    env: dict[str, str] | None = None,
    timeout: int = line.GIT_TIMEOUT,
    input: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Return a finished git command run in `cwd`, whatever its exit.

    A given `env` is taken whole, else `os.environ`; `GIT_NO_LAZY_FETCH` and
    `GIT_NO_REPLACE_OBJECTS` are set over it. `input` is the command's stdin.
    """
    try:
        return subprocess.run(
            ["git", *NO_HOOKS, *args],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            env={
                **(os.environ if env is None else env),
                "GIT_NO_LAZY_FETCH": "1",
                "GIT_NO_REPLACE_OBJECTS": "1",
            },
            errors="replace",
            input=input,
            timeout=timeout,
        )
    except FileNotFoundError as error:
        if not cwd.is_dir():
            raise Unavailable(f"git {_command(args)}: {error}") from None
        raise Unavailable("git is missing") from None
    except subprocess.TimeoutExpired:
        raise Unavailable(f"git {_command(args)} timed out") from None


def _command(args: tuple[str, ...]) -> str:
    """Return the git command of `args`: the first word that is no `-c` or `-C` option.

    e.g. ("-c", "tag.gpgsign=false", "tag") → "tag"
    """
    words = iter(args)
    for word in words:
        if word in ("-c", "-C"):
            next(words, None)
        else:
            return word
    return ""
