"""Cases for region A: `debtfile.py` without its lock code, at 3ddacfdd.

Each test records what a caller sees today. The shapes of a bad file judge nothing.
Tests marked `# turns: <decision>` pin the one-file form (`## <change>` sections).
"""

import errno
import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
from mflib import debtfile, statefile

_OLD = "- **0001·R1 — old**\n  - **Status:** open\n"
_NEW = "- **0001·R2 — new**\n  - **Status:** open\n"


@pytest.fixture(autouse=True)
def _no_hang() -> Iterator[None]:
    """Fail a test that runs past 20 s, as a loop in `filed` would."""
    with _bounded(20):
        yield


@contextmanager
def _bounded(seconds: int = 5) -> Iterator[None]:
    """Raise `TimeoutError` in the main thread when the body runs past `seconds`."""

    def fire(signum: int, frame: object) -> None:
        raise TimeoutError("hung")

    old = signal.signal(signal.SIGALRM, fire)
    signal.alarm(seconds)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _seen(path: Path) -> tuple[str, str, int | None] | dict[str, str]:
    try:
        return debtfile.file_cards(path, "old")
    except debtfile.Unreadable as error:
        cause = error.__cause__
        return ("Unreadable", error.reason, getattr(cause, "errno", None))


# --- the old file's read ------------------------------------------------------------


def test_read_shapes(tmp_path: Path) -> None:
    assert debtfile.file_cards(tmp_path / "missing", "old") == {}
    (tmp_path / "empty").write_bytes(b"")
    assert debtfile.file_cards(tmp_path / "empty", "old") == {}
    # turns: G24 — a bad byte makes the file unreadable.
    (tmp_path / "bad").write_bytes(b"\xff\xfe")
    assert _seen(tmp_path / "bad") == ("Unreadable", "old: it is not UTF-8", None)
    # turns: G24 — a size cap: a file over 262,144 bytes is unreadable.
    (tmp_path / "big").write_bytes(b"a" * 262_145)
    said = ("Unreadable", "old: it is over 262144 bytes", None)
    assert _seen(tmp_path / "big") == said
    (tmp_path / "target").write_text("# Debt\n")
    (tmp_path / "link").symlink_to(tmp_path / "target")
    assert _seen(tmp_path / "link") == ("Unreadable", "old: it is a link", errno.ELOOP)
    # A dangling link reads as a link too, not as a missing file.
    (tmp_path / "dangling").symlink_to(tmp_path / "nowhere")
    said = ("Unreadable", "old: it is a link", errno.ELOOP)
    assert _seen(tmp_path / "dangling") == said
    (tmp_path / "dir").mkdir()
    # why: macOS and Linux word a folder alike here: the read names its kind
    said = ("Unreadable", "old: it is not a file", errno.EINVAL)
    assert _seen(tmp_path / "dir") == said
    # A name too long is an OSError that is no link: its message is the reason.
    long = _seen(tmp_path / ("a" * 300))
    said = f"old: {os.strerror(errno.ENAMETOOLONG)}"
    assert long == ("Unreadable", said, errno.ENAMETOOLONG)


def test_read_fifo_in_a_child(tmp_path: Path) -> None:
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    code = (
        "import sys\nfrom pathlib import Path\nfrom mflib import debtfile\n"
        "try:\n    debtfile.file_cards(Path(sys.argv[1]), 'old')\n"
        "except debtfile.Unreadable as e:\n"
        "    print('U', e.reason, e.__cause__.errno)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(fifo)],
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert done.stdout == f"U old: it is not a file {errno.EINVAL}\n"


def test_read_only_an_oserror_is_unreadable(tmp_path: Path) -> None:
    # turns: G25 — an embedded NUL is a refusal naming the path, no ValueError.
    with pytest.raises(debtfile.Unreadable, match=r"^old: .*null"):
        debtfile.file_cards(Path("a\0b"), "old")
    (tmp_path / "x").write_text("# Debt\n")

    # An OSError without a message reads as the word "None".
    def boom(*_: object, **__: object) -> bytes:
        raise OSError("boom")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(statefile, "read_bytes", boom)
        with pytest.raises(debtfile.Unreadable) as error:
            debtfile.file_cards(tmp_path / "x", "old")
    assert error.value.reason == "old: None"


def test_unreadable_holds_the_reason() -> None:
    error = debtfile.Unreadable("it is a link")
    assert str(error) == "it is a link"
    assert error.args == ("it is a link",)
    assert error.reason == "it is a link"


# --- ids, card_id, blocks -------------------------------------------------------------


def test_card_id_reads_the_first_line_only() -> None:
    assert debtfile.card_id("prose\n- **0001·R1 — a**\n") == ""
    assert debtfile.card_id("\n- **0001·R1 — a**\n") == ""
    assert debtfile.card_id("- **0001·R1 — a**\n") == "0001·R1"


def test_card_with_two_dashes_in_the_title() -> None:
    text = "## 0001-a\n- **0001·R1 — one — two — three**\n  - **Status:** open\n"
    assert debtfile.ids(text) == ["0001·R1"]
    assert debtfile.card_id("- **0001·R1 — one — two**\n") == "0001·R1"
    assert debtfile.blocks(text) == [
        "- **0001·R1 — one — two — three**\n  - **Status:** open\n"
    ]
    # Only the id in the title's head is replaced; later `R1 — ` stays.
    assert debtfile.qualify(["- **R1 — R1 — R1 — z**"], "R1", "0001·R1") == (
        "- **0001·R1 — R1 — R1 — z**\n"
    )


def test_ids_and_blocks_over_crlf() -> None:
    crlf = (
        "# Debt\r\n\r\n## 0001-a\r\n\r\n- **0001·R1 — a**\r\n  - **Status:** open\r\n"
        "- **0001·R2 — b**\r\n  - **Status:** open\r\n"
    )
    assert debtfile.ids(crlf) == ["0001·R1", "0001·R2"]
    # The blocks come back with LF ends.
    assert debtfile.blocks(crlf) == [
        "- **0001·R1 — a**\n  - **Status:** open\n",
        "- **0001·R2 — b**\n  - **Status:** open\n",
    ]
    assert debtfile.card_id("- **0001·R1 — a**\r\n") == "0001·R1"


# --- paths, matched, page -------------------------------------------------------------


def test_paths_takes_only_whole_lines() -> None:
    assert debtfile.paths("diff --git a/a.md b/b.md extra\n") == set()
    assert debtfile.paths("diff --git a/my file b/my file\n") == set()
    assert debtfile.paths("diff --git a/ b/\n") == set()
    assert debtfile.paths("diff --git a/ b/y\n") == set()
    assert debtfile.paths("diff --git a/x b/\n") == set()
    assert debtfile.paths("diff --git a/a.md b/b.md\r\n") == set()
    assert debtfile.paths("x\ndiff --git a/a.md b/b.md\ny\n") == {"a.md", "b.md"}
    assert debtfile.paths("diff --git a/a.md b/b.md") == {"a.md", "b.md"}


def _card(affects: str) -> str:
    return f"- **0001·R1 — a**\n  - **What it affects:** {affects}\n"


def test_matched_shapes() -> None:
    # The field opens its own indented line.
    inline = "- **0001·R1 — a**\n  - **Why:** x   - **What it affects:** `src/a.py`.\n"
    assert not debtfile.matched(inline, {"src/a.py"})
    assert not debtfile.matched("  - **what it affects:** `src/a.py`\n", {"src/a.py"})
    assert debtfile.matched("\t- **What it affects:** `src/a.py`\n", {"src/a.py"})
    flush = "- **0001·R1 — a**\n- **What it affects:** `src/a.py`.\n"
    assert not debtfile.matched(flush, {"src/a.py"})
    # Only a closed backtick pair is a span.
    assert not debtfile.matched(
        "  - **What it affects:**src/a.py`docs/x.md`\n", {"src/a.py"}
    )
    assert debtfile.matched(
        "  - **What it affects:**src/a.py`docs/x.md`\n", {"docs/x.md"}
    )
    assert not debtfile.matched(_card("`src/a.py"), {"src/a.py"})
    assert not debtfile.matched(_card("src/a.py`docs/x.md`"), {"src/a.py"})
    assert debtfile.matched(_card("src/a.py`docs/x.md`"), {"docs/x.md"})
    assert not debtfile.matched(_card("``"), {""})
    assert not debtfile.matched(_card("src/a.py and docs/x.md"), {"src/a.py"})
    # A trailing `:N` or `:N-M` goes; nothing else does.
    assert debtfile.matched(_card("`src/a.py:12`"), {"src/a.py"})
    assert debtfile.matched(_card("`src/a.py:12-14`"), {"src/a.py"})
    assert debtfile.matched(_card("`src/a.py`"), {"src/a.py"})
    assert not debtfile.matched(_card("`src/a.py:`"), {"src/a.py"})
    assert not debtfile.matched(_card("`src/a.py:12-`"), {"src/a.py"})
    assert not debtfile.matched(_card("`src/a.py:12x`"), {"src/a.py"})
    assert not debtfile.matched(_card("`src/a.py:12.md`"), {"src/a.py.md"})
    assert not debtfile.matched(_card("`src/a.py:12:14`"), {"src/a.py"})
    assert debtfile.matched(_card("`src/a.py:12:14`"), {"src/a.py:12"})
    # Only the first `What it affects` line is read; the field is case-exact.
    twice = _card("`x.py`") + "  - **What it affects:** `src/a.py`\n"
    assert not debtfile.matched(twice, {"src/a.py"})
    assert debtfile.matched(twice, {"x.py"})
    assert not debtfile.matched(
        _card("`src/a.py`").replace("What", "WHAT"), {"src/a.py"}
    )
    # A card with CRLF ends still matches.
    assert debtfile.matched(_card("`src/a.py:3`.").replace("\n", "\r\n"), {"src/a.py"})
