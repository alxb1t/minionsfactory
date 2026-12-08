"""The line's own words, pinned by literal.

Why: 0174-names design D1.
"""

import types

import pytest
from mflib import line

_CHECKERS = (
    "converge-conformance",
    "converge-adversarial",
    "converge-shadow-conformance",
    "converge-shadow-adversarial",
)
_TABLES = {
    "STATIONS": (
        "build",
        "converge",
        "integrate",
        "release",
        "rescue",
        "cut",
        "supervise",
    ),
    "CONDUCTOR_STATIONS": ("build", "converge", "integrate", "release"),
    "BRIEF_STATIONS": ("build", "converge", "release", "cut"),
    "METRIC_STATIONS": (
        "build",
        "converge",
        "integrate",
        "release",
        "rescue",
        "supervise",
    ),
    "MAILBOX_CHECKERS": _CHECKERS,
    "ROLES": ("conformance", "adversarial"),
    "EXECUTORS": ("claude", "codex"),
    "BUMPS": ("minor", "patch"),
    "RATINGS": ("hard", "moderate"),
    "HALTS": ("integrating", "released", "human", "converge-halted"),
    "NEEDS_YOU": ("human", "integrating", "released"),
}
_SUBSETS = {
    "CONDUCTOR_STATIONS": "STATIONS",
    "BRIEF_STATIONS": "STATIONS",
    "METRIC_STATIONS": "STATIONS",
    "NEEDS_YOU": "HALTS",
}


@pytest.mark.parametrize("name", _TABLES)
def test_each_table_holds_its_words(name: str) -> None:
    assert getattr(line, name) == _TABLES[name]


@pytest.mark.parametrize(("name", "parent"), _SUBSETS.items())
def test_each_subset_stays_inside_its_parent(name: str, parent: str) -> None:
    assert set(getattr(line, name)) <= set(getattr(line, parent))


@pytest.mark.parametrize("name", _TABLES)
def test_each_table_is_a_frozen_tuple(name: str) -> None:
    assert type(getattr(line, name)) is tuple


def test_the_prefixes_name_a_card_id_letter_for_each_role() -> None:
    assert dict(line.PREFIXES) == {"conformance": "R", "adversarial": "S"}
    assert tuple(line.PREFIXES) == line.ROLES


def test_the_role_of_a_prefix_is_the_inverse_of_the_prefixes() -> None:
    assert dict(line.ROLE_OF) == {"R": "conformance", "S": "adversarial"}
    assert {line.ROLE_OF[line.PREFIXES[role]] for role in line.ROLES} == set(line.ROLES)
    assert {line.PREFIXES[line.ROLE_OF[prefix]] for prefix in line.ROLE_OF} == set(
        line.ROLE_OF
    )


@pytest.mark.parametrize("name", ["PREFIXES", "ROLE_OF"])
def test_each_map_is_read_only(name: str) -> None:
    table = getattr(line, name)

    assert isinstance(table, types.MappingProxyType)
    with pytest.raises(TypeError):
        table["x"] = "y"


def test_the_slug_and_the_change_id_take_a_name_and_refuse_the_rest() -> None:
    assert line.SLUG.pattern == "[a-z0-9]+(?:-[a-z0-9]+)*"
    assert line.CHANGE_ID.pattern == r"(\d+)-([a-z0-9]+(?:-[a-z0-9]+)*)"
    assert line.SLUG.fullmatch("a-b")
    assert (found := line.CHANGE_ID.fullmatch("0174-names-x"))
    assert found.groups() == ("0174", "names-x")
    for refused in ("a", "0001-", "0001-A", "0001--a", "0001-a\n", "0001-a x"):
        assert not line.CHANGE_ID.fullmatch(refused), refused
    for refused in ("", "-a", "a-", "A", "a--b"):
        assert not line.SLUG.fullmatch(refused), refused


def test_the_remote_call_settings_hold() -> None:
    assert line.GIT_TIMEOUT == 60
    assert line.SSH_COMMAND == "ssh -o ConnectTimeout=15 -o BatchMode=yes"
