"""The bundled integration script: the queue, the CHANGELOG, decision ids, the delta.

Real git in a scratch repository with linked worktrees and real merges.
Why: 0037-serial-integration design D2.
"""

import os
import runpy
import shlex
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from old_layout import ENTRIES, LOG, ROLES, plant

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-integrate" / "scripts" / "integrate.py"


def _git(root: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=check,
    ).stdout.strip()


def _commit(root: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", message)


def _primary(tmp_path: Path, files: dict[str, str]) -> Path:
    """Return a primary checkout on `main` holding `files`."""
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _commit(root, {".gitignore": ".minions/\n", **files}, "base")
    return root


def _version(root: Path, change: str, ticked: bool = True) -> Path:
    """Cut `change` on a branch of that name, in a linked worktree; return it."""
    tree = root.parent / change
    _git(root, "worktree", "add", "-q", "-b", change, str(tree))
    box = "x" if ticked else " "
    folder = f"openspec/changes/{change}"
    files = {
        f"{folder}/proposal.md": "---\nbump: minor\n---\n",
        f"{folder}/tasks.md": f"## Progress\n\n- [{box}] 1 — One\n",
    }
    _commit(tree, files, f"cut {change}")
    return tree


def _run(cwd: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(_SCRIPT), *args], cwd=cwd, capture_output=True, text=True
    )


@pytest.mark.slow
def test_a_hand_run_station_halts_on_an_old_layout(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    _version(root, "0001-todo")
    old = root / ".minions" / "findings" / "0001-todo_review.md"
    old.parent.mkdir(parents=True)
    # A stray the move leaves is no old layout.
    (old.parent / "0001-todo_review.run1.md").write_text("x\n")
    assert _run(root, "next", "0001-todo").returncode == 0

    old.write_text("---\nverdict: clean\n---\n")
    result = _run(root, "next", "0001-todo")
    assert (result.returncode, result.stdout) == (
        2,
        "next: cannot run — .minions/findings/0001-todo_review.md is the old layout:"
        " /mf-ship moves it\n",
    )
    assert not (root / ".minions" / "changes").exists()
    # A change folder's old findings name halts the same.
    old.unlink()
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "security.md").write_text("---\nverdict: clean\n---\n")
    result = _run(root, "next", "0001-todo")
    assert (result.returncode, result.stdout) == (
        2,
        "next: cannot run — .minions/changes/0001-todo/security.md is the old layout:"
        " /mf-ship moves it\n",
    )
    # An id of other than four digits halts the same, never reads as ready.
    _version(root, "1-x")
    plant(root / ".minions", "1-x", "findings/{}_security.md")
    result = _run(root, "next", "1-x")
    assert (result.returncode, result.stdout) == (
        2,
        "next: cannot run — .minions/findings/1-x_security.md is the old layout:"
        " /mf-ship moves it\n",
    )


@pytest.mark.slow
def test_integrate_halts_on_each_old_entry_alone(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    _version(root, "0001-todo")
    for old in {**ENTRIES, **ROLES, **LOG}:
        planted = plant(root / ".minions", "0001-todo", old)
        result = _run(root, "next", "0001-todo")
        assert (result.returncode, result.stdout) == (
            2,
            f"next: cannot run — .minions/{old.format('0001-todo')} is the old layout:"
            " /mf-ship moves it\n",
        ), old
        planted.unlink()


def test_a_halt_names_the_first_sorted_path(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    _version(root, "0001-todo")
    for old in ("build/{}.done", "findings/{}_review.md"):
        plant(root / ".minions", "0001-todo", old)

    result = _run(root, "next", "0001-todo")

    assert (result.returncode, result.stdout) == (
        2,
        "next: cannot run — .minions/build/0001-todo.done is the old layout:"
        " /mf-ship moves it\n",
    )


def test_next_names_no_version_whose_id_has_an_empty_word(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    _version(root, "0001-a-")

    result = _run(root, "next", "0001-a-")

    assert (result.returncode, result.stdout) == (1, "next: 0001-a- · not open\n")


@pytest.mark.slow
def test_next_picks_the_named_or_the_lowest_ready_id(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    # `0010` sorts before `009` as text: the queue is the change id's number.
    later = _version(root, "0010-later")
    early = _version(root, "009-early", ticked=False)
    stray = root.parent / "7-fix-login"
    _git(root, "worktree", "add", "-q", "-b", "7-fix-login", str(stray))
    _commit(stray, {"login.txt": "x\n"}, "not a version")
    _git(root, "worktree", "remove", str(stray))

    result = _run(root, "next")
    assert result.returncode == 0
    assert result.stdout.startswith("next: 0010-later · ")
    assert result.stdout.endswith(" · ready\n")

    forged = tmp_path / "zz-forged"
    forged.mkdir()
    entry = root / ".git" / "worktrees" / "zz-forged"
    entry.mkdir()
    (entry / "HEAD").write_text("ref: refs/heads/0010-later\n")
    (entry / "commondir").write_text("../..\n")
    (entry / "gitdir").write_text(f"{forged}/.git\n")
    assert f"worktree {forged.resolve()}\n" in _git(
        root, "worktree", "list", "--porcelain"
    )
    result = _run(root, "next", "0010-later")
    assert f" · {later.resolve()} · " in result.stdout
    (forged / ".git").mkdir()
    assert f" · {later.resolve()} · " in _run(root, "next", "0010-later").stdout
    (forged / ".git").rmdir()
    (forged / ".git").write_text(f"gitdir: {tmp_path}/other/.git/worktrees/x\n")
    assert f" · {later.resolve()} · " in _run(root, "next", "0010-later").stdout

    pointer = later / ".git"
    absolute = pointer.read_text()
    pointer.write_text("gitdir: ../main/.git/worktrees/0010-later\n")
    assert f" · {later.resolve()} · " in _run(root, "next", "0010-later").stdout
    pointer.write_text(absolute)

    result = _run(root, "next", "009-early")
    assert result.returncode == 1
    assert "next: 009-early · " in result.stdout
    assert "not ready — phase 1 unticked" in result.stdout

    result = _run(root, "next", "7-fix-login")
    assert (result.returncode, result.stdout) == (1, "next: 7-fix-login · not open\n")

    _commit(root, {"moved.txt": "x\n"}, "main moves")
    _git(early, "merge", "-q", "--no-ff", "--no-commit", "main")
    note = root / ".minions" / "changes" / "009-early" / "integrate.md"
    note.parent.mkdir(parents=True)
    note.write_text("note\n")
    result = _run(root, "next", "009-early")
    assert (result.returncode, result.stdout.split(" · ")[-1]) == (0, "ready\n")
    assert _run(root, "next").stdout.startswith("next: 0010-later · ")
    note.unlink()
    assert _run(root, "next", "009-early").returncode == 1
    _git(early, "merge", "--abort")

    _commit(
        early,
        {"openspec/changes/009-early/tasks.md": "## Progress\n\n- [x] 1 — One\n"},
        "tick",
    )
    result = _run(root, "next")
    assert (result.returncode, result.stdout.split(" · ")[-1]) == (0, "ready\n")
    assert f" · {early.resolve()} · " in result.stdout

    findings = root / ".minions" / "changes" / "009-early"
    findings.mkdir(parents=True, exist_ok=True)
    (findings / "conformance.md").write_text("---\nverdict: clean\n---\n")
    result = _run(root, "next", "009-early")
    assert result.returncode == 1
    assert "not ready — converge ran, and a findings file is missing" in result.stdout

    (findings / "adversarial.md").write_text("---\nverdict: blocking\n---\n")
    result = _run(root, "next", "009-early")
    assert "not ready — adversarial.md is not clean" in result.stdout
    (findings / "adversarial.md").write_text("---\nverdict: clean\n---\n")
    assert _run(root, "next", "009-early").returncode == 0

    proposal = "---\nbump: minor\nafter: [009-early]\n---\n"
    _commit(later, {"openspec/changes/0010-later/proposal.md": proposal}, "after")
    result = _run(root, "next", "0010-later")
    assert result.returncode == 1
    assert "not ready — after 009-early" in result.stdout

    (early / "openspec/changes/archive").mkdir()
    folder = "openspec/changes/009-early"
    _git(early, "mv", folder, "openspec/changes/archive/009-early")
    _git(early, "commit", "-q", "-m", "chore(release): v0.1.0")
    result = _run(root, "next")
    assert result.returncode == 1
    assert "next: 009-early · " in result.stdout

    _git(later, "merge", "-q", "--no-ff", "-m", "bring it in", "009-early")
    result = _run(root, "next")
    assert result.returncode == 0
    assert result.stdout.startswith("next: 0010-later · ")


_HEAD = "# Changelog\n\n## [Unreleased]\n"
_OLD = "## [0.1.0] - 2026-01-01\n\n- First.\n"


@pytest.mark.slow
def test_changelog_keeps_the_branch_entries_above_the_released_sections(
    tmp_path: Path,
) -> None:
    root = _primary(tmp_path, {"CHANGELOG.md": f"{_HEAD}\n{_OLD}"})
    tree = _version(root, "0003-b")
    entries = "- Branch one.\n\n- Branch two,\n  wrapped.\n"
    _commit(tree, {"CHANGELOG.md": f"{_HEAD}\n{entries}\n{_OLD}"}, "phase")
    released = (
        "## [0.2.0] - 2026-02-02\n\nGate: local 0m1s\n\n- Main one.\n\n- Main two.\n"
    )
    _commit(root, {"CHANGELOG.md": f"{_HEAD}\n{released}\n{_OLD}"}, "release")
    _git(tree, "merge", "-q", "main", check=False)
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == "CHANGELOG.md"

    result = _run(root, "changelog", str(tree))

    assert result.returncode == 0, result.stdout
    expected = f"{_HEAD}\n{entries}\n{released}\n{_OLD}"
    assert (tree / "CHANGELOG.md").read_text() == expected
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == ""

    # A stacked base: the branch keeps its entries past the base's.
    root, tree = _stacked_merge(tmp_path / "stacked")
    result = _run(root, "changelog", str(tree))
    assert result.returncode == 0, result.stdout
    expected = f"{_HEAD}\n- x1\n\n{_STACKED_RELEASE}\n{_OLD}"
    assert (tree / "CHANGELOG.md").read_text() == expected
    root, tree = _stacked_merge(tmp_path / "lacking", "- x1\n")
    result = _run(root, "changelog", str(tree))
    assert result.returncode == 0, result.stdout
    assert (tree / "CHANGELOG.md").read_text() == expected
    other = "## [0.2.0] - 2026-02-02\n\n- other\n"
    root, tree = _stacked_merge(tmp_path / "unreleased", "- x1\n", other)
    result = _run(root, "changelog", str(tree))
    halted = (
        "changelog: halt — the branch's [Unreleased] entries do not hold the base's\n"
    )
    assert (result.returncode, result.stdout) == (1, halted)


@pytest.mark.slow
def test_changelog_drops_a_stacked_bases_released_entries(tmp_path: Path) -> None:
    root, tree = _stacked_merge(tmp_path / "held", "- x1\n\n- d1\n\n- x2\n")

    result = _run(root, "changelog", str(tree))

    assert result.returncode == 0, result.stdout
    expected = f"{_HEAD}\n- x1\n\n- x2\n\n{_STACKED_RELEASE}\n{_OLD}"
    assert (tree / "CHANGELOG.md").read_text() == expected


_STACKED_RELEASE = "## [0.2.0] - 2026-02-02\n\n- d1\n"


def _stacked_merge(
    base: Path, entries: str = "- d1\n- x1\n", release: str = _STACKED_RELEASE
) -> tuple[Path, Path]:
    """Return a primary and `0005-b`, stacked on `0004-a`, its merge of `main` open.

    `main` released `0004-a`, whose `- d1` is the stacked base's `[Unreleased]`.
    Why: 0099-stacked-builds design D4.
    """
    base.mkdir()
    root = _primary(base, {"CHANGELOG.md": f"{_HEAD}\n{_OLD}"})
    first = _version(root, "0004-a")
    _commit(first, {"CHANGELOG.md": f"{_HEAD}\n- d1\n\n{_OLD}"}, "phase")
    _git(root, "worktree", "remove", str(first))
    tree = root.parent / "0005-b"
    _git(root, "worktree", "add", "-q", "-b", "0005-b", str(tree), "0004-a")
    files = {
        "openspec/changes/0005-b/proposal.md": "---\nbump: minor\n---\n",
        "CHANGELOG.md": f"{_HEAD}\n{entries}\n{_OLD}",
    }
    _commit(tree, files, "phase")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch '0004-a'", "0004-a")
    (root / "openspec/changes/archive").mkdir()
    _git(root, "mv", "openspec/changes/0004-a", "openspec/changes/archive/0004-a")
    released = {"CHANGELOG.md": f"{_HEAD}\n{release}\n{_OLD}"}
    _commit(root, released, "release")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main", check=False)
    return root, tree


_MAP = "Repo conventions D43, D44"


def _decision(number: int, title: str) -> str:
    return f"\n### D{number} · {title}\n\n**{title}.**\n\n- **Why:** because.\n"


@pytest.mark.slow
def test_decisions_renumbers_a_colliding_decision_and_its_citations(
    tmp_path: Path,
) -> None:
    head = f"# Decisions\n\n```\n  {_MAP}\n```\n\n## Repo conventions\n"
    old = _decision(43, "Old") + _decision(44, "Older")
    root = _primary(
        tmp_path,
        {
            "docs/decisions.md": head + old,
            "docs/shared.md": "## Common\n",
            "CHANGELOG.md": f"{_HEAD}\n{_OLD}",
        },
    )
    tree = _version(root, "0046-b")
    ours = head.replace("D44", "D44, D45") + old + _decision(45, "Branch")
    cite = "Per [D45](decisions.md#d45--branch), and D44 stays.\n"
    _commit(
        tree,
        {
            "docs/decisions.md": ours,
            "docs/guide.md": cite,
            "docs/shared.md": "## Branch\nPer D45.\n\n## Common\n",
            "CHANGELOG.md": f"{_HEAD}\n- D45 records the branch.\n\n{_OLD}",
        },
        "phase",
    )
    theirs = head.replace("D44", "D44, D45") + old + _decision(45, "Main")
    released = "## [0.2.0] - 2026-02-02\n\n- D45 records main.\n"
    _commit(
        root,
        {
            "docs/decisions.md": theirs,
            "docs/shared.md": "## Common\n\n## Main\nPer D45.\n",
            "CHANGELOG.md": f"{_HEAD}\n{released}\n{_OLD}",
        },
        "release",
    )
    _git(tree, "merge", "-q", "main", check=False)
    assert _run(root, "changelog", str(tree)).returncode == 0
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == "docs/decisions.md"

    result = _run(root, "decisions", str(tree))

    assert result.returncode == 0, result.stdout
    assert result.stdout == "decisions: renumbered D45 → D46, citations with them\n"
    merged = head.replace("D44", "D44, D45, D46") + old
    merged += _decision(45, "Main") + _decision(46, "Branch")
    assert (tree / "docs/decisions.md").read_text() == merged
    guide = "Per [D46](decisions.md#d46--branch), and D44 stays.\n"
    assert (tree / "docs/guide.md").read_text() == guide
    assert (tree / "docs/shared.md").read_text() == (
        "## Branch\nPer D46.\n\n## Common\n\n## Main\nPer D45.\n"
    )
    # The branch's [Unreleased] entry is renumbered; the released one keeps its id.
    assert (tree / "CHANGELOG.md").read_text() == (
        f"{_HEAD}\n- D46 records the branch.\n\n{released}\n{_OLD}"
    )
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == ""
    assert _git(tree, "diff", "--name-only") == ""
    helpers = runpy.run_path(str(_SCRIPT))
    with pytest.raises(helpers["Stop"], match="both sides changed"):
        helpers["merge3"](
            "The mode is enabled.\n",
            "The mode is never enabled.\n",
            "The mode is always enabled.\n",
            decision_map=True,
        )
    external = tmp_path / "external.md"
    external.write_text("Per D45.\n")
    (tree / "linked.md").symlink_to(external)
    (tree / "linked-dir").symlink_to(tmp_path, target_is_directory=True)
    for path in ("linked.md", "linked-dir/external.md", "../external.md"):
        with pytest.raises(helpers["Stop"], match="unsafe path"):
            helpers["_write"](tree, path, "replacement\n")
        assert external.read_text() == "Per D45.\n"
        with pytest.raises(helpers["Stop"], match="unsafe path"):
            helpers["_recite"](tree, path, {45: 46}, "HEAD")
        assert external.read_text() == "Per D45.\n"
    bare = tmp_path / "no-changelog"
    bare.mkdir()
    helpers["_renumber_changelog"](bare, {45: 46})
    assert list(bare.iterdir()) == []


def _collision(base: Path, branch: dict[str, str], main: dict[str, str]) -> Path:
    """Return a version whose merge of `main` is open, D45 colliding, `changelog` run.

    Each path of `branch` and `main` starts as `x\\n` and holds its text after.
    """
    head = f"# Decisions\n\n```\n  {_MAP}\n```\n\n## Repo conventions\n"
    old = _decision(43, "Old") + _decision(44, "Older")
    start = {path: "x\n" for path in {**branch, **main}}
    root = _primary(
        base,
        {
            "docs/decisions.md": head + old,
            "CHANGELOG.md": f"{_HEAD}\n{_OLD}",
            **start,
        },
    )
    tree = _version(root, "0046-b")
    ours = head.replace("D44", "D44, D45") + old + _decision(45, "Branch")
    changelog = f"{_HEAD}\n- D45 records the branch.\n\n{_OLD}"
    _commit(
        tree,
        {"docs/decisions.md": ours, "CHANGELOG.md": changelog, **branch},
        "phase",
    )
    theirs = head.replace("D44", "D44, D45") + old + _decision(45, "Main")
    released = f"{_HEAD}\n## [0.2.0] - 2026-02-02\n\n- D45 records main.\n\n{_OLD}"
    _commit(
        root,
        {"docs/decisions.md": theirs, "CHANGELOG.md": released, **main},
        "release",
    )
    _git(tree, "merge", "-q", "main", check=False)
    assert _run(root, "changelog", str(tree)).returncode == 0
    return tree


@pytest.mark.slow
def test_decisions_skips_a_conflicted_file_and_goes_on(tmp_path: Path) -> None:
    tree = _collision(
        tmp_path,
        {"docs/a.md": "Per D45 branch.\n", "docs/b.md": "Per D45.\n"},
        {"docs/a.md": "Per D45 main.\n"},
    )
    assert "docs/a.md" in _git(tree, "diff", "--name-only", "--diff-filter=U")
    conflicted = (tree / "docs/a.md").read_text()

    result = _run(tree, "decisions", str(tree))

    assert (result.returncode, result.stdout) == (
        0,
        "decisions: renumbered D45 → D46, citations with them but in the conflicted\n"
        "decisions: conflicted — docs/a.md: D45 → D46\n",
    )
    assert (tree / "docs/a.md").read_text() == conflicted
    assert (tree / "docs/b.md").read_text() == "Per D46.\n"
    assert "- D46 records the branch." in (tree / "CHANGELOG.md").read_text()
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == "docs/a.md"


@pytest.mark.slow
def test_decisions_halts_once_after_every_ambiguous_file(tmp_path: Path) -> None:
    tree = _collision(
        tmp_path,
        {
            "docs/a.md": "Per D45.\n",
            "docs/b.md": "Per D45.\n",
            "docs/c.md": "Per D45.\n",
        },
        {},
    )
    for name in ("a", "c"):
        (tree / f"docs/{name}.md").write_text("Edited by hand, per D45.\n")

    result = _run(tree, "decisions", str(tree))

    assert (result.returncode, result.stdout) == (
        1,
        "decisions: halt — citation ownership is ambiguous in docs/a.md, docs/c.md\n",
    )
    assert (tree / "docs/b.md").read_text() == "Per D46.\n"
    assert "- D46 records the branch." in (tree / "CHANGELOG.md").read_text()
    assert (tree / "docs/a.md").read_text() == "Edited by hand, per D45.\n"


def test_recite_goes_on_past_a_path_it_cannot_read(tmp_path: Path) -> None:
    binary = tmp_path / "blob.bin"
    binary.write_bytes(b"\xff\xfe")
    recite = runpy.run_path(str(_SCRIPT))["_recite"]

    assert recite(tmp_path, "blob.bin", {45: 46}, "HEAD") is True
    assert binary.read_bytes() == b"\xff\xfe"


@pytest.mark.slow
def test_decisions_renumbers_a_planned_id_the_default_branch_took(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _primary(
        tmp_path, {"docs/decisions.md": "# Decisions\n" + _decision(58, "Base")}
    )
    plans = {
        "0002-b": {
            "design.md": "Per **D59 · Branch rule**, and per D59.\n",
            "tasks.md": "Verify: `grep -n '^### D59 · Branch rule'"
            " docs/decisions.md`\n",
        },
        "0003-c": {"design.md": "Per **D59 · Main rule**.\n"},
        "0004-d": {"design.md": "Per D59.\n"},
    }
    trees = {}
    for change, files in plans.items():
        trees[change] = _version(root, change)
        folder = f"openspec/changes/{change}"
        _commit(
            trees[change],
            {f"{folder}/{name}": text for name, text in files.items()},
            "plan",
        )
    theirs = "# Decisions\n" + _decision(58, "Base") + _decision(59, "Main rule")
    _commit(root, {"docs/decisions.md": theirs}, "main takes D59")
    for tree in trees.values():
        _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
        assert _git(tree, "diff", "--name-only", "--diff-filter=U") == ""

    tree = trees["0002-b"]
    result = _run(root, "decisions", str(tree))

    assert (result.returncode, result.stdout) == (
        0,
        "decisions: renumbered D59 → D60, citations with them\n",
    )
    folder = tree / "openspec/changes/0002-b"
    assert (folder / "design.md").read_text() == (
        "Per **D60 · Branch rule**, and per D60.\n"
    )
    assert (folder / "tasks.md").read_text() == (
        "Verify: `grep -n '^### D60 · Branch rule' docs/decisions.md`\n"
    )
    assert (tree / "docs/decisions.md").read_text() == theirs
    _git(tree, "commit", "-q", "-m", "chore(integrate): merge main into 0002-b")
    result = _run(tree, "replay", "HEAD")
    assert (result.returncode, result.stdout) == (
        0,
        "replay: by rule — docs/decisions.md\n",
    )
    gate_check = runpy.run_path(
        str(_REPO / "skills" / "mf-converge" / "scripts" / "gate_check.py")
    )
    monkeypatch.chdir(tree)
    assert gate_check["renumbered"]("HEAD") == {59: 60}

    # A dependency's id, cited with its heading's title, and one cited bare, stay.
    for change in ("0003-c", "0004-d"):
        result = _run(root, "decisions", str(trees[change]))
        assert (result.returncode, result.stdout) == (
            0,
            "decisions: no id collides\n",
        )
        design = trees[change] / f"openspec/changes/{change}/design.md"
        assert design.read_text() == plans[change]["design.md"]
        assert _git(trees[change], "diff", "--name-only") == ""


def _changelog_merge(base: Path) -> tuple[Path, Path]:
    """Return a primary and a version whose merge of `main` conflicts in CHANGELOG.md.

    The merge is left open; `changelog` has settled and staged it.
    """
    base.mkdir()
    root = _primary(base, {"CHANGELOG.md": f"{_HEAD}\n{_OLD}", "README.md": "x\n"})
    tree = _version(root, "0003-b")
    _commit(tree, {"CHANGELOG.md": f"{_HEAD}\n- Branch.\n\n{_OLD}"}, "phase")
    released = "## [0.2.0] - 2026-02-02\n\n- Main.\n"
    _commit(root, {"CHANGELOG.md": f"{_HEAD}\n{released}\n{_OLD}"}, "release")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main", check=False)
    assert _run(root, "changelog", str(tree)).returncode == 0
    return root, tree


def _scratch_gone(root: Path) -> bool:
    replays = root / ".minions" / "replay"
    listed = _git(root, "worktree", "list", "--porcelain").count("worktree ")
    return listed == 2 and not (replays.exists() and any(replays.iterdir()))


@pytest.mark.slow
def test_replay_reproduces_a_rule_settled_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root, tree = _changelog_merge(tmp_path / "changelog")
    _git(tree, "commit", "-q", "-m", "chore(integrate): merge main into 0003-b")

    result = _run(tree, "replay", "HEAD")

    assert (result.returncode, result.stdout) == (0, "replay: by rule — CHANGELOG.md\n")
    assert _scratch_gone(root)

    # A stacked branch's clean merge, settled by `changelog`, is the rules' too.
    root, tree = _stacked_merge(tmp_path / "stacked")
    assert _git(tree, "diff", "--name-only", "--diff-filter=U") == ""
    assert _run(root, "changelog", str(tree)).returncode == 0
    _git(tree, "commit", "-q", "-m", "chore(integrate): merge main into 0005-b")
    result = _run(tree, "replay", "HEAD")
    assert (result.returncode, result.stdout) == (0, "replay: by rule — CHANGELOG.md\n")
    assert _scratch_gone(root)

    # A merge git settles alone is the rules' too.
    clean = tmp_path / "clean"
    clean.mkdir()
    root = _primary(clean, {"README.md": "x\n"})
    tree = _version(root, "0004-c")
    _commit(root, {"main.txt": "x\n"}, "main moves")
    _git(tree, "merge", "-q", "--no-ff", "-m", "chore(integrate): merge", "main")
    result = _run(root, "replay", _git(tree, "rev-parse", "HEAD"))
    assert (result.returncode, result.stdout) == (0, "replay: by rule — no conflict\n")
    assert _scratch_gone(root)

    # A hook a worker planted in the common directory runs nowhere in a replay,
    # though a plain checkout runs it.
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)
    marker = tmp_path / "hook-ran"
    hook = root / ".git" / "hooks" / "post-checkout"
    hook.write_text(f"#!/bin/sh\ntouch '{marker}'\n")
    hook.chmod(0o755)
    _git(root, "checkout", "-q", "main")
    assert marker.exists()
    marker.unlink()
    result = _run(root, "replay", _git(tree, "rev-parse", "HEAD"))
    assert (result.returncode, result.stdout) == (0, "replay: by rule — no conflict\n")
    assert not marker.exists()
    assert _scratch_gone(root)

    # A planted promisor holds a blob the replay needs: no git of it fetches one.
    holder = tmp_path / "holder.git"
    _git(tmp_path, "clone", "-q", "--bare", str(root), str(holder))
    _git(root, "config", "remote.x.url", str(holder))
    _git(root, "config", "remote.x.promisor", "true")
    blob = _git(root, "rev-parse", "main:main.txt")
    (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    result = _run(root, "replay", _git(tree, "rev-parse", "HEAD"))
    assert result.returncode == 2, result.stdout
    assert not list((root / ".git" / "objects" / "pack").glob("*.promisor"))
    assert _scratch_gone(root)


@pytest.mark.slow
def test_replay_refuses_a_judged_merge(tmp_path: Path) -> None:
    # A union: both sides add a line to one file, resolved by hand.
    union = tmp_path / "union"
    union.mkdir()
    root = _primary(union, {"README.md": "x\n"})
    tree = _version(root, "0003-b")
    _commit(tree, {"README.md": "x\nbranch\n"}, "phase")
    _commit(root, {"README.md": "x\nmain\n"}, "main moves")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main", check=False)
    _commit(tree, {"README.md": "x\nbranch\nmain\n"}, "chore(integrate): merge")
    result = _run(tree, "replay", "HEAD")
    assert result.returncode == 1, result.stdout
    assert result.stdout == "replay: judged — the rules leave README.md unmerged\n"
    assert _scratch_gone(root)

    # A person's edit over the rule's resolution.
    root, tree = _changelog_merge(tmp_path / "person")
    changelog = (tree / "CHANGELOG.md").read_text()
    _commit(tree, {"CHANGELOG.md": changelog + "- A person's line.\n"}, "merge")
    result = _run(tree, "replay", "HEAD")
    assert result.returncode == 1, result.stdout
    assert result.stdout == (
        "replay: judged — the merge differs from the rules at CHANGELOG.md\n"
    )
    assert _scratch_gone(root)

    # A test git merged cleanly, edited before the commit.
    edited = tmp_path / "edited"
    edited.mkdir()
    root = _primary(edited, {"tests/test_x.py": "assert True\n"})
    tree = _version(root, "0003-b")
    _commit(root, {"tests/test_x.py": "assert 1\n"}, "main moves")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    _commit(tree, {"tests/test_x.py": "assert 1 == 1\n"}, "chore(integrate): merge")
    result = _run(tree, "replay", "HEAD")
    assert result.returncode == 1, result.stdout
    assert "differs from the rules at tests/test_x.py" in result.stdout
    assert _scratch_gone(root)

    # A commit with one parent is no merge.
    result = _run(tree, "replay", "HEAD~1")
    assert result.returncode == 2, result.stdout
    assert result.stdout.startswith("integrate: cannot run — HEAD~1 is not a merge")
    assert _scratch_gone(root)

    # A clean merge of a commit the default branch does not hold is no catch-up.
    _git(root, "checkout", "-q", "-b", "side")
    _commit(root, {"side.txt": "x\n"}, "side work")
    _git(root, "checkout", "-q", "main")
    _git(tree, "merge", "-q", "--no-ff", "-m", "chore(integrate): merge", "side")
    result = _run(tree, "replay", "HEAD")
    assert result.returncode == 2, result.stdout
    assert result.stdout == (
        "integrate: cannot run — HEAD's second parent is not on main\n"
    )
    assert _scratch_gone(root)

    # A requirement both sides changed: `delta` halts, the person keeps the branch's.
    both = tmp_path / "delta"
    both.mkdir()
    root = _primary(both, {"openspec/specs/sdd/spec.md": _spec("It SHALL hold.")})
    tree = _version(root, "0005-b")
    edit = "## MODIFIED Requirements\n\n### Requirement: First\n\nThe branch's.\n"
    _commit(tree, {"openspec/changes/0005-b/specs/sdd/spec.md": edit}, "phase")
    _commit(root, {"openspec/specs/sdd/spec.md": _spec("Main's.")}, "release")
    _git(tree, "merge", "-q", "--no-ff", "-m", "chore(integrate): merge", "main")
    result = _run(tree, "replay", "HEAD")
    assert result.returncode == 1, result.stdout
    assert result.stdout == (
        "replay: judged — delta: changed on the default branch: sdd: First\n"
    )
    assert _scratch_gone(root)


def _spec(first: str) -> str:
    return (
        "# sdd\n\n## Requirements\n\n"
        f"### Requirement: First\n\n{first}\n\n"
        "### Requirement: Second\n\nThe second SHALL hold.\n"
    )


@pytest.mark.slow
def test_delta_reports_a_requirement_main_changed(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"openspec/specs/sdd/spec.md": _spec("It SHALL hold.")})
    tree = _version(root, "0005-b")
    delta = (
        "## MODIFIED Requirements\n\n### Requirement: First\n\nThe branch's.\n\n"
        "### Requirement: Second\n\nThe branch's.\n"
    )
    # A stacked branch holds its dependency's change until the release archives it.
    # Why: 0099-stacked-builds design D2.
    stacked = {
        "openspec/changes/0005-b/specs/sdd/spec.md": delta,
        "openspec/changes/0004-a/proposal.md": "# a\n",
    }
    _commit(tree, stacked, "phase")
    released = {
        "openspec/specs/sdd/spec.md": _spec("Main's."),
        "openspec/changes/archive/0004-a/proposal.md": "# a\n",
    }
    _commit(root, released, "release")
    _git(tree, "merge", "-q", "--no-commit", "main")

    result = _run(root, "delta", str(tree))

    assert result.returncode == 1
    assert result.stdout == "delta: changed on the default branch: sdd: First\n"


def test_merge3_resolves_by_its_table() -> None:
    helpers = runpy.run_path(str(_SCRIPT))
    merge3, stop = helpers["merge3"], helpers["Stop"]
    merged = [
        ("a\nb\n", "a\nb\nc\n", "x\na\nb\n", "x\na\nb\nc\n"),
        ("a\n", "a\n", "b\n", "b\n"),
        ("a\n", "b\n", "b\n", "b\n"),
        ("a\n", "b\n", "a\n", "b\n"),
    ]
    for base, ours, theirs, expected in merged:
        assert merge3(base, ours, theirs) == expected, (base, ours, theirs)
    halted = [
        ("a\n", "", "b\na\n"),
        ("a\n", "b\n", "c\n"),
    ]
    for base, ours, theirs in halted:
        with pytest.raises(stop, match="both sides changed"):
            merge3(base, ours, theirs)


def test_a_git_failure_names_its_line(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    outside = tmp_path / "outside"
    outside.mkdir()
    env = {**os.environ, "GIT_CEILING_DIRECTORIES": str(tmp_path)}

    def delta(where: Path) -> tuple[int, str]:
        done = subprocess.run(
            [sys.executable, str(_SCRIPT), "delta", str(where)],
            capture_output=True,
            text=True,
            env=env,
        )
        return done.returncode, done.stdout

    assert delta(outside) == (
        2,
        f"integrate: cannot run — {outside} is not a worktree root\n",
    )
    arch = "missing compatible architecture (have 'arm64,arm64e', need 'x86_64')"
    folder = tmp_path / "git-bin"
    folder.mkdir()
    (folder / "git").write_text(f"#!/bin/sh\necho {shlex.quote(arch)} >&2\nexit 1\n")
    (folder / "git").chmod(0o755)
    env["PATH"] = f"{folder}{os.pathsep}{env['PATH']}"
    assert delta(root) == (
        2,
        f"integrate: cannot run — git rev-parse failed: {arch};"
        f" run it as uv run --script {_SCRIPT}\n",
    )


def test_a_git_failure_after_the_tree_names_its_command(tmp_path: Path) -> None:
    root = _primary(tmp_path, {"README.md": "x\n"})
    tree = _version(root, "0005-b")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    real = shutil.which("git")
    folder = tmp_path / "git-bin"
    folder.mkdir()
    stub = (
        "#!/bin/sh\n"
        f'case " $* " in *" rev-parse "*) exec {shlex.quote(str(real))} "$@";; esac\n'
        "echo boom >&2\n"
        "exit 1\n"
    )
    (folder / "git").write_text(stub)
    (folder / "git").chmod(0o755)
    env = {**os.environ, "PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"}

    done = subprocess.run(
        [sys.executable, str(_SCRIPT), "delta", str(tree)],
        capture_output=True,
        text=True,
        env=env,
    )

    assert (done.returncode, done.stdout) == (
        2,
        "integrate: cannot run — git merge-base failed: boom\n",
    )


@pytest.mark.slow
def test_delta_keeps_a_delta_that_only_inserts(tmp_path: Path) -> None:
    def living(first: str, second: str) -> str:
        return (
            "# sdd\n\n## Requirements\n\n"
            f"### Requirement: First\n\n{first}\n\n"
            f"### Requirement: Second\n\n{second}\n"
        )

    def check(base: str, main: str, edited: str) -> tuple[int, str]:
        """Return `delta`'s exit and line for a merge of `main` over `base`."""
        folder = tmp_path / str(len(list(tmp_path.iterdir())))
        folder.mkdir()
        spec = "openspec/specs/sdd/spec.md"
        root = _primary(folder, {spec: base})
        tree = _version(root, "0005-b")
        _commit(tree, {"openspec/changes/0005-b/specs/sdd/spec.md": edited}, "delta")
        _commit(root, {spec: main}, "main moves")
        _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
        result = _run(root, "delta", str(tree))
        return result.returncode, result.stdout

    base = living("It SHALL hold.", "It SHALL wait.")
    main = living("It SHALL hold. It SHALL log.", "It SHALL wait.")
    modified = "## MODIFIED Requirements\n\n### Requirement: {}\n\n{}\n"
    first = modified.format("First", "It SHALL hold.\nIt SHALL log. It SHALL keep.")
    assert check(base, main, first) == (
        0,
        "delta: the default branch changed no requirement the delta edits\n",
    )
    rewritten = modified.format("First", "It SHALL hold. It SHALL print.")
    named = "delta: changed on the default branch: sdd: First\n"
    assert check(base, main, rewritten) == (1, named)
    removed = "## REMOVED Requirements\n\n### Requirement: First\n\n**Reason**: x.\n"
    assert check(base, main, removed) == (1, named)

    # Main drops a sentence the base held: a delta keeping it is reported.
    held = living("It SHALL hold.", "It SHALL wait. It SHALL warn.")
    kept = modified.format("Second", "It SHALL wait, always. It SHALL warn.")
    assert check(held, base, kept) == (
        1,
        "delta: changed on the default branch: sdd: Second\n",
    )


# The pin: integrate's copy of the findings format, as it stands.
# Why: 0138-findings design D2, its cases e and n.

_PIN_CLEAN = "---\nverdict: clean\n---\n"


def _pin_ready(tmp_path: Path) -> tuple[Path, Path, Path]:
    """Return a primary checkout, its ticked version's tree and its change folder."""
    root = _primary(tmp_path, {"README.md": "x\n"})
    tree = _version(root, "0001-todo")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    return root, tree, folder


@pytest.mark.slow
def test_pin_n_unready_reads_the_findings_files(tmp_path: Path) -> None:
    unready = runpy.run_path(str(_SCRIPT))["unready"]
    root, tree, folder = _pin_ready(tmp_path)

    assert unready(root, "0001-todo", tree) is None
    (folder / "diff.patch").write_text("x\n")
    assert unready(root, "0001-todo", tree) == (
        "converge ran, and a findings file is missing"
    )
    (folder / "conformance.md").write_text("---\nhead: a\n---\n")
    (folder / "adversarial.md").write_text(_PIN_CLEAN)
    assert unready(root, "0001-todo", tree) == "conformance.md is not clean"
    (folder / "conformance.md").write_text(_PIN_CLEAN)
    assert unready(root, "0001-todo", tree) is None


def test_pin_malformed_integrate_unready_reads_the_files_own_verdict(
    tmp_path: Path,
) -> None:
    unready = runpy.run_path(str(_SCRIPT))["unready"]
    root, tree, folder = _pin_ready(tmp_path)
    (folder / "conformance.md").write_text(_PIN_CLEAN)
    (folder / "adversarial.md").write_text(
        _PIN_CLEAN + "\n- **S-1 — a finding**\n  - **Status:** open\n"
    )

    assert unready(root, "0001-todo", tree) is None


# The fix: integrate's read on the module's one form.
# Why: 0138-findings design D8 and D9.


def test_fix_frontmatter_integrate_reads_the_whole_value(tmp_path: Path) -> None:
    unready = runpy.run_path(str(_SCRIPT))["unready"]
    root, tree, folder = _pin_ready(tmp_path)
    (folder / "adversarial.md").write_text(_PIN_CLEAN)
    for text, why in (
        ("---\nverdict:\nclean\n---\n", "conformance.md is not clean"),
        ("---\nverdict: clean # note\n---\n", "conformance.md is not clean"),
        ("---\nverdict: clean\n", "conformance.md is not clean"),
        (_PIN_CLEAN, None),
    ):
        (folder / "conformance.md").write_text(text)
        assert unready(root, "0001-todo", tree) == why, text


def test_fix_read_integrate_unready_replaces_a_bad_byte(tmp_path: Path) -> None:
    unready = runpy.run_path(str(_SCRIPT))["unready"]
    root, tree, folder = _pin_ready(tmp_path)
    for role in ("conformance", "adversarial"):
        (folder / f"{role}.md").write_bytes(_PIN_CLEAN.encode() + b"\xff\n")

    assert unready(root, "0001-todo", tree) is None


def test_fix_read_integrate_unready_refuses_a_link(tmp_path: Path) -> None:
    unready = runpy.run_path(str(_SCRIPT))["unready"]
    root, tree, folder = _pin_ready(tmp_path)
    (folder / "conformance.md").write_text(_PIN_CLEAN)
    target = tmp_path / "target.md"
    target.write_text(_PIN_CLEAN)
    (folder / "adversarial.md").symlink_to(target)

    assert unready(root, "0001-todo", tree) == (
        "adversarial.md cannot be read: Too many levels of symbolic links"
    )


@pytest.mark.parametrize(
    ("subject", "held"),
    [
        ("chore(release): next", False),
        ("chore(release): v0.2.0 and more", False),
        ("chore(release): v0.2.0", True),
    ],
    ids=["no-tag", "more-after-the-tag", "a-tag"],
)
def test_s5_holds_reads_a_release_tip_by_its_tag(
    tmp_path: Path, subject: str, held: bool
) -> None:
    holds = runpy.run_path(str(_SCRIPT))["_holds"]
    root = _primary(tmp_path, {"README.md": "x\n"})
    _git(root, "switch", "-q", "-c", "0001-todo")
    _commit(root, {"CHANGELOG.md": "x\n"}, subject)

    assert holds(root, "0001-todo") is held


class _Run:
    """A stand-in for `subprocess.run` that records its calls and returns `done`."""

    def __init__(self, done: subprocess.CompletedProcess[str]) -> None:
        self.done = done
        self.calls: list[tuple[list[str], dict[str, Any]]] = []

    def __call__(
        self,
        argv: list[str],
        **kwargs: Any,  # noqa: ANN401
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append((argv, kwargs))
        return self.done


def _finished(
    code: int = 0, out: str = "", err: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, out, err)


def _fails(monkeypatch: pytest.MonkeyPatch, error: BaseException) -> None:
    def fail(*args: object, **kwargs: object) -> None:
        raise error

    monkeypatch.setattr(subprocess, "run", fail)


def test_integrate_git_pin_g1_a_missing_git_stops(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    _fails(monkeypatch, FileNotFoundError("git"))
    with pytest.raises(integrate["Stop"]) as stopped:
        integrate["_run"](tmp_path, "status")
    assert (stopped.value.code, str(stopped.value)) == (
        2,
        "integrate: cannot run — git is missing",
    )


def test_integrate_git_pin_g2_a_timeout_stops(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    _fails(monkeypatch, subprocess.TimeoutExpired(["git"], 60))
    with pytest.raises(integrate["Stop"]) as stopped:
        integrate["_run"](tmp_path, "status", "-s")
    assert (stopped.value.code, str(stopped.value)) == (
        2,
        "integrate: cannot run — git status timed out",
    )


def test_integrate_git_pin_g3_another_error_is_not_caught(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    _fails(monkeypatch, PermissionError("denied"))
    with pytest.raises(PermissionError):
        integrate["_run"](tmp_path, "status")
    _fails(monkeypatch, subprocess.SubprocessError("odd"))
    with pytest.raises(subprocess.SubprocessError):
        integrate["_run"](tmp_path, "status")


def test_integrate_git_pin_g4_a_bad_byte_reads_as_a_replacement(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    folder = tmp_path / "git-bin"
    folder.mkdir()
    (folder / "git").write_text("#!/bin/sh\nprintf '\\377'\nprintf '\\377' >&2\n")
    (folder / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")
    done = integrate["_run"](tmp_path, "status")
    assert (done.stdout, done.stderr) == ("\ufffd", "\ufffd")


def test_integrate_git_pin_g5_a_failure_names_the_first_non_blank_line(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    monkeypatch.setattr(
        subprocess, "run", _Run(_finished(1, "", "  \n\nfatal: boom\nlater\n"))
    )
    with pytest.raises(integrate["Stop"]) as failed:
        integrate["_git"](tmp_path, "status")
    assert (failed.value.code, str(failed.value)) == (
        2,
        "integrate: cannot run — git status failed: fatal: boom",
    )
    monkeypatch.setattr(subprocess, "run", _Run(_finished(3, "", " \n\n")))
    with pytest.raises(integrate["Stop"]) as silent:
        integrate["_git"](tmp_path, "status")
    assert str(silent.value) == "integrate: cannot run — git status failed: exit 3"


def test_integrate_git_pin_g6_the_argv_and_environment(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    monkeypatch.setenv("MF_PIN_KEPT", "yes")
    monkeypatch.setenv("GIT_NO_LAZY_FETCH", "0")
    run = _Run(_finished(0, "out\n"))
    monkeypatch.setattr(subprocess, "run", run)
    assert integrate["_run"](tmp_path, "status", "-s").stdout == "out\n"
    assert run.calls == [
        (
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
            + ["status", "-s"],
            {
                "cwd": tmp_path,
                "capture_output": True,
                "encoding": "utf-8",
                "env": {
                    **os.environ,
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                },
                "errors": "replace",
                "input": None,
                "timeout": 60,
            },
        )
    ]
    assert run.calls[0][1]["env"]["MF_PIN_KEPT"] == "yes"


def test_integrate_git_pin_a_non_zero_exit_fails_git_and_gives_maybe_none(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    integrate = runpy.run_path(str(_SCRIPT))
    monkeypatch.setattr(subprocess, "run", _Run(_finished(0, "out\n", "noise\n")))
    assert integrate["_git"](tmp_path, "status") == "out\n"
    assert integrate["_maybe"](tmp_path, "status") == "out\n"
    monkeypatch.setattr(subprocess, "run", _Run(_finished(1, "out\n", "boom\n")))
    assert integrate["_maybe"](tmp_path, "status") is None
    with pytest.raises(integrate["Stop"]) as failed:
        integrate["_git"](tmp_path, "status")
    assert (failed.value.code, str(failed.value)) == (
        2,
        "integrate: cannot run — git status failed: boom",
    )
