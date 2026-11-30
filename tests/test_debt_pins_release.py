"""Cases for region C: the release's `_derived`, `_workers` and the debt of `finish`.

Each test records what a caller sees. The shapes of a bad old file judge nothing.
A test marked `# turns: <decision>` pins what the move to the card folder changed.
"""

import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest
from test_release import CHANGE, FOLDER, Repo, repo  # noqa: F401  (the fixture)

_CARDS = (
    "# Debt\n\n## 0000-old\n\n- **0000·R1 — paid**\n  - **Status:** open\n\n"
    "## 0000-other\n\n- **0000·R2 — kept**\n  - **Status:** open\n"
)
_START = "pins-start"


@pytest.fixture(autouse=True)
def _no_hang() -> Iterator[None]:
    """Fail a test that runs past 20 s, as a read of a pipe would."""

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


def _start(repo: Repo, ids: str | None, key: str) -> None:  # noqa: F811
    """Start the release again at the commit before the proposal, then run `pre`."""
    if _START in repo.git("tag", "--list").split():
        repo.git("reset", "-q", "--hard", _START)
        if "v0.2.0" in repo.git("tag", "--list").split():
            repo.git("tag", "-d", "v0.2.0")
        for name in ("release.pre", "debt.record"):
            (repo.run_folder / name).unlink(missing_ok=True)
    else:
        repo.git("tag", _START)
    line = "" if ids is None else f"{key}: {ids}\n"
    repo.put(f"{FOLDER}/proposal.md", f"---\nbump: minor\n{line}---\n\n# todo\n")
    repo.git("add", "-A")
    repo.git("commit", "-q", "--allow-empty", "-m", "work")
    repo.judge("conformance")
    repo.judge("adversarial")
    repo.ready()


def _pay(
    repo: Repo,  # noqa: F811
    ids: str | None = "[0000·R1]",
    key: str = "debt",
) -> tuple[int, str, list[str]]:
    """Run `finish` for a proposal's `debt:`; a second call starts the release again.

    Return the exit code, the line of a halt ("" for none) and the debt lines.
    """
    _start(repo, ids, key)
    code, lines = repo.finish()
    out = [
        line.removeprefix("release: ok — ")
        for line in lines
        if line.startswith("release: ok — debt: ")
    ]
    return code, lines[-1] if code else "", out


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


# --- the debt of `finish` -----------------------------------------------------------


@pytest.mark.slow
def test_debt_no_key_is_none(repo: Repo) -> None:  # noqa: F811
    # No `debt:` and no `backlog:` key, an empty value and `[]` all read as none
    # [269 271-273].
    for ids, key in ((None, "debt"), ("", "debt"), ("[]", "debt"), ("[]", "backlog")):
        assert _pay(repo, ids, key) == (0, "", ["debt: none"])
    assert not _debt_path(repo).exists()


@pytest.mark.slow
def test_debt_a_missing_file_is_not_written_for_an_unknown_card(repo: Repo) -> None:  # noqa: F811
    # Nothing paid → nothing written: a missing debt file stays missing [305].
    code, _line, out = _pay(repo, "[0000·R9]")
    assert (code, out) == (0, ["debt: 0000·R9 not found"])
    assert not _debt_path(repo).exists()


@pytest.mark.slow
def test_debt_a_bad_byte_stays_when_nothing_is_paid(repo: Repo) -> None:  # noqa: F811
    bad = b"# Debt\n\xff\xfe\n"
    _debt_path(repo).write_bytes(bad)
    said = "release: halt — debt: .minions/debt.md: it is not UTF-8"
    # turns: G24 — a bad byte makes the file unreadable, paid or not.
    assert _pay(repo, "[0000·R9]")[:2] == (1, said)
    assert _debt_path(repo).read_bytes() == bad  # [305]
    assert _pay(repo)[:2] == (1, said)
    assert _debt_path(repo).read_bytes() == bad


@pytest.mark.slow
def test_debt_only_a_failed_write_is_cannot_run(
    repo: Repo,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    debtfile = repo.ns.mflib.debtfile
    _debt_path(repo).write_text(_CARDS)

    def refuse(*_: object, **__: object) -> None:
        raise debtfile.Unwritten(".factory/debt/0000-R2.md: Permission denied")

    monkeypatch.setattr(debtfile, "write_card", refuse)
    # turns: G25 — a card write that fails is a halt naming the card file.
    assert _pay(repo)[:2] == (
        2,
        "release: cannot run — debt: .factory/debt/0000-R2.md: Permission denied",
    )


# --- the shapes of the old file, as `finish` sees them --------------------------------

_ONE = "## 0000-old\n\n- **0000·R1 — a — b**\n  - **Status:** open\n"


@pytest.mark.slow
def test_debt_shapes_that_read(repo: Repo) -> None:  # noqa: F811
    path = _debt_path(repo)
    # Missing and empty: the card is `not found`; the file is untouched, and a missing
    # file stays missing.
    assert _pay(repo)[2] == ["debt: 0000·R1 not found"]
    assert not path.exists()
    path.write_bytes(b"")
    assert _pay(repo)[2] == ["debt: 0000·R1 not found"]
    assert path.read_bytes() == b""
    # A bad byte is no card: the file is unreadable, and a halt names it.
    # turns: G24 — strict UTF-8.
    path.write_bytes(b"\xff\xfe")
    assert _pay(repo)[:2] == (
        1,
        "release: halt — debt: .minions/debt.md: it is not UTF-8",
    )
    assert path.read_bytes() == b"\xff\xfe"
    # A title that holds ` — ` twice is one card: it is cleared, and the old file is
    # not rewritten.
    # turns: G5 — the release writes no old file.
    path.write_text("# Debt\n\n" + _ONE)
    assert _pay(repo)[2] == ["debt: 0000·R1 cleared"]
    assert path.read_text() == "# Debt\n\n" + _ONE
    # CRLF: the card is found and cleared; the file keeps its CRLF.
    crlf = ("# Debt\r\n\r\n" + _ONE.replace("\n", "\r\n")).encode()
    path.write_bytes(crlf)
    assert _pay(repo)[2] == ["debt: 0000·R1 cleared"]
    assert path.read_bytes() == crlf
    # Over 262,144 bytes: the file is unreadable, as a card over its bound is.
    # turns: G24 — a size cap.
    big = "# Debt\n\n" + _ONE + "x" * 262_200 + "\n"
    path.write_text(big)
    said = "release: halt — debt: .minions/debt.md: it is over 262144 bytes"
    assert _pay(repo)[:2] == (1, said)
    assert path.read_text() == big


@pytest.mark.slow
def test_debt_shapes_that_do_not(repo: Repo) -> None:  # noqa: F811
    path = _debt_path(repo)
    (repo.root / ".minions" / "target.md").write_text(_ONE)
    path.symlink_to(repo.root / ".minions" / "target.md")
    # A link, a dangling link and a folder halt with the read's reason; nothing is
    # written.
    said = "release: halt — debt: .minions/debt.md: "
    assert _pay(repo)[:2] == (1, said + "it is a link")
    path.unlink()
    path.symlink_to(repo.root / ".minions" / "nowhere")
    assert _pay(repo)[:2] == (1, said + "it is a link")
    path.unlink()
    path.mkdir()
    assert _pay(repo)[:2] == (1, said + "it is not a file")
    assert (repo.root / ".minions" / "target.md").read_text() == _ONE


@pytest.mark.slow
def test_debt_a_pipe_halts_in_a_child(repo: Repo) -> None:  # noqa: F811
    _start(repo, "[0000·R1]", "debt")
    os.mkfifo(_debt_path(repo))
    code = (
        "import importlib.util, sys\nfrom pathlib import Path\n"
        "spec = importlib.util.spec_from_file_location('r', sys.argv[1])\n"
        "ns = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(ns)\n"
        "try:\n    ns.finish(Path(sys.argv[2]), sys.argv[3], False, 'free')\n"
        "except ns.Stop as stop:\n    print(stop.code, stop)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(repo.ns.__file__), str(repo.root), CHANGE],
        capture_output=True,
        text=True,
        timeout=30,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
    )
    assert done.stdout.splitlines()[-1] == (
        "1 release: halt — debt: .minions/debt.md: it is not a file"
    )


@pytest.mark.slow
def test_debt_the_old_backlog_file_halts_first(repo: Repo) -> None:  # noqa: F811
    (repo.root / ".minions" / "backlog.md").write_text(_ONE)
    _debt_path(repo).write_text(_ONE)
    code, line, out = _pay(repo)
    # Even with a debt file beside it: both names standing halt, before any card moves.
    # turns: G26 — the halt names both files.
    assert (code, line, out) == (
        1,
        "release: halt — debt: .minions/debt.md and .minions/backlog.md both stand",
        [],
    )
    assert _debt_path(repo).read_text() == _ONE
