"""Cases for region B: converge's debt filing and head compares, at 3ddacfdd.

Each test records what a caller sees today. The shapes of a bad debt file judge nothing.
Tests marked `# turns: <decision>` pin the one-file form (`.minions/debt.md`, a lock).
"""

import os
import signal
import subprocess
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import mflib.debtfile
import mflib.findings
import pytest
from conftest import skip_unless_refused
from mflib import halts, statuslog
from test_converge import (
    _DESIGN,
    Host,
    _amend,
    _card,
    _cards_of,
    _commit,
    _converge,
    _debt,
    _filed,
    _git,
    _head,
    _pin_context,
    _plant,
    findings,
    host,  # noqa: F401  (the fixture)
)

SHA = "a" * 40


@pytest.fixture(autouse=True)
def _no_hang() -> Iterator[None]:
    """Fail a test that runs past 20 s."""

    def fire(signum: int, frame: object) -> None:
        raise TimeoutError("hung")

    old = signal.signal(signal.SIGALRM, fire)
    signal.alarm(20)
    try:
        yield
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old)


def _cards(*cards: str) -> list[mflib.findings.Card]:
    return mflib.findings.cards("".join(cards), "conformance")


def _both(host: Host, **conformance: object) -> None:  # noqa: F811
    """Write both roles' files clean at `HEAD`; `conformance` changes the first."""
    host.write("conformance", findings("conformance", _head(host), **conformance))
    host.write("adversarial", findings("adversarial", _head(host)))


def _halt_run(detail: str, *more: statuslog.Event) -> statuslog.Run:
    return statuslog.Run(None, [statuslog.Event(1, "halt", detail), *more])


# --- unlocked ------------------------------------------------------------------------


def test_unlocked_takes_the_marks_and_the_first_events_round(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    run_ = statuslog.Run(
        "grant",
        [statuslog.Event(2, "halt", "debt lock"), statuslog.Event(1, "start", "x")],
    )
    with pytest.raises(converge["Halt"]):
        converge["unlocked"](context, run_)
    assert (context.mark, context.round) == (  # ty: ignore[unresolved-attribute]
        "grant",
        2,
    )


def test_unlocked_halts_naming_a_role_whose_file_is_missing(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    run_ = _halt_run("debt lock")
    for role, other in (("conformance", "adversarial"), ("adversarial", "conformance")):
        for gone in (host.folder() / f"{r}.md" for r in ("conformance", "adversarial")):
            gone.unlink(missing_ok=True)
        host.write(other, findings(other, _head(host)))
        with pytest.raises(converge["Halt"]) as halted:
            converge["unlocked"](context, run_)
        assert str(halted.value) == (
            f"{role}.md is not clean at HEAD: the debt write cannot go on"
        )


# --- still_true ----------------------------------------------------------------------


def test_still_true_reads_the_command_past_blanks(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits["true"] = 1
    assert converge["still_true"](context, "  `true`  ") == (1, "true")
    assert converge["still_true"](context, "\n`true`") == (1, "true")
    assert converge["still_true"](context, "read `true`") == (None, "")
    assert converge["still_true"](context, "`'open`") == (None, "'open")
    assert converge["still_true"](context, "`  `") == (None, "  ")


# --- _old ----------------------------------------------------------------------------

PLAIN, UNREAD = halts.DEBT_STEP


def test_debt_text_lets_a_non_unreadable_error_through(tmp_path: Path) -> None:
    converge = _converge()
    # turns: G25 — a NUL in the old file's path is the debt step's halt, naming it.
    with pytest.raises(converge["Halt"], match="null") as halted:
        converge["_old"](Path("a\0b"))
    assert str(halted.value).startswith(f"{UNREAD} .minions/debt.md: ")


# --- answered_amends -----------------------------------------------------------------


def test_answered_amends_takes_halt_events_that_open_with_amend_needed(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    _plant(
        host,
        "round 1 · start",
        f"round 1 · halt — amend needed — R2 , S3 · head {SHA}",
        "round 1 · note — amend needed — R9 · head x",
        f"round 1 · halt — amend needed —R8 · head {SHA}",
    )
    assert converge["answered_amends"](context) == {"R2", "S3"}


def test_unlocked_halts_on_a_file_not_clean_and_on_a_file_at_another_head(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    run_ = _halt_run("debt lock")
    for verdict, head in (("changes-requested", _head(host)), ("clean", SHA)):
        _both(host)
        card = _card("S1 blocking", size=_DESIGN)
        host.write(
            "adversarial",
            findings("adversarial", head, verdict=verdict, open_blocking=1, body=card),
        )
        with pytest.raises(converge["Halt"]) as halted:
            converge["unlocked"](context, run_)
        assert str(halted.value) == (
            "adversarial.md is not clean at HEAD: the debt write cannot go on"
        )


# --- amends --------------------------------------------------------------------------


def test_amends_checks_only_a_due_amend_card_and_goes_on_past_the_rest(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits.update({"false": 0, "true": 1})
    cards = _cards(
        # open and not drift: not due
        _card("R2 nit", amend="yes", still="`false`"),
        # drift but verified: not due (the check would halt, so it must not run)
        _card("R3 drift", amend="yes", status="verified", still="`false`"),
        # wontfix but no amend: not checked
        _card("R4 nit", amend="no", status="wontfix", still="`false`"),
        # an open drift card with amend: due
        _card("R5 drift", amend="yes", still="`true`"),
        _card("R6 nit", amend="yes", status="wontfix", still="`true`"),
    )
    assert converge["amends"](context, cards, set()) == {"R5": "true", "R6": "true"}
    assert [a for a in host.ran if a[0] in ("true", "false")] == [["true"], ["true"]]


def test_amends_halts_naming_every_card_left(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits["false"] = 0
    cards = _cards(
        _card("R2 nit", amend="yes", status="wontfix", still="`false`"),
        _card("R3 nit", amend="yes", status="wontfix", still="`false`"),
    )
    with pytest.raises(converge["Halt"]) as halted:
        converge["amends"](context, cards, set())
    assert str(halted.value) == "amend needed — R2, R3"


def test_amends_skips_a_card_an_earlier_amend_needed_halt_named(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits["false"] = 0
    _plant(host, "round 1 · start", f"round 1 · halt — amend needed — R2 · head {SHA}")
    cards = _cards(_card("R2 nit", amend="yes", status="wontfix", still="`false`"))
    assert converge["amends"](context, cards, set()) == {}
    assert not [a for a in host.ran if a[0] == "false"]


# --- spoiled -------------------------------------------------------------------------


def test_spoiled_numbers_each_card_from_one_and_skips_a_missing_file(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    host.write("conformance", findings("conformance", _head(host), files=None))
    assert converge["spoiled"](context)[0].startswith("- **0001·M1 — conformance")
    host.write("adversarial", findings("adversarial", _head(host), files=None))
    both = converge["spoiled"](context)
    assert [mflib.debtfile.ids(card) for card in both] == [["0001·M1"], ["0001·M2"]]
    (host.folder() / "conformance.md").unlink()
    only = converge["spoiled"](context)
    assert [mflib.debtfile.ids(card) for card in only] == [["0001·M1"]]
    assert only[0].startswith("- **0001·M1 — adversarial")


def test_spoiled_and_debt_take_a_primary_given_as_a_string(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    host.write("conformance", findings("conformance", _head(host), files=None))
    host.write("adversarial", findings("adversarial", _head(host)))
    host.primary = str(host.primary)  # type: ignore[assignment]  # ty: ignore[invalid-assignment]
    assert len(converge["spoiled"](context)) == 1
    paid = converge["debt"](context)
    assert paid.written == ["0001·M1"]
    # turns: G2 — the card is a file of the tree's folder.
    assert set(_cards_of(host.tree)) == {"0001·M1"}


# --- debt ----------------------------------------------------------------------------


def test_debt_files_no_blocking_card_and_no_verified_one(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    body = (
        _card("R1 blocking", status="accepted", size=_DESIGN)
        + _card("R2 nit", status="verified", size=_DESIGN)
        + _card("R3 nit", size=_DESIGN)
    )
    host.write("conformance", findings("conformance", _head(host), body=body))
    host.write("adversarial", findings("adversarial", _head(host)))
    paid = converge["debt"](context)
    assert paid.written == ["0001·R3"]
    # turns: G4 — the card is a file of the tree's folder.
    assert list(_cards_of(host.tree)) == ["0001·R3"]


def test_debt_does_not_file_a_card_the_debt_already_holds(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    held = _filed(_card("R3 nit", size=_DESIGN))
    _debt(host).write_text(f"# Debt\n\n*Deferred.*\n\n## 0001-a\n\n{held}")
    body = _card("R3 nit", size=_DESIGN) + _card("R4 nit", size=_DESIGN)
    host.write("conformance", findings("conformance", _head(host), body=body))
    host.write("adversarial", findings("adversarial", _head(host)))
    assert converge["debt"](context).written == ["0001·R4"]
    # turns: G13 — the old file's card is read, and copied in beside the new one.
    assert sorted(_cards_of(host.tree)) == ["0001·R3", "0001·R4"]
    # a second pass files nothing
    assert converge["debt"](context).written == []


def test_debt_skips_the_amend_check_of_a_card_the_debt_holds(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits["false"] = 0
    amend = _card(
        "R2 nit", amend="yes", status="wontfix", size=_DESIGN, still="`false`"
    )
    _debt(host).write_text(f"# Debt\n\n*Deferred.*\n\n## 0001-a\n\n{_filed(amend)}")
    host.write("conformance", findings("conformance", _head(host), body=amend))
    host.write("adversarial", findings("adversarial", _head(host)))
    paid = converge["debt"](context)
    assert (paid.written, paid.moot, paid.total) == ([], [], 1)
    assert not [a for a in host.ran if a[0] == "false"]


# --- debt: a fixed card's repeat ----------------------------------------------------


def test_debt_clears_the_old_card_a_verified_card_repeats_and_no_other(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    host.exits.update({"true": 1, "false": 0})
    old1 = _filed(_card("R1 nit", still="`true`"), "0000")
    old2 = _filed(_card("R2 nit", still="`true`"), "0000")
    old3 = _filed(_card("R3 nit", still="`true`"), "0000")
    old4 = _filed(_card("R4 nit", still="`false`"), "0000")
    _debt(host).write_text(
        f"# Debt\n\n*Deferred.*\n\n## 0000-y\n\n{old1}{old2}{old3}{old4}"
    )
    body = (
        # names a card the debt lacks: goes on to the next
        _card("R5 nit", status="verified", related="repeat of `0000·R9`.")
        # the phrase after other words: found by search
        + _card("R6 nit", status="verified", related="a twin; repeat of 0000·R1.")
        # an open card (not verified) with the phrase clears nothing
        + _card("R7 nit", status="open", related="repeat of `0000·R2`.")
        + _card("R8 nit", status="verified", related="repeat of `0000·R4`.")
    )
    host.write("conformance", findings("conformance", _head(host), body=body))
    host.write("adversarial", findings("adversarial", _head(host)))
    paid = converge["debt"](context)
    assert paid.cleared == ["0000·R1"]
    assert paid.checks["0000·R1"] == "true"
    # turns: G18 — the cleared card gets no file; the others are copied in.
    held = sorted(_cards_of(host.tree))
    assert held == ["0000·R2", "0000·R3", "0000·R4", "0001·R7"]


# --- the debt step's writes ----------------------------------------------------------


def _fds() -> set[str]:
    return set(os.listdir("/dev/fd"))


def test_write_debt_halts_by_what_stopped_it_and_leaves_no_descriptor_open(
    host: Host,  # noqa: F811
) -> None:
    # turns: G25 — the debt step writes card files; each bad path halts naming it.
    converge, context = _file_r2(host)
    halt = converge["Halt"]
    before = _fds()
    factory = host.tree / ".factory"
    card = factory / "debt" / "0001-R2.md"
    # a link at `.factory`: the folder cannot open
    factory.symlink_to(host.primary)
    with pytest.raises(halt) as halted:
        converge["finish"](context)
    assert str(halted.value) == f"{UNREAD} .factory: it is a link"
    factory.unlink()
    assert _fds() == before
    # a link at the card's file: a bad entry, and its target stands
    card.parent.mkdir(parents=True)
    (host.primary / "t").write_text("t")
    card.symlink_to(host.primary / "t")
    with pytest.raises(halt) as halted:
        converge["finish"](context)
    assert str(halted.value) == f"{UNREAD} .factory/debt/0001-R2.md: it is a link"
    assert (host.primary / "t").read_text() == "t"
    card.unlink()
    assert _fds() == before
    # a folder at the card's file: a bad entry too
    card.mkdir()
    with pytest.raises(halt) as halted:
        converge["finish"](context)
    assert str(halted.value).startswith(f"{UNREAD} .factory/debt/0001-R2.md: ")
    card.rmdir()
    assert _fds() == before
    # a clean write: the file, committed, no descriptor left
    assert converge["finish"](context) == 0
    assert set(_cards_of(host.tree)) == {"0001·R2"}
    assert _fds() == before
    # a folder that takes no change: a take-out or a copy halts naming the file
    skip_unless_refused()
    card.parent.chmod(0o555)
    try:
        with pytest.raises(halt) as halted:
            converge["_take_out"](context, "0001·R2")
        assert str(halted.value).startswith(f"{PLAIN} .factory/debt/0001-R2.md: ")
        with pytest.raises(halt) as halted:
            converge["_copy"](context, {"0000·R1": "- **0000·R1 — a**\n"}, set())
        assert str(halted.value).startswith(f"{PLAIN} .factory/debt/0000-R1.md: ")
    finally:
        card.parent.chmod(0o755)
    assert _fds() == before


def test_write_debt_lets_an_error_that_is_no_os_or_write_error_through(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    before = _fds()
    context = converge["Context"](host, "0001-a", Path("a\0b"), {}, 1e12)
    # turns: G25 — a NUL in the tree's path is the debt step's halt, naming the folder.
    with pytest.raises(converge["Halt"], match="null") as halted:
        converge["_write"](context, "0001·R2", "x")
    assert str(halted.value).startswith(f"{PLAIN} .factory")
    with pytest.raises(converge["Halt"], match="null") as halted:
        converge["_debt_git"](context, "status")
    assert str(halted.value).startswith(f"{PLAIN} git status could not run: ")
    assert _fds() == before


# --- debted --------------------------------------------------------------------------


def test_debted_reads_the_debt_event_and_not_a_later_one(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    _debt(host).write_text(
        "# Debt\n\n*Deferred.*\n\n## 0001-a\n\n"
        + _filed(_card("R2 nit"))
        + _filed(_card("R3 nit"))
    )
    _plant(
        host,
        "round 1 · start",
        "round 1 · debt — written 0001·R2 · moot R4, R5 · cleared 0000·R1",
        "round 1 · gate — pass",
    )
    paid = converge["debted"](context)
    assert paid == (["0001·R2"], ["R4", "R5"], ["0000·R1"], 2, {})
    # a debt event that names no card at all
    _plant(host, "round 1 · debt — none", "round 1 · gate — pass")
    assert converge["debted"](context) == ([], [], [], 2, {})


def test_debted_takes_a_primary_given_as_a_string(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    _debt(host).write_text("# Debt\n\n## 0001-a\n\n" + _filed(_card("R2 nit")))
    _plant(host, "round 1 · start", "round 1 · debt — written 0001·R2")
    host.primary = str(host.primary)  # type: ignore[assignment]  # ty: ignore[invalid-assignment]
    assert converge["debted"](context).total == 1


# --- answered and behind -------------------------------------------------------------


def _cap(sha: str, mark: str | None = None) -> statuslog.Run:
    """Return a run halted at `sha` after its `start`, a halt of no pre-round kind."""
    return statuslog.Run(
        mark,
        [
            statuslog.Event(2, "halt", f"cap reached — R1 · head {sha}"),
            statuslog.Event(1, "start", "x"),
        ],
    )


def _judged(host: Host, at: str, *, adversarial: str | None = None) -> None:  # noqa: F811
    host.write("conformance", findings("conformance", at))
    host.write("adversarial", findings("adversarial", adversarial or at))


def test_answered_names_the_judged_head_for_a_commit_past_the_halts_head(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    halted = _head(host)
    _commit(host.tree, {"src/b.py": "B = 1\n"}, "feat(0001-a): two")
    _judged(host, halted)
    assert converge["answered"](context, _cap(halted)) == halted
    # a judged head that is not the halt's, and no amend commit between: unanswered
    _judged(host, _head(host))
    assert converge["answered"](context, _cap(halted)) is None


def test_answered_takes_an_amend_commit_as_an_answer_to_a_halt(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    halted = _head(host)
    _amend(host)
    _judged(host, SHA)
    assert converge["answered"](context, _cap(halted)) == SHA
    # two files at two heads: no answer, though an amend stands
    _judged(host, SHA, adversarial="b" * 40)
    assert converge["answered"](context, _cap(halted)) is None
    _judged(host, SHA)
    # one plain commit after the amend does not take it back
    _commit(host.tree, {"src/b.py": "B = 1\n"}, "feat(0001-a): two")
    assert converge["answered"](context, _cap(halted)) == SHA


def test_answered_is_none_at_the_halts_own_head_and_off_the_chain(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    first = _head(host)
    _judged(host, first)
    assert converge["answered"](context, _cap(first)) is None
    _commit(host.tree, {"src/b.py": "B = 1\n"}, "feat(0001-a): two")
    branch = _git(host.tree, "branch", "--show-current")
    _git(host.tree, "checkout", "-q", "-b", "side", first)
    side = _commit(host.tree, {"src/c.py": "C = 1\n"}, "feat(0001-a): side")
    _git(host.tree, "checkout", "-q", branch)
    _judged(host, side)
    # `judged` is the halt's head, but the halt's head is no ancestor of HEAD
    assert converge["answered"](context, _cap(side)) is None


def test_answered_is_none_for_each_missing_ground(host: Host) -> None:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    halted = _head(host)
    _commit(host.tree, {"src/b.py": "B = 1\n"}, "feat(0001-a): two")
    _judged(host, halted)
    assert converge["answered"](context, _cap(halted)) == halted
    # the halt names no head
    nameless = statuslog.Run(
        None,
        [statuslog.Event(2, "halt", "cap reached"), statuslog.Event(1, "start", "x")],
    )
    assert converge["answered"](context, nameless) is None
    # a halt before round 1 (no `start`)
    early = statuslog.Run(None, [statuslog.Event(1, "halt", f"x · head {halted}")])
    assert converge["answered"](context, early) is None
    # a grant's run is no pre-round halt even with no `start`
    assert converge["answered"](context, statuslog.Run("grant", early.events)) == halted
    # one file only
    (host.folder() / "adversarial.md").unlink()
    assert converge["answered"](context, _cap(halted)) is None
    # two files at two heads
    _judged(host, halted, adversarial=_head(host))
    assert converge["answered"](context, _cap(halted)) is None


def test_behind_names_the_head_both_clean_files_judged_when_it_is_not_head(
    host: Host,  # noqa: F811
) -> None:
    converge = _converge()
    context = _pin_context(converge, host)
    first = _head(host)
    _commit(host.tree, {"src/b.py": "B = 1\n"}, "feat(0001-a): two")
    _judged(host, first)
    assert converge["behind"](context) == first
    # a file judged at HEAD: not behind
    _judged(host, _head(host))
    assert converge["behind"](context) is None
    # two files at two heads, neither HEAD
    _judged(host, first, adversarial=SHA)
    assert converge["behind"](context) is None
    # a file not clean
    card = _card("S1 blocking", size=_DESIGN)
    host.write("conformance", findings("conformance", first))
    host.write(
        "adversarial",
        findings(
            "adversarial",
            first,
            verdict="changes-requested",
            open_blocking=1,
            body=card,
        ),
    )
    assert converge["behind"](context) is None
    # one file only
    (host.folder() / "adversarial.md").unlink()
    assert converge["behind"](context) is None


# --- the shapes of the old debt file, read through `debt` and `_old` ----------------


def _file_r2(host: Host, title: str = "It breaks") -> tuple[dict[str, Any], Any]:  # noqa: F811
    converge = _converge()
    context = _pin_context(converge, host)
    body = _card("R2 nit", size=_DESIGN).replace("It breaks", title)
    host.write("conformance", findings("conformance", _head(host), body=body))
    host.write("adversarial", findings("adversarial", _head(host)))
    return converge, context


def test_debt_over_a_file_that_reads_keeps_what_it_read_and_adds_the_section(
    host: Host,  # noqa: F811
) -> None:
    # turns: G24 — the old file is read strictly and never written; the card is a file.
    old = "- **0000·R1 — t**\n  - **Status:** open\n"
    cases: dict[str, tuple[bytes | None, dict[str, bytes]]] = {
        "missing": (None, {}),
        "empty": (b"", {}),
        "no heading": (b"just text\n", {}),
        # a CRLF card is copied in with LF ends
        "crlf": (
            b"# Debt\r\n\r\n## 0000-z\r\n\r\n" + old.replace("\n", "\r\n").encode(),
            {"0000-R1.md": old.encode()},
        ),
    }
    start = _head(host)
    folder = host.tree / ".factory" / "debt"
    for label, (data, copied) in cases.items():
        _git(host.tree, "reset", "-q", "--hard", start)
        converge, context = _file_r2(host)
        path = _debt(host)
        path.unlink(missing_ok=True)
        if data is not None:
            path.write_bytes(data)
        paid = converge["debt"](context)
        assert paid.written == ["0001·R2"], label
        card = (folder / "0001-R2.md").read_bytes()
        assert card.startswith(b"- **0001\xc2\xb7R2 \xe2\x80\x94 It breaks**\n"), label
        for name, text in copied.items():
            assert (folder / name).read_bytes() == text, label
        assert path.read_bytes() == data if data is not None else not path.exists()
    # a bad byte, or a file over 262,144 bytes, is a file the step cannot read
    for data, why in ((b"\xff\xfe", "it is not UTF-8"), (b"a" * 262_145, "over")):
        _git(host.tree, "reset", "-q", "--hard", start)
        converge, context = _file_r2(host)
        _debt(host).write_bytes(data)
        with pytest.raises(converge["Halt"]) as halted:
            converge["debt"](context)
        assert str(halted.value).startswith(f"{UNREAD} .minions/debt.md: ")
        assert why in str(halted.value)


def test_debt_over_a_link_a_dangling_link_and_a_folder_halts_before_any_lock(
    host: Host,  # noqa: F811
) -> None:
    for label, reason in (
        ("link", "it is a link"),
        ("dangling", "it is a link"),
        ("folder", "it is not a file"),
    ):
        converge, context = _file_r2(host)
        path = _debt(host)
        if path.is_symlink() or path.is_file():
            path.unlink()
        elif path.is_dir():
            path.rmdir()
        if label == "link":
            (path.parent / "t.md").write_text("# Debt\n")
            path.symlink_to(path.parent / "t.md")
        elif label == "dangling":
            path.symlink_to(path.parent / "nowhere")
        else:
            path.mkdir()
        with pytest.raises(converge["Halt"]) as halted:
            converge["debt"](context)
        # turns: G26 — the debt step's halt names the file it read, whatever the shape.
        assert str(halted.value) == f"{UNREAD} .minions/debt.md: {reason}", label
        assert not (path.parent / "debt.lock").exists(), label
        assert not any(" · debt — " in e for e in _events(host)), label
        if path.is_symlink():
            path.unlink()
        else:
            path.rmdir()


def _events(host: Host) -> list[str]:  # noqa: F811
    return (host.folder() / "status_log.md").read_text().splitlines()


def test_debt_text_over_a_fifo_halts_not_a_file_in_a_child_process(
    tmp_path: Path,
) -> None:
    fifo = tmp_path / ".minions" / "debt.md"
    fifo.parent.mkdir()
    os.mkfifo(fifo)
    code = (
        "import sys, runpy\n"
        "from pathlib import Path\n"
        f"sys.path.insert(0, {str(Path(mflib.debtfile.__file__).parent.parent)!r})\n"
        f"m = runpy.run_path({str(_converge_path())!r})\n"
        "try:\n"
        "    m['_old'](Path(sys.argv[1]))\n"
        "except m['Halt'] as e:\n"
        "    print('Halt', e)\n"
    )
    done = subprocess.run(
        [sys.executable, "-c", code, str(tmp_path)],
        capture_output=True,
        text=True,
        timeout=30,
    )
    # turns: G26 — the debt step's halt names the old file it read.
    assert done.stdout == f"Halt {UNREAD} .minions/debt.md: it is not a file\n"


def _converge_path() -> Path:
    return (
        Path(__file__).resolve().parent.parent
        / "skills/mf-converge/scripts/converge.py"
    )


def test_debt_files_a_card_whose_title_holds_the_dash_twice_unchanged(
    host: Host,  # noqa: F811
) -> None:
    converge, context = _file_r2(host, "A — B — C")
    assert converge["debt"](context).written == ["0001·R2"]
    # turns: G2 — the card is its own file, its title as filed.
    text = _cards_of(host.tree)["0001·R2"]
    assert text.startswith("- **0001·R2 — A — B — C**\n")
    assert mflib.debtfile.ids(text) == ["0001·R2"]
    assert mflib.debtfile.card_id(mflib.debtfile.blocks(text)[0]) == "0001·R2"
