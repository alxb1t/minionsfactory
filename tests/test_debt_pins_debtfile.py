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


def _seen(path: Path) -> tuple[str, str, int | None] | str:
    try:
        return debtfile.read(path)
    except debtfile.Unreadable as error:
        cause = error.__cause__
        assert isinstance(cause, OSError)
        return ("Unreadable", error.reason, cause.errno)


# --- read ---------------------------------------------------------------------------


def test_read_shapes(tmp_path: Path) -> None:
    assert debtfile.read(tmp_path / "missing") == ""
    (tmp_path / "empty").write_bytes(b"")
    assert debtfile.read(tmp_path / "empty") == ""
    (tmp_path / "bad").write_bytes(b"\xff\xfe")
    assert debtfile.read(tmp_path / "bad") == "\ufffd\ufffd"
    # No size cap: a file over 262,144 bytes is read whole.
    (tmp_path / "big").write_bytes(b"a" * 262_145)
    assert len(debtfile.read(tmp_path / "big")) == 262_145
    (tmp_path / "target").write_text("# Debt\n")
    (tmp_path / "link").symlink_to(tmp_path / "target")
    assert _seen(tmp_path / "link") == ("Unreadable", "it is a link", errno.ELOOP)
    # A dangling link reads as a link too, not as a missing file.
    (tmp_path / "dangling").symlink_to(tmp_path / "nowhere")
    assert _seen(tmp_path / "dangling") == ("Unreadable", "it is a link", errno.ELOOP)
    (tmp_path / "dir").mkdir()
    # why: macOS and Linux word a folder alike here: the read names its kind
    assert _seen(tmp_path / "dir") == ("Unreadable", "it is not a file", errno.EINVAL)
    # A name too long is an OSError that is no link: its message is the reason.
    long = _seen(tmp_path / ("a" * 300))
    assert long == ("Unreadable", os.strerror(errno.ENAMETOOLONG), errno.ENAMETOOLONG)


def test_read_fifo_in_a_child(tmp_path: Path) -> None:
    fifo = tmp_path / "pipe"
    os.mkfifo(fifo)
    code = (
        "import sys\nfrom pathlib import Path\nfrom mflib import debtfile\n"
        "try:\n    debtfile.read(Path(sys.argv[1]))\n"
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
    assert done.stdout == f"U it is not a file {errno.EINVAL}\n"


def test_read_only_an_oserror_is_unreadable(tmp_path: Path) -> None:
    # An embedded NUL escapes as the ValueError the open raises.
    with pytest.raises(ValueError, match="embedded null"):
        debtfile.read(Path("a\0b"))

    # An OSError without a message reads as the word "None".
    def boom(path: Path) -> str:
        raise OSError("boom")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(statefile, "read", boom)
        with pytest.raises(debtfile.Unreadable) as error:
            debtfile.read(tmp_path / "x")
    assert error.value.reason == "None"


def test_unreadable_holds_the_reason() -> None:
    error = debtfile.Unreadable("it is a link")
    assert str(error) == "it is a link"
    assert error.args == ("it is a link",)
    assert error.reason == "it is a link"


# --- ids, card_id, blocks -------------------------------------------------------------


def test_ids_heading_is_read_whole() -> None:
    # turns: G2 — a heading is read whole.
    text = "## 0001-bar\n- **0001·R1 — a**\n## 0001-ba\n- **0001·R2 — b**\n"
    assert debtfile.ids(text, "0001-bar") == ["0001·R1"]
    assert debtfile.ids(text, "0001-ba") == ["0001·R2"]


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
    assert debtfile.unfiled(text + "- **0001·R2 — x**\n", "0001·R1") == (
        "## 0001-a\n- **0001·R2 — x**\n"
    )


def test_ids_and_blocks_over_crlf() -> None:
    crlf = (
        "# Debt\r\n\r\n## 0001-a\r\n\r\n- **0001·R1 — a**\r\n  - **Status:** open\r\n"
        "- **0001·R2 — b**\r\n  - **Status:** open\r\n"
    )
    assert debtfile.ids(crlf) == ["0001·R1", "0001·R2"]
    assert debtfile.ids(crlf, "0001-a") == ["0001·R1", "0001·R2"]
    assert debtfile.count(crlf, "0001-a") == 2
    # The blocks come back with LF ends.
    assert debtfile.blocks(crlf) == [
        "- **0001·R1 — a**\n  - **Status:** open\n",
        "- **0001·R2 — b**\n  - **Status:** open\n",
    ]
    assert debtfile.card_id("- **0001·R1 — a**\r\n") == "0001·R1"
    # `unfiled` keeps the CRLF of the lines it leaves.
    assert debtfile.unfiled(crlf, "0001·R1") == (
        "# Debt\r\n\r\n## 0001-a\r\n\r\n- **0001·R2 — b**\r\n  - **Status:** open\r\n"
    )
    assert debtfile.clear(crlf, ["0001·R1", "0001·R2"]) == "# Debt\r\n\r\n"
    # `filed` rewrites every line end of the file to LF.
    assert debtfile.filed(crlf, "0001-a", ["- **0001·R3 — c**\n"]) == (
        "# Debt\n\n## 0001-a\n\n- **0001·R1 — a**\n  - **Status:** open\n"
        "- **0001·R2 — b**\n  - **Status:** open\n- **0001·R3 — c**\n"
    )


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


# --- filed ----------------------------------------------------------------------------


def test_filed_a_heading_is_the_whole_line() -> None:
    # turns: G2 — a heading with leading blanks is no heading.
    indented = f"# Debt\n\n  ## 0001-a\n\n{_OLD}"
    assert debtfile.filed(indented, "0001-a", [_NEW]) == (
        f"{indented.rstrip()}\n\n## 0001-a\n\n{_NEW}"
    )


def test_filed_keeps_the_text_before_a_new_heading() -> None:
    # turns: G2 — only the end of the text is trimmed.
    assert debtfile.filed("\n\n# Debt\n", "0001-a", [_NEW]) == (
        f"\n\n# Debt\n\n## 0001-a\n\n{_NEW}"
    )
    assert debtfile.filed("  # Debt\n", "0001-a", [_NEW]) == (
        f"  # Debt\n\n## 0001-a\n\n{_NEW}"
    )


def test_filed_into_a_section_with_nothing_under_its_heading() -> None:
    # turns: G2 — a heading with nothing under it.
    text = "## 0001-a\n## 0000-z\n- **0000·R1 — z**\n"
    assert debtfile.filed(text, "0001-a", [_NEW]) == (
        f"## 0001-a\n{_NEW}\n## 0000-z\n- **0000·R1 — z**\n"
    )
    spaced = "## 0001-a\n\n## 0000-z\n- **0000·R1 — z**\n"
    assert debtfile.filed(spaced, "0001-a", [_NEW]) == (
        f"## 0001-a\n{_NEW}\n## 0000-z\n- **0000·R1 — z**\n"
    )


def test_filed_over_blank_lines_ends() -> None:
    # turns: G2 — cards go before the section's trailing blanks; no hang.
    text = f"## 0001-a\n{_OLD}\n\n\n## 0000-z\n- **0000·R1 — z**\n"
    with _bounded():
        done = debtfile.filed(text, "0001-a", [_NEW])
    # The gap line is added; the blank lines that were there stay: three in all.
    assert done == f"## 0001-a\n{_OLD}{_NEW}\n\n\n## 0000-z\n- **0000·R1 — z**\n"
    with _bounded():
        last = debtfile.filed(f"## 0001-a\n{_OLD}\n\n", "0001-a", [_NEW])
    assert last == f"## 0001-a\n{_OLD}{_NEW}\n\n"


def test_filed_lines_that_splitlines_splits() -> None:
    # turns: G2 — a form feed or U+2028 ends a line for `filed`, as LF.
    text = "## 0001-a\n- **0001·R1 — a\x0cb**\n"
    assert debtfile.filed(text, "0001-a", [_NEW]) == (
        f"## 0001-a\n- **0001·R1 — a\nb**\n{_NEW}"
    )


# --- unfiled --------------------------------------------------------------------------


def test_unfiled_takes_the_whole_id() -> None:
    # turns: G5 — the id is taken whole.
    text = "## 0001-a\n- **0001·R10 — x**\n- **0001·R1 — y**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0001-a\n- **0001·R10 — x**\n"
    assert debtfile.clear(text, ["0001·R1"]) == "## 0001-a\n- **0001·R10 — x**\n"
    # A repeated id: one `unfiled` takes the first card, a second call the next.
    twice = "## 0001-a\n- **0001·R1 — x**\n- **0001·R1 — y**\n"
    assert debtfile.unfiled(twice, "0001·R1") == "## 0001-a\n- **0001·R1 — y**\n"
    assert debtfile.clear(twice, ["0001·R1", "0001·R1"]) == ""
    # An id with no title after it is no card.
    with pytest.raises(StopIteration):
        debtfile.unfiled("## 0001-a\n- **0001·R1**\n", "0001·R1")


def test_unfiled_a_note_is_no_section_heading() -> None:
    # turns: G5 — a `### ` line does not open a section.
    text = "## 0001-a\n\n### a note\n- **0001·R1 — x**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0001-a\n\n### a note\n"


def test_unfiled_keeps_a_heading_over_the_line_after_it() -> None:
    # turns: G5 — any line under the heading keeps it.
    text = "## 0001-a\nprose\n- **0001·R1 — x**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0001-a\nprose\n"
    text = "## 0001-a\n\n- **0001·R1 — x**\n"
    assert debtfile.unfiled(text, "0001·R1") == ""


def test_unfiled_among_sections() -> None:
    # turns: G5 — the last heading above the card is the one that goes.
    text = "## 0000-z\n- **0000·R1 — z**\n## 0001-a\n- **0001·R1 — x**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0000-z\n- **0000·R1 — z**\n"
    # An emptied section followed by another loses its heading, not the next one.
    text = "## 0001-a\n- **0001·R1 — x**\n## 0002-b\n- **0002·R1 — y**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0002-b\n- **0002·R1 — y**\n"
    text = "## 0000-z\n- **0000·R1 — z**\n## 0001-a\n- **0001·R1 — x**\n## 0002-b\n"
    assert (
        debtfile.unfiled(text, "0001·R1") == "## 0000-z\n- **0000·R1 — z**\n## 0002-b\n"
    )


def test_unfiled_the_title_needs_its_dash_and_space() -> None:
    # turns: G5 — `—x` after the id is no title; the card after it goes.
    text = "## 0001-a\n- **0001·R1 —x**\n- **0001·R1 — y**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0001-a\n- **0001·R1 —x**\n"


def test_unfiled_a_form_feed_inside_a_card_leaves_its_tail() -> None:
    # turns: G5 — the card's extent counts `\n` lines, the delete counts
    # `splitlines` lines, so a form feed in the card leaves the rest of its line.
    text = "## 0001-a\n- **0001·R1 — x**\n  - **Status:** o\x0cpen\n- **0001·R2 — y**\n"
    assert debtfile.unfiled(text, "0001·R1") == "## 0001-a\npen\n- **0001·R2 — y**\n"
