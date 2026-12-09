"""Unit cases of `skills/mflib/commits.py`: each builder's literal at `0001-todo`.

Why: 0176-subjects design D1, D2, D3 and D4.
"""

import pytest
from mflib import commits

_CHANGE = "0001-todo"


@pytest.mark.parametrize(
    ("built", "text"),
    [
        (commits.amend(_CHANGE), "docs(0001-todo): amend the change directory"),
        (commits.land(_CHANGE), "docs(0001-todo): land the change directory"),
        (commits.release("v0.2.0"), "chore(release): v0.2.0"),
        (
            commits.integrate("main", _CHANGE),
            "chore(integrate): merge main into 0001-todo",
        ),
        (
            commits.stack("0001-a", "abc1234def", _CHANGE),
            "chore(stack): merge 0001-a at abc1234 into 0001-todo",
        ),
        (commits.debt(_CHANGE), "chore(0001-todo): file the debt cards"),
        (commits.simplify(_CHANGE), "refactor(0001-todo): simplify"),
        (commits.MOVE, "chore(factory): move the run state to .factory/local"),
        (commits.TEST_FIXED, ": test fixed"),
    ],
)
def test_a_builder_gives_its_literal(built: str, text: str) -> None:
    assert built == text


def test_release_takes_a_tag_subject_and_refuses_the_rest() -> None:
    taken = commits.RELEASE.fullmatch("chore(release): v0.2.0")
    assert taken is not None
    assert taken[1] == "v0.2.0"
    assert commits.RELEASE.fullmatch(commits.release("v10.20.30")) is not None
    assert commits.RELEASE.fullmatch("chore(release): next") is None
    assert commits.RELEASE.fullmatch("chore(release): v0.2.0 and more") is None


def test_the_trailer_keys_and_values_are_the_prose_spellings() -> None:
    assert (
        commits.CHANGE,
        commits.RESCUE,
        commits.SUPERVISOR,
        commits.DECIDED,
        commits.PLAN_TEXT,
    ) == ("Change", "Rescue", "Supervisor", "Decided-by", "Plan-text")
    assert (commits.BY_RESCUE, commits.BY_SUPERVISOR) == ("rescue", "supervisor")
    assert commits.DECIDED_BY == ("rescue", "supervisor")


def test_a_trailer_is_its_key_and_value() -> None:
    assert commits.trailer(commits.CHANGE, _CHANGE) == "Change: 0001-todo"
    assert commits.trailer(commits.DECIDED, commits.BY_RESCUE) == "Decided-by: rescue"


@pytest.mark.parametrize(
    ("built", "text"),
    [
        (
            commits.trailers(commits.CHANGE, valueonly=True),
            "--format=%(trailers:key=Change,valueonly)",
        ),
        (
            commits.trailers(commits.RESCUE, commits.SUPERVISOR),
            "--format=%(trailers:key=Rescue)%(trailers:key=Supervisor)",
        ),
        (
            commits.trailers(commits.CHANGE, valueonly=True, separator="%x2C"),
            "--format=%(trailers:key=Change,valueonly,separator=%x2C)",
        ),
        (
            commits.trailers(commits.DECIDED, separator="%x2C"),
            "--format=%(trailers:key=Decided-by,separator=%x2C)",
        ),
    ],
)
def test_trailers_builds_the_format_argument(built: str, text: str) -> None:
    assert built == text
