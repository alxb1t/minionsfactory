"""The judged-head rule and the foreign-commit check, on real git repositories.

Why: 0167-factory-folder design D8 and D9.
"""

import subprocess
from pathlib import Path

from fake_worker import _commit, _git
from mflib import judged, marks

_CARD = ".factory/debt/0001-R1.md"
_OTHER = ".factory/debt/0166-R1.md"
_TEXT = "- **0001·R1 — a**\n  - **Status:** open\n"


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


def _head(repo: Path, rev: str = "HEAD") -> str:
    return _git(repo, "rev-parse", rev)


def _recorded(repo: Path, rev: str = "HEAD") -> str:
    """Return the record line the scripts wrote for the commit `rev`."""
    line = marks.record_commit(
        "converge", _head(repo, f"{rev}^"), _head(repo, f"{rev}^{{tree}}"), [], []
    )
    return line + marks.record_sha(_head(repo, rev))


def test_a_head_is_judged_when_it_is_the_findings_head(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    head = _head(repo)

    def no_git(args: list[str]) -> tuple[int, str]:
        raise AssertionError(args)

    assert judged.judged(no_git, [head], head, "") is True
    assert judged.judged(no_git, [head, head], head, "") is True


def test_a_recorded_card_only_commit_past_the_head_is_judged(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    head = _head(repo)
    _commit(repo, {_CARD: _TEXT}, "card")
    tip = _head(repo)
    git = _runner(repo)
    assert judged.judged(git, [head], tip, _recorded(repo)) is True
    parent_and_tree = marks.record_commit(
        "converge", head, _head(repo, "HEAD^{tree}"), [], []
    )
    assert judged.judged(git, [head], tip, parent_and_tree) is True
    _commit(repo, {_OTHER: _TEXT}, "card two")
    assert judged.judged(git, [head], _head(repo), _recorded(repo)) is False
    both = _recorded(repo, "HEAD^") + _recorded(repo)
    assert judged.judged(git, [head], _head(repo), both) is True


def test_a_merge_or_a_code_path_past_the_head_is_unjudged(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    head = _head(repo)
    git = _runner(repo)
    _commit(repo, {_CARD: _TEXT, "code.py": "b\n"}, "card and code")
    assert judged.judged(git, [head], _head(repo), _recorded(repo)) is False
    _git(repo, "reset", "-q", "--hard", head)
    _commit(repo, {".Factory/debt/0001-R1.md": _TEXT}, "wrong case")
    assert judged.judged(git, [head], _head(repo), _recorded(repo)) is False
    _git(repo, "reset", "-q", "--hard", head)
    _commit(repo, {_CARD: _TEXT}, "card")
    assert judged.judged(git, [head], _head(repo), "") is False
    _git(repo, "reset", "-q", "--hard", head)
    _git(repo, "checkout", "-q", "-b", "side")
    _commit(repo, {"side.py": "s\n"}, "side")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {_CARD: _TEXT}, "card")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge", "side")
    merged = _head(repo)
    record = _recorded(repo, "HEAD^")
    assert judged.judged(git, [head], merged, record + _recorded(repo)) is False


def test_two_findings_at_two_heads_stay_unjudged(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    first = _head(repo)
    _commit(repo, {_CARD: _TEXT}, "card")
    second = _head(repo)
    git = _runner(repo)
    record = _recorded(repo)
    assert judged.judged(git, [first, first], second, record) is True
    assert judged.judged(git, [first, second], second, record) is False
    assert judged.judged(git, [], second, record) is False


def test_a_head_that_is_no_ancestor_or_a_failing_git_is_unjudged(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    head = _head(repo)
    _git(repo, "checkout", "-q", "-b", "side")
    _commit(repo, {"side.py": "s\n"}, "side")
    side = _head(repo)
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {_CARD: _TEXT}, "card")
    tip = _head(repo)
    git = _runner(repo)
    assert judged.judged(git, [side], tip, _recorded(repo)) is False
    assert judged.judged(git, [head], tip, _recorded(repo)) is True

    def broken_log(args: list[str]) -> tuple[int, str]:
        return (128, "") if args[0] == "log" else git(args)

    assert judged.judged(broken_log, [head], tip, _recorded(repo)) is False
    assert judged.judged(git, ["f" * 40], tip, "") is False


def test_a_commit_that_touches_the_folder_and_is_no_scripts_halts(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    _commit(repo, {_CARD: _TEXT}, "cards on main")
    _git(repo, "checkout", "-q", "-b", "version")
    git = _runner(repo)
    assert judged.foreign(git, "main", "HEAD", "") is None
    _commit(repo, {"code.py": "b\n"}, "builder")
    assert judged.foreign(git, "main", "HEAD", "") is None
    _git(repo, "rm", "-q", _CARD)
    _git(repo, "commit", "-q", "-m", "builder deletes a card")
    halt = judged.foreign(git, "main", "HEAD", "")
    assert halt is not None
    assert _head(repo) in halt
    assert _CARD in halt
    assert judged.foreign(git, "main", "HEAD", _recorded(repo)) is None


def test_a_path_that_hides_by_name_or_by_move_is_still_found(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    git = _runner(repo)
    _commit(repo, {".factory/debt/0001-é.md": _TEXT}, "a quoted name")
    halt = judged.foreign(git, "main", "HEAD", "")
    assert halt is not None
    assert ".factory/debt/0001-é.md" in halt
    _git(repo, "reset", "-q", "--hard", "main")
    _commit(repo, {".Factory/x": "x\n"}, "another case")
    assert ".Factory/x" in (judged.foreign(git, "main", "HEAD", "") or "")
    _git(repo, "reset", "-q", "--hard", "main")
    _commit(repo, {".factory": "a file\n"}, "the folder's parent as a file")
    assert ".factory" in (judged.foreign(git, "main", "HEAD", "") or "")
    _git(repo, "reset", "-q", "--hard", "main")
    _commit(repo, {_CARD: _TEXT}, "a card")
    _git(repo, "checkout", "-q", "-b", "later")
    _git(repo, "mv", _CARD, "moved.md")
    _git(repo, "commit", "-q", "-m", "a move out of the folder")
    halt = judged.foreign(git, "main", "HEAD", "")
    assert halt is not None
    assert _CARD in halt


def test_a_merge_taking_a_path_whole_from_one_parent_passes(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    _commit(repo, {"code.py": "b\n"}, "builder")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {_OTHER: _TEXT}, "another release's card")
    _git(repo, "checkout", "-q", "version")
    git = _runner(repo)
    _git(repo, "merge", "-q", "--no-ff", "-m", "chore(integrate): merge main", "main")
    assert judged.foreign(git, "main", "HEAD", "") is None
    _git(repo, "reset", "-q", "--hard", "HEAD^")
    _git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    (repo / _OTHER).write_text("a hand-merged mix\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "mixed")
    halt = judged.foreign(git, "main", "HEAD", "")
    assert halt is not None
    assert _OTHER in halt


def test_a_commit_with_no_parent_is_judged_by_what_it_holds(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "--orphan", "stray")
    _git(repo, "rm", "-rfq", ".")
    _commit(repo, {_CARD: _TEXT}, "a root")
    git = _runner(repo)
    halt = judged.foreign(git, "main", "stray", "")
    assert halt is not None
    assert _CARD in halt
    assert [c.parents for c in judged.commits(git, "stray")] == [()]


def test_a_failing_git_halts_the_check(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    assert judged.foreign(_runner(repo), "nowhere", "HEAD", "") == (
        "git log --reverse --format=%H%x00%P%x00%T nowhere..HEAD exit 128"
    )


def test_the_halt_says_a_revert_does_not_answer_it(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    _commit(repo, {_CARD: _TEXT}, "a builder's card")
    text = judged.foreign(_runner(repo), "main", "HEAD", "")
    assert text is not None
    assert "a revert does not answer it" in text
    assert "takes the commit off the branch" in text
    assert "makes a merge again, taking each card file whole from one parent" in text
