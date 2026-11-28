"""The runner of `mf-mutate`: its copy, its command, its verdicts and its forms.

Each test builds a small repository of its own and runs a real `pytest` in a copy.
Why: 0163-mutate design D3, D5, D6, D17.
"""

import ast
import contextlib
import json
import os
import runpy
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Protocol

import pytest
from fake_worker import _git

_SCRIPTS = Path(__file__).resolve().parent.parent / "skills/mf-mutate/scripts"
_SCRIPT = _SCRIPTS / "mutate.py"
MUTATE = runpy.run_path(str(_SCRIPT))
OPS = runpy.run_path(str(_SCRIPTS / "operators.py"))
TIMEOUT_FACTOR = MUTATE["TIMEOUT_FACTOR"]
collect = MUTATE["collect"]
copy_tree = MUTATE["copy_tree"]
main = MUTATE["main"]
mutant_timeout = MUTATE["mutant_timeout"]
pytest_args = MUTATE["pytest_args"]
run_tests = MUTATE["run_tests"]
runner_args = MUTATE["runner_args"]
try_mutant = MUTATE["try_mutant"]
verdict = MUTATE["verdict"]
PY = sys.executable
PYTEST = [PY, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider"]

CALC = """\
def add(a, b):
    return a + b


def label(n):
    return "big" if n >= 100 else "small"


def drain(n):
    while n > 0:
        n = n - 1
    return n
"""
ADD_LINE, LABEL_LINE, DRAIN_LINE = 2, 6, 11

CALC_TESTS = """\
from calc import add, drain, label


def test_add():
    assert add(2, 3) == 5


def test_label():
    assert label(5) == "small"
    assert label(500) == "big"


def test_drain():
    assert drain(3) == 0
"""
FAILING_TEST = """

def test_failing():
    assert add(1, 1) == 3
"""


def build_repo(path: Path, *, failing: bool = False) -> Path:
    """Return `path`, a repository of `calc.py` and its tests, `models/` untracked."""
    (path / "tests").mkdir(parents=True)
    (path / "models").mkdir()
    (path / "calc.py").write_text(CALC)
    (path / "tests" / "test_calc.py").write_text(
        CALC_TESTS + (FAILING_TEST if failing else "")
    )
    (path / "models" / "weights.bin").write_bytes(b"w")
    _git(path, "init", "-q")
    _git(path, "add", "--", ".", ":!models")
    _git(path, "commit", "-q", "-m", "calc")
    return path


@pytest.fixture(scope="module")
def small_repo(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_repo(tmp_path_factory.mktemp("small") / "repo")


def test_the_copy_holds_the_tracked_files_and_links_the_named_folders(
    tmp_path: Path,
) -> None:
    repo = build_repo(tmp_path / "repo")
    (repo / "calc.py").unlink()
    (repo / "ui" / "node_modules").mkdir(parents=True)
    (repo / "ui" / "node_modules" / "m.js").write_text("m")
    bare, linked = tmp_path / "bare", tmp_path / "linked"

    copy_tree(repo, bare)
    copy_tree(repo, linked, ("models", "absent"))

    for copy in (bare, linked):
        assert (copy / "tests" / "test_calc.py").read_text() == CALC_TESTS
        assert not (copy / "tests" / "test_calc.py").is_symlink()
        assert not (copy / "calc.py").exists()
        assert not (copy / "ui").exists()
        listed = _git(copy, "ls-files").split()
        assert "tests/test_calc.py" in listed
        assert not any(path.startswith("models") for path in listed)
    assert not (bare / "models").exists()
    assert (linked / "models").is_symlink()
    assert (linked / "models" / "weights.bin").read_bytes() == b"w"
    assert not (linked / "absent").exists()


def test_all_gives_the_settings_all_by_default_tests() -> None:
    by_default = pytest_args(PY, [], True)
    named = pytest_args(PY, [], True, ("suite", "more"))
    chosen = pytest_args(PY, ["tests/test_a.py", "tests/test_b.py::test_c"], False)

    assert by_default == [*PYTEST, "tests"]
    assert named == [*PYTEST, "suite", "more"]
    assert chosen == [*PYTEST, "tests/test_a.py", "tests/test_b.py::test_c"]
    assert not any(arg.startswith("--ignore") for arg in by_default + named)


def test_a_mutant_that_cannot_run_is_invalid_not_a_survivor() -> None:
    assert verdict(0) == "survived"
    assert verdict(1) == "killed"
    assert [verdict(code) for code in (2, 3, 4, 5)] == ["invalid"] * 4
    assert verdict(None) == "timeout"


def run(
    capsys: pytest.CaptureFixture[str], repo: Path, *argv: str
) -> tuple[int, list[str], str]:
    """Return the status, the lines printed and the refusal of `main` over `repo`."""
    status = main([*argv, "--repo", str(repo), "--python", PY])
    captured = capsys.readouterr()
    return status, captured.out.splitlines(), captured.err


def test_a_red_baseline_refuses_before_any_mutant(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    red = build_repo(tmp_path / "red", failing=True)
    on_add = f"calc.py:{ADD_LINE}"

    status, printed, refusal = run(capsys, red, on_add, "--tests", "tests/test_calc.py")
    assert (status, printed) == (2, [])
    assert "do not pass unmutated" in refusal
    assert "test_failing" in refusal

    status, printed, refusal = run(
        capsys, small_repo, "models/weights.bin:1", "--tests", "tests/test_calc.py"
    )
    assert (status, printed) == (2, [])
    assert "models/weights.bin is not tracked" in refusal

    status, printed, refusal = run(
        capsys, small_repo, "calc.py:1", "--tests", "tests/test_calc.py"
    )
    assert (status, printed) == (2, [])
    assert "calc.py:1 holds no mutant" in refusal


def test_a_surviving_mutant_is_reported_with_its_operator_and_exits_one(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{LABEL_LINE}",
        "--tests",
        "tests/test_calc.py",
        "--operators",
        "ret,cmp,const",
    )

    assert status == 1
    assert printed[:3] == [
        'killed calc.py:6 ret/none: return "big" if n >= 100 else "small"'
        " -> return None",
        'killed calc.py:6 cmp/>=: return "big" if n >= 100 else "small"'
        ' -> return "big" if n < 100 else "small"',
        'survived calc.py:6 const/plus1: return "big" if n >= 100 else "small"'
        ' -> return "big" if n >= (100 + 1) else "small"',
    ]
    assert printed[3:] == [
        "mutate: 2 killed, 1 survived, 0 invalid, 0 timeout",
        "survivor calc.py:6 const/plus1",
    ]
    assert (small_repo / "calc.py").read_text() == CALC
    assert (small_repo / "models" / "weights.bin").read_bytes() == b"w"


def test_a_run_with_no_survivor_exits_zero(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed, _ = run(
        capsys, small_repo, f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"
    )

    assert status == 0
    assert printed[-1] == "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout"
    assert not any(line.startswith("survivor") for line in printed)


@pytest.mark.slow
def test_a_mutant_that_hangs_is_timed_out(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{DRAIN_LINE}",
        "--tests",
        "tests/test_calc.py",
        "--timeout",
        "2",
        "--operators",
        "arith,const",
    )

    assert status == 0
    assert "timeout calc.py:11 arith/-: n = n - 1 -> n = n + 1" in printed
    assert printed[-2:] == [
        "mutate: 1 killed, 0 survived, 0 invalid, 1 timeout",
        "timeout calc.py:11 arith/-",
    ]
    assert not any(line.startswith("survivor") for line in printed)


def test_a_mutant_gets_a_multiple_of_the_baseline_time() -> None:
    assert mutant_timeout(0.1, 40.0) == 40.0 * TIMEOUT_FACTOR
    assert mutant_timeout(300, 1.0) == 300


def test_a_survivor_that_outlasts_the_timeout_is_a_survivor(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{LABEL_LINE}",
        "--tests",
        "tests/test_calc.py",
        "--timeout",
        "0.1",
        "--operators",
        "const",
    )

    assert status == 1
    assert any(line.startswith("survived calc.py:6 const/plus1: ") for line in printed)
    assert not any(line.startswith("timeout") for line in printed)


@pytest.mark.slow
def test_a_timeout_kills_a_process_the_tests_started(tmp_path: Path) -> None:
    (tmp_path / "test_spawn.py").write_text(
        "import subprocess, sys, time\n"
        "from pathlib import Path\n"
        "\n"
        "def test_hang():\n"
        "    child = subprocess.Popen(\n"
        "        [sys.executable, '-c', 'import time; time.sleep(60)']\n"
        "    )\n"
        "    Path(__file__).with_name('child.pid').write_text(str(child.pid))\n"
        "    time.sleep(60)\n"
    )
    command = [PY, "-m", "pytest", "-q", "-p", "no:cacheprovider", "test_spawn.py"]

    code, _ = run_tests(tmp_path, command, 3)

    child = int((tmp_path / "child.pid").read_text())
    try:
        for _ in range(50):
            try:
                os.kill(child, 0)
            except ProcessLookupError:
                break
            time.sleep(0.1)
        else:
            pytest.fail("the process the test started outlived the timeout")
    finally:
        with contextlib.suppress(ProcessLookupError):
            os.kill(child, signal.SIGKILL)
    assert code is None


def test_one_of_tests_and_all_is_required(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    on_add = f"calc.py:{ADD_LINE}"

    neither = run(capsys, small_repo, on_add)
    both = run(capsys, small_repo, on_add, "--tests", "tests/test_calc.py", "--all")
    nothing = run(capsys, small_repo)
    unread = run(capsys, small_repo, on_add, "--all", "--timeout", "soon")

    assert neither[:2] == both[:2] == nothing[:2] == unread[:2] == (2, [])
    assert "give one of --tests and --all" in neither[2]
    assert "give one of --tests and --all" in both[2]
    assert "give a target or --edits" in nothing[2]
    assert "argument --timeout: invalid float value: 'soon'" in unread[2]


NOTES_TESTS = """\
from pathlib import Path


def test_limit():
    text = (Path(__file__).parent.parent / "notes.txt").read_text()
    assert "limit = 10" in text
"""


def build_notes_repo(path: Path) -> Path:
    """Return `path`, a repository of `notes.txt` and a test that reads its limit."""
    (path / "tests").mkdir(parents=True)
    (path / "notes.txt").write_text("limit = 10\nremark: none\n")
    (path / "tests" / "test_notes.py").write_text(NOTES_TESTS)
    _git(path, "init", "-q")
    _git(path, "add", "--", ".")
    _git(path, "commit", "-q", "-m", "notes")
    return path


UNLINKED_TESTS = """\
from pathlib import Path


def test_modules_are_not_linked():
    root = Path(__file__).parent.parent
    assert not (root / "ui" / "node_modules").exists()
"""


def fake_npm(bin_dir: Path) -> None:
    """Write an `npm` to `bin_dir` that passes while `ui/limit.txt` says `limit = 10`.

    It exits 3 for a file named from the repository's root, and fails without
    `node_modules` beside it; it prints vitest's `Tests` summary line.
    """
    npm = bin_dir / "npm"
    npm.write_text(
        "#!/bin/sh\n"
        'case "$*" in *" ui/"*) exit 3;; esac\n'
        'if grep -q "((" limit.txt; then echo "Tests  no tests"; exit 1; fi\n'
        'test -d node_modules && grep -q "limit = 10" limit.txt && exit 0\n'
        'echo "Tests  1 failed | 1 passed (2)"\n'
        "exit 1\n"
    )
    npm.chmod(0o755)


def build_vitest_repo(path: Path) -> Path:
    """Return `build_notes_repo(path)` plus a tracked `ui/limit.txt` and its modules."""
    build_notes_repo(path)
    (path / "ui").mkdir()
    (path / "ui" / "limit.txt").write_text("limit = 10\nremark: none\n")
    (path / "tests" / "test_unlinked.py").write_text(UNLINKED_TESTS)
    _git(path, "add", "--", "ui/limit.txt", "tests/test_unlinked.py")
    _git(path, "commit", "-q", "-m", "ui")
    (path / "ui" / "node_modules").mkdir()
    (path / "ui" / "node_modules" / "m.js").write_text("m")
    return path


def entry(**given: object) -> dict[str, object]:
    """Return a valid edit of `calc.py`, each key of `given` set, None dropping it."""
    base: dict[str, object] = {
        "finding": "ED-X",
        "path": "calc.py",
        "find": "n >= 100",
        "replace": "n >= 101",
        "tests": ["tests/test_calc.py"],
    }
    return {key: value for key, value in {**base, **given}.items() if value is not None}


def edits_file(tmp_path: Path, *entries: object) -> str:
    """Write `entries` as a JSON array under `tmp_path` and return its path."""
    path = tmp_path / "edits.json"
    path.write_text(json.dumps(list(entries)))
    return str(path)


def test_an_edit_replays_in_any_file_and_a_survivor_exits_one(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_notes_repo(tmp_path / "repo")
    edits = edits_file(
        tmp_path,
        entry(
            finding="ED-1",
            path="notes.txt",
            find="limit = 10",
            replace="limit = 11",
            tests=["tests/test_notes.py"],
        ),
        entry(
            finding="ED-2",
            path="notes.txt",
            find="remark: none",
            replace="remark: some",
            tests=["tests/test_notes.py"],
        ),
    )

    status, printed, _ = run(capsys, repo, "--edits", edits)

    assert status == 1
    assert printed == [
        "killed notes.txt:1 ED-1: limit = 10 -> limit = 11",
        "survived notes.txt:2 ED-2: remark: none -> remark: some",
        "mutate: 1 killed, 1 survived, 0 invalid, 0 timeout",
        "survivor notes.txt:2 ED-2",
    ]
    assert (repo / "notes.txt").read_text() == "limit = 10\nremark: none\n"


@pytest.mark.parametrize(
    ("given", "before", "expected"),
    [
        ({"find": "return"}, (), "ED-X"),
        ({"find": "no such text"}, (), "ED-X"),
        ({"path": "models/weights.bin"}, (), "ED-X"),
        ({"replace": None}, (), "ED-X"),
        ({"extra": "x"}, (), "ED-X"),
        ({"tests": []}, (), "ED-X"),
        ({"tests": [1]}, (), "ED-X: tests holds a name that is not text"),
        ({"why": 1}, (), "ED-X: why is not text"),
        ({}, ("calc.py:2",), "--edits takes no target, --tests or --all"),
        ({"runner": "jest"}, (), "ED-X"),
    ],
    ids=[
        "find twice",
        "find nowhere",
        "untracked path",
        "missing key",
        "unknown key",
        "empty tests",
        "a test that is no text",
        "a value that is no text",
        "edits beside a target",
        "unknown runner",
    ],
)
def test_an_entry_out_of_shape_or_whose_find_is_not_once_is_refused(
    given: dict[str, object],
    before: tuple[str, ...],
    expected: str,
    small_repo: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    edits = edits_file(tmp_path, entry(**given))

    status, printed, refusal = run(capsys, small_repo, *before, "--edits", edits)

    assert (status, printed) == (2, [])
    assert expected in refusal


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("[1, 2", "cannot be read as JSON"),
        ('{"a": 1}', "is not a JSON array"),
        ("[1]", "entry 1 is not an object"),
    ],
    ids=["no json", "no array", "no object"],
)
def test_an_edits_file_out_of_shape_is_refused(
    text: str,
    expected: str,
    small_repo: Path,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    edits = tmp_path / "edits.json"
    edits.write_text(text)

    status, printed, refusal = run(capsys, small_repo, "--edits", str(edits))

    assert (status, printed) == (2, [])
    assert expected in refusal


def test_an_entry_on_a_file_that_is_no_text_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_notes_repo(tmp_path / "repo")
    (repo / "blob.bin").write_bytes(b"\xff\xfe")
    _git(repo, "add", "blob.bin")
    edits = edits_file(tmp_path, entry(path="blob.bin", find="x"))

    status, printed, refusal = run(capsys, repo, "--edits", edits)

    assert (status, printed) == (2, [])
    assert "blob.bin cannot be read as text" in refusal


def test_an_entry_without_a_finding_is_named_by_its_position(
    small_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edits = edits_file(tmp_path, entry(), entry(finding=None, find="no such text"))

    status, printed, refusal = run(capsys, small_repo, "--edits", edits)

    assert (status, printed) == (2, [])
    assert "entry 2" in refusal


def test_an_equivalent_entry_is_printed_and_not_run(
    small_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edits = edits_file(
        tmp_path, entry(finding="ED-E", equivalent="no input tells 100 from 101")
    )

    status, printed, _ = run(capsys, small_repo, "--edits", edits)

    assert status == 0
    assert printed[0] == "equivalent calc.py:6 ED-E: no input tells 100 from 101"
    assert printed[-1] == "mutate: 0 killed, 0 survived, 0 invalid, 0 timeout"
    assert not any(line.startswith("survivor") for line in printed)


def test_an_edit_that_breaks_python_is_invalid(
    small_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edits = edits_file(
        tmp_path, entry(finding="ED-I", find="return a + b", replace="return a +")
    )

    status, printed, _ = run(capsys, small_repo, "--edits", edits)

    assert status == 0
    assert printed == [
        "invalid calc.py:2 ED-I: return a + b -> return a +",
        "mutate: 0 killed, 0 survived, 1 invalid, 0 timeout",
    ]


def test_a_red_baseline_of_one_entrys_tests_refuses_the_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    red = build_repo(tmp_path / "red", failing=True)
    edits = edits_file(
        tmp_path,
        entry(tests=["tests/test_calc.py::test_add"]),
        entry(finding="ED-Y", tests=["tests/test_calc.py::test_failing"]),
    )

    status, printed, refusal = run(capsys, red, "--edits", edits)

    assert (status, printed) == (2, [])
    assert "do not pass unmutated" in refusal


def test_a_vitest_entry_replays_with_the_modules_linked_for_it_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_vitest_repo(tmp_path / "repo")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_npm(bin_dir)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    vitest = {"runner": "vitest", "tests": ["ui/src/limit.test.ts"]}
    edits = edits_file(
        tmp_path,
        entry(
            finding="ED-1",
            path="ui/limit.txt",
            find="limit = 10",
            replace="limit = 11",
            **vitest,
        ),
        entry(
            finding="ED-2",
            path="ui/limit.txt",
            find="remark: none",
            replace="remark: some",
            **vitest,
        ),
        entry(
            finding="ED-3",
            path="notes.txt",
            find="limit = 10",
            replace="limit = 11",
            tests=["tests/test_unlinked.py"],
        ),
        entry(
            finding="ED-4",
            path="ui/limit.txt",
            find="limit = 10",
            replace="limit = ((",
            **vitest,
        ),
    )

    status, printed, _ = run(capsys, repo, "--edits", edits)

    assert status == 1
    assert printed == [
        "killed ui/limit.txt:1 ED-1: limit = 10 -> limit = 11",
        "survived ui/limit.txt:2 ED-2: remark: none -> remark: some",
        "survived notes.txt:1 ED-3: limit = 10 -> limit = 11",
        "invalid ui/limit.txt:1 ED-4: limit = 10 -> limit = ((",
        "mutate: 1 killed, 2 survived, 1 invalid, 0 timeout",
        "survivor ui/limit.txt:2 ED-2",
        "survivor notes.txt:1 ED-3",
    ]
    assert (repo / "ui" / "limit.txt").read_text() == "limit = 10\nremark: none\n"
    assert (repo / "notes.txt").read_text() == "limit = 10\nremark: none\n"
    assert not (repo / "ui" / "node_modules").is_symlink()


@pytest.mark.parametrize("missing", ["modules", "npm"])
def test_a_vitest_entry_with_no_modules_or_no_npm_is_refused(
    missing: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = build_vitest_repo(tmp_path / "repo")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    if missing == "modules":
        shutil.rmtree(repo / "ui" / "node_modules")
        fake_npm(bin_dir)
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    else:
        git = shutil.which("git")
        assert git is not None
        (bin_dir / "git").symlink_to(git)
        monkeypatch.setenv("PATH", str(bin_dir))
    edits = edits_file(
        tmp_path,
        entry(
            finding="ED-1",
            path="ui/limit.txt",
            find="limit = 10",
            replace="limit = 11",
            runner="vitest",
            tests=["ui/src/limit.test.ts"],
        ),
    )

    status, printed, refusal = run(capsys, repo, "--edits", edits)

    assert (status, printed) == (2, [])
    assert ("ui/node_modules" if missing == "modules" else "npm on PATH") in refusal


def test_a_vitest_file_is_named_from_the_ui_root() -> None:
    assert runner_args("vitest", ["ui/src/a.test.ts"], PY) == ["src/a.test.ts"]
    assert runner_args("pytest", ["tests/test_a.py"], PY) == pytest_args(
        PY, ["tests/test_a.py"], False
    )


# The runner's own operators and their helpers, which `operators.py` replaced.
_RUNNER_OPERATORS = frozenset(
    {
        *("edit_cmp", "edit_bool", "edit_not", "edit_const", "edit_arith"),
        *("edit_raise", "edit_ret", "edit_call", "OPERATORS", "is_text"),
        *("edits", "body_nodes", "sites", "columns", "swap_between", "replace_node"),
        *("COMPARISON", "COMPARISON_SWAP", "NEGATION", "BOOLEAN", "BOOLEAN_SWAP"),
        *("ARITHMETIC", "ARITHMETIC_SWAP"),
    }
)


def test_the_runner_holds_no_operator_of_its_own() -> None:
    tree = ast.parse(_SCRIPT.read_text())
    defined = {
        node.name
        for node in tree.body
        if isinstance(node, ast.FunctionDef | ast.ClassDef)
    } | {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign | ast.AnnAssign)
        for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
        if isinstance(target, ast.Name)
    }

    assert "collect" in defined
    assert not defined & _RUNNER_OPERATORS


LINES = """\
def f(a, b):
    x = a < b
    y = (a +
         b)
    return x
"""


def build_lines_repo(path: Path, text: str = LINES, name: str = "lines.py") -> Path:
    """Return `path`, a committed repository of the one file `name` holding `text`."""
    path.mkdir(parents=True)
    (path / name).write_bytes(text.encode())
    _git(path, "init", "-q")
    _git(path, "add", "--", ".")
    _git(path, "commit", "-q", "-m", "lines")
    return path


class _Mutant(Protocol):
    """The fields of `mutate.Mutant` a test reads."""

    line: int
    operator: str
    new: str


def spans(mutants: list[_Mutant]) -> list[tuple[int, str, str]]:
    """Return the line, operator and new text of each mutant, in order."""
    return [(m.line, m.operator, m.new) for m in mutants]


def test_a_target_range_picks_the_mutants_its_spans_start_in(tmp_path: Path) -> None:
    repo = build_lines_repo(tmp_path / "repo")
    every = OPS["OPERATORS"]

    middle = collect(repo, ["lines.py:3"], every)
    both = collect(repo, ["lines.py:2-3"], every)
    second = collect(repo, ["lines.py:2"], every)

    assert {m.line for m in middle} == {3}
    assert any(m.end > LINES.index("b)") for m in middle)
    assert spans(both) == spans(second) + spans(middle)
    with pytest.raises(MUTATE["Refused"], match=r"lines\.py:4 holds no mutant"):
        collect(repo, ["lines.py:4"], every)
    with pytest.raises(MUTATE["Refused"], match="starts past its end"):
        collect(repo, ["lines.py:3-2"], every)


def test_a_path_alone_means_the_whole_file(tmp_path: Path) -> None:
    repo = build_lines_repo(tmp_path / "repo")
    every = OPS["OPERATORS"]

    whole = collect(repo, ["lines.py"], every)

    assert spans(whole) == spans(collect(repo, ["lines.py:1-5"], every))
    assert [(m.line, m.op, m.repl) for m in OPS["generate"](LINES, every)] == spans(
        whole
    )


def test_operators_names_a_set_or_all(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_lines_repo(tmp_path / "repo")
    parse = MUTATE["parse_operators"]

    assert parse(None) == OPS["DEFAULT_OPERATORS"]
    assert parse("all") == OPS["OPERATORS"]
    assert parse("cmp,arith") == ("cmp", "arith")
    assert {m.operator for m in collect(repo, ["lines.py"], parse("cmp"))} == {"cmp"}
    status, printed, refusal = run(
        capsys, repo, "lines.py", "--all", "--operators", "cmp,nope"
    )
    assert (status, printed) == (2, [])
    assert "--operators names no operator nope" in refusal


CRLF = "# é ü\r\ndef add(a, b):\r\n    return a + b\r\n"

CRLF_TESTS = """\
from pathlib import Path


def test_the_newlines_stand():
    data = (Path(__file__).parent.parent / "calc.py").read_bytes()
    assert data.count(b"\\r\\n") == 3
    assert b"\\n" not in data.replace(b"\\r\\n", b"")
"""


def test_a_span_is_applied_to_decoded_bytes_and_no_newline_changes(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_lines_repo(tmp_path / "repo", CRLF, "calc.py")
    (repo / "tests").mkdir()
    (repo / "tests" / "test_calc.py").write_text(CRLF_TESTS)
    _git(repo, "add", "tests")

    status, printed, _ = run(
        capsys, repo, "calc.py:3", "--tests", "tests", "--operators", "arith"
    )

    assert status == 1
    assert printed[0] == "survived calc.py:3 arith/+: return a + b -> return a - b"
    assert (repo / "calc.py").read_bytes() == CRLF.encode()


def test_a_mutant_that_does_not_parse_is_invalid(tmp_path: Path) -> None:
    repo = build_lines_repo(tmp_path / "repo")
    start = LINES.index("a < b")
    broken = MUTATE["Mutant"]("lines.py", 2, "cmp", "<", start, start + 5, "a <")

    found = try_mutant(repo, broken, ["no-such-command-runs"], 1)

    assert found == "invalid"
    assert (repo / "lines.py").read_text() == LINES


def test_a_target_that_does_not_parse_is_refused(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_lines_repo(tmp_path / "repo", "def f(:\n    pass\n")

    status, printed, refusal = run(capsys, repo, "lines.py", "--all")

    assert (status, printed) == (2, [])
    assert "lines.py does not parse as Python" in refusal


def test_a_missing_interpreter_is_refused_naming_python(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status = main(["calc.py", "--all", "--repo", str(small_repo)])
    refusal = capsys.readouterr().err

    assert status == 2
    assert refusal.startswith("mutate: refused: no interpreter at ")
    assert "--python" in refusal
    assert "the key python of mutate.toml" in refusal
    assert str(small_repo / ".venv/bin/python") in refusal


@pytest.mark.slow
def test_a_run_from_another_folder_takes_repo(
    small_repo: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    monkeypatch.chdir(elsewhere)
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py", "--python", PY]

    outside = main(on_add)
    refusal = capsys.readouterr().err
    given = main([*on_add, "--repo", str(small_repo / "tests")])
    printed = capsys.readouterr().out.splitlines()
    monkeypatch.chdir(small_repo / "tests")
    inside = main(on_add)

    assert outside == 2
    assert refusal == "mutate: refused: . is in no git repository\n"
    assert given == inside == 0
    assert printed[-1] == "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout"


def test_a_child_run_of_the_script_exits_as_a_run_does(small_repo: Path) -> None:
    done = subprocess.run(
        [PY, str(_SCRIPT), f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]
        + ["--repo", str(small_repo), "--python", PY],
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert done.returncode == 0
    assert done.stdout.splitlines()[-1] == (
        "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout"
    )


def test_no_script_names_the_origins_module_path() -> None:
    spellings = (".".join(("tools", "mutate")), "/".join(("tools", "mutate")))
    prefix = "isekai" + "/"
    for path in (_SCRIPT, _SCRIPTS / "operators.py", Path(__file__)):
        text = path.read_text()
        assert not any(spelling in text for spelling in spellings), path
        assert prefix not in text, path
