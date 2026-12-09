"""Hold each skill file's commit prose equal to `commits.py`, its marks to the command.

Why: 0176-subjects design D7, 0180-mark-writer design D8.
"""

import re
from pathlib import Path

import pytest
from mflib import commits, marks

_REPO = Path(__file__).resolve().parent.parent
_CHANGE = "<change-id>"
_IN_CHANGE = commits.trailer(commits.CHANGE, _CHANGE)

# Rows of (skill files, texts each file holds), at the prose's own placeholders.
CONTRACTS: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = (
    (
        ("skills/mf-cut-change/SKILL.md",),
        (commits.amend(_CHANGE), commits.land(_CHANGE), _IN_CHANGE),
    ),
    (
        ("skills/mf-rescue/SKILL.md",),
        (
            commits.amend(_CHANGE),
            _IN_CHANGE,
            commits.trailer(commits.RESCUE, "<sub-task>"),
            commits.trailer(commits.DECIDED, commits.BY_RESCUE),
        ),
    ),
    (
        ("skills/mf-supervise/SKILL.md",),
        (
            commits.amend(_CHANGE),
            _IN_CHANGE,
            commits.trailer(commits.SUPERVISOR, "<sub-task, or the stage>"),
            commits.trailer(commits.DECIDED, commits.BY_SUPERVISOR),
        ),
    ),
    (
        ("skills/mf-release/SKILL.md",),
        (commits.amend(_CHANGE), commits.release("<tag>"), _IN_CHANGE),
    ),
    (
        ("skills/mf-integrate/SKILL.md",),
        (
            commits.integrate("<default-branch>", "<branch>"),
            _IN_CHANGE,
            "<path>" + commits.TEST_FIXED + " — ",
        ),
    ),
    (
        ("skills/mf-simplify/SKILL.md", "skills/mf-build/SKILL.md"),
        (commits.simplify(_CHANGE), _IN_CHANGE),
    ),
    (
        ("skills/mf-converge/references/generic-conformance.md",),
        (commits.simplify(_CHANGE),),
    ),
    (
        ("skills/mf-converge/references/fix.md",),
        (commits.trailer(commits.PLAN_TEXT, "<card ids>"), _IN_CHANGE),
    ),
    (
        ("skills/mf-converge/references/worker.md",),
        (commits.trailer(commits.PLAN_TEXT, "<card ids>"),),
    ),
)


# Rows of (skill file, the marks it commands through `conduct.py mark`).
MARKED: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("skills/mf-build/SKILL.md", (marks.BUILD_CLOSING, marks.BUILD_HALT)),
    ("skills/mf-cut-change/SKILL.md", (marks.CUT_HALT,)),
    ("skills/mf-integrate/SKILL.md", (marks.INTEGRATE_RED,)),
    ("skills/mf-release/SKILL.md", (marks.RELEASE_FLAG, marks.RELEASE_HELD)),
    ("skills/mf-rescue/SKILL.md", (marks.RESCUE,)),
    ("skills/mf-supervise/SKILL.md", (marks.INTEGRATE_SETTLED,)),
)


def check_contracts(
    root: Path,
    contracts: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = CONTRACTS,
) -> list[str]:
    """Return `<file> lacks <text>` for each builder text a skill file does not hold.

    e.g. `["skills/mf-release/SKILL.md lacks chore(release): <tag>"]`
    """
    return [
        f"{file} lacks {text}"
        for files, texts in contracts
        for file in files
        for text in texts
        if text not in (root / file).read_text(encoding="utf-8")
    ]


def check_marked(
    root: Path, rows: tuple[tuple[str, tuple[str, ...]], ...] = MARKED
) -> list[str]:
    """Return a line for each mark a skill file does not command or writes by hand.

    e.g. `["a/SKILL.md lacks conduct.py mark <change-id> build.halt"]`
    """
    found = []
    for file, names in rows:
        text = (root / file).read_text(encoding="utf-8")
        for name in names:
            if f"conduct.py mark {_CHANGE} {name}" not in text:
                found.append(f"{file} lacks conduct.py mark {_CHANGE} {name}")
            by_hand = rf"\bwrite\s+`\.minions/changes/{_CHANGE}/{re.escape(name)}`"
            if re.search(by_hand, text, re.IGNORECASE):
                found.append(f"{file} writes {name} by hand")
    return found


def test_each_skill_file_holds_each_builder_text() -> None:
    assert check_contracts(_REPO) == []


def test_each_skill_file_calls_the_command_for_its_marks() -> None:
    assert check_marked(_REPO) == []


@pytest.mark.parametrize(
    ("prose", "expected"),
    [
        (
            "Run conduct.py mark <change-id> build.closing.\n",
            ["SKILL.md lacks conduct.py mark <change-id> build.halt"],
        ),
        (
            "conduct.py mark <change-id> build.closing\n"
            "conduct.py mark <change-id> build.halt\n"
            "Write\n`.minions/changes/<change-id>/build.halt` by hand.\n",
            ["SKILL.md writes build.halt by hand"],
        ),
    ],
)
def test_a_planted_prose_that_does_not_call_the_command_fails_naming_the_mark(
    tmp_path: Path, prose: str, expected: list[str]
) -> None:
    (tmp_path / "SKILL.md").write_text(prose, encoding="utf-8")
    rows = (("SKILL.md", (marks.BUILD_CLOSING, marks.BUILD_HALT)),)
    assert check_marked(tmp_path, rows) == expected


def test_a_planted_prose_that_calls_the_command_for_each_mark_passes(
    tmp_path: Path,
) -> None:
    (tmp_path / "SKILL.md").write_text(
        "conduct.py mark <change-id> build.closing\n"
        "conduct.py mark <change-id> build.halt writes `build.halt`.\n",
        encoding="utf-8",
    )
    rows = (("SKILL.md", (marks.BUILD_CLOSING, marks.BUILD_HALT)),)
    assert check_marked(tmp_path, rows) == []


def test_a_planted_prose_that_differs_fails_naming_the_file_and_the_text(
    tmp_path: Path,
) -> None:
    (tmp_path / "SKILL.md").write_text(
        f"docs(<id>): amend the change directory\n{_IN_CHANGE}\n",
        encoding="utf-8",
    )
    contracts = ((("SKILL.md",), (commits.amend(_CHANGE), _IN_CHANGE)),)
    assert check_contracts(tmp_path, contracts) == [
        "SKILL.md lacks docs(<change-id>): amend the change directory"
    ]


def test_a_prose_that_holds_each_text_passes(tmp_path: Path) -> None:
    (tmp_path / "SKILL.md").write_text(
        f"{commits.amend(_CHANGE)}\n{_IN_CHANGE}\n", encoding="utf-8"
    )
    contracts = ((("SKILL.md",), (commits.amend(_CHANGE), _IN_CHANGE)),)
    assert check_contracts(tmp_path, contracts) == []
