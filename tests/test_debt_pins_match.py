"""Cases for region E: `debt_match.py`, at 3ddacfdd.

Each test records what a caller sees today. The shapes of a bad file judge nothing.
A test marked `# turns: <decision>` pins the one-file form (`debt.md` by sections).
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from test_debt_match import _A, _DEBT, _HEADING, _PATCH, _SCRIPT, _X, _run, debt_match

_SKILLS = Path(__file__).resolve().parent.parent / "skills"


def _files(tmp_path: Path) -> tuple[Path, Path, Path]:
    debt, patch, cards = (
        tmp_path / "debt.md",
        tmp_path / "diff.patch",
        tmp_path / "debt-cards.md",
    )
    debt.write_text(_DEBT)
    patch.write_text(_PATCH)
    return debt, patch, cards


def _script(
    *argv: object, env: dict[str, str] | None = None, script: Path = _SCRIPT
) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *map(str, argv)],
        capture_output=True,
        text=True,
        timeout=60,
        env=env,
    )


def test_exit_code_of_the_script(tmp_path: Path) -> None:
    debt, patch, cards = _files(tmp_path)
    patch.unlink()
    # The script exits with `main`'s code [134].
    done = _script(debt, patch, cards)
    assert done.returncode == 2
    assert done.stdout == (f"debt: cannot match — {patch}: No such file or directory\n")


def test_help_says_what_it_does_and_for_what(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stop:
        debt_match.main(["--help"])
    assert stop.value.code == 0
    out = capsys.readouterr().out
    # The description and the three helps [45 67 78].
    assert "Write the debt cards on the diff's files to their own file." in out
    assert "the frozen diff patch" in out
    assert "the cards file to write" in out
    assert "the debt file" in out


def test_the_arguments_are_paths(tmp_path: Path) -> None:
    debt, patch, cards = _files(tmp_path)
    parsed = {}
    real = debt_match.mflib.debtfile.read

    def spy(path: object) -> str:
        parsed["debt"] = path
        return real(path)  # type: ignore[arg-type]

    debt_match.mflib.debtfile.read = spy  # type: ignore[assignment]
    try:
        assert debt_match.main([str(debt), str(patch), str(cards)]) == 0
    finally:
        debt_match.mflib.debtfile.read = real
    # `debt` arrives as a `Path` [55].
    assert parsed["debt"] == debt and isinstance(parsed["debt"], Path)


def test_a_bad_byte_in_the_patch_is_said_by_its_reason(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    debt, patch, cards = _files(tmp_path)
    patch.write_bytes(b"\xff\xfe")
    # An `OSError` has a `strerror`, a decode error a `reason` [17].
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {patch}: invalid start byte\n",
    )
    assert not cards.exists()


def test_patch_shapes(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    debt, patch, cards = _files(tmp_path)
    # Empty patch: no paths, no cards; CRLF line ends: read as LF (text mode), the
    # same two cards.
    patch.write_bytes(b"")
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 0 cards on the diff's files\n",
    )
    patch.write_bytes(_PATCH.replace("\n", "\r\n").encode())
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 2 cards on the diff's files\n",
    )
    # A link to a patch is read through; a dangling link is a missing file; a folder
    # reads as `Is a directory`.
    real = tmp_path / "real.patch"
    real.write_text(_PATCH)
    patch.unlink()
    patch.symlink_to(real)
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 2 cards on the diff's files\n",
    )
    patch.unlink()
    patch.symlink_to(tmp_path / "nowhere")
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {patch}: No such file or directory\n",
    )
    patch.unlink()
    patch.mkdir()
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {patch}: Is a directory\n",
    )
    # A patch over 262,144 bytes is read whole.
    patch.rmdir()
    patch.write_text(_PATCH + "x" * 262_200 + "\n")
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 2 cards on the diff's files\n",
    )


def test_a_card_is_matched_by_a_path_not_by_a_piece_of_the_patch(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    debt, patch, cards = _files(tmp_path)
    near = (
        "- **0003·R1 — near**\n  - **Why:** x\n  - **What it affects:** `src`, `a.py`\n"
        "  - **Status:** open\n"
    )
    debt.write_text("# Debt\n\n## 0003-c\n\n" + near)
    # The patch text holds `src` and `a.py`, the changed set holds `src/a.py` [84].
    assert _run(capsys, debt, patch, cards) == (
        0,
        "debt: 0 cards on the diff's files\n",
    )
    assert cards.read_text() == f"{_HEADING}\n\nNone.\n"


def test_an_unusual_name_is_no_stop(tmp_path: Path) -> None:
    debt, patch, cards = _files(tmp_path)
    # Only `Stop` ends the run with a line: a NUL in a name escapes as the open's own
    # `ValueError` from each of the three arguments [14 87 99 26].
    for argv in (
        [str(debt), "a\0b", str(cards)],
        ["a\0b", str(patch), str(cards)],
        [str(debt), str(patch), "a\0b"],
    ):
        with pytest.raises(ValueError, match="embedded null"):
            debt_match.main(argv)


def test_the_script_path_is_first(tmp_path: Path) -> None:
    # The parent of `skills/` leads `sys.path`, ahead of the script's own folder [17 2].
    home = tmp_path / "a"
    scripts = home / "b" / "scripts"
    scripts.mkdir(parents=True)
    (home / "mflib").symlink_to(_SKILLS / "mflib")
    shutil.copy(_SCRIPT, scripts / "debt_match.py")
    (scripts / "mflib").mkdir()
    (scripts / "mflib" / "__init__.py").write_text("raise SystemExit('decoy')\n")
    # `parents[2]` of the copy is `a`, whose `mflib` is the real one.
    debt, patch, cards = _files(tmp_path)
    done = _script(debt, patch, cards, script=scripts / "debt_match.py")
    assert (done.returncode, done.stdout) == (0, "debt: 2 cards on the diff's files\n")


def test_the_script_run_through_a_link_finds_its_library(tmp_path: Path) -> None:
    debt, patch, cards = _files(tmp_path)
    folder = tmp_path / "a" / "b" / "scripts"
    folder.mkdir(parents=True)
    (folder / "debt_match.py").symlink_to(_SCRIPT)
    # The path is resolved before `parents[2]` is taken [8].
    done = _script(debt, patch, cards, script=folder / "debt_match.py")
    assert (done.returncode, done.stdout) == (0, "debt: 2 cards on the diff's files\n")


def test_debt_shapes_that_read(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    debt, patch, cards = _files(tmp_path)
    two = (0, "debt: 2 cards on the diff's files\n")
    none = (0, "debt: 0 cards on the diff's files\n")
    # Missing, empty and a lone bad byte: no card, the cards file says `None.`.
    debt.unlink()
    assert _run(capsys, debt, patch, cards) == none
    assert cards.read_text() == f"{_HEADING}\n\nNone.\n"
    for body in (b"", b"\xff\xfe"):
        debt.write_bytes(body)
        assert _run(capsys, debt, patch, cards) == none
    # A bad byte after the cards is replaced, the cards are found; the bad byte is not
    # in them.
    debt.write_bytes(_DEBT.encode() + b"\xff\xfe\n")
    assert _run(capsys, debt, patch, cards) == two
    assert cards.read_text() == f"{_HEADING}\n\n{_A}{_X}"
    # Over 262,144 bytes: read whole. CRLF: the same two cards, with LF ends.
    debt.write_text(_DEBT + "x" * 262_200 + "\n")
    assert _run(capsys, debt, patch, cards) == two
    debt.write_bytes(_DEBT.replace("\n", "\r\n").encode())
    assert _run(capsys, debt, patch, cards) == two
    # A title with ` — ` twice is one card, its whole title kept.
    debt.write_text(_DEBT.replace("a finding", "a — b — c"))
    assert _run(capsys, debt, patch, cards) == two
    assert "- **0001·R1 — a — b — c**\n" in cards.read_text()


def test_debt_shapes_that_do_not(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    debt, patch, cards = _files(tmp_path)
    target = tmp_path / "t.md"
    target.write_text(_DEBT)
    cards.write_text("# t\n")
    debt.unlink()
    debt.symlink_to(target)
    # A link (also a dangling one) and a folder are refused with the read's reason; the
    # cards file stays as it was.
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {debt}: it is a link\n",
    )
    debt.unlink()
    debt.symlink_to(tmp_path / "nowhere")
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {debt}: it is a link\n",
    )
    debt.unlink()
    debt.mkdir()
    assert _run(capsys, debt, patch, cards) == (
        2,
        f"debt: cannot match — {debt}: it is not a file\n",
    )
    assert cards.read_text() == "# t\n"
    debt.rmdir()
    # A FIFO, in a child process.
    os.mkfifo(debt)
    done = _script(debt, patch, cards)
    assert (done.returncode, done.stdout) == (
        2,
        f"debt: cannot match — {debt}: it is not a file\n",
    )
    assert cards.read_text() == "# t\n"
