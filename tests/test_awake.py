"""The cut's hold on the machine: `start` and `stop` by change id, in a scratch repo.

A fake `ps` and a fake `caffeinate` first on `PATH`; CI has no real `caffeinate`.
Why: 0081-cut-awake design Tests.
"""

import importlib.util
import os
import shlex
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest
from mflib import layout, platform

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-cut-change" / "scripts" / "awake.py"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("awake", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


awake = _load(_SCRIPT)

_FAKE_PS = """
import os
import sys
from pathlib import Path

_, field, _, pid = sys.argv[1:]
known = Path(os.environ["FAKE_PS_REGISTRY"], f"{pid}.{field.rstrip('=')}")
if known.is_file():
    print(known.read_text())
"""


@pytest.fixture(autouse=True)
def ps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `ps` first on `PATH`; return the registry it reads."""
    folder = tmp_path / "ps-bin"
    folder.mkdir()
    fake = folder / "ps"
    fake.write_text(f"#!{sys.executable} -S{_FAKE_PS}")
    fake.chmod(0o755)
    registry = tmp_path / "ps-registry"
    registry.mkdir()
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_PS_REGISTRY", str(registry))
    return registry


def _register(pid: int, comm: str, ppid: int | None = None) -> None:
    """Have the fake `ps` answer `comm`, and `ppid` when given, for `pid`."""
    registry = Path(os.environ["FAKE_PS_REGISTRY"])
    (registry / f"{pid}.comm").write_text(comm)
    if ppid is not None:
        (registry / f"{pid}.ppid").write_text(str(ppid))


def _ancestors(
    monkeypatch: pytest.MonkeyPatch, chain: list[tuple[int, str]], top: int | None
) -> None:
    """Make the first of `chain` the script's parent, each the child of the next."""
    for index, (pid, comm) in enumerate(chain):
        above = chain[index + 1][0] if index + 1 < len(chain) else top
        _register(pid, comm, above)
    monkeypatch.setattr(os, "getppid", lambda: chain[0][0])


def _repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Make a scratch repository under `tmp_path`, enter it, and return it."""
    root = tmp_path / "repo"
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    monkeypatch.chdir(root)
    return root


def _fake_caffeinate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path]:
    """Put a fake `caffeinate` first on `PATH`; return its argv file and term file."""
    folder = tmp_path / "caffeinate-bin"
    folder.mkdir()
    argv = tmp_path / "caffeinate-argv.txt"
    term = tmp_path / "caffeinate-term.txt"
    tool = folder / "caffeinate"
    tool.write_text(
        f"#!/bin/sh\n"
        f"trap 'echo TERM >> {shlex.quote(str(term))}; kill $!; exit 0' TERM\n"
        f'echo "$@" >> {shlex.quote(str(argv))}\n'
        f"sleep 60 &\nwait\n"
    )
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    return argv, term


def _lines(path: Path) -> list[str]:
    return path.read_text().splitlines() if path.is_file() else []


def _wait(done: Callable[[], bool]) -> None:
    deadline = time.monotonic() + 10
    while not done() and time.monotonic() < deadline:
        time.sleep(0.05)
    assert done()


@pytest.mark.slow
def test_a_cut_holds_the_machine_awake_by_change_id(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, monkeypatch)
    argv, term = _fake_caffeinate(tmp_path, monkeypatch)
    _ancestors(
        monkeypatch,
        [(9001, "-zsh"), (9002, "/bin/zsh"), (9003, "uv"), (9004, "claude")],
        None,
    )

    assert awake.main(["start", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: held (2 h at most)\n"
    first = int((root / ".minions" / "awake" / "0001-a").read_text())
    _register(first, "caffeinate")
    _wait(lambda: len(_lines(argv)) == 1)
    assert _lines(argv) == ["-is -t 7200 -w 9004"]

    assert awake.main(["start", "0002-b"]) == 0
    capsys.readouterr()
    second = int((root / ".minions" / "awake" / "0002-b").read_text())
    _register(second, "caffeinate")
    assert second != first
    _wait(lambda: len(_lines(argv)) == 2)

    assert awake.main(["stop", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: released\n"
    _wait(lambda: _lines(term) == ["TERM"])
    assert not (root / ".minions" / "awake" / "0001-a").exists()
    assert (root / ".minions" / "awake" / "0002-b").read_text() == f"{second}\n"

    assert awake.main(["start", "0002-b"]) == 0
    capsys.readouterr()
    _wait(lambda: _lines(term) == ["TERM", "TERM"])
    third = int((root / ".minions" / "awake" / "0002-b").read_text())
    assert third != second
    _register(third, "caffeinate")
    _wait(lambda: len(_lines(argv)) == 3)

    assert awake.main(["stop", "0002-b"]) == 0
    _wait(lambda: _lines(term) == ["TERM"] * 3)


def test_no_hold_starts_without_caffeinate_or_a_host(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, monkeypatch)
    argv, _ = _fake_caffeinate(tmp_path, monkeypatch)
    _ancestors(monkeypatch, [(9001, "zsh"), (9002, "claude")], None)

    with monkeypatch.context() as absent:
        absent.setattr(platform, "CAFFEINATE", "caffeinate-absent")
        assert awake.main(["start", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: not held — caffeinate not on PATH\n"

    shells = [(9011, "zsh"), (9012, "uv")]
    for chain, top in ((shells, 1), ([(9021, "zsh")], None), ([(9031, "")], None)):
        _ancestors(monkeypatch, chain, top)
        assert awake.main(["start", "0001-a"]) == 0
        assert capsys.readouterr().out == "awake: not held — no host process\n"
    monkeypatch.setattr(os, "getppid", lambda: 9999)
    assert awake.main(["start", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: not held — no host process\n"

    assert not (root / ".minions" / "awake").exists()
    assert _lines(argv) == []


def test_a_cut_on_linux_says_it_holds_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, monkeypatch)
    argv, _ = _fake_caffeinate(tmp_path, monkeypatch)
    _ancestors(monkeypatch, [(9001, "zsh"), (9002, "claude")], None)
    monkeypatch.setattr(platform, "OS", "linux")

    assert awake.main(["start", "0001-a"]) == 0

    assert capsys.readouterr().out == "awake: not held — no hold on Linux\n"
    assert not (root / ".minions" / "awake").exists()
    assert _lines(argv) == []


_RECORD_SESSION = """
import os

record = os.environ["FAKE_SESSION_RECORD"]
with open(record + ".tmp", "w") as out:
    out.write(f"{os.getsid(0)} {os.getpid()}")
os.replace(record + ".tmp", record)
"""


def test_the_cuts_hold_runs_in_a_session_of_its_own(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, monkeypatch)
    folder = tmp_path / "caffeinate-bin"
    folder.mkdir()
    tool = folder / "caffeinate"
    tool.write_text(f"#!{sys.executable} -S{_RECORD_SESSION}")
    tool.chmod(0o755)
    record = tmp_path / "session.txt"
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_SESSION_RECORD", str(record))
    _ancestors(monkeypatch, [(9001, "zsh"), (9002, "claude")], None)

    assert awake.main(["start", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: held (2 h at most)\n"

    _wait(record.is_file)
    session, pid = (int(word) for word in record.read_text().split())
    assert session == pid
    assert session != os.getsid(0)
    assert (root / ".minions" / "awake" / "0001-a").read_text() == f"{pid}\n"


def test_the_walk_stops_before_pid_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path, monkeypatch)
    argv, _ = _fake_caffeinate(tmp_path, monkeypatch)
    _register(1, "launchd")
    _ancestors(monkeypatch, [(9011, "zsh")], 1)

    assert awake.main(["start", "0001-a"]) == 0

    assert capsys.readouterr().out == "awake: not held — no host process\n"
    assert _lines(argv) == []


def test_both_tools_missing_prints_the_caffeinate_line_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path, monkeypatch)
    monkeypatch.setattr(platform, "CAFFEINATE", "caffeinate-absent")
    _ancestors(monkeypatch, [(9021, "zsh")], None)

    assert awake.main(["start", "0001-a"]) == 0

    assert capsys.readouterr().out == "awake: not held — caffeinate not on PATH\n"


def test_awake_refuses_a_slug_with_no_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _repo(tmp_path, monkeypatch)

    assert awake.main(["stop", "--", "-slug"]) == 2

    assert capsys.readouterr().out == "awake: cannot run — not a change id: -slug\n"


def test_stop_kills_only_a_recorded_caffeinate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path, monkeypatch)
    kills: list[tuple[int, int]] = []
    monkeypatch.setattr(os, "kill", lambda pid, sig: kills.append((pid, sig)))
    record = root / ".minions" / "awake" / "0001-a"
    record.parent.mkdir(parents=True)

    for text, comm, kept in (
        ("7777", "sleep", []),
        ("x", "caffeinate", []),
        ("1", "caffeinate", []),
        ("7778", "caffeinate", [(7778, signal.SIGTERM)]),
    ):
        _register(int(text) if text.isdigit() else 0, comm)
        record.write_text(f"{text}\n")
        assert awake.main(["stop", "0001-a"]) == 0
        released = "released" if kept else "none held"
        assert capsys.readouterr().out == f"awake: {released}\n"
        assert kills == kept
        assert not record.exists()
        kills.clear()

    assert awake.main(["stop", "0001-a"]) == 0
    assert capsys.readouterr().out == "awake: none held\n"
    assert awake.main(["stop", "../x"]) == 2
    assert capsys.readouterr().out == "awake: cannot run — not a change id: ../x\n"

    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.chdir(outside)
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert awake.main(["stop", "0001-a"]) == 2
    assert capsys.readouterr().out == "awake: cannot run — not in a git repository\n"

    monkeypatch.chdir(root)
    done = subprocess.run(
        [sys.executable, str(_SCRIPT), "stop", "0001-a"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert (done.returncode, done.stdout) == (0, "awake: none held\n")

    arch = "missing compatible architecture (have 'arm64,arm64e', need 'x86_64')"
    folder = tmp_path / "git-bin"
    folder.mkdir()
    (folder / "git").write_text(f"#!/bin/sh\necho {shlex.quote(arch)} >&2\nexit 1\n")
    (folder / "git").chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    assert awake.main(["stop", "0001-a"]) == 2
    assert capsys.readouterr().out == (
        f"awake: cannot run — git rev-parse failed: {arch};"
        f" run it as uv run --script {_SCRIPT}\n"
    )


def _answer(
    monkeypatch: pytest.MonkeyPatch, done: subprocess.CompletedProcess[str]
) -> list[tuple[list[str], dict[str, object]]]:
    seen: list[tuple[list[str], dict[str, object]]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return done

    monkeypatch.setattr(subprocess, "run", run)
    return seen


def test_pin_record_asks_git_for_the_common_dir_and_names_the_run_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = subprocess.CompletedProcess([], 0, f"{tmp_path}/main/.git\n", "")
    seen = _answer(monkeypatch, done)
    assert awake._record("0001-a") == (
        layout.run_dir(tmp_path / "main") / "awake" / "0001-a"
    )
    assert seen == [
        (
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
            + ["rev-parse", "--path-format=absolute", "--git-common-dir"],
            {
                "cwd": Path(),
                "capture_output": True,
                "encoding": "utf-8",
                "env": {
                    **os.environ,
                    "LC_ALL": "C",
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                },
                "errors": "replace",
                "input": None,
                "timeout": 600,
            },
        )
    ]


def test_pin_record_a_change_id_that_is_none_runs_no_git(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _answer(monkeypatch, subprocess.CompletedProcess([], 0, "", ""))
    with pytest.raises(awake.Stop) as stopped:
        awake._record("nope")
    assert str(stopped.value) == "awake: cannot run — not a change id: nope"
    assert seen == []


def test_pin_record_names_the_english_line_or_the_first_stderr_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    english = "fatal: not a git repository (or any of the parent directories): .git\n"
    _answer(monkeypatch, subprocess.CompletedProcess([], 128, "", english))
    with pytest.raises(awake.Stop) as outside:
        awake._record("0001-a")
    assert str(outside.value) == "awake: cannot run — not in a git repository"

    _answer(monkeypatch, subprocess.CompletedProcess([], 1, "", "\n boom: one\ntwo\n"))
    with pytest.raises(awake.Stop) as failed:
        awake._record("0001-a")
    assert str(failed.value) == (
        "awake: cannot run — git rev-parse failed:  boom: one;"
        f" run it as uv run --script {_SCRIPT}"
    )
    _answer(monkeypatch, subprocess.CompletedProcess([], 3, "", " \n"))
    with pytest.raises(awake.Stop) as silent:
        awake._record("0001-a")
    assert str(silent.value) == (
        "awake: cannot run — git rev-parse failed: exit 3;"
        f" run it as uv run --script {_SCRIPT}"
    )


def test_pin_record_a_missing_git_and_a_timeout_stop_with_the_runners_words(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(awake.Stop) as absent:
        awake._record("0001-a")
    assert str(absent.value) == "awake: cannot run — git is missing"

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git"], 600)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(awake.Stop) as late:
        awake._record("0001-a")
    assert str(late.value) == "awake: cannot run — git rev-parse timed out"
