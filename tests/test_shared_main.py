"""Pin the shared main: a number reserved on origin, ended at its release.

Each case runs over a bare origin and a clone, as `Start` of `test_local_pins_push.py`
builds them. Why: 0179-shared-main design D2, Tests.
"""

import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from test_conduct import (
    _claimed,
    _idle_machine,  # noqa: F401  (a fixture)
    _items,
    _no_codex_sessions,  # noqa: F401  (a fixture)
    _primary,
    _releasable,
    _release_commit,
    _released,
    _swap_runner,
    _with_origin,
    ps,  # noqa: F401  (a fixture)
)
from test_release import (
    FREE,
    Repo,
    _cut_release,
    repo,  # noqa: F401  (the fixture)
)
from test_release import _moved as _release_moved

_QUEUED = "cut: queued {} · the live run takes it"


def _line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary whose `origin` is kept, and that bare repo."""
    monkeypatch.setenv("MF_SHIP_AGENT", "true")
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    return conduct, root, origin


def _another(tmp_path: Path, origin: Path) -> Path:
    """Return a second clone of `origin`, another line's."""
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    return other


def _reserved(origin: Path) -> list[str]:
    """Return the numbers `origin` holds as `mf/changes/<NNNN>`, in order."""
    return _git(
        origin, "for-each-ref", "--format=%(refname:strip=4)", "refs/heads/mf/changes"
    ).split()


def _cutter(
    conduct: dict[str, Any], root: Path, tmp_path: Path
) -> Callable[[str], str]:
    """Return a function that cuts a slug of the brief in `root`, a live run's."""
    _claimed(conduct, root)
    _swap_runner(conduct)
    brief = tmp_path / "brief.md"
    brief.write_text(f"# brief\n\n{_items('a', 'b', 'c')}")

    def cut(slug: str = "a") -> str:
        return conduct["cut"](
            root, slug, "minor", f"brief={brief}", [], "claude", "opus", None
        )

    return cut


def _no_remote(conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> None:
    """Fail any remote call the conductor makes."""

    def boom(*args: object, **kwargs: object) -> None:
        raise AssertionError(f"a remote call: {args}")

    monkeypatch.setitem(conduct["main"].__globals__, "_remote", boom)


def _stale(
    conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch, *numbers: int
) -> None:
    """Make `cut`'s first reads of the next number answer `numbers`, then read it."""
    names = conduct["main"].__globals__
    real = names["_next_id"]
    stale = iter(numbers)
    monkeypatch.setitem(names, "_next_id", lambda p: next(stale, None) or real(p))


def test_reserve_next_id_counts_origins_branches(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    assert conduct["_next_id"](root) == 1
    # mutant: drop `_origin_numbers` from `_next_id`
    _git(other, "push", "-q", "origin", "main:refs/heads/mf/changes/0007")
    assert conduct["_next_id"](root) == 8
    # A branch of the prefix that is no number holds none.
    _git(other, "push", "-q", "origin", "main:refs/heads/mf/changes/note")
    assert conduct["_next_id"](root) == 8
    # mutant: drop the tracking ref from the revs `_next_id` lists
    _commit(other, {"openspec/changes/archive/0020-z/proposal.md": ""}, "ship 0020-z")
    _git(other, "push", "-q", "origin", "main")
    assert conduct["_next_id"](root) == 8
    _git(root, "fetch", "-q", "origin")
    assert conduct["_next_id"](root) == 21


@pytest.mark.slow
def test_reserve_cut_pushes_a_branch_to_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    cut = _cutter(conduct, root, tmp_path)
    assert cut("a") == _QUEUED.format("0001-a")
    assert _reserved(origin) == ["0001"]
    assert _git(origin, "rev-parse", "refs/heads/mf/changes/0001") == _git(
        root, "rev-parse", "main"
    )
    assert cut("b") == _QUEUED.format("0002-b")
    assert _reserved(origin) == ["0001", "0002"]


def test_reserve_cut_reads_origins_tip_before_it_numbers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    cut = _cutter(conduct, root, tmp_path)
    # Another line shipped 0003 and ended its branch since this machine read origin.
    # mutant: number the cut from the tracking ref as it stands
    _commit(other, {"openspec/changes/archive/0003-z/proposal.md": ""}, "ship 0003-z")
    _git(other, "push", "-q", "origin", "main")
    assert cut("a") == _QUEUED.format("0004-a")
    assert _reserved(origin) == ["0004"]


def test_reserve_pushes_only_the_tip_origin_lists(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    # A ref a worker moved names a commit origin does not hold.
    # mutant: push the tracking ref's commit whatever origin lists
    _commit(root, {"secret.txt": ""}, "not on origin")
    _git(
        root, "update-ref", "refs/remotes/origin/main", _git(root, "rev-parse", "main")
    )
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_reserve"](root, 1)
    assert stop.value.code == 2
    assert str(stop.value) == (
        "cut: cannot run — refs/remotes/origin/main is not the main origin lists"
    )
    assert _reserved(origin) == []


def test_reserve_read_tip_leaves_an_unlisted_or_unfetchable_tip(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, _ = _line(tmp_path, monkeypatch)
    names = conduct["_read_tip"].__globals__
    before = _git(root, "rev-parse", "refs/remotes/origin/main")

    def fetching(*args: object) -> None:
        raise conduct["Unreachable"](1, "origin down")

    # Origin lists no default branch: the tracking ref stays as it is.
    monkeypatch.setitem(names, "_origin_tip", lambda *args: None)
    monkeypatch.setitem(names, "_fetch_tip", fetching)
    conduct["_read_tip"](root)
    assert _git(root, "rev-parse", "refs/remotes/origin/main") == before
    # A fetch that fails after the listing stops the cut.
    monkeypatch.setitem(names, "_origin_tip", lambda *args: before)
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_read_tip"](root)
    assert stop.value.code == 2
    assert str(stop.value).startswith("conduct: cannot run — origin cannot be read: ")


def test_reserve_refused_takes_the_next_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    cut = _cutter(conduct, root, tmp_path)
    # Another line took 0001 at another commit: the empty lease refuses it.
    # mutant: drop `--force-with-lease` from the push
    _commit(other, {"other.txt": ""}, "another line")
    _git(other, "push", "-q", "origin", "main:refs/heads/mf/changes/0001")
    _stale(conduct, monkeypatch, 1)
    assert cut("a") == _QUEUED.format("0002-a")
    assert _reserved(origin) == ["0001", "0002"]
    assert set(conduct["_cuts"](root)) == {"0002-a"}


def test_reserve_same_commit_takes_the_next_number(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    cut = _cutter(conduct, root, tmp_path)
    # Another line took 0001 on the very commit this one pushes: git reads the push
    # as up to date, exit 0. mutant: take the number on exit 0 alone
    _git(other, "push", "-q", "origin", "main:refs/heads/mf/changes/0001")
    _stale(conduct, monkeypatch, 1)
    assert cut("a") == _QUEUED.format("0002-a")
    assert _reserved(origin) == ["0001", "0002"]
    assert set(conduct["_cuts"](root)) == {"0002-a"}


@pytest.mark.slow
def test_reserve_refused_every_try_stops_cut_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    cut = _cutter(conduct, root, tmp_path)
    _git(other, "push", "-q", "origin", "main:refs/heads/mf/changes/0001")
    _stale(conduct, monkeypatch, *[1] * conduct["RESERVE_TRIES"])
    with pytest.raises(conduct["Stop"]) as stop:
        cut("a")
    assert stop.value.code == 2
    assert str(stop.value) == (
        f"cut: cannot run — origin holds the next {conduct['RESERVE_TRIES']} numbers"
    )
    assert conduct["_cuts"](root) == {}


def test_reserve_refused_with_no_branch_stops_cut_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    cut = _cutter(conduct, root, tmp_path)
    names = conduct["main"].__globals__
    real = names["_remote"]

    def refusing(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "push":
            return subprocess.CompletedProcess(args, 1, "", "remote: refused\n")
        return real(primary, *args, **kwargs)

    monkeypatch.setitem(names, "_remote", refusing)
    with pytest.raises(conduct["Stop"]) as stop:
        cut("a")
    assert stop.value.code == 2
    assert str(stop.value) == (
        "cut: cannot run — origin refused the reservation"
        " refs/heads/mf/changes/0001: remote: refused"
    )
    assert conduct["_cuts"](root) == {}
    assert _reserved(origin) == []


def test_reserve_missing_tracking_ref_stops_cut_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    cut = _cutter(conduct, root, tmp_path)
    _git(root, "update-ref", "-d", "refs/remotes/origin/main")
    with pytest.raises(conduct["Stop"]) as stop:
        cut("a")
    assert stop.value.code == 2
    assert str(stop.value) == "cut: cannot run — origin has no main this repo read"
    assert _reserved(origin) == []


def test_reserve_unreadable_origin_stops_cut_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    cut = _cutter(conduct, root, tmp_path)
    origin.rename(tmp_path / "origin.away")
    with pytest.raises(conduct["Stop"]) as stop:
        cut("a")
    assert stop.value.code == 2
    assert str(stop.value).startswith("conduct: cannot run — origin cannot be read: ")
    # Nothing is written before the reservation: no models file, no entry.
    assert conduct["_cuts"](root) == {}
    assert not (root / ".minions" / "cuts").exists()
    assert not (root / ".minions" / "changes" / "0001-a").exists()


def test_reserve_no_origin_pushes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    cut = _cutter(conduct, root, tmp_path)
    _no_remote(conduct, monkeypatch)
    assert cut("a") == _QUEUED.format("0001-a")


def test_reserve_unkept_origin_pushes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MF_SHIP_AGENT", "true")
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    cut = _cutter(conduct, root, tmp_path)
    _no_remote(conduct, monkeypatch)
    assert cut("a") == _QUEUED.format("0001-a")
    assert _reserved(origin) == []


def _shipped(root: Path, number: int) -> str:
    """Commit the archive folder of change `number` on main; return the tip."""
    folder = f"openspec/changes/archive/{number:04d}-a"
    _commit(root, {f"{folder}/proposal.md": ""}, f"ship {number:04d}-a")
    return _git(root, "rev-parse", "main").strip()


def _events(run: Any) -> list[str]:  # noqa: ANN401
    """Return the run log's lines, each without its time."""
    text = run.log.path.read_text().splitlines()
    return [line.split(" · ", 1)[1] for line in text[2:]]


def test_unreserve_release_push_ends_the_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    assert conduct["_reserve"](root, 1) is True
    assert conduct["_reserve"](root, 2) is True
    tip = _shipped(root, 1)
    run = conduct["Run"](root, "claude")
    assert run.push([("refs/heads/main", tip)]) is True
    # mutant: drop the call of `_unreserve` from `Run.push`
    assert _reserved(origin) == ["0002"]
    assert _git(origin, "rev-parse", "main").strip() == tip
    assert run.halts == []


@pytest.mark.slow
def test_unreserve_start_push_ends_the_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    assert conduct["_reserve"](root, 1) is True
    folder = "openspec/changes/archive/0001-a"
    _released(root, "v0.1.0", files={f"{folder}/proposal.md": ""})
    run = conduct["Run"](root, "claude")
    run.fresh = True
    assert run.push_left((0,)) is True
    assert _reserved(origin) == []
    assert _git(origin, "rev-parse", "main") == _git(root, "rev-parse", "main")


def test_unreserve_unreserved_change_logs_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    assert conduct["_reserve"](root, 2) is True
    tip = _shipped(root, 3)
    run = conduct["Run"](root, "claude")
    names = conduct["main"].__globals__
    real = names["_remote"]
    pushed: list[tuple[str, ...]] = []

    def watching(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        pushed.append(args)
        return real(primary, *args, **kwargs)

    monkeypatch.setitem(names, "_remote", watching)
    assert run.push([("refs/heads/main", tip)]) is True
    assert _reserved(origin) == ["0002"]
    assert not [args for args in pushed if any(a.startswith(":") for a in args)]
    assert not [line for line in _events(run) if line.startswith("run · sync")]


def test_unreserve_failed_push_halts_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    assert conduct["_reserve"](root, 1) is True
    tip = _shipped(root, 1)
    run = conduct["Run"](root, "claude")
    names = conduct["main"].__globals__
    real = names["_remote"]
    ref = "refs/heads/mf/changes/0001"

    def refusing(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if f":{ref}" in args:
            return subprocess.CompletedProcess(args, 1, "", "remote: refused\n")
        return real(primary, *args, **kwargs)

    monkeypatch.setitem(names, "_remote", refusing)
    assert run.push([("refs/heads/main", tip)]) is True
    assert run.halts == []
    assert _reserved(origin) == ["0001"]
    assert f"run · sync — {ref} not ended: remote: refused" in _events(run)


def test_unreserve_unreadable_origin_is_a_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    tip = _shipped(root, 1)
    origin.rename(tmp_path / "origin.away")
    (note,) = conduct["_unreserve"](root, [], tip)
    assert note.startswith("conduct: cannot run — origin cannot be read: ")


def _release_tree(
    root: Path, change: str = "0001-a", tag: str = "v0.1.0", *, built: bool = False
) -> Path:
    """Return a worktree of branch `change` whose tip is the tagged release of `tag`.

    A `built` tree holds a build commit under the release.
    """
    tree = root.parent / change
    _git(root, "worktree", "add", "-q", "-b", change, str(tree))
    if built:
        _commit(tree, {"build.txt": ""}, "build")
    _commit(tree, {"release.txt": ""}, f"chore(release): {tag}")
    _git(tree, "tag", tag)
    return tree


def _another_release(other: Path, tag: str = "v0.1.0") -> str:
    """Release `tag` on `other`'s main as a run does, push main; return the release."""
    _git(other, "switch", "-q", "-c", "release")
    _git(other, "commit", "-q", "--allow-empty", "-m", f"chore(release): {tag}")
    commit = _git(other, "rev-parse", "HEAD")
    _git(other, "switch", "-q", "main")
    _git(other, "merge", "-q", "--no-ff", "-m", "Merge the release", "release")
    _git(other, "push", "-q", "origin", "main")
    return commit


def _moved(other: Path) -> None:
    """Move origin's main with a commit of `other`'s."""
    name = f"moved-{_git(other, 'rev-parse', '--short', 'HEAD')}.txt"
    _commit(other, {name: ""}, "another line")
    _git(other, "push", "-q", "origin", "main")


def _driven(
    conduct: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    root: Path,
    tree: Path,
    stages: list[tuple[str, str]],
    stop_at: tuple[str, ...],
    finish: Callable[..., bool | None] | None = None,
    said: str = "",
    push: Callable[..., bool] | None = None,
    races: int = 0,
    halted: bool = False,
    spawn: Callable[..., list[str]] | None = None,
) -> tuple[Any, list[str], str | None]:
    """Run `advance` over scripted `stages`; return the run, its steps and its answer.

    Each step says `said`, so with none the release stops at `pre`. `push` and
    `spawn` stand in for `push_left` and the worker; `races` preloads the count.
    """
    run = conduct["Run"](root, "claude")
    run.races = {"0001-a": races} if races else {}
    if push is not None:
        run.push_left = push
    script = iter(stages)
    steps: list[str] = []
    module = conduct["Run"].advance.__globals__
    monkeypatch.setitem(module, "check", lambda *_, **__: None)
    run.stage = lambda version: next(script)
    run.planned_models = lambda change, station: ("model", None, None)
    run.workers = lambda change: {}
    run.spawn = spawn or (lambda *_, **__: [])
    run.released_by = lambda change, cwd, step, denied: steps.append(step) or said
    if finish is not None:
        run.finish_release = finish
    answer = run.advance(conduct["Version"]("0001-a", tree), stop_at)
    assert halted or run.halts == [], run.halts
    return run, steps, answer


def test_reads_origin_holds_by_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    holds = conduct["_origin_holds"]
    assert holds(root, tree, "0001-a") is False
    # Another line's tag of the same name stands on another commit.
    # mutant: hold a listed tag by its name
    _commit(other, {"other.txt": ""}, "chore(release): v0.1.0")
    _git(other, "tag", "v0.1.0")
    _git(other, "push", "-q", "origin", "v0.1.0")
    assert holds(root, tree, "0001-a") is False
    _git(other, "push", "-q", "origin", ":refs/tags/v0.1.0")
    _git(tree, "push", "-q", "origin", "v0.1.0")
    assert holds(root, tree, "0001-a") is True
    _git(tree, "push", "-q", "origin", ":refs/tags/v0.1.0")
    assert holds(root, tree, "0001-a") is False
    _git(tree, "push", "-q", "origin", "HEAD:main")
    assert holds(root, tree, "0001-a") is True
    origin.rename(tmp_path / "origin.away")
    assert holds(root, tree, "0001-a") is None


def test_reads_origin_tip_names_the_branch_or_reads_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    tip = _git(origin, "rev-parse", "main")
    url = str(origin)
    assert conduct["_origin_tip"](root, url, "main") == tip
    assert conduct["_origin_tip"](root, url, "absent") is None
    origin.rename(tmp_path / "origin.away")
    with pytest.raises(conduct["Unreachable"]):
        conduct["_origin_tip"](root, url, "main")


def test_reads_read_origin_moved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    base = _git(root, "rev-parse", "main")
    _moved(other)
    # The tag is on another commit than the tree's HEAD, so it stays.
    _git(tree, "tag", "-f", "v0.1.0", base)
    assert run.read_origin("0001-a", tree) is True
    assert _git(root, "rev-parse", "main") == _git(origin, "rev-parse", "main")
    assert _git(root, "rev-parse", "v0.1.0^{commit}") == base
    assert any(
        line.startswith("run · sync — fast-forwarded main to ") for line in _events(run)
    )
    # The tip is no ancestor of the tree's HEAD and the tag is on it: the tag goes.
    # mutant: leave the tag
    _git(tree, "tag", "-f", "v0.1.0", "HEAD")
    _moved(other)
    assert run.read_origin("0001-a", tree) is True
    assert _git(root, "tag", "--list", "v0.1.0") == ""
    assert run.halts == []
    assert run.offline is False


def test_reads_read_origin_unmoved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, _ = _line(tmp_path, monkeypatch)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    main = _git(root, "rev-parse", "main")
    # The tip is an ancestor of the tree's HEAD: its tag stays.
    # mutant: drop the tag whatever the tip
    assert run.read_origin("0001-a", tree) is False
    assert _git(root, "tag", "--list", "v0.1.0") == "v0.1.0"
    assert _git(root, "rev-parse", "main") == main
    assert run.offline is False


def test_reads_read_origin_unreadable(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    main = _git(root, "rev-parse", "main")
    _moved(other)
    origin.rename(tmp_path / "origin.away")
    assert run.read_origin("0001-a", tree) is None
    assert run.offline is True
    assert _git(root, "rev-parse", "main") == main
    assert _git(root, "tag", "--list", "v0.1.0") == "v0.1.0"
    assert any(line.startswith("run · push — waiting: ") for line in _events(run))


def test_reads_read_origin_no_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    run = conduct["Run"](root, "claude")
    _no_remote(conduct, monkeypatch)
    assert run.read_origin("0001-a") is False
    assert run.offline is False


def test_reads_one_sends_a_moved_main_to_integrate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    _moved(other)
    stages = [("release", "clean"), ("integrate", "behind")]
    _, steps, answer = _driven(conduct, monkeypatch, root, tree, stages, ("integrate",))
    # mutant: leave the read out of `advance`
    assert (steps, answer) == ([], "integrate")
    assert _git(root, "rev-parse", "main") == _git(origin, "rev-parse", "main")
    # Origin read and unmoved, the release runs on to `pre`.
    _, steps, answer = _driven(conduct, monkeypatch, root, tree, [("release", "x")], ())
    assert (steps, answer) == (["pre"], None)


def test_reads_two_clears_the_tag_first(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    steps: list[str] = []
    run.released_by = lambda change, cwd, step, denied: steps.append(step) or "said"
    # Another line released v0.1.0 first: its tag is made at its commit, ours gone.
    # mutant: read origin before the tag goes
    release = _another_release(other)
    assert run.finish_release("0001-a", tree, []) is None
    assert _git(root, "rev-parse", "v0.1.0^{commit}") == release
    assert steps == ["finish"]


def test_reads_two_unreadable_after_the_tag_goes_is_a_lost_race(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    steps: list[str] = []
    run.released_by = lambda change, cwd, step, denied: steps.append(step) or "said"
    _another_release(other)

    def down(*args: object, **kwargs: object) -> None:
        raise conduct["Unreachable"](1, "origin down")

    monkeypatch.setitem(conduct["main"].__globals__, "_unpushed", down)
    # mutant: take a failed second read as no move
    assert run.finish_release("0001-a", tree, []) is None
    assert steps == ["finish"]


@pytest.mark.slow
def test_reads_two_skips_merge_when_origin_moved(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root)
    run = conduct["Run"](root, "claude")
    steps: list[str] = []
    failing: set[str] = set()

    def released_by(change: str, cwd: Path, step: str, denied: list[str]) -> str | None:
        steps.append(step)
        return None if step in failing else "said"

    run.released_by = released_by
    assert run.finish_release("0001-a", tree, []) is True
    assert steps == ["finish", "merge"]
    # A failed finish reads no origin: nothing moves.
    steps.clear()
    failing.add("finish")
    _moved(other)
    main = _git(root, "rev-parse", "main")
    assert run.finish_release("0001-a", tree, []) is False
    assert steps == ["finish"]
    assert _git(root, "rev-parse", "main") == main
    # Origin moved since the gate: no merge.
    steps.clear()
    failing.clear()
    # mutant: merge whether or not the read moved main
    assert run.finish_release("0001-a", tree, []) is None
    assert steps == ["finish"]
    # `advance` counts that as a lost race and reads its stage again.
    stages = [("release", "clean"), ("integrate", "behind")]
    lost, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        stages,
        ("integrate",),
        finish=lambda change, cwd, denied: None,
        said="said",
    )
    assert (lost.races, answer) == ({"0001-a": 1}, "integrate")
    # A failed step is no lost race: the version halts as before.
    failed, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        [("release", "clean")],
        (),
        finish=lambda change, cwd, denied: False,
        said="said",
    )
    assert (failed.races, answer) == ({}, None)


@pytest.mark.slow
def test_anothers_tag_pre_leaves_it(repo: Repo) -> None:  # noqa: F811
    head = _cut_release(repo)
    _release_moved(repo)
    # The tag names a commit main holds: another line's release.
    repo.git("tag", "-f", "v0.2.0", "main")
    main = repo.git("rev-parse", "main").strip()
    code, lines = repo.pre(*FREE)
    assert (code, lines[-1]) == (0, "release: drop — v0.2.0 and its commit")
    assert repo.head == head
    # mutant: delete the tag with the tip
    assert repo.git("rev-parse", "v0.2.0^{commit}").strip() == main
    assert not (repo.run_folder / "release.pre").exists()


def test_anothers_tag_tip_reads_release(tmp_path: Path) -> None:
    conduct = _conduct()
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    tip = conduct["_release_tip"]
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    # A tag on a commit main holds, main moved past the tip: pre drops it.
    # mutant: read it as tagged on another commit
    _git(tree, "tag", "v0.1.0", "main")
    assert tip(root, tree, "0001-todo", "v0.1.0") == (
        "release",
        "v0.1.0 is tagged; main moved: release.py pre drops it",
    )
    # Pre may not drop it without its mark; the hand recovery leaves main's tag be.
    # mutant: tell the person to delete a tag main holds
    mark = root / ".minions" / "changes" / "0001-todo" / "release.pre"
    kept = mark.read_text()
    mark.unlink()
    stage, said = tip(root, tree, "0001-todo", "v0.1.0")
    assert stage == "released"
    assert "git tag -d" not in said
    mark.write_text(kept)
    # A tag on a commit main does not hold is a person's.
    _git(tree, "tag", "-f", "v0.1.0", "HEAD~1")
    assert tip(root, tree, "0001-todo", "v0.1.0") == (
        "released",
        "v0.1.0 is tagged on another commit: a person reads this tip",
    )


_LOST = "run · sync — lost the race — v0.1.0 dropped, back to integrate"


def _lost(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, moved: bool = True
) -> tuple[dict[str, Any], Path, Path, Path, str, Any]:
    """Return a run that merged `0001-a`'s release and, when `moved`, lost the push.

    Another line released `v0.1.0` on origin first. The run's `racing` names the change.
    """
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    tree = _release_tree(root, built=True)
    head = _git(tree, "rev-parse", "HEAD~1").strip()
    conduct["_record_release"](root, "0001-a", head)
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge the release", "0001-a")
    release = _another_release(other) if moved else ""
    run = conduct["Run"](root, "claude")
    run.racing = "0001-a"
    return conduct, root, origin, tree, release, run


@pytest.mark.slow
def test_lost_race_resets_one_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin, tree, release, run = _lost(tmp_path, monkeypatch)
    with pytest.raises(conduct["Raced"]):
        run.push_left((0,))
    # mutant: leave main where the run merged it
    assert _git(root, "rev-parse", "main") == _git(origin, "rev-parse", "main")
    assert _git(root, "rev-parse", "v0.1.0^{commit}").strip() == release
    assert _LOST in _events(run)
    assert run.races == {"0001-a": 1}
    assert run.halts == []
    # `advance` goes back to the stage it reads, and `racing` ends with the push.
    seen: list[str | None] = []

    def raced(tries: tuple[int, ...]) -> bool:
        seen.append(run.racing)
        raise conduct["Raced"]

    stages = [("release", "clean"), ("integrate", "behind")]
    again, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        stages,
        ("integrate",),
        finish=lambda change, cwd, denied: True,
        said="said",
        push=raced,
    )
    assert (answer, seen, again.racing) == ("integrate", ["0001-a"], None)
    # A release that lands clears its lost races.
    # mutant: leave the count when the release lands
    released, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        [("release", "clean")],
        (),
        finish=lambda change, cwd, denied: True,
        said="said",
        push=lambda tries: True,
        races=2,
    )
    assert (answer, released.races, released.released) == (None, {}, ["v0.1.0"])


@pytest.mark.parametrize(
    "case",
    ["unmoved", "second-commit", "dirty-primary", "dirty-tree", "other-branch"]
    + ["tree-moved"],
)
def test_lost_race_leaves_a_longer_divergence_to_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    _, root, origin, tree, _, run = _lost(
        tmp_path, monkeypatch, moved=case != "unmoved"
    )
    if case == "second-commit":
        _commit(root, {"after.txt": ""}, "after the release")
    if case == "dirty-primary":
        (root / "stray.txt").write_text("x\n")
    if case == "dirty-tree":
        (tree / "stray.txt").write_text("x\n")
    if case == "other-branch":
        _git(root, "switch", "-q", "-c", "side")
    if case == "tree-moved":
        _commit(tree, {"later.txt": ""}, "after the merge")
    main = _git(root, "rev-parse", "main")
    # mutant: reset whatever the guards say
    assert run.recover("0001-a", str(origin)) is False
    assert _git(root, "rev-parse", "main") == main
    assert _git(root, "tag", "--list", "v0.1.0").strip() == "v0.1.0"
    assert run.races == {}
    if case == "second-commit":
        # The refused push halts the run, as before.
        assert run.push_left((0,)) is False
        assert run.halts[-1][0] == "run"


def test_lost_race_leaves_an_ignored_file_origin_tracks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, root, origin, _, _, run = _lost(tmp_path, monkeypatch)
    other = tmp_path / "other"
    _commit(other, {"local.env": "theirs\n"}, "track the template")
    _git(other, "push", "-q", "origin", "main")
    (root / ".git" / "info" / "exclude").write_text("local.env\n")
    (root / "local.env").write_text("mine\n")
    main = _git(root, "rev-parse", "main")
    # mutant: reset over an ignored file origin's commits track
    assert run.recover("0001-a", str(origin)) is False
    assert (root / "local.env").read_text() == "mine\n"
    assert _git(root, "rev-parse", "main") == main
    assert run.races == {}


def test_lost_race_unreadable_origin_at_recover_waits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, _, _, _, run = _lost(tmp_path, monkeypatch)
    main = _git(root, "rev-parse", "main")

    def down(*args: object, **kwargs: object) -> None:
        raise conduct["Unreachable"](1, "origin down")

    monkeypatch.setitem(type(run).recover.__globals__, "_origin_tip", down)
    # mutant: let the failed read halt the version
    assert run.push([("refs/heads/main", main)]) is None
    assert run.halts == []
    assert _git(root, "rev-parse", "main") == main


@pytest.mark.slow
def test_lost_race_halts_the_version_at_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, _, _, _, _, run = _lost(tmp_path, monkeypatch)
    run.races = {"0001-a": conduct["RACES"] - 1}
    # mutant: count a race and never stop
    with pytest.raises(conduct["Stop"]) as stopped:
        run.push_left((0,))
    assert str(stopped.value) == (
        "lost the race 3 times in a row — v0.1.0: a person reads the version"
    )
    assert run.races == {"0001-a": 3}


@pytest.mark.slow
def test_lost_race_at_the_second_read_counts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, _, tree, _, _ = _lost(tmp_path, monkeypatch, moved=False)
    stages = [("release", "clean")] * 3
    run, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        stages,
        (),
        finish=lambda change, cwd, denied: None,
        said="said",
        halted=True,
    )
    # mutant: leave the second read's loss out of the limit
    assert answer is None
    assert run.halts == [
        (
            "0001-a",
            "lost the race 3 times in a row — v0.1.0: a person reads the version",
        )
    ]


@pytest.mark.slow
def test_lost_race_refused_release_push_halts_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin, tree, _, _ = _lost(tmp_path, monkeypatch, moved=False)
    hook = origin / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    main = _git(root, "rev-parse", "main")
    # Origin's tip is an ancestor of local main, so `recover` has nothing to reset.
    run, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree,
        [("release", "clean")],
        (),
        finish=lambda change, cwd, denied: True,
        said="said",
        halted=True,
    )
    # mutant: carry on to the check after a push that halted the run
    assert answer is None
    assert [halt[0] for halt in run.halts] == ["run"]
    assert run.halts[0][1].startswith("git push origin main failed")
    assert run.released == []
    assert run.races == {}
    assert _git(root, "rev-parse", "main") == main


def _stands(root: Path) -> tuple[str, str]:
    """Return where local main stands and the tags of `root`."""
    return _git(root, "rev-parse", "main"), _git(root, "tag", "--list")


def test_lost_race_recover_with_no_worktree_returns_false(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, root, origin, _, _, run = _lost(tmp_path, monkeypatch)
    before = _stands(root)
    # mutant: reset a change no worktree holds
    assert run.recover("0009-none", str(origin)) is False
    assert _stands(root) == before
    assert run.races == {}


def test_lost_race_recover_with_unreadable_origin_returns_false(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, root, origin, _, _, run = _lost(tmp_path, monkeypatch)
    before = _stands(root)
    # Origin judges a branch it does not list, so `_origin_tip` reads none.
    module = type(run).recover.__globals__
    monkeypatch.setitem(module, "_push_default", lambda primary, url: "gone")
    # mutant: reset to a tip origin does not list
    assert run.recover("0001-a", str(origin)) is False
    assert _stands(root) == before
    assert run.races == {}


def _built(root: Path, change: str) -> Path:
    """Return a worktree of branch `change` holding one build commit."""
    tree = root.parent / change
    _git(root, "worktree", "add", "-q", "-b", change, str(tree))
    _commit(tree, {f"build-{change}.txt": ""}, f"build {change}")
    return tree


def _folded(tree: Path, change: str, tag: str) -> str:
    """Commit and tag `change`'s release as `tag`, archiving it; return the commit."""
    files = {
        f"openspec/changes/archive/{change}/proposal.md": "",
        f"release-{change}.txt": tag,
    }
    _commit(tree, files, f"chore(release): {tag}")
    _git(tree, "tag", tag)
    return _git(tree, "rev-parse", "HEAD")


@pytest.mark.slow
def test_race_two_lines_cut_and_release(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct, root, origin = _line(tmp_path, monkeypatch)
    other = _another(tmp_path, origin)
    conduct["_keep_origin"](other)
    cut_a = _cutter(conduct, root, tmp_path)
    cut_b = _cutter(conduct, other, tmp_path)
    # Each line takes a number of its own; B read 1 before A reserved it.
    assert cut_a("a") == _QUEUED.format("0001-a")
    _stale(conduct, monkeypatch, 1)
    assert cut_b("b") == _QUEUED.format("0002-b")
    assert _reserved(origin) == ["0001", "0002"]
    tree_a = _built(root, "0001-a")
    tree_b = _built(other, "0002-b")
    run_b = conduct["Run"](other, "claude")
    released: list[str] = []

    def release_b() -> None:
        """Release B as `v0.1.0` and push it, the end of its number with it."""
        released.append(_folded(tree_b, "0002-b", "v0.1.0"))
        _git(other, "merge", "-q", "--no-ff", "-m", "Merge branch '0002-b'", "0002-b")
        tip = _git(other, "rev-parse", "main")
        assert run_b.push([("refs/heads/main", tip)]) is True
        assert _reserved(origin) == ["0001"]

    def finish(change: str, cwd: Path, denied: list[str]) -> bool:
        """Merge A's release; B pushes its own after A's last read of origin."""
        _git(root, "merge", "-q", "--no-ff", "-m", f"Merge branch '{change}'", change)
        if not released:
            release_b()
        return True

    tags = iter(["v0.1.0", "v0.2.0"])

    def spawn(change: str, stage: str, *_: object, **__: object) -> list[str]:
        """Fold A's release, or merge main into A's branch for the integrate."""
        if stage == "release":
            _folded(tree_a, change, next(tags))
        else:
            _git(tree_a, "merge", "-q", "--no-edit", "main")
        return []

    stages = [("release", "clean"), ("integrate", "behind"), ("release", "clean")]
    run, _, answer = _driven(
        conduct,
        monkeypatch,
        root,
        tree_a,
        stages,
        (),
        finish=finish,
        said="said",
        spawn=spawn,
    )
    # mutant: leave the lost race to halt the run
    assert (answer, run.halts, run.released) == (None, [], ["v0.2.0"])
    assert _LOST in _events(run)
    # Origin holds B's release first and A's after it; no reservation is left.
    subjects = _git(origin, "log", "--first-parent", "--format=%s", "main")
    assert subjects.splitlines()[:2] == [
        "Merge branch '0001-a'",
        "Merge branch '0002-b'",
    ]
    assert _git(root, "rev-parse", "main") == _git(origin, "rev-parse", "main")
    assert _git(root, "rev-parse", "v0.1.0^{commit}") == released[0]
    assert _git(root, "rev-parse", "v0.2.0^{commit}") == _git(
        origin, "rev-parse", "main^2"
    )
    assert _reserved(origin) == []
