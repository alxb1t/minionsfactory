"""Unit cases of `skills/mflib/marks.py`, each on a planted change folder.

Why: 0154-marks design D2, D4, D5 and D6.
"""

import errno
import os
import stat
from pathlib import Path

import pytest
from mflib import layout, marks

_CHANGE = "0001-todo"
_SHA = "a" * 40


def _folder(primary: Path) -> Path:
    """Return the change's folder under `primary`, made."""
    folder = layout.change_dir(primary, _CHANGE)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def _plant(primary: Path, name: str, shape: str, text: str = "") -> Path:
    """Make the mark `name` a `shape` holding `text`; return its path."""
    path = _folder(primary) / name
    other = primary / f".other-{name}"
    if shape == "file":
        path.write_text(text)
    elif shape == "binary":
        path.write_bytes(text.encode() + b"\xff\xfe\n")
    elif shape == "link":
        other.write_text(text)
        path.symlink_to(other)
    elif shape == "dangling":
        path.symlink_to(primary / ".nowhere")
    elif shape == "hard":
        other.write_text(text)
        os.link(other, path)
    elif shape == "pipe":
        os.mkfifo(path)
    else:
        assert shape == "folder", shape
        path.mkdir()
    return path


def _link_folder(primary: Path) -> None:
    """Make the change's folder a link to another folder."""
    elsewhere = primary / "elsewhere"
    elsewhere.mkdir()
    changes = layout.run_dir(primary) / layout.CHANGES
    changes.mkdir(parents=True)
    (changes / _CHANGE).symlink_to(elsewhere)


def test_names_are_the_files() -> None:
    assert (marks.BUILD_DONE, marks.BUILD_HALT, marks.BUILD_CLOSING) == (
        "build.done",
        "build.halt",
        "build.closing",
    )
    assert (marks.BUILD_SIMPLIFIED, marks.BUILD_NOTES, marks.STACKED_ON) == (
        "build.simplified",
        "build-notes.md",
        "stacked-on",
    )
    assert (marks.CUT_HALT, marks.CUT_RED, marks.INTEGRATE_MD) == (
        "cut.halt",
        "cut.red",
        "integrate.md",
    )
    assert (
        marks.INTEGRATE_RED,
        marks.INTEGRATE_SETTLED,
        marks.INTEGRATE_RESOLVED,
    ) == ("integrate.red", "integrate.settled", "integrate.resolved")
    assert (marks.RELEASE_HELD, marks.RELEASE_FLAG, marks.RELEASE_PRE) == (
        "release.held",
        "release.flag",
        "release.pre",
    )
    assert (marks.RESCUE, marks.REPLAN, marks.PLAN_CHECK, marks.GATE_RED) == (
        "rescue.md",
        "replan.mark",
        "plan-check.txt",
        "gate.red",
    )
    assert (marks.BOUND, marks.NOTES_BOUND) == (65536, 1048576)
    assert marks.discarded(2) == "release.discarded.2.patch"


def test_read_takes_a_regular_file_of_utf8_within_its_bound(tmp_path: Path) -> None:
    assert marks.read(tmp_path, _CHANGE, marks.GATE_RED) is None
    _folder(tmp_path)
    assert marks.read(tmp_path, _CHANGE, marks.GATE_RED) is None
    path = _plant(tmp_path, marks.GATE_RED, "file", "a" * 8)
    assert marks.read(tmp_path, _CHANGE, marks.GATE_RED, 8) == "a" * 8
    path.unlink()
    _plant(tmp_path, marks.GATE_RED, "hard", "kept\n")
    assert marks.read(tmp_path, _CHANGE, marks.GATE_RED) == "kept\n"


@pytest.mark.parametrize(
    ("shape", "text", "said"),
    [
        ("link", "x", "it is a link"),
        ("dangling", "", "it is a link"),
        ("folder", "", "it is not a regular file"),
        ("pipe", "", "it is not a regular file"),
        ("file", "a" * 9, "it is over 8 bytes"),
        ("binary", "x", "it is not UTF-8"),
    ],
)
def test_read_breaks_on_what_it_does_not_take(
    tmp_path: Path, shape: str, text: str, said: str
) -> None:
    _plant(tmp_path, marks.GATE_RED, shape, text)
    with pytest.raises(marks.Broken, match=f"^gate.red cannot be read: {said}$"):
        marks.read(tmp_path, _CHANGE, marks.GATE_RED, 8)


def test_read_breaks_on_a_linked_change_folder(tmp_path: Path) -> None:
    _link_folder(tmp_path)
    (tmp_path / "elsewhere" / marks.GATE_RED).write_text("x\n")
    with pytest.raises(marks.Broken, match=r"^gate\.red cannot be read: its folder "):
        marks.read(tmp_path, _CHANGE, marks.GATE_RED)


@pytest.mark.parametrize(
    ("text", "head"),
    [
        ("head: abc1234\n", "abc1234"),
        (f"x\nhead:\t{_SHA} \r\n", _SHA),
        ("head: abc123\n", None),
        (f"head: {_SHA}0\n", None),
        ("head: ABC1234\n", None),
        ("head: HEAD\n", None),
        ("head: abc1234 x\n", None),
        (" head: abc1234\n", None),
        ("", None),
    ],
)
def test_head_of_takes_7_to_40_hex_digits(text: str, head: str | None) -> None:
    assert marks.head_of(text) == head


def test_head_of_reads_the_one_head_line_beside_a_header_line() -> None:
    assert marks.head_of("gate red\n2026-12-09\nhead: abc1234\n") == "abc1234"
    assert marks.head_of(f"sub-task: 1.2\nstop: 3\nevidence: x\nhead: {_SHA}\n") == _SHA
    assert marks.head_of("# title\n\nhead: abc1234\n\nnote\n") == "abc1234"
    assert marks.head_of("see head: abc1234\nhead: def5678\n") == "def5678"


def test_done_head_reads_one_head_on_its_line(tmp_path: Path) -> None:
    assert marks.done_head(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.BUILD_DONE, "file", "head: abc1234\nsimplify: x\n")
    assert marks.done_head(tmp_path, _CHANGE) == "abc1234"
    for text in ("head:\n", "head: abc1234\nhead: def5678\n", "head:\n  abc1234\n"):
        path.write_text(text)
        assert marks.done_head(tmp_path, _CHANGE) is None, text


@pytest.mark.parametrize(
    ("shape", "head"),
    [("link", None), ("hard", "abc1234"), ("binary", None), ("folder", None)],
)
def test_done_head_reads_through_no_link_and_no_bad_byte(
    tmp_path: Path, shape: str, head: str | None
) -> None:
    _plant(tmp_path, marks.BUILD_DONE, shape, "head: abc1234\n")
    assert marks.done_head(tmp_path, _CHANGE) == head


def test_simplified_head_reads_one_head_through_no_link(tmp_path: Path) -> None:
    assert marks.simplified_head(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.BUILD_SIMPLIFIED, "file", "head: abc1234\n")
    assert marks.simplified_head(tmp_path, _CHANGE) == "abc1234"
    path.unlink()
    _plant(tmp_path, marks.BUILD_SIMPLIFIED, "link", "head: abc1234\n")
    assert marks.simplified_head(tmp_path, _CHANGE) is None


def test_red_head_reads_one_head_and_breaks_on_a_link(tmp_path: Path) -> None:
    assert marks.red_head(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.INTEGRATE_RED, "file", "gate red\nhead:\nabc\n")
    assert marks.red_head(tmp_path, _CHANGE) is None
    path.write_text("head: \tabc1234\r\n")
    assert marks.red_head(tmp_path, _CHANGE) == "abc1234"
    path.write_text("head: abc1234\nhead: def5678\n")
    assert marks.red_head(tmp_path, _CHANGE) is None
    path.unlink()
    _plant(tmp_path, marks.INTEGRATE_RED, "link", "head: abc1234\n")
    with pytest.raises(marks.Broken, match=r"^integrate\.red cannot be read: "):
        marks.red_head(tmp_path, _CHANGE)


def test_build_halt_reads_its_keys_the_last_of_each(tmp_path: Path) -> None:
    assert marks.build_halt(tmp_path, _CHANGE) is None
    text = "sub-task: 1.2  a\nstop: 3\nstop: 4\nhead: abc1234 \nevidence: x\n"
    path = _plant(tmp_path, marks.BUILD_HALT, "file", text)
    assert marks.build_halt(tmp_path, _CHANGE) == ("1.2  a", "4", "abc1234")
    path.write_text("sub-task: 1.2\nstop:\nhead: abc1234\n")
    assert marks.build_halt(tmp_path, _CHANGE) is None
    path.write_text("sub-task: 1.2\nstop: 3\nhead: old\nhead: abc1234\n")
    assert marks.build_halt(tmp_path, _CHANGE) is None


def test_build_halt_breaks_on_a_bad_byte(tmp_path: Path) -> None:
    _plant(tmp_path, marks.BUILD_HALT, "binary", "sub-task: 1\nstop: 3\nhead: a\n")
    with pytest.raises(marks.Broken, match=r"^build\.halt cannot be read: "):
        marks.build_halt(tmp_path, _CHANGE)


def test_stacked_head_takes_a_full_sha_alone(tmp_path: Path) -> None:
    assert marks.stacked_head(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.STACKED_ON, "file", f"{_SHA} more\n")
    assert marks.stacked_head(tmp_path, _CHANGE) == _SHA
    path.write_text("abc1234\n")
    assert marks.stacked_head(tmp_path, _CHANGE) is None
    path.write_text("")
    assert marks.stacked_head(tmp_path, _CHANGE) is None


@pytest.mark.parametrize("word", [f"{_SHA}0", _SHA[:-1]])
def test_stacked_head_refuses_a_word_of_41_hex_digits(
    tmp_path: Path, word: str
) -> None:
    path = _plant(tmp_path, marks.STACKED_ON, "file", f"{word}\n")
    assert marks.stacked_head(tmp_path, _CHANGE) is None
    path.write_text(f"{_SHA}\n")
    assert marks.stacked_head(tmp_path, _CHANGE) == _SHA


def test_cutter_halt_strips_and_cuts_its_first_line(tmp_path: Path) -> None:
    assert marks.cutter_halt(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.CUT_HALT, "file", f"  {'w' * 400}  \nnext\n")
    assert marks.cutter_halt(tmp_path, _CHANGE) == "w" * 300
    path.write_text("")
    assert marks.cutter_halt(tmp_path, _CHANGE) == ""


@pytest.mark.parametrize("shape", ["link", "binary", "folder"])
def test_cutter_halt_breaks_on_a_mark_it_cannot_read(
    tmp_path: Path, shape: str
) -> None:
    _plant(tmp_path, marks.CUT_HALT, shape, "a halt\n")
    with pytest.raises(marks.Broken, match=r"^cut\.halt cannot be read: "):
        marks.cutter_halt(tmp_path, _CHANGE)


def test_plan_check_text_reads_up_to_the_notes_bound(tmp_path: Path) -> None:
    assert marks.plan_check_text(tmp_path, _CHANGE) is None
    path = _plant(tmp_path, marks.PLAN_CHECK, "file", "x" * marks.NOTES_BOUND)
    assert marks.plan_check_text(tmp_path, _CHANGE) == "x" * marks.NOTES_BOUND
    path.write_text("x" * (marks.NOTES_BOUND + 1))
    assert marks.plan_check_text(tmp_path, _CHANGE) is None


@pytest.mark.parametrize("shape", ["link", "folder", "binary"])
def test_plan_check_text_is_none_for_a_mark_it_cannot_read(
    tmp_path: Path, shape: str
) -> None:
    _plant(tmp_path, marks.PLAN_CHECK, shape, "base: a\n")
    assert marks.plan_check_text(tmp_path, _CHANGE) is None


def test_release_pre_reads_its_keys(tmp_path: Path) -> None:
    assert marks.release_pre(tmp_path, _CHANGE) is None
    text = "tag : v1.2.0\nversion: v1\nversion: v1.2\ngate: 9\nhead: abc1234\nnote\n"
    _plant(tmp_path, marks.RELEASE_PRE, "file", text)
    assert marks.release_pre(tmp_path, _CHANGE) == {
        "tag": "v1.2.0",
        "version": "v1.2",
        "gate": "9",
        "head": "abc1234",
    }


@pytest.mark.parametrize(
    ("text", "key"),
    [
        ("tag: v1.2.0\nversion:\n", "version"),
        ("tag: v1\nversion: v1\ngate: 9\nhead: abc1234\nhead: def5678\n", "head"),
        ("tag: v1\nversion: v1\ngate: 9\nhead: a:b\n", "head"),
    ],
)
def test_release_pre_without_a_key_is_broken(
    tmp_path: Path, text: str, key: str
) -> None:
    _plant(tmp_path, marks.RELEASE_PRE, "file", text)
    with pytest.raises(marks.Broken, match=rf"^release\.pre has no {key}:$"):
        marks.release_pre(tmp_path, _CHANGE)


def test_release_pre_that_cannot_be_read_is_broken(tmp_path: Path) -> None:
    _plant(tmp_path, marks.RELEASE_PRE, "link", "tag: v1.2.0\n")
    with pytest.raises(marks.Broken, match=r"^release\.pre cannot be read: "):
        marks.release_pre(tmp_path, _CHANGE)


@pytest.mark.parametrize(
    ("shape", "standing", "there"),
    [
        ("file", True, True),
        ("hard", True, True),
        ("link", False, True),
        ("dangling", False, True),
        ("folder", False, True),
        ("pipe", False, True),
    ],
)
def test_stands_follows_no_link_and_present_takes_anything(
    tmp_path: Path, shape: str, standing: bool, there: bool
) -> None:
    assert not marks.stands(tmp_path, _CHANGE, marks.RELEASE_HELD)
    assert not marks.present(tmp_path, _CHANGE, marks.RELEASE_FLAG)
    _plant(tmp_path, marks.RELEASE_HELD, shape)
    _plant(tmp_path, marks.RELEASE_FLAG, shape)
    assert marks.stands(tmp_path, _CHANGE, marks.RELEASE_HELD) is standing
    assert marks.present(tmp_path, _CHANGE, marks.RELEASE_FLAG) is there


@pytest.mark.parametrize("shape", ["link", "dangling", "folder", "pipe"])
def test_standing_breaks_on_a_stop_mark_it_cannot_read(
    tmp_path: Path, shape: str
) -> None:
    assert not marks.standing(tmp_path, _CHANGE, marks.INTEGRATE_MD)
    _plant(tmp_path, marks.INTEGRATE_MD, "file", "a note\n")
    assert marks.standing(tmp_path, _CHANGE, marks.INTEGRATE_MD)
    _plant(tmp_path, marks.RELEASE_HELD, shape, "no\n")
    with pytest.raises(marks.Broken, match=r"^release\.held cannot be read: "):
        marks.standing(tmp_path, _CHANGE, marks.RELEASE_HELD)


def test_mtime_is_of_a_regular_file_by_lstat(tmp_path: Path) -> None:
    assert marks.mtime(tmp_path, _CHANGE, marks.RESCUE) is None
    path = _plant(tmp_path, marks.RESCUE, "file", "x")
    assert marks.mtime(tmp_path, _CHANGE, marks.RESCUE) == path.lstat().st_mtime_ns
    _plant(tmp_path, marks.INTEGRATE_SETTLED, "link", "x")
    assert marks.mtime(tmp_path, _CHANGE, marks.INTEGRATE_SETTLED) is None


def test_gate_red_text_reads_back_or_nothing(tmp_path: Path) -> None:
    assert marks.gate_red_text(tmp_path, _CHANGE) == ""
    path = _plant(tmp_path, marks.GATE_RED, "file", "past its limit\n")
    assert marks.gate_red_text(tmp_path, _CHANGE) == "past its limit\n"
    path.unlink()
    _plant(tmp_path, marks.GATE_RED, "link", "past its limit\n")
    assert marks.gate_red_text(tmp_path, _CHANGE) == ""
    path.unlink()
    _plant(tmp_path, marks.GATE_RED, "binary", "past its limit\n")
    assert marks.gate_red_text(tmp_path, _CHANGE) == ""


def test_open_notes_opens_a_file_of_one_name(tmp_path: Path) -> None:
    assert marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY) is None
    _plant(tmp_path, marks.BUILD_NOTES, "file", "a\nb\n")
    fd = marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY)
    assert fd is not None
    with os.fdopen(fd, "rb") as notes:
        assert notes.read() == b"a\nb\n"


@pytest.mark.parametrize(
    ("shape", "flags", "said"),
    [
        ("link", os.O_RDONLY, "is a link"),
        ("hard", os.O_RDONLY, "is not a regular file of one name"),
        ("folder", os.O_RDONLY, "is not a regular file of one name"),
        ("folder", os.O_RDWR, "cannot be opened — "),
    ],
)
def test_open_notes_breaks_on_no_file_of_one_name(
    tmp_path: Path, shape: str, flags: int, said: str
) -> None:
    _plant(tmp_path, marks.BUILD_NOTES, shape, "a\n")
    with pytest.raises(marks.Broken, match=f"^build-notes.md {said}"):
        marks.open_notes(tmp_path, _CHANGE, flags)


def test_open_notes_breaks_on_a_file_over_the_notes_bound(tmp_path: Path) -> None:
    path = _plant(tmp_path, marks.BUILD_NOTES, "file", "x" * marks.NOTES_BOUND)
    fd = marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY)
    assert fd is not None
    os.close(fd)
    path.write_text("x" * (marks.NOTES_BOUND + 1))
    with pytest.raises(marks.Broken, match=r"^build-notes\.md is over 1048576 bytes$"):
        marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY)


def test_note_lines_counts_whole_lines(tmp_path: Path) -> None:
    assert marks.note_lines(tmp_path, _CHANGE) == 0
    _plant(tmp_path, marks.BUILD_NOTES, "file", "a\nb\nc")
    assert marks.note_lines(tmp_path, _CHANGE) == 3


def test_note_lines_counts_a_note_by_bytes(tmp_path: Path) -> None:
    path = _plant(tmp_path, marks.BUILD_NOTES, "file")
    path.write_bytes(b"a\xffb\nc\x0cd\ne")
    assert marks.note_lines(tmp_path, _CHANGE) == 3
    path.write_bytes(b"x\x0cy\n")
    assert marks.note_lines(tmp_path, _CHANGE) == 1


def test_text_writers_give_each_mark_its_form() -> None:
    assert marks.done_text("abc", "none") == "head: abc\nsimplify: none\n"
    assert marks.halt_text("close", "gate", "red\n  x", "abc") == (
        "sub-task: close\nstop: gate\nevidence: red x\nhead: abc\n"
    )
    # A newline in the sub-task or the stop forges no line of the mark.
    assert marks.halt_text("1.1\nhead: aaa", "3\nsub-task: 9.9", "x", "abc") == (
        "sub-task: 1.1 head: aaa\nstop: 3 sub-task: 9.9\nevidence: x\nhead: abc\n"
    )
    # A line past the width is cut, so the reader's bound is never reached.
    long = marks.halt_text("close", "gate", "x" * (marks.BOUND + 1), "abc")
    assert long.splitlines()[2] == "evidence: " + "x" * marks.EVIDENCE_WIDTH
    assert len(long) < marks.BOUND
    assert marks.diagnosis_text(_CHANGE, "verify: halt") == (
        f"# {_CHANGE} — rescue diagnosis\n\nhalt: verify: halt\nsub-task: none\n"
        "cause: a Verify: changed since the cut\n"
        f"proposal: commit docs({_CHANGE}): amend the change directory, then"
        f" conduct.py rejoin {_CHANGE}, or /mf-ship with no run live\n"
    )
    assert marks.head_text("abc") == "head: abc\n"
    assert marks.stacked_text("abc") == "abc\n"
    assert marks.plan_check_body("abc", "ok\n") == "base: abc\nok\n"


def test_the_agent_mark_builders_give_each_mark_its_literal() -> None:
    assert marks.red_text("2026-12-09", "abc1234") == (
        "gate red\n2026-12-09\nhead: abc1234\n"
    )
    assert marks.settled_text(
        ["sdd: First: keeps  both", "sdd: Second: keeps ours"]
    ) == ("sdd: First: keeps both\nsdd: Second: keeps ours\n")
    assert marks.held_text("not\n  yet") == "not yet\n"
    assert marks.flag_text("fix\n the README") == "fix the README\n"
    assert marks.cut_doubt_text(_CHANGE, "which\nfile", "design.md:12") == (
        f"{_CHANGE} waits on one doubt: which file · design.md:12\n"
    )
    assert marks.cut_failed_text(_CHANGE, "openspec  validate") == (
        f"{_CHANGE} failed: openspec validate\n"
    )
    assert marks.rescue_text(_CHANGE, "a halt", "1.2", "the\ncause", "amend it") == (
        f"# {_CHANGE} — rescue diagnosis\n\nhalt: a halt\nsub-task: 1.2\n"
        "cause: the cause\nproposal: amend it\n"
    )
    assert marks.release_pre_text("v1.2.0", "v1.2", 9, "abc1234") == (
        "tag: v1.2.0\nversion: v1.2\ngate: 9\nhead: abc1234\n"
    )
    assert marks.diagnosis_text(_CHANGE, "verify: halt") == marks.rescue_text(
        _CHANGE,
        "verify: halt",
        "none",
        "a Verify: changed since the cut",
        f"commit docs({_CHANGE}): amend the change directory, then"
        f" conduct.py rejoin {_CHANGE}, or /mf-ship with no run live",
    )


def test_note_text_names_the_designs_or_the_missing_trailer() -> None:
    proposed = (
        "- **Proposed:** rewrite the delta's requirement over the default"
        " branch's text, keeping both edits.\n"
    )
    own = f"- **The branch:** `openspec/changes/{_CHANGE}/design.md`\n"
    assert marks.note_text(_CHANGE, "sdd: First", ["0003-b", "0002-a"]) == (
        f"## sdd: First\n\n{own}- **The default branch:** "
        "`openspec/changes/archive/0003-b/design.md`, "
        f"`openspec/changes/archive/0002-a/design.md`\n{proposed}"
    )
    assert marks.note_text(_CHANGE, "line: Second", []) == (
        f"## line: Second\n\n{own}- **The default branch:** no `Change:` trailer\n"
        f"{proposed}"
    )


def test_write_stages_the_mark(tmp_path: Path) -> None:
    marks.write(tmp_path, _CHANGE, marks.BUILD_DONE, "head: a\n")
    folder = layout.change_dir(tmp_path, _CHANGE)
    assert (folder / marks.BUILD_DONE).read_text() == "head: a\n"
    assert sorted(path.name for path in folder.iterdir()) == [marks.BUILD_DONE]


def test_write_refuses_a_link_at_the_mark(tmp_path: Path) -> None:
    _plant(tmp_path, marks.GATE_RED, "link", "old\n")
    with pytest.raises(
        marks.Unwritten, match=r"^gate\.red cannot be written: "
    ) as raised:
        marks.write(tmp_path, _CHANGE, marks.GATE_RED, "new\n")
    assert raised.value.name == marks.GATE_RED
    assert raised.value.cause.errno == errno.ELOOP
    assert (tmp_path / f".other-{marks.GATE_RED}").read_text() == "old\n"


def test_write_refuses_a_linked_change_folder(tmp_path: Path) -> None:
    _link_folder(tmp_path)
    with pytest.raises(marks.Unwritten, match=r"^build\.halt cannot be written: "):
        marks.write(tmp_path, _CHANGE, marks.BUILD_HALT, "x\n")
    assert list((tmp_path / "elsewhere").iterdir()) == []


def test_write_replaces_the_mark_and_keeps_a_hard_links_other_name(
    tmp_path: Path,
) -> None:
    marks.write(tmp_path, _CHANGE, marks.RESCUE, "a long first text\n")
    marks.write(tmp_path, _CHANGE, marks.RESCUE, "short\n")
    path = layout.change_dir(tmp_path, _CHANGE) / marks.RESCUE
    assert path.read_text() == "short\n"
    assert stat.S_IMODE(path.stat().st_mode) == 0o644 & ~_umask()
    _plant(tmp_path, marks.STACKED_ON, "hard", "old\n")
    marks.write(tmp_path, _CHANGE, marks.STACKED_ON, f"{_SHA}\n")
    assert (tmp_path / f".other-{marks.STACKED_ON}").read_text() == "old\n"
    assert (path.parent / marks.STACKED_ON).read_text() == f"{_SHA}\n"


def test_write_refuses_a_folder_at_the_mark(tmp_path: Path) -> None:
    _plant(tmp_path, marks.INTEGRATE_MD, "folder")
    with pytest.raises(marks.Unwritten, match=r"^integrate\.md cannot be written: "):
        marks.write(tmp_path, _CHANGE, marks.INTEGRATE_MD, "new\n")


def _record(primary: Path, text: str, change: str = _CHANGE) -> None:
    """Plant the change's `debt.record`."""
    folder = layout.change_dir(primary, change)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / marks.DEBT_RECORD).write_text(text)


_PARENT, _TREE, _COMMIT_SHA = "b" * 40, "c" * 40, "d" * 40


def test_the_record_names_a_commit_by_its_sha_or_by_its_parent_and_tree(
    tmp_path: Path,
) -> None:
    assert marks.DEBT_RECORD == "debt.record"
    marks.append(
        tmp_path,
        _CHANGE,
        marks.DEBT_RECORD,
        marks.record_commit("converge", _PARENT, _TREE, ["0001·R1", "0001·R2"], []),
    )
    text = marks.record(tmp_path)
    assert text == (
        f"commit converge parent {_PARENT} tree {_TREE} wrote 0001·R1,0001·R2 took -\n"
    )
    assert marks.scripts_commit(text, _SHA, _PARENT, _TREE)
    assert not marks.scripts_commit(text, _SHA, _PARENT, "e" * 40)
    assert not marks.scripts_commit(text, _SHA, "e" * 40, _TREE)
    marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, marks.record_sha(_COMMIT_SHA))
    text = marks.record(tmp_path)
    assert marks.scripts_commit(text, _COMMIT_SHA, "e" * 40, "f" * 40)
    assert marks.commits(text) == [
        marks.Commit(
            "converge", _PARENT, _TREE, ("0001·R1", "0001·R2"), (), _COMMIT_SHA
        )
    ]


def test_a_record_that_cannot_be_read_names_no_commit(tmp_path: Path) -> None:
    assert marks.record(tmp_path) == ""
    line = marks.record_commit("release", _PARENT, _TREE, [], ["0001·R1"])
    _plant(tmp_path, marks.DEBT_RECORD, "link", line)
    assert marks.record(tmp_path) == ""
    assert not marks.scripts_commit(marks.record(tmp_path), _COMMIT_SHA, _PARENT, _TREE)
    (layout.change_dir(tmp_path, _CHANGE) / marks.DEBT_RECORD).unlink()
    _plant(tmp_path, marks.DEBT_RECORD, "binary", line)
    assert marks.record(tmp_path) == ""
    (layout.change_dir(tmp_path, _CHANGE) / marks.DEBT_RECORD).unlink()
    _plant(tmp_path, marks.DEBT_RECORD, "file", line)
    assert marks.record(tmp_path) == line


def test_every_change_folders_record_counts(tmp_path: Path) -> None:
    one = marks.record_commit("converge", _PARENT, _TREE, ["0001·R1"], [])
    two = marks.record_commit("release", _TREE, _COMMIT_SHA, [], ["0002·R1"])
    _record(tmp_path, one, "0001-a")
    _record(tmp_path, two.rstrip("\n"), "0002-b")
    (layout.run_dir(tmp_path) / layout.CHANGES / "0003-file").write_text(one)
    text = marks.record(tmp_path)
    assert [entry.script for entry in marks.commits(text)] == ["converge", "release"]


def test_record_keeps_a_record_without_a_last_newline_apart_from_the_next(
    tmp_path: Path,
) -> None:
    one = marks.record_commit("converge", _PARENT, _TREE, ["0001·R1"], [])
    two = marks.record_commit("release", _TREE, _COMMIT_SHA, [], ["0002·R1"])
    _record(tmp_path, one.rstrip("\n"), "0001-a")
    _record(tmp_path, two, "0002-b")
    text = marks.record(tmp_path)
    assert text == f"{one}{two}"
    assert [entry.script for entry in marks.commits(text)] == ["converge", "release"]


def test_a_record_line_with_trailing_text_is_passed_by() -> None:
    commit = marks.record_commit("converge", _PARENT, _TREE, ["0001·R1"], [])
    held = marks.Commit("converge", _PARENT, _TREE, ("0001·R1",), (), None)
    assert marks.commits(f"{commit.rstrip()} x\n") == []
    assert marks.commits(f"x {commit}") == []
    assert marks.commits(f"{commit}sha {_COMMIT_SHA} x\n") == [held]
    cleared = marks.record_cleared("converge", ["0003·R1"])
    assert marks.taken_out(f"{cleared.rstrip()} x\n", set()) == set()
    assert marks.taken_out(cleared, set()) == {"0003·R1"}


def test_two_commits_each_followed_by_a_sha_line_keep_both_shas() -> None:
    first = marks.record_commit("converge", _PARENT, _TREE, [], [])
    other = marks.record_commit("release", _TREE, _PARENT, [], [])
    text = f"{first}sha {_COMMIT_SHA}\n{other}sha {_SHA}\n"
    assert [entry.sha for entry in marks.commits(text)] == [_COMMIT_SHA, _SHA]


def test_a_commit_line_is_read_whole_and_a_sha_line_closes_the_last_open_one() -> None:
    first = marks.record_commit("converge", _PARENT, _TREE, [], [])
    other = marks.record_commit("release", _TREE, _PARENT, [], ["0001·R1"])
    text = (
        f"stray\n{first}sha {_COMMIT_SHA}\nsha {_SHA}\n"
        f"{other}commit x parent short tree {_TREE} wrote - took -\n"
        f"sha {'0' * 39}\n  {first}"
    )
    assert marks.commits(text) == [
        marks.Commit("converge", _PARENT, _TREE, (), (), _COMMIT_SHA),
        marks.Commit("release", _TREE, _PARENT, (), ("0001·R1",), None),
    ]
    assert marks.commits(f"sha {_SHA}\n") == []


def test_taken_out_counts_a_landed_commit_and_a_cleared_line() -> None:
    landed = marks.record_commit("release", _PARENT, _TREE, [], ["0001·R1"])
    open_ = marks.record_commit("release", _TREE, _PARENT, [], ["0002·R1"])
    cleared = marks.record_cleared("converge", ["0003·R1", "0003·R2"])
    text = f"{landed}{marks.record_sha(_SHA)}{open_}{cleared}"
    assert cleared == "cleared converge 0003·R1,0003·R2\n"
    assert marks.taken_out(text, set()) == {"0001·R1", "0003·R1", "0003·R2"}
    assert marks.taken_out(text, {(_TREE, _PARENT)}) == {
        "0001·R1",
        "0002·R1",
        "0003·R1",
        "0003·R2",
    }
    assert marks.taken_out("", set()) == set()
    assert marks.record_cleared("converge", []) == "cleared converge -\n"


def test_append_adds_a_line_and_refuses_a_link(tmp_path: Path) -> None:
    marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, "one\n")
    marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, "two\n")
    path = layout.change_dir(tmp_path, _CHANGE) / marks.DEBT_RECORD
    assert path.read_text() == "one\ntwo\n"
    path.unlink()
    _plant(tmp_path, marks.DEBT_RECORD, "link", "old\n")
    with pytest.raises(marks.Unwritten, match=r"^debt\.record cannot be written: "):
        marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, "new\n")
    assert (tmp_path / f".other-{marks.DEBT_RECORD}").read_text() == "old\n"
    path.unlink()
    _plant(tmp_path, marks.DEBT_RECORD, "hard", "old\n")
    with pytest.raises(marks.Unwritten):
        marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, "new\n")
    other = tmp_path / "other"
    other.mkdir()
    changes = layout.run_dir(tmp_path) / layout.CHANGES
    (changes / "0009-linked").symlink_to(other)
    with pytest.raises(marks.Unwritten):
        marks.append(tmp_path, "0009-linked", marks.DEBT_RECORD, "x\n")
    assert list(other.iterdir()) == []


def test_append_makes_a_mark_of_mode_0644(tmp_path: Path) -> None:
    before = os.umask(0o022)
    try:
        marks.append(tmp_path, _CHANGE, marks.DEBT_RECORD, "one\n")
    finally:
        os.umask(before)
    path = layout.change_dir(tmp_path, _CHANGE) / marks.DEBT_RECORD
    assert stat.S_IMODE(path.stat().st_mode) == 0o644


def _descriptors() -> int:
    """Return how many descriptors this process holds open."""
    return len(os.listdir("/dev/fd"))


def test_open_notes_append_and_remove_leave_no_descriptor_open(tmp_path: Path) -> None:
    held = _descriptors()
    assert marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY) is None
    marks.append(tmp_path, _CHANGE, marks.BUILD_NOTES, "a\n")
    fd = marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY)
    assert fd is not None
    os.close(fd)
    marks.remove(tmp_path, _CHANGE, marks.BUILD_NOTES)
    assert _descriptors() == held
    for shape, flags in (("link", os.O_RDONLY), ("hard", os.O_RDONLY)):
        path = _plant(tmp_path, marks.BUILD_NOTES, shape, "a\n")
        with pytest.raises(marks.Broken):
            marks.open_notes(tmp_path, _CHANGE, flags)
        path.unlink()
    path = _plant(tmp_path, marks.BUILD_NOTES, "file", "x" * (marks.NOTES_BOUND + 1))
    with pytest.raises(marks.Broken):
        marks.open_notes(tmp_path, _CHANGE, os.O_RDONLY)
    path.unlink()
    _plant(tmp_path, marks.BUILD_NOTES, "link", "a\n")
    with pytest.raises(marks.Unwritten):
        marks.append(tmp_path, _CHANGE, marks.BUILD_NOTES, "b\n")
    path.unlink()
    path.mkdir()
    with pytest.raises(OSError):  # noqa: PT011
        marks.remove(tmp_path, _CHANGE, marks.BUILD_NOTES)
    assert _descriptors() == held


def test_remove_unlinks_by_name(tmp_path: Path) -> None:
    marks.remove(tmp_path, _CHANGE, marks.GATE_RED)
    path = _plant(tmp_path, marks.GATE_RED, "link", "x")
    marks.remove(tmp_path, _CHANGE, marks.GATE_RED)
    assert not os.path.lexists(path)
    assert (tmp_path / f".other-{marks.GATE_RED}").exists()


def test_remove_raises_on_a_folder(tmp_path: Path) -> None:
    _plant(tmp_path, marks.BUILD_CLOSING, "folder")
    with pytest.raises(OSError):  # noqa: PT011
        marks.remove(tmp_path, _CHANGE, marks.BUILD_CLOSING)


def _umask() -> int:
    """Return the process's umask, left as it was."""
    mask = os.umask(0)
    os.umask(mask)
    return mask
