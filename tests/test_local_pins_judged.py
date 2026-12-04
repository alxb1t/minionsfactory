"""Cases for slice AC: `layout`'s card names, `debtfile`'s untracked/_stands/old_cards,
and `judged`'s card_commit/judged/foreign, at 80c1ce1a.

Shapes of a bad file record what is seen today; they judge nothing.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from fake_worker import _commit, _git
from mflib import debtfile, judged, layout, marks

_TEXT = "- **0001·R1 — a**\n  - **Status:** open\n"
_CARD = ".factory/debt/0001-R1.md"


def _runner(repo: Path) -> judged.Git:
    def run(args: list[str]) -> tuple[int, str]:
        done = subprocess.run(
            ["git", *args], cwd=repo, capture_output=True, text=True, check=False
        )
        return done.returncode, done.stdout

    return run


def _repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, {"code.py": "a\n"}, "base")
    return repo


def _rev(repo: Path, rev: str = "HEAD") -> str:
    return _git(repo, "rev-parse", rev)


def _by_sha(repo: Path, rev: str = "HEAD") -> str:
    """A record line naming the commit by its sha only."""
    return marks.record_commit(
        "converge", "0" * 40, "1" * 40, [], []
    ) + marks.record_sha(_rev(repo, rev))


def _by_parent_tree(repo: Path, rev: str = "HEAD") -> str:
    """A record line naming the commit by its parent and tree, no sha line."""
    return marks.record_commit(
        "converge", _rev(repo, f"{rev}^"), _rev(repo, f"{rev}^{{tree}}"), [], []
    )


# ---- layout ----------------------------------------------------------------


def test_card_name_and_ident_turn_only_the_first_mark() -> None:
    assert layout.card_name("0162·S3") == "0162-S3.md"
    assert layout.card_name("0162·A·B") == "0162-A·B.md"
    assert layout.card_ident("0162-S3.md") == "0162·S3"
    assert layout.card_ident("0162-A-B.md") == "0162·A-B"


# ---- debtfile.untracked ----------------------------------------------------


def test_untracked_names_each_card_neither_held_nor_kept() -> None:
    cards = ["0200·S1", "0200·S2", "0300·S3"]
    one = ".factory/debt/0200-S1.md: it is untracked"
    three = ".factory/debt/0300-S3.md: it is untracked"
    # the default `kept` is empty
    assert debtfile.untracked(cards, {"0200·S2"}) == [one, three]
    assert debtfile.untracked(cards, {"0200·S2"}, {"0300·S3"}) == [one]
    assert debtfile.untracked(cards, set(), {"0200·S1", "0200·S2"}) == [three]
    assert debtfile.untracked(cards, {"0200·S1", "0200·S2", "0300·S3"}) == []
    assert debtfile.untracked([], set()) == []


# ---- debtfile._stands (private: its callers read a None and a False alike) --


def test_stands_says_false_for_a_missing_name_and_does_not_widen(
    tmp_path: Path,
) -> None:
    assert debtfile._stands(tmp_path / "missing", "w") is False
    (tmp_path / "here").write_text("x")
    assert debtfile._stands(tmp_path / "here", "w") is True
    (tmp_path / "dangling").symlink_to(tmp_path / "missing")
    assert debtfile._stands(tmp_path / "dangling", "w") is True
    with pytest.raises(debtfile.Unreadable) as nulled:
        debtfile._stands(Path(f"{tmp_path}\x00x"), "w")
    assert nulled.value.reason.startswith("w: ")
    # a type error is not an OSError or a ValueError: it passes through
    with pytest.raises(TypeError):
        debtfile._stands(None, "w")  # ty: ignore[invalid-argument-type]


# ---- debtfile.old_cards / file_cards: shapes of today -----------------------


def _old(tmp_path: Path, data: bytes, name: str = "debt.md") -> Path:
    (tmp_path / ".minions").mkdir(exist_ok=True)
    path = tmp_path / ".minions" / name
    path.write_bytes(data)
    return path


def test_the_old_file_shapes(tmp_path: Path) -> None:
    # no file at the name: no cards
    assert debtfile.old_cards(tmp_path) == {}
    # empty
    _old(tmp_path, b"")
    assert debtfile.old_cards(tmp_path) == {}
    # CRLF line ends: the card is found, the text read has LF only
    crlf = _TEXT.replace("\n", "\r\n")
    _old(tmp_path, crlf.encode())
    got = debtfile.old_cards(tmp_path)
    assert list(got) == ["0001·R1"]
    assert got["0001·R1"] == _TEXT
    # a title holding the dash twice: the id is the first token
    twice = "- **0001·R1 — a — b**\n  - **Status:** open\n"
    _old(tmp_path, twice.encode())
    assert list(debtfile.old_cards(tmp_path)) == ["0001·R1"]
    # a bad byte
    _old(tmp_path, b"\xff\xfe")
    with pytest.raises(debtfile.Unreadable) as bad:
        debtfile.old_cards(tmp_path)
    assert bad.value.reason == ".minions/debt.md: it is not UTF-8"
    # a link to a regular file, and a dangling one
    (tmp_path / ".minions" / "debt.md").unlink()
    (tmp_path / "t.md").write_text(_TEXT)
    (tmp_path / ".minions" / "debt.md").symlink_to(tmp_path / "t.md")
    with pytest.raises(debtfile.Unreadable) as linked:
        debtfile.old_cards(tmp_path)
    assert linked.value.reason == ".minions/debt.md: it is a link"
    (tmp_path / ".minions" / "debt.md").unlink()
    (tmp_path / ".minions" / "debt.md").symlink_to(tmp_path / "gone.md")
    with pytest.raises(debtfile.Unreadable) as dangling:
        debtfile.old_cards(tmp_path)
    assert dangling.value.reason == ".minions/debt.md: it is a link"
    # a folder at the name
    (tmp_path / ".minions" / "debt.md").unlink()
    (tmp_path / ".minions" / "debt.md").mkdir()
    with pytest.raises(debtfile.Unreadable) as folder:
        debtfile.old_cards(tmp_path)
    assert folder.value.reason == ".minions/debt.md: it is not a file"


@pytest.mark.slow
def test_the_old_file_as_a_fifo_is_refused_in_a_child(tmp_path: Path) -> None:
    (tmp_path / ".minions").mkdir()
    os.mkfifo(tmp_path / ".minions" / "debt.md")
    code = (
        "import sys; from pathlib import Path; from mflib import debtfile\n"
        "try: debtfile.old_cards(Path(sys.argv[1]))\n"
        "except debtfile.Unreadable as u: print(u.reason)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=30,
        check=True,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert done.stdout.strip() == ".minions/debt.md: it is not a file"


# ---- judged.card_commit ------------------------------------------------------


def test_card_commit_is_false_for_a_merge_and_for_a_root_commit(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    git = _runner(repo)
    # a merge with no path changed from every parent: still not a card commit
    _git(repo, "checkout", "-q", "-b", "side")
    _commit(repo, {"side.py": "s\n"}, "side")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, {_CARD: _TEXT}, "card")
    _git(repo, "merge", "-q", "--no-ff", "-m", "merge", "side")
    merge = judged.commits(git, "HEAD^..HEAD")[-1]
    assert len(merge.parents) == 2
    assert judged.card_commit(git, merge, _by_sha(repo)) is False
    # a root commit: no parent, so False, no index error
    root = judged.commits(git, _rev(repo, "HEAD~2"))[0]
    assert root.parents == ()
    assert judged.card_commit(git, root, _by_sha(repo, "HEAD~2")) is False


def test_card_commit_is_false_when_the_record_does_not_name_it(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(repo, {_CARD: _TEXT}, "card")
    git = _runner(repo)
    commit = judged.commits(git, "HEAD^..HEAD")[0]
    assert judged.card_commit(git, commit, "") is False
    assert judged.card_commit(git, commit, _by_sha(repo)) is True
    assert judged.card_commit(git, commit, _by_parent_tree(repo)) is True


def test_card_commit_wants_the_folder_name_with_its_slash(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _commit(repo, {".factory/debtx": "x\n"}, "a name that begins like the folder")
    git = _runner(repo)
    commit = judged.commits(git, "HEAD^..HEAD")[0]
    assert judged.card_commit(git, commit, _by_sha(repo)) is False
    _git(repo, "reset", "-q", "--hard", "HEAD^")
    _commit(repo, {_CARD: _TEXT, ".factory/debt/sub/x": "x\n"}, "a nested name")
    commit = judged.commits(_runner(repo), "HEAD^..HEAD")[0]
    assert judged.card_commit(git, commit, _by_sha(repo)) is True


# ---- judged.judged -----------------------------------------------------------


def test_judged_lets_a_git_error_other_than_a_failed_call_through(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    head = _rev(repo)
    _commit(repo, {_CARD: _TEXT}, "card")
    tip = _rev(repo)
    git = _runner(repo)

    def odd(args: list[str]) -> tuple[int, str]:
        if args[0] == "log":
            raise RuntimeError("the runner broke")
        return git(args)

    with pytest.raises(RuntimeError):
        judged.judged(odd, [head], tip, _by_sha(repo))
    # a non-zero exit of the log is still False
    assert (
        judged.judged(lambda a: (128, "") if a[0] == "log" else git(a), [head], tip, "")
        is False
    )


def test_judged_asks_git_whether_the_head_is_an_ancestor(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    head = _rev(repo)
    _commit(repo, {_CARD: _TEXT}, "card")
    tip = _rev(repo)
    git = _runner(repo)
    asked: list[list[str]] = []

    def watch(args: list[str]) -> tuple[int, str]:
        asked.append(args)
        return git(args)

    assert judged.judged(watch, [head], tip, _by_sha(repo)) is True
    assert asked[0] == ["merge-base", "--is-ancestor", head, tip]


# ---- judged.foreign ----------------------------------------------------------


def test_foreign_names_the_first_path_in_sorted_order(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    names = ["h", "c", "f", "a", "g", "d", "b", "e"]
    _commit(repo, {f".factory/debt/{n}.md": "x\n" for n in names}, "foreign")
    git = _runner(repo)
    halt = judged.foreign(git, "main", "HEAD", "")
    assert halt is not None
    assert halt.startswith(
        f"commit {_rev(repo)} changes .factory/debt/a.md, and no script"
    )


def test_foreign_halt_text_is_exact(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    _commit(repo, {_CARD: _TEXT}, "foreign")
    halt = judged.foreign(_runner(repo), "main", "HEAD", "")
    assert halt == (
        f"commit {_rev(repo)} changes {_CARD}, and no script made it: only the scripts"
        " write the debt cards. A person takes the commit off the branch, or makes a"
        " merge again, taking each card file whole from one parent; a revert does not"
        " answer it"
    )


def test_foreign_passes_a_name_that_only_begins_like_the_folder(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    _commit(repo, {".factoryx/a": "x\n", ".factory2": "x\n"}, "near names")
    assert judged.foreign(_runner(repo), "main", "HEAD", "") is None


def test_foreign_accepts_a_commit_the_record_names_by_parent_and_tree(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    _git(repo, "checkout", "-q", "-b", "version")
    _commit(repo, {_CARD: _TEXT}, "scripts' card commit")
    git = _runner(repo)
    # no sha line: the parent and the tree alone name it, in that order
    assert judged.foreign(git, "main", "HEAD", _by_parent_tree(repo)) is None
    swapped = marks.record_commit(
        "converge", _rev(repo, "HEAD^{tree}"), _rev(repo, "HEAD^"), [], []
    )
    assert judged.foreign(git, "main", "HEAD", swapped) is not None


def test_foreign_lets_a_git_error_other_than_a_failed_call_through(
    tmp_path: Path,
) -> None:
    repo = _repo(tmp_path)
    git = _runner(repo)

    def odd(args: list[str]) -> tuple[int, str]:
        raise RuntimeError("the runner broke")

    with pytest.raises(RuntimeError):
        judged.foreign(odd, "main", "HEAD", "")
    assert (
        judged.foreign(lambda a: (128, ""), "main", "HEAD", "")
        == "git log --reverse --format=%H%x00%P%x00%T main..HEAD exit 128"
    )
    assert judged.foreign(git, "main", "HEAD", "") is None


def test_a_recorded_commit_of_the_factory_gitignore_is_foreign_free_but_no_card_commit(
    tmp_path: Path,
) -> None:
    # kept by D13
    repo = _repo(tmp_path)
    head = _rev(repo)
    _commit(repo, {".factory/.gitignore": "local/\n"}, "upgrade")
    git = _runner(repo)
    commit = judged.commits(git, "HEAD^..HEAD")[0]
    assert judged.card_commit(git, commit, _by_sha(repo)) is False
    assert judged.judged(git, [head], _rev(repo), _by_sha(repo)) is False
    assert judged.foreign(git, head, "HEAD", _by_sha(repo)) is None
    assert ".factory/.gitignore" in (judged.foreign(git, head, "HEAD", "") or "")
