"""Cases for region D: `_answered`, `_unjudged` and `migrate_debt`, at 3ddacfdd.

Each test records what a caller sees today. The shapes of a bad file judge nothing.
A test marked `# turns: <decision>` pins the one-file form (`backlog.md`, locks).
"""

import errno
import os
import subprocess
import sys
from pathlib import Path

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from test_conduct import _pin_judged, _primary

CHANGE = "0001-a"
ROLES = ("conformance", "adversarial")


def _halt(halted: str) -> str:
    return f"halt — amend needed — R1 · head {halted}"


def _log(folder: Path, start: bool = True) -> None:
    lines = "10:00:01 · round 1 · halt — amend needed — R1\n"
    if start:
        lines += "10:00:00 · round 1 · start — base a · head b\n"
    (folder / "status_log.md").write_text(f"# t\n\n## Run 1 — d\n{lines}")


def _judge(folder: Path, head: str | None, role: str | None = None) -> None:
    key = "" if head is None else f"head: {head}\n"
    for each in (role,) if role else ROLES:
        (folder / f"{each}.md").write_text(f"---\n{key}verdict: clean\n---\n")


def _answered(root: Path, halt: str) -> bool | None:
    return _conduct()["_answered"](root / ".minions", root, CHANGE, halt)


# --- _answered ----------------------------------------------------------------------


def test_answered_a_halt_before_round_one_needs_only_the_ancestry(
    tmp_path: Path,
) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    # No `start` in the log (and no log): `HEAD` past the halted head answers it,
    # with no findings read [54 58].
    assert _answered(root, _halt(halted)) is True
    _log(folder, start=False)
    assert _answered(root, _halt(halted)) is True
    # A halted commit that is no ancestor of `HEAD` does not [58].
    _git(root, "switch", "-q", "-c", "side", "HEAD~1")
    _commit(root, {"y.txt": "y\n"}, "y")
    side = _git(root, "rev-parse", "HEAD")
    _git(root, "switch", "-q", "main")
    assert _answered(root, _halt(side)) is False


def test_answered_false_answers_are_false_not_none(tmp_path: Path) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    # No head on the halt line, an unknown head, and `HEAD` itself: `False` each
    # [29 51 114].
    assert _answered(root, "halt — amend needed — R1") is False
    assert _answered(root, _halt("deadbeef0")) is False
    assert _answered(root, _halt(halted)) is False
    # A run that started, no amend, no findings file: `False`, not `None`.
    _commit(root, {"x.txt": "x\n"}, "x")
    _log(folder)
    assert _answered(root, _halt(halted)) is False
    (folder / "conformance.md").write_text("---\nverdict: clean\n---\n")
    assert _answered(root, _halt(halted)) is False


def test_answered_one_amend_among_other_commits_answers(tmp_path: Path) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    _log(folder)
    _commit(
        root,
        {f"openspec/changes/{CHANGE}/tasks.md": "t\n"},
        f"docs({CHANGE}): amend the change directory",
    )
    _commit(root, {"x.txt": "x\n"}, "x")
    # `any` of the commits past the halted head is an amend [66].
    assert _answered(root, _halt(halted)) is True


def test_answered_the_judged_head_must_be_the_halted_one(tmp_path: Path) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    later = _git(root, "rev-parse", "HEAD")
    _log(folder)
    # Both files judge another real commit than the halted one [108].
    _judge(folder, later)
    assert _answered(root, _halt(halted)) is False
    _judge(folder, halted)
    assert _answered(root, _halt(halted)) is True


def test_answered_a_file_with_no_head_reads_no_ref_named_none(tmp_path: Path) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    _log(folder)
    # A branch called `None` at the halted head: a findings file with no `head:` is
    # not read as that ref [85].
    _git(root, "branch", "None", halted)
    _judge(folder, None)
    assert _answered(root, _halt(halted)) is False


# --- _unjudged ----------------------------------------------------------------------


def _unjudged(root: Path) -> str | None:
    return _conduct()["_unjudged"](root / ".minions", root, CHANGE, skips=frozenset())


def test_unjudged_a_clean_file_with_no_head_says_no_head(tmp_path: Path) -> None:
    root, folder, head = _pin_judged(tmp_path)
    _judge(folder, head, "conformance")
    _judge(folder, None, "adversarial")
    assert _unjudged(root) == "adversarial: judged no head, not HEAD"  # [238]
    (folder / "adversarial.md").write_text("---\nhead:\nverdict: clean\n---\n")
    assert _unjudged(root) == "adversarial: judged no head, not HEAD"
    # A ref called `None` at `HEAD` does not make a missing head clean.
    _git(root, "branch", "None")
    (folder / "adversarial.md").write_text("---\nverdict: clean\n---\n")
    assert _unjudged(root) == "adversarial: judged no head, not HEAD"


def test_unjudged_a_read_that_fails_names_the_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _folder, _head = _pin_judged(tmp_path)
    mflib = _conduct()["mflib"]

    def refuse(path: Path) -> str:
        raise OSError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(mflib.findings, "read", refuse)
    assert _unjudged(root) == "conformance.md cannot be read: Permission denied"

    def broken(path: Path) -> str:
        raise RuntimeError("boom")

    # Only an `OSError` is a reason; any other error escapes [156].
    monkeypatch.setattr(mflib.findings, "read", broken)
    with pytest.raises(RuntimeError, match="boom"):
        _unjudged(root)


def test_unjudged_findings_shapes(tmp_path: Path) -> None:
    root, folder, head = _pin_judged(tmp_path)
    clean = f"---\nhead: {head}\nverdict: clean\n---\n"
    _judge(folder, head, "adversarial")
    conformance = folder / "conformance.md"
    # Missing, an empty file, and a bad byte in the body.
    assert _unjudged(root) == "no conformance findings file"
    conformance.write_bytes(b"")
    assert _unjudged(root) == "conformance: verdict None"
    conformance.write_bytes(clean.encode() + b"\xff\n")
    assert _unjudged(root) is None
    # CRLF line ends, and a file over 262,144 bytes.
    # (CRLF hides the frontmatter: the file reads as no verdict)
    conformance.write_bytes(clean.replace("\n", "\r\n").encode())
    assert _unjudged(root) == "conformance: verdict None"
    # (no size cap)
    conformance.write_text(clean + "x" * 262_200)
    assert _unjudged(root) is None
    # A link to a file, a dangling link, a folder.
    target = tmp_path / "t.md"
    target.write_text(clean)
    conformance.unlink()
    conformance.symlink_to(target)
    assert (
        _unjudged(root)
        == "conformance.md cannot be read: Too many levels of symbolic links"
    )
    conformance.unlink()
    conformance.symlink_to(tmp_path / "nowhere")
    assert (
        _unjudged(root)
        == "conformance.md cannot be read: Too many levels of symbolic links"
    )
    conformance.unlink()
    conformance.mkdir()
    assert _unjudged(root) == "conformance.md cannot be read: it is not a file"


# --- migrate_debt -------------------------------------------------------------------


def _move(tmp_path: Path) -> tuple[object, Path, Path]:
    root = _primary(tmp_path)
    minions = root / ".minions"
    minions.mkdir(exist_ok=True)
    return _conduct()["Run"](root, "claude"), root, minions


def test_migrate_a_folder_at_the_old_name_is_no_regular_file(tmp_path: Path) -> None:
    run, _root, minions = _move(tmp_path)
    (minions / "backlog.md").mkdir()
    (minions / "debt.md").write_text("# Debt\n")
    # `is_file`, not `exists`: a folder beside a debt file is not "both stand" [274].
    assert run.migrate_debt() == (  # ty: ignore[unresolved-attribute]
        ".minions/backlog.md is no regular file: a person settles what it is"
    )
    # A file there is both stand.
    (minions / "backlog.md").rmdir()
    (minions / "backlog.md").write_text("# Backlog\n")
    assert run.migrate_debt() == (  # ty: ignore[unresolved-attribute]
        ".minions/backlog.md and .minions/debt.md both stand: a person settles which"
        " to keep"
    )


def test_migrate_the_link_failing_otherwise_escapes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    run, _root, minions = _move(tmp_path)
    (minions / "backlog.md").write_text("# Backlog\n")

    def refuse(source: object, to: object) -> None:
        raise OSError(errno.EXDEV, "Invalid cross-device link")

    monkeypatch.setattr(os, "link", refuse)
    # Only `FileExistsError` is "both stand"; another OSError escapes, the lock is
    # freed [360].
    with pytest.raises(OSError, match="Invalid cross-device link"):
        run.migrate_debt()  # ty: ignore[unresolved-attribute]
    assert (minions / "backlog.md").is_file()
    assert not (minions / "debt.md").exists()
    assert not (minions / "debt.lock").exists()


_CHILD = (
    "import sys\nfrom pathlib import Path\nimport conduct_load\n"
    "run = conduct_load.conduct()['Run'](Path(sys.argv[1]), 'claude')\n"
    "print(run.migrate_debt())\n"
)


def _in_child(root: Path) -> str:
    """Run `migrate_debt` in a child process, so a pipe at a name cannot block."""
    done = subprocess.run(
        [sys.executable, "-c", _CHILD, str(root)],
        capture_output=True,
        text=True,
        timeout=60,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(Path(__file__).parent), *sys.path]),
        },
    )
    assert done.returncode == 0, done.stderr
    return done.stdout.strip()


@pytest.mark.slow
def test_migrate_a_pipe_at_a_name_is_no_file(tmp_path: Path) -> None:
    root = _primary(tmp_path)
    minions = root / ".minions"
    minions.mkdir(exist_ok=True)
    # A FIFO at the old name: no regular file, with a debt file beside it too [274].
    os.mkfifo(minions / "backlog.md")
    (minions / "debt.md").write_text("# Debt\n")
    assert _in_child(root) == (
        ".minions/backlog.md is no regular file: a person settles what it is"
    )
    (minions / "backlog.md").unlink()
    (minions / "debt.md").unlink()
    # A FIFO at the old lock: "a file, not a lock" [321].
    (minions / "backlog.md").write_text("# Backlog\n")
    os.mkfifo(minions / "backlog.lock")
    assert (
        _in_child(root)
        == ".minions/backlog.lock is a file, not a lock: a person removes it"
    )
    (minions / "backlog.lock").unlink()
    # A FIFO at the debt lock: the same, not "held" [336].
    os.mkfifo(minions / "debt.lock")
    assert (
        _in_child(root)
        == ".minions/debt.lock is a file, not a lock: a person removes it"
    )
    assert (minions / "backlog.md").is_file()


def test_migrate_shapes_of_the_old_file(tmp_path: Path) -> None:
    """What the move does to each shape of `backlog.md`: it links, never reads."""
    run, _root, minions = _move(tmp_path)
    old, new = minions / "backlog.md", minions / "debt.md"
    assert run.migrate_debt() is None  # ty: ignore[unresolved-attribute]
    assert not old.exists() and not new.exists()
    crlf = "# Backlog\r\n\r\n## 0001-a\r\n- **0001·R1 — a — b**\r\n".encode()
    for body in (b"", b"\xff\xfe", b"a" * 262_145, crlf):
        old.write_bytes(body)
        assert run.migrate_debt() is None  # ty: ignore[unresolved-attribute]
        assert new.read_bytes() == body and not old.exists()
        new.unlink()
    old.symlink_to(minions / "nowhere")
    assert run.migrate_debt() == (  # ty: ignore[unresolved-attribute]
        ".minions/backlog.md is a link: a person settles what it names"
    )
    assert old.is_symlink() and not new.exists()


@pytest.mark.slow
def test_unjudged_a_pipe_at_the_findings_name(tmp_path: Path) -> None:
    root, folder, _head = _pin_judged(tmp_path)
    os.mkfifo(folder / "conformance.md")
    code = (
        "import sys\nfrom pathlib import Path\nimport conduct_load\n"
        "root = Path(sys.argv[1])\nc = conduct_load.conduct()\n"
        "print(c['_unjudged'](root / '.minions', root, '0001-a', skips=frozenset()))\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(root)],
        capture_output=True,
        text=True,
        timeout=60,
        env={
            **os.environ,
            "PYTHONPATH": os.pathsep.join([str(Path(__file__).parent), *sys.path]),
        },
    )
    assert done.stdout.strip() == "conformance.md cannot be read: it is not a file"


def test_unjudged_the_judged_head_is_resolved_not_compared_as_text(
    tmp_path: Path,
) -> None:
    root, folder, head = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    now = _git(root, "rev-parse", "HEAD")
    _judge(folder, head, "conformance")
    # The judged head is a commit that is not `HEAD`, or no commit at all [222 223 226].
    _judge(folder, head, "adversarial")
    assert _unjudged(root) == f"conformance: judged {head}, not HEAD"
    _judge(folder, "abc1234", "conformance")
    assert _unjudged(root) == "conformance: judged abc1234, not HEAD"
    # A short sha, a branch name and `HEAD` itself all resolve to `HEAD`.
    for name in (now[:7], "main", "HEAD"):
        _judge(folder, name)
        assert _unjudged(root) is None, name
    # No `skips` given: the run's file is read, none here [131].
    runs = root / ".minions"
    assert _conduct()["_unjudged"](runs, root, CHANGE) is None
    assert _conduct()["_unjudged"](runs, root, CHANGE, "HEAD~1") == (
        "conformance: judged HEAD, not HEAD~1"
    )


def test_answered_the_judged_head_is_resolved(tmp_path: Path) -> None:
    root, folder, halted = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    _log(folder)
    # A short sha, and a tag, name the halted commit [86].
    _git(root, "tag", "halted", halted)
    _judge(folder, halted[:7])
    assert _answered(root, _halt(halted)) is True
    _judge(folder, "halted")
    assert _answered(root, _halt(halted)) is True


def test_migrate_a_folder_at_the_debt_name_still_stands_both(tmp_path: Path) -> None:
    run, _root, minions = _move(tmp_path)
    (minions / "backlog.md").write_text("# Backlog\n")
    (minions / "debt.md").mkdir()
    (minions / "backlog.lock").mkdir()
    both = (
        ".minions/backlog.md and .minions/debt.md both stand: a person settles which"
        " to keep"
    )
    # `exists`, not `is_file`, for the debt name; both stand wins over a held lock
    # [278].
    assert run.migrate_debt() == both  # ty: ignore[unresolved-attribute]
    # Without the old lock: the link finds the name taken, the same answer.
    (minions / "backlog.lock").rmdir()
    assert run.migrate_debt() == both  # ty: ignore[unresolved-attribute]


def test_migrate_a_live_debt_lock_is_held_not_a_file(tmp_path: Path) -> None:
    run, _root, minions = _move(tmp_path)
    (minions / "backlog.md").write_text("# Backlog\n")
    (minions / "debt.lock").mkdir()
    # A fresh lock folder is "held", not "a file, not a lock" [337].
    # turns: G5 — the lock goes.
    assert run.migrate_debt() == (  # ty: ignore[unresolved-attribute]
        ".minions/debt.lock is held: a person or a hand-run writer holds it"
    )
    assert (minions / "backlog.md").is_file() and not (minions / "debt.md").exists()
