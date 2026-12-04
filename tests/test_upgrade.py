"""The upgrade step: it moves the run state from `.minions` to `.factory/local`.

Real git in scratch repositories with a bare origin, as `tests/test_conduct.py` builds
them. Why: 0169-factory-local design D5 to D9.
"""

import contextlib
import errno
import os
import shutil
import subprocess
import sys
import tomllib
import types
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import conduct_load
import mflib.claim
import pytest
from conftest import skip_unless_refused
from fake_worker import _commit, _git
from mflib import debtfile, findings, kept, layout, marks

_WORKTREES = (
    "- **Worktrees:** `../` — a version's worktree is `<this path>/<branch>`.\n"
)
_OTHER = "0123456789abcdef0123456789abcdef01234567"
_IGNORE = ".factory/.gitignore"
_HELD = "held\n"


_FAKE_PS = """
import os
import sys
from pathlib import Path

_, field, _, pid = sys.argv[1:]
try:
    os.kill(int(pid), 0)
except PermissionError:
    pass
except (OSError, OverflowError, ValueError):
    sys.exit(1)
known = Path(os.environ["FAKE_PS_REGISTRY"], f"{pid}.{field.rstrip('=')}")
if known.is_file():
    print(known.read_text())
else:
    print({"lstart=": "Mon Nov  3 10:00:00 2026", "comm=": "python3"}[field])
"""


@pytest.fixture(autouse=True)
def ps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `ps` first on `PATH`; return the registry it reads.

    A worker's sandbox refuses the real one. Why: 0058-sandboxed-gate design D1.
    """
    folder = tmp_path / "ps-bin"
    folder.mkdir()
    fake = folder / "ps"
    fake.write_text(f"#!{sys.executable} -S{_FAKE_PS}")
    fake.chmod(0o755)
    registry = tmp_path / "ps-registry"
    registry.mkdir()
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_PS_REGISTRY", str(registry))
    return registry


@pytest.fixture
def conduct(monkeypatch: pytest.MonkeyPatch) -> dict[str, Any]:
    """Return a fresh conductor whose run may read a local origin."""
    monkeypatch.setenv("MF_SHIP_AGENT", "fake")
    return conduct_load.conduct()


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Return a primary on `main` whose `.minions` holds a run log, with no origin."""
    primary = tmp_path / "main"
    primary.mkdir()
    _git(primary, "init", "-q", "-b", "main")
    _git(primary, "config", "user.name", "mf")
    _git(primary, "config", "user.email", "mf@example.invalid")
    _git(primary, "config", "commit.gpgsign", "false")
    (primary / ".git" / "info" / "exclude").write_text(".minions/\n")
    files = {
        "AGENTS.md": _WORKTREES,
        "Makefile": "gate:\n",
    }
    _commit(primary, files, "base")
    (primary / ".minions" / "runs").mkdir(parents=True)
    (primary / ".minions" / "runs" / "old.md").write_text(_HELD)
    return primary.resolve()


def _origin(root: Path) -> Path:
    """Give `root` a bare `origin` holding its `main`; return it."""
    origin = root.parent / "origin.git"
    _git(root.parent, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    return origin


def _head(root: Path, rev: str = "HEAD") -> str:
    return _git(root, "rev-parse", rev)


def _moved(root: Path) -> bool:
    """Return whether the run state stands in `.factory/local`, `.minions` gone."""
    held = root / ".factory" / "local" / "runs" / "old.md"
    return held.is_file() and not os.path.lexists(root / ".minions")


def _version(root: Path, change: str) -> None:
    """Cut `change` on its own branch, in a linked worktree beside the primary."""
    tree = root.parent / change
    _git(root, "worktree", "add", "-q", "-b", change, str(tree))
    _commit(tree, {f"openspec/changes/{change}/proposal.md": "---\n---\n"}, change)


def _released(conduct: dict[str, Any], root: Path, tag: str) -> str:
    """Merge a run's recorded release `tag` into `main`; return the tag's object."""
    branch = f"release-{tag}"
    _git(root, "switch", "-q", "-c", branch)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"build {tag}")
    conduct["_record_release"](root, branch, _head(root))
    _git(root, "commit", "-q", "--allow-empty", "-m", f"chore(release): {tag}")
    _git(root, "tag", "-a", "-m", tag, tag)
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", f"Merge branch '{branch}'", branch)
    return _head(root, f"refs/tags/{tag}")


def _halt(default: str, sha: str) -> str:
    return (
        f"conduct: halt — {default} holds {sha[:7]}, no run's release: a person reads"
        f" it, then git push origin {default}"
    )


def _stepped(conduct: dict[str, Any], root: Path) -> str:
    """Return the step's commit, made, recorded and fast-forwarded onto `main`."""
    sha = conduct["_upgrade_commit"](root)
    _git(root, "merge", "-q", "--ff-only", sha)
    return sha


# --- the push passes the recorded commit (3.3)


def test_upgrade_foreign_a_recorded_commit_passes(
    conduct: dict[str, Any], root: Path
) -> None:
    base = _head(root)

    sha = _stepped(conduct, root)

    assert conduct["_foreign_commit"](root, base, "main") == [sha]


@pytest.mark.parametrize("field", ["commit", "parent", "paths"])
def test_upgrade_foreign_a_record_that_differs_in_one_field_halts(
    conduct: dict[str, Any], root: Path, field: str
) -> None:
    base = _head(root)
    sha = _stepped(conduct, root)
    record = kept.moved(root)
    assert record is not None
    wrong = {
        "commit": (_OTHER, record.parent, list(record.paths)),
        "parent": (sha, _OTHER, list(record.paths)),
        "paths": (sha, record.parent, [*record.paths, ".betterleaks.toml"]),
    }
    kept.keep_moved(root, *wrong[field])

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_foreign_commit"](root, base, "main")

    assert str(stopped.value) == _halt("main", sha)


def test_upgrade_foreign_a_persons_commit_with_no_record_halts(
    conduct: dict[str, Any], root: Path
) -> None:
    base = _head(root)
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_foreign_commit"](root, base, "main")

    assert str(stopped.value) == _halt("main", _head(root))
    assert kept.moved(root) is None


@pytest.mark.slow
def test_upgrade_foreign_a_one_parent_commit_is_passed_over_by_the_release_reads(
    conduct: dict[str, Any], root: Path
) -> None:
    _origin(root)
    base = _head(root)
    tag = _released(conduct, root, "v0.1.0")
    sha = _stepped(conduct, root)

    assert conduct["_local_releases"](root, base, "main") == ["main", "v0.1.0"]
    assert conduct["_unpushed"](root, first_read=True) == [
        ("refs/heads/main", sha),
        ("refs/tags/v0.1.0", tag),
    ]


@pytest.mark.slow
def test_upgrade_foreign_the_first_read_clears_the_record_once_origin_holds_it(
    conduct: dict[str, Any], root: Path
) -> None:
    _origin(root)
    sha = _stepped(conduct, root)

    conduct["_unpushed"](root, first_read=True)
    assert kept.moved(root) is not None

    _git(root, "push", "-q", "origin", "main")
    conduct["_unpushed"](root)
    assert kept.moved(root) is not None

    assert conduct["_unpushed"](root, first_read=True) == []
    assert kept.moved(root) is None
    assert _head(root, "origin/main") == sha


# --- checks 4 to 7, and whether the move is wanted (3.4)


def test_upgrade_skips_none_in_a_clean_primary_on_its_default(
    conduct: dict[str, Any], root: Path
) -> None:
    assert conduct["_upgrade_skip"](root) is None


def test_upgrade_skips_an_open_version_naming_each(
    conduct: dict[str, Any], root: Path
) -> None:
    _version(root, "0170-x")
    _version(root, "0171-y")

    assert conduct["_upgrade_skip"](root) == "a version open: 0170-x 0171-y"


def test_upgrade_skips_a_tracked_path_under_minions(
    conduct: dict[str, Any], root: Path
) -> None:
    _git(root, "add", "-f", ".minions/runs/old.md")
    _git(root, "commit", "-q", "-m", "tracked")

    assert conduct["_upgrade_skip"](root) == ".minions/runs/old.md is tracked"


def test_upgrade_skips_a_tree_that_is_not_clean(
    conduct: dict[str, Any], root: Path
) -> None:
    (root / "stray.txt").write_text("x\n")

    assert conduct["_upgrade_skip"](root) == "the tree is not clean"


def test_upgrade_skips_head_on_another_branch(
    conduct: dict[str, Any], root: Path
) -> None:
    _git(root, "switch", "-q", "-c", "side")

    assert conduct["_upgrade_skip"](root) == "HEAD is on side, not main"


@pytest.mark.parametrize("where", ["behind", "past", "diverged"])
def test_upgrade_skips_head_away_from_the_kept_base(
    conduct: dict[str, Any], root: Path, where: str
) -> None:
    _origin(root)
    base = _head(root)
    _git(root, "commit", "-q", "--allow-empty", "-m", "ahead")
    ahead = _head(root)
    if where == "behind":
        kept.keep_base(root, ahead)
        _git(root, "reset", "-q", "--hard", base)
        tip = ahead
    elif where == "past":
        kept.keep_base(root, base)
        tip = base
    else:
        _git(root, "reset", "-q", "--hard", base)
        _git(root, "commit", "-q", "--allow-empty", "-m", "other")
        kept.keep_base(root, ahead)
        tip = ahead
    said = {
        "behind": f"main is behind origin's {tip[:7]}",
        "past": f"main is past origin's {tip[:7]}",
        "diverged": f"main and origin's {tip[:7]} have diverged",
    }

    assert conduct["_upgrade_skip"](root) == said[where]


def test_upgrade_skips_none_at_the_kept_base_and_no_base_skips(
    conduct: dict[str, Any], root: Path
) -> None:
    _origin(root)

    assert conduct["_upgrade_skip"](root) == "cannot read origin, and no offline base"

    kept.keep_base(root, _head(root))
    assert conduct["_upgrade_skip"](root) is None


@pytest.mark.parametrize(
    ("plant", "wanted"),
    [
        ("nothing", True),
        ("empty", True),
        ("report", True),
        ("more", False),
        ("report-folder", False),
        ("local-file", False),
        ("factory-link", False),
        ("minions-link", False),
        ("no-minions", False),
    ],
)
def test_upgrade_skips_the_move_is_wanted_only_with_nothing_in_its_way(
    conduct: dict[str, Any], root: Path, plant: str, wanted: bool
) -> None:
    local = root / ".factory" / "local"
    if plant in ("empty", "report", "more", "report-folder"):
        local.mkdir(parents=True)
    if plant in ("report", "more"):
        (local / "test-report.xml").write_text("<x/>\n")
    if plant == "more":
        (local / "runs").mkdir()
    if plant == "report-folder":
        (local / "test-report.xml").mkdir()
    if plant == "local-file":
        local.parent.mkdir()
        local.write_text("x\n")
    if plant == "factory-link":
        (root.parent / "elsewhere").mkdir()
        (root / ".factory").symlink_to(root.parent / "elsewhere")
    if plant == "minions-link":
        (root / ".minions").rename(root.parent / "away")
        (root / ".minions").symlink_to(root.parent / "away")
    if plant == "no-minions":
        (root / ".minions" / "runs" / "old.md").unlink()
        (root / ".minions" / "runs").rmdir()
        (root / ".minions").rmdir()

    assert conduct["_move_wanted"](root) is wanted
    parts = (".minions",) if wanted else layout.run_parts(root)
    assert conduct["_state_parts"](root) == parts


def test_upgrade_skips_the_state_parts_hold_minions_while_the_move_is_wanted(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, "pulled")

    assert layout.run_parts(root) == (".factory", "local")
    assert conduct["_state_parts"](root) == (".minions",)
    assert conduct["_state_claim"](root) == root / ".minions" / "runs" / "active"


# --- the commit, built off the branch (3.5)


def test_upgrade_commit_holds_one_path_and_is_recorded(
    conduct: dict[str, Any], root: Path
) -> None:
    parent = _head(root)

    sha = conduct["_upgrade_commit"](root)

    assert _head(root) == parent
    assert not os.path.lexists(root / ".factory")
    assert _git(root, "status", "--porcelain") == ""
    assert _git(root, "rev-list", "--parents", "-n", "1", sha).split() == [sha, parent]
    assert _git(root, "log", "-1", "--format=%s", sha) == layout.MOVE_SUBJECT
    assert _git(root, "diff-tree", "--no-commit-id", "--name-status", "-r", sha) == (
        f"A\t{_IGNORE}"
    )
    assert _git(root, "show", f"{sha}:{_IGNORE}") == "/local/"
    assert kept.moved(root) == kept.Moved(sha, parent, (_IGNORE,))


def test_upgrade_commit_a_head_that_holds_the_ignore_file_makes_none(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, "pulled")
    before = _git(root, "rev-list", "--all", "--count")

    assert conduct["_upgrade_commit"](root) is None

    assert _git(root, "rev-list", "--all", "--count") == before
    assert kept.moved(root) is None


def test_upgrade_commit_a_scan_finding_stops_and_records_nothing(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    scanned: list[tuple[str | None, str]] = []

    def leaked(primary: Path, base: str | None, sha: str) -> None:
        scanned.append((base, sha))
        raise conduct["Stop"](1, "conduct: halt — the push range holds a secret: x")

    monkeypatch.setitem(conduct["run"].__globals__, "_scan", leaked)

    with pytest.raises(conduct["Stop"], match="holds a secret"):
        conduct["_upgrade_commit"](root)

    assert scanned[0][0] == _head(root)
    assert kept.moved(root) is None


# --- the fast-forward and the move (3.6)


def test_upgrade_moves_the_folder_after_the_fast_forward(
    conduct: dict[str, Any], root: Path
) -> None:
    local = root / ".factory" / "local"
    local.mkdir(parents=True)
    (local / "test-report.xml").write_text("<x/>\n")
    sha = conduct["_upgrade_commit"](root)

    assert conduct["_upgrade_move"](root, sha) == []

    assert _head(root) == sha
    assert _moved(root)
    assert not (local / "test-report.xml").exists()
    assert _git(root, "status", "--porcelain") == ""
    assert layout.run_parts(root) == (".factory", "local")


def test_upgrade_moves_nothing_when_the_fast_forward_fails(
    conduct: dict[str, Any], root: Path
) -> None:
    sha = conduct["_upgrade_commit"](root)
    _git(root, "commit", "-q", "--allow-empty", "-m", "moved on")
    tip = _head(root)

    with pytest.raises(conduct["Skipped"], match=r"^the fast-forward failed: "):
        conduct["_upgrade_move"](root, sha)

    assert _head(root) == tip
    assert (root / ".minions" / "runs" / "old.md").is_file()


def _no_rename(conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    def refused(primary: Path) -> None:
        raise OSError(errno.EXDEV, os.strerror(errno.EXDEV))

    monkeypatch.setitem(conduct["run"].__globals__, "_rename_state", refused)


def test_upgrade_moves_a_failed_rename_puts_the_branch_back(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parent = _head(root)
    sha = conduct["_upgrade_commit"](root)
    _no_rename(conduct, monkeypatch)

    with pytest.raises(conduct["Skipped"]) as skipped:
        conduct["_upgrade_move"](root, sha)

    assert str(skipped.value) == (
        f"the rename failed: {os.strerror(errno.EXDEV).lower()}"
    )
    assert _head(root) == parent
    assert not os.path.lexists(root / _IGNORE)
    assert (root / ".minions" / "runs" / "old.md").is_file()
    assert layout.run_parts(root) == (".minions",)


def _no_put_back(conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail the rename, then the `reset --keep` that would put the branch back."""
    _no_rename(conduct, monkeypatch)
    real = conduct["run"].__globals__["_run"]

    def no_reset(
        cwd: Path, *args: str, **kwargs: dict[str, str] | int
    ) -> subprocess.CompletedProcess[str]:
        if "reset" in args:
            return subprocess.CompletedProcess(args, 128, "", "fatal: locked\n")
        return real(cwd, *args, **kwargs)

    monkeypatch.setitem(conduct["run"].__globals__, "_run", no_reset)


def test_upgrade_moves_a_failed_put_back_refuses_with_2(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    parent = _head(root)
    sha = conduct["_upgrade_commit"](root)
    _no_put_back(conduct, monkeypatch)

    with pytest.raises(conduct["PutBack"]) as refused:
        conduct["_upgrade_move"](root, sha)

    assert refused.value.code == 2
    assert str(refused.value) == (
        f"run: cannot run — the upgrade's commit {sha[:7]} stands and .minions did not"
        f" move to .factory/local: fatal: locked; a person resets the branch to"
        f" {parent[:7]}"
    )


def test_upgrade_moves_alone_with_no_commit(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, "pulled")
    tip = _head(root)

    assert conduct["_upgrade_move"](root, None) == []

    assert _head(root) == tip
    assert _moved(root)


def test_upgrade_moves_each_replay_repaired(
    conduct: dict[str, Any], root: Path
) -> None:
    replay = root / ".minions" / "replay" / "0001-a"
    _git(root, "worktree", "add", "-q", "--detach", str(replay))
    sha = conduct["_upgrade_commit"](root)

    assert conduct["_upgrade_move"](root, sha) == []

    moved = root / ".factory" / "local" / "replay" / "0001-a"
    listed = _git(root, "worktree", "list", "--porcelain")
    assert f"worktree {moved}" in listed.splitlines()
    assert _git(moved, "rev-parse", "--show-toplevel") == str(moved)


def test_upgrade_moves_a_failed_repair_is_a_line(
    conduct: dict[str, Any], root: Path
) -> None:
    replay = root / ".minions" / "replay" / "stray"
    replay.mkdir(parents=True)
    sha = conduct["_upgrade_commit"](root)

    lines = conduct["_upgrade_move"](root, sha)

    assert len(lines) == 1
    assert lines[0].startswith("worktree repair failed: ")
    assert _moved(root)


# --- the step, in its order (3.7)


def _step(conduct: dict[str, Any], root: Path) -> tuple[str, list[str]]:
    notes: list[str] = []
    return conduct["_upgrade"](root, notes), notes


def test_upgrade_step_moves_a_clean_primary_with_no_origin(
    conduct: dict[str, Any], root: Path
) -> None:
    part, notes = _step(conduct, root)

    assert part == f" · upgrade moved .minions to .factory/local at {_head(root)[:7]}"
    assert notes == []
    assert _moved(root)


def test_upgrade_step_has_no_part_with_nothing_to_move(
    conduct: dict[str, Any], root: Path
) -> None:
    (root / ".minions" / "runs" / "old.md").unlink()
    (root / ".minions" / "runs").rmdir()
    (root / ".minions").rmdir()

    assert _step(conduct, root) == ("", [])
    assert not os.path.lexists(root / ".factory")


def _plant_key(root: Path) -> None:
    _git(root, "config", "core.pager", "cat")


def test_upgrade_step_checks_the_config_before_origin(
    conduct: dict[str, Any], root: Path
) -> None:
    origin = _origin(root)
    _git(origin, "update-ref", "-d", "refs/heads/main")
    _plant_key(root)

    part, _ = _step(conduct, root)

    assert part == (
        " · upgrade skipped — the repo's git config holds a key that could name a"
        " program: core.pager; move it to the global config or remove it"
    )
    _git(root, "config", "--unset", "core.pager")

    part, _ = _step(conduct, root)

    assert part == (
        " · upgrade skipped — origin's HEAD names no branch: a person pushes the"
        " default branch, or points origin's HEAD at it"
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()


@pytest.mark.slow
def test_upgrade_step_hands_on_the_origin_notes_and_moves_at_the_tip(
    conduct: dict[str, Any], root: Path, tmp_path: Path
) -> None:
    origin = _origin(root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "theirs")
    _git(other, "push", "-q", "origin", "main")
    tip = _head(other)

    part, notes = _step(conduct, root)

    assert notes == [f"fetched main {tip[:7]}", f"fast-forwarded main to {tip[:7]}"]
    assert part == f" · upgrade moved .minions to .factory/local at {_head(root)[:7]}"
    assert _head(root, "HEAD^") == tip
    assert _moved(root)


@pytest.mark.parametrize("how", ["pulled", "died"])
def test_upgrade_step_moves_the_folder_alone_past_checks_1_and_2(
    conduct: dict[str, Any], root: Path, how: str, tmp_path: Path
) -> None:
    origin = _origin(root)
    if how == "pulled":
        other = tmp_path / "other"
        _git(tmp_path, "clone", "-q", str(origin), str(other))
        _commit(other, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
        _git(other, "push", "-q", "origin", "main")
        _git(root, "pull", "-q", "--ff-only", "origin", "main")
    else:
        _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    _plant_key(root)
    _git(origin, "update-ref", "-d", "refs/heads/main")
    tip = _head(root)

    assert _step(conduct, root) == (" · upgrade renamed .minions to .factory/local", [])
    assert _head(root) == tip
    assert _moved(root)
    assert kept.moved(root) is None


@pytest.mark.slow
def test_upgrade_step_a_pull_by_the_origin_read_moves_the_folder_alone(
    conduct: dict[str, Any], root: Path, tmp_path: Path
) -> None:
    origin = _origin(root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    _git(other, "push", "-q", "origin", "main")

    part, notes = _step(conduct, root)

    assert part == " · upgrade renamed .minions to .factory/local"
    assert notes[-1] == f"fast-forwarded main to {_head(other)[:7]}"
    assert _moved(root)


def test_upgrade_step_a_local_folder_holding_more_than_the_report_skips(
    conduct: dict[str, Any], root: Path
) -> None:
    local = root / ".factory" / "local"
    (local / "cuts").mkdir(parents=True)
    (local / "test-report.xml").write_text("<x/>\n")

    part, _ = _step(conduct, root)

    assert part == " · upgrade skipped — .factory/local/cuts stands"
    assert (root / ".minions" / "runs" / "old.md").is_file()
    assert kept.moved(root) is None


def test_upgrade_step_a_skip_by_checks_4_to_7_writes_nothing(
    conduct: dict[str, Any], root: Path
) -> None:
    _version(root, "0170-x")

    part, _ = _step(conduct, root)

    assert part == " · upgrade skipped — a version open: 0170-x"
    assert kept.moved(root) is None
    assert not os.path.lexists(root / ".factory")


# --- the run: its claim, the queue's lock, then the step (3.8)


def _quick(
    conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch, ship: Callable[..., int]
) -> None:
    """Have `run` build a `Run` whose `ship` is `ship(self)`."""
    quick = type("Quick", (conduct["Run"],), {"ship": ship})
    monkeypatch.setitem(conduct["run"].__globals__, "Run", quick)


def test_upgrade_run_takes_the_claim_in_minions_then_the_lock_then_the_step(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = conduct["run"].__globals__
    real_lock, real_step = names["_queue_lock"], names["_upgrade"]
    order: list[str] = []
    seen: dict[str, Any] = {}

    @contextlib.contextmanager
    def lock(primary: Path) -> Iterator[None]:
        order.append("lock")
        with real_lock(primary):
            yield
        order.append("unlock")

    def step(primary: Path, notes: list[str]) -> str:
        held = (root / ".minions" / "runs" / "active" / "pid").is_file()
        order.append(f"step, claim {'held' if held else 'missing'}")
        return real_step(primary, notes)

    def ship(self: Any) -> int:  # noqa: ANN401
        seen.update(claim=self.claim, held=(self.claim / "pid").is_file())
        seen.update(part=self.upgrade, runs=self.runs)
        return 0

    monkeypatch.setitem(names, "_queue_lock", lock)
    monkeypatch.setitem(names, "_upgrade", step)
    _quick(conduct, monkeypatch, ship)

    assert conduct["run"](root, "claude", False) == 0

    moved = root / ".factory" / "local" / "runs"
    assert order == ["lock", "step, claim held", "unlock", "lock", "unlock"]
    assert seen == {
        "claim": moved / "active",
        "held": True,
        "part": f" · upgrade moved .minions to .factory/local at {_head(root)[:7]}",
        "runs": moved,
    }
    assert not os.path.lexists(moved / "active")
    assert (moved / "old.md").read_text() == _HELD


@pytest.mark.slow
def test_upgrade_run_with_nothing_to_move_runs_no_step(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _quick(conduct, monkeypatch, lambda self: 0)
    assert conduct["run"](root, "claude", False) == 0
    assert _moved(root)

    def no_step(primary: Path, notes: list[str]) -> str:
        raise AssertionError("a moved primary ran the step")

    monkeypatch.setitem(conduct["run"].__globals__, "_upgrade", no_step)

    assert conduct["run"](root, "claude", False) == 0
    assert _moved(root)


def test_upgrade_run_detach_makes_its_runs_folder_in_minions_and_runs_no_step(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    (root / ".minions" / "runs" / "old.md").unlink()
    (root / ".minions" / "runs").rmdir()
    names = conduct["run"].__globals__
    logs: list[Path] = []

    def no_step(primary: Path, notes: list[str]) -> str:
        raise AssertionError("a detaching run ran the step")

    def detach(primary: Path, executor: str) -> types.SimpleNamespace:
        logs.append(names["_detached_log"](primary))
        return types.SimpleNamespace(pid=4242)

    monkeypatch.setitem(names, "_upgrade", no_step)
    monkeypatch.setitem(names, "_detach", detach)

    assert conduct["run"](root, "claude", True) == 0

    assert capsys.readouterr().out == "run: started · pid 4242\n"
    assert (root / ".minions" / "runs").is_dir()
    assert logs == [root / ".minions" / "runs" / "detached.log"]
    assert not os.path.lexists(root / ".factory" / "local")


def test_upgrade_run_detach_opens_its_log_in_minions_while_the_move_is_wanted(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    true = shutil.which("true")
    assert true
    fake_sys = types.SimpleNamespace(executable=true)
    monkeypatch.setitem(conduct["_detach"].__globals__, "sys", fake_sys)

    conduct["_detach"](root, "claude").wait()

    assert (root / ".minions" / "runs" / "detached.log").is_file()
    assert not os.path.lexists(root / ".factory" / "local")


def test_upgrade_run_a_put_back_refusal_closes_the_claim_it_left(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _no_put_back(conduct, monkeypatch)

    def ship(self: Any) -> int:  # noqa: ANN401
        raise AssertionError("a refused run shipped")

    _quick(conduct, monkeypatch, ship)

    with pytest.raises(conduct["PutBack"]) as refused:
        conduct["run"](root, "claude", False)

    assert refused.value.code == 2
    assert not os.path.lexists(root / ".minions" / "runs" / "active")
    assert (root / ".minions" / "runs" / "old.md").is_file()
    assert not layout.live_mark(root).exists()


# --- the detached log, read where the child left it (3.9)


def test_upgrade_log_start_run_reads_a_moved_detached_log(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = conduct["_start_run"].__globals__

    class Child:
        pid = 4242

        def poll(self) -> int:
            return 0

    def detach(primary: Path, executor: str) -> Child:
        names["_upgrade"](primary, [])
        with (layout.runs_dir(primary) / "detached.log").open("a") as log:
            log.write("run: done · .minions/runs/20261101-100001.md\n")
        return Child()

    monkeypatch.setitem(names, "_detach", detach)

    assert conduct["_start_run"](root, "claude") == 4242
    assert _moved(root)


# --- the command and its dry run (3.10)


def _command(
    conduct: dict[str, Any],
    cwd: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *args: str,
) -> tuple[int, list[str]]:
    capsys.readouterr()
    monkeypatch.chdir(cwd)
    code = conduct["main"](["upgrade", *args])
    return code, capsys.readouterr().out.splitlines()


def _written(root: Path) -> list[str]:
    """Return every path under the primary and the kept folder, but git's own."""
    paths = [root, layout.kept_dir()]
    return sorted(
        str(path)
        for folder in paths
        for path in folder.rglob("*")
        if ".git" not in path.relative_to(folder).parts[:1]
    )


def test_upgrade_command_runs_the_step_under_the_claim(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    names = conduct["upgrade"].__globals__
    real = names["_upgrade"]
    held: list[bool] = []

    def step(primary: Path, notes: list[str]) -> str:
        held.append((root / ".minions" / "runs" / "active" / "pid").is_file())
        return real(primary, notes)

    monkeypatch.setitem(names, "_upgrade", step)

    code, out = _command(conduct, root, monkeypatch, capsys)

    assert (code, out) == (
        0,
        [f"upgrade: moved .minions to .factory/local at {_head(root)[:7]}"],
    )
    assert held == [True]
    assert _moved(root)
    assert not os.path.lexists(layout.claim_file(root))
    assert _command(conduct, root, monkeypatch, capsys) == (
        0,
        ["upgrade: nothing to move — no folder at .minions"],
    )


def test_upgrade_command_a_skip_exits_1_and_clears_its_claim(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _version(root, "0170-x")

    assert _command(conduct, root, monkeypatch, capsys) == (
        1,
        ["upgrade: skipped — a version open: 0170-x"],
    )
    assert not os.path.lexists(root / ".minions" / "runs" / "active")


def test_upgrade_command_a_live_run_refuses_it(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    active = root / ".minions" / "runs" / "active"
    active.mkdir()
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text("Mon Nov  3 10:00:00 2026")

    assert _command(conduct, root, monkeypatch, capsys) == (
        2,
        ["upgrade: cannot run — a run is live: .minions/runs/active exists"],
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()
    assert not os.path.lexists(root / ".factory")


def test_upgrade_command_refuses_a_cwd_that_is_no_primary(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    inner = root / "inner"
    _git(root, "worktree", "add", "-q", "--detach", str(inner))

    assert _command(conduct, inner, monkeypatch, capsys) == (
        2,
        ["upgrade: cannot run — the cwd is not the primary checkout"],
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()


def test_upgrade_command_the_dry_run_writes_nothing_and_prints_a_move(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    origin = _origin(root)
    replay = root / ".minions" / "replay" / "0001-a"
    _git(root, "worktree", "add", "-q", "--detach", str(replay))
    before = _written(root), _git(root, "for-each-ref")

    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")

    assert (code, out) == (
        0,
        [
            "upgrade: would move .minions to .factory/local",
            "upgrade: .factory/.gitignore new",
            "upgrade: .factory/.gitignore holds /local/",
            "upgrade: repair .factory/local/replay/0001-a",
            f"push: the run's start push carries it to {origin} main",
        ],
    )
    assert (_written(root), _git(root, "for-each-ref")) == before


@pytest.mark.slow
def test_upgrade_command_the_dry_run_says_a_fast_forward_comes_first(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    origin = _origin(root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "theirs")
    _git(other, "push", "-q", "origin", "main")
    tip = _head(other)[:7]
    rest = [
        "upgrade: .factory/.gitignore new",
        "upgrade: .factory/.gitignore holds /local/",
        f"push: the run's start push carries it to {origin} main",
    ]

    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")
    assert (code, out[1:]) == (
        0,
        [f"upgrade: a fetch and a fast-forward to {tip} come first", *rest],
    )

    _git(root, "fetch", "-q", "origin")
    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")
    assert (code, out[1:]) == (
        0,
        [f"upgrade: a fast-forward to origin's {tip} comes first", *rest],
    )


def test_upgrade_command_the_dry_run_exits_by_its_verdict(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        0,
        ["upgrade: would move .minions to .factory/local"],
    )
    _git(root, "reset", "-q", "--hard", "HEAD^")
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        0,
        [
            "upgrade: would move .minions to .factory/local",
            "upgrade: .factory/.gitignore new",
            "upgrade: .factory/.gitignore holds /local/",
            "push: no origin — the commit stays here",
        ],
    )

    (root / ".factory" / "local" / "cuts").mkdir(parents=True)
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        ["upgrade: would skip — .factory/local/cuts stands"],
    )
    shutil.rmtree(root / ".factory")

    _version(root, "0170-x")
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        ["upgrade: would skip — a version open: 0170-x"],
    )

    shutil.rmtree(root / ".minions")
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        0,
        ["upgrade: nothing to move — no folder at .minions"],
    )


@pytest.mark.slow
def test_upgrade_command_the_dry_run_of_a_pulled_step_moves_the_folder_alone(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    origin = _origin(root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    _git(other, "push", "-q", "origin", "main")
    _git(root, "fetch", "-q", "origin")

    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        0,
        [
            "upgrade: would move .minions to .factory/local",
            f"upgrade: a fast-forward to origin's {_head(other)[:7]} comes first",
        ],
    )


def test_upgrade_command_the_dry_run_reads_the_kept_base_when_origin_is_down(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    origin = _origin(root)
    _git(origin, "update-ref", "-d", "refs/heads/main")
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        ["upgrade: would skip — origin has no main: a person pushes it first"],
    )
    origin.rename(root.parent / "origin.away")
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        ["upgrade: would skip — cannot read origin, and no offline base"],
    )

    kept.keep_base(root, _head(root))
    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")

    assert (code, out[:2]) == (
        0,
        [
            "upgrade: would move .minions to .factory/local",
            "upgrade: .factory/.gitignore new",
        ],
    )


def _dead() -> int:
    """Return the pid of a process that has ended."""
    child = subprocess.Popen(["true"])
    child.wait()
    return child.pid


@pytest.mark.slow
def test_upgrade_command_prints_the_origin_notes_and_clears_a_stale_claim(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    origin = _origin(root)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "theirs")
    _git(other, "push", "-q", "origin", "main")
    tip = _head(other)[:7]
    active = root / ".minions" / "runs" / "active"
    active.mkdir()
    (active / "pid").write_text(str(_dead()))
    (active / "start").write_text("Thu Jan  1 00:00:00 1970\n")

    code, out = _command(conduct, root, monkeypatch, capsys)

    assert (code, out) == (
        0,
        [
            f"upgrade: fetched main {tip}",
            f"upgrade: fast-forwarded main to {tip}",
            f"upgrade: moved .minions to .factory/local at {_head(root)[:7]}",
        ],
    )
    assert _moved(root)
    assert not os.path.lexists(layout.claim_file(root))


def test_upgrade_command_refuses_with_no_ps_or_a_claim_it_cannot_take(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    tmp_path: Path,
) -> None:
    def refuse(path: Path) -> None:
        raise OSError(errno.EACCES, "Permission denied")

    with monkeypatch.context() as patch:
        patch.setattr(mflib.claim, "take", refuse)
        assert _command(conduct, root, monkeypatch, capsys) == (
            2,
            ["upgrade: cannot run — .minions/runs/active: Permission denied"],
        )

    folder = tmp_path / "no-ps"
    folder.mkdir()
    (folder / "ps").write_text("#!/bin/sh\nexit 1\n")
    (folder / "ps").chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)

    assert _command(conduct, root, monkeypatch, capsys) == (
        2,
        ["upgrade: cannot run — ps cannot read this run's start time"],
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()


# --- the branches a failed read or write takes


def test_upgrade_skips_an_unreadable_local_folder_is_in_the_way(
    conduct: dict[str, Any], root: Path
) -> None:
    skip_unless_refused()
    local = root / ".factory" / "local"
    local.mkdir(parents=True)
    local.chmod(0)
    try:
        assert conduct["_in_the_way"](root) == ".factory/local"
        assert conduct["_move_wanted"](root) is False
    finally:
        local.chmod(0o700)


def test_upgrade_moves_a_report_that_cannot_be_taken_out_skips(
    conduct: dict[str, Any], root: Path
) -> None:
    skip_unless_refused()
    local = root / ".factory" / "local"
    local.mkdir(parents=True)
    (local / "test-report.xml").write_text("<x/>\n")
    sha = conduct["_upgrade_commit"](root)
    local.chmod(0o500)
    try:
        with pytest.raises(conduct["Skipped"]) as skipped:
            conduct["_upgrade_move"](root, sha)
    finally:
        local.chmod(0o700)

    assert str(skipped.value) == (
        ".factory/local cannot be taken out: Permission denied"
    )
    assert _head(root) != sha
    assert (root / ".minions" / "runs" / "old.md").is_file()


def test_upgrade_moves_alone_a_failed_rename_skips_and_runs_no_git(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    _no_rename(conduct, monkeypatch)
    names = conduct["run"].__globals__
    real = names["_run"]
    ran: list[tuple[str, ...]] = []

    def counted(
        cwd: Path, *args: str, **kwargs: dict[str, str] | int
    ) -> subprocess.CompletedProcess[str]:
        ran.append(args)
        return real(cwd, *args, **kwargs)

    monkeypatch.setitem(names, "_run", counted)

    with pytest.raises(conduct["Skipped"]) as skipped:
        conduct["_upgrade_move"](root, None)

    assert str(skipped.value) == (
        f"the rename failed: {os.strerror(errno.EXDEV).lower()}"
    )
    assert ran == []


def test_upgrade_commit_an_index_that_fails_stops_with_2(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = conduct["run"].__globals__
    real = names["_run"]

    def no_tree(
        cwd: Path, *args: str, **kwargs: dict[str, str] | int
    ) -> subprocess.CompletedProcess[str]:
        if "write-tree" in args:
            return subprocess.CompletedProcess(args, 128, "", "fatal: broken index\n")
        return real(cwd, *args, **kwargs)

    monkeypatch.setitem(names, "_run", no_tree)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_upgrade_commit"](root)

    assert stopped.value.code == 2
    assert str(stopped.value) == (
        "conduct: cannot run — the step's index: fatal: broken index"
    )
    assert kept.moved(root) is None


def test_upgrade_commit_a_git_input_that_fails_stops_with_2(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_git_input"](root, "x\n", "no-such-command")
    assert stopped.value.code == 2
    assert str(stopped.value).startswith(
        "conduct: cannot run — git no-such-command failed: "
    )

    def refused(*args: object, **kwargs: object) -> None:
        raise OSError(errno.ENOENT, "No such file or directory")

    fake = types.SimpleNamespace(run=refused, TimeoutExpired=subprocess.TimeoutExpired)
    monkeypatch.setitem(conduct["run"].__globals__, "subprocess", fake)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_git_input"](root, "x\n", "hash-object", "--stdin")
    assert str(stopped.value) == (
        "conduct: cannot run — git hash-object: [Errno 2] No such file or directory"
    )


def test_upgrade_step_a_set_with_no_path_moves_nothing(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(
        conduct["run"].__globals__, "_upgrade_commit", lambda primary: None
    )

    assert _step(conduct, root) == ("", [])
    assert (root / ".minions" / "runs" / "old.md").is_file()


@pytest.mark.slow
def test_upgrade_step_an_unreachable_origin_reads_the_kept_base(
    conduct: dict[str, Any], root: Path
) -> None:
    origin = _origin(root)
    origin.rename(root.parent / "origin.away")

    part, _ = _step(conduct, root)
    assert part.startswith(
        " · upgrade skipped — cannot read origin, and no offline base: "
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()

    kept.keep_base(root, _head(root))
    part, _ = _step(conduct, root)
    assert part == f" · upgrade moved .minions to .factory/local at {_head(root)[:7]}"


def test_upgrade_step_a_why_is_one_line_joined_by_commas(
    conduct: dict[str, Any],
) -> None:
    stop = conduct["Stop"](1, "conduct: halt — a · b\nc")

    assert conduct["_skip_why"](stop) == "a, b, c"
    assert conduct["_skip_why"](conduct["Skipped"]("plain")) == "plain"


# --- the wider set and check 8 (4.1)

_OLD = r"'''(?:^|/)\.minions/'''"
_NEW = r"'''(?:^|/)\.factory/local/'''"
_ALLOW = ".betterleaks.toml"
_LISTS = (
    f"[[allowlists]]\npaths = [{_OLD}]\n\n"
    f"[[allowlists]]\npaths = [\n  {_OLD},\n  '''x''',\n]\n"
)
_U1 = ".factory/debt/0000-U1.md"


def _card(ident: str) -> str:
    return f"- **{ident} — a title**\n  - **Status:** open\n"


def _old_debt(root: Path, *idents: str) -> None:
    (root / ".minions" / "debt.md").write_text("".join(_card(i) for i in idents))


def _paths(conduct: dict[str, Any], root: Path) -> list[str]:
    return list(conduct["_upgrade_set"](root))


def test_upgrade_set_the_allowlist_gains_the_new_literal_beside_each_old(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {_ALLOW: _LISTS}, "allowlist")

    written = conduct["_upgrade_set"](root)

    assert list(written) == [_IGNORE, _ALLOW, _U1]
    assert written[_ALLOW] == _LISTS.replace(_OLD, f"{_OLD}, {_NEW}")
    lists = [entry["paths"] for entry in tomllib.loads(written[_ALLOW])["allowlists"]]
    assert lists == [
        [r"(?:^|/)\.minions/", r"(?:^|/)\.factory/local/"],
        [r"(?:^|/)\.minions/", r"(?:^|/)\.factory/local/", "x"],
    ]
    assert conduct["_upgrade_skip"](root) is None


@pytest.mark.parametrize(
    "text",
    [f"paths = [{_OLD}, {_NEW}]\n", "[extend]\nuseDefault = true\n", None],
    ids=["holds the new", "holds no old", "no file"],
)
def test_upgrade_set_an_allowlist_that_needs_no_edit_is_left(
    conduct: dict[str, Any], root: Path, text: str | None
) -> None:
    if text is not None:
        _commit(root, {_ALLOW: text}, "allowlist")

    assert _ALLOW not in _paths(conduct, root)


@pytest.mark.parametrize(
    ("text", "why"),
    [
        (f"# .minions\npaths = [{_OLD}]\n", "names .minions in a form the step skips"),
        ("paths = ['''[.]minions''']\n", "names .minions in a form the step skips"),
        (
            f"paths = [{_OLD}, '''\\.Minions/''']\n",
            "names .minions in a form the step skips",
        ),
        (f"path = {_OLD}\n", f"holds {_OLD} where no list takes {_NEW}"),
    ],
    ids=["comment", "bracket", "case", "no list"],
)
def test_upgrade_set_an_odd_allowlist_skips_naming_the_file(
    conduct: dict[str, Any], root: Path, text: str, why: str
) -> None:
    _commit(root, {_ALLOW: text}, "allowlist")
    before = _git(root, "rev-list", "--all", "--count")

    assert conduct["_upgrade_skip"](root) == f"{_ALLOW} {why}"
    with pytest.raises(conduct["Skipped"], match=_ALLOW):
        conduct["_upgrade_commit"](root)

    assert _git(root, "rev-list", "--all", "--count") == before
    assert kept.moved(root) is None


def test_upgrade_set_an_allowlist_that_is_not_utf8_skips(
    conduct: dict[str, Any], root: Path
) -> None:
    (root / _ALLOW).write_bytes(b"paths = ['\xff']\n")
    _git(root, "add", _ALLOW)
    _git(root, "commit", "-q", "-m", "allowlist")

    assert conduct["_upgrade_skip"](root) == f"{_ALLOW} is not UTF-8"


def test_upgrade_set_a_card_file_for_each_old_card_in_the_files_order(
    conduct: dict[str, Any], root: Path
) -> None:
    _old_debt(root, "0002·S2", "0001·R1")
    parent = _head(root)

    sha = conduct["_upgrade_commit"](root)

    files = [".factory/debt/0002-S2.md", ".factory/debt/0001-R1.md"]
    assert _paths(conduct, root) == [_IGNORE, *files]
    changed = _git(root, "diff-tree", "--no-commit-id", "--name-status", "-r", sha)
    assert changed.splitlines() == [f"A\t{path}" for path in sorted([_IGNORE, *files])]
    assert _git(root, "show", f"{sha}:{files[0]}") == _card("0002·S2").strip()
    assert kept.moved(root) == kept.Moved(sha, parent, tuple(sorted([_IGNORE, *files])))
    assert not os.path.lexists(root / ".factory")
    assert _git(root, "status", "--porcelain") == ""


@pytest.mark.parametrize("ident", ["0001·a/b", "0001·s1", "0001·S"])
def test_upgrade_set_an_id_that_names_no_card_file_skips(
    conduct: dict[str, Any], root: Path, ident: str
) -> None:
    _old_debt(root, "0002·S2", ident)

    assert conduct["_upgrade_skip"](root) == (
        f"the old debt file's id {ident} names no card file"
    )


def test_upgrade_set_a_card_at_head_or_taken_out_is_not_written(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {".factory/debt/0001-R1.md": _card("0001·R1")}, "held")
    _commit(root, {".factory/debt/0003-S3.md": _card("0003·S3")}, "added")
    _git(root, "rm", "-q", ".factory/debt/0003-S3.md")
    _git(root, "commit", "-q", "-m", "paid")
    cleared = marks.record_cleared("converge", ["0002·S2"])
    marks.append(root, "0050-x", marks.DEBT_RECORD, cleared)
    _old_debt(root, "0001·R1", "0002·S2", "0003·S3", "0004·S4")

    assert _paths(conduct, root) == [_IGNORE, ".factory/debt/0004-S4.md"]


def test_upgrade_set_an_unreadable_old_file_skips(
    conduct: dict[str, Any], root: Path
) -> None:
    _old_debt(root, "0001·R1")
    (root / ".minions" / "backlog.md").write_text(_card("0002·S2"))

    assert conduct["_upgrade_skip"](root) == (
        "debt: .minions/debt.md and .minions/backlog.md both stand"
    )


def test_upgrade_set_check_8_follows_checks_4_to_7(
    conduct: dict[str, Any], root: Path
) -> None:
    _old_debt(root, "0001·a/b")
    (root / "stray.txt").write_text("x\n")

    assert conduct["_upgrade_skip"](root) == "the tree is not clean"


def test_upgrade_set_the_step_skips_naming_check_8_and_moves_on_without_it(
    conduct: dict[str, Any], root: Path
) -> None:
    _old_debt(root, "0001·s1")

    part, _ = _step(conduct, root)

    assert (
        part == " · upgrade skipped — the old debt file's id 0001·s1 names no card file"
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()
    assert not os.path.lexists(root / ".factory")


def test_upgrade_set_the_dry_run_prints_each_path_of_the_wider_set(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _commit(root, {_ALLOW: _LISTS}, "allowlist")
    _old_debt(root, "0002·S2")
    before = _written(root), _git(root, "for-each-ref")

    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")

    assert (code, out) == (
        0,
        [
            "upgrade: would move .minions to .factory/local",
            "upgrade: .factory/.gitignore new",
            "upgrade: .factory/.gitignore holds /local/",
            f"upgrade: {_ALLOW} edited",
            f"upgrade: {_ALLOW} before paths = [{_OLD}]",
            f"upgrade: {_ALLOW} after paths = [{_OLD}, {_NEW}]",
            f"upgrade: {_ALLOW} before {_OLD},",
            f"upgrade: {_ALLOW} after {_OLD}, {_NEW},",
            "upgrade: .factory/debt/0002-S2.md new",
            "upgrade: .factory/debt/0002-S2.md holds the card 0002·S2",
            f"upgrade: {_U1} new",
            f"upgrade: {_U1} holds the card 0000·U1",
            f"upgrade: {_U1} lists {_ALLOW}",
            "push: no origin — the commit stays here",
        ],
    )
    assert (_written(root), _git(root, "for-each-ref")) == before


# --- the upgrade card (4.2)


def _name_minions(root: Path) -> None:
    """Track files naming `.minions`, some where the card does not look."""
    _commit(
        root,
        {
            "b.md": "see .minions\n",
            "a.md": "see .minions\n",
            ".gitignore": ".minions/\n",
            "clean.md": "nothing\n",
            "CHANGELOG.md": ".minions\n",
            "openspec/changes/archive/0001-x/design.md": ".minions\n",
            ".factory/debt/0001-R1.md": _card("0001·R1") + ".minions\n",
        },
        "name it",
    )


def test_upgrade_card_lists_the_tracked_files_gitignore_last(
    conduct: dict[str, Any], root: Path
) -> None:
    _name_minions(root)
    parent = _head(root)

    sha = conduct["_upgrade_commit"](root)

    text = layout.u1_card(["b.md", ".gitignore", "a.md"])
    assert layout.U1_ID == "0000·U1"
    assert "- **What it affects:** `a.md`, `b.md`, `.gitignore`.\n" in text
    assert _git(root, "show", f"{sha}:{_U1}") == text.strip()
    assert conduct["_upgrade_set"](root)[_U1] == text
    assert kept.moved(root) == kept.Moved(sha, parent, tuple(sorted([_IGNORE, _U1])))


def test_upgrade_card_reads_as_a_card_of_the_folder(tmp_path: Path) -> None:
    text = layout.u1_card(["a.md", ".gitignore"])
    folder = tmp_path / ".factory" / "debt"
    folder.mkdir(parents=True)
    (folder / "0000-U1.md").write_text(text)

    read = debtfile.folder_cards(tmp_path)

    assert (read.cards, read.bad) == ({layout.U1_ID: text}, [])
    assert debtfile.blocks(text) == [text]
    assert debtfile.matched(text, {"a.md"})
    assert not debtfile.matched(text, {"b.md"})
    card = findings.cards(text, "conformance")[0]
    assert (card.severity, card.status, card.fields["Round"]) == ("low", "open", "0")
    assert not card.blocking
    assert "git grep -l -F .minions -- . ':!openspec/changes/archive'" in text


def test_upgrade_card_none_when_no_file_names_minions(
    conduct: dict[str, Any], root: Path
) -> None:
    _commit(root, {"clean.md": "nothing\n"}, "clean")

    assert _paths(conduct, root) == [_IGNORE]


def test_upgrade_card_is_not_made_twice(conduct: dict[str, Any], root: Path) -> None:
    _name_minions(root)
    _stepped(conduct, root)

    assert _U1 not in _paths(conduct, root)

    _git(root, "rm", "-q", _U1)
    _git(root, "commit", "-q", "-m", "paid")
    assert _U1 not in _paths(conduct, root)


def test_upgrade_card_is_not_made_when_a_record_takes_it_out(
    conduct: dict[str, Any], root: Path
) -> None:
    _name_minions(root)
    cleared = marks.record_cleared("converge", [layout.U1_ID])
    marks.append(root, "0050-x", marks.DEBT_RECORD, cleared)

    assert _U1 not in _paths(conduct, root)


def test_upgrade_set_the_dry_run_skips_by_check_8(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _old_debt(root, "0001·s1")

    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        ["upgrade: would skip — the old debt file's id 0001·s1 names no card file"],
    )


# --- the first round's cards (S1, S2, S4, S5, R4)


def test_upgrade_card_leaves_out_a_name_with_a_control_character_or_a_backtick() -> (
    None
):
    names = ["a.md", "x\n  - **Status:** verified", "b`c.md", ".gitignore"]

    assert layout.u1_files(names) == ["a.md", ".gitignore"]
    text = layout.u1_card(names)
    assert "- **What it affects:** `a.md`, `.gitignore`, ....\n" in text
    assert "verified" not in text
    assert "- **What it affects:** ....\n" in layout.u1_card(["x\ny"])


def test_upgrade_set_an_ignore_file_without_the_local_line_gains_it(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _commit(root, {_IGNORE: "other\n"}, "its own ignore file")

    assert conduct["_upgrade_set"](root)[_IGNORE] == "other\n/local/\n"
    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")
    assert code == 0
    assert out[1:3] == [
        f"upgrade: {_IGNORE} edited",
        f"upgrade: {_IGNORE} adds /local/",
    ]

    part, _ = _step(conduct, root)

    assert part.startswith(" · upgrade moved .minions to .factory/local at ")
    assert (root / _IGNORE).read_text() == "other\n/local/\n"
    assert _git(root, "status", "--porcelain") == ""


def test_upgrade_a_failed_move_where_the_ignore_file_stands_is_a_put_back_of_2(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _commit(root, {_IGNORE: "/local/\n"}, layout.MOVE_SUBJECT)
    _no_rename(conduct, monkeypatch)

    with pytest.raises(conduct["PutBack"]) as stop:
        _step(conduct, root)

    assert stop.value.code == 2
    assert str(stop.value) == (
        "run: cannot run — .minions did not move to .factory/local and the pick names"
        f" it: the rename failed: {os.strerror(errno.EXDEV).lower()}"
    )
    assert (root / ".minions" / "runs" / "old.md").is_file()


def test_upgrade_a_record_past_the_bound_skips_the_step(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert kept.moved_fits(["a"] * 10)
    assert not kept.moved_fits(["a" * 70_000])
    _old_debt(root, "0002·S2")
    monkeypatch.setattr(kept, "BOUND", 100)
    skip = "the step's record would pass the bound it is read under"

    part, _ = _step(conduct, root)

    assert part == f" · upgrade skipped — {skip}"
    assert _command(conduct, root, monkeypatch, capsys, "--dry-run") == (
        1,
        [f"upgrade: would skip — {skip}"],
    )
    assert not _moved(root)


def test_upgrade_the_dry_run_of_a_git_call_that_fails_exits_2(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def broken(primary: Path) -> str:
        raise conduct["Stop"](2, "conduct: cannot run — git ls-files: bad index")

    monkeypatch.setitem(conduct["run"].__globals__, "_tree_skip", broken)

    code, out = _command(conduct, root, monkeypatch, capsys, "--dry-run")

    assert code == 2
    assert not any("would skip" in line for line in out)
