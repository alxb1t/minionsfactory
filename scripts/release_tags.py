# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Tag on `origin` each release `HEAD` holds that `origin` lists no tag for.

Exit 0 nothing failed · 1 a tag failed · 2 `origin` or `HEAD` unreadable.
Why: 0176-cloud-tag design D3.
"""

import argparse
import base64
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills"))
import mflib.judged
import mflib.releases

TIMEOUT = 120
BOT = ("-c", "user.name=github-actions[bot]")
BOT_MAIL = ("-c", "user.email=41898282+github-actions[bot]@users.noreply.github.com")
# why: kind, the object a tag peels to, then its message; 0176-cloud-tag design D3
LOCAL_TAG = "%(objecttype)%09%(*objectname)%09%(contents)"
EXTRAHEADER = "http.https://github.com/.extraheader"


class Failed(Exception):
    """Say a tag could not be made or pushed; the message is the reason."""


def run(
    args: list[str], env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Return the ended `git args` in the current directory, under `env` when given.

    A git that cannot start or does not end in `TIMEOUT` seconds exits 127.
    """
    argv = ["git", *args]
    try:
        return subprocess.run(
            argv,
            capture_output=True,
            text=True,
            errors="replace",
            env=env,
            timeout=TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return subprocess.CompletedProcess(argv, 127, "", str(error))


def _git(args: list[str]) -> tuple[int, str]:
    """Return the exit code and output of `git args`, the runner `held` takes."""
    done = run(args)
    return done.returncode, done.stdout


def _why(done: subprocess.CompletedProcess[str]) -> str:
    """Return the last line git printed to stderr, or its exit code for none."""
    return (done.stderr.strip().splitlines() or [f"exit {done.returncode}"])[-1]


def origin_env(token: str | None) -> dict[str, str]:
    """Return the environment for a call that reaches `origin`, `token` laid over it.

    The token travels as git's config key, in no argument and in no file.
    Why: 0176-cloud-tag design D4.
    """
    env = dict(os.environ)
    if token:
        secret = base64.b64encode(f"x-access-token:{token}".encode()).decode()
        env |= {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": EXTRAHEADER,
            "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {secret}",
        }
    return env


def tag_and_push(tag: str, commit: str, env: dict[str, str]) -> str:
    """Make `tag` on `commit` where none stands and push it; return the report line.

    A local tag that is no annotated `tag` on `commit` is kept, unpushed; a tag
    git cannot make or push raises `Failed`. Why: 0176-cloud-tag design D3.
    """
    local = run(["for-each-ref", f"--format={LOCAL_TAG}", f"refs/tags/{tag}"]).stdout
    if not local:
        made = run([*BOT, *BOT_MAIL, "tag", "-a", "-m", tag, tag, commit])
        if made.returncode:
            raise Failed(f"git tag: {_why(made)}")
    else:
        kind, peeled, message = local.split("\t", 2)
        if (kind, peeled, message.strip()) != ("tag", commit, tag):
            return (
                f"release_tags: kept {tag} — "
                "a local tag is not the release's annotated tag"
            )
    pushed = run(["push", "origin", f"refs/tags/{tag}:refs/tags/{tag}"], env)
    if pushed.returncode:
        raise Failed(f"git push: {_why(pushed)}")
    return f"release_tags: pushed {tag}"


def main(argv: list[str]) -> int:
    """Tag each release `HEAD` holds that `origin` lists no tag for; return the exit.

    A tag that fails stops no other. Why: 0176-cloud-tag design D3.
    """
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    env = origin_env(os.environ.get("GITHUB_TOKEN"))
    listed = run(["ls-remote", "--tags", "--refs", "origin"], env)
    if listed.returncode:
        print(f"release_tags: unreadable — origin: {_why(listed)}", flush=True)
        return 2
    try:
        held = mflib.releases.held(_git, "HEAD")
    except mflib.judged.GitFailed as unreadable:
        print(f"release_tags: unreadable — {unreadable}", flush=True)
        return 2
    standing = {line.split("\t")[-1] for line in listed.stdout.splitlines()}
    failed = False
    for tag, commit in held.items():
        if f"refs/tags/{tag}" in standing:
            print(f"release_tags: stands {tag}", flush=True)
            continue
        try:
            print(tag_and_push(tag, commit, env), flush=True)
        except Failed as error:
            print(f"release_tags: failed {tag} — {error}", flush=True)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
