"""Name the marks of a change folder, write the text of each and read it back.

One read, one `head:` rule and one staged write serve every mark.
Why: 0154-marks design D1, D2, D4, D5 and D6.
"""

import contextlib
import errno
import os
import re
import stat
from collections.abc import Collection, Iterable, Sequence
from pathlib import Path
from typing import NamedTuple

from . import layout, statefile
from .commits import amend

BUILD_DONE = "build.done"
BUILD_HALT = "build.halt"
BUILD_CLOSING = "build.closing"
BUILD_SIMPLIFIED = "build.simplified"
BUILD_NOTES = "build-notes.md"
STACKED_ON = "stacked-on"
CUT_HALT = "cut.halt"
CUT_RED = "cut.red"
INTEGRATE_MD = "integrate.md"
INTEGRATE_RED = "integrate.red"
INTEGRATE_SETTLED = "integrate.settled"
INTEGRATE_RESOLVED = "integrate.resolved"
RELEASE_HELD = "release.held"
RELEASE_FLAG = "release.flag"
RELEASE_PRE = "release.pre"
RESCUE = "rescue.md"
REPLAN = "replan.mark"
PLAN_CHECK = "plan-check.txt"
GATE_RED = "gate.red"
DEBT_RECORD = "debt.record"
BOUND = 65536
EVIDENCE_WIDTH = 2000
NOTES_BOUND = 1048576
RELEASE_KEYS = ("tag", "version", "gate", "head")
_HEAD = re.compile(r"[0-9a-f]{7,40}")
_HALT_KEYS = re.compile(r"^(sub-task|stop):[ \t]*(\S.*?)[ \t]*$", re.MULTILINE)
_FULL_SHA = re.compile(r"[0-9a-f]{40}")
_CUT_HALT_WIDTH = 300
_PHRASES = {errno.ELOOP: "it is a link", errno.EINVAL: "it is not a regular file"}
_COMMIT = re.compile(
    r"commit (\S+) parent ([0-9a-f]{40,64}) tree ([0-9a-f]{40,64})"
    r" wrote (\S+) took (\S+)"
)
_SHA_LINE = re.compile(r"sha ([0-9a-f]{40,64})")
_CLEARED = re.compile(r"cleared \S+ (\S+)")


class Commit(NamedTuple):
    """Hold a record's commit line: the script, the commit's parent and tree, its ids.

    `sha` is the sha line that followed it, None while none has.
    """

    script: str
    parent: str
    tree: str
    wrote: tuple[str, ...]
    took: tuple[str, ...]
    sha: str | None


class Broken(ValueError):
    """Say what is wrong with a mark, as a phrase that starts with its name."""


class Unwritten(Exception):
    """Say which mark a write failed at, and the `OSError` it failed with."""

    def __init__(self, name: str, cause: OSError) -> None:
        """Hold the mark's name and the cause; the message names both."""
        super().__init__(f"{name} cannot be written: {cause.strerror}")
        self.name = name
        self.cause = cause


def discarded(n: int) -> str:
    """Return the name of a release's saved patch.

    e.g. 2 → "release.discarded.2.patch"
    """
    return f"release.discarded.{n}.patch"


def _path(primary: Path, change: str, name: str) -> Path:
    """Return the path of the change's mark `name`."""
    return layout.change_dir(primary, change) / name


def _folder(primary: Path, change: str) -> int:
    """Return a descriptor on the change's folder, made, none of its parts a link."""
    return statefile.folder(primary, *layout.run_parts(primary), layout.CHANGES, change)


def read(primary: Path, change: str, name: str, bound: int = BOUND) -> str | None:
    """Return a mark's text, read through no link and without blocking; None for none.

    A link, no regular file, a file over `bound` bytes or one not UTF-8 raises
    `Broken`. Why: 0154-marks design D5.
    """
    try:
        parts = (*layout.run_parts(primary), layout.CHANGES, change)
        fd = statefile.open_folder(primary, *parts)
    except FileNotFoundError:
        return None
    except OSError as error:
        why = f"its folder cannot be opened — {error.strerror}"
        raise Broken(f"{name} cannot be read: {why}") from None
    try:
        data = statefile.read_bytes(name, folder=fd, limit=bound + 1)
    except FileNotFoundError:
        return None
    except OSError as error:
        why = _PHRASES.get(error.errno, str(error.strerror))
        raise Broken(f"{name} cannot be read: {why}") from None
    finally:
        os.close(fd)
    if len(data) > bound:
        raise Broken(f"{name} cannot be read: it is over {bound} bytes")
    try:
        return data.decode()
    except UnicodeDecodeError:
        raise Broken(f"{name} cannot be read: it is not UTF-8") from None


def _passed(primary: Path, change: str, name: str, bound: int = BOUND) -> str:
    """Return a mark's text; "" when it is missing or cannot be read."""
    try:
        return read(primary, change, name, bound) or ""
    except Broken:
        return ""


def head_of(text: str) -> str | None:
    r"""Return the value of the text's one `head:` line when it is 7 to 40 hex digits.

    e.g. "head: abc1234\r\n" → "abc1234"; a second `head:` line → None
    """
    values = [
        line.removeprefix("head:").strip(" \t\r")
        for line in text.split("\n")
        if line.startswith("head:")
    ]
    return values[0] if len(values) == 1 and _HEAD.fullmatch(values[0]) else None


def done_head(primary: Path, change: str) -> str | None:
    """Return the head `build.done` holds; None when it holds none or cannot be read."""
    return head_of(_passed(primary, change, BUILD_DONE))


def simplified_head(primary: Path, change: str) -> str | None:
    """Return the head `build.simplified` holds; None when it holds none or is bad."""
    return head_of(_passed(primary, change, BUILD_SIMPLIFIED))


def red_head(primary: Path, change: str) -> str | None:
    """Return the head `integrate.red` holds, or None; a broken one raises `Broken`."""
    return head_of(read(primary, change, INTEGRATE_RED) or "")


def build_halt(primary: Path, change: str) -> tuple[str, str, str] | None:
    r"""Return `build.halt`'s sub-task and stop, the last of each, and head; or None.

    A mark that cannot be read raises `Broken`.
    e.g. "sub-task: 1.2\nstop: 3\nhead: abc1234\n" → ("1.2", "3", "abc1234")
    """
    text = read(primary, change, BUILD_HALT) or ""
    keys = dict(_HALT_KEYS.findall(text))
    if (head := head_of(text)) is None or not {"sub-task", "stop"} <= keys.keys():
        return None
    return keys["sub-task"], keys["stop"], head


def stacked_head(primary: Path, change: str) -> str | None:
    """Return `stacked-on`'s first word when it is a full sha, else None."""
    words = _passed(primary, change, STACKED_ON).split()
    return words[0] if words and _FULL_SHA.fullmatch(words[0]) else None


def cutter_halt(primary: Path, change: str) -> str | None:
    """Return `cut.halt`'s first line, stripped and cut; None with no file.

    A mark that cannot be read raises `Broken`.
    """
    if (text := read(primary, change, CUT_HALT)) is None:
        return None
    return text.partition("\n")[0].strip()[:_CUT_HALT_WIDTH]


def plan_check_text(primary: Path, change: str) -> str | None:
    """Return `plan-check.txt`'s text; None when it is missing or cannot be read."""
    try:
        return read(primary, change, PLAN_CHECK, NOTES_BOUND)
    except Broken:
        return None


def release_pre(primary: Path, change: str) -> dict[str, str] | None:
    r"""Return `release.pre`'s keys, the last of two winning but `head`; None with none.

    A mark that cannot be read, or lacks a key of `RELEASE_KEYS`, raises `Broken`.
    e.g. "tag: v1.2.0\nversion: v1.2\ngate: 9\nhead: abc1234\n" → {"gate": "9", …}
    """
    if (text := read(primary, change, RELEASE_PRE)) is None:
        return None
    pairs = (line.partition(":") for line in text.splitlines())
    keys = {key.strip(): value.strip() for key, colon, value in pairs if colon}
    keys["head"] = head_of(text) or ""
    for key in RELEASE_KEYS:
        if not keys.get(key):
            raise Broken(f"{RELEASE_PRE} has no {key}:")
    return keys


def standing(primary: Path, change: str, name: str) -> bool:
    """Return whether a stop mark stands; one that cannot be read raises `Broken`."""
    return read(primary, change, name) is not None


def stands(primary: Path, change: str, name: str) -> bool:
    """Return whether a regular file stands at the mark, read through no link."""
    try:
        return standing(primary, change, name)
    except Broken:
        return False


def present(primary: Path, change: str, name: str) -> bool:
    """Return whether anything stands at the mark, no link followed."""
    return os.path.lexists(_path(primary, change, name))


def mtime(primary: Path, change: str, name: str) -> int | None:
    """Return the mark's modification time in nanoseconds, by `lstat`.

    None for no regular file, or on any error.
    """
    try:
        status = _path(primary, change, name).lstat()
    except OSError:
        return None
    return status.st_mtime_ns if stat.S_ISREG(status.st_mode) else None


def gate_red_text(primary: Path, change: str) -> str:
    """Return `gate.red`'s text; "" when it is missing or cannot be read."""
    return _passed(primary, change, GATE_RED, NOTES_BOUND)


def open_notes(primary: Path, change: str, flags: int) -> int | None:
    """Return a descriptor on `build-notes.md`, opened with `flags`; None with no file.

    A link, a file that cannot be opened, one that is no regular file of one name or
    one over `NOTES_BOUND` raises `Broken`. Why: 0102-build-per-phase design D3.
    """
    fd = _folder(primary, change)
    try:
        file = os.open(BUILD_NOTES, flags | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    except FileNotFoundError:
        return None
    except OSError as error:
        linked = error.errno == errno.ELOOP
        why = "is a link" if linked else f"cannot be opened — {error.strerror}"
        raise Broken(f"{BUILD_NOTES} {why}") from None
    finally:
        os.close(fd)
    found = os.fstat(file)
    if not stat.S_ISREG(found.st_mode) or found.st_nlink != 1:
        os.close(file)
        raise Broken(f"{BUILD_NOTES} is not a regular file of one name")
    if found.st_size > NOTES_BOUND:
        os.close(file)
        raise Broken(f"{BUILD_NOTES} is over {NOTES_BOUND} bytes")
    return file


def note_lines(primary: Path, change: str) -> int:
    """Return the lines of `build-notes.md`; 0 with no file."""
    file = open_notes(primary, change, os.O_RDONLY)
    if file is None:
        return 0
    with os.fdopen(file, "rb") as notes:
        return len(notes.read().splitlines())


def done_text(head: str, simplify: str) -> str:
    r"""Return `build.done`'s text.

    e.g. ("abc", "none") → "head: abc\nsimplify: none\n"
    """
    return f"head: {head}\nsimplify: {simplify}\n"


def _one_line(text: str) -> str:
    r"""Return the text's words on one line.

    e.g. "red\n  x" → "red x"
    """
    return " ".join(text.split())


def halt_text(sub_task: str, stop: str, evidence: str, head: str) -> str:
    r"""Return `build.halt`'s text, the evidence on one line.

    e.g. evidence "red\n  x" → the line "evidence: red x"
    """
    said = _one_line(evidence)[:EVIDENCE_WIDTH]
    sub_task, stop = _one_line(sub_task), _one_line(stop)
    return f"sub-task: {sub_task}\nstop: {stop}\nevidence: {said}\nhead: {head}\n"


def red_text(day: str, head: str) -> str:
    r"""Return `integrate.red`'s text: `gate red`, the day and the head.

    e.g. ("2026-12-09", "abc") → "gate red\n2026-12-09\nhead: abc\n"
    """
    return f"gate red\n{day}\nhead: {head}\n"


def settled_text(lines: Iterable[str]) -> str:
    r"""Return `integrate.settled`'s text: each line of a note heading on one line.

    e.g. ["sdd: First: keeps both"] → "sdd: First: keeps both\n"
    """
    return "".join(f"{_one_line(line)}\n" for line in lines)


def held_text(reason: str) -> str:
    r"""Return `release.held`'s text: the reason on one line.

    e.g. "not  yet" → "not yet\n"
    """
    return f"{_one_line(reason)}\n"


def flag_text(prose: str) -> str:
    r"""Return `release.flag`'s text: the prose to hand-edit, on one line.

    e.g. "fix\nthe README" → "fix the README\n"
    """
    return f"{_one_line(prose)}\n"


def cut_doubt_text(change: str, doubt: str, at: str) -> str:
    r"""Return `cut.halt`'s text for one doubt and the place it is at.

    e.g. ("0001-a", "which file", "design.md:3") →
    "0001-a waits on one doubt: which file · design.md:3\n"
    """
    return f"{change} waits on one doubt: {_one_line(doubt)} · {_one_line(at)}\n"


def cut_failed_text(change: str, check: str) -> str:
    r"""Return `cut.halt`'s text for a check the cut failed.

    e.g. ("0001-a", "openspec validate") → "0001-a failed: openspec validate\n"
    """
    return f"{change} failed: {_one_line(check)}\n"


def rescue_text(
    change: str, halt: str, sub_task: str, cause: str, proposal: str
) -> str:
    r"""Return `rescue.md`'s text: its heading and the keys of the diagnosis.

    e.g. ("0001-a", "h", "none", "c", "p") → the lines "halt: h" … "proposal: p"
    """
    return (
        f"# {change} — rescue diagnosis\n\nhalt: {_one_line(halt)}\n"
        f"sub-task: {_one_line(sub_task)}\ncause: {_one_line(cause)}\n"
        f"proposal: {_one_line(proposal)}\n"
    )


def release_pre_text(tag: str, version: str, seconds: int, head: str) -> str:
    r"""Return `release.pre`'s text: the tag, version, gate seconds and head.

    e.g. ("v1.2.0", "v1.2", 9, "abc") → the lines "tag: v1.2.0" … "head: abc"
    """
    return f"tag: {tag}\nversion: {version}\ngate: {seconds}\nhead: {head}\n"


def diagnosis_text(change: str, halt: str) -> str:
    """Return `rescue.md`'s text: the run's diagnosis of a verify halt."""
    return rescue_text(
        change,
        halt,
        "none",
        "a Verify: changed since the cut",
        f"commit {amend(change)}, then conduct.py rejoin {change},"
        " or /mf-ship with no run live",
    )


def note_text(change: str, heading: str, designs: Sequence[str]) -> str:
    """Return one section of the integrate note: its heading and bullets.

    `designs` name the archived changes that moved the requirement; none says so.
    Why: 0176-subjects design D5.
    """
    theirs = ", ".join(
        f"`openspec/changes/archive/{name}/design.md`" for name in designs
    )
    return (
        f"## {heading}\n\n"
        f"- **The branch:** `openspec/changes/{change}/design.md`\n"
        f"- **The default branch:** {theirs or 'no `Change:` trailer'}\n"
        "- **Proposed:** rewrite the delta's requirement over the default"
        " branch's text, keeping both edits.\n"
    )


def head_text(head: str) -> str:
    r"""Return the text of a mark that holds a head alone.

    e.g. "abc" → "head: abc\n"
    """
    return f"head: {head}\n"


def stacked_text(head: str) -> str:
    r"""Return `stacked-on`'s text.

    e.g. "abc" → "abc\n"
    """
    return f"{head}\n"


def plan_check_body(base: str, output: str) -> str:
    r"""Return `plan-check.txt`'s text: a `base:` line, then the output.

    e.g. ("abc", "ok\n") → "base: abc\nok\n"
    """
    return f"base: {base}\n{output}"


def _listed(ids: Iterable[str]) -> str:
    """Return the ids joined by commas, `-` for none."""
    return ",".join(ids) or "-"


def _unlisted(text: str) -> tuple[str, ...]:
    """Return the ids a `_listed` text holds."""
    return () if text == "-" else tuple(text.split(","))


def record_commit(
    script: str, parent: str, tree: str, wrote: Iterable[str], took: Iterable[str]
) -> str:
    r"""Return the `debt.record` line a script writes before its commit.

    e.g. ("converge", "a1", "b2", ["0001·R1"], []) →
    "commit converge parent a1 tree b2 wrote 0001·R1 took -\n"
    """
    return (
        f"commit {script} parent {parent} tree {tree}"
        f" wrote {_listed(wrote)} took {_listed(took)}\n"
    )


def record_sha(sha: str) -> str:
    r"""Return the `debt.record` line a script writes after its commit.

    e.g. "abc" → "sha abc\n"
    """
    return f"sha {sha}\n"


def record_cleared(script: str, ids: Iterable[str]) -> str:
    r"""Return the `debt.record` line of ids cleared with no commit.

    e.g. ("converge", ["0000·R1"]) → "cleared converge 0000·R1\n"
    """
    return f"cleared {script} {_listed(ids)}\n"


def record(primary: Path) -> str:
    """Return every change folder's `debt.record`, one after another.

    A record that cannot be read adds nothing, and so names no commit.
    Why: 0167-factory-folder design D7.
    """
    try:
        names = sorted(os.listdir(layout.run_dir(primary) / layout.CHANGES))
    except OSError:
        return ""
    return "\n".join(_passed(primary, name, DEBT_RECORD, NOTES_BOUND) for name in names)


def commits(text: str) -> list[Commit]:
    r"""Return each commit line of a record, with the sha line that followed it.

    A line of no other form is passed by.
    e.g. "commit s parent <a> tree <b> wrote - took -\nsha <c>" → [Commit(…, <c>)]
    """
    found: list[Commit] = []
    for line in text.splitlines():
        if line_commit := _COMMIT.fullmatch(line):
            script, parent, tree, wrote, took = line_commit.groups()
            found.append(
                Commit(script, parent, tree, _unlisted(wrote), _unlisted(took), None)
            )
        elif (
            (line_sha := _SHA_LINE.fullmatch(line)) and found and found[-1].sha is None
        ):
            found[-1] = found[-1]._replace(sha=line_sha[1])
    return found


def scripts_commit(text: str, sha: str, parent: str, tree: str) -> bool:
    """Return whether the record names the commit by its sha, or its parent and tree."""
    return any(
        entry.sha == sha or (entry.parent, entry.tree) == (parent, tree)
        for entry in commits(text)
    )


def taken_out(text: str, branch: Collection[tuple[str, str]]) -> set[str]:
    """Return the ids the record names as taken out.

    A commit's ids count once its sha line follows or its (parent, tree) is in `branch`;
    a `cleared` line counts from its write.
    """
    taken = {
        ident
        for entry in commits(text)
        if entry.sha is not None or (entry.parent, entry.tree) in branch
        for ident in entry.took
    }
    for line in text.splitlines():
        if cleared := _CLEARED.fullmatch(line):
            taken.update(_unlisted(cleared[1]))
    return taken


def write(primary: Path, change: str, name: str, text: str) -> None:
    """Write the mark `name` staged, refusing a link; a failure raises `Unwritten`.

    Why: 0144-gate-outside design D2; 0154-marks design D6.
    """
    try:
        fd = _folder(primary, change)
        try:
            statefile.write(Path(name), text, refuse_link=True, folder=fd)
        finally:
            os.close(fd)
    except (OSError, statefile.WriteFailed) as error:
        cause = error.error if isinstance(error, statefile.WriteFailed) else error
        raise Unwritten(name, cause) from None


def append(primary: Path, change: str, name: str, text: str) -> None:
    """Append `text` to the mark `name`, made when missing; a link is refused.

    A failure raises `Unwritten`. Why: 0167-factory-folder design D7.
    """
    try:
        fd = _folder(primary, change)
        try:
            statefile.touch(name, fd, 0o644)
            statefile.append(name, text, fd, one_name=True)
        finally:
            os.close(fd)
    except OSError as error:
        raise Unwritten(name, error) from None


def remove(primary: Path, change: str, name: str) -> None:
    """Remove the mark `name` by its name, through no link; none there is no error."""
    fd = _folder(primary, change)
    try:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(name, dir_fd=fd)
    finally:
        os.close(fd)
