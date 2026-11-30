"""Cases for region C: the release's `_derived`, `_workers` and `_debt`, at 3ddacfdd.

Each test records what a caller sees today. The shapes of a bad debt file judge nothing.
A test marked `# turns: <decision>` pins the one-file form (`.minions/debt.md`, lock).
"""

import os
import shutil
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from test_release import CHANGE, Repo, repo  # noqa: F401  (the fixture)

_CARDS = (
    "# Debt\n\n## 0000-old\n\n- **0000·R1 — paid**\n  - **Status:** open\n\n"
    "## 0000-other\n\n- **0000·R2 — kept**\n  - **Status:** open\n"
)


@pytest.fixture(autouse=True)
def _no_hang() -> Iterator[None]:
    """Fail a test that runs past 20 s, as a wait on a lock would."""

    def fire(signum: int, frame: object) -> None:
        raise TimeoutError("hung")

    old = signal.signal(signal.SIGALRM, fire)
    signal.alarm(20)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _debt_path(repo: Repo) -> Path:  # noqa: F811
    return repo.root / ".minions" / "debt.md"


def _pay(repo: Repo, ids: str = "[0000·R1]") -> tuple[int, str, list[str]]:  # noqa: F811
    """Run `_debt` for a proposal's `debt:`.

    Return the exit code (0 none), the stop line and the ok lines.
    """
    out: list[str] = []
    repo.ns._ok = out.append  # ty: ignore[unresolved-attribute]
    try:
        repo.ns._debt(repo.root, {"debt": ids})
    except repo.ns.Stop as stop:
        return stop.code, str(stop), out
    return 0, "", out


# --- _derived -----------------------------------------------------------------------


def test_derived_is_the_set_a_release_writes(repo: Repo) -> None:  # noqa: F811
    derived = repo.ns._derived
    # Any file under the spec and change folders, Markdown or not [3].
    assert derived("openspec/specs/a/code.py", CHANGE)
    assert derived("openspec/changes/x/y.json", CHANGE)
    # The folder names end in a slash [8 12].
    assert not derived("openspec/specsX/a.py", CHANGE)
    assert not derived("openspec/changesX/a.py", CHANGE)
    # Markdown by its dot: `.md`, not any name that ends in `md` [19].
    assert derived("docs/a.md", CHANGE)
    assert not derived("docs/amd", CHANGE)
    assert not derived("src/code.py", CHANGE)
    assert derived(f"metrics/changes/{CHANGE}.json", CHANGE)
    assert not derived("metrics/changes/other.json", CHANGE)


# --- _workers -----------------------------------------------------------------------


def test_workers_none_and_a_spec_of_any_extension(repo: Repo) -> None:  # noqa: F811
    git = repo.ns.Git(repo.root)
    out: list[str] = []
    repo.ns._ok = out.append  # ty: ignore[unresolved-attribute]
    # A clean tree: the paths line says `none` [242].
    assert repo.ns._workers(git) == []
    assert out == ["paths · none"]
    # A file under openspec/specs/ passes whatever its extension [205].
    repo.put("openspec/specs/todo/code.py", "x = 1\n")
    out.clear()
    assert repo.ns._workers(git) == ["openspec/specs/todo/code.py"]
    assert out == ["paths · openspec/specs/todo/code.py"]


def test_workers_the_paths_a_worker_may_leave(repo: Repo) -> None:  # noqa: F811
    git = repo.ns.Git(repo.root)
    repo.ns._ok = lambda what: None  # ty: ignore[unresolved-attribute]
    # Markdown by its dot, anywhere; the name `README.md` and `Cargo.md` hold an `R`
    # and a `C`
    # and are no rename [171, 208-218].
    repo.put("README.md", "x\n")
    repo.settle()
    repo.put("README.md", "y\n")
    repo.put("Cargo.md", "z\n")
    assert repo.ns._workers(git) == ["README.md", "Cargo.md"]
    # Any other path halts naming it: a spec folder name needs its slash, a Markdown
    # name its dot.
    for path in (
        "src/code.py",
        "openspec/specsX/a.py",
        "docs/amd",
        "a.m",
        "a.MD",
        "a.md.txt",
    ):
        repo.put(path, "x\n")
        with pytest.raises(repo.ns.Stop) as stop:
            repo.ns._workers(git)
        assert (stop.value.code, str(stop.value)) == (
            1,
            f"release: halt — paths: {path} is no spec and no Markdown file",
        )
        (repo.root / path).unlink()


def test_workers_a_rename_in_the_worktree_alone_halts(repo: Repo) -> None:  # noqa: F811
    repo.put("README.md", "x\n")
    repo.settle()
    repo.git("mv", "README.md", "NEW.md")
    repo.git("reset", "-q")
    repo.git("add", "-N", "NEW.md")
    assert " R README.md -> NEW.md" in repo.git("status", "--porcelain")
    with pytest.raises(repo.ns.Stop) as stop:
        repo.ns._workers(repo.ns.Git(repo.root))
    # The code is two characters; a rename in the second place counts [170].
    assert str(stop.value) == "release: halt — paths: README.md → NEW.md is a rename"


def test_workers_a_copy_halts_like_a_rename(repo: Repo) -> None:  # noqa: F811
    repo.git("config", "status.renames", "copies")
    repo.put("README.md", "line one\nline two\nline three\nline four\n")
    repo.settle()
    repo.put("README.md", "line one\nline two\nline three\nline four\nfive\n")
    repo.put("COPY.md", "line one\nline two\nline three\nline four\n")
    repo.git("add", "-A")
    assert "C  README.md -> COPY.md" in repo.git("status", "--porcelain")
    git = repo.ns.Git(repo.root)
    with pytest.raises(repo.ns.Stop) as stop:
        repo.ns._workers(git)
    # The halt names the source first, then the copy; the word is `rename` [182].
    assert (stop.value.code, str(stop.value)) == (
        1,
        "release: halt — paths: README.md → COPY.md is a rename",
    )


# --- _debt --------------------------------------------------------------------------


def test_debt_no_key_is_none(repo: Repo) -> None:  # noqa: F811
    # No `debt:` and no `backlog:` key, an empty value and `[]` all read as none
    # [269 271-273].
    out: list[str] = []
    repo.ns._ok = out.append  # ty: ignore[unresolved-attribute]
    for keys in ({}, {"debt": ""}, {"debt": "[]"}, {"backlog": "[]"}):
        repo.ns._debt(repo.root, keys)
    assert out == ["debt: none"] * 4
    assert not _debt_path(repo).exists()


def test_debt_a_missing_file_is_not_written_for_an_unknown_card(repo: Repo) -> None:  # noqa: F811
    # Nothing paid → nothing written: a missing debt file stays missing [305].
    code, _line, out = _pay(repo, "[0000·R9]")
    assert (code, out) == (0, ["debt: 0000·R9 not found"])
    assert not _debt_path(repo).exists()


def test_debt_a_bad_byte_stays_when_nothing_is_paid(repo: Repo) -> None:  # noqa: F811
    _debt_path(repo).write_bytes(b"# Debt\n\xff\xfe\n")
    _pay(repo, "[0000·R9]")
    assert _debt_path(repo).read_bytes() == b"# Debt\n\xff\xfe\n"  # [305]
    # Paid: the file is read with the bad byte replaced and written back so.
    _debt_path(repo).write_bytes(
        b"# Debt\n\xff\xfe\n\n## 0000-old\n" + "- **0000·R1 — x**\n".encode()
    )
    _pay(repo)
    assert _debt_path(repo).read_text() == "# Debt\n��\n\n"


def test_debt_clears_through_the_lock_it_names(repo: Repo) -> None:  # noqa: F811
    _debt_path(repo).write_text(_CARDS)
    repo.swap("DEBT_WAIT", 0)
    seen: list[bool] = []
    real = repo.ns.mflib.debtfile.read

    def watch(path: Path) -> str:
        seen.append((repo.root / ".minions" / "debt.lock").is_dir())
        return real(path)

    repo.ns.mflib.debtfile.read = watch
    try:
        code, _line, out = _pay(repo)
    finally:
        repo.ns.mflib.debtfile.read = real
    # The lock is `.minions/debt.lock`, held while the file is read; gone after [296].
    # turns: G5 — the lock goes.
    assert (code, out) == (0, ["debt: 0000·R1 cleared"])
    assert seen == [True]
    assert not (repo.root / ".minions" / "debt.lock").exists()


def test_debt_held_names_whole_minutes(
    repo: Repo,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (repo.root / ".minions" / "debt.lock").mkdir()
    debtfile = repo.ns.mflib.debtfile
    slept: list[float] = []
    monkeypatch.setattr(debtfile, "LOCK_POLL", 30)
    monkeypatch.setattr(debtfile.time, "sleep", slept.append)
    # The lock waits `DEBT_WAIT` seconds in steps of `LOCK_POLL`; the message counts
    # minutes [311].
    repo.swap("DEBT_WAIT", 120)
    code, line, _ = _pay(repo)
    assert (code, line) == (1, "release: halt — .minions/debt.lock held for 2 minutes")
    assert slept == [30, 30, 30, 30]
    # Whole minutes, rounded down: 118 s is 1 minute [314].
    repo.swap("DEBT_WAIT", 118)
    assert (
        _pay(repo)[1] == "release: halt — .minions/debt.lock held for 1 minutes"
    )  # turns: G5


def test_debt_only_a_failed_write_is_cannot_run(repo: Repo) -> None:  # noqa: F811
    # No `.minions` folder: the lock's mkdir fails, and the OSError is not caught [333].
    shutil.rmtree(repo.root / ".minions")
    with pytest.raises(FileNotFoundError):
        _pay(repo)


# --- the shapes of the debt file, as `_debt` sees them --------------------------------

_ONE = "## 0000-old\n\n- **0000·R1 — a — b**\n  - **Status:** open\n"


def test_debt_shapes_that_read(repo: Repo) -> None:  # noqa: F811
    path = _debt_path(repo)
    # Missing, empty and a bad byte: the card is `not found`; the file is untouched, and
    # a missing file stays missing.
    assert _pay(repo)[2] == ["debt: 0000·R1 not found"]
    assert not path.exists()
    path.write_bytes(b"")
    assert _pay(repo)[2] == ["debt: 0000·R1 not found"]
    assert path.read_bytes() == b""
    path.write_bytes(b"\xff\xfe")
    assert _pay(repo)[2] == ["debt: 0000·R1 not found"]
    assert path.read_bytes() == b"\xff\xfe"
    # A title that holds ` — ` twice is one card: it clears, the section's heading goes
    # with it.
    path.write_text("# Debt\n\n" + _ONE)
    assert _pay(repo)[2] == ["debt: 0000·R1 cleared"]
    assert path.read_text() == "# Debt\n\n"
    # CRLF: the card is found and cleared; the lines it leaves keep their CRLF.
    path.write_bytes(("# Debt\r\n\r\n" + _ONE.replace("\n", "\r\n")).encode())
    assert _pay(repo)[2] == ["debt: 0000·R1 cleared"]
    assert path.read_bytes() == b"# Debt\r\n\r\n"
    # Over 262,144 bytes: read whole, no cap; a loose line after the card stays under a
    # section whose card is gone (the heading stays too).
    path.write_text("# Debt\n\n" + _ONE + "x" * 262_200 + "\n")
    assert _pay(repo)[2] == ["debt: 0000·R1 cleared"]
    assert path.read_text() == "# Debt\n\n## 0000-old\n\n" + "x" * 262_200 + "\n"


def test_debt_shapes_that_do_not(repo: Repo) -> None:  # noqa: F811
    path = _debt_path(repo)
    (repo.root / ".minions" / "target.md").write_text(_ONE)
    path.symlink_to(repo.root / ".minions" / "target.md")
    # A link, a dangling link and a folder halt with the read's reason; nothing is
    # written.
    said = "release: halt — .minions/debt.md cannot be read: "
    assert _pay(repo)[:2] == (1, said + "it is a link")
    path.unlink()
    path.symlink_to(repo.root / ".minions" / "nowhere")
    assert _pay(repo)[:2] == (1, said + "it is a link")
    path.unlink()
    path.mkdir()
    assert _pay(repo)[:2] == (1, said + "it is not a file")
    assert not (repo.root / ".minions" / "debt.lock").exists()
    assert (repo.root / ".minions" / "target.md").read_text() == _ONE


def test_debt_a_pipe_halts_in_a_child(repo: Repo) -> None:  # noqa: F811
    os.mkfifo(_debt_path(repo))
    code = (
        "import importlib.util, sys\nfrom pathlib import Path\n"
        "spec = importlib.util.spec_from_file_location('r', sys.argv[1])\n"
        "ns = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(ns)\n"
        "try:\n    ns._debt(Path(sys.argv[2]), {'debt': '[0000·R1]'})\n"
        "except ns.Stop as stop:\n    print(stop.code, stop)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(repo.ns.__file__), str(repo.root)],
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert done.stdout == (
        "1 release: halt — .minions/debt.md cannot be read: it is not a file\n"
    )


def test_debt_the_old_backlog_file_halts_first(repo: Repo) -> None:  # noqa: F811
    (repo.root / ".minions" / "backlog.md").write_text(_ONE)
    _debt_path(repo).write_text(_ONE)
    code, line, out = _pay(repo)
    # Even with a debt file beside it: the old name halts, before any read.
    # turns: G26 — the old name halts first.
    assert (code, line, out) == (
        1,
        "release: halt — .minions/backlog.md is the old debt file: /mf-ship moves it",
        [],
    )
    assert _debt_path(repo).read_text() == _ONE
