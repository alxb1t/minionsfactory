"""The halt kinds' words: each builder's text, the predicates, the moved constants."""

import pytest
from mflib import halts


@pytest.mark.parametrize(
    ("word", "text", "found"),
    [
        ("cap reached", "cap reached, R1 open", True),
        ("cap reached", "re-plan: R1 · cap reached", True),
        ("cap reached", "amend needed — R1", False),
        ("", "", True),
    ],
    ids=["at-the-start", "inside", "absent", "empty"],
)
def test_holds_finds_the_word_anywhere(word: str, text: str, found: bool) -> None:
    assert halts.holds(word, text) is found


@pytest.mark.parametrize(
    ("word", "text", "found"),
    [
        ("cap reached", "cap reached, R1 open", True),
        ("cap reached", "re-plan: R1 · cap reached", False),
        ("cap reached", "amend needed — R1", False),
        ("", "", True),
    ],
    ids=["at-the-start", "inside", "absent", "empty"],
)
def test_leads_finds_the_word_at_the_start_only(
    word: str, text: str, found: bool
) -> None:
    assert halts.leads(word, text) is found


def test_the_words_of_each_kind() -> None:
    assert (halts.CAP, halts.AMEND, halts.VERIFY, halts.LIMIT) == (
        "cap reached",
        "amend needed",
        "verify: halt",
        "usage limit",
    )
    assert (halts.LIMITED, halts.REPLAN, halts.CONFLICT) == (
        "a usage limit",
        "re-plan",
        "semantic conflict",
    )
    assert (halts.AMEND_LEAD, halts.REPLAN_LEAD) == ("amend needed — ", "re-plan: ")
    assert (halts.DROP, halts.RESUME, halts.CUT) == (
        "release: drop — ",
        "release: resume — ",
        "cut_check: halt — ",
    )


def test_cap_blockers_names_the_blockers_alone() -> None:
    assert halts.cap_blockers(["R1", "R2"], [], []) == "cap reached, R1, R2 open"


def test_cap_blockers_adds_the_security_ids_and_the_pickup() -> None:
    text = halts.cap_blockers(["R1", "S1"], ["S1"], ["R3"])
    assert text == "cap reached, R1, S1 open · security S1 · pickup R3"


def test_cap_blockers_adds_the_pickup_without_security_ids() -> None:
    assert halts.cap_blockers(["R1"], [], ["R3", "R4"]) == (
        "cap reached, R1 open · pickup R3, R4"
    )


def test_cap_fix_names_why_the_gate_is_red() -> None:
    assert halts.cap_fix("the gate is red, exit 1") == (
        "cap reached — the gate is red, exit 1 after one more fix pass"
    )


def test_amend_needed_names_its_cards() -> None:
    assert halts.amend_needed("R1, S2") == "amend needed — R1, S2"


def test_verify_halt_names_its_sub_tasks() -> None:
    assert halts.verify_halt("1.1, 1.2") == "verify: halt — 1.1, 1.2"


def test_stopped_names_the_cause_and_when_it_resets() -> None:
    assert halts.stopped(halts.LIMITED, " · resets 5:50 PM") == (
        " · stopped by a usage limit · resets 5:50 PM"
    )


def test_stopped_names_the_cause_alone() -> None:
    assert halts.stopped("a codex failure") == " · stopped by a codex failure"


def test_fixer_limited_names_when_it_resets() -> None:
    assert halts.fixer_limited("5:50 PM") == (
        "codex usage limit — the fixer · resets 5:50 PM"
    )


def test_fixer_limited_adds_the_window_as_given() -> None:
    assert halts.fixer_limited("5:50 PM", " · the 5h window") == (
        "codex usage limit — the fixer · resets 5:50 PM · the 5h window"
    )


def test_replan_names_the_refused_cards() -> None:
    assert halts.replan("R1 S1") == "re-plan: R1 S1"


def test_conflict_names_its_note() -> None:
    assert halts.conflict("integrate") == "semantic conflict: integrate.md"


def test_conflict_held_names_its_note() -> None:
    assert halts.conflict_held("integrate") == (
        "integrate halted — semantic conflict, see integrate.md"
    )


def test_drop_and_resume_name_the_tag() -> None:
    assert halts.drop("v0.2.0") == "release: drop — v0.2.0 and its commit"
    assert halts.resume("v0.2.0") == "release: resume — v0.2.0"


def test_cut_halt_names_the_row_and_why() -> None:
    assert halts.cut_halt("I4 — why") == "cut_check: halt — I4 — why"


def test_a_builder_text_is_led_by_its_kind() -> None:
    assert halts.leads(halts.CAP, halts.cap_blockers(["R1"], [], []))
    assert halts.leads(halts.CAP, halts.cap_fix("the gate is red"))
    assert halts.leads(halts.AMEND_LEAD, halts.amend_needed("R1"))
    assert halts.leads(halts.VERIFY, halts.verify_halt("1.1"))
    assert halts.leads(halts.REPLAN_LEAD, halts.replan("R1"))
    assert halts.leads(halts.CONFLICT, halts.conflict("a"))
    assert halts.leads(halts.DROP, halts.drop("v0.2.0"))
    assert halts.leads(halts.RESUME, halts.resume("v0.2.0"))
    assert halts.leads(halts.CUT, halts.cut_halt("I4 — why"))
    assert halts.holds(halts.CONFLICT, halts.conflict_held("a"))
    assert halts.holds(halts.LIMIT, halts.stopped(halts.LIMITED))
    assert halts.holds(halts.LIMIT, halts.fixer_limited("5 PM"))


def test_final_is_the_lead_of_a_final_halt() -> None:
    assert halts.FINAL == "final — "


def test_debt_step_holds_the_two_leads() -> None:
    assert halts.DEBT_STEP == ("debt step —", "debt step · unreadable —")


@pytest.mark.parametrize(
    ("text", "found"),
    [
        ("converge-fix-r1 worker exit 1", True),
        ("converge-fix-r1 worker exit -9", True),
        ("converge worker timed out after 60s", True),
        ("gate_run.py exit 2", False),
        ("worker exit x", False),
    ],
    ids=["exit", "signal", "timeout", "no-worker", "no-number"],
)
def test_worker_matches_a_worker_exit_or_timeout(text: str, found: bool) -> None:
    assert (halts.WORKER.search(text) is not None) is found
