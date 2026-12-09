"""Hold each skill file's commit subject and trailer prose equal to `commits.py`.

Why: 0176-subjects design D7.
"""

from pathlib import Path

from mflib import commits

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


def test_each_skill_file_holds_each_builder_text() -> None:
    assert check_contracts(_REPO) == []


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
