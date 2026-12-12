"""Pins of each halt text the scripts write and each route they read it by.

Each test spells the halt as a literal and passes on the code as it stands.
Why: 0178-halts design D5.
"""

import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

import mflib.findings
import mflib.halts
import mflib.statuslog
import pytest
import test_conduct
from fake_worker import _card as _plain_card
from fake_worker import _cards as _capped
from fake_worker import _done, _findings, _front_of, _git
from mflib import layout, workerlog
from test_conduct import (
    _FAILING,
    _calls,
    _checks,
    _idle_machine,  # noqa: F401  (a fixture)
    _no_codex_sessions,  # noqa: F401  (a fixture)
    _primary,
    _releasable,
    _release_calls,
    _release_commit,
    _run_claude,
    _sandbox,  # noqa: F401  (a fixture)
    _uv_sync,  # noqa: F401  (a fixture)
    _version,
    cut_check,  # noqa: F401  (a fixture)
    fake,  # noqa: F401  (a fixture)
    ps,  # noqa: F401  (a fixture)
)
from test_converge import (
    Host,
    _card,
    _commit,
    _converge,
    _head,
    _pin_context,
    _plant,
    answer,
    findings,
    host,  # noqa: F401  (the fixture)
    idle,
)
from test_cut_check import _four_lines, _tools
from test_cut_check import _repo as _cut_repo
from test_cut_check import _run as _cut_run
from test_gate_check import _CHANGE as _GATE_CHANGE
from test_gate_check import _GATE, _SCRIPT, _branch
from test_queue_pins import _supervising
from test_release import (
    FREE,
    RED,
    Repo,
    _cut_release,
    _moved,
    repo,  # noqa: F401  (the fixture)
)
from test_verify_check import _repo as _vrepo
from test_verify_check import _run as _vrun
from test_verify_check import _tasks as _vtasks

SHA = "a" * 40
AMENDS = ("tasks.md", "design.md")


def _conduct() -> dict[str, Any]:
    """Return a fresh conductor, its cut check and release script stubbed."""
    return test_conduct._conduct()


def _cards(role: str, *cards: str) -> tuple[mflib.findings.Card, ...]:
    return tuple(mflib.findings.cards("".join(cards), role))


def _raised(
    converge: dict[str, Any], call: Callable[..., object], *args: object
) -> str:
    """Return the text a converge call halts with."""
    with pytest.raises(converge["Halt"]) as halted:
        call(*args)
    return str(halted.value)


# --- the cap and amend producers of converge --------------------------------------


def test_cap_producers_hold_their_text(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    context.picked = ["R3"]  # ty: ignore[unresolved-attribute]
    read = {
        "conformance": converge["Verdict"](
            "conformance", cards=_cards("conformance", _card("R1 blocking"))
        ),
        "adversarial": converge["Verdict"](
            "adversarial",
            cards=_cards("adversarial", _card("R2 critical", category="injection")),
        ),
    }

    assert _raised(converge, converge["cap"], context, read) == (
        "cap reached, R1, R2 open · security R2 · pickup R3"
    )

    host.exits["gate_run.py"] = 1
    judged = converge["Freeze"](_head(host), _head(host), 1, 1)
    assert _raised(converge, converge["fix"], context, judged, "R1") == (
        "cap reached — the gate is red, exit 1 after one more fix pass"
    )


def test_amend_producers_hold_their_text(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    judged = converge["Freeze"](_head(host), _head(host), 1, 1)

    def amending(host: Host) -> None:
        card = _card("R1 blocking", amend="yes", status="wontfix")
        answer(host, "conformance", card, blocking=1)(_head(host))
        idle(host)

    host.fixers = [amending]
    assert _raised(converge, converge["fix"], context, judged, "R1") == (
        "amend needed — R1"
    )

    host.exits["plan_check.py"] = 1
    host.printed["plan_check.py"] = "plan: 1.1 — `git grep -n x` exited 1\n  | x\n"
    context.sent.update(["1.1"])  # ty: ignore[unresolved-attribute]
    assert _raised(converge, converge["planned"], context) == (
        "amend needed — plan check: 1.1"
    )

    host.exits["false"] = 0
    card = _card("R2 nit", amend="yes", status="wontfix", still="`false`")
    cards = list(_cards("conformance", card))
    assert _raised(converge, converge["amends"], context, cards, set()) == (
        "amend needed — R2"
    )


# --- the verify, release and cut producers ----------------------------------------


def test_verify_producers_hold_their_text(
    host: Host,  # noqa: F811
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    context.base = _head(host)  # ty: ignore[unresolved-attribute]
    host.exits["gate_check.py"] = 1
    host.printed["gate_check.py"] = (
        "gate: no unplanned change\n"
        "verify: halt — a `Verify:` differs from the plan at 1a2b3c4; the build never"
        " amends one:\n  1.1\n  - a\n  + b\n  1.2 · uncommitted\n  - c\n  + d\n"
    )
    assert _raised(converge, converge["gated"], context, "before round 1") == (
        "verify: halt — 1.1, 1.2"
    )

    check = "Verify: `grep -n x README.md` prints a line."
    tasks = (
        f"## Progress\n\n- [ ] 1 — One\n\n## 1 — One\n\n- [ ] 1.1 Edit it.\n  {check}\n"
    )
    plan = tmp_path / "plan"
    _branch(plan, {"Makefile": _GATE}, tasks, {"README.md": "x\n"})
    path = plan / "openspec" / "changes" / _GATE_CHANGE / "tasks.md"
    path.write_text(tasks.replace("prints a line", "prints nothing"))
    argv = [sys.executable, str(_SCRIPT), "--verify", "--change", _GATE_CHANGE]
    halted = subprocess.run(argv, cwd=plan, capture_output=True, text=True)
    assert halted.returncode == 1
    assert halted.stdout.startswith("verify: halt — a `Verify:` differs from the plan")

    twice = ".a { width: 720px; }\n.b { width: 720px; }\n"
    root = _vrepo(tmp_path / "search", {"app/twice.css": twice})
    wrong = _vtasks(
        "1.1 Count it.\n  Verify: `grep -c '720px' app/twice.css` prints `1`."
    )
    code, out = _vrun(root, wrong, capsys, monkeypatch)
    assert (code, out.splitlines()[-1]) == (1, "verify: halt — I19: 1.1")


def _codex_event(message: str) -> str:
    event = {"type": "turn.failed", "error": {"message": message}}
    return json.dumps(event) + "\n"


def test_limit_producers_hold_their_text(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.setitem(
        conduct["main"].__globals__, "_executor_missing", lambda _: False
    )
    log = tmp_path / "worker.log"
    log.write_text(_codex_event("You've hit your usage limit. Try again at 5:50 PM."))
    assert workerlog.usage_limit(log) == " · stopped by a usage limit · resets 5:50 PM"
    over = {
        "type": "result",
        "is_error": True,
        "api_error_status": 429,
        "result": "Usage limit reached · resets 5:50pm",
    }
    log.write_text(json.dumps(over) + "\n")
    assert workerlog.usage_limit(log) == " · stopped by a usage limit · resets 5:50pm"

    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text(
        '[converge]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\nshadow = true\n'
        '[converge.conformance]\nexecutor = "codex"\n'
    )
    run = conduct["Run"](root, "claude")
    run.claim = None
    run.read_plan([conduct["Version"]("0001-todo", root)])
    monkeypatch.setattr(run, "codex_ready", lambda change, deadline: True)
    ran: list[Path] = []

    def worker(
        who: str, station: str, cwd: Path, prompt: str, models: object, **_: object
    ) -> tuple[int, bool, Path, list[str]]:
        out = tmp_path / f"{len(ran)}.log"
        out.write_text(_codex_event("You've hit your usage limit."))
        ran.append(out)
        return 1, False, out, []

    monkeypatch.setattr(run, "worker", worker)
    deadline = time.monotonic() + 600
    shadow = run.checker(
        "0001-todo", "c-shadow", "shadow-conformance", root, "p", deadline
    )
    assert shadow.limit == " · stopped by a usage limit"

    reset = time.time() + 7200
    run.limited["codex"] = reset
    monkeypatch.setattr(run, "codex_ready", lambda change, deadline: False)
    fixed = run.fix(
        "0001-todo",
        "converge-fix-r1",
        tree,
        "fix it\n",
        ("codex", None, None),
        deadline,
    )
    when = time.strftime("%Y-%m-%d %H:%M", time.localtime(reset))
    assert fixed.limit == f"codex usage limit — the fixer · resets {when}"


NOTE = ".minions/changes/0001-todo/integrate"


def _merging(tmp_path: Path) -> tuple[dict[str, Any], Path, Path, Any]:
    """Return the conductor, a primary, a version's tree and the version, mid-merge.

    The merge is open, and its note stands.
    """
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    _commit(tree, {"moved.txt": "y\n"}, "the version moves too")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main", check=False)
    marks = root / ".minions" / "changes" / "0001-todo"
    marks.mkdir(parents=True, exist_ok=True)
    (marks / "integrate.md").write_text("note\n")
    return conduct, root, tree, conduct["find_version"](root, "0001-todo")


def test_conflict_producers_hold_their_text(tmp_path: Path) -> None:
    conduct, root, tree, version = _merging(tmp_path)

    assert conduct["stage_of"](root, version) == (
        "integrating",
        f"semantic conflict: {NOTE}.md",
    )
    assert conduct["_check_integrate"](root, version, tree) == (
        f"integrate halted — semantic conflict, see {NOTE}.md"
    )


def test_replan_producer_holds_its_text(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    run = conduct["Run"](root, "claude")
    version = conduct["find_version"](root, "0001-todo")
    run.read_plan([version])
    monkeypatched = {
        "stage": lambda version: ("converge-halted", "cap reached, R1 open"),
        "auto_grant": lambda version, stage, why: (False, "R1"),
        "rescue": lambda *_: False,
        "supervise": lambda *_: False,
    }
    for name, replacement in monkeypatched.items():
        setattr(run, name, replacement)

    assert run.advance(version, ("release",)) is None

    assert run.halts[-1] == ("0001-todo", "re-plan: R1")


@pytest.mark.slow
def test_release_producers_hold_their_text(repo: Repo) -> None:  # noqa: F811
    _cut_release(repo)
    repo.fake("GATE_RUN", RED)
    code, lines = repo.pre("--run", *FREE)
    assert (code, lines[-1]) == (0, "release: resume — v0.2.0")

    _moved(repo)
    code, lines = repo.pre(*FREE)
    assert (code, lines[-1]) == (0, "release: drop — v0.2.0 and its commit")


def test_cut_producers_hold_their_text(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _cut_repo(tmp_path)
    _four_lines(root)
    _tools(tmp_path, monkeypatch)
    code, lines = _cut_run(root, monkeypatch, capsys)
    halts = [line for line in lines if line.startswith("cut_check: halt — ")]
    assert code == 1
    assert halts[0].startswith("cut_check: halt — P13 — ")
    assert halts[-1] == "cut_check: halt — 1 rows failed"


def test_lost_the_race_text_is_held() -> None:
    raced = mflib.halts.raced("v0.2.0")
    limit = mflib.halts.race_limit("v0.2.0", 3)

    assert raced == "lost the race — v0.2.0 dropped, back to integrate"
    assert limit == (
        "lost the race 3 times in a row — v0.2.0: a person reads the version"
    )
    assert mflib.halts.leads("lost the race", raced)
    assert mflib.halts.holds("lost the race", limit)


# --- the conductor's readers of a halt --------------------------------------------


def _line(reason: str) -> str:
    """Return the status log's event line a converge halt of `reason` is."""
    return f"10:00:01 · round 1 · halt — {reason} · head a"


def _status(root: Path, reason: str, *, start: bool = True) -> None:
    """Write the status log of `0001-todo`: a halt of `reason`, after a start."""
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True, exist_ok=True)
    lines = f"{_line(reason)}\n"
    lines += "10:00:00 · round 1 · start — base a · head b\n" if start else ""
    (folder / "status_log.md").write_text(f"# t\n\n## Run 1 — d\n{lines}")


def _world(tmp_path: Path, name: str) -> tuple[dict[str, Any], Path, Path, Any]:
    """Return a conductor, a primary, the tree of `0001-todo` and its version."""
    (tmp_path / name).mkdir()
    conduct = _conduct()
    root = _primary(tmp_path / name)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    return conduct, root, tree, conduct["find_version"](root, "0001-todo")


VERIFY = "verify: halt — 1.1"
LIMIT = "converge worker exit 1 · stopped by a usage limit"
AMEND = "amend needed — R1"
CAP = "cap reached, R1 open"


def test_verify_limit_amend_readers_route_by_literal_halts(tmp_path: Path) -> None:
    conduct, root, tree, _ = _world(tmp_path, "w")
    runs = root / ".minions"
    before, amendable = conduct["_before_round"], conduct["_amendable"]
    worker = "converge worker exit 1"

    _status(root, "red", start=False)
    assert [before(runs, "0001-todo", _line(r)) for r in (VERIFY, LIMIT, AMEND)] == [
        False,
        True,
        True,
    ]
    _status(root, "red")
    assert [before(runs, "0001-todo", _line(r)) for r in (VERIFY, LIMIT, AMEND)] == [
        False,
        False,
        False,
    ]
    assert before(runs, "0001-todo", _line(worker))

    assert [amendable(runs, "0001-todo", _line(r)) for r in (VERIFY, LIMIT, AMEND)] == [
        True,
        False,
        True,
    ]

    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    for reason, amends in ((AMEND, AMENDS), (VERIFY, ()), (LIMIT, ())):
        _status(root, reason)
        assert conduct["_rescue_amends"](runs, "0001-todo", "converge", False) == amends


def _rescuing(
    tmp_path: Path, name: str, reason: str
) -> tuple[Any, Any, list[str], list[str]]:
    """Return a run, its version, the stations it spawned and the halts it diagnosed.

    The version's converge halted on `reason`; the run spawns and diagnoses nothing.
    """
    conduct, root, tree, version = _world(tmp_path, name)
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    _status(root, reason)
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    spawned: list[str] = []
    diagnosed: list[str] = []
    run.spawn = lambda change, station, *rest, **kept: spawned.append(station)
    run.diagnose = lambda change, halt: diagnosed.append(change)
    run.planned_models = lambda change, station: ("claude", None, None)
    run.hold = lambda *rest: False
    return run, version, spawned, diagnosed


@pytest.mark.slow
def test_a1_a_build_hold_over_a_verify_halt_is_not_diagnosed(tmp_path: Path) -> None:
    for held in ("build", "integrating"):
        run, version, spawned, diagnosed = _rescuing(tmp_path, held, VERIFY)

        run.rescue(version, held, AMENDS)

        assert (spawned, diagnosed) == (["rescue"], [])

    # Twin: the converge hold over it is diagnosed and spawns no rescue.
    run, version, spawned, diagnosed = _rescuing(tmp_path, "converge", VERIFY)

    assert not run.rescue(version, "converge-halted", AMENDS)
    assert (spawned, diagnosed) == ([], ["0001-todo"])


@pytest.mark.slow
def test_a2_a_build_hold_over_a_usage_limit_is_rescued(tmp_path: Path) -> None:
    for held in ("build", "integrating"):
        run, version, spawned, _ = _rescuing(tmp_path, held, LIMIT)

        run.rescue(version, held, AMENDS)

        assert spawned == ["rescue"]

    # Twin: the converge hold over it gets no rescue and counts none.
    run, version, spawned, diagnosed = _rescuing(tmp_path, "converge", LIMIT)

    assert not run.rescue(version, "converge-halted", AMENDS)
    assert (spawned, diagnosed, run.rescues) == ([], [], {})


def _design(root: Path, *named: str) -> None:
    """Write `0001-todo`'s findings: each of `named` a blocker of a design change."""
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True, exist_ok=True)
    text = _front_of("conformance", "a", 3, "changes-requested") + "\n"
    for card in named:
        fix = "a fix · size: a design change."
        text += _plain_card(card, "blocking", "conformance", fix, "open")
    (folder / "conformance.md").write_text(text)
    (folder / "adversarial.md").write_text(_front_of("adversarial", "a", 3, "clean"))


def _capped_run(tmp_path: Path, name: str) -> tuple[Any, Path]:
    conduct, root, _, _ = _world(tmp_path, name)
    return conduct["Run"](root, "claude"), root


CAPPED = "10:00:00 · round 5 · halt — cap reached, R1, S1 open · head abc1234"


def test_a3_design_cap_counts_this_changes_replans(tmp_path: Path) -> None:
    run, root = _capped_run(tmp_path, "w")
    _capped(root, "0001-todo", "a", "a design change")
    run.halts.extend([("0001-todo", "re-plan: R1"), ("0002-other", "re-plan: S1")])

    assert not run.design_cap("0001-todo", CAPPED)

    # Twin: this change's own newest re-plan names the design-sized blocker.
    run.halts.append(("0001-todo", "re-plan: S1"))

    assert run.design_cap("0001-todo", CAPPED)


def test_a4_a_blocker_r1_does_not_match_r12(tmp_path: Path) -> None:
    run, root = _capped_run(tmp_path, "w")
    _design(root, "R1")
    run.halts.append(("0001-todo", "re-plan: R12"))

    assert not run.design_cap("0001-todo", CAPPED)

    run.halts.append(("0001-todo", "re-plan: R1"))

    assert run.design_cap("0001-todo", CAPPED)


def test_a5_design_cap_on_an_unread_card_file_is_false(tmp_path: Path) -> None:
    run, root = _capped_run(tmp_path, "w")
    run.halts.append(("0001-todo", "re-plan: R1"))

    assert run.design_cap("0001-todo", CAPPED) is False

    # Twin: with the card file read, the same halts are a design cap.
    _design(root, "R1")

    assert run.design_cap("0001-todo", CAPPED) is True


def test_cap_readers_route_by_literal_halts(tmp_path: Path) -> None:
    conduct, root, tree, version = _world(tmp_path, "w")
    halt = f"{CAP} · head a"
    assert conduct["_is_cap"]("converge-halted", halt)
    assert not conduct["_is_cap"]("converge", halt)
    assert not conduct["_is_cap"]("converge-halted", "amend needed — R1 · head a")

    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    grants = root / ".minions" / "grants"
    grants.mkdir(parents=True)
    (grants / "0001-todo").write_text("")
    _status(root, CAP)
    assert conduct["stage_of"](root, version)[0:2] == ("converge", "granted")
    _status(root, AMEND)
    assert conduct["stage_of"](root, version)[0] == "converge-halted"

    (grants / "0001-todo").unlink()
    names = conduct["main"].__globals__

    def went_on(cwd: Path, executor: str) -> None:
        raise RuntimeError("went on")

    names["preconditions"] = went_on
    with pytest.raises(conduct["Stop"], match="grant once converge caps"):
        conduct["grant"](root, "0001-todo", "claude")
    _status(root, CAP)
    with pytest.raises(RuntimeError, match="went on"):
        conduct["grant"](root, "0001-todo", "claude")


def test_a6_an_integrate_halt_that_is_no_conflict_is_not_supervised(
    tmp_path: Path,
) -> None:
    conduct, _, run, version, _ = _supervising(tmp_path)
    names = conduct["main"].__globals__
    names["stage_of"] = lambda *_, **__: ("integrating", "red gate: x")

    assert not run.supervise(version, "integrating", True)
    assert run.supervisions == {}

    # Twin: a semantic conflict is supervised.
    names["stage_of"] = lambda *_, **__: ("integrating", "semantic conflict: x")

    assert not run.supervise(version, "integrating", True)
    assert len(run.supervisions["0001-a"]) == 1


@pytest.mark.slow
def test_release_and_cut_readers_route_by_literal_lines(
    tmp_path: Path,
    cut_check: Path,  # noqa: F811
) -> None:
    conduct, root, run, version, merge = _supervising(tmp_path)
    names = conduct["main"].__globals__
    names["CUT_CHECK"] = cut_check
    run.settled["0001-a"] = merge
    names["stage_of"] = lambda *_, **__: ("integrating", "semantic conflict: x")

    assert run.stage(version) == ("integrate", conduct["SETTLED"])

    names["stage_of"] = lambda *_, **__: ("integrating", "red gate: x")

    assert run.stage(version) == ("integrating", "red gate: x")

    tree = tmp_path / "0001-a"
    quoted = "ValueError: saw cut_check: halt — V7"
    _checks(cut_check, 1, said=_FAILING)

    assert conduct["_cut_checked"](root, "0001-a", tree, "minor") == f"{_FAILING}\n"

    _checks(cut_check, 1, said=quoted)
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_cut_checked"](root, "0001-a", tree, "minor")

    assert str(stopped.value) == f"the cut check cannot run — {quoted}"


@pytest.mark.slow
def test_release_and_cut_readers_route_by_literal_lines_a_resume(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],  # noqa: F811
) -> None:
    conduct = _conduct()
    calls = fake()
    released = tmp_path / "release-calls.txt"
    monkeypatch.setenv("FAKE_RELEASE_CALLS", str(released))
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    (runs / "20261101-100000.md").write_text(
        "10:00:00 · 0001-todo · spawn — release · script finish\n"
    )

    assert _run_claude(conduct, root, monkeypatch) == 0
    assert _calls(calls) == ["probe"]
    steps = [f"{step} 0001-todo run=True origin=free" for step in ("pre", "finish")]
    assert _release_calls(released) == [*steps, "merge 0001-todo run=True origin=free"]


@pytest.mark.slow
def test_release_and_cut_readers_route_by_literal_lines_a_drop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],  # noqa: F811
) -> None:
    conduct = _conduct()
    calls = fake()
    released = tmp_path / "release-calls.txt"
    monkeypatch.setenv("FAKE_RELEASE_CALLS", str(released))
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    _git(tree, "tag", "v0.1.0")
    _commit(root, {"moved.txt": "x\n"}, "main moves")

    assert _run_claude(conduct, root, monkeypatch) == 0
    assert _calls(calls)[:2] == ["probe", "integrate 0001-todo"]
    script = "0001-todo run=True origin=free"
    assert _release_calls(released) == [
        f"{step} {script}" for step in ("pre", "pre", "finish", "merge")
    ]


# --- converge's readers of a halt -------------------------------------------------


def _halt_of(reason: str, *more: mflib.statuslog.Event) -> mflib.statuslog.Run:
    events = [mflib.statuslog.Event(1, "halt", reason), *more]
    return mflib.statuslog.Run(None, events)


def test_converge_readers_route_by_literal_halts(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    started = mflib.statuslog.Event(1, "start", "x")
    before = converge["before_round"]

    assert not before(_halt_of(VERIFY))
    assert before(_halt_of("red"))
    limit = _halt_of(LIMIT, started)
    assert not before(limit)
    assert before(_halt_of("converge worker exit 1", started))
    assert not before(mflib.statuslog.Run("grant", [started]))

    for role in ("conformance", "adversarial"):
        host.write(role, findings(role, _head(host)))
    cap = _halt_of(f"{CAP} · head {SHA}", started)
    assert converge["unanswered"](context, cap)
    assert not converge["unanswered"](context, _halt_of(f"{AMEND} · head a", started))
    assert not converge["unanswered"](context, _halt_of(f"x {CAP}", started))

    _plant(
        host,
        "round 1 · start",
        f"round 1 · halt — amend needed — R2 , S3 · head {SHA}",
        f"round 1 · halt — x amend needed — R9 · head {SHA}",
        f"round 1 · note — amend needed — R8 · head {SHA}",
    )
    assert converge["answered_amends"](context) == {"R2", "S3"}

    context.base = _head(host)  # ty: ignore[unresolved-attribute]
    host.exits["gate_check.py"] = 1
    host.printed["gate_check.py"] = "gate: halt — x · verify: halt — 1.1\n"
    assert _raised(converge, converge["gated"], context, "before round 1") == (
        "gate check: gate: halt — x · verify: halt — 1.1"
    )

    assert mflib.findings.halt_ids("halt — amend needed — R1, S2 · head a") == {
        "R1",
        "S2",
    }
