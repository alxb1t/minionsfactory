"""The roadmap script: the first row of the line's roadmap the archive does not hold.

Each repository made under `tmp_path`. Why: 0181-autonomous-plan design D25 and D26.
"""

import importlib.util
import os
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from mflib import layout

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-plan" / "scripts" / "roadmap.py"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


roadmap = _load("roadmap", _SCRIPT)
brief_check = _load(
    "brief_check", _REPO / "skills" / "mf-plan" / "scripts" / "brief_check.py"
)

_HEAD = "| # | slug | bump | what | draft |\n|---|---|---|---|---|\n"
_ROWS = {
    "brief": "| 7a | brief | minor | the brief | `drafts/brief.md` |",
    "plan-files": "| 7b | plan-files | minor | the plan files | — |",
    "queues": "| 8 | queues | patch | the queues | — |",
}


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _write(root: Path, name: str, text: str) -> None:
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _repo(root: Path, text: str | None, archive: tuple[str, ...] = ()) -> str:
    _git(root, "init", "-q", "-b", "main")
    if text is not None:
        _write(root, "docs/refactoring/roadmap.md", text)
    for name in archive:
        _write(root, f"openspec/changes/archive/{name}/tasks.md", "x\n")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "--allow-empty", "-m", "base")
    return _git(root, "rev-parse", "HEAD")


def _table(*slugs: str) -> str:
    return "# The roadmap\n\n" + _HEAD + "\n".join(_ROWS[slug] for slug in slugs) + "\n"


def _next(
    root: Path, capsys: pytest.CaptureFixture[str], *args: str
) -> tuple[int, str, str]:
    code = roadmap.main(["next", *args])
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_next_prints_the_first_row_not_archived(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _repo(tmp_path, _table("brief", "plan-files", "queues"), ("0182-brief",))
    monkeypatch.chdir(tmp_path)
    assert _next(tmp_path, capsys) == (0, "plan-files minor · the plan files\n", "")
    done = subprocess.run(
        [sys.executable, str(_SCRIPT), "next"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
    )
    assert (done.returncode, done.stdout) == (0, "plan-files minor · the plan files\n")
    monkeypatch.chdir(tmp_path / "docs")
    assert _next(tmp_path, capsys) == (0, "plan-files minor · the plan files\n", "")


def test_a_suffix_is_no_archive_of_a_slug(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _repo(tmp_path, _table("queues"), ("0083-plan-queues", "0084-queues-two"))
    monkeypatch.chdir(tmp_path)
    assert _next(tmp_path, capsys) == (0, "queues patch · the queues\n", "")


def test_next_prints_done(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _repo(tmp_path, _table("brief", "queues"), ("0010-brief", "0011-queues"))
    monkeypatch.chdir(tmp_path)
    assert _next(tmp_path, capsys) == (0, "done\n", "")
    other = tmp_path / "empty"
    other.mkdir()
    _repo(other, _table())
    monkeypatch.chdir(other)
    assert _next(other, capsys) == (0, "done\n", "")


def test_a_draft_is_printed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _repo(tmp_path, _table("brief", "queues"))
    monkeypatch.chdir(tmp_path)
    assert _next(tmp_path, capsys) == (
        0,
        "brief minor · the brief · draft drafts/brief.md\n",
        "",
    )


@pytest.mark.slow
def test_a_malformed_roadmap_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    cases = {
        "missing": None,
        "prose": "no table here\n",
        "header": "| # | slug |\n|---|---|\n| 1 | a |\n",
        "cells": _HEAD + "| 7a | brief | minor |\n",
        "bump": _HEAD + "| 7a | brief | major | the brief | — |\n",
        "slug": _HEAD + "| 7a | Brief | minor | the brief | — |\n",
        "what": _HEAD + "| 7a | brief | minor |  | — |\n",
        "draft": _HEAD + "| 7a | brief | minor | the brief | drafts/brief.md |\n",
    }
    for name, text in cases.items():
        root = tmp_path / name
        root.mkdir()
        _repo(root, text)
        monkeypatch.chdir(root)
        code, out, err = _next(root, capsys)
        assert (code, out, name) == (2, "", name)
        assert err.startswith("roadmap: refused — "), name


def test_ref_names_the_revision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    first = _repo(tmp_path, _table("plan-files"))
    _write(tmp_path, "openspec/changes/archive/0001-plan-files/tasks.md", "x\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "archive")
    monkeypatch.chdir(tmp_path)
    assert _next(tmp_path, capsys) == (0, "done\n", "")
    assert _next(tmp_path, capsys, "--ref", first) == (
        0,
        "plan-files minor · the plan files\n",
        "",
    )
    for ref in ("nowhere", "-x"):
        code, out, err = _next(tmp_path, capsys, f"--ref={ref}")
        assert (code, out) == (2, "")
        assert err.startswith("roadmap: refused — "), ref
    monkeypatch.setenv("PATH", "")
    code, _, err = _next(tmp_path, capsys)
    assert code == 2
    assert "cannot run git" in err


def test_the_tracked_plan_files_name_nothing_outside(
    capsys: pytest.CaptureFixture[str],
) -> None:
    folder = layout.refactoring_dir(_REPO)
    drafts = sorted(folder.glob("drafts/*"))
    assert drafts
    files = [folder / "plan.md", folder / "roadmap.md", *drafts]
    for path in files:
        assert brief_check.main(["--outside", str(path)]) == 0, path
        assert capsys.readouterr().out == "", path


def test_pin_git_returns_stdout_under_its_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[list[str], dict[str, object]]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, "out\n", "")

    monkeypatch.setattr(subprocess, "run", run)
    assert roadmap.git("show", "HEAD:a") == "out\n"
    assert seen == [
        (
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
            + ["show", "HEAD:a"],
            {
                "cwd": Path(),
                "capture_output": True,
                "encoding": "utf-8",
                "env": {
                    **os.environ,
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                },
                "errors": "replace",
                "input": None,
                "timeout": 60,
            },
        )
    ]


def test_pin_git_refuses_with_the_stripped_stderr_or_the_cannot_run_line(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failed(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(argv, 128, "", "  fatal: boom\n")

    monkeypatch.setattr(subprocess, "run", failed)
    with pytest.raises(roadmap.Refused) as refused:
        roadmap.git("show", "HEAD:a")
    assert str(refused.value) == "fatal: boom"

    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(roadmap.Refused) as absent:
        roadmap.git("show", "HEAD:a")
    assert str(absent.value) == "cannot run git: git is missing"

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git", "show"], 60)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(roadmap.Refused) as late:
        roadmap.git("show", "HEAD:a")
    assert str(late.value) == "cannot run git: git show timed out"

    def denied(*args: object, **kwargs: object) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(subprocess, "run", denied)
    with pytest.raises(roadmap.Refused) as refused_start:
        roadmap.git("show", "HEAD:a")
    assert str(refused_start.value) == "cannot run git: [Errno 13] Permission denied"
