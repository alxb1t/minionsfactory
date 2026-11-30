# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Print the open cards of the primary checkout's debt, its folder and old file.

A bad entry is named on stderr; a folder or old file that cannot be read is a gap.
Why: 0030-change-impact design D7; 0167-factory-folder design D5 and D6.
"""

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "skills"))
import mflib.debtfile
import mflib.layout

TIMEOUT_SECONDS = 600


def cards(root: Path) -> int:
    """Return the open cards of the primary checkout's pool, 0 when none stands.

    A folder or old file that cannot be read raises `debtfile.Unreadable`; a bad
    entry of the folder is named on stderr.
    """
    common = subprocess.run(
        ["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
        timeout=TIMEOUT_SECONDS,
    ).stdout.strip()
    primary = mflib.layout.primary_of(common)
    found = mflib.debtfile.folder_cards(primary)
    old = mflib.debtfile.old_cards(primary)
    for reason in found.bad:
        print(f"bad entry {reason}", file=sys.stderr)
    return len(mflib.debtfile.pool(found.cards, old))


if __name__ == "__main__":
    try:
        found = cards(Path.cwd())
    except mflib.debtfile.Unreadable as error:
        sys.exit(f"no debt: {error.reason}")
    print(found)
