"""The debt file's writer and parser in the home, each function a case.

Why: 0139-debt design D2 and D3.
"""

import errno
import os
import threading
import time
from pathlib import Path

import pytest
from mflib import debtfile, kept, layout, statefile

_OLD = "- **0001·R1 — old**\n  - **Status:** open\n"
_NEW = "- **0001·R2 — new**\n  - **Status:** open\n"


def _folder(tree: Path) -> Path:
    folder = layout.debt_dir(tree)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _old_file(primary: Path, text: str, name: str = "debt.md") -> Path:
    (primary / ".minions").mkdir(exist_ok=True)
    path = primary / ".minions" / name
    path.write_text(text)
    return path


def test_debtfile_read(tmp_path: Path) -> None:
    debt = tmp_path / "debt.md"
    assert debtfile.read(debt) == ""
    debt.write_bytes(b"# Debt\n\xff\n")
    assert debtfile.read(debt) == "# Debt\n�\n"
    debt.unlink()
    target = tmp_path / "target.md"
    target.write_text("# Debt\n")
    debt.symlink_to(target)
    with pytest.raises(debtfile.Unreadable) as linked:
        debtfile.read(debt)
    assert linked.value.reason == "it is a link"
    cause = linked.value.__cause__
    assert isinstance(cause, OSError)
    assert cause.errno == errno.ELOOP
    debt.unlink()
    debt.mkdir()
    with pytest.raises(debtfile.Unreadable) as folder:
        debtfile.read(debt)
    # why: Linux opens a folder and the read names its kind; macOS refuses the open
    assert folder.value.reason in {"it is not a file", "Is a directory"}
    debt.rmdir()

    os.mkfifo(debt)
    said: list[str] = []

    def piped() -> None:
        try:
            debtfile.read(debt)
        except debtfile.Unreadable as unread:
            said.append(unread.reason)

    reader = threading.Thread(target=piped, daemon=True)
    reader.start()
    # A FIFO opened blocking waits for a writer: the join bounds a red run.
    reader.join(10)
    assert not reader.is_alive()
    assert said == ["it is not a file"]


def test_debtfile_read_holds_the_title_and_the_preamble() -> None:
    assert debtfile.TITLE.pattern == r"^- \*\*([0-9]+·[^\s*]+) — "
    assert debtfile.PREAMBLE == (
        "# Debt\n\n*Deferred work from converge, one heading per change; a paydown"
        " change lists the ids it closes under `debt:`.*\n"
    )


def test_debtfile_ids() -> None:
    text = (
        "# Debt\n\n## 0001-a  \n\n- **0001·R1 — a**\n  - **0001·R9 — no title**\n"
        "-  **0001·R4 — d**\n- **0001·R5 —e**\n### a note\n- **0001·R2 — b**\n"
        "## 0000-z\n\n- **0000·R1 — z**\n## 0001-a\n- **0001·R3 — c**\n"
    )
    assert debtfile.ids(text) == ["0001·R1", "0001·R2", "0000·R1", "0001·R3"]
    # A heading's trailing blanks are forgiven; a section ends at the next `## `.
    assert debtfile.ids(text, "0001-a") == ["0001·R1", "0001·R2", "0001·R3"]
    assert debtfile.ids(text, "0000-z") == ["0000·R1"]
    assert debtfile.ids(text, "0002-b") == []
    assert debtfile.ids("- **0001·R1 — before any heading**\n", "0001-a") == []
    # A form feed or U+2028 inside a line ends no line.
    split = "## 0001-a\n- **0001·R1 — a ## 0000-z**\n- **0001·R2 — b**\n"
    assert debtfile.ids(split, "0001-a") == ["0001·R1", "0001·R2"]


def test_debtfile_title() -> None:
    text = (
        "# Debt\n\n## 0001-a\n\n- **0001·R1 — a**\n- **R2 — unqualified**\n"
        "- **001·R3 — three digits**\n- **0001R4 — no dot**\n- **0001·M1 — spoiled**\n"
        "- **00001·R5 — five digits**\n- **0001· — no id**\n"
        "## 0000-z\n\n- **0000·S1 — z**\n- **S2 — unqualified**\n"
    )
    assert debtfile.ids(text) == ["0001·R1", "001·R3", "0001·M1", "00001·R5", "0000·S1"]
    assert debtfile.ids(text, "0001-a") == ["0001·R1", "001·R3", "0001·M1", "00001·R5"]
    assert debtfile.count(text) == 5
    assert debtfile.count(text, "0001-a") == 4
    assert debtfile.count(text, "0000-z") == 1
    assert debtfile.count(text, "0002-b") == 0
    assert debtfile.count("") == 0
    assert debtfile.card_id("- **R2 — unqualified**\n") == ""


def test_debtfile_title_width() -> None:
    for number in ["1", "10000"]:
        card = debtfile.qualify(
            ["- **R1 — a title**", "  - **Status:** open"], "R1", f"{number}·R1"
        )
        assert debtfile.ids(card) == [f"{number}·R1"]
        assert debtfile.blocks(card) == [card]


def test_debtfile_blocks() -> None:
    text = (
        "# Debt\n\n## 0001-a\n\n"
        "- **0001·R1 — a**\n  - **Status:** open\n\n  - **Round:** 1\n"
        "- **0001·R2 — b**\n  - **Status:** open\n"
        "### a note\n  - **Round:** 2\n"
        "- **0001·R3 — c**\n\nloose prose\n  - **Round:** 3\n"
        "- **R4 — unqualified**\n  - **Status:** open\n"
    )
    assert debtfile.blocks(text) == [
        "- **0001·R1 — a**\n  - **Status:** open\n\n  - **Round:** 1\n",
        "- **0001·R2 — b**\n  - **Status:** open\n",
        "- **0001·R3 — c**\n",
    ]
    assert debtfile.blocks("# Debt\n\nno card\n") == []
    assert debtfile.card_id("- **0113·S4 — a title**\n  - x\n") == "0113·S4"
    assert debtfile.card_id("  - **0113·S4 — indented**\n") == ""
    assert debtfile.card_id("") == ""


def test_debtfile_match() -> None:
    patch = (
        "diff --git a/old.md b/new.md\n--- a/old.md\n"
        "diff --git a/src/a.py b/src/a.py\n"
        "not diff --git a/x.md b/x.md\n"
    )
    assert debtfile.paths(patch) == {"old.md", "new.md", "src/a.py"}
    assert debtfile.paths("") == set()
    card = (
        "- **0001·R1 — a**\n"
        "  - **What it affects:** `docs/x.md` and `src/a.py:12-14`.\n"
    )
    assert debtfile.matched(card, {"src/a.py"})
    assert debtfile.matched(card, {"docs/x.md"})
    assert not debtfile.matched(card, {"src/b.py"})
    flush = "- **0001·R1 — a**\n- **What it affects:** `src/a.py`.\n"
    assert not debtfile.matched(flush, {"src/a.py"})
    assert not debtfile.matched("- **0001·R1 — a**\n", {"src/a.py"})
    assert debtfile.page([]) == "# Debt cards on the diff's files\n\nNone.\n"
    assert debtfile.page([card, card]) == (
        f"# Debt cards on the diff's files\n\n{card}{card}"
    )


def test_debtfile_filed() -> None:
    assert debtfile.filed("# Debt\n", "0001-a", []) == "# Debt\n"
    assert debtfile.filed("# Debt\n\n", "0001-a", [_NEW]) == (
        f"# Debt\n\n## 0001-a\n\n{_NEW}"
    )
    # A heading with trailing blanks is found, and no second one is written.
    blank = f"# Debt\n\n## 0001-a  \n\n{_OLD}"
    assert debtfile.filed(blank, "0001-a", [_NEW]) == f"{blank}{_NEW}"
    assert debtfile.filed(blank, "0001-ab", [_NEW]) == (
        f"{blank.rstrip()}\n\n## 0001-ab\n\n{_NEW}"
    )
    # A `### ` line is inside; the cards go after the last non-blank line.
    inner = f"# Debt\n\n## 0001-a\n\n{_OLD}### a note\n"
    other = "## 0000-z\n\n- **0000·R1 — z**\n"
    assert debtfile.filed(f"{inner}\n\n{other}", "0001-a", [_NEW]) == (
        f"{inner}{_NEW}\n\n{other}"
    )
    assert debtfile.filed(f"{inner}{other}", "0001-a", [_NEW]) == (
        f"{inner}{_NEW}\n{other}"
    )
    assert debtfile.filed(f"{inner}\n", "0001-a", [_NEW]) == f"{inner}{_NEW}\n"
    assert debtfile.filed("## 0001-a", "0001-a", [_NEW]) == f"## 0001-a\n{_NEW}"


def test_debtfile_unfiled() -> None:
    gapped = "- **0001·R3 — gapped**\n  - **Status:** open\n\n  - **Round:** 1\n"
    text = (
        f"# Debt\n\n## 0001-a\n\n{_OLD}{gapped}{_NEW}\n## 0000-z\n\n- **0000·R1 — z**\n"
    )
    # The card's extent holds its blank line and its indented lines, the id whole.
    assert debtfile.unfiled(text, "0001·R3") == (
        f"# Debt\n\n## 0001-a\n\n{_OLD}{_NEW}\n## 0000-z\n\n- **0000·R1 — z**\n"
    )
    # An emptied section loses its heading.
    alone = f"# Debt\n\n## 0001-a\n\n{_OLD}\n## 0000-z\n\n- **0000·R1 — z**\n"
    assert debtfile.unfiled(alone, "0001·R1") == (
        "# Debt\n\n## 0000-z\n\n- **0000·R1 — z**\n"
    )
    assert debtfile.unfiled(f"{_OLD}", "0001·R1") == ""
    with pytest.raises(StopIteration):
        debtfile.unfiled(text, "0001·R")


def test_debtfile_clear() -> None:
    text = f"# Debt\n\n## 0001-a\n\n{_OLD}{_NEW}\n## 0000-z\n\n- **0000·R1 — z**\n"
    assert debtfile.clear(text, []) == text
    assert debtfile.clear(text, ["0001·R2", "0000·R1"]) == (
        f"# Debt\n\n## 0001-a\n\n{_OLD}\n"
    )
    assert debtfile.clear(text, ["0001·R1", "0001·R2"]) == (
        "# Debt\n\n## 0000-z\n\n- **0000·R1 — z**\n"
    )
    with pytest.raises(StopIteration):
        debtfile.clear(text, ["0001·R1", "0001·R1"])


def test_debtfile_spoiled() -> None:
    where = ".minions/changes/0001-a/adversarial.md"
    card = debtfile.spoiled("0001", 2, "adversarial", "no verdict", 3, "0001-a", where)
    assert card.startswith(
        "- **0001·M2 — adversarial's findings file was malformed after a rewrite**\n"
    )
    assert debtfile.ids(card) == ["0001·M2"]
    assert f"  - **What it affects:** `{where}`.\n" in card
    assert "  - **Evidence:** no verdict · read.\n" in card
    assert "  - **Round:** 3\n" in card
    assert "  - **Trigger:** the release of 0001-a.\n" in card
    assert f"  - **Still true?** read `{where}` against the contract.\n" in card
    assert card.endswith("  - **Related:** none.\n  - **Status:** open\n")


def test_debtfile_qualify() -> None:
    lines = ["- **R2 — a title, R2 — kept**", "  - **Status:** open"]
    assert debtfile.qualify(lines, "R2", "0001·R2") == (
        "- **0001·R2 — a title, R2 — kept**\n  - **Status:** open\n"
    )
    assert debtfile.qualify(["- **S1 — b**"], "R2", "0001·R2") == "- **S1 — b**\n"


def test_debtfile_lock(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    held = tmp_path / "debt.lock"
    assert debtfile.LOCK_POLL == 5
    with debtfile.lock(held):
        assert held.is_dir()
    assert not os.path.lexists(held)
    with pytest.raises(RuntimeError), debtfile.lock(held):
        raise RuntimeError
    assert not os.path.lexists(held)

    waits: list[float] = []
    monkeypatch.setattr(time, "sleep", waits.append)
    held.mkdir()
    with pytest.raises(debtfile.Held), debtfile.lock(held):
        pass
    assert waits == []
    with pytest.raises(debtfile.Held), debtfile.lock(held, 12):
        pass
    assert waits == [5, 5, 5]
    assert held.is_dir()

    waits.clear()
    monkeypatch.setattr(time, "sleep", lambda s: (waits.append(s), held.rmdir()))
    with debtfile.lock(held, 600):
        assert held.is_dir()
    assert waits == [5]
    assert not os.path.lexists(held)


def _age(path: Path, seconds: float) -> None:
    at = time.time() - seconds
    os.utime(path, (at, at), follow_symlinks=False)


def test_debtfile_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    held = tmp_path / "debt.lock"
    owner = held / "owner"
    with debtfile.lock(held) as first:
        token = owner.read_text()
        assert first.token == token and first.holds()
        assert oct(owner.stat().st_mode & 0o777) == "0o600"
    assert not os.path.lexists(held)
    with debtfile.lock(held) as second:
        assert second.token != token

    # The renewal sets the lock's time; a run's start then leaves a live hold.
    with debtfile.lock(held) as holder:
        _age(held, 700)
        holder.renew()
        assert debtfile.break_stale(held, 600) is None
        assert held.is_dir() and holder.holds()

    # A lock broken and taken by another stands after the release, and no error.
    with debtfile.lock(held) as holder:
        owner.unlink()
        held.rmdir()
        held.mkdir()
        owner.write_text("another\n")
        _age(held, 700)
        holder.renew()
        assert not holder.holds()
    assert owner.read_text() == "another\n"
    assert debtfile.break_stale(held, 600) is not None
    # A lock gone is no error.
    with debtfile.lock(held) as holder:
        owner.unlink()
        held.rmdir()
        holder.renew()
    assert not os.path.lexists(held)

    # A token that cannot be written takes no lock.
    def refused(*_: object) -> int:
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(os, "open", refused)
    with pytest.raises(OSError, match="No space"), debtfile.lock(held):
        pass
    monkeypatch.undo()
    assert not os.path.lexists(held)


def test_debtfile_token_break_stale(tmp_path: Path) -> None:
    held = tmp_path / "debt.lock"
    assert debtfile.break_stale(held, 600) is None
    held.write_text("")
    _age(held, 700)
    assert debtfile.break_stale(held, 600) is None
    held.unlink()
    held.symlink_to(tmp_path)
    _age(held, 700)
    assert debtfile.break_stale(held, 600) is None
    assert held.is_symlink()
    held.unlink()

    held.mkdir()
    (held / "owner").write_text("x\n")
    _age(held, 600)
    assert debtfile.break_stale(held, 600) is None
    _age(held, 601)
    assert debtfile.break_stale(held, 600) == 601
    assert not os.path.lexists(held)
    # A lock with no owner, the release prose's, is broken as any other.
    held.mkdir()
    _age(held, 700)
    assert debtfile.break_stale(held, 600) == 700
    assert not os.path.lexists(held)

    held.mkdir()
    (held / "owner").write_text("x\n")
    (held / "other").write_text("")
    _age(held, 700)
    assert debtfile.break_stale(held, 600) is None
    assert sorted(os.listdir(held)) == ["other", "owner"]
    (held / "other").unlink()
    (held / "owner").unlink()
    (held / "owner").mkdir()
    _age(held, 700)
    assert debtfile.break_stale(held, 600) is None
    assert (held / "owner").is_dir()


def test_debtfile_write(tmp_path: Path) -> None:
    debt = tmp_path / "debt.md"
    debtfile.write(debt, "# Debt\n")
    assert debt.read_text() == "# Debt\n"
    target = tmp_path / "target.md"
    target.write_text("kept\n")
    debt.unlink()
    debt.symlink_to(target)
    with pytest.raises(statefile.WriteFailed) as failed:
        debtfile.write(debt, "# Debt\n")
    assert failed.value.error.errno == errno.ELOOP
    assert target.read_text() == "kept\n"

    held = tmp_path / "held"
    held.mkdir()
    fd = os.open(held, os.O_RDONLY | os.O_DIRECTORY)
    try:
        debtfile.write(Path("debt.md"), "# Held\n", folder=fd)
        (held / "link").symlink_to(held / "debt.md")
        with pytest.raises(statefile.WriteFailed):
            debtfile.write(Path("link"), "# Held\n", folder=fd)
    finally:
        os.close(fd)
    assert (held / "debt.md").read_text() == "# Held\n"


def test_a_folder_is_read_by_the_strict_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert debtfile.folder_cards(tmp_path) == ({}, [])
    folder = _folder(tmp_path)
    (folder / "0001-R1.md").write_text(_OLD)
    (folder / "0001-R2.md").write_text(_NEW)
    (tmp_path / "target.md").write_text(_OLD)
    (folder / "0002-R1.md").symlink_to(tmp_path / "target.md")
    (folder / "0003-R1.md").write_bytes(b"- **0003\xb7R1 \xff")
    (folder / "0004-R1.md").write_bytes(b"x" * (kept.BOUND + 1))
    (folder / "0005-R1.md").mkdir()
    found = debtfile.folder_cards(tmp_path)
    assert found.cards == {"0001·R1": _OLD, "0001·R2": _NEW}
    assert found.bad == [
        ".factory/debt/0002-R1.md: it is a link",
        ".factory/debt/0003-R1.md: it is not UTF-8",
        f".factory/debt/0004-R1.md: it is over {kept.BOUND} bytes",
        ".factory/debt/0005-R1.md: it is not a file",
    ]
    (folder / "0004-R1.md").write_bytes(b"x" * kept.BOUND)
    assert "0004·R1" in debtfile.folder_cards(tmp_path).cards

    def failing(fd: int) -> list[str]:
        raise OSError(errno.EIO, "Input/output error")

    monkeypatch.setattr(os, "listdir", failing)
    with pytest.raises(debtfile.Unreadable) as unread:
        debtfile.folder_cards(tmp_path)
    assert unread.value.reason == ".factory/debt: Input/output error"


def test_a_folder_that_cannot_be_opened_is_refused_by_its_part(tmp_path: Path) -> None:
    (tmp_path / "elsewhere").mkdir()
    (tmp_path / ".factory").symlink_to(tmp_path / "elsewhere")
    with pytest.raises(debtfile.Unreadable) as outer:
        debtfile.folder_cards(tmp_path)
    assert outer.value.reason == ".factory: it is a link"
    (tmp_path / ".factory").unlink()
    (tmp_path / ".factory").mkdir()
    (tmp_path / ".factory" / "debt").symlink_to(tmp_path / "elsewhere")
    with pytest.raises(debtfile.Unreadable) as inner:
        debtfile.folder_cards(tmp_path)
    assert inner.value.reason == ".factory/debt: it is a link"
    (tmp_path / ".factory" / "debt").unlink()
    (tmp_path / ".factory" / "debt").write_text("")
    with pytest.raises(debtfile.Unreadable) as file:
        debtfile.folder_cards(tmp_path)
    assert file.value.reason.startswith(".factory/debt: ")
    nul = Path(f"{tmp_path}\x00x")
    with pytest.raises(debtfile.Unreadable) as nulled:
        debtfile.folder_cards(nul)
    assert nulled.value.reason.startswith(".factory/debt: ")
    assert "null" in nulled.value.reason


def test_a_dot_name_is_passed_by_and_a_wrong_case_name_is_bad(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    (folder / ".DS_Store").write_bytes(b"\x00\xff")
    (folder / "0001-R1.md").write_text(_OLD)
    (folder / "0162-s3.md").write_text(_NEW)
    (folder / "0162-S3.txt").write_text(_NEW)
    (folder / "README.md").write_text("x")
    found = debtfile.folder_cards(tmp_path)
    assert list(found.cards) == ["0001·R1"]
    assert found.bad == [
        ".factory/debt/0162-S3.txt: it is not a card's name",
        ".factory/debt/0162-s3.md: it is not a card's name",
        ".factory/debt/README.md: it is not a card's name",
    ]


def test_the_old_file_is_read_strictly(tmp_path: Path) -> None:
    assert debtfile.old_cards(tmp_path) == {}
    body = f"# Debt\n\n## 0001-a\n\n{_OLD}{_NEW}"
    old = _old_file(tmp_path, body)
    assert debtfile.old_cards(tmp_path) == {"0001·R1": _OLD, "0001·R2": _NEW}
    old.unlink()
    _old_file(tmp_path, _OLD, "backlog.md")
    assert debtfile.old_cards(tmp_path) == {"0001·R1": _OLD}
    _old_file(tmp_path, _NEW)
    with pytest.raises(debtfile.Unreadable) as both:
        debtfile.old_cards(tmp_path)
    assert both.value.reason == ".minions/debt.md and .minions/backlog.md both stand"
    (tmp_path / ".minions" / "backlog.md").unlink()
    debt = tmp_path / ".minions" / "debt.md"
    debt.write_bytes(b"- **0001\xb7R1 \xff\n")
    with pytest.raises(debtfile.Unreadable) as bad:
        debtfile.old_cards(tmp_path)
    assert bad.value.reason == ".minions/debt.md: it is not UTF-8"
    debt.write_bytes(b"x" * (kept.REPOS_BOUND + 1))
    with pytest.raises(debtfile.Unreadable) as big:
        debtfile.old_cards(tmp_path)
    assert big.value.reason == f".minions/debt.md: it is over {kept.REPOS_BOUND} bytes"
    debt.write_bytes(b"x" * kept.REPOS_BOUND)
    assert debtfile.old_cards(tmp_path) == {}
    debt.unlink()
    debt.symlink_to(tmp_path / "missing.md")
    with pytest.raises(debtfile.Unreadable) as linked:
        debtfile.old_cards(tmp_path)
    assert linked.value.reason == ".minions/debt.md: it is a link"
    debt.unlink()
    debt.mkdir()
    with pytest.raises(debtfile.Unreadable) as folder:
        debtfile.old_cards(tmp_path)
    assert folder.value.reason == ".minions/debt.md: it is not a file"
    debt.rmdir()
    nul = Path(f"{tmp_path}\x00x")
    with pytest.raises(debtfile.Unreadable) as nulled:
        debtfile.old_cards(nul)
    assert nulled.value.reason.startswith(".minions/debt.md: ")
    assert "null" in nulled.value.reason


def test_the_old_file_as_a_pipe_is_refused_and_does_not_block(tmp_path: Path) -> None:
    (tmp_path / ".minions").mkdir()
    os.mkfifo(tmp_path / ".minions" / "debt.md")
    said: list[str] = []

    def piped() -> None:
        try:
            debtfile.old_cards(tmp_path)
        except debtfile.Unreadable as unread:
            said.append(unread.reason)

    reader = threading.Thread(target=piped, daemon=True)
    reader.start()
    # A FIFO opened blocking waits for a writer: the join bounds a red run.
    reader.join(10)
    assert not reader.is_alive()
    assert said == [".minions/debt.md: it is not a file"]


def test_the_pool_is_the_union_by_id_the_folders_card_winning() -> None:
    folder = {"0001·R1": "folder", "0002·S1": "only"}
    old = {"0001·R1": "old", "0003·R1": "old only"}
    assert debtfile.pool(folder, old) == {
        "0001·R1": "folder",
        "0002·S1": "only",
        "0003·R1": "old only",
    }
    assert debtfile.pool({}, {}) == {}


def test_a_changes_cards_are_those_of_its_number() -> None:
    cards = {"0162·S3": "a", "0162·R1": "b", "0157·S2": "c", "01620·R1": "d"}
    assert debtfile.change_cards(cards, "0162-todo") == {"0162·S3": "a", "0162·R1": "b"}
    assert debtfile.change_cards(cards, "0162") == {"0162·S3": "a", "0162·R1": "b"}
    assert debtfile.change_cards(cards, "0001-none") == {}


def test_the_skip_set_keeps_a_taken_id_out_of_a_writers_old_file() -> None:
    skip = debtfile.skip_set(["0001·R1"], ["0002·R1"], iter(["0003·R1"]))
    assert skip == {"0001·R1", "0002·R1", "0003·R1"}
    old = {ident: "old" for ident in ("0001·R1", "0002·R1", "0003·R1", "0004·R1")}
    assert debtfile.pool({"0003·R1": "kept"}, old, skip) == {
        "0003·R1": "kept",
        "0004·R1": "old",
    }
    assert debtfile.pool({}, old) == old


def test_a_card_is_written_once(tmp_path: Path) -> None:
    assert debtfile.write_card(tmp_path, "0162·S3", "- **0162·S3 — é**\r\n") is True
    card = layout.debt_dir(tmp_path) / "0162-S3.md"
    assert card.read_bytes() == "- **0162·S3 — é**\r\n".encode()
    assert debtfile.write_card(tmp_path, "0162·S3", "another\n") is False
    assert card.read_bytes() == "- **0162·S3 — é**\r\n".encode()
    card.unlink()
    card.symlink_to(tmp_path / "target.md")
    assert debtfile.write_card(tmp_path, "0162·S3", "x\n") is False
    assert not (tmp_path / "target.md").exists()


def test_a_card_that_cannot_be_written_names_its_file(tmp_path: Path) -> None:
    with pytest.raises(debtfile.Unwritten) as lone:
        debtfile.write_card(tmp_path, "0001·R1", "\ud800")
    assert lone.value.reason.startswith(".factory/debt/0001-R1.md: ")
    with pytest.raises(debtfile.Unwritten) as nul:
        debtfile.write_card(tmp_path, "0001·R\x001", "x\n")
    assert nul.value.reason.startswith(".factory/debt/0001-R\x001.md: ")
    assert "null" in nul.value.reason
    tree = tmp_path / "tree"
    (tmp_path / "elsewhere").mkdir()
    tree.mkdir()
    (tree / ".factory").symlink_to(tmp_path / "elsewhere")
    with pytest.raises(debtfile.Unwritten) as linked:
        debtfile.write_card(tree, "0001·R1", "x\n")
    assert linked.value.reason == ".factory: it is a link"
    assert list((tmp_path / "elsewhere").iterdir()) == []


def test_a_card_file_is_taken_out_by_its_id(tmp_path: Path) -> None:
    assert debtfile.take_out(tmp_path, "0001·R1") is False
    folder = _folder(tmp_path)
    assert debtfile.take_out(tmp_path, "0001·R1") is False
    (folder / "0001-R1.md").write_text(_OLD)
    (folder / "0001-R2.md").write_text(_NEW)
    assert debtfile.take_out(tmp_path, "0001·R1") is True
    assert sorted(path.name for path in folder.iterdir()) == ["0001-R2.md"]
    (folder / "0001-R1.md").mkdir()
    (folder / "0001-R1.md" / "inner").write_text("x")
    with pytest.raises(debtfile.Unwritten) as held:
        debtfile.take_out(tmp_path, "0001·R1")
    assert held.value.reason.startswith(".factory/debt/0001-R1.md: ")
    (folder / "0001-R1.md" / "inner").unlink()
    (folder / "0001-R1.md").rmdir()
    (folder / "0001-R1.md").symlink_to(tmp_path / "target.md")
    assert debtfile.take_out(tmp_path, "0001·R1") is True
    assert (folder / "0001-R2.md").read_text() == _NEW
    (tmp_path / ".factory").rename(tmp_path / "moved")
    (tmp_path / ".factory").symlink_to(tmp_path / "moved")
    with pytest.raises(debtfile.Unwritten) as linked:
        debtfile.take_out(tmp_path, "0001·R2")
    assert linked.value.reason == ".factory: it is a link"
    assert (tmp_path / "moved" / "debt" / "0001-R2.md").exists()


def test_the_copy_writes_the_missing_cards_once(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    (folder / "0001-R1.md").write_text("folder\n")
    old = {"0001·R1": _OLD, "0001·R2": _NEW, "0001·R3": "skipped\n"}
    assert debtfile.copy(tmp_path, old, {"0001·R3"}) == ["0001·R2"]
    assert (folder / "0001-R1.md").read_text() == "folder\n"
    assert (folder / "0001-R2.md").read_text() == _NEW
    assert not (folder / "0001-R3.md").exists()
    assert debtfile.copy(tmp_path, old, {"0001·R3"}) == []
    assert debtfile.copy(tmp_path / "other", old, set()) == [
        "0001·R1",
        "0001·R2",
        "0001·R3",
    ]
