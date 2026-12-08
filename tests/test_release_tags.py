"""The release rule and the script that tags what origin lacks, on real git repos.

Why: 0176-cloud-tag design D2 and D3.
"""

import base64
import importlib.util
import os
import runpy
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import pytest
from fake_worker import _commit, _git
from mflib import judged, releases

_SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "release_tags.py"
_KEPT = "release_tags: kept v0.1.0 — a local tag is not the release's annotated tag\n"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("release_tags", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


script = _load()


def _runner(repo: Path) -> judged.Git:
    def run(args: list[str]) -> tuple[int, str]:
        done = subprocess.run(
            ["git", *args],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
        return done.returncode, done.stdout

    return run


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, {"code.py": "a\n"}, "base")
    return repo


def _merge(repo: Path, branch: str, subject: str, moved: bool = False) -> str:
    """Merge a branch whose tip says `subject` into `main`; return the tip's sha.

    With `moved`, `main` changes a file after the branch is cut, so the merge's tree
    differs from the tip's.
    """
    _git(repo, "switch", "-q", "-c", branch)
    _git(repo, "commit", "-q", "--allow-empty", "-m", subject)
    tip = _git(repo, "rev-parse", "HEAD")
    _git(repo, "switch", "-q", "main")
    if moved:
        _commit(repo, {f"{branch}.txt": "x\n"}, f"work after {branch}")
    _git(repo, "merge", "-q", "--no-ff", "-m", f"Merge branch '{branch}'", branch)
    return tip


def _release(repo: Path, tag: str) -> str:
    """Merge a release branch of `tag` into `main`; return the release commit."""
    return _merge(repo, f"release-{tag}", f"chore(release): {tag}")


def test_a_release_merge_gives_its_tag_on_the_release_commit(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    commit = _release(repo, "v0.1.0")
    assert releases.held(_runner(repo), "main") == {"v0.1.0": commit}


def test_several_release_merges_each_give_their_tag(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    first = _release(repo, "v0.1.0")
    second = _release(repo, "v0.2.0")
    assert releases.held(_runner(repo), "main") == {"v0.1.0": first, "v0.2.0": second}


@pytest.mark.parametrize("subject", ["chore(release): v0.4.0-rc", "v0.4.0"])
def test_a_subject_that_is_no_releases_gives_none(tmp_path: Path, subject: str) -> None:
    repo = _repo(tmp_path)
    _merge(repo, "odd", subject)
    assert releases.held(_runner(repo), "main") == {}


def test_a_merge_whose_tree_differs_from_the_release_commits_gives_none(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    _merge(repo, "release-v0.5.0", "chore(release): v0.5.0", moved=True)
    assert releases.held(_runner(repo), "main") == {}


def test_a_history_with_no_merge_gives_none(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.6.0")
    assert releases.held(_runner(repo), "main") == {}


def test_a_runner_that_exits_non_zero_raises_git_failed() -> None:
    def refuse(args: list[str]) -> tuple[int, str]:
        return 3, ""

    with pytest.raises(judged.GitFailed, match=r"git log .* exit 3"):
        releases.held(refuse, "main")


def _publish(tmp_path: Path, repo: Path) -> tuple[Path, Path]:
    """Push `main` of `repo` to a bare `origin`; return it and a clone of it."""
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(repo, "push", "-q", str(origin), "main")
    clone = tmp_path / "clone"
    _git(tmp_path, "clone", "-q", str(origin), str(clone))
    return origin, clone


def _releases(tmp_path: Path, tags: list[str]) -> tuple[Path, Path, dict[str, str]]:
    """Return a bare `origin`, a clone of it and each tag's release commit."""
    repo = _repo(tmp_path)
    commits = {tag: _release(repo, tag) for tag in tags}
    origin, clone = _publish(tmp_path, repo)
    return origin, clone, commits


def _origin_tags(origin: Path) -> dict[str, tuple[str, str, str]]:
    """Return each tag `origin` lists as `{tag: (type, commit, subject)}`."""
    names = _git(origin, "for-each-ref", "--format=%(refname:short)", "refs/tags")
    return {
        name: (
            _git(origin, "cat-file", "-t", name),
            _git(origin, "rev-parse", f"{name}^{{commit}}"),
            _git(
                origin,
                "for-each-ref",
                "--format=%(contents:subject)",
                f"refs/tags/{name}",
            ),
        )
        for name in names.split()
    }


def _tag(
    clone: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[int, str]:
    """Run `main` in `clone` with no token; return its exit code and its output."""
    monkeypatch.chdir(clone)
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    code = script.main([])
    return code, capsys.readouterr().out


def test_a_missing_tag_is_pushed_annotated_on_the_release_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, clone, commits = _releases(tmp_path, ["v0.1.0"])
    code, out = _tag(clone, monkeypatch, capsys)
    assert (code, out) == (0, "release_tags: pushed v0.1.0\n")
    assert _origin_tags(origin) == {"v0.1.0": ("tag", commits["v0.1.0"], "v0.1.0")}
    tagger = _git(origin, "for-each-ref", "--format=%(taggername)", "refs/tags")
    assert tagger == "github-actions[bot]"
    refs = _git(origin, "for-each-ref", "--format=%(refname)")
    assert refs.splitlines() == ["refs/heads/main", "refs/tags/v0.1.0"]


def test_several_missing_tags_are_each_pushed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, clone, commits = _releases(tmp_path, ["v0.1.0", "v0.2.0"])
    code, out = _tag(clone, monkeypatch, capsys)
    assert code == 0
    assert sorted(out.splitlines()) == [
        "release_tags: pushed v0.1.0",
        "release_tags: pushed v0.2.0",
    ]
    assert {tag: found[1] for tag, found in _origin_tags(origin).items()} == commits


@pytest.mark.parametrize("where", ["release", "elsewhere"])
def test_a_tag_origin_lists_is_left_wherever_it_points(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    where: str,
) -> None:
    origin, clone, commits = _releases(tmp_path, ["v0.1.0"])
    base = _git(origin, "rev-list", "--max-parents=0", "main")
    target = commits["v0.1.0"] if where == "release" else base
    _git(origin, "tag", "v0.1.0", target)
    code, out = _tag(clone, monkeypatch, capsys)
    assert (code, out) == (0, "release_tags: stands v0.1.0\n")
    assert _git(origin, "rev-parse", "v0.1.0") == target


@pytest.mark.parametrize(
    ("message", "at_release"),
    [("v0.1.0", False), (None, True), ("other", True)],
    ids=["points-elsewhere", "lightweight", "another-message"],
)
def test_a_local_tag_that_is_not_the_releases_is_kept_unpushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    message: str | None,
    at_release: bool,
) -> None:
    origin, clone, commits = _releases(tmp_path, ["v0.1.0"])
    base = _git(origin, "rev-list", "--max-parents=0", "main")
    target = commits["v0.1.0"] if at_release else base
    annotation = ["-a", "-m", message] if message else []
    _git(clone, "tag", *annotation, "v0.1.0", target)
    code, out = _tag(clone, monkeypatch, capsys)
    assert (code, out) == (0, _KEPT)
    assert _origin_tags(origin) == {}


def test_a_local_annotated_tag_that_is_the_releases_is_pushed_as_it_stands(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, clone, commits = _releases(tmp_path, ["v0.1.0"])
    _git(clone, "tag", "-a", "-m", "v0.1.0", "v0.1.0", commits["v0.1.0"])
    code, out = _tag(clone, monkeypatch, capsys)
    assert (code, out) == (0, "release_tags: pushed v0.1.0\n")
    assert _git(origin, "rev-parse", "v0.1.0") == _git(clone, "rev-parse", "v0.1.0")


@pytest.mark.parametrize("refused", ["v0.1.0", "v0.2.0"])
def test_a_refused_tag_leaves_the_other_pushed_and_ends_in_exit_1(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    refused: str,
) -> None:
    origin, clone, _ = _releases(tmp_path, ["v0.1.0", "v0.2.0"])
    hook = origin / "hooks" / "pre-receive"
    hook.write_text(
        f'#!/bin/sh\nwhile read old new ref; do\n  [ "$ref" = "refs/tags/{refused}" ]'
        " && exit 1\ndone\nexit 0\n"
    )
    hook.chmod(0o755)
    other = "v0.2.0" if refused == "v0.1.0" else "v0.1.0"
    code, out = _tag(clone, monkeypatch, capsys)
    lines = out.splitlines()
    assert code == 1
    assert f"release_tags: pushed {other}" in lines
    failed = f"release_tags: failed {refused} — git push: "
    assert any(line.startswith(failed) for line in lines)
    assert set(_origin_tags(origin)) == {other}


def test_a_tag_git_cannot_make_fails_and_ends_in_exit_1(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, clone, _ = _releases(tmp_path, ["v0.1.0"])
    locks = clone / ".git" / "refs" / "tags"
    locks.mkdir(parents=True, exist_ok=True)
    (locks / "v0.1.0.lock").write_text("")
    code, out = _tag(clone, monkeypatch, capsys)
    assert code == 1
    assert out.startswith("release_tags: failed v0.1.0 — git tag: ")
    assert _origin_tags(origin) == {}


def test_a_commit_that_only_says_it_is_a_release_gets_no_tag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = _repo(tmp_path)
    _git(repo, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.9.0")
    origin, clone = _publish(tmp_path, repo)
    assert _tag(clone, monkeypatch, capsys) == (0, "")
    assert _origin_tags(origin) == {}


def test_an_unreadable_origin_ends_in_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, clone, _ = _releases(tmp_path, ["v0.1.0"])
    _git(clone, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    code, out = _tag(clone, monkeypatch, capsys)
    assert code == 2
    assert out.startswith("release_tags: unreadable — origin: ")


def test_an_unreadable_head_ends_in_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, _, _ = _releases(tmp_path, ["v0.1.0"])
    unborn = tmp_path / "unborn"
    unborn.mkdir()
    _git(unborn, "init", "-q", "-b", "main")
    _git(unborn, "remote", "add", "origin", str(origin))
    code, out = _tag(unborn, monkeypatch, capsys)
    assert code == 2
    assert out.startswith("release_tags: unreadable — git log ")


def test_a_git_that_does_not_end_in_time_reads_as_a_failed_call(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    fake = tmp_path / "bin" / "git"
    fake.parent.mkdir()
    fake.write_text("#!/bin/sh\nexec /bin/sleep 5\n")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{fake.parent}{os.pathsep}{os.environ['PATH']}")
    monkeypatch.setattr(script, "TIMEOUT", 0.2)
    code, out = _tag(tmp_path, monkeypatch, capsys)
    assert code == 2
    assert out.startswith("release_tags: unreadable — origin: ")
    assert "timed out" in out


def test_the_script_run_as_a_program_exits_with_the_code_of_main(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, clone, _ = _releases(tmp_path, ["v0.1.0"])
    _git(clone, "remote", "set-url", "origin", str(tmp_path / "missing.git"))
    monkeypatch.chdir(clone)
    monkeypatch.setattr(sys, "path", list(sys.path))
    monkeypatch.setattr(sys, "argv", [str(_SCRIPT)])
    with pytest.raises(SystemExit) as stopped:
        runpy.run_path(str(_SCRIPT), run_name="__main__")
    assert stopped.value.code == 2


def test_origin_env_with_a_token_holds_the_config_keys_of_the_extra_header() -> None:
    secret = base64.b64encode(b"x-access-token:tok").decode()
    assert script.origin_env("tok") == {
        **os.environ,
        "GIT_CONFIG_COUNT": "1",
        "GIT_CONFIG_KEY_0": "http.https://github.com/.extraheader",
        "GIT_CONFIG_VALUE_0": f"AUTHORIZATION: basic {secret}",
    }


def test_origin_env_without_a_token_gives_the_process_environment() -> None:
    assert script.origin_env(None) == dict(os.environ)
