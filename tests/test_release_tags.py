"""The release rule and the script that tags what origin lacks, on real git repos.

Why: 0176-cloud-tag design D2 and D3.
"""

import subprocess
from pathlib import Path

import pytest
from fake_worker import _commit, _git
from mflib import judged, releases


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
