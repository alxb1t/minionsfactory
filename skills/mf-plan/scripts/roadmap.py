# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Print the line's next version: the first roadmap row the archive does not hold.

    roadmap.py next [--ref <rev>]

Why: 0181-autonomous-plan design D25 and D26.
"""

import argparse
import re
import subprocess
import sys
from pathlib import Path
from typing import NamedTuple

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.layout
import mflib.line

TIMEOUT_SECONDS = 60
ROADMAP = f"{mflib.layout.refactoring_rel()}/roadmap.md"
ARCHIVE = "openspec/changes/archive"
HEADER = ["#", "slug", "bump", "what", "draft"]
DRAFT = re.compile(r"`([^`]+)`")
NO_DRAFT = "—"


class Refused(Exception):
    """A roadmap or a revision the script cannot read."""


class Row(NamedTuple):
    """One roadmap row: its slug, bump, what and the draft it names, if any."""

    slug: str
    bump: str
    what: str
    draft: str | None


def git(*args: str) -> str:
    """Return git's output; raise `Refused` with its message when it fails."""
    try:
        done = subprocess.run(
            ["git", *args],
            capture_output=True,
            text=True,
            check=True,
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.CalledProcessError as error:
        raise Refused(error.stderr.strip()) from error
    except (OSError, subprocess.SubprocessError) as error:
        raise Refused(f"cannot run git: {error}") from error
    return done.stdout


def cells(line: str) -> list[str]:
    """Return a table line's cells, trimmed.

    e.g. "| a | b |" → ["a", "b"]
    """
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def row_of(line: str) -> Row | None:
    """Return the row a table line holds, or None when it is out of shape.

    e.g. "| 8 | git-runner | minor | one runner | — |" → Row("git-runner", "minor", …)
    """
    parts = cells(line)
    if len(parts) != len(HEADER):
        return None
    _, slug, bump, what, draft = parts
    held = DRAFT.fullmatch(draft)
    if (
        mflib.line.SLUG.fullmatch(slug)
        and bump in mflib.line.BUMPS
        and what
        and (held or draft == NO_DRAFT)
    ):
        return Row(slug, bump, what, held[1] if held else None)
    return None


def rows(text: str) -> list[Row]:
    """Return the roadmap's rows in order; raise `Refused` on a table out of shape."""
    table = [line for line in text.splitlines() if line.startswith("|")]
    if not table or cells(table[0]) != HEADER:
        raise Refused(f"{ROADMAP} has no table headed {' · '.join(HEADER)}")
    found = []
    for line in table[2:]:
        if (row := row_of(line)) is None:
            raise Refused(f"{ROADMAP} has a row out of shape: {line}")
        found.append(row)
    return found


def archived(ref: str) -> list[str]:
    """Return the folder names of the archive at `ref`; none where it stands not.

    e.g. "0083-plan-queues" for `openspec/changes/archive/0083-plan-queues`
    """
    try:
        listing = git("ls-tree", "--full-tree", "-z", "--name-only", f"{ref}:{ARCHIVE}")
    except Refused:
        listing = ""
    return [name for name in listing.split("\0") if name]


def open_versions() -> list[str]:
    """Return the last part of each branch name, local and remote: a version open.

    e.g. "0183-brief" for `refs/heads/0183-brief`
    """
    refs = git("for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes")
    return [Path(name).name for name in refs.splitlines() if name]


def done(slug: str, names: list[str]) -> bool:
    """Return whether `names` hold `<digits>-<slug>`, the slug whole: archived or open.

    e.g. "queues", ["0083-plan-queues"] → False
    """
    return any(re.fullmatch(rf"\d+-{slug}", name) for name in names)


def next_row(ref: str) -> str:
    """Return the first row not archived at `ref` nor on a branch, as a line, or `done`.

    e.g. "brief minor · the brief's one schema · draft docs/refactoring/drafts/b.md"
    """
    if ref.startswith("-"):
        raise Refused(f"{ref} is no revision")
    table = rows(git("show", f"{ref}:{ROADMAP}"))
    names = archived(ref) + open_versions()
    for row in table:
        if not done(row.slug, names):
            text = f"{row.slug} {row.bump} · {row.what}"
            return f"{text} · draft {row.draft}" if row.draft else text
    return "done"


def main(argv: list[str] | None = None) -> int:
    """Print the next row; return the exit code, 2 when the roadmap is refused."""
    parser = argparse.ArgumentParser(description="Read the line's roadmap.")
    commands = parser.add_subparsers(dest="command", required=True)
    following = commands.add_parser("next", help="print the first row not archived")
    following.add_argument("--ref", default="HEAD", help="the revision to read")
    args = parser.parse_args(argv)
    try:
        print(next_row(args.ref))
    except Refused as error:
        print(f"roadmap: refused — {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
