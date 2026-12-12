"""The next release's tag, computed from the repository's tags and a bump.

Why: 0047-version-at-merge design D2.
"""

import runpy
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-release" / "scripts" / "next_tag.py"


def _git(root: Path, *args: str) -> None:
    subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )


def _next(root: Path, bump: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(_SCRIPT), bump],
        cwd=root,
        capture_output=True,
        text=True,
    )


def _assert_next(root: Path, minor: str, patch: str) -> None:
    assert _next(root, "minor").stdout == f"{minor}\n"
    assert _next(root, "patch").stdout == f"{patch}\n"


@pytest.mark.slow
def test_next_tag_follows_the_bump(tmp_path: Path) -> None:
    assert _next(tmp_path, "minor").returncode == 2

    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "base")
    _assert_next(tmp_path, "v0.1.0", "v0.1.0")

    _git(tmp_path, "tag", "v1")
    _git(tmp_path, "tag", "nightly")
    _assert_next(tmp_path, "v0.1.0", "v0.1.0")

    _git(tmp_path, "tag", "v0.9.2")
    _git(tmp_path, "tag", "v0.10.0")
    _assert_next(tmp_path, "v0.11.0", "v0.10.1")

    _git(tmp_path, "tag", "v0.40.0")
    _assert_next(tmp_path, "v0.41.0", "v0.40.1")

    assert _next(tmp_path, "major").returncode == 2


def _script() -> dict[str, Any]:
    return runpy.run_path(str(_SCRIPT))


def _answers(
    monkeypatch: pytest.MonkeyPatch, *done: subprocess.CompletedProcess[str]
) -> list[tuple[list[str], dict[str, Any]]]:
    seen: list[tuple[list[str], dict[str, Any]]] = []

    def run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:  # noqa: ANN401
        seen.append((argv, kwargs))
        return done[len(seen) - 1]

    monkeypatch.setattr(subprocess, "run", run)
    return seen


def test_the_calls_pin_their_argv_and_options(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = _script()
    seen = _answers(
        monkeypatch,
        subprocess.CompletedProcess([], 0, "origin/trunk\n", ""),
        subprocess.CompletedProcess([], 0, "v0.9.2\nv0.10.0\n", ""),
    )
    assert script["main"](["minor"]) == 0
    assert capsys.readouterr().out == "v0.11.0\n"
    assert seen == [
        (
            ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
            {"capture_output": True, "text": True, "check": False, "timeout": 60},
        ),
        (
            ["git", "tag", "--list", "v*", "--merged", "trunk"],
            {"capture_output": True, "text": True, "check": True, "timeout": 60},
        ),
    ]


def test_no_origin_head_names_main(monkeypatch: pytest.MonkeyPatch) -> None:
    script = _script()
    _answers(monkeypatch, subprocess.CompletedProcess([], 128, "", "fatal: no\n"))
    assert script["default_branch"]() == "main"


@pytest.mark.parametrize(
    ("error", "said"),
    [
        (
            FileNotFoundError(2, "No such file or directory"),
            "next_tag: cannot run — [Errno 2] No such file or directory",
        ),
        (
            subprocess.TimeoutExpired(["git", "tag"], 60),
            "next_tag: cannot run — "
            "Command '['git', 'tag']' timed out after 60 seconds",
        ),
    ],
    ids=["missing", "timeout"],
)
def test_a_call_that_cannot_run_exits_2_on_stderr(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    error: BaseException,
    said: str,
) -> None:
    script = _script()

    def run(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(subprocess, "run", run)
    assert script["main"](["patch"]) == 2
    captured = capsys.readouterr()
    assert (captured.out, captured.err) == ("", f"{said}\n")


def test_a_failed_listing_exits_2_on_stderr(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    script = _script()

    def run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:  # noqa: ANN401
        if kwargs["check"]:
            raise subprocess.CalledProcessError(128, argv)
        return subprocess.CompletedProcess(argv, 0, "origin/main\n", "")

    monkeypatch.setattr(subprocess, "run", run)
    assert script["main"](["patch"]) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err == (
        "next_tag: cannot run — Command '['git', 'tag', '--list', 'v*', "
        "'--merged', 'main']' returned non-zero exit status 128.\n"
    )


@pytest.mark.slow
def test_a_stray_local_tag_is_no_base(tmp_path: Path) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "base")
    _git(tmp_path, "tag", "v0.9.0")
    _git(tmp_path, "checkout", "-q", "--detach")
    _git(tmp_path, "commit", "-q", "--allow-empty", "-m", "orphan")
    _git(tmp_path, "tag", "v0.10.0")
    _git(tmp_path, "checkout", "-q", "main")
    _assert_next(tmp_path, "v0.10.0", "v0.9.1")

    _git(tmp_path, "branch", "-m", "main", "trunk")
    assert _next(tmp_path, "patch").returncode == 2
    _git(tmp_path, "update-ref", "refs/remotes/origin/trunk", "trunk")
    _git(
        tmp_path,
        "symbolic-ref",
        "refs/remotes/origin/HEAD",
        "refs/remotes/origin/trunk",
    )
    _assert_next(tmp_path, "v0.10.0", "v0.9.1")
