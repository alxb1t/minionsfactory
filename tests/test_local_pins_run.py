"""Cases B2: conduct.py `preconditions`, `push_left`, `migrate_layout`, `run`.

Pins today's behaviour at 80c1ce1a for the factory-local run.
"""

import os
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from mflib import layout, platform

_WORKTREES = (
    "- **Worktrees:** `../` — a version's worktree is `<this path>/<branch>`.\n"
)


def _primary(tmp_path: Path, agents: str = _WORKTREES) -> Path:
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.name", "mf")
    _git(root, "config", "user.email", "mf@example.invalid")
    _git(root, "config", "commit.gpgsign", "false")
    files = {".gitignore": ".minions/\n", "AGENTS.md": agents, "Makefile": "gate:\n"}
    _commit(root, files, "base")
    return root.resolve()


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
def ready(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A primary on main, a fake scanner on PATH, `MF_SHIP_AGENT` set."""
    folder = tmp_path / "scanner-bin"
    folder.mkdir()
    (folder / "betterleaks").write_text("#!/bin/sh\nexit 0\n")
    (folder / "betterleaks").chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("MF_SHIP_AGENT", "fake")
    return _primary(tmp_path)


def _refused(conduct: dict[str, Any], cwd: Path, executor: str = "claude") -> Any:  # noqa: ANN401
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["preconditions"](cwd, executor)
    return stopped.value


# ---- preconditions ----


def test_preconditions_return_the_primary(ready: Path) -> None:
    conduct = _conduct()
    (ready / "sub").mkdir()

    assert conduct["preconditions"](ready, "claude") == ready
    assert conduct["preconditions"](ready / "sub", "claude") == ready


def test_preconditions_refuse_outside_a_repo(tmp_path: Path, ready: Path) -> None:
    conduct = _conduct()
    bare = tmp_path / "plain"
    bare.mkdir()

    refusal = _refused(conduct, bare)

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — the cwd is not the primary checkout"


def test_preconditions_refuse_inside_the_git_folder(ready: Path) -> None:
    # `--show-toplevel` fails there while the common dir is known.
    refusal = _refused(_conduct(), ready / ".git")

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — the cwd is not the primary checkout"


def test_preconditions_refuse_a_worktree_inside_the_primary(ready: Path) -> None:
    _git(ready, "worktree", "add", "-q", "-b", "inner", str(ready / "inner"))

    refusal = _refused(_conduct(), ready / "inner")

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — the cwd is not the primary checkout"


def test_preconditions_refuse_a_sibling_worktree(ready: Path) -> None:
    side = ready.parent / "side"
    _git(ready, "worktree", "add", "-q", "-b", "side", str(side))

    refusal = _refused(_conduct(), side)

    assert str(refusal) == "run: cannot run — the cwd is not the primary checkout"


def test_preconditions_refuse_another_branch(ready: Path) -> None:
    _git(ready, "switch", "-q", "-c", "feature")

    refusal = _refused(_conduct(), ready)

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — on feature, not main"


def test_preconditions_refuse_a_detached_head(ready: Path) -> None:
    _git(ready, "checkout", "-q", "--detach")

    assert str(_refused(_conduct(), ready)) == (
        "run: cannot run — on no branch, not main"
    )


def test_preconditions_take_the_default_from_origin_head(
    ready: Path, tmp_path: Path
) -> None:
    _git(ready, "branch", "-m", "trunk")
    _git(ready, "remote", "add", "origin", str(tmp_path / "nowhere"))
    _git(ready, "update-ref", "refs/remotes/origin/trunk", "HEAD")
    _git(ready, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")

    assert _conduct()["preconditions"](ready, "claude") == ready


def test_preconditions_refuse_a_dirty_tree(ready: Path) -> None:
    (ready / "dirty.txt").write_text("x\n")

    refusal = _refused(_conduct(), ready)

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — the primary's tree is not clean"


def test_preconditions_pass_a_dirty_tree_when_config_is_held(ready: Path) -> None:
    # A held key halts later, at `push_left`, in the run's log: not here.
    _git(ready, "config", "core.fsmonitor", "true")
    (ready / "dirty.txt").write_text("x\n")

    assert _conduct()["preconditions"](ready, "claude") == ready


def test_preconditions_refuse_no_worktrees_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ready: Path
) -> None:
    (ready / "AGENTS.md").write_text("nothing here\n")
    _git(ready, "commit", "-q", "-am", "agents")

    refusal = _refused(_conduct(), ready)

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — AGENTS.md declares no **Worktrees:**"


def test_preconditions_refuse_a_missing_executor(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MF_SHIP_AGENT")

    refusal = _refused(_conduct(), ready, "no-such-executor")

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — no-such-executor is not on PATH"


def test_preconditions_refuse_a_missing_scanner(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (ready.parent / "scanner-bin" / "betterleaks").unlink()
    monkeypatch.setattr(shutil, "which", lambda name, *a, **k: None)

    refusal = _refused(_conduct(), ready)

    assert refusal.code == 2
    assert str(refusal) == "run: cannot run — betterleaks is not on PATH"


def test_preconditions_refuse_an_unlinked_skill(
    tmp_path: Path, ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("MF_SHIP_AGENT")
    (ready.parent / "scanner-bin" / "claude").write_text("#!/bin/sh\nexit 0\n")
    (ready.parent / "scanner-bin" / "claude").chmod(0o755)
    conduct = _conduct()
    skills = Path(conduct["__file__"]).resolve().parents[2]
    first = min(p.name for p in skills.glob("mf-*") if p.is_dir())

    refusal = _refused(conduct, ready, "claude")

    assert refusal.code == 2
    assert str(refusal) == (
        f"run: cannot run — {first} is not linked; make install-skills"
    )


def _live(root: Path) -> None:
    active = root / ".minions" / "runs" / "active"
    active.mkdir(parents=True)
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text(platform.process(os.getpid(), "lstart"))


def test_preconditions_refuse_a_live_claim(ready: Path) -> None:
    _live(ready)

    refusal = _refused(_conduct(), ready)

    assert refusal.code == 2
    assert str(refusal) == (
        "run: cannot run — a run is live: .minions/runs/active exists"
    )


def test_preconditions_hide_the_marks_on_linux(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(platform, "OS", "linux")

    _conduct()["preconditions"](ready, "claude")

    lines = (ready / ".git" / "info" / "exclude").read_text().splitlines()
    assert set(platform.marks()) <= set(lines)


def test_preconditions_refuse_a_cwd_outside_a_forced_work_tree(
    tmp_path: Path, ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # GIT_DIR and GIT_WORK_TREE make the toplevel the primary from a folder beside it.
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setenv("GIT_DIR", str(ready / ".git"))
    monkeypatch.setenv("GIT_WORK_TREE", str(ready))

    refusal = _refused(_conduct(), elsewhere)

    assert str(refusal) == "run: cannot run — the cwd is not the primary checkout"


# ---- push_left ----


def _origin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    """A primary with `origin` a bare repo holding `main`; a fake worker is set."""
    monkeypatch.setenv("MF_SHIP_AGENT", "a fake worker")
    root = _primary(tmp_path)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    return root, origin


def _release(conduct: dict[str, Any], root: Path, tag: str) -> None:
    """Merge a recorded release of `tag` into main, as a run does."""
    branch = f"release-{tag}"
    _git(root, "switch", "-q", "-c", branch)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"build {tag}")
    head = _git(root, "rev-parse", "HEAD").strip()
    conduct["_record_release"](root, branch, head)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"chore(release): {tag}")
    _git(root, "tag", "-a", "-m", tag, tag)
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", f"Merge branch '{branch}'", branch)


def _lines(conductor: Any) -> list[str]:  # noqa: ANN401
    text = conductor.log.path.read_text().splitlines()
    return [line.split(" · ", 1)[1] for line in text[2:]]


def test_push_left_sleeps_each_delay_before_its_try(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    origin.rename(tmp_path / "origin.away")
    slept: list[float] = []
    monkeypatch.setattr("time.sleep", slept.append)
    conductor = conduct["Run"](root, "claude")

    assert conductor.push_left((7, 11)) is False

    assert [delay for delay in slept if delay >= 7] == [7, 11]
    waits = [x for x in _lines(conductor) if x.startswith("run · push — waiting: ")]
    assert len(waits) == 2


def test_push_left_with_no_offline_base_halts_naming_the_anchor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    origin.rename(tmp_path / "origin.away")
    conductor = conduct["Run"](root, "claude")

    result = conductor.push_left((0,))

    assert result is False
    assert conductor.offline is True
    assert conductor.halts == [
        (
            "run",
            "conduct: halt — cannot read origin, and no offline base: a person"
            " runs conduct.py anchor",
        )
    ]


def test_push_left_offline_with_a_base_returns_true(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())
    origin.rename(tmp_path / "origin.away")
    conductor = conduct["Run"](root, "claude")

    assert conductor.push_left((0,)) is True

    assert conductor.offline is True
    assert conductor.halts == []


def test_push_left_logs_a_ledger_entry_that_is_no_commit_id_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())
    folder = layout.released_dir(root)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "0001-a").write_text("abc\n")
    origin.rename(tmp_path / "origin.away")
    conductor = conduct["Run"](root, "claude")

    assert conductor.push_left((0,)) is True

    assert "run · ledger — 0001-a is no commit id: skipped" in _lines(conductor)
    assert capsys.readouterr().err == ""


def test_push_left_lets_a_fault_that_is_no_stop_through_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())
    origin.rename(tmp_path / "origin.away")
    conductor = conduct["Run"](root, "claude")

    def boom(*args: object, **kwargs: object) -> None:
        raise ValueError("boom")

    monkeypatch.setitem(conduct["Run"].push_left.__globals__, "_foreign_commit", boom)

    with pytest.raises(ValueError, match="boom"):
        conductor.push_left((0,))
    assert conductor.halts == []


def test_push_left_halts_on_a_planted_config_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, _ = _origin(tmp_path, monkeypatch)
    conductor = conduct["Run"](root, "claude")
    _git(root, "config", "remote.origin.uploadpack", "/bin/true")

    assert conductor.push_left((0,)) is False

    (halt,) = conductor.halts
    assert halt[0] == "run"
    assert halt[1].startswith(
        "conduct: halt — the repo's git config holds a key that could name a program:"
        " remote.origin.uploadpack;"
    )


def test_push_left_halts_when_the_config_changed_in_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    conductor = conduct["Run"](root, "claude")
    _git(root, "config", "user.email", "other@example.invalid")

    assert conductor.push_left((0,)) is False

    assert conductor.halts == [
        ("run", "the local git config changed during the run: .git/config differs")
    ]
    assert _git(origin, "tag", "--list") == ""


def test_push_left_keeps_a_tag_back_when_the_run_pushes_no_tags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    _release(conduct, root, "v0.1.0")
    conductor = conduct["Run"](root, "claude")
    conductor.tags = False

    assert conductor.push_left((0,)) is True

    assert _git(origin, "tag", "--list") == ""
    assert "refs/heads/main" in _git(root, "ls-remote", "origin")
    assert _git(origin, "rev-parse", "main") == _git(root, "rev-parse", "main")


def test_push_left_pushes_the_tag_when_the_run_pushes_tags(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, origin = _origin(tmp_path, monkeypatch)
    _release(conduct, root, "v0.1.0")
    conductor = conduct["Run"](root, "claude")

    assert conductor.push_left((0,)) is True

    assert _git(origin, "tag", "--list") == "v0.1.0"
    assert conductor.offline is False
    assert "run · push — v0.1.0" in _lines(conductor)


def test_push_left_clears_offline_once_origin_is_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, _ = _origin(tmp_path, monkeypatch)
    conductor = conduct["Run"](root, "claude")
    conductor.offline = True

    assert conductor.push_left((0,)) is True

    assert conductor.offline is False


def test_push_left_tries_again_when_a_push_waits_on_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, _ = _origin(tmp_path, monkeypatch)
    conductor = conduct["Run"](root, "claude")
    answers = iter([None, True])
    calls: list[int] = []

    def push(unpushed: object) -> bool | None:
        calls.append(1)
        return next(answers)

    monkeypatch.setattr(conductor, "push", push)

    assert conductor.push_left((0, 0)) is True

    assert len(calls) == 2
    assert conductor.offline is False


def test_push_left_returns_the_push_that_halted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root, _ = _origin(tmp_path, monkeypatch)
    conductor = conduct["Run"](root, "claude")
    monkeypatch.setattr(conductor, "push", lambda unpushed: False)

    assert conductor.push_left((0, 0)) is False


# ---- migrate_layout ----

_FOLDERS = (
    "build",
    "findings",
    "gate-check",
    "integrate",
    "models",
    "release",
    "rescue",
)


def _reverse_listings(monkeypatch: pytest.MonkeyPatch) -> None:
    """Make every `Path.iterdir` list its names in reverse order."""
    real = Path.iterdir

    def backwards(self: Path) -> Any:  # noqa: ANN401
        return iter(sorted(real(self), reverse=True))

    monkeypatch.setattr(Path, "iterdir", backwards)


def _old(root: Path, change: str, old: str) -> Path:
    from old_layout import plant  # noqa: PLC0415

    return plant(root / ".minions", change, old)


def test_migrate_layout_names_the_old_folder_links_in_sorted_order(
    tmp_path: Path, ready: Path
) -> None:
    conduct = _conduct()
    minions = ready / ".minions"
    folder = minions / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "review.md").write_text("old\n")
    away = tmp_path / "away"
    away.mkdir()
    for name in _FOLDERS:
        (minions / name).symlink_to(away)

    for name in _FOLDERS:
        said = conduct["Run"](ready, "claude").migrate_layout()
        assert said == f".minions/{name} is a link: a person settles what it names"
        (minions / name).unlink()

    assert conduct["Run"](ready, "claude").migrate_layout() is None
    assert (folder / "conformance.md").read_text() == "old\n"


def test_migrate_layout_names_the_old_run_stamps_in_sorted_order(
    tmp_path: Path, ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    _old(ready, "0001-todo", "build/{}.done")
    runs = ready / ".minions" / "runs"
    runs.mkdir(parents=True)
    away = tmp_path / "away"
    away.mkdir()
    for stamp in ("20261101-100000", "20261101-090000", "20261101-110000"):
        (runs / stamp).symlink_to(away)
    _reverse_listings(monkeypatch)

    said = conduct["Run"](ready, "claude").migrate_layout()

    assert said == (
        ".minions/runs/20261101-090000 is a link: a person settles what it names"
    )


def test_migrate_layout_checks_no_link_in_runs_but_a_stamp(
    tmp_path: Path, ready: Path
) -> None:
    conduct = _conduct()
    _old(ready, "0001-todo", "build/{}.done")
    runs = ready / ".minions" / "runs"
    runs.mkdir(parents=True)
    target = tmp_path / "elsewhere.log"
    target.write_text("x\n")
    (runs / "detached.log").symlink_to(target)

    assert conduct["Run"](ready, "claude").migrate_layout() is None

    new = ready / ".minions" / "changes" / "0001-todo" / "build.done"
    assert new.read_text() == "old\n"


def test_migrate_layout_halts_at_the_first_change_in_id_order(
    tmp_path: Path, ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    target = tmp_path / "elsewhere.toml"
    target.write_text("[build]\n")
    models = ready / ".minions" / "models"
    models.mkdir(parents=True)
    for change in ("0001-a", "0002-b"):
        (models / f"{change}.toml").symlink_to(target)
    _reverse_listings(monkeypatch)

    said = conduct["Run"](ready, "claude").migrate_layout()

    assert (
        said == ".minions/models/0001-a.toml is a link: a person settles what it names"
    )


def test_migrate_layout_logs_each_move_in_id_order(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    for change in ("0001-a", "0002-b"):
        _old(ready, change, "build/{}.done")
    _reverse_listings(monkeypatch)
    conductor = conduct["Run"](ready, "claude")

    assert conductor.migrate_layout() is None

    assert [x for x in _lines(conductor) if x.startswith("run · move")] == [
        "run · move — 0001-a: 1 files",
        "run · move — 0002-b: 1 files",
    ]


def test_migrate_layout_halts_at_a_link_at_a_changes_logs_folder(
    tmp_path: Path, ready: Path
) -> None:
    conduct = _conduct()
    folder = ready / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "review.md").write_text("old\n")
    away = tmp_path / "away"
    away.mkdir()
    (folder / "logs").symlink_to(away)

    said = conduct["Run"](ready, "claude").migrate_layout()

    assert said == (
        ".minions/changes/0001-todo/logs is a link: a person settles what it names"
    )
    assert (folder / "review.md").read_text() == "old\n"


def test_migrate_layout_leaves_no_descriptor_open(ready: Path) -> None:
    conduct = _conduct()
    for old in ("build/{}.done", "build/{}.halt", "models/{}.toml", "rescue/{}.md"):
        _old(ready, "0001-todo", old)
    conductor = conduct["Run"](ready, "claude")
    before = len(os.listdir("/dev/fd"))

    assert conductor.migrate_layout() is None

    assert len(os.listdir("/dev/fd")) == before


# ---- run ----


def _ship(
    conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch, ship: Callable[..., Any]
) -> None:
    """Have `run` build a `Run` whose `ship` is `ship(self)`."""
    real = conduct["Run"]
    quick = type("Quick", (real,), {"ship": ship})
    monkeypatch.setitem(conduct["run"].__globals__, "Run", quick)


def test_run_holds_its_marks_and_records_the_repo_while_it_ships(
    ready: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    (ready / "sub").mkdir()
    seen: dict[str, Any] = {}

    def ship(self: Any) -> int:  # noqa: ANN401
        seen["mark"] = layout.live_mark(ready).read_text()
        seen["claim"] = layout.claim_file(ready).exists()
        seen["repos"] = layout.repos_file().read_text()
        seen["stamp"] = self.log.stamp
        return 0

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready / "sub", "claude", False) == 0

    assert seen["mark"] == f"{os.getpid()}\n"
    assert seen["claim"] is True
    assert seen["repos"] == f"{ready}\n"
    assert capsys.readouterr().out == f"run: done · .minions/runs/{seen['stamp']}.md\n"
    assert not layout.live_mark(ready).exists()
    assert not layout.claim_file(ready).exists()


def test_run_ending_in_a_halt_prints_halt_and_returns_its_code(
    ready: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    stamps: list[str] = []

    def ship(self: Any) -> int:  # noqa: ANN401
        stamps.append(self.log.stamp)
        return 1

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready, "claude", False) == 1

    assert capsys.readouterr().out == f"run: halt · .minions/runs/{stamps[0]}.md\n"


def test_run_refused_at_its_preconditions_removes_its_mark(ready: Path) -> None:
    conduct = _conduct()
    (ready / "dirty.txt").write_text("x\n")

    with pytest.raises(conduct["Stop"], match="tree is not clean"):
        conduct["run"](ready, "claude", False)

    assert not layout.live_mark(ready).exists()


def test_run_leaves_its_mark_when_a_fault_is_no_stop(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def broken() -> None:
        raise RuntimeError("the cap read failed")

    monkeypatch.setitem(conduct["run"].__globals__, "_cap", broken)

    with pytest.raises(RuntimeError, match="the cap read failed"):
        conduct["run"](ready, "claude", False)

    assert layout.live_mark(ready).read_text() == f"{os.getpid()}\n"


def test_run_refuses_when_ps_cannot_read_its_start_time(
    tmp_path: Path, ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    folder = tmp_path / "no-ps"
    folder.mkdir()
    (folder / "ps").write_text("#!/bin/sh\nexit 1\n")
    (folder / "ps").chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["run"](ready, "claude", False)

    assert stopped.value.code == 2
    assert (
        str(stopped.value) == "run: cannot run — ps cannot read this run's start time"
    )
    assert not layout.live_mark(ready).exists()


def _linked_after_preconditions(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> Path:
    """Swap `.minions` for a link once the preconditions have passed."""
    (root / ".minions").mkdir(exist_ok=True)
    real = conduct["run"].__globals__["preconditions"]
    outside = root.parent / "outside"

    def swapped(cwd: Path, executor: str) -> Path:
        held = real(cwd, executor)
        (root / ".minions").rename(outside)
        (root / ".minions").symlink_to(outside)
        return held

    monkeypatch.setitem(conduct["run"].__globals__, "preconditions", swapped)
    return outside


def test_run_refuses_a_link_at_minions_naming_the_runs_folder(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    outside = _linked_after_preconditions(conduct, ready, monkeypatch)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["run"](ready, "claude", False)

    assert stopped.value.code == 2
    text = str(stopped.value)
    assert text.startswith("run: cannot run — .minions/runs: ")
    assert text.endswith(": a person settles what .minions names")
    assert not (outside / "runs").exists()
    assert not layout.live_mark(ready).exists()


def test_run_lets_a_fault_that_is_no_oserror_through_the_runs_folder(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def broken(*parts: object) -> int:
        raise ValueError("no folder")

    monkeypatch.setitem(conduct["run"].__globals__, "_folder_fd", broken)

    with pytest.raises(ValueError, match="no folder"):
        conduct["run"](ready, "claude", False)


def test_run_refuses_a_claim_taken_between_its_check_and_its_take(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def taken(active: Path) -> None:
        raise FileExistsError(active)

    monkeypatch.setattr(conduct["mflib"].claim, "take", taken)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["run"](ready, "claude", False)

    assert stopped.value.code == 2
    assert str(stopped.value) == (
        "run: cannot run — a run is live: .minions/runs/active exists"
    )
    assert not layout.live_mark(ready).exists()


def test_run_names_an_oserror_at_its_claim(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def refused(active: Path) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(conduct["mflib"].claim, "take", refused)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["run"](ready, "claude", False)

    assert stopped.value.code == 2
    assert str(stopped.value) == (
        "run: cannot run — .minions/runs/active: Permission denied"
    )
    assert not layout.live_mark(ready).exists()


def test_run_lets_a_fault_that_is_no_oserror_through_its_claim(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def broken(active: Path) -> None:
        raise ValueError("no claim")

    monkeypatch.setattr(conduct["mflib"].claim, "take", broken)

    with pytest.raises(ValueError, match="no claim"):
        conduct["run"](ready, "claude", False)


def test_run_logs_a_conductor_failure_as_the_runs_halt(
    ready: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    logs: list[Any] = []

    def ship(self: Any) -> int:  # noqa: ANN401
        logs.append(self.log)
        raise RuntimeError("boom")

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready, "claude", False) == 1

    text = logs[0].path.read_text()
    assert " · run · halt — conduct.py failed: boom · cause run\n" in text
    assert capsys.readouterr().out == f"run: halt · .minions/runs/{logs[0].stamp}.md\n"


def test_run_replays_the_held_events_before_a_failure(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    logs: list[Any] = []

    def ship(self: Any) -> int:  # noqa: ANN401
        logs.append(self.log)
        self.log.held = [("run", "note", "held one")]
        raise RuntimeError("boom")

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready, "claude", False) == 1

    lines = [x.split(" · ", 1)[1] for x in logs[0].path.read_text().splitlines()[2:]]
    assert lines == [
        "run · note — held one",
        "run · halt — conduct.py failed: boom · cause run",
    ]


def test_run_a_broken_kept_file_ends_with_exit_2(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    broken = conduct["mflib"].kept.Broken

    def ship(self: Any) -> int:  # noqa: ANN401
        raise broken(layout.default_file(ready), "it is not text")

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready, "claude", False) == 2


def test_run_lets_an_interrupt_through(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def ship(self: Any) -> int:  # noqa: ANN401
        raise KeyboardInterrupt

    _ship(conduct, monkeypatch, ship)

    with pytest.raises(KeyboardInterrupt):
        conduct["run"](ready, "claude", False)

    assert not layout.claim_file(ready).exists()
    assert not layout.live_mark(ready).exists()


def test_run_names_a_log_it_cannot_write(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def ship(self: Any) -> int:  # noqa: ANN401
        def refused(*args: object) -> None:
            raise OSError(28, "No space left on device")

        self.log.event = refused
        raise RuntimeError("boom")

    _ship(conduct, monkeypatch, ship)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["run"](ready, "claude", False)

    assert stopped.value.code == 2
    text = str(stopped.value)
    assert text.startswith("stop: cannot write .minions/runs/")
    assert text.endswith(" · No space left on device")


def test_run_lets_a_fault_that_is_no_oserror_through_the_log_write(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()

    def ship(self: Any) -> int:  # noqa: ANN401
        def broken(*args: object) -> None:
            raise ValueError("log fault")

        self.log.event = broken
        raise RuntimeError("boom")

    _ship(conduct, monkeypatch, ship)

    with pytest.raises(ValueError, match="log fault"):
        conduct["run"](ready, "claude", False)


def test_run_closes_with_the_cuts_it_handled(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    closed: list[tuple[Any, ...]] = []

    def ship(self: Any) -> int:  # noqa: ANN401
        self.seen = {"0001-a"}
        self.waiting["0002-b"] = "1 in flight, cap 1"
        return 0

    _ship(conduct, monkeypatch, ship)
    monkeypatch.setitem(
        conduct["run"].__globals__, "_close", lambda *a: closed.append(a)
    )

    assert conduct["run"](ready, "claude", False) == 0

    assert closed == [(ready, layout.claim_file(ready), "claude", {"0001-a", "0002-b"})]


def test_run_closes_with_none_before_the_run_read_its_queue(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    closed: list[tuple[Any, ...]] = []
    _ship(conduct, monkeypatch, lambda self: 0)
    monkeypatch.setitem(
        conduct["run"].__globals__, "_close", lambda *a: closed.append(a)
    )

    assert conduct["run"](ready, "claude", False) == 0

    assert closed == [(ready, layout.claim_file(ready), "claude", None)]


def _pin_of(moved: str, trees: dict[Path, list[str]]) -> Callable[[], dict[str, Any]]:
    return lambda: {"move": lambda mark: moved, "trees": lambda: trees}


def test_run_syncs_the_scripts_after_a_pin_moved(
    ready: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__
    trees = {tmp_path / "tree": []}
    synced: list[tuple[Any, ...]] = []
    monkeypatch.setitem(glob, "_pin", _pin_of("pin: moved to /new", trees))
    monkeypatch.setitem(
        glob, "_sync_scripts", lambda *a: synced.append(a) or "scripts out of date"
    )
    _ship(conduct, monkeypatch, lambda self: 0)

    assert conduct["run"](ready, "claude", False) == 0

    assert synced == [(ready, trees)]
    out = capsys.readouterr().out.splitlines()
    assert out[-2:] == ["pin: moved to /new", "run: scripts out of date"]


def test_run_syncs_nothing_for_another_pin_line(
    ready: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__
    synced: list[tuple[Any, ...]] = []
    monkeypatch.setitem(glob, "_pin", _pin_of("pin: stayed at /old", {}))
    monkeypatch.setitem(glob, "_sync_scripts", lambda *a: synced.append(a) or "why")
    _ship(conduct, monkeypatch, lambda self: 0)

    assert conduct["run"](ready, "claude", False) == 0

    assert synced == []
    assert capsys.readouterr().out.splitlines()[-1] == "pin: stayed at /old"


def test_run_prints_no_sync_line_when_the_scripts_are_in_sync(
    ready: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__
    monkeypatch.setitem(glob, "_pin", _pin_of("pin: moved to /new", {}))
    monkeypatch.setitem(glob, "_sync_scripts", lambda *a: None)
    _ship(conduct, monkeypatch, lambda self: 0)

    assert conduct["run"](ready, "claude", False) == 0

    assert capsys.readouterr().out.splitlines()[-1] == "pin: moved to /new"


def test_detach_starts_the_run_in_a_new_session_logging_to_detached_log(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    calls: list[tuple[list[Any], dict[str, Any]]] = []

    class Spy:
        pid = 4242

        def __init__(self, argv: list[Any], **kwargs: Any) -> None:  # noqa: ANN401
            calls.append((argv, kwargs))

    glob = conduct["_detach"].__globals__
    monkeypatch.setattr(glob["subprocess"], "Popen", Spy)
    runs = ready / ".minions" / "runs"
    runs.mkdir(parents=True)

    conduct["_detach"](ready, "codex")

    ((argv, kwargs),) = calls
    assert argv == [
        sys.executable,
        conduct["__file__"],
        "run",
        "--executor",
        "codex",
    ]
    assert kwargs["cwd"] == ready
    assert kwargs["stdin"] == subprocess.DEVNULL
    assert kwargs["stdout"].name == str(runs / "detached.log")
    assert kwargs["stderr"] == subprocess.STDOUT
    assert kwargs["start_new_session"] is True
    assert sorted(os.listdir(runs)) == ["detached.log"]


def test_run_detached_prints_the_pid_and_returns_at_once(
    ready: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__

    class Child:
        pid = 4242

    monkeypatch.setitem(glob, "_detach", lambda primary, executor: Child())

    assert conduct["run"](ready, "claude", True) == 0

    assert capsys.readouterr().out == "run: started · pid 4242\n"
    # The parent leaves its own live mark behind: only the claim is not taken.
    assert layout.live_mark(ready).read_text() == f"{os.getpid()}\n"
    assert not layout.claim_file(ready).exists()


# ---- survivors the first pass left ----


def test_run_takes_over_a_live_mark_held_by_its_parent(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    mark = layout.live_mark(ready)
    mark.parent.mkdir(parents=True, exist_ok=True)
    mark.write_text(f"{os.getppid()}\n")
    seen: dict[str, str] = {}

    def ship(self: Any) -> int:  # noqa: ANN401
        seen["mark"] = layout.live_mark(ready).read_text()
        return 0

    _ship(conduct, monkeypatch, ship)

    assert conduct["run"](ready, "claude", False) == 0

    assert seen["mark"] == f"{os.getpid()}\n"


def test_run_closes_the_descriptor_it_opened_on_the_runs_folder(
    ready: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__
    opened: list[int] = []
    real = glob["_folder_fd"]

    def spy(*parts: Any) -> int:  # noqa: ANN401
        fd = real(*parts)
        opened.append(fd)
        return fd

    monkeypatch.setitem(glob, "_folder_fd", spy)
    _ship(conduct, monkeypatch, lambda self: 0)

    assert conduct["run"](ready, "claude", False) == 0

    assert opened
    for fd in opened:
        with pytest.raises(OSError):  # noqa: PT011
            os.fstat(fd)


def test_run_syncs_nothing_for_a_pin_line_that_only_starts_alike(
    ready: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    glob = conduct["run"].__globals__
    synced: list[tuple[Any, ...]] = []
    monkeypatch.setitem(glob, "_pin", _pin_of("pin: moved the pin", {}))
    monkeypatch.setitem(glob, "_sync_scripts", lambda *a: synced.append(a) or "why")
    _ship(conduct, monkeypatch, lambda self: 0)

    assert conduct["run"](ready, "claude", False) == 0

    assert synced == []


def test_detach_starts_the_script_by_its_resolved_path(
    ready: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    glob = conduct["_detach"].__globals__
    link = tmp_path / "link-to-conduct.py"
    link.symlink_to(Path(conduct["__file__"]).resolve())
    monkeypatch.setitem(glob, "__file__", str(link))
    calls: list[list[Any]] = []

    class Spy:
        pid = 1

        def __init__(self, argv: list[Any], **kwargs: Any) -> None:  # noqa: ANN401
            calls.append(argv)

    monkeypatch.setattr(glob["subprocess"], "Popen", Spy)
    (ready / ".minions" / "runs").mkdir(parents=True)

    conduct["_detach"](ready, "claude")

    assert calls[0][1] == str(Path(conduct["__file__"]).resolve())
    assert calls[0][1] != str(link)


def test_migrate_layout_with_no_runs_folder_moves_the_files(ready: Path) -> None:
    conduct = _conduct()
    _old(ready, "0001-todo", "build/{}.done")
    assert not (ready / ".minions" / "runs").exists()

    assert conduct["Run"](ready, "claude").migrate_layout() is None

    new = ready / ".minions" / "changes" / "0001-todo" / "build.done"
    assert new.read_text() == "old\n"


def test_migrate_layout_with_a_file_at_runs_and_no_old_files_returns_none(
    ready: Path,
) -> None:
    conduct = _conduct()
    conductor = conduct["Run"](ready, "claude")
    runs = ready / ".minions" / "runs"
    shutil.rmtree(runs)
    runs.write_text("not a folder\n")

    assert conductor.migrate_layout() is None


def test_migrate_layout_checks_a_stamp_by_its_whole_name(
    tmp_path: Path, ready: Path
) -> None:
    conduct = _conduct()
    _old(ready, "0001-todo", "build/{}.done")
    runs = ready / ".minions" / "runs"
    runs.mkdir(parents=True)
    target = tmp_path / "elsewhere.md"
    target.write_text("x\n")
    for name in ("20261101-100000.md", "x20261101-100000", "20261101-100000-a"):
        (runs / name).symlink_to(target)

    assert conduct["Run"](ready, "claude").migrate_layout() is None
