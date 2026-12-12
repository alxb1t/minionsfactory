"""The home's git runner, and the git calls of the conductor, converge and the pin.

Each pin reaches the code by what it runs, a patched `subprocess.run`: a test that names
a constant dies with the move that removes it. Why: 0185-git-runner design D12.
"""

import errno
import os
import runpy
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from mflib import git

_REPO = Path(__file__).resolve().parent.parent
_CONVERGE = _REPO / "skills" / "mf-converge" / "scripts" / "converge.py"
_PIN = _REPO / "skills" / "mf-ship" / "scripts" / "pin.py"
_GUARDED = {"GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}


def _kwargs(cwd: Path, timeout: int, text: str | None = None) -> dict[str, Any]:
    """Return the keywords the runner gives `subprocess.run`."""
    return {
        "cwd": cwd,
        "capture_output": True,
        "encoding": "utf-8",
        "env": {**os.environ, **_GUARDED},
        "errors": "replace",
        "input": text,
        "timeout": timeout,
    }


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
            "env": {**os.environ, **_GUARDED},
            "errors": "replace",
            "input": None,
            "timeout": 60,
        }
    ]
    assert calls.kwargs[0]["env"]["MF_PIN_KEPT"] == "yes"

    # a given env is taken whole, both guards set over it, and a timeout is kept
    conduct["_run"](
        tmp_path, "log", env={"ONLY": "this", "GIT_NO_LAZY_FETCH": "0"}, timeout=7
    )
    assert calls.kwargs[1]["env"] == {"ONLY": "this", **_GUARDED}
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
    assert calls.argv == [[*_HOOKED, "apply", "--check"]]
    assert calls.kwargs == [_kwargs(tmp_path, 60, "text\n")]


def test_conductor_temp_folder_pin_the_result_and_the_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    calls = _patch(monkeypatch, _done(128, "", "fatal: not a git repository\n"))
    made = conduct["_temp_folder"]("mf-pin-")
    assert made.parent == tmp_path.resolve()
    assert made.name.startswith("mf-pin-")
    assert made.is_dir()
    assert calls.argv == [[*_HOOKED, "-C", str(tmp_path), "rev-parse", "--git-dir"]]
    assert calls.kwargs == [_kwargs(Path(), 60)]


def test_conductor_temp_folder_pin_a_folder_inside_a_repo_stops(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    _patch(monkeypatch, _done(0, ".git\n"))
    with pytest.raises(conduct["Stop"]) as inside:
        conduct["_temp_folder"]("mf-pin-")
    assert (inside.value.code, str(inside.value)) == (
        2,
        f"conduct: cannot run — TMPDIR {tmp_path} lies inside a git repository",
    )
    assert list(tmp_path.glob("mf-pin-*")) == []


def test_conductor_temp_folder_pin_a_missing_folder_stops(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    absent = tmp_path / "absent"
    monkeypatch.setenv("TMPDIR", str(absent))
    with pytest.raises(conduct["Stop"]) as missing:
        conduct["_temp_folder"]("mf-pin-")
    assert missing.value.code == 2
    assert str(missing.value).startswith(
        f"conduct: cannot run — TMPDIR {absent}: [Errno 2] No such file or directory"
    )


def test_conductor_temp_folder_pin_a_missing_git_and_a_timeout_stop(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("TMPDIR", str(tmp_path))
    _raising(monkeypatch, FileNotFoundError("git"))
    with pytest.raises(conduct["Stop"]) as missing:
        conduct["_temp_folder"]("mf-pin-")
    assert (missing.value.code, str(missing.value)) == (
        2,
        "conduct: cannot run — git is missing",
    )

    _raising(monkeypatch, subprocess.TimeoutExpired(["git"], 60))
    with pytest.raises(conduct["Stop"]) as slow:
        conduct["_temp_folder"]("mf-pin-")
    assert (slow.value.code, str(slow.value)) == (
        2,
        "conduct: cannot run — git rev-parse timed out",
    )


def test_conductor_git_input_pin_a_failed_exit_a_missing_git_and_a_timeout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    conduct = _conduct()
    _patch(monkeypatch, _done(1, "", "earlier\nfatal: boom\n\n"))
    with pytest.raises(conduct["Stop"]) as failed:
        conduct["_git_input"](tmp_path, "text\n", "apply", "--check")
    assert (failed.value.code, str(failed.value)) == (
        2,
        "conduct: cannot run — git apply failed: fatal: boom",
    )

    _raising(monkeypatch, OSError(errno.ENOENT, "No such file or directory"))
    with pytest.raises(conduct["Stop"]) as missing:
        conduct["_git_input"](tmp_path, "text\n", "apply")
    assert (missing.value.code, str(missing.value)) == (
        2,
        "conduct: cannot run — git is missing",
    )

    _raising(monkeypatch, PermissionError(errno.EACCES, "Permission denied"))
    with pytest.raises(conduct["Stop"]) as denied:
        conduct["_git_input"](tmp_path, "text\n", "apply")
    assert (denied.value.code, str(denied.value)) == (
        2,
        "conduct: cannot run — git apply: [Errno 13] Permission denied",
    )

    _raising(monkeypatch, subprocess.TimeoutExpired(["git"], 60))
    with pytest.raises(conduct["Stop"]) as slow:
        conduct["_git_input"](tmp_path, "text\n", "apply")
    assert (slow.value.code, str(slow.value)) == (
        2,
        "conduct: cannot run — git apply timed out",
    )


_HOOKED = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]


def _converge_kwargs(cwd: Path) -> dict[str, Any]:
    """Return the keywords the runner gives `subprocess.run` for converge's calls."""
    return {
        "cwd": cwd,
        "capture_output": True,
        "encoding": "utf-8",
        "env": {**os.environ, **_GUARDED},
        "errors": "replace",
        "input": None,
        "timeout": 600,
    }


def test_converge_git_pin_the_result_and_the_halt_text(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    calls = _patch(monkeypatch, _done(0, "out\n"))
    assert converge["git"](tmp_path, "log", "-1") == "out\n"
    assert calls.argv == [[*_HOOKED, "log", "-1"]]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]

    _patch(monkeypatch, _done(128, "out\n", "  fatal: boom\nmore \n"))
    with pytest.raises(converge["Halt"]) as failed:
        converge["git"](tmp_path, "log")
    assert str(failed.value) == "git log failed: fatal: boom\nmore"


def test_converge_git_pin_a_missing_git_and_a_timeout_halt(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    context = SimpleNamespace(change="0001-a", tree=tmp_path, base="base")
    calls = [
        ("log", lambda: converge["git"](tmp_path, "log")),
        ("rev-parse", lambda: converge["_runner"](context)(["rev-parse"])),
        ("show", lambda: converge["_shown"](context, "HEAD", "a.md")),
        ("merge-base", lambda: converge["ancestor"](context, "a", "b")),
        ("show", lambda: converge["added"](context, "judged")),
    ]
    for command, call in calls:
        _raising(monkeypatch, FileNotFoundError("git"))
        with pytest.raises(converge["Halt"]) as missing:
            call()
        assert str(missing.value) == "git is missing"
        _raising(monkeypatch, subprocess.TimeoutExpired(["git"], 600))
        with pytest.raises(converge["Halt"]) as slow:
            call()
        assert str(slow.value) == f"git {command} timed out"


def test_converge_runner_pin_the_exit_and_the_output(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    context = SimpleNamespace(tree=tmp_path)
    calls = _patch(monkeypatch, _done(1, "out\n", "boom\n"))
    assert converge["_runner"](context)(["rev-parse", "--verify", "x"]) == (1, "out\n")
    assert calls.argv == [[*_HOOKED, "rev-parse", "--verify", "x"]]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]


def test_converge_shown_pin_the_file_or_nothing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    context = SimpleNamespace(tree=tmp_path)
    calls = _patch(monkeypatch, _done(0, "body\n"))
    assert converge["_shown"](context, "abc^", "docs/a.md") == "body\n"
    assert calls.argv == [[*_HOOKED, "show", "abc^:docs/a.md"]]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]

    _patch(monkeypatch, _done(128, "stale\n", "fatal: missing\n"))
    assert converge["_shown"](context, "abc^", "docs/a.md") == ""


def test_converge_ancestor_pin_the_exit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    context = SimpleNamespace(tree=tmp_path)
    calls = _patch(monkeypatch, _done(0))
    assert converge["ancestor"](context, "old", "new") is True
    assert calls.argv == [[*_HOOKED, "merge-base", "--is-ancestor", "old", "new"]]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]
    _patch(monkeypatch, _done(1))
    assert converge["ancestor"](context, "old", "new") is False
    _patch(monkeypatch, _done(128))
    assert converge["ancestor"](context, "old", "new") is False


def test_converge_added_pin_the_show_of_the_judged_tasks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    path = "openspec/changes/0001-a/tasks.md"
    tasks = "## 1 — x\n\n- [ ] 1.1 Do it.\n  Verify: `true` exits `0`.\n"
    (tmp_path / path).parent.mkdir(parents=True)
    (tmp_path / path).write_text(tasks)
    context = SimpleNamespace(change="0001-a", tree=tmp_path, base="base")

    calls = _patch(monkeypatch, _done(0, tasks))
    assert converge["added"](context, "judged") is None
    assert calls.argv == [[*_HOOKED, "show", f"judged:{path}"]]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]

    # a show that fails reads no earlier text, so every `Verify:` is added
    ran: list[list[str]] = []

    def captured(_: object, argv: list[str]) -> tuple[int, str]:
        ran.append(argv)
        return 0, ""

    monkeypatch.setitem(converge["added"].__globals__, "_captured", captured)
    _patch(monkeypatch, _done(128, "", "fatal: missing\n"))
    assert converge["added"](context, "judged") is None
    assert ran[0][-3:] == ["base", "--only", "1.1"]


def test_converge_debt_git_pin_the_halt_texts(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    context = SimpleNamespace(tree=tmp_path)
    plain = converge["PLAIN"]
    _patch(monkeypatch, _done(128, "", "fatal:  boom\n  and\nmore\n"))
    with pytest.raises(converge["Halt"]) as failed:
        converge["_debt_git"](context, "ls-tree", "HEAD")
    assert str(failed.value) == f"{plain} git ls-tree failed: fatal: boom and more"

    _raising(monkeypatch, FileNotFoundError(errno.ENOENT, "No such file"))
    with pytest.raises(converge["Halt"]) as missing:
        converge["_debt_git"](context, "ls-tree", "HEAD")
    assert str(missing.value) == f"{plain} git ls-tree could not run: git is missing"

    # the run options stand ahead of the command; the runner still names the command
    _raising(monkeypatch, subprocess.TimeoutExpired(["git", "ls-tree"], 600))
    with pytest.raises(converge["Halt"]) as slow:
        converge["_debt_git"](context, "ls-tree", "HEAD")
    assert (
        str(slow.value) == f"{plain} git ls-tree could not run: git ls-tree timed out"
    )

    _raising(monkeypatch, PermissionError("denied"))
    with pytest.raises(converge["Halt"]) as denied:
        converge["_debt_git"](context, "ls-tree", "HEAD")
    assert str(denied.value) == f"{plain} git ls-tree could not run: denied"


def test_other_git_pin_converges_debt_call(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    converge = runpy.run_path(str(_CONVERGE))
    calls = _patch(monkeypatch, _done(0, "out\n"))
    context = SimpleNamespace(tree=tmp_path)
    assert converge["_debt_git"](context, "status", "-s") == "out\n"
    assert calls.argv == [
        [*_HOOKED, "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false"]
        + ["-c", "core.hooksPath=/dev/null", "-c", "core.fsmonitor=false"]
        + ["status", "-s"]
    ]
    assert calls.kwargs == [_converge_kwargs(tmp_path)]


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


def test_git_run_the_argv_environment_and_timeout(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("MF_PIN_KEPT", "yes")
    monkeypatch.setenv("GIT_NO_LAZY_FETCH", "0")
    calls = _patch(monkeypatch, _done(1, "out\n", "boom\n"))
    done = git.run(tmp_path, "status", "-s")
    assert (done.returncode, done.stdout, done.stderr) == (1, "out\n", "boom\n")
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
            "env": {**os.environ, **_GUARDED},
            "errors": "replace",
            "input": None,
            "timeout": 60,
        }
    ]
    assert calls.kwargs[0]["env"]["MF_PIN_KEPT"] == "yes"


def test_git_run_a_given_env_is_taken_whole_and_a_timeout_kept(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    calls = _patch(monkeypatch, _done(0, "out\n"))
    git.run(tmp_path, "log", env={"ONLY": "this", "GIT_NO_LAZY_FETCH": "0"}, timeout=7)
    assert calls.kwargs[0]["env"] == {"ONLY": "this", **_GUARDED}
    assert calls.kwargs[0]["timeout"] == 7


def test_git_run_passes_input_whole_and_sets_the_replace_guard(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.setenv("GIT_NO_REPLACE_OBJECTS", "0")
    calls = _patch(monkeypatch, _done(0, "out\n"))
    git.run(tmp_path, "apply", "--check", input="text\n")
    git.run(tmp_path, "status")
    assert [call["input"] for call in calls.kwargs] == ["text\n", None]
    assert [call["env"]["GIT_NO_REPLACE_OBJECTS"] for call in calls.kwargs] == [
        "1",
        "1",
    ]
    git.run(tmp_path, "log", env={"GIT_NO_REPLACE_OBJECTS": "0"})
    assert calls.kwargs[2]["env"]["GIT_NO_REPLACE_OBJECTS"] == "1"


def test_git_run_a_missing_git_and_a_timeout_are_unavailable(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _raising(monkeypatch, FileNotFoundError("git"))
    with pytest.raises(git.Unavailable) as missing:
        git.run(tmp_path, "status")
    assert str(missing.value) == "git is missing"

    _raising(monkeypatch, subprocess.TimeoutExpired(["git"], 60))
    with pytest.raises(git.Unavailable) as slow:
        git.run(tmp_path, "status", "-s")
    assert str(slow.value) == "git status timed out"

    # an option and its value ahead of the command are no command
    with pytest.raises(git.Unavailable) as optioned:
        git.run(tmp_path, "-c", "tag.gpgsign=false", "-C", "x", "tag")
    assert str(optioned.value) == "git tag timed out"

    # options alone name no command
    with pytest.raises(git.Unavailable) as bare:
        git.run(tmp_path, "-c", "x=y")
    assert str(bare.value) == "git  timed out"


def test_git_run_a_missing_folder_is_no_missing_git(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    absent = tmp_path / "gone"
    error = FileNotFoundError(errno.ENOENT, "No such file or directory", str(absent))
    _raising(monkeypatch, error)
    with pytest.raises(git.Unavailable) as gone:
        git.run(absent, "status")
    assert str(gone.value) == f"git status: {error}"
    assert "git is missing" not in str(gone.value)


def test_git_run_another_os_error_escapes(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    _raising(monkeypatch, PermissionError("denied"))
    with pytest.raises(PermissionError):
        git.run(tmp_path, "status")


def test_git_run_a_bad_byte_reads_as_a_replacement(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    folder = tmp_path / "git-bin"
    folder.mkdir()
    (folder / "git").write_text("#!/bin/sh\nprintf '\\377'\nprintf '\\377' >&2\n")
    (folder / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    done = git.run(tmp_path, "status")
    assert (done.stdout, done.stderr) == ("\ufffd", "\ufffd")


def test_git_run_a_planted_post_commit_hook_does_not_run(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    # a worker's environment turns hooks off through `GIT_CONFIG_*`: drop all of git's
    env = {
        key: value for key, value in os.environ.items() if not key.startswith("GIT_")
    }
    env |= {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    identity = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
    identity += ("-c", "commit.gpgsign=false")
    assert git.run(repo, "init", "-q", env=env).returncode == 0
    marker = tmp_path / "hook-ran"
    hook = repo / ".git" / "hooks" / "post-commit"
    hook.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
    hook.chmod(0o755)
    message = ("commit", "-q", "--allow-empty", "-m")
    done = git.run(repo, *identity, *message, "one", env=env)
    assert done.returncode == 0, done.stderr
    assert not marker.exists()

    # the twin: the same commit without the runner's options runs the hook
    subprocess.run(
        ["git", *identity, *message, "two"],
        cwd=repo,
        env=env,
        check=True,
        capture_output=True,
        timeout=60,
    )
    assert marker.exists()


def test_git_run_the_constants_as_literals() -> None:
    assert git.NO_HOOKS == (
        "-c",
        "core.fsmonitor=false",
        "-c",
        "core.hooksPath=/dev/null",
    )
    assert git.RUN_OPTIONS == (
        "-c",
        "commit.gpgsign=false",
        "-c",
        "tag.gpgsign=false",
        "-c",
        "core.hooksPath=/dev/null",
        "-c",
        "core.fsmonitor=false",
    )
