"""The line's lists, pinned by literal through the name each reader keeps.

Each script loaded as a namespace, so a list that moves to the home still reads as
its reader reads it. Why: 0174-names design D11.
"""

import functools
import re
import runpy
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest
from mflib import brief as schema
from mflib import line, queue

_REPO = Path(__file__).resolve().parent.parent
_SKILLS = _REPO / "skills"
_CONDUCT = _SKILLS / "mf-ship" / "scripts" / "conduct.py"
_BRIEF = _SKILLS / "mf-plan" / "scripts" / "brief_check.py"
_RUN = _REPO / "scripts" / "metrics" / "run.py"
_REVIEW = _SKILLS / "mf-review-metrics" / "scripts" / "review_metrics.py"
_VIEWER = _SKILLS / "mf-ui" / "scripts" / "viewer.py"
_CONVERGE = _SKILLS / "mf-converge" / "scripts"
_RELEASE = _SKILLS / "mf-release" / "scripts"
_CUT = _SKILLS / "mf-cut-change" / "scripts"
_CHANGE_ID_SCRIPTS = (
    _CUT / "awake.py",
    _CUT / "cut_check.py",
    _CUT / "cut_context.py",
    _CUT / "cut_pre.py",
    _SKILLS / "mf-integrate" / "scripts" / "integrate.py",
    _RELEASE / "release.py",
    _CONDUCT,
)
_ROLES = ("conformance", "adversarial")
_CHECKERS = (
    "converge-conformance",
    "converge-adversarial",
    "converge-shadow-conformance",
    "converge-shadow-adversarial",
)


@functools.cache
def _names(path: Path) -> dict[str, Any]:
    """Return the namespace of the script at `path`, loaded once."""
    return runpy.run_path(str(path))


def test_the_conductor_lists_hold() -> None:
    conduct = _names(_CONDUCT)

    assert conduct["STATIONS"] == ("build", "converge", "integrate", "release")
    assert conduct["HALTS"] == ("integrating", "released", "human", "converge-halted")
    assert conduct["ROLES"] == _ROLES
    assert conduct["EXECUTORS"] == ("claude", "codex")


def test_the_brief_lists_hold() -> None:
    brief = vars(schema)

    assert brief["BUMPS"] == ("minor", "patch")
    assert brief["STATIONS"] == ("build", "converge", "release", "cut")
    assert brief["CHECKS"] == (*_ROLES, "fix")
    assert brief["PARTS"] == (
        "build-moderate",
        "build-close",
        "conformance",
        "adversarial",
        "fix",
        "rescue",
        "supervise",
    )
    assert brief["HOSTLESS"] == (
        "cut",
        "build-moderate",
        "build-close",
        "rescue",
        "supervise",
    )
    assert brief["SKIPPABLE"] == ("converge", *_ROLES)

    def halts(host: str) -> list[str]:
        return brief["models"](
            "1", f"build {host}a b · converge a b · release a b · cut a b"
        )

    assert halts("claude/") == []
    assert halts("codex/") == []
    assert halts("other/") == ["item 1 — not a host: `other`"]


def test_the_metric_lists_hold() -> None:
    run = _names(_RUN)
    stages = ("build", "converge", "catch-up", "integrate")

    assert run["STATIONS"] == (
        "build",
        "converge",
        "integrate",
        "release",
        "rescue",
        "supervise",
    )
    assert run["CHECKERS"] == _CHECKERS
    assert run["STAGES"] == stages
    assert run["SPENT"] == (*stages, "rescue", "supervise")
    assert run["ROLES"] == _ROLES

    review = _names(_REVIEW)

    assert review["CHECKERS"] == _CHECKERS
    assert review["STATIONS"] == (
        *("build", "converge", "integrate", "release", "rescue", "cut", "supervise"),
        *_CHECKERS,
    )
    assert review["ROLES"] == _ROLES
    assert review["CHECKED"] == {
        "conformance": (("blocking",), "review", "R"),
        "adversarial": (("critical", "high"), "security", "S"),
    }


def _card(card: str, grade: str) -> str:
    role = "adversarial" if card.startswith("S") else "conformance"
    return (
        f"- **{card} — a finding**\n"
        f"  - **What it affects:** `{card.lower()}.py:1`\n"
        f"  - **Priority:** {grade} · {role} · stability — why.\n"
        "  - **Round:** 1\n"
        "  - **Status:** open\n"
    )


def _findings(*cards: str) -> str:
    return "---\nverdict: changes-requested\n---\n\n## Findings\n\n" + "".join(cards)


def test_the_reader_lists_hold(tmp_path: Path) -> None:
    viewer = _names(_VIEWER)

    assert viewer["ROLES"] == _ROLES
    assert viewer["NEEDS_YOU"] == ("human", "integrating", "released")
    for script in ("converge.py", "skip_stub.py"):
        assert _names(_CONVERGE / script)["ROLES"] == _ROLES
    assert _names(_RELEASE / "release.py")["ROLES"] == _ROLES

    # Overlap counts a conformance card blocking at `blocking`, an adversarial one at
    # `critical` or `high`, and no card of the other role's grade.
    held = {
        "conformance.md": _findings(
            _card("R1", "blocking"),
            _card("R2", "high"),
            _card("R3", "critical"),
            _card("R4", "nit"),
        ),
        "adversarial.md": _findings(
            _card("S1", "critical"),
            _card("S2", "high"),
            _card("S3", "blocking"),
            _card("S4", "medium"),
        ),
    }
    for name, text in held.items():
        (tmp_path / name).write_text(text)
        (tmp_path / f"shadow-{name}").write_text(_findings())

    said = _names(_CONVERGE / "overlap.py")["line"](tmp_path).split("; ")

    assert [part.split(" · blockers ")[1] for part in said] == [
        "shared 0 · primary 1 · shadow 0",
        "shared 0 · primary 2 · shadow 0",
    ]


def test_a_bump_outside_the_pair_is_refused() -> None:
    done = subprocess.run(
        [sys.executable, str(_RELEASE / "next_tag.py"), "major"],
        capture_output=True,
        text=True,
    )

    assert done.returncode == 2
    assert "invalid choice: 'major'" in done.stderr

    release = _names(_RELEASE / "release.py")
    with pytest.raises(release["Stop"]) as stop:
        release["_tag"](None, {"bump": "major"}, None)
    assert stop.value.code == 1
    assert str(stop.value) == (
        "release: halt — proposal.md: bump is major, not minor or patch"
    )

    cut_check = _names(_CUT / "cut_check.py")
    major = cut_check["Change"]("x", Path("x"), "---\nbump: major\n---\n", "", "")
    assert cut_check["row_i13"](major, None) == (
        "proposal.md opens no frontmatter with `bump: minor` or `bump: patch`"
    )


@pytest.mark.parametrize(
    "pattern",
    [
        *(_names(script)["CHANGE_ID"] for script in _CHANGE_ID_SCRIPTS),
        queue.CHANGE_ID,
    ],
    ids=[*(script.name for script in _CHANGE_ID_SCRIPTS), "queue.py"],
)
def test_each_change_id_pattern_holds(pattern: re.Pattern[str]) -> None:
    assert pattern.fullmatch("0001-a")
    assert pattern.fullmatch("0001-a-b")
    for refused in ("a", "0001-", "0001-A", "0001--a", "0001-a\n", "0001-a x"):
        assert not pattern.fullmatch(refused), refused


@pytest.mark.parametrize(
    "script",
    [*_CHANGE_ID_SCRIPTS, _CONVERGE / "gate_check.py", _BRIEF],
    ids=lambda script: script.name,
)
def test_each_change_id_is_the_homes(script: Path) -> None:
    assert _names(script)["CHANGE_ID"] is line.CHANGE_ID
    assert queue.CHANGE_ID is line.CHANGE_ID
