"""The git calls of the conductor, converge and the pin, held as literals.

Each pin reaches the code by what it runs, a patched `subprocess.run`: a test that names
a constant dies with the move that removes it. Why: 0185-git-runner design D12.
"""

import os
import runpy
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from conduct_load import conduct as _conduct

_REPO = Path(__file__).resolve().parent.parent
_CONVERGE = _REPO / "skills" / "mf-converge" / "scripts" / "converge.py"
_PIN = _REPO / "skills" / "mf-ship" / "scripts" / "pin.py"


class _Calls:
    """A stand-in for `subprocess.run` that records each call and returns `done`."""

    def __init__(self, done: subprocess.CompletedProcess[str]) -> None:
        self.done = done
        self.argv: list[list[str]] = []
        self.kwargs: list[dict[str, Any]] = []

    def __call__(
        self,
        argv: list[str],
        **kwargs: Any,  # noqa: ANN401
    ) -> subprocess.CompletedProcess[str]:
        self.argv.append(argv)
        self.kwargs.append(kwargs)
        return self.done


def _done(
    code: int = 0, out: str = "", err: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, out, err)


def _patch(
    monkeypatch: pytest.MonkeyPatch, done: subprocess.CompletedProcess[str]
) -> _Calls:
    calls = _Calls(done)
    monkeypatch.setattr(subprocess, "run", calls)
    return calls


def _raising(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(subprocess, "run", fail)


def test_conductor_git_pin_a_missing_git_and_a_timeout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    _raising(monkeypatch, FileNotFoundError("git"))
    with pytest.raises(conduct["Stop"]) as missing:
        conduct["_run"](tmp_path, "status")
    assert (missing.value.code, str(missing.value)) == (
        2,
        "conduct: cannot run — git is missing",
    )

    _raising(monkeypatch, subprocess.TimeoutExpired(["git"], 60))
    with pytest.raises(conduct["Stop"]) as slow:
        conduct["_run"](tmp_path, "status", "-s")
    assert (slow.value.code, str(slow.value)) == (
        2,
        "conduct: cannot run — git status timed out",
    )

    # any other failure to start git is no stop of the conductor's
    _raising(monkeypatch, PermissionError("denied"))
    with pytest.raises(PermissionError):
        conduct["_run"](tmp_path, "status")


def test_conductor_git_pin_a_failure_names_its_first_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    _patch(monkeypatch, _done(1, "", "  \n\nfatal: boom\nlater\n"))
    with pytest.raises(conduct["Stop"]) as failed:
        conduct["_git"](tmp_path, "status")
    assert (failed.value.code, str(failed.value)) == (
        2,
        "conduct: cannot run — git status failed: fatal: boom",
    )

    _patch(monkeypatch, _done(3, "", " \n\n"))
    with pytest.raises(conduct["Stop"]) as silent:
        conduct["_git"](tmp_path, "status")
    assert str(silent.value) == "conduct: cannot run — git status failed: exit 3"

    _patch(monkeypatch, _done(0, "out\n", "noise\n"))
    assert conduct["_git"](tmp_path, "status") == "out\n"
    assert conduct["_maybe"](tmp_path, "status") == "out\n"
    _patch(monkeypatch, _done(1, "out\n", "boom\n"))
    assert conduct["_maybe"](tmp_path, "status") is None


def test_conductor_git_pin_the_argv_and_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("MF_PIN_KEPT", "yes")
    monkeypatch.setenv("GIT_NO_LAZY_FETCH", "0")
    calls = _patch(monkeypatch, _done(0, "out\n"))
    done = conduct["_run"](tmp_path, "status", "-s")
    assert done.stdout == "out\n"
    assert calls.argv == [
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.hooksPath=/dev/null",
            "status",
            "-s",
        ]
    ]
    assert calls.kwargs == [
        {
            "cwd": tmp_path,
            "capture_output": True,
            "encoding": "utf-8",
            "env": {**os.environ, "GIT_NO_LAZY_FETCH": "1"},
            "errors": "replace",
            "timeout": 60,
        }
    ]
    assert calls.kwargs[0]["env"]["MF_PIN_KEPT"] == "yes"

    # a given env is taken whole, the lazy fetch set over it, and a timeout is kept
    conduct["_run"](
        tmp_path, "log", env={"ONLY": "this", "GIT_NO_LAZY_FETCH": "0"}, timeout=7
    )
    assert calls.kwargs[1]["env"] == {"ONLY": "this", "GIT_NO_LAZY_FETCH": "1"}
    assert calls.kwargs[1]["timeout"] == 7
    assert calls.argv[1] == [
        "git",
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
        "log",
    ]


def test_other_git_pin_the_conductors_input_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    calls = _patch(monkeypatch, _done(0, "out\n"))
    assert conduct["_git_input"](tmp_path, "text\n", "apply", "--check") == "out\n"
    assert calls.argv == [
        ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
        + ["apply", "--check"]
    ]
    assert calls.kwargs == [
        {
            "cwd": tmp_path,
            "input": "text\n",
            "capture_output": True,
            "encoding": "utf-8",
            "errors": "replace",
            "timeout": 60,
        }
    ]


def test_other_git_pin_converges_debt_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    calls = _patch(monkeypatch, _done(0, "out\n"))
    context = SimpleNamespace(tree=tmp_path)
    assert converge["_debt_git"](context, "status", "-s") == "out\n"
    assert calls.argv == [
        ["git", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
        + ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
        + ["status", "-s"]
    ]
    assert calls.kwargs == [
        {"cwd": tmp_path, "capture_output": True, "text": True, "timeout": 600}
    ]


def test_other_git_pin_the_pins_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    pin = runpy.run_path(str(_PIN))
    calls = _patch(monkeypatch, _done(0, "out\n"))
    assert pin["_git"](tmp_path, "status", "-s").stdout == "out\n"
    assert calls.argv == [
        [
            "git",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.hooksPath=/dev/null",
            "status",
            "-s",
        ]
    ]
