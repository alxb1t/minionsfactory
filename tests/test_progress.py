"""The readers of `tasks.md`'s `## Progress`, each pinned as it reads today.

Why: 0184-plan-files design D8.
"""

import importlib.util
import runpy
import subprocess
from pathlib import Path
from types import ModuleType

import pytest
from conduct_load import conduct as _conduct
from mflib import progress

_REPO = Path(__file__).resolve().parent.parent
_SKILLS = _REPO / "skills"
_CUT_CHECK = _SKILLS / "mf-cut-change" / "scripts" / "cut_check.py"
_PLAN_CHECK = _SKILLS / "mf-converge" / "scripts" / "plan_check.py"
_INTEGRATE = _SKILLS / "mf-integrate" / "scripts" / "integrate.py"
_VIEWER = _SKILLS / "mf-ui" / "scripts" / "viewer.py"
_METRICS = _SKILLS / "mf-build" / "scripts" / "metrics.py"

_LINES = [
    "- [x] 1 — Ticked · hard",
    "- [ ] 2 — Open · moderate",
    "  - [ ] 3 — Indented · hard",
    "- [ ] 4 — ",
    "- [ ] 5 — Bare",
    "- [X] 6 — Capital · hard",
    "- [ ] 7 — **HUMAN** Sign · hard",
]
_TASKS = "\n".join(
    ["# Plan — tasks", "", "Build it.", "", "## Progress", "", *_LINES, ""]
    + ["```text", "- [ ] 9 — **HUMAN** Fenced in the list · hard", "```", ""]
    + ["## 1 — Ticked", "", "- [x] 1.1 A task.", "  Verify: `true` exits `0`."]
    + ["- [ ] 1.2 Another.", "  Verify: `true` exits `0`.", "  - [x] 1.3 Indented."]
    + ["", "## 2 — Open", "", "- [ ] 2.1 A task.", "  Verify: `true` exits `0`."]
    + ["", "```text", "- [ ] 8 — **HUMAN** Fenced · hard", "```", ""]
)
_PHASES = [
    progress.Phase("1", "Ticked", "hard", True),
    progress.Phase("2", "Open", "moderate", False),
    progress.Phase("5", "Bare", None, False),
    progress.Phase("7", "**HUMAN** Sign", "hard", False),
]


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _committed(root: Path, change: str, tasks: str) -> None:
    """Commit `tasks.md` of `change` at the root of a new repository."""
    path = root / "openspec" / "changes" / change / "tasks.md"
    path.parent.mkdir(parents=True)
    path.write_text(tasks)
    _git(root, "init", "-q", "-b", "main")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")


def test_the_cut_check_pins_the_progress_list() -> None:
    cut = _load("cut_check", _CUT_CHECK)
    tasks = cut.Change("x", Path("x"), "", "", _TASKS)
    plan = cut._plan()
    assert cut.row_i4(tasks, plan) == (
        "phase 5 lacks ` · moderate` or ` · hard`"
        " · phase 5 has no `## 5 — …` section"
        " · phase 7 has no `## 7 — …` section"
    )
    assert cut.row_i14(tasks) == (
        "phase 7 is marked for a person: a person's step follows the release"
    )
    assert (
        cut.row_i14(cut.Change("x", Path("x"), "", "", "# T\n\n## Progress\n")) is None
    )

    kept = [f"## {title}" for title in cut.PROPOSAL_HEADINGS]
    design = [f"## {title}" for title in cut.DESIGN_HEADINGS]
    held = cut.Change("x", Path("x"), "\n".join(kept), "\n".join(design), _TASKS)
    assert cut.row_a1(held) is None
    other = _TASKS.replace("## 2 — Open", "## Notes")
    assert cut.row_a1(held._replace(tasks=other)) == (
        "tasks.md headings are not `## Progress`, then `## N — Title`"
    )


def test_the_plan_check_converge_and_integrate_pin_the_list(tmp_path: Path) -> None:
    plan_check = _load("plan_check", _PLAN_CHECK)
    assert plan_check.phases(_TASKS) == ({1}, {7})

    integrate = runpy.run_path(str(_INTEGRATE))
    _committed(tmp_path, "0184-x", _TASKS)
    _git(tmp_path, "branch", "0184-x")
    assert integrate["unready"](tmp_path, "0184-x", tmp_path) == "phase 2 unticked"
    _git(tmp_path, "checkout", "-q", "0184-x")
    (tmp_path / "openspec/changes/0184-x/tasks.md").write_text("# T\n\n## Progress\n")
    _git(tmp_path, "commit", "-aq", "-m", "empty")
    assert (
        integrate["unready"](tmp_path, "0184-x", tmp_path)
        == "tasks.md has no ## Progress list"
    )


def test_the_conductor_and_viewer_pin_the_list(tmp_path: Path) -> None:
    conduct = _conduct()
    _committed(tmp_path, "0184-x", _TASKS)
    assert conduct["_progress"](tmp_path, "0184-x") == _PHASES
    assert conduct["_unticked"](tmp_path, "0184-x") == _PHASES[1]

    viewer = runpy.run_path(str(_VIEWER))
    assert viewer["_count"](_TASKS, "1") == (1, 2)
    assert viewer["_count"](_TASKS, "2") == (0, 1)
    assert viewer["_count"](_TASKS, "9") == (0, 0)
    assert viewer["_count"](None, "1") == (None, None)


def test_the_collector_pins_the_phase_count(tmp_path: Path) -> None:
    metrics = _load("metrics", _METRICS)
    _committed(tmp_path, "0184-x", _TASKS)
    derived = metrics._derived(tmp_path, "0184-x", "HEAD", "HEAD")
    assert derived == {
        "diff-lines": {"value": 0},
        "diff-files": {"value": 0},
        "phases": {"value": 4},
    }


_READ = [
    ("- [ ] 1 — One · hard", progress.Phase("1", "One", "hard", False)),
    ("- [x] 12 — Two · moderate", progress.Phase("12", "Two", "moderate", True)),
    ("- [ ] 3 — No rating", progress.Phase("3", "No rating", None, False)),
    ("- [ ] 4 — Odd · other", progress.Phase("4", "Odd · other", None, False)),
    (
        "- [ ] 5 — A · hard · moderate",
        progress.Phase("5", "A · hard", "moderate", False),
    ),
    ("- [ ] 6 — Padded · hard   ", progress.Phase("6", "Padded", "hard", False)),
    ("- [ ] 7 — ", None),
    ("- [ ] 7 —", None),
    ("  - [ ] 8 — Indented · hard", None),
    ("- [X] 9 — Capital · hard", None),
    ("- [ ] x — Letter · hard", None),
    ("- [ ] 10 - Dash · hard", None),
    ("1 — Bare · hard", None),
]


@pytest.mark.parametrize(("line", "expected"), _READ)
def test_a_line_reads_as_the_one_reading_of_the_list(
    line: str, expected: progress.Phase | None
) -> None:
    found = progress.phases(f"# T\n\n## Progress\n\n{line}\n")
    assert found == ([] if expected is None else [expected])


_SECTIONS = [
    ("# T\n\n- [ ] 1 — Before · hard\n", []),
    ("## Progress\n- [ ] 1 — A · hard\n## 1 — A\n- [ ] 2 — After · hard\n", ["1"]),
    ("## Notes\n- [ ] 1 — Other · hard\n## Progress\n- [ ] 2 — B · hard\n", ["2"]),
    (
        "## Progress\n- [ ] 1 — A\n```\n- [ ] 2 — B\n## Progress\n```\n- [ ] 3 — C\n",
        ["1", "3"],
    ),
    ("```\n## Progress\n- [ ] 1 — Fenced\n```\n## Progress\n- [ ] 2 — B\n", ["2"]),
    ("## Progress\n- [ ] 1 — A\n```\n## 1 — Fenced\n```\n- [ ] 2 — B\n", ["1", "2"]),
    ("## Progress\n- [ ] 1 — A\n## Progress\n- [ ] 2 — Again\n", ["1"]),
    ("  ```\n- [ ] 1 — Hidden\n  ```\n## Progress\n- [ ] 2 — B\n", ["2"]),
]


@pytest.mark.parametrize(("tasks", "numbers"), _SECTIONS)
def test_the_list_is_the_progress_section_alone_with_fences_skipped(
    tasks: str, numbers: list[str]
) -> None:
    assert [phase.number for phase in progress.phases(tasks)] == numbers


def test_only_a_line_feed_ends_a_phase_line() -> None:
    crlf = "## Progress\r\n\r\n- [ ] 1 — Setup\r\n- [x] 2 — Done\r\n"
    assert [phase.number for phase in progress.phases(crlf)] == ["1", "2"]
    for mark in ("\x0b", "\x0c", "\x1c", "\x85", " ", " "):
        forged = f"## Progress\n\n- [ ] 1 — Setup{mark}- [x] 2 — Done\n"
        assert progress.phases(forged) == [
            progress.Phase("1", f"Setup{mark}- [x] 2 — Done", None, False)
        ]


def test_the_unticked_phases_keep_their_order() -> None:
    assert progress.unticked(_PHASES) == [_PHASES[1], _PHASES[2], _PHASES[3]]
    assert progress.unticked([_PHASES[0]]) == []
    assert progress.unticked([]) == []


def test_a_phase_with_no_rating_is_hard() -> None:
    assert [progress.rating(phase) for phase in _PHASES] == [
        "hard",
        "moderate",
        "hard",
        "hard",
    ]


def test_a_phase_is_a_persons_when_its_title_holds_the_mark() -> None:
    assert [progress.by_person(phase) for phase in _PHASES] == [
        False,
        False,
        False,
        True,
    ]
    assert not progress.by_person(progress.Phase("1", "Human", "hard", False))


def test_a_heading_gives_the_digits_it_starts_with() -> None:
    assert progress.heading("3 — the module") == "3"
    assert progress.heading("12 — Two") == "12"
    assert progress.heading("1 Ticked") is None
    assert progress.heading("Progress") is None
    assert progress.heading("x 3 — late") is None


def test_the_counts_are_the_ticked_and_all_subtasks_of_one_phase() -> None:
    assert progress.counts(_TASKS, "1") == (1, 2)
    assert progress.counts(_TASKS, "2") == (0, 1)
    assert progress.counts(_TASKS, "3") == (0, 0)
    assert progress.counts("", "1") == (0, 0)
    assert progress.counts("- [x] 1.1 a\n- [x] 11.1 b\n- [ ] 1.2 c\n", "1") == (1, 2)


def test_the_scaffold_line_reads_back_as_its_phase() -> None:
    line = progress.render("4", "the module", "moderate")
    assert line == "- [ ] 4 — the module · moderate"
    tasks = f"## Progress\n\n{line}\n"
    assert progress.phases(tasks) == [
        progress.Phase("4", "the module", "moderate", False)
    ]
