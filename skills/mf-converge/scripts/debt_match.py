# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Write the debt cards on the diff's files to their own file.

    debt_match.py <debt-folder> <old-file> <diff.patch> <debt-cards.md>

Why: 0101-cut-converge-diet design D4; 0167-factory-folder design D5 and D6.
"""

import argparse
import errno
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.debtfile
import mflib.layout
import mflib.statefile


class Stop(Exception):
    """End the run with the reason it prints, and exit 2."""


def _why(error: OSError | ValueError) -> str:
    """Return the reason of an error that stopped a read or write, never empty."""
    if isinstance(error, OSError):
        return str(error.strerror)
    if isinstance(error, UnicodeDecodeError):
        return error.reason
    return str(error)


def _read(path: Path) -> str:
    """Return a file's text; one that cannot be read stops the run."""
    try:
        return path.read_text()
    except (OSError, ValueError) as error:
        raise Stop(f"{path}: {_why(error)}") from error


def write(path: Path, text: str) -> None:
    """Replace `path` with `text` through a staged file; a link is refused."""
    try:
        mflib.debtfile.write(path, text)
    except mflib.statefile.WriteFailed as failed:
        if failed.error.errno == errno.ELOOP:
            raise Stop(f"{path} is a link") from failed
        raise Stop(f"{path}: {failed.error.strerror}") from failed
    except ValueError as error:
        raise Stop(f"{path}: {_why(error)}") from error


def pool(folder: Path, old: Path) -> tuple[dict[str, str], list[str]]:
    """Return the pool by id and the folder's bad entries.

    The folder is a tree's debt folder; an unreadable folder or old file stops the run.
    """
    tree = folder.parent.parent
    if folder != mflib.layout.debt_dir(tree):
        raise Stop(f"{folder}: it is no tree's debt folder")
    try:
        found = mflib.debtfile.folder_cards(tree)
        both = mflib.debtfile.pool(
            found.cards, mflib.debtfile.file_cards(old, str(old))
        )
    except mflib.debtfile.Unreadable as unread:
        raise Stop(unread.reason) from unread
    return both, found.bad


def main(argv: list[str] | None = None) -> int:
    """Write the matched debt cards to their own file; return the exit code."""
    parser = argparse.ArgumentParser(
        description="Write the debt cards on the diff's files to their own file."
    )
    parser.add_argument("folder", type=Path, help="the debt folder")
    parser.add_argument("old", type=Path, help="the old debt file")
    parser.add_argument("patch", type=Path, help="the frozen diff patch")
    parser.add_argument("cards", type=Path, help="the cards file to write")
    args = parser.parse_args(argv)
    try:
        changed = mflib.debtfile.paths(_read(args.patch))
        cards, bad = pool(args.folder, args.old)
        found = [
            card
            for _, card in sorted(cards.items())
            if mflib.debtfile.matched(card, changed)
        ]
        write(args.cards, mflib.debtfile.page(found))
    except Stop as stop:
        print(f"debt: cannot match — {stop}")
        return 2
    for reason in bad:
        print(f"debt: bad entry, read past — {reason}")
    print(f"debt: {len(found)} cards on the diff's files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
