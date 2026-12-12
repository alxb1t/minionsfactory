"""The cut's self-check rows: a scratch repository, a fake `openspec` on PATH.

Why: 0106-cut-scripts design D6.
"""

import importlib.util
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-cut-change" / "scripts" / "cut_check.py"
_ID = "0003-new"
_FOLDER = f"openspec/changes/{_ID}"
_FAKE = (
    "#!/bin/sh\n"
    '[ -z "$FAKE_OPENSPEC_FAIL" ] || { echo "Change is invalid" >&2; exit 1; }\n'
    "echo valid\n"
)
_JUDGED = ["I5", "I6", "I7", "I8", "I9", "I10", "I15", "I16", "P12", "P13"]
_ROWS = [
    "I2",
    "I3",
    "I4",
    "I11",
    "I12",
    "I13",
    "I14",
    "I17",
    "I18",
    "I19",
    "A1",
    "A2",
    "P9",
    "P13",
    "V1",
    "V2",
    "V3",
    "V4",
    "V5",
    "V6",
    "V7",
    "V8",
    "V9",
    "K1",
    "K2",
    "K3",
    "K4",
    "K5",
    "K6",
    "K7",
    "corpus",
]
_JUDGED_TEXTS = {
    "I5": "each `Verify:` runs on this machine, or is a fact on disk",
    "I6": "each task has one reading: files named, no `or`, things named not counted",
    "I7": "each existing file the change turns red is named in a task",
    "I8": "each phase ends on a green `make check`, the build on a green gate",
    "I9": "a delta for each behaviour change; each MODIFIED title is a requirement",
    "I10": "each file and symbol `design.md` names exists, or an `after:` adds it",
    "I15": "`**HALT CHECK**` on each sub-task whose failure means the plan is wrong",
    "I16": "each deleted or merged test is in `## Tests`, with the test that keeps it",
    "P12": "no counts in prose: read each candidate",
    "P13": "no paragraph past 3 sentences: read each candidate",
}

_PROPOSAL = """---
bump: minor
---

# Thing

One line.

## Why

Because.

## What Changes

- A thing.

## Capabilities

None.

## Impact

Edits the file `a.py`.

## Not in this change

- A thing.
"""

_DESIGN = """# Thing — design

One line.

## Context

Read at `HEAD`.

## Goals / Non-Goals

Goals.

## Decisions

| id | decision |
|---|---|
| [D1](#d1) | a thing |

### D1

The thing.

It keeps the line x.

## Tests

None.

## Dependencies

None.

## Risks / Trade-offs

None.

## Verdict

Ready.
"""

_TASKS = """# Thing — tasks

Build it.

## Progress

- [ ] 1 — First · hard
- [ ] 2 — Second · moderate

## 1 — First

- [ ] 1.1 Edit `a.py` per [D1](design.md#d1).
  Verify: `grep -n x a.py` prints a line.

## 2 — Second

- [ ] 2.1 Edit `a.py` again.
  Verify: `git tag` prints v1.
"""

_SPEC = "## ADDED Requirements\n"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("cut_check", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


cut_check = _load(_SCRIPT)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _put(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text)


def _edit(root: Path, name: str, old: str, new: str) -> None:
    path = root / _FOLDER / name
    text = path.read_text()
    assert old in text
    path.write_text(text.replace(old, new, 1))


def _repo(tmp_path: Path) -> Path:
    """Commit `a.py` in a repository on `main`, and write a clean change beside it."""
    root = tmp_path / "primary"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _put(root, "a.py", "x\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    _put(root, f"{_FOLDER}/proposal.md", _PROPOSAL)
    _put(root, f"{_FOLDER}/design.md", _DESIGN)
    _put(root, f"{_FOLDER}/tasks.md", _TASKS)
    _put(root, f"{_FOLDER}/.openspec.yaml", "schema: spec-driven\n")
    _put(root, f"{_FOLDER}/specs/thing/spec.md", _SPEC)
    return root


def _tools(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a fake `openspec` first on PATH."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake = bin_dir / "openspec"
    fake.write_text(_FAKE)
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")


def _run(
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    *argv: str,
) -> tuple[int, list[str]]:
    monkeypatch.chdir(root)
    code = cut_check.main([_ID, *argv])
    return code, capsys.readouterr().out.splitlines()


def _halted(lines: list[str]) -> list[str]:
    heads = [line.split(" — ") for line in lines if line.startswith("cut_check: halt")]
    return [head[1] for head in heads if len(head) > 2]


def _clean(tmp_path: Path) -> Path:
    """Write the clean change, its `after:` naming an open version."""
    root = _repo(tmp_path)
    _git(root, "checkout", "-q", "-b", "0002-open")
    _put(root, "b.py", "x\n")
    _git(root, "add", "b.py")
    _git(root, "commit", "-q", "-m", "open")
    _git(root, "checkout", "-q", "main")
    _edit(root, "proposal.md", "bump: minor\n", "bump: minor\nafter: [0002-open]\n")
    return root


def test_a_clean_change_prints_its_judgment_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _clean(tmp_path)
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys, "--bump", "minor")
    assert code == 0
    judged = [
        line.split(" — ")[1] for line in lines if line.startswith("cut_check: judge")
    ]
    assert [row for row in judged if row in _JUDGED] == _JUDGED
    assert lines[-1].startswith("cut_check: ready — ")
    assert "cut_check: match — 1.1: a.py:1: x" in lines
    assert not _halted(lines)


def _no_spec(root: Path) -> None:
    (root / _FOLDER / "specs" / "thing" / "spec.md").unlink()


def _no_suffix(root: Path) -> None:
    _edit(root, "tasks.md", "- [ ] 1 — First · hard", "- [ ] 1 — First")


def _prose_dependencies(root: Path) -> None:
    _edit(root, "design.md", "## Dependencies\n\nNone.", "## Dependencies\n\nA lib.")


def _ritual(root: Path) -> None:
    _edit(root, "tasks.md", "1.1 Edit `a.py`", "1.1 Run `make gate` on `a.py`")


def _bad_bump(root: Path) -> None:
    _edit(root, "proposal.md", "bump: minor", "bump: major")


def _after_not_open(root: Path) -> None:
    _edit(root, "proposal.md", "bump: minor\n", "bump: minor\nafter: [0002-gone]\n")


def _headings_out_of_order(root: Path) -> None:
    _edit(root, "design.md", "## Context", "## Background")


def _proposal_ends_elsewhere(root: Path) -> None:
    (root / _FOLDER / "proposal.md").write_text(_PROPOSAL + "\n## Extra\n\nA.\n")


def _id_outside_a_link(root: Path) -> None:
    _edit(root, "tasks.md", "per [D1](design.md#d1)", "per D1 [D1](design.md#d1)")


def _four_lines(root: Path) -> None:
    _edit(root, "tasks.md", "Edit `a.py`", "Edit `a.py`\n  a\n  b\n  c")


def _check_before_its_task(root: Path) -> None:
    old = "Edit `a.py` again.\n  Verify: `git tag` prints v1."
    new = "Edit `a.py` for x.\n  Verify: `grep -n x a.py` prints a line."
    _edit(root, "tasks.md", old, new)


def _selects_a_later_test(root: Path) -> None:
    old = "Verify: `grep -n x a.py` prints a line."
    new = "Verify: `uv run pytest -q test_widget.py -k widget` exits `0`."
    _edit(root, "tasks.md", old, new)
    _edit(root, "tasks.md", "Edit `a.py` again.", "Add `test_widget` to the suite.")


def _git_grep_of_a_file_the_phase_adds(root: Path) -> None:
    old = "Verify: `grep -n x a.py` prints a line."
    _edit(root, "tasks.md", old, "Verify: `git grep -n x b.py` prints a line.")


def _needle_named_nowhere(root: Path) -> None:
    _edit(root, "design.md", "It keeps the line x.", "It keeps the line.")


def _pytest_names_no_test_file(root: Path) -> None:
    old = "Verify: `grep -n x a.py` prints a line."
    _edit(
        root,
        "tasks.md",
        old,
        "Verify: `uv run pytest -q --junitxml out/r.xml -k widget` exits `0`.",
    )


def _later_task_diffs_a(root: Path, lines: str) -> None:
    old = "Edit `a.py` again.\n  Verify: `git tag` prints v1."
    block = f"  ```diff\n  --- a/a.py\n  +++ b/a.py\n{lines}  ```\n"
    new = f"Drop a line of `a.py`.\n{block}  Verify: `git tag` prints v1."
    _edit(root, "tasks.md", old, new)


def _needle_removed_by_a_later_task(root: Path) -> None:
    _later_task_diffs_a(root, "  -x\n")


def _impact_names_a_stranger(root: Path) -> None:
    old = "Edits the file `a.py`."
    _edit(root, "proposal.md", old, "Edits the files `a.py` and `b.py`.")


def _tests_names_a_stranger(root: Path) -> None:
    _edit(root, "design.md", "## Tests\n\nNone.", "## Tests\n\nAdds `tests/test_x.py`.")


def _table_without_a_heading(root: Path) -> None:
    old = "| [D1](#d1) | a thing |"
    _edit(root, "design.md", old, f"{old}\n| [D2](#d2) | b |")


def _link_without_a_heading(root: Path) -> None:
    old = "per [D1](design.md#d1)"
    _edit(root, "tasks.md", old, f"{old} and [D9](design.md#d9)")


def _constant_not_in_its_file(root: Path) -> None:
    old = "Edit `a.py` per [D1](design.md#d1)."
    _edit(root, "tasks.md", old, "Edit `a.py` per [D1](design.md#d1) for `MISSING`.")


def _cite_in_two_tasks(root: Path) -> None:
    old = "Edit `a.py` per [D1](design.md#d1)."
    _edit(root, "tasks.md", old, f"{old[:-1]} as at a.py:1.")
    _edit(root, "tasks.md", "Edit `a.py` again.", "Edit `a.py` again as at a.py:1.")


@pytest.mark.parametrize(
    ("row", "defect"),
    [
        ("I2", _no_spec),
        ("I4", _no_suffix),
        ("I11", _prose_dependencies),
        ("I12", _ritual),
        ("I13", _bad_bump),
        ("I17", _after_not_open),
        ("A1", _headings_out_of_order),
        ("A2", _proposal_ends_elsewhere),
        ("P9", _id_outside_a_link),
        ("P13", _four_lines),
        ("V1", _check_before_its_task),
        ("V2", _selects_a_later_test),
        ("V3", _git_grep_of_a_file_the_phase_adds),
        ("V4", _needle_named_nowhere),
        ("V5", _pytest_names_no_test_file),
        ("V6", _needle_removed_by_a_later_task),
        ("K1", _impact_names_a_stranger),
        ("K2", _tests_names_a_stranger),
        ("K3", _table_without_a_heading),
        ("K4", _link_without_a_heading),
        ("K5", _constant_not_in_its_file),
        ("K6", _cite_in_two_tasks),
    ],
)
@pytest.mark.slow
def test_each_mechanical_row_fails_by_name(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    row: str,
    defect: Callable[[Path], None],
) -> None:
    root = _repo(tmp_path)
    defect(root)
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == [row]
    assert code == 1
    assert lines[-1] == "cut_check: halt — 1 rows failed"


def test_a_needle_a_later_task_adds_back_passes_v6(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _later_task_diffs_a(root, "  -x\n  +x\n")
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == []
    assert code == 0


def test_v6_reads_the_searched_files_block_by_its_header() -> None:
    plan = cut_check._plan()
    hit = "1.1: `x` is removed in 1.2"

    def halts(block: str, prose: str = "Drop a line.") -> str | None:
        indented = "".join(f"  {line}\n" for line in block.splitlines())
        tasks = (
            "- [ ] 1.1 Run.\n  Verify: `grep -n x a.py` prints a line.\n"
            f"- [ ] 1.2 {prose}\n  ```diff\n{indented}  ```\n"
            "  Verify: `make check` exits 0.\n"
        )
        return cut_check.row_v6(cut_check.Change("x", Path("x"), "", "", tasks), plan)

    assert halts("--- a/a.py\n+++ b/a.py\n-x") == hit
    assert halts("--- a/a.py\t2026\n+++ b/a.py\t2026\n-x") == hit
    assert halts("--- a/a.py\n+++ /dev/null\n-x") == hit
    assert halts("--- /dev/null\n+++ b/a.py\n+x") is None
    assert halts("--- /dev/null\n+++ /dev/null\n-x") is None
    assert halts("--- a/b.py\n+++ b/b.py\n-x") is None
    assert halts("--- a/b.py\n+++ b/b.py\n-x", "Drop a line of `a.py`.") is None
    assert halts("--- a/a.py\n+++ b/a.py\n-x\n+x") is None
    assert halts("--- a/a.py\n+++ b/a.py\n-x\n--- a/b.py\n+++ b/b.py\n+x") == hit
    assert halts("-x") is None
    assert halts("--- a/a.py\n+++ b/a.py\n--- x") == hit


def test_a_bump_that_differs_from_the_given_one_fails(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys, "--bump", "patch")
    assert _halted(lines) == ["I13"]
    assert code == 1


@pytest.mark.slow
def test_person_phase_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(root, "tasks.md", "- [ ] 2 — Second · moderate", "- [ ] 2 — Second **HUMAN**")
    code, lines = _run(root, monkeypatch, capsys)
    assert "I14" in _halted(lines)
    assert code == 1
    assert (
        "cut_check: halt — I14 — phase 2 is marked for a person: a person's step "
        "follows the release"
    ) in lines
    _edit(
        root, "tasks.md", "- [ ] 1 — First · hard", "- [ ] 1 — First **HUMAN** · hard"
    )
    _, lines = _run(root, monkeypatch, capsys)
    assert any("phase 1, 2 is marked for a person" in line for line in lines)
    # A phase line outside `## Progress` is no phase line: 0184-plan-files design D2.
    _edit(
        root, "tasks.md", "- [ ] 1 — First **HUMAN** · hard", "- [ ] 1 — First · hard"
    )
    _edit(root, "tasks.md", "- [ ] 2 — Second **HUMAN**", "- [ ] 2 — Second · moderate")
    assert "I14" not in _halted_rows(root, monkeypatch, capsys)
    _edit(
        root,
        "tasks.md",
        "## 2 — Second\n",
        "## 2 — Second\n\n- [ ] 3 — Last **HUMAN**\n",
    )
    assert "I14" not in _halted_rows(root, monkeypatch, capsys)


@pytest.mark.slow
def test_a_change_with_no_delta_holds_skip_specs_and_a_keep_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _no_spec(root)
    _put(root, f"{_FOLDER}/.openspec.yaml", "schema: spec-driven\nskip_specs: true\n")
    _tools(tmp_path, monkeypatch)
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I2"]
    _put(root, f"{_FOLDER}/specs/.gitkeep", "")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []
    _put(root, f"{_FOLDER}/specs/thing/spec.md", _SPEC)
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I2"]


def test_a_missing_artifact_fails_i2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    (root / _FOLDER / "tasks.md").unlink()
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys)
    assert "cut_check: halt — I2 — tasks.md is missing" in lines
    assert code == 1


@pytest.mark.slow
def test_a_dependencies_table_is_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    table = "| package | constraint | why |\n|---|---|---|\n| `x` | `>=1` | y |\n"
    _edit(root, "design.md", "## Dependencies\n\nNone.", f"## Dependencies\n\n{table}")
    _tools(tmp_path, monkeypatch)
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []
    _edit(root, "design.md", "| package |", "| name |")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I11"]
    _edit(root, "design.md", "## Dependencies", "## Needs")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I11", "A1"]


def test_an_npm_row_in_the_dependencies_table_is_read(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    table = (
        "| package | constraint | why |\n|---|---|---|\n| `npm:vue` | `3.5.43` | ui |\n"
    )
    _edit(root, "design.md", "## Dependencies\n\nNone.", f"## Dependencies\n\n{table}")
    _tools(tmp_path, monkeypatch)
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []


@pytest.mark.slow
def test_i4_names_each_defect_of_the_tasks_shape(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(root, "tasks.md", "## 1 — First", "## 3 — First")
    _edit(root, "tasks.md", "Verify: `grep -n x a.py` prints a line.", "")
    _edit(root, "tasks.md", "Build it.\n\n", "")
    _, lines = _run(root, monkeypatch, capsys)
    why = [line for line in lines if line.startswith("cut_check: halt — I4 — ")]
    assert why
    text = " ".join(why)
    assert "no `## 1 — …` section" in text
    assert "section 3 is not listed in `## Progress`" in text
    assert "1.1 has no Verify:" in text
    assert "`## Progress` does not follow the title and its line" in text
    # An unlisted phase's sub-task under a listed phase's section, then in its own.
    _edit(root, "tasks.md", "## 3 — First", "## 1 — First")
    _edit(root, "tasks.md", "- [ ] 2 — Second · moderate\n", "")
    _edit(root, "tasks.md", "## 2 — Second\n\n", "")
    _, lines = _run(root, monkeypatch, capsys)
    why = " ".join(line for line in lines if line.startswith("cut_check: halt — I4 — "))
    assert "sub-task 2.1 is not of a listed phase" in why
    _edit(root, "tasks.md", "- [ ] 2.1 Edit", "## 2 — Second\n\n- [ ] 2.1 Edit")
    _, lines = _run(root, monkeypatch, capsys)
    why = " ".join(line for line in lines if line.startswith("cut_check: halt — I4 — "))
    assert "sub-task 2.1 is not of a listed phase" in why
    assert "section 2 is not listed in `## Progress`" in why
    # A phase listed twice, then no phase listed.
    first = "- [ ] 1 — First · hard\n"
    _edit(root, "tasks.md", first, first + first)
    _, lines = _run(root, monkeypatch, capsys)
    why = " ".join(line for line in lines if line.startswith("cut_check: halt — I4 — "))
    assert "phase 1 is listed twice in `## Progress`" in why
    _edit(root, "tasks.md", first + first, "")
    _, lines = _run(root, monkeypatch, capsys)
    why = " ".join(line for line in lines if line.startswith("cut_check: halt — I4 — "))
    assert "`## Progress` lists no phase" in why
    # A listed phase's sub-task under another phase's heading.
    second = "- [ ] 2 — Second · moderate\n"
    _edit(root, "tasks.md", "## Progress\n\n", f"## Progress\n\n{first}{second}")
    _edit(root, "tasks.md", "## 1 — First", "## 2 — Second")
    _, lines = _run(root, monkeypatch, capsys)
    why = " ".join(line for line in lines if line.startswith("cut_check: halt — I4 — "))
    assert "sub-task 1.1 sits outside its `## … —` section" in why


@pytest.mark.slow
def test_a_ritual_is_each_station_the_build_owns(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    for opening in (
        "Run `make check`",
        "Run `mf-simplify`",
        "Add a CHANGELOG entry",
        "Tick the box",
        "Commit the phase",
        "Tag the release",
        "Archive the change",
        "Release it",
    ):
        _edit(root, "tasks.md", "Edit `a.py`", opening)
        assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I12"], opening
        _edit(root, "tasks.md", opening, "Edit `a.py`")
    _edit(root, "tasks.md", "Edit `a.py`", "**HALT CHECK** Commit it")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["I12"]


@pytest.mark.slow
def test_the_folded_checks_report_their_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_OPENSPEC_FAIL", "1")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["I3"]
    assert "  Change is invalid" in lines
    assert code == 1
    monkeypatch.delenv("FAKE_OPENSPEC_FAIL")
    _edit(root, "tasks.md", "1.1 Edit `a.py`", "1.1 Edit `Makefile`")
    _, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["I18"]
    assert any(line.startswith("  ") and "1.1" in line for line in lines)
    _edit(root, "tasks.md", "1.1 Edit `Makefile`", "1.1 Edit `a.py`")
    _edit(root, "tasks.md", "`git tag` prints v1", "`cd x` prints a")
    _, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["I19"]
    assert any(line.startswith("  2.1: I19") for line in lines)
    _edit(root, "tasks.md", "`cd x` prints a", "`git tag` prints v1")
    _edit(root, "tasks.md", "1.1 Edit `a.py`", "1.1 **CORPUS** `nope` Edit `a.py`")
    _, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["corpus"]
    assert (
        "cut_check: halt — corpus — 1.1 — no case nope in scripts/corpus.toml" in lines
    )


def test_the_candidates_of_p12_and_p13_are_listed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(root, "design.md", "Goals.", "It adds three files and 12 tests.")
    _edit(root, "design.md", "The thing.", "A. B. C. D.\n\n```\nfive files.\n```\n")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 0
    judge = [line for line in lines if line.startswith("cut_check: judge")]
    assert (
        "cut_check: judge — P12 — design.md:11: It adds three files and 12 tests."
        in judge
    )
    assert any(line.startswith("cut_check: judge — P13 — design.md:") for line in judge)
    assert not any("five files" in line for line in judge)


def test_what_cannot_be_checked_exits_2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    held = root / _FOLDER
    held.rename(root / "held")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines == [f"cut_check: cannot check — no {_FOLDER}/"]
    assert cut_check.main(["bad_id"]) == 2
    assert "is not <digits>-<slug>" in capsys.readouterr().out
    (root / "held").rename(held)
    tools = tmp_path / "tools"
    tools.mkdir()
    found = shutil.which("git")
    assert found
    (tools / "git").symlink_to(found)
    monkeypatch.setenv("PATH", str(tools))
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines == ["cut_check: cannot check — openspec is not on PATH"]


@pytest.mark.slow
def test_a_script_that_cannot_run_exits_2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    real = cut_check.GATE_CHECK
    stub = tmp_path / "stub.py"
    stub.write_text("print('gate: cannot check — x')\nraise SystemExit(2)\n")
    monkeypatch.setattr(cut_check, "GATE_CHECK", stub)
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines == ["cut_check: cannot check — gate: cannot check — x"]
    monkeypatch.setattr(cut_check, "GATE_CHECK", tmp_path / "missing.py")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines[0].startswith("cut_check: cannot check — ")
    monkeypatch.setattr(cut_check, "GATE_CHECK", real)
    _edit(root, "tasks.md", "1.1 Edit `a.py`", "1.1 **CORPUS** `x` Edit `a.py`")
    _put(root, "scripts/corpus.toml", "not toml [\n")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines[0].startswith("cut_check: cannot check — scripts/corpus.toml: ")


def test_a_fenced_block_does_not_count_toward_the_limit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    block = (
        "Edit `Makefile`'s `gate` recipe per [D1](design.md#d1).\n"
        "  ```diff\n  + a\n  - b\n  ```"
    )
    _edit(root, "tasks.md", "Edit `a.py` per [D1](design.md#d1).", block)
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == []
    assert code == 0


def test_the_script_runs_as_a_program(tmp_path: Path) -> None:
    done = subprocess.run(
        [sys.executable, str(_SCRIPT), "bad_id"],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == 2, (done.returncode, done.stdout, done.stderr)
    assert done.stdout == (
        "cut_check: cannot check — `bad_id` is not <digits>-<slug>\n"
    ), (done.returncode, done.stdout, done.stderr)


def test_a_proposal_with_no_frontmatter_fails_i13(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(root, "proposal.md", "---\nbump: minor\n---\n\n", "")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["I13"]
    assert code == 1


def test_row_i13_passes_bump_patch() -> None:
    def row(bump: str, given: str | None = None) -> str | None:
        proposal = f"---\nbump: {bump}\n---\n\n# Thing\n"
        return cut_check.row_i13(
            cut_check.Change("x", Path("x"), proposal, "", ""), given
        )

    assert row("patch") is None
    assert row("patch", "patch") is None
    assert row("minor", "minor") is None
    assert row("patch", "minor") == "`bump: patch` is not the bump given, minor"
    assert row("major") == (
        "proposal.md opens no frontmatter with `bump: minor` or `bump: patch`"
    )


def test_a_search_names_its_literal_needle() -> None:
    parts = cut_check.search_parts
    assert parts("git grep -n 'a b' -- x.py") == (["a b"], ["x.py"])
    two = "git grep -n -e 'one' -e 'two' HEAD -- x.py y.py"
    assert parts(two) == (["one", "two"], ["x.py", "y.py"])
    assert parts("grep -n a.b x.py") == ([], ["x.py"])
    assert parts("grep -n 'a\\|b' x.py") == ([], ["x.py"])
    assert parts("grep 'a\\-b' x.py") == (["a-b"], ["x.py"])
    assert parts("git grep -F -e 'a.b' x.py") == (["a.b"], ["x.py"])
    assert parts("grep -nF 'a.b' x.py") == (["a.b"], ["x.py"])
    assert parts("grep --fixed-strings a.b x.py") == (["a.b"], ["x.py"])
    assert parts("grep -ne a x.py") == (["a"], ["x.py"])
    assert parts("grep a x.py | wc -l") == (["a"], ["x.py"])
    assert parts("grep -n x") == (["x"], [])
    assert parts("grep") == ([], [])
    assert parts("make gate") == ([], [])
    assert parts("grep 'x") == ([], [])
    assert parts('git grep -nF "|" HEAD -- a.py') == (["|"], ["a.py"])
    assert parts("grep ';' a.py && ls") == ([";"], ["a.py"])
    assert parts("grep a\\;b a.py; ls") == (["a;b"], ["a.py"])
    assert parts("grep 'a' a.py \"|\" wc") == (["a"], ["a.py", "|", "wc"])
    assert cut_check._selected(
        "Verify: `pytest -k 'not widget and gadget'` passes.", cut_check._plan()
    ) == ["not widget and gadget"]
    assert cut_check._selected(
        "Verify: `pytest -k 'not (a or b)'` passes.", cut_check._plan()
    ) == ["not (a or b)"]
    assert (
        cut_check._selected("Verify: `pytest -q a.py` passes.", cut_check._plan()) == []
    )


def test_v2_halts_only_on_a_selected_test() -> None:
    plan = cut_check._plan()

    def halts(expression: str, later: str) -> str | None:
        tasks = (
            "- [ ] 1.1 Run.\n"
            f"  Verify: `uv run pytest -q test_a.py -k '{expression}'` exits 0.\n"
            f"- [ ] 1.2 Add `{later}` to the suite.\n"
            "  Verify: `make check` exits 0.\n"
        )
        return cut_check.row_v2(cut_check.Change("x", Path("x"), "", "", tasks), plan)

    assert halts("not (a and (b) and d)", "test_d") is None
    assert halts("widget", "test_widget") == (
        "1.1: `-k widget` selects a test that 1.2 changes"
    )
    assert halts("not widget and gadget", "test_gadget") is None
    assert halts("not widget and gadget", "test_widget") is None
    assert halts("not widget", "test_widget") is None
    assert halts("not widget", "test_gadget") is None
    assert halts("not (a or b)", "test_a") is None
    assert halts("a and", "test_a") is None


def test_v2_is_silent_on_a_negated_word_the_name_lacks() -> None:
    plan = cut_check._plan()

    def halts(expression: str, later: str) -> str | None:
        tasks = (
            "- [ ] 1.1 Run.\n"
            f"  Verify: `uv run pytest -q test_a.py -k '{expression}'` exits 0.\n"
            f"- [ ] 1.2 Add `{later}` to the suite.\n"
            "  Verify: `make check` exits 0.\n"
        )
        return cut_check.row_v2(cut_check.Change("x", Path("x"), "", "", tasks), plan)

    assert halts("widget and not slow", "test_widget") is None
    assert halts("widget and not widget_old", "test_widget_old") is None
    assert halts("a or not b", "test_a_b") == (
        "1.1: `-k a or not b` selects a test that 1.2 changes"
    )


def test_a_k_expression_selects_by_pytests_rules() -> None:
    selects = cut_check.selects
    assert selects("widget", "test_Widget_works")
    assert selects("WIDGET", "test_widget")
    assert not selects("widget", "test_gadget")
    assert selects("widget or gadget", "test_gadget")
    assert not selects("widget and gadget", "test_gadget")
    assert selects("widget and gadget", "test_gadget_widget")
    assert selects("a or b and c", "test_a")
    assert not selects("(a or b) and c", "test_a")
    assert selects("(a or (b and (c))) and d", "test_c_b_d")
    assert not selects("not widget and gadget", "test_gadget")
    assert not selects("not widget and gadget", "test_gadget_widget")
    assert not selects("not widget", "test_gadget")
    assert not selects("not (a and (b) and d)", "test_d")
    assert not selects("not not a", "test_a")
    assert selects("a or not b", "test_a_b")
    assert selects("test_a[x-1]", "test_a[x-1]")
    for unparsable in ("", "and", "a and", "a b", "(a", "a)", "a ,", "not", "()"):
        assert not selects(unparsable, "test_a")
    assert not selects("(" * 500 + "a" + ")" * 500, "test_a")


def test_a_pytest_command_names_a_test_path_or_none() -> None:
    plan = cut_check._plan()

    def halts(command: str) -> bool:
        change = cut_check.Change(
            "x", Path("x"), "", "", f"- [ ] 1.1 A.\n  Verify: `{command}`.\n"
        )
        return cut_check.row_v5(change, plan) is not None

    for none in ("pytest", 'pytest -m "not slow"', "pytest tests/", "uv run pytest -q"):
        assert halts(none)
    for named in ("pytest a.py", "pytest tests/test_a", "pytest t::test_a", "grep x"):
        assert not halts(named)


def test_a_decision_section_keeps_its_fenced_lines() -> None:
    text = "### D1\n\nA.\n\n```\n### D9\nB\n```\n\n### D2\n\nC.\n\n## Tests\n\nD.\n"
    found = cut_check.decision_texts(text)
    assert sorted(found) == ["d1", "d2"]
    assert "B" in found["d1"]
    assert "D." not in found["d2"]


def test_a_check_with_a_stray_backtick_names_no_command() -> None:
    plan = cut_check._plan()
    whole = "- [ ] 1.1 Edit.\n  Verify: `grep -n x a.py` prints a line."
    stray = "- [ ] 1.1 Edit.\n  Verify: `grep -n x a.py` prints a `line."
    assert cut_check._commands(plan["subtasks"](whole)[0].text, plan) == [
        "grep -n x a.py"
    ]
    assert cut_check._commands(plan["subtasks"](stray)[0].text, plan) == []


@pytest.mark.slow
def test_k1_and_k2_read_each_side_of_the_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _put(root, "src/b.py", "x\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "more")
    first = "Edit `a.py` per [D1](design.md#d1)."
    _edit(root, "tasks.md", first, "Edit `a.py` and `src/b.py` per [D1](design.md#d1).")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["K1"]
    assert "cut_check: halt — K1 — 1.1: `src/b.py` is absent from `## Impact`" in lines
    assert code == 1
    old = "Edits the file `a.py`."
    _edit(root, "proposal.md", old, "Edits the file `a.py` and the directory `src/`.")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []
    _edit(root, "tasks.md", "`src/b.py`", "`tests/test_y.py`")
    _edit(root, "proposal.md", " and the directory `src/`", "")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == ["K2"]


@pytest.mark.slow
def test_k5_reads_the_step_and_the_constant_of_the_one_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _put(root, "s.md", "## Step 1 — a\n\nWORD\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "more")
    _edit(root, "proposal.md", "Edits the file `a.py`.", "Edits `a.py` and `s.md`.")
    first = "Edit `a.py` per [D1](design.md#d1)."
    task = "Edit `s.md` at Step 1 for `WORD` per [D1](design.md#d1)."
    _edit(root, "tasks.md", first, task)
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []
    _edit(root, "tasks.md", "Step 1", "Step 2")
    _edit(root, "tasks.md", "`WORD`", "`WORDS`")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["K5"]
    assert "1.1: s.md has no `## Step 2` at HEAD" in lines[0]
    assert "1.1: s.md has no `WORDS` at HEAD" in lines[0]
    assert code == 1
    _edit(root, "tasks.md", "Edit `s.md`", "Add `s.md`")
    assert _halted(_run(root, monkeypatch, capsys)[1]) == []


def _task(root: Path, text: str) -> None:
    """Rewrite sub-task 1.1 up to its `Verify:` line."""
    path = root / _FOLDER / "tasks.md"
    pattern = re.compile(r"(?<=- \[ \] 1\.1 ).*?(?=\n  Verify:)", re.DOTALL)
    path.write_text(pattern.sub(lambda _: text, path.read_text(), count=1))


def _verified(root: Path, command: str) -> None:
    """Rewrite the command of sub-task 1.1's `Verify:`."""
    path = root / _FOLDER / "tasks.md"
    path.write_text(
        re.sub(r"Verify: `[^`\n]*`", f"Verify: `{command}`", path.read_text(), count=1)
    )


def _halted_rows(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> list[str]:
    return _halted(_run(root, monkeypatch, capsys)[1])


@pytest.mark.slow
def test_removed_name_in_design_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _task(root, "Delete `_old_name` from `a.py` per [D1](design.md#d1).")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _edit(root, "design.md", "The thing.", "The thing calls `_old_name`.")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["K7"]
    assert code == 1
    assert any(
        line.startswith("cut_check: halt — K7 — design.md:")
        and "names `_old_name`, which 1.1 removes" in line
        for line in lines
    )
    _edit(root, "design.md", "The thing calls `_old_name`.", "The thing.")
    _edit(root, "proposal.md", "Edits the file `a.py`.", "Edits `a.py`, `_old_name`.")
    _, lines = _run(root, monkeypatch, capsys)
    assert any(line.startswith("cut_check: halt — K7 — proposal.md:") for line in lines)
    _edit(root, "proposal.md", ", `_old_name`.", ".")
    _edit(root, "design.md", "## Tests\n\nNone.", "## Tests\n\nKeeps `_old_name`.")
    assert _halted_rows(root, monkeypatch, capsys) == []


@pytest.mark.slow
def test_removed_name_with_a_removal_word_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _task(root, "Delete `_old_name` from `a.py` per [D1](design.md#d1).")
    _edit(root, "design.md", "The thing.", "The thing drops `_old_name`.")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _edit(
        root, "design.md", "drops `_old_name`", "calls `_old_names` and `_old_name()`"
    )
    assert _halted_rows(root, monkeypatch, capsys) == []
    _task(root, "Drop `HEAD` and `plain` from `a.py` per [D1](design.md#d1).")
    _edit(root, "design.md", "`_old_names` and `_old_name()`", "`HEAD` and `plain`")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _task(root, "Add `_old_name` to `a.py` per [D1](design.md#d1).")
    _edit(root, "design.md", "`HEAD` and `plain`", "`_old_name`")
    assert _halted_rows(root, monkeypatch, capsys) == []


@pytest.mark.slow
def test_removed_name_in_a_diff_block_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    gone = "  -def _old_name() -> None:\n  -OLD_LIMIT = 3\n  -x = 1\n"
    edit = "Edit `a.py` per [D1](design.md#d1).\n"
    _task(root, f"{edit}  ```diff\n{gone}  ```")
    _edit(root, "design.md", "The thing.", "The thing calls `_old_name`, `OLD_LIMIT`.")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["K7"]
    assert code == 1
    text = next(line for line in lines if line.startswith("cut_check: halt — K7"))
    assert "names `_old_name`, which 1.1 removes" in text
    assert "names `OLD_LIMIT`, which 1.1 removes" in text
    _task(root, f"{edit}  ```diff\n{gone}  +def _old_name() -> None:\n  ```")
    _, lines = _run(root, monkeypatch, capsys)
    text = next(line for line in lines if line.startswith("cut_check: halt — K7"))
    assert "`OLD_LIMIT`" in text
    assert "`_old_name`" not in text


@pytest.mark.slow
def test_first_word_on_path_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    for command in ("git status", "openspec list", "grep -n x a.py"):
        _verified(root, command)
        assert _halted_rows(root, monkeypatch, capsys) == [], command
    plan = cut_check._plan()
    tasks = "- [ ] 1.1 A.\n  Verify: `grep 'x` prints a line.\n"
    change = cut_check.Change("x", Path("x"), "", "", tasks)
    assert cut_check.row_v7(change, plan, set()) is None


def test_v7_passes_over_a_command_i19_refuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan = cut_check._plan()
    bare = tmp_path / "bare"
    bare.mkdir()
    program = tmp_path / "program"
    program.mkdir()
    (program / "cd").write_text("#!/bin/sh\n")
    (program / "cd").chmod(0o755)
    for path in (bare, program):
        monkeypatch.setenv("PATH", str(path))
        for command in ("cd x", "for f in a; do ls; done", "A=1 make", "while x; do y"):
            tasks = f"- [ ] 1.1 A.\n  Verify: `{command}` exits 0.\n"
            change = cut_check.Change("x", Path("x"), "", "", tasks)
            assert cut_check.row_v7(change, plan, set()) is None, command
    tasks = "- [ ] 1.1 A.\n  Verify: `nosuchtool x` exits 0.\n"
    change = cut_check.Change("x", Path("x"), "", "", tasks)
    assert cut_check.row_v7(change, plan, set()) == "1.1: `nosuchtool` names nothing"


@pytest.mark.slow
def test_first_word_of_the_tree_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _put(root, "tools/run.sh", "#!/bin/sh\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "more")
    for command in ("tools/run.sh --check", "./tools/run.sh --check"):
        _verified(root, command)
        assert _halted_rows(root, monkeypatch, capsys) == [], command
    _verified(root, "tools/new.sh --check")
    assert _halted_rows(root, monkeypatch, capsys) == ["V7"]
    _task(root, "Add `tools/new.sh` for `a.py` per [D1](design.md#d1).")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _verified(root, "newtool --check")
    _task(root, "Add the `newtool` for `a.py` per [D1](design.md#d1).")
    assert _halted_rows(root, monkeypatch, capsys) == []


def test_first_word_naming_nothing_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _verified(root, "nosuchtool --check")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["V7"]
    assert code == 1
    assert "cut_check: halt — V7 — 1.1: `nosuchtool` names nothing" in lines


def _head_tests(root: Path) -> None:
    _put(root, "test_widget.py", "class TestGadget:\n    def test_spin(self): ...\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "tests")


@pytest.mark.parametrize(
    "command",
    [
        "uv run pytest -q test_widget.py -k spin",
        "uv run pytest -q test_widget.py -k gadget",
        "uv run pytest -q test_widget.py -k widget",
        "uv run pytest -q test_widget.py -k 'spin and widget'",
        "uv run pytest -q test_widget.py::TestGadget -k spin",
    ],
)
def test_kexpr_naming_a_head_test_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    command: str,
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _head_tests(root)
    _verified(root, command)
    assert _halted_rows(root, monkeypatch, capsys) == []


@pytest.mark.slow
def test_kexpr_naming_a_planned_test_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _verified(root, "uv run pytest -q tests/test_new.py -k typo")
    assert _halted_rows(root, monkeypatch, capsys) == ["V8"]
    _task(root, "Add `test_typo_is_caught`, edit `a.py` per [D1](design.md#d1).")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _task(root, "Edit `a.py` per [D1](design.md#d1).")
    _verified(root, "uv run pytest -q tests/test_new.py -k new")
    assert _halted_rows(root, monkeypatch, capsys) == []
    # A negated word no name holds is no reason to halt: V8 reads `not slow` as pytest.
    _verified(root, 'uv run pytest -q tests/test_new.py -k "new and not slow"')
    assert _halted_rows(root, monkeypatch, capsys) == []
    # A planned class is a name, and a directory operand holds its test files' names.
    _verified(root, "uv run pytest -q tests/test_new.py -k TestFresh")
    assert _halted_rows(root, monkeypatch, capsys) == ["V8"]
    _task(root, "Add `TestFresh`, edit `a.py` per [D1](design.md#d1).")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _put(root, "tests/unit/test_gadget.py", "def test_spin(): ...\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "unit")
    _verified(root, "uv run pytest -q tests/unit -k spin")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _verified(root, "uv run pytest -q tests/unit -k typo")
    assert _halted_rows(root, monkeypatch, capsys) == ["V8"]


@pytest.mark.slow
def test_kexpr_naming_a_module_of_a_directory_holds(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _put(root, "tests/unit/test_gadget.py", "def test_spin(): ...\n")
    _put(root, "tests/unit_extra/test_other.py", "def test_turn(): ...\n")
    _put(root, "tests/test_a.py", "def test_spin(): ...\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "tests")
    _verified(root, "uv run pytest -q tests/unit -k test_gadget")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _verified(root, "uv run pytest -q ./tests/test_a.py -k spin")
    assert _halted_rows(root, monkeypatch, capsys) == []
    _verified(root, "uv run pytest -q tests/unit -k test_other")
    assert _halted_rows(root, monkeypatch, capsys) == ["V8"]


@pytest.mark.slow
def test_kexpr_naming_nothing_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _head_tests(root)
    _verified(root, "uv run pytest -q test_widget.py -k typo")
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["V8"]
    assert code == 1
    why = "cut_check: halt — V8 — 1.1: `-k typo` selects no test of test_widget.py"
    assert why in lines
    for expression in ("'spin and typo'", "'not spin'", "'spin and'"):
        _verified(root, f"uv run pytest -q test_widget.py -k {expression}")
        assert _halted_rows(root, monkeypatch, capsys) == ["V8"], expression
    _verified(root, "uv run pytest -q -k spin")
    assert _halted_rows(root, monkeypatch, capsys) == ["V5"]


def _v9(tasks: str) -> str | None:
    change = cut_check.Change("x", Path("x"), "", "", tasks)
    return cut_check.row_v9(change, cut_check._plan())


def test_v9_halts_an_unquoted_exit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(
        root, "tasks.md", "`grep -n x a.py` prints a line.", "`grep -n x a.py` exits 5."
    )
    code, lines = _run(root, monkeypatch, capsys)
    assert _halted(lines) == ["V9"]
    assert code == 1
    why = "cut_check: halt — V9 — 1.1: `exits` is not followed by a code span of digits"
    assert why in lines
    for text in ("exits five", "exits `x`", "exits", "exits `5` then exits 6"):
        assert _v9(f"- [ ] 1.1 A.\n  Verify: `a` {text}.\n"), text
    # The near spellings and the sentinel typed out are no span of digits.
    for text in ("exit 5", "exited 5", "Exits 5", "returns 5", "exits <n>"):
        assert _v9(f"- [ ] 1.1 A.\n  Verify: `a` {text}.\n"), text


def test_v9_holds_a_quoted_exit_and_the_word_in_prose() -> None:
    assert _v9("- [ ] 1.1 A.\n  Verify: `a` exits `5`.\n") is None
    assert _v9("- [ ] 1.1 A.\n  Verify: `a` exits `0` and prints `1`.\n") is None
    assert _v9("- [ ] 1.1 A.\n  Verify: `a` exits\n  `5`.\n") is None
    assert _v9("- [ ] 1.1 A, as one that exits 5.\n  Verify: `a` prints `1`.\n") is None
    assert _v9("- [ ] 1.1 A.\n  Verify: `a exits 5` prints `1`.\n") is None
    assert _v9("- [ ] 1.1 A, which exits 5.\n") is None
    assert (
        _v9("- [ ] 1.1 A.\n  Verify: `a` prints `1`, the exit code is `0`.\n") is None
    )


def test_v9_reads_a_halt_check_task() -> None:
    task = "- [ ] 1.1 **HALT CHECK** A.\n  Verify: `a` exits 5.\n"
    assert _v9(task) == "1.1: `exits` is not followed by a code span of digits"
    both = task + "- [ ] 1.2 B.\n  Verify: `b` exits 6.\n"
    assert _v9(both) == (
        "1.1: `exits` is not followed by a code span of digits"
        " · 1.2: `exits` is not followed by a code span of digits"
    )


def test_an_unreadable_head_exits_2(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _git(root, "update-ref", "-d", "refs/heads/main")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines[0].startswith("cut_check: cannot check — git ls-tree failed")


def test_the_rows_are_these_ids() -> None:
    assert [row.id for row in cut_check.ROWS if row.kind != "judged"] == _ROWS


def test_the_judged_rows_are_these_texts() -> None:
    change = cut_check.Change("x", Path("x"), "", "", "")
    inputs = cut_check.Inputs(change, None, {}, set(), {}, None)
    judged = [
        (row.id, row.call(inputs)[0]) for row in cut_check.ROWS if row.kind == "judged"
    ]
    assert judged == list(_JUDGED_TEXTS.items())


@pytest.mark.slow
def test_a_row_added_to_the_table_is_run_sorted_and_counted(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    rows = cut_check.ROWS
    at = [row.id for row in rows].index("A1")
    _tools(tmp_path, monkeypatch)
    (tmp_path / "failing").mkdir()
    root = _repo(tmp_path / "failing")
    _headings_out_of_order(root)
    failing = cut_check.Row("X1", "mechanical", lambda _: "planted")
    monkeypatch.setattr(cut_check, "ROWS", [*rows[:at], failing, *rows[at:]])
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 1
    assert _halted(lines) == ["X1", "A1"]
    assert "cut_check: halt — X1 — planted" in lines
    (tmp_path / "passing").mkdir()
    root = _clean(tmp_path / "passing")
    passing = cut_check.Row("X1", "mechanical", lambda _: None)
    monkeypatch.setattr(cut_check, "ROWS", [*rows[:at], passing, *rows[at:]])
    code, lines = _run(root, monkeypatch, capsys, "--bump", "minor")
    assert code == 0
    assert lines[-1] == "cut_check: ready — 32 rows met, 10 to judge"


def test_a_row_of_no_known_kind_stops_the_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _clean(tmp_path)
    _tools(tmp_path, monkeypatch)
    typo = cut_check.Row("X1", "mechnical", lambda _: "never run")
    monkeypatch.setattr(cut_check, "ROWS", [*cut_check.ROWS, typo])
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines == ["cut_check: cannot check — row X1 has the kind `mechnical`"]


def test_a_failure_of_folded_with_no_folded_row_stops_the_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _clean(tmp_path)
    _tools(tmp_path, monkeypatch)
    rows = [row for row in cut_check.ROWS if row.id != "I18"]
    monkeypatch.setattr(cut_check, "ROWS", rows)
    monkeypatch.setattr(
        cut_check, "folded", lambda change: ([cut_check.Failure("I18", "x", [])], [])
    )
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 2
    assert lines == ["cut_check: cannot check — `folded` failed I18, which has no row"]


def test_a_v3_failure_is_the_whole_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _git_grep_of_a_file_the_phase_adds(root)
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 1
    assert lines == [
        "cut_check: halt — V3 — 1.1: `b.py` is no file of HEAD yet",
        "cut_check: halt — 1 rows failed",
    ]


@pytest.mark.slow
def test_failures_print_in_the_order_of_the_rows(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _no_spec(root)
    _headings_out_of_order(root)
    _tools(tmp_path, monkeypatch)
    monkeypatch.setenv("FAKE_OPENSPEC_FAIL", "1")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 1
    assert _halted(lines) == ["I2", "I3", "A1"]


@pytest.mark.slow
def test_a_halt_line_comes_before_its_stripped_detail_lines(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    (tmp_path / "bin" / "openspec").write_text(
        "#!/bin/sh\necho '  boom  ' >&2\nexit 1\n"
    )
    _, lines = _run(root, monkeypatch, capsys)
    halt = f"cut_check: halt — I3 — `openspec validate {_ID} --strict` failed"
    assert lines[lines.index(halt) + 1] == "  boom"


@pytest.mark.slow
def test_matches_print_before_judge_lines_and_p12_before_p13(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    _edit(root, "design.md", "Goals.", "It adds three files and 12 tests.")
    _edit(root, "design.md", "The thing.", "A. B. C. D.")
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 0
    printed = [
        line for line in lines if line.startswith(("cut_check: m", "cut_check: j"))
    ]
    assert printed == [
        "cut_check: match — 1.1: a.py:1: x",
        *[f"cut_check: judge — {row} — {text}" for row, text in _JUDGED_TEXTS.items()],
        "cut_check: judge — P12 — design.md:11: It adds three files and 12 tests.",
        "cut_check: judge — P13 — design.md:21: A. B. C. D.",
    ]


@pytest.mark.slow
def test_the_ready_line_counts_rows_and_judged_ids(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    code, lines = _run(root, monkeypatch, capsys)
    assert code == 0
    assert lines[-1] == "cut_check: ready — 31 rows met, 10 to judge"


@pytest.mark.slow
def test_an_error_that_is_no_stop_propagates_from_cut_check(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def boom(change: object) -> str | None:
        raise RuntimeError("boom")

    root = _repo(tmp_path)
    _tools(tmp_path, monkeypatch)
    monkeypatch.setattr(cut_check, "row_i2", boom)
    with pytest.raises(RuntimeError, match="boom"):
        _run(root, monkeypatch, capsys)


def test_a_change_id_with_trailing_text_is_refused_by_cut_check(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert cut_check.main([f"{_ID}!"]) == 2
    assert capsys.readouterr().out == (
        f"cut_check: cannot check — `{_ID}!` is not <digits>-<slug>\n"
    )


_SKILL = _REPO / "skills" / "mf-cut-change" / "SKILL.md"
_LIVING_SPEC = _REPO / "openspec" / "specs" / "sdd" / "spec.md"
_ID_LIST = re.compile(r"\b([A-Z])(\d+)(?: *(?:–| to ) *\1(\d+))?\b")
_UNJUDGED = ("mechanical", "first", "folded")


def _span(text: str, start: str, end: str) -> str:
    folded = " ".join(text.replace("`", "").split())
    begin = folded.index(start) + len(start)
    return folded[begin : folded.index(end, begin)]


def _ids(span: str, letter: str = "") -> set[str]:
    found: set[str] = set()
    for head, first, last in _ID_LIST.findall(span):
        if head.startswith(letter):
            found.update(
                f"{head}{n}" for n in range(int(first), int(last or first) + 1)
            )
    return found


def _table_ids(*kinds: str) -> set[str]:
    return {row.id for row in cut_check.ROWS if row.kind in kinds}


def _differences(where: str, found: set[str], wanted: set[str]) -> list[str]:
    return [
        *[f"{where} name {i}, which the table lacks" for i in sorted(found - wanted)],
        *[f"{where} lack {i}, which the table holds" for i in sorted(wanted - found)],
    ]


def _skill_problems(text: str) -> list[str]:
    mechanical = _table_ids(*_UNJUDGED)
    return [
        *_differences(
            "the skill's mechanical rows",
            _ids(_span(text, "decides the mechanical rows", "and the corpus check")),
            mechanical,
        ),
        *_differences(
            "the skill's judged rows",
            _ids(_span(text, "- **Judge", "**")),
            _table_ids("judged"),
        ),
        *_differences(
            "the skill's V rows",
            _ids(_span(text, "- **Read every", "read what"), "V"),
            {i for i in mechanical if i.startswith("V")},
        ),
    ]


def _requirement(spec: str, title: str) -> str:
    start = spec.index(f"### Requirement: {title}\n")
    end = spec.find("\n### Requirement:", start + 1)
    return spec[start : end if end != -1 else len(spec)]


def _spec_problems(spec: str) -> list[str]:
    steps = _requirement(spec, "A cut's mechanical steps are scripts")
    titled = set(re.findall(r"^### Requirement: Row (V\d+)\b", spec, re.MULTILINE))
    return [
        *_differences(
            "the spec's mechanical rows",
            _ids(_span(steps, "mechanical steps are scripts", "to judgment")) | titled,
            _table_ids(*_UNJUDGED),
        ),
        *_differences(
            "the spec's judged rows",
            _ids(_span(steps, "to judgment", "and a summary line")),
            _table_ids("judged"),
        ),
    ]


_SKILL_PLANTS = [
    ("`K1`–`K7`", "`K1`–`K6`, `X9`", "mechanical", "X9", "K7"),
    ("`I16`, ", "`X9`, ", "judged", "X9", "I16"),
    ("(`V9`)", "(`V10`)", "V", "V10", "V9"),
]
_SPEC_PLANTS = [
    ("`K1` to `K7`", "`K1` to `K6`, `X9`", "mechanical", "X9", "K7"),
    ("`I16`, ", "`X9`, ", "judged", "X9", "I16"),
    ("Row V9 reads", "Row V10 reads", "mechanical", "V10", "V9"),
]


def test_the_skills_row_lists_hold_the_tables_ids() -> None:
    assert _skill_problems(_SKILL.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(("old", "new", "kind", "extra", "gap"), _SKILL_PLANTS)
def test_the_row_list_scan_reports_a_differing_id_and_a_gap(
    old: str, new: str, kind: str, extra: str, gap: str
) -> None:
    text = _SKILL.read_text(encoding="utf-8")
    assert old in text
    assert _skill_problems(text.replace(old, new, 1)) == [
        f"the skill's {kind} rows name {extra}, which the table lacks",
        f"the skill's {kind} rows lack {gap}, which the table holds",
    ]


def test_the_specs_row_lists_hold_the_tables_ids() -> None:
    assert _spec_problems(_LIVING_SPEC.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize(("old", "new", "kind", "extra", "gap"), _SPEC_PLANTS)
def test_the_spec_scan_reports_a_differing_id_and_a_gap(
    old: str, new: str, kind: str, extra: str, gap: str
) -> None:
    text = _LIVING_SPEC.read_text(encoding="utf-8")
    assert old in text
    assert _spec_problems(text.replace(old, new, 1)) == [
        f"the spec's {kind} rows name {extra}, which the table lacks",
        f"the spec's {kind} rows lack {gap}, which the table holds",
    ]


def _stub_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    """Put a `git` that runs `body` first on PATH."""
    folder = tmp_path / "git-bin"
    folder.mkdir(parents=True)
    (folder / "git").write_text(f"#!/bin/sh\n{body}\n")
    (folder / "git").chmod(0o755)
    monkeypatch.setenv("PATH", f"{folder}{os.pathsep}{os.environ['PATH']}")


def test_pin_git_returns_the_exit_and_the_lines_of_both_streams(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # the streams stay apart: stdout's lines, then stderr's, not as git printed them
    _stub_git(tmp_path, monkeypatch, "echo out; echo warn >&2; exit 1")
    assert cut_check._git("log") == (1, ["out", "warn"])
    _stub_git(
        tmp_path / "again", monkeypatch, "echo fatal: boom >&2; echo more; exit 2"
    )
    with pytest.raises(cut_check.Stop) as failed:
        cut_check._git("log", "-1")
    assert str(failed.value) == "git log failed: more fatal: boom"


def test_pin_git_passes_its_arguments_and_the_runner_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[list[str], dict[str, object]]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return subprocess.CompletedProcess(argv, 0, "a\nb\n", "")

    monkeypatch.setattr(subprocess, "run", run)
    assert cut_check._git("grep", "-n", "x") == (0, ["a", "b"])
    assert seen == [
        (
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
            + ["grep", "-n", "x"],
            {
                "cwd": Path(),
                "capture_output": True,
                "encoding": "utf-8",
                "env": {
                    **os.environ,
                    "GIT_NO_LAZY_FETCH": "1",
                    "GIT_NO_REPLACE_OBJECTS": "1",
                },
                "errors": "replace",
                "input": None,
                "timeout": 600,
            },
        )
    ]


def test_pin_git_a_missing_git_and_a_timeout_stop(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(cut_check.Stop) as absent:
        cut_check._git("log")
    assert str(absent.value) == "git is missing"

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git", "log"], 600)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(cut_check.Stop) as late:
        cut_check._git("log")
    assert str(late.value) == "git log timed out"

    def denied(*args: object, **kwargs: object) -> None:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(subprocess, "run", denied)
    with pytest.raises(cut_check.Stop) as refused:
        cut_check._git("log")
    assert str(refused.value) == "git: [Errno 13] Permission denied"
