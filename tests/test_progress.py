"""The readers of `tasks.md`'s `## Progress`, each pinned as it reads today.

Why: 0184-plan-files design D8.
"""

import importlib.util
import runpy
import subprocess
from pathlib import Path
from types import ModuleType

from conduct_load import conduct as _conduct

_REPO = Path(__file__).resolve().parent.parent
_SKILLS = _REPO / "skills"
_CUT_CHECK = _SKILLS / "mf-cut-change" / "scripts" / "cut_check.py"
_PLAN_CHECK = _SKILLS / "mf-converge" / "scripts" / "plan_check.py"
_CONVERGE = _SKILLS / "mf-converge" / "scripts" / "converge.py"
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
    + ["## 1 — Ticked", "", "- [x] 1.1 A task.", "  Verify: `true` exits `0`."]
    + ["- [ ] 1.2 Another.", "  Verify: `true` exits `0`.", "  - [x] 1.3 Indented."]
    + ["", "## 2 — Open", "", "- [ ] 2.1 A task.", "  Verify: `true` exits `0`."]
    + ["", "```text", "- [ ] 8 — **HUMAN** Fenced · hard", "```", ""]
)
_BOXES = [
    ("x", "1", "Ticked · hard"),
    (" ", "2", "Open · moderate"),
    (" ", "4", ""),
    (" ", "5", "Bare"),
    (" ", "7", "**HUMAN** Sign · hard"),
    (" ", "8", "**HUMAN** Fenced · hard"),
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
    found = [bool(cut.PROGRESS.match(line)) for line in _LINES]
    assert found == [True, True, False, False, True, False, True]
    assert cut.PROGRESS.match(_LINES[0]).groups() == ("1", "Ticked · hard")
    assert cut.PHASE.match("1 — Ticked").group(1) == "1"
    assert cut.PHASE.match("1 Ticked") is None
    assert bool(cut.PERSON_PHASE.search("**HUMAN** Sign · hard"))
    assert cut.PERSON_PHASE.search("Human") is None

    tasks = cut.Change("x", Path("x"), "", "", _TASKS)
    plan = cut._plan()
    assert cut.row_i4(tasks, plan) == (
        "phase 3 has no `## 3 — …` section"
        " · phase 5 lacks ` · moderate` or ` · hard`"
        " · phase 5 has no `## 5 — …` section"
        " · phase 7 has no `## 7 — …` section"
    )
    assert cut.row_i14(tasks) == (
        "phase 7, 8 is marked for a person: a person's step follows the release"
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


def test_the_plan_check_converge_and_integrate_pin_the_list() -> None:
    plan_check = _load("plan_check", _PLAN_CHECK)
    found = [(m[1], m[2], m[3]) for m in plan_check.PHASE.finditer(_TASKS)]
    assert found == [
        ("x", "1", "Ticked · hard"),
        (" ", "2", "Open · moderate"),
        (" ", "3", "Indented · hard"),
        (" ", "4", ""),
        (" ", "5", "Bare"),
        (" ", "7", "**HUMAN** Sign · hard"),
        (" ", "8", "**HUMAN** Fenced · hard"),
    ]
    assert plan_check.phases(_TASKS) == ({1}, {7, 8})

    marks = [(mark, number) for mark, number, _ in _BOXES]
    converge = runpy.run_path(str(_CONVERGE))
    assert converge["PROGRESS"].findall(_TASKS) == marks
    integrate = runpy.run_path(str(_INTEGRATE))
    assert integrate["PROGRESS"].findall(_TASKS) == marks


def test_the_conductor_and_viewer_pin_the_list(tmp_path: Path) -> None:
    conduct = _conduct()
    assert conduct["PROGRESS"].findall(_TASKS) == _BOXES
    ratings = [conduct["_rating"](title) for _, _, title in _BOXES]
    assert ratings == ["hard", "moderate", "hard", "hard", "hard", "hard"]

    _committed(tmp_path, "0184-x", _TASKS)
    assert conduct["_progress"](tmp_path, "0184-x") == _BOXES
    assert conduct["_unticked"](tmp_path, "0184-x") == ("2", "Open · moderate")

    viewer = runpy.run_path(str(_VIEWER))
    titles = [viewer["SUFFIX"].sub("", title) for _, _, title in _BOXES]
    assert titles == [
        "Ticked",
        "Open",
        "",
        "Bare",
        "**HUMAN** Sign",
        "**HUMAN** Fenced",
    ]
    assert viewer["SUBTASK"].findall(_TASKS) == [("x", "1"), (" ", "1"), (" ", "2")]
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
        "phases": {"value": 5},
    }
