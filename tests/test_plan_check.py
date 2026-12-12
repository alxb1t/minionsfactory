"""The plan check: a change's plan held to the tree built from it.

A repository under `tmp_path`, the check run in-process from inside it.
Why: 0103-fewer-rounds design D4.
"""

import importlib.util
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import ModuleType

import pytest

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-converge" / "scripts" / "plan_check.py"
_CHANGE = "0002-x"
_FOLDER = f"openspec/changes/{_CHANGE}"
_SPEC = "openspec/specs/cap/spec.md"
_MOD = (
    "def _gone() -> None:\n    pass\n\n\ndef _kept() -> None:\n    pass\n\n\n"
    "class Old:\n    pass\n\n\nLIMIT = 1\nOTHER: int = 2\n"
)
_TESTS = (
    "def test_gone() -> None:\n    pass\n\n\nasync def test_async() -> None:\n"
    "    pass\n\n\nclass T:\n    def test_nested(self) -> None:\n        pass\n"
)
_DESIGN = "# D\n\n## Context\n\nNone.\n"
_ONE = "- [x] 1 — One\n"
_GONE = "plan: openspec/specs/cap/spec.md:1 names {}, which the diff removes"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("plan_check", _SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


plan_check = _load()


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _commit(root: Path, files: dict[str, str], message: str) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", message)


def _repo(root: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """Commit a base, then a cut, in `root`; enter it and return the base."""
    root.mkdir()
    _git(root, "init", "-q")
    base = {
        ".gitignore": ".minions/\n",
        "src/mod.py": _MOD,
        "src/legacy.py": "LEGACY = 1\n",
        "tests/test_mod.py": _TESTS,
    }
    _commit(root, base, "base")
    first = _git(root, "rev-parse", "HEAD")
    cut = {f"{_FOLDER}/tasks.md": _ONE, f"{_FOLDER}/design.md": _DESIGN}
    _commit(root, cut, "cut")
    monkeypatch.chdir(root)
    return first


def _tasks(root: Path, progress: str, *tasks: str) -> None:
    text = f"## Progress\n\n{progress}\n## 1 — One\n\n{''.join(tasks)}"
    (root / _FOLDER / "tasks.md").write_text(text)


@pytest.mark.slow
def test_a_plan_check_finds_what_the_plan_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)

    def check() -> tuple[int, list[str]]:
        code = plan_check.main(["--change", _CHANGE, "--base", base])
        return code, capsys.readouterr().out.splitlines()

    # A ticked `Verify:` that exits non-zero names itself and what it printed.
    refs = "git rev-parse --verify nonesuch"
    _tasks(root, _ONE, f"- [x] 1.1 Fails.\n  Verify: `{refs}`.\n")
    assert check() == (
        1,
        [
            f"plan: 1.1 — `{refs}` exited 128",
            "  | fatal: Needed a single revision",
        ],
    )
    # Its output is cut to the first lines.
    seq = 'sh -c "seq 1 9; exit 1"'
    _tasks(root, _ONE, f"- [x] 1.1 Noisy.\n  Verify: `{seq}`.\n")
    assert check() == (
        1,
        [f"plan: 1.1 — `{seq}` exited 1", *(f"  | {n}" for n in range(1, 6))],
    )

    # A search that finds nothing passes when its `Verify:` says it prints nothing.
    search = "git grep -n -e zzz -- src"
    _tasks(
        root,
        _ONE,
        f"- [x] 1.1 Absent.\n  Verify: `{search}` prints nothing.\n",
        f"- [x] 1.2 Counted.\n  Verify: `{search}` prints `0`.\n",
    )
    assert check() == (0, ["plan: clean"])
    _tasks(root, _ONE, f"- [x] 1.1 Absent.\n  Verify: `{search}` prints a line.\n")
    assert check() == (1, [f"plan: 1.1 — `{search}` exited 1"])
    # Only a search may exit 1 and print nothing: `false` printing nothing fails.
    _tasks(root, _ONE, "- [x] 1.1 Silent.\n  Verify: `false` prints nothing.\n")
    assert check() == (1, ["plan: 1.1 — `false` exited 1"])

    # A command that exits 0 must print what its `Verify:` says: a `prints nothing`
    # search that finds a match fails, showing the match.
    found = "git grep -n -e Old -- src"
    other = "printed other than its Verify: says"
    _tasks(root, _ONE, f"- [x] 1.1 Present.\n  Verify: `{found}` prints nothing.\n")
    assert check() == (
        1,
        [f"plan: 1.1 — `{found}` {other}", "  | src/mod.py:9:class Old:"],
    )
    # Blank lines are output: a `prints nothing` search that finds them fails.
    blank = "grep ^$ src/mod.py"
    _tasks(root, _ONE, f"- [x] 1.1 Blank.\n  Verify: `{blank}` prints nothing.\n")
    assert check() == (1, [f"plan: 1.1 — `{blank}` {other}", *["  | "] * 5])
    # A count a `Verify:` names is the whole output: `printf 1` is not `2`, is `1`.
    _tasks(root, _ONE, "- [x] 1.1 Wrong.\n  Verify: `printf 1` prints `2`.\n")
    assert check() == (1, [f"plan: 1.1 — `printf 1` {other}", "  | 1"])
    _tasks(
        root,
        _ONE,
        "- [x] 1.1 Right.\n  Verify: `printf 1` prints `1`.\n",
        "- [x] 1.2 Reported.\n"
        "  Verify: `printf 1` prints `1`, then `printf 2` reports `1`.\n",
    )
    assert check() == (1, [f"plan: 1.2 — `printf 2` {other}", "  | 2"])
    # A `grep -c` that finds nothing exits 1 printing `0`, which `prints `0`` passes.
    counted = "grep -c zzz src/mod.py"
    _tasks(root, _ONE, f"- [x] 1.1 Zero.\n  Verify: `{counted}` prints `0`.\n")
    assert check() == (0, ["plan: clean"])
    _tasks(root, _ONE, f"- [x] 1.1 One.\n  Verify: `{counted}` prints `1`.\n")
    assert check() == (1, [f"plan: 1.1 — `{counted}` exited 1", "  | 0"])
    # Each command is held to the words after its own span.
    _tasks(
        root,
        _ONE,
        "- [x] 1.1 Both.\n"
        f"  Verify: `{search}` prints nothing, then `printf 1` prints `1`.\n",
        "- [x] 1.2 Order.\n"
        f"  Verify: `{found}` prints nothing, then `printf 1` prints `1`.\n",
    )
    assert check() == (
        1,
        [f"plan: 1.2 — `{found}` {other}", "  | src/mod.py:9:class Old:"],
    )

    # A HALT CHECK, a HUMAN phase's sub-task and a command naming `plan_check.py` are
    # not run.
    _tasks(
        root,
        f"{_ONE}- [x] 2 — Two **HUMAN**\n",
        "- [x] 1.1 **HALT CHECK** Confirm it.\n  Verify: `false`.\n",
        "- [x] 1.2 Run the guard.\n"
        "  Verify: `false plan_check.py` prints `plan: clean`.\n"
        "\n## 2 — Two\n\n- [x] 2.1 A person did it.\n  Verify: `false`.\n",
    )
    assert check() == (0, ["plan: clean"])

    # A span of double backticks, padded, holds the command inside.
    _tasks(root, _ONE, "- [x] 1.1 Padded.\n  Verify: `` true ``.\n")
    assert check() == (0, ["plan: clean"])

    # A command past the timeout, and one that cannot start, fail.
    with monkeypatch.context() as timeout_patch:
        timeout_patch.setattr(plan_check, "TIMEOUT_SECONDS", 0.5)
        _tasks(
            root,
            _ONE,
            "- [x] 1.1 Slow.\n  Verify: `sleep 5`.\n",
            "- [x] 1.2 Missing.\n  Verify: `nonesuch-program`.\n",
        )
        assert check() == (
            1,
            [
                "plan: 1.1 — `sleep 5` timed out",
                "plan: 1.2 — `nonesuch-program` exited 127",
                "  | No such file or directory",
            ],
        )

    # A box left unticked under a ticked phase; an unticked phase's are fine.
    _tasks(
        root,
        f"{_ONE}- [ ] 2 — Two\n",
        "- [x] 1.1 Done.\n  Verify: `true`.\n",
        "- [ ] 1.2 Left.\n  Verify: `false`.\n\n## 2 — Two\n\n- [ ] 2.1 Later.\n",
    )
    assert check() == (1, ["plan: 1.2 — unticked under the ticked phase 1"])

    # The build removes a function, a class, two constants and a file.
    (root / "src/mod.py").write_text("def _kept(x: int) -> None:\n    pass\n")
    (root / "src/legacy.py").unlink()
    spec = root / _SPEC
    spec.parent.mkdir(parents=True)
    spec.write_text("The `_gone` helper reads it.\nThe `_kept` helper reads it.\n")
    _tasks(root, _ONE, "- [x] 1.1 Read.\n  Verify: `true`.\n")
    assert check() == (1, [_GONE.format("_gone")])

    # A line saying it is removed names it without harm.
    spec.write_text(
        "The `_gone` helper is removed.\n`Old` → `New`\n"
        "**Reason**: `LIMIT` is not read.\n"
        "**Migration**: `OTHER` and `LEGACY` go; `legacy.py` too.\n"
    )
    assert check() == (0, ["plan: clean"])

    # Each removed name names itself, in the order the diff removes them.
    spec.write_text("`Old` `LIMIT` `OTHER` `LEGACY` `legacy.py` `_gone`\n")
    names = ["LEGACY", "_gone", "Old", "LIMIT", "OTHER", "legacy.py"]
    assert check() == (1, [_GONE.format(name) for name in names])

    # A line in a living requirement the delta removes names it without harm; the
    # same name in the next requirement, which the delta keeps, does not.
    spec.write_text(
        "## Requirements\n\n### Requirement: Capped reads\n\nIt holds `LIMIT`.\n\n"
        "### Requirement: Kept reads\n\nIt holds `LIMIT` too.\n"
    )
    held = f"plan: {_SPEC}:{{}} names LIMIT, which the diff removes"
    assert check() == (1, [held.format(5), held.format(9)])
    delta = root / _FOLDER / "specs/cap/spec.md"
    delta.parent.mkdir(parents=True)
    delta.write_text(
        "## MODIFIED Requirements\n\n### Requirement: Kept reads\n\nIt reads.\n\n"
        "## REMOVED Requirements\n\n### Requirement: Capped reads\n\n"
        "**Reason**: unread.\n"
    )
    assert check() == (1, [held.format(9)])
    delta.unlink()
    spec.write_text("The `_gone` helper is removed.\n")

    # The tasks never name a removed name to the plan's harm.
    _tasks(root, _ONE, "- [x] 1.1 Read `_gone`.\n  Verify: `true`.\n")
    assert check() == (0, ["plan: clean"])

    # The brief's copy may name it too; the proposal may not.
    brief = root / _FOLDER / "brief.md"
    brief.write_text("The version reads `_gone`.\n")
    assert check() == (0, ["plan: clean"])
    proposal = root / _FOLDER / "proposal.md"
    proposal.write_text("The version reads `_gone`.\n")
    assert check() == (
        1,
        [f"plan: {_FOLDER}/proposal.md:1 names _gone, which the diff removes"],
    )
    brief.unlink()
    proposal.unlink()

    # The design's `## Tests` section may; the rest of it may not.
    design = root / _FOLDER / "design.md"
    outside = "# D\n\n## Context\n\nSee `_gone`.\n\n## Tests\n\nThe `_gone` helper.\n"
    design.write_text(f"{outside}\n## Risks\n\nNone.\n")
    assert check() == (
        1,
        [f"plan: {_FOLDER}/design.md:5 names _gone, which the diff removes"],
    )
    design.write_text(outside.replace("See `_gone`.", "None."))
    assert check() == (0, ["plan: clean"])

    # A test of the base gone from the tree, indented or async or not, is named,
    # unless the design's `## Tests` section names it as a word.
    spec.write_text("None.\n")
    (root / "tests/test_mod.py").write_text("# none\n")
    design.write_text(_DESIGN)
    assert check() == (
        1,
        [
            "plan: test_async is gone since the base",
            "plan: test_gone is gone since the base",
            "plan: test_nested is gone since the base",
        ],
    )
    planned = "`test_async` and `test_gone` go; `test_nested_more` is new."
    design.write_text(f"{_DESIGN}\n## Tests\n\n{planned}\n")
    assert check() == (1, ["plan: test_nested is gone since the base"])
    design.write_text(
        f"{_DESIGN}\n## Tests\n\n`test_async`, `test_gone` and `test_nested` go.\n"
    )
    assert check() == (0, ["plan: clean"])

    # A sub-task marked `**CORPUS**`, ticked or not, needs its case in the corpus.
    marked = "- [x] 1.1 Read run data. **CORPUS** `open-cards`\n  Verify: `true`.\n"
    _tasks(root, _ONE, marked)
    assert check() == (
        1,
        ["plan: 1.1 — no case open-cards in scripts/corpus.toml"],
    )
    (root / "scripts").mkdir()
    (root / "scripts/corpus.toml").write_text('[[case]]\nname = "open-cards"\n')
    assert check() == (0, ["plan: clean"])
    _tasks(
        root,
        f"{_ONE}- [ ] 2 — Two\n",
        marked,
        "\n## 2 — Two\n\n- [ ] 2.1 Read more. **CORPUS** `ghost`\n",
    )
    assert check() == (1, ["plan: 2.1 — no case ghost in scripts/corpus.toml"])


def _commit_tasks(root: Path, *tasks: str) -> None:
    """Write `tasks.md` and commit it, so the tree is settled."""
    _tasks(root, _ONE, *tasks)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "tasks")


def test_a_command_named_twice_runs_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    ran = root / "ran.txt"
    command = 'sh -c "echo r >> ran.txt; printf 1"'
    _tasks(
        root,
        _ONE,
        f"- [x] 1.1 First.\n  Verify: `{command}` prints `1`.\n",
        f"- [x] 1.2 Second.\n  Verify: `{command}` prints `2`.\n",
        f"- [x] 1.3 Third.\n  Verify: `{command}`.\n",
    )
    code = plan_check.main(["--change", _CHANGE, "--base", base])
    other = "printed other than its Verify: says"
    assert (code, capsys.readouterr().out.splitlines()) == (
        1,
        [f"plan: 1.2 — `{command}` {other}", "  | 1"],
    )
    assert ran.read_text() == "r\n"


@pytest.mark.slow
def test_a_green_gate_record_passes_a_bare_pytest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    stub = tmp_path / "bin"
    stub.mkdir()
    collect = (
        f'case "$*" in *--collect-only*) exec {sys.executable} -m pytest "$@";; esac'
    )
    (stub / "pytest").write_text(f"#!/bin/sh\n{collect}\nexit 3\n")
    (stub / "pytest").chmod(0o755)
    monkeypatch.setenv("PATH", f"{stub}{os.pathsep}{os.environ['PATH']}")

    def check() -> tuple[int, list[str]]:
        code = plan_check.main(["--change", _CHANGE, "--base", base])
        return code, capsys.readouterr().out.splitlines()

    def record(dry: str | None = None) -> None:
        loaded = plan_check.gate()
        tree = loaded["settled_tree"]()
        dry = dry or loaded["dry_run"]()
        loaded["write_record"](loaded["records"]() / tree, dry, 1)

    bare = "- [x] 1.1 Suite.\n  Verify: `pytest -q`.\n"
    ran = ["plan: 1.1 — `pytest -q` exited 3"]
    # No `make gate` target to dry-run: no record can stand, and the pytest runs.
    _commit_tasks(root, bare)
    assert check() == (1, ran)
    # A green record for the tree and the dry run passes it unrun.
    _commit(root, {"Makefile": "gate:\n\t@true\n"}, "gate")
    record()
    assert check() == (0, ["plan: clean"])
    # A `Verify:` that names an output is no bare pytest: it runs.
    _commit_tasks(root, "- [x] 1.1 Suite.\n  Verify: `pytest -q` prints `1`.\n")
    record()
    assert check() == (1, ["plan: 1.1 — `pytest -q` exited 3"])
    # A pytest naming a path or node that is gone collects no test: a line, unrun.
    none = "collected no test"
    (root / "tests").mkdir(exist_ok=True)
    (root / "tests/test_here.py").write_text(
        "def test_here():\n    pass\n\n\ndef _helper():\n    pass\n\n\n"
        "def test_a():\n    pass\n\n\ndef test_b():\n    pass\n"
    )
    (root / "tests/test_empty.py").write_text("X = 1\n")
    (root / "tests/helpers.py").write_text("X = 1\n")
    (root / "docs").mkdir(exist_ok=True)
    (root / "docs/note.md").write_text("x\n")
    here = "tests/test_here.py::test_here"
    # A parameter id cannot be proved to exist without collecting, nor can a
    # directory, a file pytest never collects or a node that is no test.
    for named in (
        "tests/test_gone.py",
        "tests/test_here.py::test_gone",
        "tests/test_here.py::test_here[missing]",
        "docs",
        "tests/helpers.py",
        "tests/test_here.py::_helper",
    ):
        _commit_tasks(root, f"- [x] 1.1 Suite.\n  Verify: `pytest -q {named}`.\n")
        record()
        assert check() == (1, [f"plan: 1.1 — `pytest -q {named}` {none}"])
    # A directory that holds tests collects them, and is no bare pytest: it runs.
    _commit_tasks(root, "- [x] 1.1 Suite.\n  Verify: `pytest -q tests`.\n")
    record()
    assert check() == (1, ["plan: 1.1 — `pytest -q tests` exited 3"])
    _commit_tasks(root, f"- [x] 1.1 Suite.\n  Verify: `pytest -q {here}`.\n")
    record()
    assert check() == (0, ["plan: clean"])
    file = "tests/test_here.py"
    for named in (f"{file} -k gone", f"{file} -m gone", f"-c other.ini {file}"):
        _commit_tasks(root, f"- [x] 1.1 Suite.\n  Verify: `pytest -q {named}`.\n")
        record()
        assert check() == (1, [f"plan: 1.1 — `pytest -q {named}` {none}"])
    # Collection settles what the text cannot: a node under the wrong parent and
    # a file holding no test pass the text checks, and collect none.
    for named in (f"{file}::test_a::test_b", "tests/test_empty.py"):
        _commit_tasks(root, f"- [x] 1.1 Suite.\n  Verify: `pytest -q {named}`.\n")
        record()
        assert check() == (1, [f"plan: 1.1 — `pytest -q {named}` {none}"])
    _commit_tasks(root, f"- [x] 1.1 Suite.\n  Verify: `pytest -q {file}`.\n")
    record()
    assert check() == (0, ["plan: clean"])
    # A record of another dry run stands for another gate: the pytest runs.
    _commit_tasks(root, bare)
    record("0" * 64)
    assert check() == (1, ran)
    # An unsettled tree has no record: the pytest runs.
    record()
    (root / "stray.txt").write_text("x\n")
    assert check() == (1, ran)


@pytest.mark.slow
def test_a_green_record_vouches_n_and_k_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    stub = tmp_path / "bin"
    stub.mkdir()
    collect = (
        f'case "$*" in *--collect-only*) exec {sys.executable} -m pytest "$@";; esac'
    )
    (stub / "pytest").write_text(f"#!/bin/sh\n{collect}\nexit 3\n")
    (stub / "pytest").chmod(0o755)
    monkeypatch.setenv("PATH", f"{stub}{os.pathsep}{os.environ['PATH']}")
    file, other = "tests/test_here.py", "tests/test_other.py"
    (root / file).write_text("def test_a():\n    pass\n")
    (root / other).write_text("def test_b():\n    pass\n")
    (root / "Makefile").write_text("gate:\n\t@true\n")
    (root / "other.ini").write_text("[pytest]\n")
    vouched = (
        f"{file} -k test_a",
        f"-n 2 {file}",
        f"--numprocesses=2 {file}",
        f"{file} {other} -n auto",
    )
    ran = (f'{file} -m "not gone"', f"-c other.ini {file}")

    def check(*named: str) -> tuple[int, list[str]]:
        _commit_tasks(
            root,
            *(
                f"- [x] 1.{n} Suite.\n  Verify: `pytest -q {words}`.\n"
                for n, words in enumerate(named, start=1)
            ),
        )
        loaded = plan_check.gate()
        loaded["write_record"](
            loaded["records"]() / loaded["settled_tree"](), loaded["dry_run"](), 1
        )
        code = plan_check.main(["--change", _CHANGE, "--base", base])
        return code, capsys.readouterr().out.splitlines()

    assert check(*vouched, *ran) == (
        1,
        [
            f"plan: 1.{n} — `pytest -q {named}` exited 3"
            for n, named in enumerate(ran, start=len(vouched) + 1)
        ],
    )
    # A `-k` that selects no test collects none: a line, and no pytest runs.
    gone = f"{file} -k gone"
    assert check(gone) == (1, [f"plan: 1.1 — `pytest -q {gone}` collected no test"])
    # A `-n` with no worker count, or a word that is none, is no vouched option.
    for named in (f"-n many {file}", f"{file} -n"):
        assert check(named) == (
            1,
            [f"plan: 1.1 — `pytest -q {named}` collected no test"],
        )


def _logging_stubs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a `pytest` and a `make` on `PATH` that log each call; return the log.

    A `pytest --collect-only` is answered by the real one; any other call exits 3.
    """
    stub = tmp_path / "bin"
    stub.mkdir()
    log = tmp_path / "calls.log"
    collect = (
        f'case "$*" in *--collect-only*) exec {sys.executable} -m pytest "$@";; esac'
    )
    for name, body in (("pytest", collect), ("make", "")):
        (stub / name).write_text(
            f'#!/bin/sh\necho "{name} $*" >> {log}\n{body}\nexit 3\n'
        )
        (stub / name).chmod(0o755)
    monkeypatch.setenv("PATH", f"{stub}{os.pathsep}{os.environ['PATH']}")
    return log


def _calls(log: Path) -> list[str]:
    return sorted(log.read_text().splitlines()) if log.exists() else []


@pytest.mark.slow
def test_a_failed_group_ends_the_check_before_the_next(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    log = _logging_stubs(tmp_path, monkeypatch)
    suite = "pytest -q tests/test_mod.py"

    def cheap(code: int) -> str:
        return f'sh -c "echo sh >> {log}; exit {code}"'

    def check(code: int, box: str) -> tuple[int, list[str]]:
        _tasks(
            root,
            _ONE,
            f"- [x] 1.1 Cheap.\n  Verify: `{cheap(code)}`.\n",
            f"- [{box}] 1.2 Suite.\n  Verify: `{suite}`.\n",
        )
        argv = ["--change", _CHANGE, "--base", base]
        return plan_check.main(argv), capsys.readouterr().out.splitlines()

    # A box left unticked ends the check before any command runs.
    assert check(1, " ") == (1, ["plan: 1.2 — unticked under the ticked phase 1"])
    assert _calls(log) == []
    # A cheap command that fails ends it after the collections, before a pytest run.
    assert check(1, "x") == (1, [f"plan: 1.1 — `{cheap(1)}` exited 1"])
    assert _calls(log) == [f"{suite} --collect-only -q", "sh"]
    # With the quick group clean, the long group runs.
    log.unlink()
    assert check(0, "x") == (1, [f"plan: 1.2 — `{suite}` exited 3"])
    assert _calls(log) == [suite, f"{suite} --collect-only -q", "sh"]


@pytest.mark.slow
def test_a_quick_check_runs_no_pytest_and_no_make(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    log = _logging_stubs(tmp_path, monkeypatch)
    suite = "pytest -q tests/test_mod.py"

    def quick(search: str) -> tuple[int, list[str]]:
        _tasks(
            root,
            _ONE,
            f"- [x] 1.1 Search.\n  Verify: `{search}`.\n",
            f"- [x] 1.2 Suite.\n  Verify: `{suite}`.\n",
            "- [x] 1.3 Gate.\n  Verify: `make gate`.\n",
            "- [x] 1.4 **HALT CHECK** Premise.\n  Verify: `false`.\n",
            "- [ ] 1.5 Left.\n  Verify: `false`.\n",
        )
        argv = ["--change", _CHANGE, "--base", base, "--quick"]
        return plan_check.main(argv), capsys.readouterr().out.splitlines()

    gone = "git grep -q -e zzz -- src"
    assert quick(gone) == (1, [f"plan: 1.1 — `{gone}` exited 1"])
    assert _calls(log) == [f"{suite} --collect-only -q"]
    # Every command holding, it is clean: the box left, the HALT CHECK, the pytest
    # run and the `make` are no part of it.
    log.unlink()
    assert quick("git grep -q -e _kept -- src") == (0, ["plan: clean"])
    assert _calls(log) == [f"{suite} --collect-only -q"]


def _timing_out(monkeypatch: pytest.MonkeyPatch, *texts: str) -> None:
    """Make each named command time out, the rest run as they do."""
    real = plan_check.run

    def run(text: str, root: Path, limit: float | None = None) -> plan_check.Result:
        if text in texts:
            return plan_check.Result(-1, "", True)
        return real(text, root, limit)

    monkeypatch.setattr(plan_check, "run", run)


@pytest.mark.slow
def test_a_timed_out_line_of_the_quick_group_leaves_the_long_group_judged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    log = _logging_stubs(tmp_path, monkeypatch)
    suite = "pytest -q tests/test_mod.py"
    _tasks(
        root,
        _ONE,
        "- [x] 1.1 Slow.\n  Verify: `sleep 5`.\n",
        f"- [x] 1.2 Suite.\n  Verify: `{suite}`.\n",
    )
    _timing_out(monkeypatch, "sleep 5")
    code = plan_check.main(["--change", _CHANGE, "--base", base])
    assert (code, capsys.readouterr().out.splitlines()) == (
        1,
        ["plan: 1.1 — `sleep 5` timed out", f"plan: 1.2 — `{suite}` exited 3"],
    )
    assert suite in _calls(log)


@pytest.mark.slow
def test_a_timed_out_or_failed_collection_says_why(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    suite, broken = "pytest -q tests/test_mod.py", "pytest -q tests/test_bad.py"
    (root / "tests" / "test_bad.py").write_text("import not_a_module_here\n")
    _tasks(
        root,
        _ONE,
        f"- [x] 1.1 Suite.\n  Verify: `{suite}`.\n",
        f"- [x] 1.2 Broken.\n  Verify: `{broken}`.\n",
    )
    _timing_out(monkeypatch, f"{suite} --collect-only -q")
    code = plan_check.main(["--change", _CHANGE, "--base", base])
    out = capsys.readouterr().out.splitlines()
    assert code == 1
    assert out[:2] == [
        f"plan: 1.1 — `{suite}` timed out",
        f"plan: 1.2 — `{broken}` collected no test",
    ]
    assert any(line.startswith("  | ") and "test_bad.py" in line for line in out[2:])


@pytest.mark.slow
def test_a_collection_that_finds_no_test_is_a_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    log = _logging_stubs(tmp_path, monkeypatch)
    selected = "pytest -q tests/test_mod.py -k absent"
    missing = "pytest -q tests/test_none.py"
    listed = "pytest -q tests/test_mod.py --collect-only"
    _tasks(
        root,
        _ONE,
        f"- [x] 1.1 Selected.\n  Verify: `{selected}`.\n",
        f"- [x] 1.2 Missing.\n  Verify: `{missing}`.\n",
        f"- [x] 1.3 Listed.\n  Verify: `{listed}`.\n",
    )

    def check(*args: str) -> tuple[int, list[str]]:
        code = plan_check.main(["--change", _CHANGE, "--base", base, *args])
        return code, capsys.readouterr().out.splitlines()

    # With no green record, each fails as a line and runs no pytest; a pytest that
    # collects is a command of its own, and is not collected again.
    assert check() == (
        1,
        [
            f"plan: 1.1 — `{selected}` collected no test",
            f"plan: 1.2 — `{missing}` collected no test",
        ],
    )
    assert _calls(log) == [
        listed,
        f"{selected} --collect-only -q",
        f"{missing} --collect-only -q",
    ]
    # The build's `--only` collects too.
    assert check("--only", "1.1") == (
        1,
        [f"plan: 1.1 — `{selected}` collected no test"],
    )


def test_quick_and_only_exit_2(capsys: pytest.CaptureFixture[str]) -> None:
    argv = ["--change", _CHANGE, "--base", "HEAD", "--quick", "--only", "1.1"]
    assert plan_check.main(argv) == 2
    assert capsys.readouterr().out.splitlines() == [
        "plan: cannot check — --quick and --only are alone"
    ]


def test_a_command_naming_a_revision_is_keyed_by_head() -> None:
    for text in (
        "git rev-parse --verify HEAD",
        "git log -1",
        "git diff HEAD~1 --stat",
        "printf deadbeef",
        "git",
        "git grep -q marker other -- src",
        "sh -c 'git diff --quiet other'",
        "printf 1",
        "ruff check .",
        "git ls-files src",
    ):
        assert plan_check.keyed(text, "abc") == f"{text}\nabc"


def test_a_script_file_that_reads_git_is_keyed_by_head() -> None:
    for text in (
        "sh check-refs.sh",
        "sh plain.sh",
        "sh locked.sh",
        "sh outer.sh",
        "sh loop.sh",
    ):
        assert plan_check.keyed(text, "abc") == f"{text}\nabc"


@pytest.mark.slow
def test_a_wrapped_git_command_is_not_reused_once_a_branch_moves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    (root / "check-refs.sh").write_text("git diff --quiet other HEAD\n")
    commands = (
        "git diff --quiet other HEAD",
        "git grep -q LEGACY other -- src/legacy.py",
        "sh -c 'git diff --quiet other HEAD'",
        "sh check-refs.sh",
        "sh -c 'sh check-refs.sh'",
    )
    _commit_tasks(
        root,
        *(
            f"- [x] 1.{n} Wrapped.\n  Verify: `{c}`.\n"
            for n, c in enumerate(commands, 1)
        ),
    )
    _git(root, "branch", "other")

    def check() -> tuple[int, list[str]]:
        code = plan_check.main(["--change", _CHANGE, "--base", base])
        return code, capsys.readouterr().out.splitlines()

    assert check() == (0, ["plan: clean"])
    empty = _git(root, "hash-object", "-t", "tree", "/dev/null")
    _git(root, "branch", "-f", "other", _git(root, "commit-tree", empty, "-m", "x"))
    assert check() == (
        1,
        [f"plan: 1.{n} — `{c}` exited 1" for n, c in enumerate(commands, 1)],
    )


def test_the_gate_vouches_only_for_tests_it_discovers(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    _repo(root, monkeypatch)
    assert plan_check.gate_discovers("extras/test_x.py", root)
    (root / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n'
    )
    assert plan_check.gate_discovers("tests/test_mod.py::test_gone", root)
    assert not plan_check.gate_discovers("extras/test_x.py", root)
    assert not plan_check.gate_discovers("tests/../extras/test_x.py", root)
    (root / "tests" / "conftest.py").write_text('collect_ignore = ["test_mod.py"]\n')
    assert not plan_check.gate_discovers("tests/test_mod.py", root)
    (root / "tests" / "conftest.py").unlink()
    (root / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\ntestpaths = ["tests"]\n'
        'addopts = "--ignore=tests/test_mod.py"\n'
    )
    assert not plan_check.gate_discovers("tests/test_mod.py", root)


@pytest.mark.slow
def test_a_timed_out_command_does_not_wait_on_an_escaped_childs_pipe(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    _repo(root, monkeypatch)
    # why: the limit gives the child time to start the escaped one under the gate's
    # load; killed sooner, nothing holds the pipe and the drain path never runs
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 3)
    monkeypatch.setattr(plan_check, "DRAIN_SECONDS", 0.3)
    child = (
        "import subprocess, sys; "
        "subprocess.Popen(['sleep', '20'], start_new_session=True); "
        "import time; time.sleep(20)"
    )
    command = f'{sys.executable} -c "{child}"'
    started = time.monotonic()
    assert plan_check.run(command, root) == plan_check.Result(-1, "", True)
    assert time.monotonic() - started < 8
    subprocess.run(["pkill", "-f", "sleep 20"], check=False)


@pytest.mark.slow
def test_a_result_is_kept_by_tree_and_reused(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    ran = tmp_path / "ran.txt"
    counted = f'sh -c "echo r >> {ran}; printf 1"'
    bare = "git rev-parse --verify HEAD"
    tasks = (
        f"- [x] 1.1 Counted.\n  Verify: `{counted}` prints `1`.\n",
        f"- [x] 1.2 Bare.\n  Verify: `{bare}`.\n",
    )
    _commit_tasks(root, *tasks)
    kept = root / ".minions" / "plan-check"

    def check() -> tuple[int, list[str], int]:
        code = plan_check.main(["--change", _CHANGE, "--base", base])
        out = capsys.readouterr().out.splitlines()
        return code, out, len(list(kept.glob("*/*")))

    def runs() -> int:
        return len(ran.read_text().splitlines())

    assert check() == (0, ["plan: clean"], 2)
    assert (check(), runs()) == ((0, ["plan: clean"], 2), 1)
    _git(root, "commit", "-q", "--allow-empty", "-m", "empty")
    assert (check(), runs()) == ((0, ["plan: clean"], 4), 2)
    # Another tree has its own results, and a result is judged by the words that
    # name it.
    _commit_tasks(root, tasks[0].replace("prints `1`", "prints `2`"))
    other = "printed other than its Verify: says"
    out = [f"plan: 1.1 — `{counted}` {other}", "  | 1"]
    assert (check(), runs()) == ((1, out, 5), 3)
    assert (check(), runs()) == ((1, out, 5), 3)
    # An unsettled tree reads nothing and keeps nothing.
    (root / _FOLDER / "tasks.md").write_text(_ONE + tasks[0])
    assert (check(), runs()) == ((0, ["plan: clean"], 5), 4)
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 0.5)
    _commit_tasks(root, "- [x] 1.1 Slow.\n  Verify: `sleep 5`.\n")
    assert check() == (1, ["plan: 1.1 — `sleep 5` timed out"], 5)
    # A store that is a link keeps nothing.
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 600)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    shutil.rmtree(kept)
    kept.symlink_to(elsewhere)
    _commit_tasks(root, tasks[0])
    assert (check(), runs()) == ((0, ["plan: clean"], 0), 5)
    assert list(elsewhere.iterdir()) == []


@pytest.mark.parametrize("moved", [False, True], ids=["minions", "factory"])
def test_factory_refusal_the_plan_check_store_is_in_the_picked_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, moved: bool
) -> None:
    root = tmp_path / "repo"
    _repo(root, monkeypatch)
    if moved:
        (root / ".factory").mkdir()
        (root / ".factory" / ".gitignore").write_text("/local/\n")

    kept = root.resolve() / (".factory/local" if moved else ".minions")

    assert plan_check.store("abc") == kept / "plan-check" / "abc"


def test_case_f_a_linked_store_takes_nothing_and_a_file_store_is_swallowed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0136-status-log design, the pin.
    result = plan_check.Result(0, "out")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    linked = tmp_path / "linked"
    linked.symlink_to(elsewhere)
    under = tmp_path / "under"
    under.symlink_to(elsewhere)
    for folder in (linked, under / "tree"):
        monkeypatch.setattr(plan_check, "store", lambda tree, folder=folder: folder)
        plan_check.keep("tree", "key", result)
        assert list(elsewhere.iterdir()) == []

    store = tmp_path / "store"
    store.write_text("a file\n")
    monkeypatch.setattr(plan_check, "store", lambda tree: store)
    plan_check.keep("tree", "key", result)
    assert store.read_text() == "a file\n"
    # Twin: a store folder that is a folder takes the result.
    monkeypatch.setattr(plan_check, "store", lambda tree: tmp_path / "kept")
    plan_check.keep("tree", "key", result)
    assert len(list((tmp_path / "kept").iterdir())) == 1


def _gone(pid: int) -> bool:
    """Return whether a process is gone, waiting up to 5 s for it to be."""
    for _ in range(100):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def _pid(path: Path) -> int:
    """Return the pid a command wrote to `path`, waiting up to 10 s for it."""
    for _ in range(200):
        if path.exists() and path.read_text().strip():
            return int(path.read_text())
        time.sleep(0.05)
    raise AssertionError(f"{path} was never written")


def test_a_pytest_with_n_takes_every_slot(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(plan_check, "CPUS", 8)
    for argv in (
        ["pytest", "-n", "auto"],
        ["uv", "run", "pytest", "-q", "-nauto"],
        ["python", "-m", "pytest", "-n4", "tests"],
        ["pytest", "--numprocesses=2"],
        ["pytest", "--numprocesses", "2"],
    ):
        assert plan_check.weight(argv) == 8
    for argv in (
        ["pytest", "-q", "-p", "no:cacheprovider"],
        ["git", "grep", "-n", "pytest"],
        ["make", "-n", "gate"],
    ):
        assert plan_check.weight(argv) == 1


@pytest.mark.slow
def test_a_timed_out_command_loses_its_process_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    _repo(root, monkeypatch)
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 1.5)
    kid = tmp_path / "kid"
    command = f'sh -c "sleep 30 & echo $! > {kid}; wait"'
    assert plan_check.run(command, root) == plan_check.Result(-1, "", True)
    assert _gone(_pid(kid))
    assert not plan_check.RUNNING


def test_every_pytest_runs_without_the_cache_provider(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    _repo(root, monkeypatch)
    monkeypatch.delenv("PYTEST_ADDOPTS", raising=False)
    option = "-p no:cacheprovider\n"
    assert plan_check.run("printenv PYTEST_ADDOPTS", root) == (0, option, False, "")
    monkeypatch.setenv("PYTEST_ADDOPTS", "-q")
    assert plan_check.run("printenv PYTEST_ADDOPTS", root) == (
        0,
        f"-q {option}",
        False,
        "",
    )


def test_a_command_runs_without_virtual_env(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("VIRTUAL_ENV", "/elsewhere")
    monkeypatch.setenv("KEPT", "yes")
    assert plan_check.run("printenv VIRTUAL_ENV", tmp_path) == (1, "", False, "")
    assert plan_check.run("printenv KEPT", tmp_path) == (0, "yes\n", False, "")


def test_stderr_is_shown_and_never_compared(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    both = 'sh -c "echo 1; echo warn >&2"'
    assert plan_check.run(both, tmp_path) == (0, "1\n", False, "warn\n")
    # A warning on stderr beside the exact stdout passes.
    counted = plan_check.Command("sh", 1)
    assert (
        plan_check.report("1.1", counted, plan_check.Result(0, "1\n", False, "w")) == []
    )
    # A failure shows the first lines of stdout, then of stderr.
    noisy = plan_check.Result(0, "9\n", False, "".join(f"w{n}\n" for n in range(7)))
    assert plan_check.report("1.1", counted, noisy) == [
        "plan: 1.1 — `sh` printed other than its Verify: says",
        "  | 9",
        *(f"  | w{n}" for n in range(plan_check.SHOWN)),
    ]
    # A result kept holds its stderr; one kept without it is read as none kept.
    monkeypatch.setattr(plan_check, "store", lambda tree: tmp_path / "kept")
    plan_check.keep("tree", "key", noisy)
    assert plan_check.load("tree", "key") == noisy
    (path,) = (tmp_path / "kept").iterdir()
    path.write_text('{"exit": 0, "output": "9\\n"}')
    assert plan_check.load("tree", "key") is None


def test_a_span_after_an_output_verb_is_output() -> None:
    def found(verify: str) -> list[tuple[str, int | None]]:
        return [(c.text, c.count) for c in plan_check.commands(verify)]

    # Each span after the verb is output; `then`, a `;` or a sentence end ends it.
    assert found("`a` prints `1`, then `b` prints `2`") == [("a", 1), ("b", 2)]
    assert found("`a` prints `1`; `b` exits `0`") == [("a", 1), ("b", None)]
    assert found("`a` prints `1`. `b` exits `0`") == [("a", 1), ("b", None)]
    assert found("`a` exits `1` with `$(date)`") == [("a", None)]
    assert found("`a` lists `x`, `y` and `z`") == [("a", None)]
    # A comma is no end: the price of the rule.
    assert [c.text for c in plan_check.commands("`a` prints `1`, `b` prints `2`")] == [
        "a"
    ]
    # A `, and` or `, or` before a span a verb follows opens a clause; before one with
    # no verb it ends a list.
    assert found("`a` prints `2`, and `b` prints `1`") == [("a", 2), ("b", 1)]
    assert found("`a` prints `2`, or `b` exits `1`") == [("a", 2), ("b", None)]
    assert found("`a` lists `x`, `y`, and `z`") == [("a", None)]
    # Output stays set past a bare `and` or `or`; no clause for them is needed.
    assert found("`a` names `x` or `y`, then `b` names `z`") == [
        ("a", None),
        ("b", None),
    ]
    # Only a verb right before a span opens output: words between them make a command.
    assert found("`a` prints one integer, a space and `b`.") == [
        ("a", None),
        ("b", None),
    ]
    assert found("`a` prints a line of `b`.") == [("a", None), ("b", None)]
    assert found("`a` exits `0`, and `b` prints nothing.") == [("a", None), ("b", None)]
    assert found("`a` and `b` exit 0.") == [("a", None), ("b", None)]
    # A `Verify:` label ends output, so the next label's span is a command.
    assert found("`a` prints a line\n  Verify: `b` exits `0`") == [
        ("a", None),
        ("b", None),
    ]
    # A new sentence reopens output only at a verb right before a span.
    assert found("`a` prints `1`. It says `b`, `c`. `d` exits `0`.") == [
        ("a", 1),
        ("d", None),
    ]
    # Cards S1, R2 and S7: a noun's verb before a command, or before output, as
    # the sentence goes.
    guard = "`a` exits `0`, then the test that holds the guard, `b`, exits `0`."
    assert found(guard) == [("a", None), ("b", None)]
    ends = "`a` exits `0`. The file that names the rule, `b`, prints `1`."
    assert found(ends) == [("a", None), ("b", 1)]
    assert found("`a` exits `0`; the script that reads it, `b`, exits `0`.") == [
        ("a", None),
        ("b", None),
    ]
    assert found("`a` exits `0`. The file that prints `b`.") == [("a", None)]
    assert found("`a` exits `0`; the line that reads `done` stands.") == [("a", None)]
    # A comma ends nothing, so `c` after a verb's span is output with it.
    assert found("`a` exits `0`. The file that says `b`, `c` exits `0`.") == [
        ("a", None)
    ]


def test_exits_names_the_exit_a_command_must_have(tmp_path: Path) -> None:
    command = plan_check.commands("`a` exits `2` with `text`")[0]
    assert command == plan_check.Command("a", None, False, 2)
    assert plan_check.commands("`a` exits `x`")[0].exits is None
    assert plan_check.passed(command, 2, "")
    assert not plan_check.passed(command, 0, "")
    assert not plan_check.passed(command, 1, "")
    # With no exit named, a command holds to 0, a search that finds nothing to 1 too.
    plain = plan_check.Command("sh", None)
    assert plan_check.passed(plain, 0, "") and not plan_check.passed(plain, 2, "")
    search = plan_check.Command("git grep x", None, True)
    assert plan_check.passed(search, 1, "")
    # The exit and the output are both held.
    counted = plan_check.Command("sh", 3, False, 2)
    assert plan_check.passed(counted, 2, "3\n") and not plan_check.passed(
        counted, 2, "4"
    )
    # A report says `exited` for any code but the one held, 0 when none is named.
    result = plan_check.Result(0, "")
    assert plan_check.report("1.1", command, result) == ["plan: 1.1 — `a` exited 0"]
    wrong = plan_check.Result(2, "9\n")
    assert plan_check.report("1.1", counted, wrong) == [
        "plan: 1.1 — `sh` printed other than its Verify: says",
        "  | 9",
    ]
    assert plan_check.report("1.1", plain, plan_check.Result(3, "")) == [
        "plan: 1.1 — `sh` exited 3"
    ]
    # A pytest that says it exits 1 runs: the green gate does not vouch for it.
    for exits, vouched in ((None, True), (0, True), (1, False)):
        pytest_command = plan_check.Command("pytest -q", None, False, exits)
        assert plan_check.bare_pytest(pytest_command, tmp_path) is vouched


@pytest.mark.slow
def test_commands_run_side_by_side_and_print_in_task_order(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    monkeypatch.setattr(plan_check, "CPUS", 4)
    monkeypatch.setattr(plan_check, "load_average", lambda: 0.0)
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 30)
    left = 'sh -c "touch one; while [ ! -e two ]; do sleep 0.05; done; exit 3"'
    right = 'sh -c "touch two; while [ ! -e one ]; do sleep 0.05; done; exit 4"'
    last = 'sh -c "exit 5"'
    _tasks(
        root,
        _ONE,
        f"- [x] 1.1 Left.\n  Verify: `{left}`.\n",
        f"- [x] 1.2 Right.\n  Verify: `{right}`.\n",
        f"- [x] 1.3 Last.\n  Verify: `{last}`.\n",
    )
    code = plan_check.main(["--change", _CHANGE, "--base", base])
    assert (code, capsys.readouterr().out.splitlines()) == (
        1,
        [
            f"plan: 1.1 — `{left}` exited 3",
            f"plan: 1.2 — `{right}` exited 4",
            f"plan: 1.3 — `{last}` exited 5",
        ],
    )

    # A `pytest` with `-n` runs alone, and a `make` runs beside no other `make`.
    stub = tmp_path / "bin"
    stub.mkdir()
    for name in ("pytest", "make"):
        (stub / name).write_text(
            f'#!/bin/sh\necho "start {name} $*" >> "$STUB_LOG"\nsleep 0.3\n'
            f'echo "end {name} $*" >> "$STUB_LOG"\n'
        )
        (stub / name).chmod(0o755)
    log = tmp_path / "log"
    monkeypatch.setenv("STUB_LOG", str(log))
    monkeypatch.setenv("PATH", f"{stub}{os.pathsep}{os.environ['PATH']}")
    work = ["pytest -q", "make one", "make two", "pytest -n 2"]
    assert set(plan_check.schedule(work, root)) == set(work)
    lines = log.read_text().splitlines()
    assert sorted(lines[:2]) == ["start make one", "start pytest -q"]
    assert lines.index("start make two") > lines.index("end make one")
    assert lines[-2:] == ["start pytest -n 2", "end pytest -n 2"]


@pytest.mark.slow
def test_a_command_starts_under_the_load_or_when_none_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(plan_check, "CPUS", 4)
    log = tmp_path / "log"
    for name in ("one", "two"):
        script = tmp_path / name
        script.write_text(
            f"#!/bin/sh\necho start {name} >> {log}\nsleep 0.3\n"
            f"echo end {name} >> {log}\n"
        )
        script.chmod(0o755)
    work = [str(tmp_path / "one"), str(tmp_path / "two")]
    # Over the cores, the first command starts with none running; the second waits.
    monkeypatch.setattr(plan_check, "load_average", lambda: 99.0)
    assert set(plan_check.schedule(work, tmp_path)) == set(work)
    assert log.read_text().splitlines() == [
        "start one",
        "end one",
        "start two",
        "end two",
    ]
    # Under the cores, both start together.
    log.unlink()
    monkeypatch.setattr(plan_check, "load_average", lambda: 0.0)
    plan_check.schedule(work, tmp_path)
    assert sorted(log.read_text().splitlines()[:2]) == ["start one", "start two"]
    # A load the machine cannot give is no load.
    monkeypatch.undo()
    monkeypatch.setattr(os, "getloadavg", lambda: (3.0, 0.0, 0.0))
    assert plan_check.load_average() == 3.0

    def unreadable() -> tuple[float, float, float]:
        raise OSError("no load")

    monkeypatch.setattr(os, "getloadavg", unreadable)
    assert plan_check.load_average() == 0.0


@pytest.mark.slow
def test_a_waiting_command_rereads_the_load_each_second(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(plan_check, "CPUS", 4)
    loads = [99.0, 99.0]
    reads: list[float] = []

    def load() -> float:
        reads.append(0.0)
        return loads.pop(0) if loads else 0.0

    monkeypatch.setattr(plan_check, "load_average", load)
    first = 'sh -c "while [ ! -e flag ]; do sleep 0.05; done; exit 3"'
    second = 'sh -c "touch flag; exit 4"'
    results = plan_check.schedule([first, second], tmp_path, 10)
    assert (results[first].code, results[second].code) == (3, 4)
    assert len(reads) > 2


@pytest.mark.slow
def test_a_verify_timeout_line_sets_the_limit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    agents = root / "AGENTS.md"
    # No file, no line, no integer and an integer below one give 600.
    assert plan_check.verify_limit(root) == 600
    for text in (
        "Limit 5 s.\n",
        "**Verify timeout:** none\n7\n",
        "**Verify timeout:** 0 s\n",
        "**Verify timeout:** -30\n",
    ):
        agents.write_text(text)
        assert plan_check.verify_limit(root) == 600
    # A limit past a day is a day: the selector refuses one near 25 days.
    agents.write_text("**Verify timeout:** 3000000\n")
    assert plan_check.verify_limit(root) == 86_400
    # The first integer after the label is the limit, and the patched default stands.
    agents.write_text("Gate 9.\n**Verify timeout:** 90 s, then 5.\n")
    assert plan_check.verify_limit(root) == 90
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 0.5)
    agents.write_text("")
    assert plan_check.verify_limit(root) == 0.5
    # `run` and `schedule` end a command at the limit they are given.
    assert plan_check.run("sleep 5", root, 0.3).timed_out
    assert plan_check.schedule(["sleep 5"], root, 0.3)["sleep 5"].timed_out
    # The check reads the line: a limit of 1 s ends `sleep 5`, which 600 s would not.
    monkeypatch.setattr(plan_check, "TIMEOUT_SECONDS", 600)
    agents.write_text("**Verify timeout:** 1\n")
    _tasks(root, _ONE, "- [x] 1.1 Slow.\n  Verify: `sleep 5`.\n")
    assert plan_check.main(["--change", _CHANGE, "--base", base]) == 1
    assert capsys.readouterr().out.splitlines() == ["plan: 1.1 — `sleep 5` timed out"]


def test_sigterm_ends_the_commands_running(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    pidfile = tmp_path / "pid"
    command = f'sh -c "echo $$ > {pidfile}; exec sleep 30"'
    _tasks(root, _ONE, f"- [x] 1.1 Wait.\n  Verify: `{command}`.\n")
    process = subprocess.Popen(
        [sys.executable, str(_SCRIPT), "--change", _CHANGE, "--base", base],
        cwd=root,
        stdout=subprocess.DEVNULL,
    )
    pid = _pid(pidfile)
    process.send_signal(signal.SIGTERM)
    assert process.wait(timeout=10) == 143
    assert _gone(pid)


def test_only_runs_the_named_sub_tasks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)
    ran = root / "ran.txt"
    _tasks(
        root,
        "- [ ] 1 — One\n- [x] 2 — Two\n",
        f'- [ ] 1.1 Open.\n  Verify: `sh -c "echo one >> {ran}; exit 1"`.\n',
        f'- [x] 1.2 Ticked.\n  Verify: `sh -c "echo two >> {ran}"`.\n',
        f'- [ ] 2.3 **HALT CHECK** Premise.\n  Verify: `sh -c "echo halt >> {ran}"`.\n',
        "- [ ] 1.4 Suite.\n"
        f'  Verify: `sh -c "echo suite >> {ran}" tests/test_plan_check.py`.\n',
        "- [ ] 1.5 Self.\n"
        f'  Verify: `sh -c "echo self >> {ran}" other/plan_check.py`.\n',
        "- [ ] 1.6 Prose.\n  Verify: the file docs/x.md exists on disk.\n",
    )

    def only(*ids: str) -> tuple[int, list[str]]:
        argv = ["--change", _CHANGE, "--base", base, "--only", *ids]
        return plan_check.main(argv), capsys.readouterr().out.splitlines()

    def done() -> list[str]:
        return sorted(ran.read_text().split())

    code, lines = only("1.1", "2.3", "1.4", "1.5")

    assert code == 1
    assert lines[0].startswith("plan: 1.1 — `sh -c ")
    assert lines[0].endswith("` exited 1")
    assert len(lines) == 1
    assert done() == ["halt", "one", "suite"]
    assert only("1.2") == (0, ["plan: clean"])
    assert done() == ["halt", "one", "suite", "two"]

    code, lines = only("1.1", "x")

    assert code == 2
    assert lines[0].startswith("plan: cannot check — --only takes ids like 3.2")
    assert done() == ["halt", "one", "suite", "two"]
    # A named `Verify:` with no command is checked by nothing: the check stops.
    assert only("1.6") == (
        2,
        ["plan: cannot check — 1.6: its Verify: names no command"],
    )


@pytest.mark.slow
def test_what_the_plan_check_cannot_read_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "repo"
    base = _repo(root, monkeypatch)

    def check(*args: str) -> tuple[int, str]:
        code = plan_check.main(["--change", _CHANGE, "--base", base, *args])
        return code, capsys.readouterr().out.strip()

    def refused(change: str, rev: str) -> tuple[int, str]:
        code = plan_check.main(["--change", change, f"--base={rev}"])
        return code, capsys.readouterr().out.strip()

    # A base naming no commit.
    code, said = refused(_CHANGE, "nonesuch")
    assert code == 2
    assert said.startswith("plan: cannot check — git merge-base failed: fatal:")
    # A base or an id the check will not read.
    for change, rev in ((_CHANGE, "--all"), ("../x", base)):
        code, said = refused(change, rev)
        assert code == 2
        assert said.startswith("plan: cannot check — the change id or the base")

    # A span `tokens()` cannot split, and a stray backtick.
    _tasks(root, _ONE, '- [x] 1.1 Open.\n  Verify: `grep "x`.\n')
    code, said = check()
    assert (code, said.startswith("plan: cannot check — 1.1: ")) == (2, True)
    _tasks(root, _ONE, "- [x] 1.1 Stray.\n  Verify: `true` and `.\n")
    code, said = check()
    assert (code, said.startswith("plan: cannot check — 1.1: ")) == (2, True)

    # A corpus file that does not parse, for a sub-task marked `**CORPUS**`.
    marked = "- [x] 1.1 Read. **CORPUS** `open-cards`\n  Verify: `true`.\n"
    _tasks(root, _ONE, marked)
    (root / "scripts").mkdir()
    (root / "scripts/corpus.toml").write_text("[[case\n")
    code, said = check()
    assert (code, said.startswith("plan: cannot check — scripts/corpus.toml: ")) == (
        2,
        True,
    )

    # No `tasks.md`.
    (root / _FOLDER / "tasks.md").unlink()
    assert check() == (2, "plan: cannot check — tasks.md: No such file or directory")
    run = subprocess.run(
        [sys.executable, str(_SCRIPT), "--change", _CHANGE, "--base", base],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert (run.returncode, run.stdout.strip()) == (
        2,
        "plan: cannot check — tasks.md: No such file or directory",
    )

    # No git, and a directory that is no repository.
    path = os.environ["PATH"]
    monkeypatch.setenv("PATH", "")
    assert check() == (2, "plan: cannot check — git is missing")
    monkeypatch.setenv("PATH", path)
    elsewhere = tmp_path / "plain"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    code, said = check()
    assert code == 2
    assert said.startswith("plan: cannot check — git rev-parse failed: fatal:")


def _recorded(
    monkeypatch: pytest.MonkeyPatch, done: subprocess.CompletedProcess[str]
) -> list[tuple[list[str], dict[str, object]]]:
    seen: list[tuple[list[str], dict[str, object]]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return done

    monkeypatch.setattr(subprocess, "run", run)
    return seen


def test_pin_git_returns_the_finished_call_and_stops_outside_ok(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    done = subprocess.CompletedProcess([], 0, "out\n", "")
    seen = _recorded(monkeypatch, done)
    assert plan_check._git(tmp_path, "log", "-1") is done
    assert seen == [
        (
            ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
            + ["log", "-1"],
            {
                "cwd": tmp_path,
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

    failed = subprocess.CompletedProcess([], 1, "", "\n  fatal: boom\nmore\n")
    _recorded(monkeypatch, failed)
    with pytest.raises(plan_check.Stop) as stopped:
        plan_check._git(tmp_path, "log")
    assert str(stopped.value) == "git log failed: fatal: boom"
    assert plan_check._git(tmp_path, "log", ok=(0, 1)) is failed


def test_pin_git_a_missing_git_and_a_timeout_stop(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(plan_check.Stop) as stopped:
        plan_check._git(tmp_path, "log")
    assert str(stopped.value) == "git is missing"

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git"], 600)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(plan_check.Stop) as late:
        plan_check._git(tmp_path, "log")
    assert str(late.value) == "git log timed out"
