"""The line's own words, pinned by literal, and `conduct.py line`, read from origin.

The `line` command's cases run over a bare origin and a clone, as `test_origin_log.py`
builds them. Why: 0174-names design D1; 0182-cloud-line design D31, D32, D38, Tests.
"""

import subprocess
import types
from pathlib import Path
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from mflib import layout, line
from test_conduct import (
    _main,
    _with_origin,
    fake,  # noqa: F401  (a fixture)
)

_CHECKERS = (
    "converge-conformance",
    "converge-adversarial",
    "converge-shadow-conformance",
    "converge-shadow-adversarial",
)
_TABLES = {
    "STATIONS": (
        "build",
        "converge",
        "integrate",
        "release",
        "rescue",
        "cut",
        "supervise",
    ),
    "CONDUCTOR_STATIONS": ("build", "converge", "integrate", "release"),
    "BRIEF_STATIONS": ("build", "converge", "release", "cut"),
    "METRIC_STATIONS": (
        "build",
        "converge",
        "integrate",
        "release",
        "rescue",
        "supervise",
    ),
    "MAILBOX_CHECKERS": _CHECKERS,
    "ROLES": ("conformance", "adversarial"),
    "EXECUTORS": ("claude", "codex"),
    "BUMPS": ("minor", "patch"),
    "RATINGS": ("hard", "moderate"),
    "HALTS": ("integrating", "released", "human", "converge-halted"),
    "NEEDS_YOU": ("human", "integrating", "released"),
}
_SUBSETS = {
    "CONDUCTOR_STATIONS": "STATIONS",
    "BRIEF_STATIONS": "STATIONS",
    "METRIC_STATIONS": "STATIONS",
    "NEEDS_YOU": "HALTS",
}


@pytest.mark.parametrize("name", _TABLES)
def test_each_table_holds_its_words(name: str) -> None:
    assert getattr(line, name) == _TABLES[name]


@pytest.mark.parametrize(("name", "parent"), _SUBSETS.items())
def test_each_subset_stays_inside_its_parent(name: str, parent: str) -> None:
    assert set(getattr(line, name)) <= set(getattr(line, parent))


@pytest.mark.parametrize("name", _TABLES)
def test_each_table_is_a_frozen_tuple(name: str) -> None:
    assert type(getattr(line, name)) is tuple


def test_the_prefixes_name_a_card_id_letter_for_each_role() -> None:
    assert dict(line.PREFIXES) == {"conformance": "R", "adversarial": "S"}
    assert tuple(line.PREFIXES) == line.ROLES


def test_the_role_of_a_prefix_is_the_inverse_of_the_prefixes() -> None:
    assert dict(line.ROLE_OF) == {"R": "conformance", "S": "adversarial"}
    assert {line.ROLE_OF[line.PREFIXES[role]] for role in line.ROLES} == set(line.ROLES)
    assert {line.PREFIXES[line.ROLE_OF[prefix]] for prefix in line.ROLE_OF} == set(
        line.ROLE_OF
    )


@pytest.mark.parametrize("name", ["PREFIXES", "ROLE_OF"])
def test_each_map_is_read_only(name: str) -> None:
    table = getattr(line, name)

    assert isinstance(table, types.MappingProxyType)
    with pytest.raises(TypeError):
        table["x"] = "y"


def test_the_slug_and_the_change_id_take_a_name_and_refuse_the_rest() -> None:
    assert line.SLUG.pattern == "[a-z0-9]+(?:-[a-z0-9]+)*"
    assert line.CHANGE_ID.pattern == r"(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)"
    assert line.SLUG.fullmatch("a-b")
    assert (found := line.CHANGE_ID.fullmatch("0174-names-x"))
    assert found.groups() == ("0174", "names-x")
    for refused in ("a", "0001-", "0001-A", "0001--a", "0001-a\n", "0001-a x"):
        assert not line.CHANGE_ID.fullmatch(refused), refused
    for refused in ("", "-a", "a-", "A", "a--b"):
        assert not line.SLUG.fullmatch(refused), refused


def test_the_remote_call_settings_hold() -> None:
    assert line.GIT_TIMEOUT == 60
    assert line.SSH_COMMAND == "ssh -o ConnectTimeout=15 -o BatchMode=yes"


_LOG = "refs/heads/mf/log"
_FIRST = "| 1 | first | minor | the first row | — |"
# A commit this old is past the stall of 6 h.
_OLD = "2020-01-01T00:00:00Z"
_RUN = "runs/20261210-101500.md"
_SECOND = "| 2 | second | patch | the second row | — |"
_CLOSING_HALT = "10:30:00 · run · halt — halted 0001-a · blocked none · released none"
_CLOSING_DONE = "10:30:00 · run · done — nothing to ship"
# Each worker is the fake, and each remote call's scratch stands in its home.
_FAKE = pytest.mark.usefixtures("fake")


def _origin(tmp_path: Path) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary that kept its bare `origin`, and that repo."""
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    return conduct, root, origin


def _publish(
    tmp_path: Path, origin: Path, files: dict[str, str], name: str = "publisher"
) -> None:
    """Push a commit of `files` to origin's `main` from a clone `name` of its own."""
    other = tmp_path / name
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, files, "publish")
    _git(other, "push", "-q", "origin", "main")


def _roadmap(*rows: str, archived: tuple[str, ...] = ()) -> dict[str, str]:
    """Return the files of a roadmap of `rows`, and an archive folder for each name."""
    table = ["| # | slug | bump | what | draft |", "|---|---|---|---|---|", *rows]
    files = {f"{layout.refactoring_rel()}/roadmap.md": "\n".join(table) + "\n"}
    return files | {f"openspec/changes/archive/{name}/a.md": "x\n" for name in archived}


def _on_log(
    tmp_path: Path, origin: Path, files: dict[str, str], when: str | None = None
) -> None:
    """Push a branch of `files` to origin as its `mf/log`, from a clone of its own.

    `when` dates its commit; none is now.
    """
    other = tmp_path / "logger"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _git(other, "switch", "-q", "--orphan", "log")
    with pytest.MonkeyPatch.context() as patch:
        if when:
            patch.setenv("GIT_AUTHOR_DATE", when)
            patch.setenv("GIT_COMMITTER_DATE", when)
        _commit(other, files, "log")
    _git(other, "push", "-q", "origin", f"HEAD:{_LOG}")


def _run_text(stamp: str, *lines: str) -> str:
    """Return a run log's text: its title, a blank line and `lines`."""
    return "\n".join([f"# Ship run {stamp}", "", *lines]) + "\n"


def _read_line(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *flags: str,
) -> tuple[int, list[str]]:
    """Return the exit code of `line` with `flags` and the lines it printed."""
    capsys.readouterr()
    code = _main(conduct, root, "line", *flags, monkeypatch=monkeypatch)
    return code, capsys.readouterr().out.splitlines()


@_FAKE
@pytest.mark.slow
def test_line_prints_the_reservations_and_the_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    _git(origin, "branch", "mf/changes/0099", "main")
    events = [f"10:{n:02d}:00 · 0001-a · finish — build · exit 0" for n in range(25)]
    # The stamp with a suffix is the newest, though its file name sorts first.
    files = {
        "runs/20261209-090000.md": _run_text("20261209-090000", _CLOSING_DONE),
        "runs/20261210-101500.md": _run_text("20261210-101500", _CLOSING_DONE),
        "runs/20261210-101500-2.md": _run_text("20261210-101500-2", *events),
    }
    _on_log(tmp_path, origin, files)
    before = _git(origin, "for-each-ref")

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert code == 0
    assert out == [
        "reservations: 0099 0182",
        "log: 20261210-101500-2",
        *events[-20:],
        "final: none — the run is live",
        "next: first minor · the first row",
    ]
    # Nothing was written to origin, and no ref or `FETCH_HEAD` of the primary's moved.
    assert _git(origin, "for-each-ref") == before
    assert _git(root, "for-each-ref", "refs/heads/mf") == ""
    assert not (root / ".git" / "FETCH_HEAD").exists()


@_FAKE
@pytest.mark.slow
@pytest.mark.parametrize("closing", [_CLOSING_HALT, _CLOSING_DONE])
def test_line_names_the_closing_line_of_a_finished_run(
    closing: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    run = _run_text("20261210-101500", "10:00:00 · 0001-a · finish — build", closing)
    _on_log(tmp_path, origin, {"runs/20261210-101500.md": run})

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert code == 0
    assert out[-3:] == [
        closing,
        f"final: {closing}",
        "next: first minor · the first row",
    ]


@_FAKE
@pytest.mark.slow
@pytest.mark.parametrize(
    "halt",
    [
        "10:00:00 · 0001-a · halt — x · cause other",
        # The budget's first refusal is the run's, and a worker may still run.
        "10:00:00 · run · halt — budget — spent $41 of run_usd $40 · cause budget",
    ],
)
def test_line_says_the_run_is_live(
    halt: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    # A version's halt is no closing line: the run goes on, or a rescue is up.
    run = _run_text("20261210-101500", "10:00:00 · run · start — go", halt)
    _on_log(tmp_path, origin, {"runs/20261210-101500.md": run})

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert code == 0
    assert out[-3:-1] == [halt, "final: none — the run is live"]


@_FAKE
@pytest.mark.slow
def test_line_with_no_log(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    nothing = ["reservations: none", "log: none", "next: first minor · the first row"]

    assert _read_line(conduct, root, monkeypatch, capsys) == (0, nothing)
    # A branch with no run on it is no log either.
    _on_log(tmp_path, origin, {"loop.md": "loop · stalled — 0182\n"})
    assert _read_line(conduct, root, monkeypatch, capsys) == (0, nothing)


@_FAKE
@pytest.mark.slow
def test_line_prints_the_next_row(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    # The roadmap and the archive are read at origin's tip, which the primary lacks.
    _publish(tmp_path, origin, _roadmap(_FIRST, _SECOND, archived=("0001-first",)))

    _, out = _read_line(conduct, root, monkeypatch, capsys)

    assert out[-1] == "next: second patch · the second row"
    assert _git(root, "cat-file", "-t", "refs/remotes/origin/main") == "commit"
    archive = {"openspec/changes/archive/0002-second/a.md": "x\n"}
    _publish(tmp_path, origin, archive, name="second")
    _, out = _read_line(conduct, root, monkeypatch, capsys)
    assert out[-1] == "next: done"


@_FAKE
@pytest.mark.slow
def test_line_without_origin_exits_two(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))

    # An origin no run kept is kept by the first read, which then reads it.
    assert conduct["_kept_origin"](root) is None
    code, out = _read_line(conduct, root, monkeypatch, capsys)
    assert (code, out[0]) == (0, "reservations: none")
    assert conduct["_kept_origin"](root) is not None
    # Origin without its default branch, and origin gone, cannot be read.
    _git(origin, "update-ref", "-d", "refs/heads/main")
    code, out = _read_line(conduct, root, monkeypatch, capsys)
    assert (code, out) == (
        2,
        ["line: cannot run — origin cannot be read: main is not listed"],
    )
    away = tmp_path / "origin.away"
    origin.rename(away)
    code, out = _read_line(conduct, root, monkeypatch, capsys)
    assert code == 2
    assert out[0].startswith("line: cannot run — origin cannot be read: ")


@_FAKE
@pytest.mark.slow
def test_line_with_no_origin_keeps_nothing_and_exits_two(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root, _ = _with_origin(tmp_path)
    _git(root, "remote", "remove", "origin")

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert (code, out) == (2, ["line: cannot run — no origin this repo kept"])
    assert conduct["_kept_origin"](root) is None


@_FAKE
@pytest.mark.slow
def test_line_stops_where_its_keep_fails(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root, _ = _with_origin(tmp_path)
    names = conduct["main"].__globals__
    monkeypatch.setitem(names, "_keep_origin", lambda _: "Permission denied")

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert (code, out) == (2, ["line: cannot run — Permission denied"])


@_FAKE
@pytest.mark.slow
def test_line_with_a_kept_origin_that_differs_exits_two(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _origin(tmp_path)
    second = tmp_path / "second.git"
    _git(tmp_path, "init", "-q", "--bare", str(second))
    _git(root, "push", "-q", str(second), "main")
    _git(root, "remote", "set-url", "origin", str(second))
    before = _git(root, "for-each-ref")

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert code == 2
    assert out[0].startswith(
        "line: cannot run — the repo's git config points origin away"
    )
    assert _git(root, "for-each-ref") == before


@_FAKE
@pytest.mark.slow
def test_line_stops_on_a_roadmap_it_cannot_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _origin(tmp_path)

    code, out = _read_line(conduct, root, monkeypatch, capsys)

    assert code == 2
    assert out[0].startswith("line: cannot run — roadmap: refused — ")
    # A reader that does not run stops it too.
    real = subprocess.run

    def broken(command: list[str], *args: Any, **kwargs: Any) -> Any:  # noqa: ANN401
        if command[0] == "uv":
            raise subprocess.TimeoutExpired(command, 1)
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", broken)
    code, out = _read_line(conduct, root, monkeypatch, capsys)
    assert code == 2
    assert out[0].startswith("line: cannot run — roadmap.py: Command ")


def _loop(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> tuple[int, list[str]]:
    """Return the exit code of `line --loop` and the lines it printed."""
    return _read_line(conduct, root, monkeypatch, capsys, "--loop")


def _a_run() -> dict[str, str]:
    """Return the files of a log holding one live run."""
    return {_RUN: _run_text("20261210-101500", "10:00:00 · run · start — go")}


@_FAKE
@pytest.mark.slow
def test_loop_next_when_nothing_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))

    code, out = _loop(conduct, root, monkeypatch, capsys)

    assert code == 0
    assert out[-2:] == ["next: first minor · the first row", "loop: next first minor"]


@_FAKE
@pytest.mark.slow
def test_loop_done_when_the_roadmap_is_done(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST, archived=("0001-first",)))

    code, out = _loop(conduct, root, monkeypatch, capsys)

    assert code == 1
    assert out[-2:] == ["next: done", "loop: done"]


@_FAKE
@pytest.mark.slow
def test_loop_waits_on_a_live_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    _on_log(tmp_path, origin, _a_run())
    before = _git(origin, "for-each-ref")

    code, out = _loop(conduct, root, monkeypatch, capsys)

    assert code == 1
    assert out[-1] == "loop: wait — 0182 stands"
    assert _git(origin, "for-each-ref") == before


@_FAKE
@pytest.mark.slow
def test_loop_waits_when_no_log_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")

    code, out = _loop(conduct, root, monkeypatch, capsys)

    assert code == 1
    assert out[-3:] == [
        "log: none",
        "next: first minor · the first row",
        "loop: wait — 0182 stands",
    ]
    assert _git(origin, "for-each-ref", _LOG) == ""


@_FAKE
@pytest.mark.slow
def test_loop_waits_when_no_commit_touched_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    # An old branch whose only file is `loop.md` has no clock.
    _on_log(tmp_path, origin, {"loop.md": "loop · stalled — 0099\n"}, when=_OLD)

    code, out = _loop(conduct, root, monkeypatch, capsys)

    assert code == 1
    assert out[-1] == "loop: wait — 0182 stands"
    assert _git(origin, "show", f"{_LOG}:loop.md") == "loop · stalled — 0099"


@_FAKE
@pytest.mark.slow
def test_loop_stalled_writes_one_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    _git(origin, "branch", "mf/changes/0099", "main")
    # A line another session wrote, with no newline at its end, stays.
    held = {**_a_run(), "loop.md": "loop · stalled — 0099"}
    _on_log(tmp_path, origin, held, when=_OLD)

    code, out = _loop(conduct, root, monkeypatch, capsys)

    # Each reservation is named, and the one `loop.md` holds is not written again.
    assert code == 1
    assert out[-2:] == ["loop: stalled 0099", "loop: stalled 0182"]
    assert "loop: not recorded" not in "\n".join(out)
    loop = _git(origin, "show", f"{_LOG}:loop.md")
    assert loop == "loop · stalled — 0099\nloop · stalled — 0182"
    assert _git(origin, "show", f"{_LOG}:{_RUN}") == _a_run()[_RUN].strip()


@_FAKE
@pytest.mark.slow
def test_loop_stalled_twice_writes_no_second_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    _on_log(tmp_path, origin, _a_run(), when=_OLD)

    _loop(conduct, root, monkeypatch, capsys)
    written = _git(origin, "rev-parse", _LOG)
    code, out = _loop(conduct, root, monkeypatch, capsys)

    # The line's own commit renews no clock, and a tip with the line is no change.
    assert (code, out[-1]) == (1, "loop: stalled 0182")
    assert "loop: not recorded" not in "\n".join(out)
    assert _git(origin, "rev-parse", _LOG) == written
    assert _git(origin, "show", f"{_LOG}:loop.md") == "loop · stalled — 0182"


@_FAKE
@pytest.mark.slow
def test_loop_stalled_prints_what_it_could_not_record(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _origin(tmp_path)
    _publish(tmp_path, origin, _roadmap(_FIRST))
    _git(origin, "branch", "mf/changes/0182", "main")
    _on_log(tmp_path, origin, _a_run(), when=_OLD)
    failing = tmp_path / "failing-scan"
    failing.write_text("#!/bin/sh\necho 'no repo here' >&2\nexit 1\n")
    failing.chmod(0o755)
    monkeypatch.setitem(conduct["main"].__globals__, "SCANNER", str(failing))

    code, out = _loop(conduct, root, monkeypatch, capsys)

    # The detail comes before the last line, and changes neither it nor the exit.
    assert code == 1
    assert out[-2:] == ["loop: not recorded — held · cause scan", "loop: stalled 0182"]
    assert _git(origin, "ls-tree", "--name-only", _LOG) == "runs"
