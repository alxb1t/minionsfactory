"""Pins of each commit subject and trailer the scripts write and read.

Each test spells the subject or trailer as a literal and passes on the code as it
stands. Why: 0176-subjects design D8.
"""

import importlib.util
import re
import runpy
import subprocess
import sys
import types
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import mflib.debtfile
import pytest
from conduct_load import conduct as _conduct
from fake_worker import _commit, _git
from mflib import marks
from test_conduct import _marks, _primary, _released, _version
from test_converge import (
    _DELTA,
    _NO_TRAILER,
    _PLAN_TEXT,
    Host,
    _converge,
    _found_r1,
    _plan_text,
    _seeded,
    host,  # noqa: F401  (the fixture)
)
from test_release import (
    DONE,
    FREE,
    Repo,
    _forged,
    repo,  # noqa: F401  (the fixture)
)
from test_upgrade import root  # noqa: F401  (the fixture)

_REPO = Path(__file__).resolve().parent.parent
_GATE_CHECK = _REPO / "skills" / "mf-converge" / "scripts" / "gate_check.py"
_INTEGRATE = _REPO / "skills" / "mf-integrate" / "scripts" / "integrate.py"
CHANGE = "0001-todo"
FOLDER = f"openspec/changes/{CHANGE}"
TASKS_MD = f"{FOLDER}/tasks.md"
AMEND = f"docs({CHANGE}): amend the change directory"
LAND = f"docs({CHANGE}): land the change directory"
NOT_LAND = f"{LAND}."
SIMPLIFY = f"refactor({CHANGE}): simplify"
INTEGRATE = f"chore(integrate): merge main into {CHANGE}"
RELEASE = "chore(release): v0.2.0"
MOVE = "chore(factory): move the run state to .factory/local"
VERIFY = "Verify: `ls` prints a line."
PLAN = (
    "## Progress\n\n- [ ] 1 — One\n\n## 1 — One\n\n"
    f"- [ ] 1.1 List the files.\n  {VERIFY}\n"
)
RESCUED = "Rescue: 1.1"
SUPERVISED = "Supervisor: 1.1\nDecided-by: supervisor"
NOT_AN_AMEND = "docs(0001-todo): amend the change directory."


def _fresh(parent: Path, name: str) -> Path:
    """Return a new folder `name` under `parent`."""
    folder = parent / name
    folder.mkdir()
    return folder


def _plain(top: Path) -> Path:
    """Return a repository on `main` in `top`, holding the plan and the design."""
    _git(top, "init", "-q", "-b", "main")
    _git(top, "config", "user.name", "mf")
    _git(top, "config", "user.email", "mf@example.invalid")
    _git(top, "config", "commit.gpgsign", "false")
    files = {
        ".gitignore": ".minions/\n",
        "README.md": "x\n",
        TASKS_MD: PLAN,
        f"{FOLDER}/design.md": "d\n",
    }
    _commit(top, files, "base")
    return top.resolve()


@pytest.fixture
def plain(tmp_path: Path) -> Path:
    """Return `_plain`'s repository under `tmp_path`."""
    return _plain(_fresh(tmp_path, "plain"))


def _head(top: Path, rev: str = "HEAD") -> str:
    return _git(top, "rev-parse", rev)


def _made(top: Path, files: dict[str, str], message: str) -> str:
    """Commit `files` under `message`; return the new commit."""
    _commit(top, files, message)
    return _head(top)


def _parents(top: Path, sha: str) -> list[str]:
    return _git(top, "rev-list", "--parents", "-n", "1", sha).split()[1:]


def _side_merge(top: Path, message: str) -> str:
    """Merge a side branch into `main` under `message`; return the merge."""
    _git(top, "switch", "-q", "-c", "side")
    _made(top, {TASKS_MD: "side\n"}, "side")
    _git(top, "switch", "-q", "main")
    _made(top, {"README.md": "y\n"}, "main moves")
    _git(top, "merge", "-q", "--no-ff", "-m", message, "side")
    return _head(top)


# --- converge.amended (S1) --------------------------------------------------------


def _amended(top: Path, sha: str, change: str = CHANGE) -> bool:
    converge = _converge()
    context = converge["Context"](None, change, top, {}, 0.0)
    return bool(converge["amended"](context, sha, _parents(top, sha)))


def test_s1_amended_takes_the_amend_subject(plain: Path) -> None:
    sha = _made(plain, {TASKS_MD: "a\n"}, AMEND)

    assert _amended(plain, sha)


def test_s1_amended_refuses_a_second_parent(plain: Path) -> None:
    merge = _side_merge(plain, AMEND)

    assert len(_parents(plain, merge)) == 2
    assert not _amended(plain, merge)


@pytest.mark.slow
def test_s1_amended_refuses_another_subject_and_an_outside_path(plain: Path) -> None:
    named = _made(plain, {TASKS_MD: "a\n"}, AMEND)
    other = _made(plain, {TASKS_MD: "b\n"}, NOT_AN_AMEND)
    land = _made(plain, {TASKS_MD: "c\n"}, LAND)
    outside = _made(plain, {"README.md": "z\n", TASKS_MD: "d\n"}, AMEND)

    assert _amended(plain, named)
    assert not _amended(plain, other)
    assert not _amended(plain, land)
    assert not _amended(plain, named, "0002-x")
    assert not _amended(plain, outside)


# --- the conductor's amend readers (S6, S7, S8) ------------------------------------


@pytest.mark.slow
def test_conductor_amend_s8_none_off_head(plain: Path) -> None:
    amends = _conduct()["_amends"]
    halted = _head(plain)
    assert amends(plain, CHANGE, halted) == []
    _made(plain, {TASKS_MD: "a\n"}, AMEND)
    assert amends(plain, CHANGE, halted) == [True]
    _made(plain, {TASKS_MD: "b\n"}, NOT_AN_AMEND)
    assert amends(plain, CHANGE, halted) == [False, True]
    _git(plain, "switch", "-q", "-c", "side", halted)
    side = _made(plain, {"README.md": "s\n"}, "side")
    _git(plain, "switch", "-q", "main")

    assert amends(plain, CHANGE, side) == []


@pytest.mark.slow
def test_conductor_amend_s6_refuses_a_second_commit(plain: Path) -> None:
    amend = _conduct()["_amend"]
    allowed = ("tasks.md", "design.md")
    before = _head(plain)
    assert amend(plain, CHANGE, before, allowed) == (None, "", False)
    first = _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{RESCUED}")
    assert amend(plain, CHANGE, before, allowed) == (first, "", False)
    second = _made(plain, {TASKS_MD: "b\n"}, f"{AMEND}\n\n{RESCUED}")

    assert amend(plain, CHANGE, before, allowed) == (
        None,
        f"rescue commit {second[:7]} is not one amend with a Rescue: trailer",
        False,
    )


@pytest.mark.slow
def test_conductor_amend_s7_refuses_another_subject(plain: Path) -> None:
    supervised = _conduct()["_supervised"]
    before = _head(plain)
    sha = _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{SUPERVISED}")
    assert supervised(plain, CHANGE, before) == (sha, "")
    refused = "is not one amend with Supervisor: and Decided-by: supervisor trailers"
    for subject in (NOT_AN_AMEND, "docs(0002-x): amend the change directory", LAND):
        _git(plain, "reset", "-q", "--hard", before)
        bad = _made(plain, {TASKS_MD: "a\n"}, f"{subject}\n\n{SUPERVISED}")

        assert supervised(plain, CHANGE, before) == (
            None,
            f"supervisor commit {bad[:7]} {refused}",
        )


# --- the amend's trailers and the text that names the amend -----------------------


def _amended_since_simplify(
    parent: Path, name: str, files: dict[str, str], message: str, merged: bool = False
) -> bool:
    """Return `_amended_since_simplify` over a version simplified, then one commit."""
    primary = _primary(_fresh(parent, name))
    tree = _version(primary, CHANGE, "- [x] 1 — One\n")
    _marks(primary).mkdir(parents=True, exist_ok=True)
    (_marks(primary) / "build.simplified").write_text(f"head: {_head(tree)}\n")
    if merged:
        _commit(primary, {"main.txt": "x\n"}, "main moves")
        _git(tree, "merge", "-q", "--no-ff", "-m", message, "main")
    else:
        _commit(tree, files, message)
    return bool(_conduct()["_amended_since_simplify"](primary, CHANGE, tree))


def _replanned(parent: Path, name: str, files: dict[str, str], message: str) -> bool:
    """Return `_replanned` over a version and one commit past its cut."""
    primary = _primary(_fresh(parent, name))
    tree = _version(primary, CHANGE, "- [x] 1 — One\n")
    since = _head(tree)
    _commit(tree, files, message)
    return bool(_conduct()["_replanned"](primary, CHANGE, since))


def _verify_check(top: Path) -> subprocess.CompletedProcess[str]:
    argv = [sys.executable, str(_GATE_CHECK), "--verify", "--change", CHANGE]
    return subprocess.run(argv, cwd=top, capture_output=True, text=True)


def _pin_gate_check(plain: Path) -> None:
    edited: dict[str, str] = {
        TASKS_MD: PLAN.replace(VERIFY, "Verify: `ls` prints `README.md`.")
    }
    _made(plain, edited, NOT_AN_AMEND)
    halted = _verify_check(plain)
    assert halted.returncode == 1, halted.stdout
    assert halted.stdout.startswith("verify: halt — a `Verify:` differs from the plan")
    _git(plain, "reset", "-q", "--hard", "HEAD^")
    _made(plain, edited, AMEND)
    short = _git(plain, "rev-parse", "--short", "HEAD")
    passed = _verify_check(plain)
    assert passed.returncode == 0, passed.stdout
    assert passed.stdout == f"verify: every `Verify:` is the plan's at {short}\n"


def _pin_plan_text(host: Host) -> None:  # noqa: F811
    converge = _converge()
    assert converge["PLAN_TEXT"] == "Plan-text"
    _seeded(host)
    _found_r1(host)
    assert _plan_text(host, {_DELTA: "## ADDED\n\nWorded.\n"}, _PLAN_TEXT) is None
    said = _plan_text(host, {_DELTA: "## ADDED\n\nAgain.\n"}, _NO_TRAILER)
    assert said is not None
    assert said.endswith("with no Plan-text: trailer")


def _pin_rescue_trailer(plain: Path) -> None:
    conduct = _conduct()
    amend, resettable = conduct["_amend"], conduct["_resettable"]
    allowed = ("tasks.md", "design.md")
    before = _head(plain)
    kept = _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{RESCUED}")
    assert amend(plain, CHANGE, before, allowed) == (kept, "", False)
    assert resettable(plain, before, True)
    assert not resettable(plain, before, False)
    for message in (AMEND, f"{NOT_AN_AMEND}\n\n{RESCUED}"):
        _git(plain, "reset", "-q", "--hard", before)
        bad = _made(plain, {TASKS_MD: "a\n"}, message)
        said = f"rescue commit {bad[:7]} is not one amend with a Rescue: trailer"
        assert amend(plain, CHANGE, before, allowed) == (None, said, False)
    _git(plain, "reset", "-q", "--hard", before)
    _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{RESCUED}")
    _made(plain, {TASKS_MD: "b\n"}, "a commit with no trailer")
    assert not resettable(plain, before, True)


def _pin_supervisor_trailers(plain: Path) -> None:
    supervised = _conduct()["_supervised"]
    before = _head(plain)
    refused = "is not one amend with Supervisor: and Decided-by: supervisor trailers"
    for trailers in ("Decided-by: supervisor", "Supervisor: 1.1\nDecided-by: rescue"):
        _git(plain, "reset", "-q", "--hard", before)
        bad = _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{trailers}")
        assert supervised(plain, CHANGE, before) == (
            None,
            f"supervisor commit {bad[:7]} {refused}",
        )


def _pin_amended_alone(
    plain: Path, monkeypatch: pytest.MonkeyPatch, halted: str
) -> None:
    alone = _conduct()["Run"]._amended_alone
    names = alone.__globals__
    monkeypatch.setitem(
        names, "_converge_halt", lambda *_: f"halt — amend needed — R1 · head {halted}"
    )
    monkeypatch.setitem(names, "_amendable", lambda *_: True)
    run = types.SimpleNamespace(primary=plain)
    _made(plain, {TASKS_MD: "a\n"}, AMEND)
    assert alone(run, plain, CHANGE, halted)
    for trailer in (RESCUED, "Supervisor: 1.1"):
        _git(plain, "reset", "-q", "--hard", halted)
        _made(plain, {TASKS_MD: "a\n"}, f"{AMEND}\n\n{trailer}")
        assert not alone(run, plain, CHANGE, halted)


@pytest.mark.slow
def test_amend_trailer_readers_hold_the_literals(
    tmp_path: Path,
    host: Host,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # `_amended_since_simplify`: the amend's subject, a path in the folder, one parent.
    tasks = {TASKS_MD: "## Progress\n\n- [x] 1 — One\n\nAmended.\n"}
    assert _amended_since_simplify(tmp_path, "a", tasks, AMEND)
    assert not _amended_since_simplify(tmp_path, "b", tasks, NOT_AN_AMEND)
    assert not _amended_since_simplify(tmp_path, "c", {}, AMEND, merged=True)
    # `_replanned`: an amend, or a `Plan-text:` fix, that changes the proposal.
    proposal = {f"{FOLDER}/proposal.md": "---\nbump: patch\n---\n"}
    fixed = "fix(0001-todo): it"
    assert _replanned(tmp_path, "d", proposal, AMEND)
    assert _replanned(tmp_path, "e", proposal, f"{fixed}\n\nPlan-text: R1")
    assert not _replanned(tmp_path, "f", proposal, fixed)
    _pin_gate_check(_plain(_fresh(tmp_path, "g")))
    _pin_plan_text(host)
    text = marks.diagnosis_text(CHANGE, "verify: halt — 1.1")
    assert (
        f"proposal: commit {AMEND}, then conduct.py rejoin {CHANGE}, or /mf-ship"
        " with no run live\n"
    ) in text
    _pin_rescue_trailer(_plain(_fresh(tmp_path, "h")))
    _pin_supervisor_trailers(_plain(_fresh(tmp_path, "i")))
    alone = _plain(_fresh(tmp_path, "j"))
    _pin_amended_alone(alone, monkeypatch, _head(alone))


# --- the land subject --------------------------------------------------------------


def test_land_subject_is_read_by_each_reader(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    primary = _primary(_fresh(tmp_path, "ship"))
    tree = _version(primary, CHANGE, "- [ ] 1 — One\n")
    cut = conduct["_cut_commit"]
    tip = f"{CHANGE}: no cut commit at the branch's tip"
    assert cut(tree, CHANGE) is None
    assert conduct["_check_cut"](primary, CHANGE, tree) == tip
    _git(tree, "commit", "-q", "--allow-empty", "-m", NOT_LAND)
    assert cut(tree, CHANGE) is None
    assert conduct["_check_cut"](primary, CHANGE, tree) == tip
    _git(tree, "commit", "-q", "--allow-empty", "-m", LAND)
    assert cut(tree, CHANGE) == _head(tree)
    assert cut(tree, "0002-x") is None
    models = f"no .minions/changes/{CHANGE}/models.toml"
    assert conduct["_check_cut"](primary, CHANGE, tree) == models

    # `Version.lead` of the metric script: the commit's time to the release's spawn.
    spec = importlib.util.spec_from_file_location(
        "run_under_test", _REPO / "scripts" / "metrics" / "run.py"
    )
    assert spec and spec.loader
    run = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(run)
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2026-11-01T22:00:00")
    monkeypatch.setenv("GIT_AUTHOR_DATE", "2026-11-01T22:00:00")
    home = _fresh(tmp_path, "metrics")
    _git(home, "init", "-q", "-b", "main")
    _git(home, "commit", "-q", "--allow-empty", "-m", NOT_LAND)
    version = run.Version(home, CHANGE, "a", "b")
    when = datetime.fromtimestamp(int(_git(home, "log", "-1", "--format=%ct")))
    release = types.SimpleNamespace(start=when + timedelta(minutes=90))
    version.stage = lambda stage: [release]
    with pytest.raises(run.Gap, match=re.escape(f"no commit `{LAND}`")):
        version.lead()
    _git(home, "commit", "-q", "--allow-empty", "-m", LAND)

    assert version.lead() == 90


# --- the release subject ------------------------------------------------------------


@pytest.mark.slow
def test_release_subject_is_written_and_read(repo: Repo) -> None:  # noqa: F811
    repo.ready()
    code, lines = repo.finish()
    assert (code, lines[-1]) == (0, DONE), lines
    assert f"release: ok — commit · {RELEASE}" in lines
    message = repo.git("log", "-1", "--format=%B").strip()
    assert message == f"{RELEASE}\n\nChange: {CHANGE}"
    code, lines = repo.pre("--run", *FREE)
    assert code == 0, lines
    assert f"release: ok — release commit · HEAD is {RELEASE}" in lines
    repo.git("reset", "-q", "--hard", "HEAD^")
    _forged(repo, "README.md", "chore(release): next")
    code, lines = repo.pre("--run", *FREE)
    assert not any("release commit" in line for line in lines), lines


@pytest.mark.slow
def test_release_subject_conductor_and_integrate_readers(tmp_path: Path) -> None:
    conduct = _conduct()
    primary = _primary(tmp_path)
    _released(primary, "v0.2.0", by_hand=True)
    release = _head(primary, "main^2")
    assert _git(primary, "log", "-1", "--format=%s", release) == RELEASE
    tags = conduct["_release_tags"](primary)
    assert conduct["_release_merge"](primary, release, tags)
    assert not conduct["_release_merge"](primary, _head(primary), tags)
    history = conduct["_history"]
    held = conduct["mflib"].releases.held(
        lambda args: (0, history(primary, *args)), _head(primary)
    )
    assert held == {"v0.2.0": release}
    assert conduct["_tag_of"](primary, "release-v0.2.0") == "v0.2.0"
    assert conduct["_tag_of"](primary, "main") is None
    holds = runpy.run_path(str(_INTEGRATE))["_holds"]
    assert holds(primary, "release-v0.2.0")
    assert not holds(primary, "main")


# --- the integrate and stack merges (S4) --------------------------------------------


def _merging(tmp_path: Path) -> tuple[Path, Path, Any]:
    """Return a primary, a version `main` moved past, and its `Run` with no delta."""
    primary = _primary(tmp_path)
    tree = _version(primary, CHANGE, "- [ ] 1 — One\n")
    _commit(primary, {"main.txt": "x\n"}, "main moves")
    run = _conduct()["Run"](primary, "claude")
    run.delta = lambda _: ""
    return primary, tree, run


def _trailer(tree: Path) -> str:
    return _git(tree, "log", "-1", "--format=%(trailers:key=Change,valueonly)")


@pytest.mark.slow
def test_merge_subjects_are_written_and_read(tmp_path: Path) -> None:
    primary, tree, run = _merging(tmp_path)
    run.merge_in(tree, CHANGE, "main")
    assert _git(tree, "log", "-1", "--format=%s") == INTEGRATE
    assert _trailer(tree) == CHANGE
    assert _git(tree, "log", "-1", "--format=%b").strip() == f"Change: {CHANGE}"
    checked = _conduct()["_check_integrate"]
    assert checked(primary, types.SimpleNamespace(change=CHANGE), tree) is None
    _git(primary, "switch", "-q", "-c", "0001-a")
    built = _made(primary, {"a.txt": "a\n"}, "build a")
    _git(primary, "switch", "-q", "main")
    run.merge_in(tree, CHANGE, built, "0001-a")

    assert _git(tree, "log", "-1", "--format=%s") == (
        f"chore(stack): merge 0001-a at {built[:7]} into {CHANGE}"
    )
    assert _trailer(tree) == CHANGE


@pytest.mark.slow
def test_merge_s4_names_head_subject(tmp_path: Path) -> None:
    primary, tree, _ = _merging(tmp_path)
    checked = _conduct()["_check_integrate"]
    version = types.SimpleNamespace(change=CHANGE)
    assert checked(primary, version, tree) == (
        f"HEAD is not the integrate commit: cut {CHANGE}"
    )
    _git(tree, "merge", "-q", "--no-ff", "-m", "chore(integrate): merge", "main")
    assert checked(primary, version, tree) == (
        "HEAD is not the integrate commit: chore(integrate): merge"
    )
    _git(tree, "reset", "-q", "--hard", "HEAD^")
    _git(tree, "merge", "-q", "--no-ff", "-m", INTEGRATE, "main")
    _made(tree, {"later.txt": "x\n"}, "feat(0001-todo): later")

    assert checked(primary, version, tree) is None


def _merge_with_body(top: Path, body: str, files: dict[str, str]) -> tuple[str, str]:
    """Merge `main` into the version under `body`; return `(settled tree, tip)`."""
    _git(top, "merge", "-q", "--no-ff", "--no-commit", "main")
    staged = _git(top, "write-tree")
    for path, text in files.items():
        (top / path).parent.mkdir(parents=True, exist_ok=True)
        (top / path).write_text(text)
        _git(top, "add", path)
    _git(top, "commit", "-q", "-m", f"merge\n\n{body}")
    return staged, _head(top)


@pytest.mark.slow
def test_merge_settle_kept_parses_test_fixed(tmp_path: Path) -> None:
    kept = _conduct()["_settle_kept"]
    fixed = {"tests/test_a.py": "assert True\n"}
    for name, body, expected in (
        ("marked", "tests/test_a.py: test fixed — kept", None),
        ("unmarked", "tests/test_a.py: fixed — kept", "tests/test_a.py"),
        ("no-space", "tests/test_a.py:test fixed — kept", "tests/test_a.py"),
        ("outside", "src.py: test fixed — kept", "tests/test_a.py"),
    ):
        primary = _primary(_fresh(tmp_path, name))
        tree = _version(primary, CHANGE, "- [ ] 1 — One\n")
        _commit(primary, {"main.txt": "x\n"}, "main moves")
        staged, _ = _merge_with_body(tree, body, fixed)

        said = f"the merge holds {expected} past the supervisor's settle"
        assert kept(tree, staged) == (None if expected is None else said)


# --- the debt commit (S2) -----------------------------------------------------------


@pytest.mark.slow
def test_s2_debt_commit_message_and_trailer(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = converge["Context"](host, CHANGE, host.tree, {}, 1e12)
    mflib.debtfile.write_card(host.tree, "0001·R1", "- **0001·R1 — a card**\n")

    converge["_commit"](context, ["0001·R1"], [], [])

    message = _git(host.tree, "log", "-1", "--format=%B").strip()
    assert message == f"chore({CHANGE}): file the debt cards\n\nChange: {CHANGE}"
    assert _trailer(host.tree) == CHANGE


# --- the integrate note (S3) --------------------------------------------------------


def test_s3_note_joins_designs_once(tmp_path: Path) -> None:
    conduct = _conduct()
    primary = _primary(tmp_path)
    tree = _version(primary, CHANGE, "- [ ] 1 — One\n")
    sdd, line = "openspec/specs/sdd/spec.md", "openspec/specs/line/spec.md"
    _commit(primary, {sdd: "a\n"}, "one\n\nChange: 0002-a")
    _commit(primary, {sdd: "b\n"}, "two\n\nChange: 0002-a")
    _commit(primary, {sdd: "c\n"}, "three\n\nChange: 0003-b")
    _commit(primary, {line: "d\n"}, "four\n\nChange: 0004-c")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    moved = conduct["MOVED"]

    note = conduct["_note"](
        tree, CHANGE, [f"{moved}sdd: First", f"{moved}line: Second"]
    )

    def archive(*names: str) -> str:
        return ", ".join(f"`openspec/changes/archive/{n}/design.md`" for n in names)

    proposed = (
        "- **Proposed:** rewrite the delta's requirement over the default"
        " branch's text, keeping both edits.\n"
    )
    own = f"- **The branch:** `openspec/changes/{CHANGE}/design.md`\n"
    assert note == (
        f"## sdd: First\n\n{own}"
        f"- **The default branch:** {archive('0003-b', '0002-a')}\n{proposed}"
        f"\n## line: Second\n\n{own}"
        f"- **The default branch:** {archive('0004-c')}\n{proposed}"
    )


# --- the simplify and move subjects -------------------------------------------------


def test_simplify_subject_reset_and_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    primary = _primary(tmp_path)
    tree = _version(primary, CHANGE, "- [x] 1 — One\n")
    base = _head(tree)
    simplified = _made(tree, {"s.txt": "x\n"}, SIMPLIFY)
    _made(tree, {"t.txt": "x\n"}, "refactor(0002-x): simplify")
    near = _made(tree, {"u.txt": "x\n"}, f"{SIMPLIFY} it")
    found = conduct["_simplify_commit"]
    assert found(tree, CHANGE, base) == simplified
    assert found(tree, CHANGE, simplified) is None
    _marks(primary).mkdir(parents=True, exist_ok=True)
    outcomes = ["red", "red", None]

    def gate(*_: object) -> str | None:
        return outcomes.pop(0)

    monkeypatch.setitem(conduct["_close_gate"].__globals__, "_run_gate", gate)
    said: list[str] = []
    # A red gate under another subject drops nothing.
    assert conduct["_close_gate"](primary, CHANGE, tree, said.append) == "red"
    assert said == []
    assert _head(tree) == near
    _made(tree, {"v.txt": "x\n"}, SIMPLIFY)

    assert conduct["_close_gate"](primary, CHANGE, tree, said.append) is None
    assert said == ["reset — simplify dropped"]
    assert _head(tree) == near


@pytest.mark.slow
def test_simplify_and_move_subjects_are_written(root: Path) -> None:  # noqa: F811
    sha = _conduct()["_upgrade_commit"](root)

    assert _git(root, "log", "-1", "--format=%s", sha) == MOVE
