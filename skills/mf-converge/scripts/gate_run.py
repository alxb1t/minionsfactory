# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Run `make gate`, record a green run by its tree, and reuse the record.

    gate_run.py [--fresh] [--tree <path>]

Why: 0064-lighter-catch-up design D1; 0100-worker-diet design D10.
"""

import argparse
import contextlib
import hashlib
import os
import signal
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.git
import mflib.layout
import mflib.statefile

TIMEOUT_SECONDS = 600
GATE_SECONDS = 3600
CLEARED = ("MAKEFLAGS", "MFLAGS", "MAKELEVEL")


class Stop(Exception):
    """End the run with `code`; the message is what it prints."""

    def __init__(self, code: int, message: str) -> None:
        """Keep the exit code beside the message."""
        super().__init__(message)
        self.code = code


def _run(
    argv: list[str], env: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    """Return a command's result, its output captured; a missing tool stops the run."""
    try:
        return subprocess.run(
            argv, capture_output=True, text=True, env=env, timeout=TIMEOUT_SECONDS
        )
    except FileNotFoundError:
        raise Stop(2, f"gate: cannot run — {argv[0]} is missing") from None


def _make_env() -> dict[str, str]:
    """Return this environment without `VIRTUAL_ENV`, which `uv run --script` sets."""
    return {key: value for key, value in os.environ.items() if key != "VIRTUAL_ENV"}


def _dry_env() -> dict[str, str]:
    """Return `_make_env()` without the make variables a caller's make passes down."""
    return {k: v for k, v in _make_env().items() if k not in CLEARED}


def _git_run(*args: str) -> subprocess.CompletedProcess[str]:
    """Return a finished git command run here; one that cannot run stops with exit 2."""
    try:
        return mflib.git.run(Path(), *args, timeout=TIMEOUT_SECONDS)
    except mflib.git.Unavailable as error:
        raise Stop(2, f"gate: cannot run — {error}") from None


def _git(*args: str) -> str:
    """Return a git command's stdout; a failure stops the run with exit 2."""
    done = _git_run(*args)
    if done.returncode != 0:
        lines = [line for line in done.stderr.splitlines() if line.strip()]
        first = lines[0] if lines else f"exit {done.returncode}"
        raise Stop(2, f"gate: cannot run — git {args[0]} failed: {first}")
    return done.stdout


def records() -> Path:
    """Return `.minions/gate` beside the primary checkout, from any worktree."""
    common = _git("rev-parse", "--path-format=absolute", "--git-common-dir")
    return mflib.layout.gate_dir(mflib.layout.primary_of(common.strip()))


def settled_tree() -> str | None:
    """Return the index's tree when the worktree is settled, else None."""
    if _git_run("diff", "--quiet").returncode != 0:
        return None
    if _git("ls-files", "--others", "--exclude-standard").strip():
        return None
    return _git("write-tree").strip()


def _overrides() -> str:
    """Return the variable overrides a caller's make passes down; the gate keeps them.

    e.g. MAKEFLAGS=" -w -- SKIP=1" → "SKIP=1"
    """
    found: set[str] = set()
    for name in ("MAKEFLAGS", "MFLAGS"):
        words = os.environ.get(name, "").split()
        if "--" in words:
            found.update(words[words.index("--") + 1 :])
    return "\n".join(sorted(found))


def dry_run() -> str:
    """Return the sha256 of `make -n gate`'s output and the inherited overrides.

    A failure stops with its code.
    """
    done = _run(["make", "-n", "gate"], _dry_env())
    if done.returncode != 0:
        sys.stderr.write(done.stderr)
        raise Stop(done.returncode, "gate: cannot run — `make -n gate` failed")
    return hashlib.sha256(f"{done.stdout}\0{_overrides()}".encode()).hexdigest()


def read_record(path: Path) -> dict[str, str]:
    """Return a record's `key: value` lines; a missing, linked or bad file has none.

    e.g. the lines "dry: 9f…", "seconds: 382" → {"dry": "9f…", "seconds": "382"}
    """
    try:
        text = mflib.statefile.read_bytes(path).decode()
    except (OSError, UnicodeDecodeError):
        return {}
    pairs = (line.partition(": ") for line in text.splitlines())
    return {key: value for key, _, value in pairs}


def write_record(path: Path, dry: str, seconds: int) -> str | None:
    """Write the record of a green run, replacing any record of the same tree."""
    if path.parent.is_symlink():
        return ".minions/gate is a link"
    path.parent.mkdir(parents=True, exist_ok=True)
    date = datetime.now(UTC).isoformat(timespec="seconds")
    text = f"dry: {dry}\ndate: {date}\nseconds: {seconds}\n"
    try:
        mflib.statefile.write(path, text)
    except mflib.statefile.WriteFailed as failed:
        if failed.step == "create":
            return f"{path.name}.tmp could not be created"
        return f"{path.name} could not be replaced"
    return None


def gate(fresh: bool) -> int:
    """Reuse a record or run `make gate`; return the exit code."""
    tree, dry = settled_tree(), dry_run()
    if tree is not None and not fresh:
        record = read_record(records() / tree)
        if record.get("dry") == dry:
            seconds, date = record.get("seconds", "?"), record.get("date", "?")
            print(f"gate: reused — {tree} · {seconds}s · {date}")
            return 0
    start = time.monotonic()
    # Its own session: a gate past its limit loses its whole process group.
    child = subprocess.Popen(
        ["make", "gate"],
        env=_make_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
        start_new_session=True,
    )
    try:
        output, _ = child.communicate(timeout=GATE_SECONDS)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(child.pid, signal.SIGKILL)
        output, _ = child.communicate()
        sys.stdout.write(output or "")
        print(f"gate: red — past its limit · {round(time.monotonic() - start)}s")
        return 124
    code = child.returncode
    seconds = round(time.monotonic() - start)
    if code != 0:
        sys.stdout.write(output)
        print(f"gate: red — exit {code} · {seconds}s")
        return code
    # The gate may write the worktree; record only the tree it started and ended on.
    if tree is None or settled_tree() != tree or dry_run() != dry:
        print(f"gate: green — unrecorded, the worktree is not settled · {seconds}s")
        return 0
    if refused := write_record(records() / tree, dry, seconds):
        print(f"gate: green — unrecorded, {refused} · {seconds}s")
        return 0
    print(f"gate: green — {tree} · {seconds}s")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the gate in the current directory or `--tree`; return its exit code."""
    parser = argparse.ArgumentParser(description="Run make gate, or reuse its record.")
    parser.add_argument(
        "--fresh", action="store_true", help="run make gate whatever stands recorded"
    )
    parser.add_argument(
        "--tree", type=Path, help="gate this worktree, not the current directory"
    )
    args = parser.parse_args(argv)
    try:
        if args.tree is not None:
            try:
                os.chdir(args.tree)
            except OSError as error:
                raise Stop(
                    2, f"gate: cannot run — {args.tree}: {error.strerror}"
                ) from None
        return gate(args.fresh)
    except Stop as stop:
        print(stop)
        return stop.code


if __name__ == "__main__":
    sys.exit(main())
