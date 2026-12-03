"""Pin `_foreign_commit`, `_local_releases`, `_fetch_default`, `_unpushed`, `_run_dir`.

Each case runs over a scratch primary with a bare `origin`; none judges it.
"""

import os
import subprocess
from pathlib import Path
from typing import Any

import pytest
from mflib import layout
from test_conduct import (
    _commit,
    _conduct,
    _git,
    _primary,
    _released,
    _with_origin,
    fake,  # noqa: F401  (a fixture)
)


def _sha(root: Path, rev: str) -> str:
    return _git(root, "rev-parse", rev).strip()


def _world(tmp_path: Path) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary whose `origin` is kept, and that bare repo."""
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    return conduct, root, origin


def _push(root: Path) -> str:
    _git(root, "push", "-q", "origin", "main", "--tags")
    return _sha(root, "origin/main")


def _pack(root: Path) -> None:
    """Move every ref to packed-refs, whose lookups are case-sensitive on any disk."""
    _git(root, "pack-refs", "--all")


# --- _foreign_commit ----------------------------------------------------------------


@pytest.mark.slow
def test_foreign_commit_reads_the_given_tip_and_the_given_tags(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    base = _sha(root, "main")
    _released(root, "v0.1.0")
    first = _sha(root, "main")
    _released(root, "v0.2.0")
    second = _sha(root, "main")
    foreign = conduct["_foreign_commit"]
    # pins 2392, 2393, 2399
    assert foreign(root, base, "main") == [second, first]
    assert foreign(root, base, "main", first) == [first]
    tags = conduct["_release_tags"](root)
    assert foreign(root, base, "main", None, tags) == [second, first]
    with pytest.raises(conduct["Stop"], match="no run's release") as stop:
        foreign(root, base, "main", None, {})
    assert stop.value.code == 1
    assert str(stop.value).endswith(" then git push origin main")
    assert foreign(root, second, "main") == []
    # the base is resolved by name [2391 equivalent: the output is stripped already]
    assert foreign(root, "main~1", "main") == [second]


@pytest.mark.slow
def test_foreign_commit_refuses_a_forged_release_on_a_landed_head(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    _released(root, "v0.1.0")
    head = _sha(root, "main^2^")
    landed = _push(root)
    _git(root, "switch", "-q", "-c", "forged", head)
    _git(root, "commit", "-q", "--allow-empty", "-m", "chore(release): v9.9.9")
    _git(root, "tag", "-a", "-m", "v9.9.9", "v9.9.9")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'forged'", "forged")
    # [2397] the recorded head is an ancestor of the base, so it is no live head
    assert head in conduct["_ledger_heads"](root)
    with pytest.raises(conduct["Stop"], match="no run's release"):
        conduct["_foreign_commit"](root, landed, "main")


@pytest.mark.slow
def test_no_release_names_a_tag_by_name_and_a_commit_by_the_branch(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, _root, _ = _world(tmp_path)
    tag = conduct["_no_release"]("main", "v0.45.0")
    assert str(tag).endswith("then git push origin v0.45.0")
    assert str(conduct["_no_release"]("main", "abc1234")).endswith(
        "then git push origin main"
    )
    # [2374] a name that only starts like a tag is no tag: the branch is pushed
    assert str(conduct["_no_release"]("main", "v0.45.0x")).endswith(
        "then git push origin main"
    )


# --- the ledger's bad entries, through each default `on_bad` ---------------------


@pytest.mark.slow
def test_a_bad_ledger_entry_is_said_on_stderr_by_default(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct, root, _ = _world(tmp_path)
    base = _push(root)
    _released(root, "v0.1.0")
    conduct["_record_release"](root, "badone", "zzz")
    said = "conduct: ledger — badone is no commit id: skipped\n"
    capsys.readouterr()
    conduct["_foreign_commit"](root, base, "main")  # [2385]
    assert capsys.readouterr().err == said
    conduct["_local_releases"](root, base, "main")  # [2415]
    assert capsys.readouterr().err == said
    conduct["_unpushed"](root, first_read=True)  # [2462]
    assert capsys.readouterr().err == said
    seen: list[str] = []
    conduct["_unpushed"](root, first_read=True, on_bad=seen.append)
    assert seen == ["badone"]
    assert capsys.readouterr().err == ""


# --- _local_releases ----------------------------------------------------------------


@pytest.mark.slow
def test_local_releases_names_the_branch_and_the_tags_past_the_base(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    _released(root, "v0.1.0")
    base = _push(root)
    local = conduct["_local_releases"]
    assert local(root, base, "main") == []
    _released(root, "v0.2.0")
    assert local(root, base, "main") == ["main", "v0.2.0"]  # [2413] [2424]
    assert local(root, base, "main", True) == ["main", "v0.2.0"]
    assert local(root, base, "main", False) == ["main"]  # [2425]
    assert local(root, base, "main", push_tags=False) == ["main"]
    # [2422] `on_bad` is handed on to the commit read
    conduct["_record_release"](root, "badone", "zzz")
    seen: list[str] = []
    assert local(root, base, "main", on_bad=seen.append) == ["main", "v0.2.0"]
    assert seen == ["badone"]


# --- _fetch_default, through `_unpushed(start=True)` -----------------------------


class Start:
    """A primary behind an `origin` another clone moves."""

    def __init__(self, tmp_path: Path) -> None:
        self.conduct, self.root, self.origin = _world(tmp_path)
        self.other = tmp_path / "other"
        _git(tmp_path, "clone", "-q", str(self.origin), str(self.other))

    def moved(self, name: str) -> str:
        _commit(self.other, {name: "x\n"}, f"origin takes {name}")
        _git(self.other, "push", "-q", "origin", "main")
        return _sha(self.other, "main")

    def start(self) -> list[str]:
        _pack(self.root)
        notes: list[str] = []
        self.conduct["_unpushed"](self.root, first_read=True, start=True, notes=notes)
        return notes

    def main(self) -> str:
        return _sha(self.root, "main")

    def tracking(self) -> str:
        return _sha(self.root, "refs/remotes/origin/main")


@pytest.mark.slow
def test_a_start_fetches_notes_and_fast_forwards(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    run = Start(tmp_path)
    tip = run.moved("theirs.txt")
    # pins 2436, 2440, 2441, 2442, 2447, 2449, 2451, 2452
    assert run.start() == [
        f"fetched main {tip[:7]}",
        f"fast-forwarded main to {tip[:7]}",
    ]
    assert run.main() == tip
    assert run.tracking() == tip
    assert (run.root / "theirs.txt").read_text() == "x\n"
    # behind, the objects held: fast-forwarded alone, the tracking ref follows
    tip = run.moved("held.txt")
    _git(run.root, "fetch", "-q", "origin")
    _git(run.root, "update-ref", "refs/remotes/origin/main", run.main())
    assert run.start() == [f"fast-forwarded main to {tip[:7]}"]
    assert run.tracking() == tip
    # equal: nothing, the tracking ref still set to the base
    _git(run.root, "update-ref", "refs/remotes/origin/main", run.main() + "~1")
    assert run.start() == []
    assert run.tracking() == tip


@pytest.mark.slow
def test_a_start_fetches_the_branch_not_a_tag_of_its_name(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    run = Start(tmp_path)
    older = run.main()
    tip = run.moved("theirs.txt")
    _git(run.other, "tag", "main", older)
    _git(run.other, "push", "-q", "origin", "refs/tags/main")
    # [2441] a bare `main` names the tag first
    assert run.start() == [
        f"fetched main {tip[:7]}",
        f"fast-forwarded main to {tip[:7]}",
    ]
    assert run.main() == tip


@pytest.mark.slow
def test_a_start_fetches_no_tags(tmp_path: Path, fake: Any) -> None:  # noqa: F811, ANN401
    run = Start(tmp_path)
    run.moved("theirs.txt")
    _git(run.other, "tag", "-a", "-m", "v0.7.0", "v0.7.0")
    _git(run.other, "push", "-q", "origin", "v0.7.0")
    run.start()
    assert _git(run.root, "tag", "-l") == ""  # [2440]


@pytest.mark.slow
def test_a_start_fetches_with_the_push_timeout_and_keeps_its_scratch(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = Start(tmp_path)
    module = run.conduct["main"].__globals__
    remote = module["_remote"]
    seen: list[dict[str, Any]] = []

    def watching(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "fetch":
            seen.append(kwargs)
        return remote(primary, *args, **kwargs)

    run.moved("theirs.txt")
    monkeypatch.setitem(module, "_remote", watching)
    run.start()
    assert seen == [{"timeout": module["PUSH_TIMEOUT"], "keep": True}]  # [2442]


@pytest.mark.slow
def test_a_first_read_with_no_url_goes_on_from_the_tracking_ref(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conduct, root, _ = _world(tmp_path)
    _push(root)
    _released(root, "v0.1.0")
    tip = _sha(root, "main")
    _pack(root)
    module = conduct["main"].__globals__
    monkeypatch.setitem(module, "_read_url", lambda primary, first_read: None)
    # [2474] [2480] a first read with no readable url takes the default as it is
    # and reads no origin, so no listing is there to fail
    assert conduct["_unpushed"](root, first_read=True) == [("refs/heads/main", tip)]


@pytest.mark.slow
def test_a_refused_fetch_is_unreachable_and_moves_nothing(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = Start(tmp_path)
    module = run.conduct["main"].__globals__
    remote = module["_remote"]

    def refused(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "fetch":
            return subprocess.CompletedProcess(args, 128, "", "fatal: origin is down\n")
        return remote(primary, *args, **kwargs)

    before = run.main()
    tip = run.moved("down.txt")
    monkeypatch.setitem(module, "_remote", refused)
    with pytest.raises(
        run.conduct["Unreachable"], match="fatal: origin is down"
    ) as stop:
        run.start()  # [2445] [2446]
    assert stop.value.code == 1
    assert run.main() == before
    assert _git(run.root, "tag", "-l") == ""
    monkeypatch.setitem(module, "_remote", remote)
    assert run.start()[0] == f"fetched main {tip[:7]}"


@pytest.mark.slow
def test_unpushed_starts_nothing_by_default_and_takes_no_notes(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    run = Start(tmp_path)
    before = run.main()
    tip = run.moved("theirs.txt")
    # [2459] no `start`: nothing is fetched, the lacking base halts
    with pytest.raises(
        run.conduct["Stop"],
        match=f"origin's main is at {tip[:7]}, which this repo lacks: a person fetches",
    ):
        run.conduct["_unpushed"](run.root, first_read=True)
    assert run.main() == before
    assert _git(run.root, "tag", "-l") == ""
    # [2469] `notes` omitted with `start`: the call still runs
    assert run.conduct["_unpushed"](run.root, first_read=True, start=True) == []
    assert run.main() == tip


@pytest.mark.slow
def test_a_start_is_read_only_when_it_is_no_first_read(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    run = Start(tmp_path)
    before = run.main()
    _tip = run.moved("theirs.txt")
    with pytest.raises(run.conduct["Stop"], match="which this repo lacks"):
        run.conduct["_unpushed"](run.root, start=True)  # [2498]
    assert run.main() == before


# --- _unpushed -------------------------------------------------------------------


@pytest.mark.slow
def test_unpushed_names_the_branch_and_each_tag_to_push(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    base = _push(root)
    _released(root, "v0.1.0")
    tip = _sha(root, "main")
    tag = _sha(root, "refs/tags/v0.1.0")
    _pack(root)
    both = [("refs/heads/main", tip), ("refs/tags/v0.1.0", tag)]
    assert conduct["_unpushed"](root, first_read=True) == both  # [2458] [2511]
    assert conduct["_unpushed"](root, first_read=True, push_tags=False) == both[:1]
    assert conduct["_unpushed"](root) == both
    _push(root)
    assert conduct["_unpushed"](root, first_read=True) == []
    assert base != tip


@pytest.mark.slow
def test_first_read_keeps_the_base_and_closes_the_landed_releases_alone(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    _released(root, "v0.1.0")
    base = _push(root)
    assert len(conduct["_ledger_heads"](root)) == 1
    assert conduct["_offline_base"](root) is None
    conduct["_unpushed"](root)  # [2506]
    assert len(conduct["_ledger_heads"](root)) == 1
    assert conduct["_offline_base"](root) is None
    conduct["_unpushed"](root, first_read=True)
    assert conduct["_ledger_heads"](root) == set()
    assert conduct["_offline_base"](root) == base


@pytest.mark.slow
def test_a_start_makes_the_tags_origin_holds_and_a_plain_read_does_not(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, _ = _world(tmp_path)
    _released(root, "v0.1.0")
    _released(root, "v0.2.0")
    _push(root)
    _git(root, "tag", "-d", "v0.1.0")
    notes: list[str] = []
    conduct["_unpushed"](root, first_read=True, notes=notes)
    assert notes == []
    assert not _git(root, "tag", "-l", "v0.1.0")
    conduct["_unpushed"](
        root, first_read=True, start=True, notes=notes
    )  # [2509] [2510]
    assert notes == ["made v0.1.0"]
    assert _git(root, "tag", "-l", "v0.1.0").strip() == "v0.1.0"


@pytest.mark.slow
def test_origin_with_no_default_halts_naming_it(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
) -> None:
    conduct, root, origin = _world(tmp_path)
    tip = _sha(root, "main")
    _git(origin, "update-ref", "refs/heads/other", tip)
    _git(origin, "update-ref", "-d", "refs/heads/main")
    with pytest.raises(conduct["Stop"]) as stop:  # [2494] [2495] [2496]
        conduct["_unpushed"](root)
    assert stop.value.code == 1
    assert (
        str(stop.value)
        == "conduct: halt — origin has no main: a person pushes it first"
    )


@pytest.mark.slow
def test_unpushed_with_origin_down(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conduct, root, origin = _world(tmp_path)
    _push(root)
    _released(root, "v0.1.0")
    tip = _sha(root, "main")
    _pack(root)
    away = tmp_path / "origin.away"
    origin.rename(away)
    # a plain read: the base is the tracking ref [2482] [2486]
    assert conduct["_unpushed"](root) == [("refs/heads/main", tip)]
    assert conduct["_unpushed"](root, push_tags=False) == [("refs/heads/main", tip)]
    _git(root, "update-ref", "-d", "refs/remotes/origin/main")
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_unpushed"](root)
    assert str(stop.value) == "conduct: halt — origin has no main: push it by hand"
    assert stop.value.code == 1
    # a first read has no such way round
    with pytest.raises(conduct["Unreachable"]):
        conduct["_unpushed"](root, first_read=True)


@pytest.mark.slow
def test_a_first_read_whose_listing_fails_is_unreachable(
    tmp_path: Path,
    fake: Any,  # noqa: F811, ANN401
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    conduct, root, _ = _world(tmp_path)
    _push(root)
    _released(root, "v0.1.0")
    module = conduct["main"].__globals__
    remote = module["_remote"]

    def listing_fails(primary: Path, *args: str, **kwargs: Any) -> Any:  # noqa: ANN401
        if args[0] == "ls-remote" and "--heads" in args:
            return subprocess.CompletedProcess(args, 128, "", "fatal: hung up\n")
        return remote(primary, *args, **kwargs)

    monkeypatch.setitem(module, "_remote", listing_fails)
    with pytest.raises(conduct["Unreachable"], match="fatal: hung up") as stop:
        conduct["_unpushed"](root, first_read=True)  # [2481]
    assert stop.value.code == 1
    # a plain read goes on from the tracking ref
    assert conduct["_unpushed"](root)[0][0] == "refs/heads/main"


# --- _run_dir -------------------------------------------------------------------


def test_run_dir_is_the_primarys_run_folder(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    halt = "conduct: halt — .minions is a link or no folder"
    minions = layout.run_dir(root)
    assert minions == root / ".minions"
    # none: the primary itself is a folder, and is not what is read [3533]
    assert not os.path.lexists(minions)
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_run_dir"](root)
    assert (stop.value.code, str(stop.value)) == (
        1,
        halt,
    )  # [3536] [3537] [3538] [3539]
    # a folder
    minions.mkdir()
    assert conduct["_run_dir"](root) == minions  # [3540]
    # a link to a folder, and a dangling one
    minions.rmdir()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    minions.symlink_to(elsewhere)
    with pytest.raises(conduct["Stop"]) as stop:  # [3535]
        conduct["_run_dir"](root)
    assert (stop.value.code, str(stop.value)) == (1, halt)
    minions.unlink()
    minions.symlink_to(tmp_path / "nowhere")
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_run_dir"](root)
    assert str(stop.value) == halt
    # a file
    minions.unlink()
    minions.write_text("x")
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_run_dir"](root)
    assert str(stop.value) == halt
