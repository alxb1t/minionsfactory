"""Write and parse the debt: its card folder, old file, pool, cards, lock and write.

The callers find each tree and word each halt. Why: 0139-debt design D2 and D3;
0167-factory-folder design D4, D5 and D13.
"""

import contextlib
import errno
import os
import re
import secrets
import stat
import time
from collections.abc import Collection, Iterable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import NamedTuple

from . import findings, kept, layout, statefile

# A card's title holds a qualified id. Why: 0139-debt design D4, D10.
TITLE = re.compile(r"^- \*\*([0-9]+·[^\s*]+) — ", re.MULTILINE)
PREAMBLE = (
    "# Debt\n\n*Deferred work from converge, one heading per change; a paydown change"
    " lists the ids it closes under `debt:`.*\n"
)
HEADING = "# Debt cards on the diff's files"
DIFF = re.compile(r"^diff --git a/(\S+) b/(\S+)$", re.MULTILINE)
AFFECTS = re.compile(r"^[ \t]+- \*\*What it affects:\*\*(.*)$", re.MULTILINE)
SPAN = re.compile(r"`([^`]+)`")
LINES = re.compile(r":\d+(?:-\d+)?$")
# The lock's poll, in seconds. Why: 0139-debt design D6.
LOCK_POLL = 5
# The lock's entry that holds its holder's token.
OWNER = "owner"
# A card file's name, matched case-exactly. Why: 0167-factory-folder design D4.
CARD_NAME = re.compile(r"[0-9]+-[A-Z]+[0-9]+\.md")
_PHRASES = {errno.ELOOP: "it is a link", errno.EINVAL: "it is not a file"}


class Unreadable(Exception):
    """Say why the debt cannot be read: a link, or a file that is no regular file."""

    def __init__(self, reason: str) -> None:
        """Hold the reason."""
        super().__init__(reason)
        self.reason = reason


class Unwritten(Exception):
    """Say why a card's file cannot be written or taken out; the reason names it."""

    def __init__(self, reason: str) -> None:
        """Hold the reason."""
        super().__init__(reason)
        self.reason = reason


class Held(Exception):
    """Say the lock is held past the wait given."""


class Folder(NamedTuple):
    """Hold a debt folder's cards by id, and its bad entries with their reasons."""

    cards: dict[str, str]
    bad: list[str]


def read(path: Path) -> str:
    """Return the debt's text, "" when missing, a bad byte replaced.

    A link, a folder or a pipe raises `Unreadable`.
    """
    try:
        return statefile.read(path)
    except FileNotFoundError:
        return ""
    except OSError as error:
        link = error.errno == errno.ELOOP
        raise Unreadable("it is a link" if link else str(error.strerror)) from error


def ids(text: str, change: str | None = None) -> list[str]:
    """Return each title's id, of the whole text or of the section `## <change>`.

    e.g. "- **0016·R5 — a title**" → ["0016·R5"]
    """
    if change is None:
        return TITLE.findall(text)
    found: list[str] = []
    inside = False
    for line in re.split(r"\r?\n", text):
        if line.startswith("## "):
            inside = _heads(line, change)
        elif inside and (card := TITLE.match(line)):
            found.append(card[1])
    return found


def count(text: str, change: str | None = None) -> int:
    """Return how many cards the text holds, or the section `## <change>` holds."""
    return len(ids(text, change))


def _heads(line: str, change: str) -> bool:
    """Return whether the line is `## <change>`, trailing blanks forgiven."""
    return line.rstrip() == f"## {change}"


def blocks(text: str) -> list[str]:
    """Return each card of a qualified id: its title and its indented lines.

    The extent is `findings.cards`'s, a blank line not ending it.
    Why: 0139-debt design D4.
    """
    return [
        "\n".join(card.lines) + "\n"
        for card in findings.cards(text, "")
        if TITLE.match(card.lines[0])
    ]


def card_id(block: str) -> str:
    """Return the id a card's title opens with, or "".

    e.g. "- **0113·S4 — a title**" → "0113·S4"
    """
    found = TITLE.match(block)
    return found[1] if found else ""


def paths(patch: str) -> set[str]:
    """Return both sides' paths of each `diff --git` line.

    e.g. "diff --git a/old.md b/new.md" → {"old.md", "new.md"}
    """
    return {side for pair in DIFF.findall(patch) for side in pair}


def matched(block: str, changed: set[str]) -> bool:
    """Return whether a backticked span of the card's `What it affects` names a path.

    e.g. "`src/a.py:12`" and {"src/a.py"} → True
    """
    affects = AFFECTS.search(block)
    spans = SPAN.findall(affects[1]) if affects else []
    return any(LINES.sub("", span) in changed for span in spans)


def page(found: list[str]) -> str:
    """Return the cards file: its heading, a blank line, then the cards or `None.`."""
    return f"{HEADING}\n\n{''.join(found) or 'None.\n'}"


def filed(text: str, change: str, cards: list[str]) -> str:
    """Return the debt with `cards` at the end of `## <change>`, made if missing.

    The heading is found as `ids` reads it. Why: 0139-debt design D4.
    """
    if not cards:
        return text
    lines = [line if line.endswith("\n") else f"{line}\n" for line in text.splitlines()]
    heads = (i for i, line in enumerate(lines) if _heads(line, change))
    if (found := next(heads, None)) is None:
        return f"{''.join(lines).rstrip()}\n\n## {change}\n\n{''.join(cards)}"
    at = found + 1
    end = _section_end(lines, at)
    while end > at and not lines[end - 1].strip():
        end -= 1
    gap = ["\n"] if end < len(lines) and lines[end].startswith("## ") else []
    return "".join([*lines[:end], *cards, *gap, *lines[end:]])


def _section_end(lines: list[str], at: int) -> int:
    """Return the index of the first `## ` heading at or past `at`, else the end."""
    return next(
        (i for i in range(at, len(lines)) if lines[i].startswith("## ")), len(lines)
    )


def unfiled(text: str, ident: str) -> str:
    """Return the debt without the card `ident`, and its heading when left empty.

    The card's extent is `findings.cards`'s, blanks inside it included.
    """
    lines = text.splitlines(keepends=True)
    start = next(
        i for i, line in enumerate(lines) if line.startswith(f"- **{ident} — ")
    )
    card = next(c for c in findings.cards(text, "") if c.id == ident)
    del lines[start : start + len(card.lines)]
    tops = [i for i in range(start) if lines[i].startswith("## ")]
    if tops and not "".join(lines[tops[-1] + 1 : _section_end(lines, start)]).strip():
        del lines[tops[-1] : _section_end(lines, start)]
    return "".join(lines)


def clear(text: str, ids: list[str]) -> str:
    """Return the debt without each card of `ids`, in order; an unknown id raises.

    Why: 0139-debt design D12.
    """
    for ident in ids:
        text = unfiled(text, ident)
    return text


def spoiled(
    number: str, index: int, role: str, why: str, round_: int, change: str, where: str
) -> str:
    """Return the debt card of a role's findings file malformed after its rewrite.

    `where` is the file's path as the card names it.
    """
    return (
        f"- **{number}·M{index} — {role}'s findings file was malformed"
        " after a rewrite**\n"
        "  - **Why it's a problem:** converge read the role as clean at HEAD with"
        " no card, so a finding in the file went unjudged.\n"
        "  - **When you'd hit it:** the release reads the file's own verdict.\n"
        f"  - **What it affects:** `{where}`.\n"
        f"  - **Evidence:** {why} · read.\n"
        "  - **Verdict:** confirmed.\n"
        "  - **Priority:** medium · conformance · maintainability — the role's"
        " verdict this run is the script's, not its checker's.\n"
        f"  - **Round:** {round_}\n"
        "  - **Fix:** rewrite the file to the findings file contract, then converge"
        " again · size: a design change.\n"
        "  - **Amend:** no\n"
        f"  - **Trigger:** the release of {change}.\n"
        f"  - **Still true?** read `{where}` against the contract.\n"
        "  - **Related:** none.\n"
        "  - **Status:** open\n"
    )


def qualify(lines: list[str], ident: str, qualified: str) -> str:
    r"""Return a card's lines, each ended by a newline, its title's id replaced.

    e.g. ["- **R2 — a title**"], "R2", "0001·R2" → "- **0001·R2 — a title**\n"
    """
    title = lines[0].replace(f"- **{ident} — ", f"- **{qualified} — ")
    return "".join(f"{line}\n" for line in [title, *lines[1:]])


class Holder:
    """Hold a taken lock's path and its holder's token."""

    def __init__(self, path: Path, token: str) -> None:
        """Hold the lock's path and the token written in it."""
        self.path = path
        self.token = token

    def holds(self) -> bool:
        """Return whether the lock's `owner` still holds this token."""
        try:
            return statefile.read(self.path / OWNER) == self.token
        except OSError:
            return False

    def renew(self) -> None:
        """Set the lock's time to now, while it holds this token."""
        if self.holds():
            with contextlib.suppress(OSError):
                os.utime(self.path)

    def release(self) -> None:
        """Remove the lock, `owner` first, while it holds this token; else leave it."""
        if self.holds():
            with contextlib.suppress(OSError):
                (self.path / OWNER).unlink()
                self.path.rmdir()


def _owned(path: Path) -> Holder:
    """Write a fresh token in the lock just made; a failed write removes the lock."""
    token = secrets.token_hex(16)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        with os.fdopen(os.open(path / OWNER, flags, 0o600), "w") as file:
            file.write(token)
    except OSError:
        with contextlib.suppress(OSError):
            (path / OWNER).unlink(missing_ok=True)
            path.rmdir()
        raise
    return Holder(path, token)


@contextmanager
def lock(path: Path, wait: int = 0) -> Iterator[Holder]:
    """Hold the lock `path`, made by `mkdir`, while the body runs; release it after.

    A held lock is polled every `LOCK_POLL` seconds up to `wait`, then raises `Held`.
    Why: 0139-debt design D6.
    """
    waited = 0
    while True:
        try:
            path.mkdir()
            break
        except FileExistsError:
            if waited >= wait:
                raise Held from None
            time.sleep(LOCK_POLL)
            waited += LOCK_POLL
    holder = _owned(path)
    try:
        yield holder
    finally:
        holder.release()


def break_stale(path: Path, limit: int) -> int | None:
    """Remove the lock `path` older than `limit` seconds, `owner` first; return its age.

    A lock younger, holding any other entry, or no folder stays.
    Why: 0139-debt design D6.
    """
    try:
        status = path.lstat()
        if not stat.S_ISDIR(status.st_mode):
            return None
        age = round(time.time() - status.st_mtime)
        if age <= limit or set(os.listdir(path)) - {OWNER}:
            return None
        (path / OWNER).unlink(missing_ok=True)
        path.rmdir()
    except OSError:
        return None
    return age


def write(path: Path, text: str, folder: int | None = None) -> None:
    """Replace `path` with `text` through a staged file; a link is refused.

    A failure raises `statefile.WriteFailed`.
    """
    statefile.write(path, text, refuse_link=True, folder=folder)


def _why(error: OSError | ValueError, where: str) -> str:
    """Return why `error` stopped a read or write at `where`, naming it.

    e.g. a link at "a.md" → "a.md: it is a link"
    """
    if isinstance(error, ValueError):
        return f"{where}: {error}"
    return f"{where}: {_PHRASES.get(error.errno, str(error.strerror))}"


def _part(error: OSError | ValueError) -> str:
    """Return what a failed open of the folder names: its `.factory` part, else it."""
    named = layout.FACTORY if getattr(error, "filename", None) == layout.FACTORY else ""
    return named or layout.debt_rel()


def _text(name: Path | str, folder: int | None, bound: int, where: str) -> str:
    """Return a file's text, read through one descriptor and no link, strict UTF-8.

    A link, a file that is no regular file, one over `bound` bytes or one not UTF-8
    raises `Unreadable` naming `where`.
    """
    try:
        data = statefile.read_bytes(name, folder=folder, limit=bound + 1)
    except (OSError, ValueError) as error:
        raise Unreadable(_why(error, where)) from error
    if len(data) > bound:
        raise Unreadable(f"{where}: it is over {bound} bytes")
    try:
        return data.decode()
    except UnicodeDecodeError:
        raise Unreadable(f"{where}: it is not UTF-8") from None


def folder_cards(tree: Path) -> Folder:
    """Return the cards of the tree's debt folder by id, and its bad entries.

    A dot name is passed by; a bad name or card is an entry naming its path.
    A missing folder holds none; an unopenable one raises `Unreadable`. Why: design D4.
    """
    where = layout.debt_rel()
    try:
        fd = statefile.open_folder(tree, layout.FACTORY, layout.DEBT)
    except FileNotFoundError:
        return Folder({}, [])
    except (OSError, ValueError) as error:
        raise Unreadable(_why(error, _part(error))) from error
    cards: dict[str, str] = {}
    bad: list[str] = []
    try:
        for name in sorted(os.listdir(fd)):
            if name.startswith("."):
                continue
            path = f"{where}/{name}"
            try:
                if not CARD_NAME.fullmatch(name):
                    raise Unreadable(f"{path}: it is not a card's name")
                cards[layout.card_ident(name)] = _text(name, fd, kept.BOUND, path)
            except Unreadable as unread:
                bad.append(unread.reason)
    except OSError as error:
        raise Unreadable(_why(error, where)) from error
    finally:
        os.close(fd)
    return Folder(cards, bad)


def _stands(path: Path, where: str) -> bool:
    """Return whether anything stands at `path`, a link not followed.

    An error other than a missing name raises `Unreadable` naming `where`.
    """
    try:
        os.lstat(path)
    except FileNotFoundError:
        return False
    except (OSError, ValueError) as error:
        raise Unreadable(_why(error, where)) from error
    return True


def _by_id(text: str) -> dict[str, str]:
    """Return each card of `text` by its id, the first of an id winning."""
    found: dict[str, str] = {}
    for block in blocks(text):
        found.setdefault(card_id(block), block)
    return found


def old_cards(primary: Path) -> dict[str, str]:
    """Return the old file's cards by id: `debt.md`, else `backlog.md`, of `.minions`.

    It is read as a card is, under `kept.REPOS_BOUND`; none standing holds no card.
    A bad file, or both names standing, raises `Unreadable` naming it. Why: design D5.
    """
    names = {
        path: str(path.relative_to(primary))
        for path in (layout.debt_file(primary), layout.backlog_file(primary))
    }
    held = [path for path, where in names.items() if _stands(path, where)]
    if len(held) == len(names):
        raise Unreadable(f"{' and '.join(names.values())} both stand")
    if not held:
        return {}
    return _by_id(_text(held[0], None, kept.REPOS_BOUND, names[held[0]]))


def pool(
    folder: Mapping[str, str],
    old: Mapping[str, str],
    skip: Collection[str] = frozenset(),
) -> dict[str, str]:
    """Return the cards of the folder and the old file by id, the folder's text winning.

    A writer passes its skip set: the old file's card counts only for an id outside it.
    """
    return {
        **{ident: text for ident, text in old.items() if ident not in skip},
        **folder,
    }


def skip_set(
    added: Iterable[str], deleted: Iterable[str], taken: Iterable[str]
) -> frozenset[str]:
    """Return a writer's skip set: the ids the old file must not bring back.

    They are the ids the branch's history added under the folder, those the default
    branch held and deleted, and those a record names as taken out.
    """
    return frozenset((*added, *deleted, *taken))


def change_cards(cards: Mapping[str, str], change: str) -> dict[str, str]:
    """Return the cards whose id's number, before the middle dot, is the change's.

    e.g. {"0162·S3": …, "0157·S2": …}, "0162-todo" → {"0162·S3": …}
    """
    number = change.partition("-")[0]
    return {i: t for i, t in cards.items() if i.partition("·")[0] == number}


def write_card(tree: Path, ident: str, text: str) -> bool:
    """Write the card `ident`'s file once, LF and UTF-8; a name that stands is left.

    Return whether the file was written. A failure raises `Unwritten` naming the file.
    """
    name = layout.card_name(ident)
    where = f"{layout.debt_rel()}/{name}"
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW
    try:
        data = text.encode()
    except ValueError as error:
        raise Unwritten(_why(error, where)) from error
    try:
        try:
            fd = statefile.open_folder(tree, layout.FACTORY, layout.DEBT)
        except FileNotFoundError:
            fd = statefile.folder(tree, layout.FACTORY, layout.DEBT)
    except (OSError, ValueError) as error:
        raise Unwritten(_why(error, _part(error))) from error
    try:
        with os.fdopen(os.open(name, flags, 0o644, dir_fd=fd), "wb") as file:
            file.write(data)
    except FileExistsError:
        return False
    except (OSError, ValueError) as error:
        raise Unwritten(_why(error, where)) from error
    finally:
        os.close(fd)
    return True


def take_out(tree: Path, ident: str) -> bool:
    """Delete the card `ident`'s file by its name; return whether one stood.

    A failure raises `Unwritten` naming the file.
    """
    name = layout.card_name(ident)
    where = f"{layout.debt_rel()}/{name}"
    try:
        fd = statefile.open_folder(tree, layout.FACTORY, layout.DEBT)
    except FileNotFoundError:
        return False
    except (OSError, ValueError) as error:
        raise Unwritten(_why(error, _part(error))) from error
    try:
        os.unlink(name, dir_fd=fd)
    except FileNotFoundError:
        return False
    except (OSError, ValueError) as error:
        raise Unwritten(_why(error, where)) from error
    finally:
        os.close(fd)
    return True


def copy(tree: Path, old: Mapping[str, str], skip: Collection[str]) -> list[str]:
    """Write the old file's cards no file of the tree holds and `skip` does not name.

    Each is written once; return their ids in the old file's order.
    Why: 0167-factory-folder design D13.
    """
    held = folder_cards(tree).cards
    return [
        ident
        for ident, text in old.items()
        if ident not in held and ident not in skip and write_card(tree, ident, text)
    ]
