"""The command `conduct.py mark`, run over a temporary primary and its version.

Why: 0180-mark-writer design D1, D2, D4, D5.
"""

import re
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from test_mark_pins import _primary, _version

_CHANGE = "0001-todo"
_URLS = (["https://example.invalid/a.git"], ["https://example.invalid/b.git"])

_Expected = Callable[[ModuleType, str], str | re.Pattern[str]]

# Each name and form of `MARK_FORMS`: its options and the text its builder gives.
_WRITES: list[tuple[str, list[str], _Expected]] = [
    (
        "build.halt",
        ["--sub-task=3.2", "--stop=2", "--evidence=red\n  gate"],
        lambda marks, head: marks.halt_text("3.2", "2", "red\n  gate", head),
    ),
    (
        "build.halt",
        ["--sub-task=close", "--stop=gate", "--evidence=-x starts with a dash"],
        lambda marks, head: marks.halt_text(
            "close", "gate", "-x starts with a dash", head
        ),
    ),
    ("build.closing", [], lambda marks, head: marks.head_text(head)),
    (
        "cut.halt",
        ["--doubt=which file", "--at=design.md:3"],
        lambda marks, _: marks.cut_doubt_text(_CHANGE, "which file", "design.md:3"),
    ),
    (
        "cut.halt",
        ["--failed=openspec validate"],
        lambda marks, _: marks.cut_failed_text(_CHANGE, "openspec validate"),
    ),
    (
        "integrate.red",
        [],
        lambda _, head: re.compile(rf"gate red\n\d{{4}}-\d\d-\d\d\nhead: {head}\n"),
    ),
    (
        "integrate.settled",
        ["--keeps=sdd: First: keeps both", "--keeps=sdd: Second: keeps mine"],
        lambda marks, _: marks.settled_text(
            ["sdd: First: keeps both", "sdd: Second: keeps mine"]
        ),
    ),
    ("release.held", ["--reason=not yet"], lambda marks, _: marks.held_text("not yet")),
    (
        "release.flag",
        ["--prose=fix the README"],
        lambda marks, _: marks.flag_text("fix the README"),
    ),
    (
        "rescue.md",
        ["--halt=h", "--sub-task=none", "--cause=c", "--proposal=p"],
        lambda marks, _: marks.rescue_text(_CHANGE, "h", "none", "c", "p"),
    ),
]


def _setup(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary and its version, the cwd the version's tree."""
    root = _primary(tmp_path)
    tree = _version(root, _CHANGE, "- [ ] 1 — One · moderate\n")
    conduct = _conduct()
    conduct["mflib"].kept.keep_origin(root, _URLS)
    monkeypatch.chdir(tree)
    return conduct, root, tree


def _mark(root: Path, name: str) -> Path:
    """Return the path of the change's mark `name` in the primary's run directory."""
    return root / ".minions" / "changes" / _CHANGE / name


@pytest.mark.parametrize(
    ("name", "options", "expected"),
    _WRITES,
    ids=[f"{name}-{n}" for n, (name, _, _) in enumerate(_WRITES)],
)
def test_the_command_writes_each_mark_as_its_builder_builds_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    name: str,
    options: list[str],
    expected: _Expected,
) -> None:
    conduct, root, tree = _setup(tmp_path, monkeypatch)
    head = _git(tree, "rev-parse", "HEAD").strip()

    code = conduct["main"](["mark", _CHANGE, name, *options])

    assert (code, capsys.readouterr().out) == (0, f"mark: ok — {name} written\n")
    text = _mark(root, name).read_text()
    want = expected(conduct["mflib"].marks, head)
    if isinstance(want, re.Pattern):
        assert want.fullmatch(text), text
    else:
        assert text == want


def test_the_cases_write_each_form_of_the_table() -> None:
    conduct = _conduct()
    filled = set(conduct["MARK_FILLED"])
    table = {
        (name, frozenset(args) - filled)
        for name, forms in conduct["MARK_FORMS"].items()
        for _, args in forms
    }
    cases = {
        (name, frozenset(o.partition("=")[0][2:].replace("-", "_") for o in options))
        for name, options, _ in _WRITES
    }

    assert cases == table


@pytest.mark.parametrize("given", ["cwd", "tree"])
def test_the_head_comes_from_the_tree_given_or_the_cwd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, given: str
) -> None:
    conduct, root, tree = _setup(tmp_path, monkeypatch)
    _commit(tree, {"a.txt": "a\n"}, "a version commit")
    head = _git(tree, "rev-parse", "HEAD").strip()
    options: list[str] = []
    if given == "tree":
        monkeypatch.chdir(root)
        options = [f"--tree={tree}"]

    code = conduct["main"](["mark", _CHANGE, "integrate.red", *options])

    assert code == 0
    marks = conduct["mflib"].marks
    assert marks.red_head(root, _CHANGE) == head
    assert head != _git(root, "rev-parse", "HEAD").strip()


@pytest.mark.parametrize(
    "argv",
    [
        [_CHANGE, "no-such-mark"],
        [_CHANGE, "build-notes.md", "--prose=x"],
        [_CHANGE, "integrate.md", "--prose=x"],
        [_CHANGE, "integrate.red", "--reason=x"],
        [_CHANGE, "cut.halt", "--doubt=x"],
        [_CHANGE, "cut.halt", "--doubt=x", "--at=y", "--failed=z"],
        [_CHANGE, "release.held"],
        [_CHANGE, "release.held", "--reason=  \n "],
        [_CHANGE, "integrate.settled", "--keeps=a", "--keeps= "],
        ["todo", "release.held", "--reason=x"],
        ["0001-Todo", "release.held", "--reason=x"],
        [f"../{_CHANGE}", "release.held", "--reason=x"],
        [_CHANGE, "release.held", "--foo=x"],
        [_CHANGE, "release.held", "--reason=not", "yet"],
    ],
    ids=[
        "unknown name",
        "build-notes.md",
        "integrate.md",
        "an option of no form",
        "half a form",
        "both forms",
        "no option",
        "an empty reason",
        "an empty line kept",
        "no digits",
        "a capital",
        "a path",
        "an unknown option",
        "a stray word",
    ],
)
def test_the_command_refuses_what_the_table_does_not_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    argv: list[str],
) -> None:
    conduct, root, _ = _setup(tmp_path, monkeypatch)

    code = conduct["main"](["mark", *argv])

    assert code == 2
    assert capsys.readouterr().out.startswith("mark: cannot run — ")
    assert not (root / ".minions").exists()


def test_a_stray_argument_of_another_command_keeps_argparses_usage_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct, _, _ = _setup(tmp_path, monkeypatch)

    with pytest.raises(SystemExit) as stopped:
        conduct["main"](["status", "--foo=x"])

    assert stopped.value.code == 2
    assert "unrecognized arguments: --foo=x" in capsys.readouterr().err


def test_a_value_that_is_no_utf8_is_written_with_a_replacement(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _setup(tmp_path, monkeypatch)

    code = conduct["main"](
        ["mark", _CHANGE, "release.held", "--reason=gate said \udcff\udce2 and stopped"]
    )

    assert (code, capsys.readouterr().out) == (0, "mark: ok — release.held written\n")
    assert _mark(root, "release.held").read_text() == (
        conduct["mflib"].marks.held_text("gate said ?? and stopped")
    )
    assert not _mark(root, "release.held.tmp").exists()


def test_the_command_writes_in_a_linked_worktree_no_run_kept_the_origin_of(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _primary(tmp_path)
    tree = _version(root, _CHANGE, "- [ ] 1 — One · moderate\n")
    monkeypatch.chdir(tree)

    code = _conduct()["main"](["mark", _CHANGE, "release.held", "--reason=not yet"])

    assert (code, capsys.readouterr().out) == (0, "mark: ok — release.held written\n")
    assert _mark(root, "release.held").is_file()


def test_the_command_fails_a_write_at_a_link(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _setup(tmp_path, monkeypatch)
    target = tmp_path / "elsewhere"
    link = _mark(root, "release.held")
    link.parent.mkdir(parents=True)
    link.symlink_to(target)

    code = conduct["main"](["mark", _CHANGE, "release.held", "--reason=not yet"])

    assert code == 1
    assert capsys.readouterr().out.startswith("mark: fail — release.held ")
    assert link.is_symlink()
    assert not target.exists()


def test_the_command_refuses_the_old_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _setup(tmp_path, monkeypatch)
    old = root / ".minions" / "build" / f"{_CHANGE}.done"
    old.parent.mkdir(parents=True)
    old.write_text("head: abc1234\n")

    code = conduct["main"](["mark", _CHANGE, "release.held", "--reason=not yet"])

    assert code == 2
    assert capsys.readouterr().out == (
        f"mark: cannot run — .minions/build/{_CHANGE}.done is the old layout:"
        " /mf-ship moves it\n"
    )
    assert not _mark(root, "release.held").parent.exists()


@pytest.mark.parametrize("shape", ["plain folder", "missing"])
def test_the_command_cannot_read_a_tree_that_is_no_repository(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    shape: str,
) -> None:
    conduct, root, _ = _setup(tmp_path, monkeypatch)
    plain = tmp_path / "plain"
    if shape == "plain folder":
        plain.mkdir()

    code = conduct["main"](["mark", _CHANGE, "build.closing", f"--tree={plain}"])

    assert code == 2
    assert capsys.readouterr().out.startswith("mark: cannot run — ")
    assert not _mark(root, "build.closing").parent.exists()
