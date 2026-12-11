"""Pin the run log on origin: pushed to `mf/log` after a station's end, a halt and done.

Each case runs over a bare origin and a clone, as `test_shared_main.py` builds them.
Why: 0182-cloud-line design D24 to D28, Tests.
"""

import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _git
from mflib import layout
from test_conduct import (
    _idle_machine,  # noqa: F401  (a fixture)
    _main,
    _no_codex_sessions,  # noqa: F401  (a fixture)
    _sandbox,  # noqa: F401  (a fixture)
    _ship_toml,
    _uv_sync,  # noqa: F401  (a fixture)
    _with_origin,
    fake,  # noqa: F401  (a fixture)
    ps,  # noqa: F401  (a fixture)
)

# Built from parts so this file never matches the gate's scan.
_KEY = "gh" + "p_" + "4Fq9Lx2Rm7Tv" + "5Wk8Zn3Yb6Hc" + "1Jd0Sg7Pu2Ea"
_LOG = "refs/heads/mf/log"
# Each worker is the fake, and each remote call's scratch stands in its home.
pytestmark = pytest.mark.usefixtures("fake")


def _line(tmp_path: Path) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary whose `origin` is a bare repo, and that repo."""
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    return conduct, root, origin


def _pushing(conduct: dict[str, Any], root: Path) -> Any:  # noqa: ANN401
    """Return a run on `root`, its origin kept, its log pushed after each event."""
    conduct["_keep_origin"](root)
    run = conduct["Run"](root, "claude")
    run.log_push = True
    run.log.after = run.push_log
    return run


def _events(run: Any) -> list[str]:  # noqa: ANN401
    """Return the run log's lines past its title, each without its clock."""
    text = run.log.path.read_text().splitlines()
    return [line.split(" · ", 1)[1] for line in text[2:]]


def _on_origin(origin: Path, name: str) -> str:
    """Return the text of `runs/<name>` at origin's `mf/log`."""
    return _git(origin, "show", f"{_LOG}:runs/{name}") + "\n"


def _watch(
    conduct: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    answer: Callable[[tuple[str, ...]], subprocess.CompletedProcess[str] | None],
) -> list[tuple[str, ...]]:
    """Return the record of each remote push, a push `answer` gives standing in."""
    names = conduct["main"].__globals__
    real = names["_remote"]
    pushes: list[tuple[str, ...]] = []

    def watching(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "push":
            pushes.append(args)
            if (given := answer(args)) is not None:
                return given
        return real(primary, *args, **kwargs)

    monkeypatch.setitem(names, "_remote", watching)
    return pushes


@pytest.mark.slow
def test_a_station_end_reaches_origin(tmp_path: Path) -> None:
    conduct, root, origin = _line(tmp_path)
    run = _pushing(conduct, root)
    name = run.log.path.name

    run.log.event("0001-a", "spawn", "build · model default")
    assert _git(origin, "for-each-ref", _LOG) == ""
    run.log.event("0001-a", "finish", "build · exit 0 · 1s")

    first = _git(origin, "rev-parse", _LOG)
    assert _on_origin(origin, name) == run.log.path.read_text()
    assert _git(origin, "log", "-1", "--format=%s", _LOG) == (
        f"log: {run.log.stamp} · finish"
    )
    # A later push commits onto the tip it read, the whole file again.
    run.log.event("0001-a", "halt", "x")
    assert _git(origin, "rev-parse", f"{_LOG}^") == first
    assert _on_origin(origin, name) == run.log.path.read_text()
    assert _git(origin, "ls-tree", "-r", "--name-only", _LOG) == f"runs/{name}"
    # mutant: drop the `PUSHED` check of `push_log`
    tip = _git(origin, "rev-parse", _LOG)
    run.push_log("0001-a", "spawn")
    assert _git(origin, "rev-parse", _LOG) == tip
    assert not [line for line in _events(run) if line.startswith("run · log")]


@pytest.mark.slow
def test_the_first_commit_has_no_parent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    _ship_toml("[push]\nlog = true\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    log = conduct["last_log"](layout.runs_dir(root))
    assert log.read_text().splitlines()[-1].endswith(" · run · done — nothing to ship")
    assert _on_origin(origin, log.name) == log.read_text()
    assert _git(origin, "rev-list", "--parents", _LOG).split() == [
        _git(origin, "rev-parse", _LOG)
    ]
    assert _git(origin, "log", "-1", "--format=%s", _LOG) == (f"log: {log.stem} · done")
    # The fetch and the push move no ref of the primary's and write no `FETCH_HEAD`.
    assert _git(root, "for-each-ref", "--format=%(refname)", "refs/remotes") == (
        "refs/remotes/origin/main"
    )
    assert _git(root, "for-each-ref", "refs/heads/mf") == ""
    assert not (root / ".git" / "FETCH_HEAD").exists()


@pytest.mark.slow
def test_a_refused_push_reads_the_tip_and_tries_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    run = _pushing(conduct, root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _git(other, "switch", "-q", "--orphan", "log")
    (other / "runs").mkdir()
    (other / "runs" / "20261101-090000.md").write_text("# Ship run 20261101-090000\n")
    _git(other, "add", "runs")
    _git(other, "commit", "-q", "-m", "another line's log")
    theirs = _git(other, "rev-parse", "HEAD")

    def race(args: tuple[str, ...]) -> None:
        # Another line pushes its log after this one read the branch absent.
        if len(pushes) == 1:
            _git(other, "push", "-q", "origin", f"HEAD:{_LOG}")

    pushes = _watch(conduct, monkeypatch, race)
    run.log.event("run", "done", "released")

    assert len(pushes) == 2
    assert f"--force-with-lease={_LOG}:" in pushes[0]
    assert f"--force-with-lease={_LOG}:{theirs}" in pushes[1]
    assert _git(origin, "rev-parse", f"{_LOG}^") == theirs
    assert _git(origin, "ls-tree", "-r", "--name-only", _LOG).split() == [
        "runs/20261101-090000.md",
        f"runs/{run.log.path.name}",
    ]
    assert _on_origin(origin, run.log.path.name) == run.log.path.read_text()
    assert not [line for line in _events(run) if line.startswith("run · log")]


@pytest.mark.slow
def test_a_secret_holds_the_push(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    run = _pushing(conduct, root)

    run.log.event("0001-a", "finish", f"build · token: {_KEY}")

    assert _git(origin, "for-each-ref", _LOG) == ""
    assert _events(run)[-1] == "run · log — held · cause secret"
    # Any other stop of the scan holds it too, under its own cause.
    failing = tmp_path / "failing-scan"
    failing.write_text("#!/bin/sh\necho 'no repo here' >&2\nexit 1\n")
    failing.chmod(0o755)
    monkeypatch.setitem(conduct["main"].__globals__, "SCANNER", str(failing))
    run.log.event("run", "done", "released")
    assert _git(origin, "for-each-ref", _LOG) == ""
    assert _events(run)[-1] == "run · log — held · cause scan"


@pytest.mark.slow
def test_three_refusals_write_a_failed_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    run = _pushing(conduct, root)

    def refuse(args: tuple[str, ...]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "! [rejected] stale info\n")

    pushes = _watch(conduct, monkeypatch, refuse)
    run.log.event("run", "halt", "x")

    assert len(pushes) == conduct["LOG_TRIES"] == 3
    assert _git(origin, "for-each-ref", _LOG) == ""
    assert _events(run)[-1] == "run · log — failed · ! [rejected] stale info"
    # The failed line is no close: the report ends on the halt it followed.
    assert conduct["report"](root).splitlines()[-1].endswith("run · halt — x")


@pytest.mark.slow
def test_a_failed_fetch_of_the_log_is_unreachable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _git(other, "switch", "-q", "--orphan", "log")
    (other / "runs").mkdir()
    (other / "runs" / "20261101-090000.md").write_text("# Ship run 20261101-090000\n")
    _git(other, "add", "runs")
    _git(other, "commit", "-q", "-m", "another line's log")
    _git(other, "push", "-q", "origin", f"HEAD:{_LOG}")
    refs = _git(root, "for-each-ref")
    names = conduct["main"].__globals__
    real = names["_remote"]

    def failing(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "fetch":
            return subprocess.CompletedProcess(args, 1, "", "fatal: no route\n")
        return real(primary, *args, **kwargs)

    monkeypatch.setitem(names, "_remote", failing)

    with pytest.raises(conduct["Unreachable"]):
        conduct["_fetch_log"](root, str(origin))

    assert _git(root, "for-each-ref") == refs
    assert not (root / ".git" / "FETCH_HEAD").exists()


@pytest.mark.slow
def test_no_opt_in_pushes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    pushes = _watch(conduct, monkeypatch, lambda args: None)

    # No file, no key and `log = false` push nothing; a value no boolean stops.
    assert conduct["_pushes_log"]() is False
    path = _ship_toml("[push]\ntags = false\n")
    assert conduct["_pushes_log"]() is False
    _ship_toml("[push]\nlog = false\n")
    assert conduct["_pushes_log"]() is False
    _ship_toml('[push]\nlog = "yes"\n')
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_pushes_log"]()
    assert stopped.value.code == 2
    assert str(stopped.value) == f"{path}: `log` is not true or false"
    path.unlink()
    # A run with no kept origin pushes nothing; its start keeps one.
    run = conduct["Run"](root, "claude")
    run.push_log("run", "done")
    # mutant: set the hook whatever `log_push` holds
    assert run.ship() == 0
    assert run.log.after is None
    # mutant: drop the `offline` check of `push_log`
    run.offline = True
    run.push_log("run", "done")

    assert pushes == []
    assert _git(origin, "for-each-ref", _LOG) == ""
    assert not [line for line in _events(run) if line.startswith("run · log")]


@pytest.mark.slow
def test_a_failed_push_halts_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path)
    run = _pushing(conduct, root)
    away = tmp_path / "origin.away"

    origin.rename(away)
    run.halt("0001-a", "x")
    away.rename(origin)

    assert run.halts == [("0001-a", "x")]
    assert _events(run)[-2:] == [
        "0001-a · halt — x · cause other",
        "run · log — failed · and the repository exists.",
    ]
    # A tip the primary cannot read fails the build of the commit, and halts nothing.
    names = conduct["main"].__globals__
    monkeypatch.setitem(names, "_fetch_log", lambda primary, url: "0" * 40)
    run.log.event("run", "done", "released")
    assert _events(run)[-1].startswith(
        "run · log — failed · conduct: cannot run — the log's index: "
    )
    assert run.halts == [("0001-a", "x")]
    assert _git(origin, "for-each-ref", _LOG) == ""


@pytest.mark.slow
def test_a_push_runs_outside_the_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, _ = _line(tmp_path)
    run = _pushing(conduct, root)
    run.claim = None
    names = conduct["main"].__globals__
    monkeypatch.setitem(
        names, "argv", lambda *given, **named: [sys.executable, "-c", ""]
    )
    held: list[bool] = []

    def standing(*args: object) -> None:
        held.append(run.guard.locked())

    monkeypatch.setitem(names, "_push_branch", standing)
    run.halt("0001-a", "x")
    run.worker("0001-a", "build", root, "prompt", ("claude", "opus", None))

    assert held == [False, False]
    # The twin: a push under the guard is seen.
    with run.guard:
        run.log.event("run", "done", "x")
    assert held == [False, False, True]
