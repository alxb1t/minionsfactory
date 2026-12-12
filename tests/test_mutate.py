"""The runner of `mf-mutate`: its copy, its command, its verdicts and its forms.

Each test builds a small repository of its own and runs a real `pytest` in a copy.
Why: 0163-mutate design D3, D5, D6, D17.
"""

import ast
import contextlib
import errno
import json
import os
import runpy
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from types import SimpleNamespace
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


@pytest.fixture(autouse=True)
def state_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the state folder a test's runs write, under its own temporary folder."""
    state = tmp_path / "state"
    monkeypatch.setenv("XDG_STATE_HOME", str(state))
    return state


@pytest.fixture(autouse=True)
def settings_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the `mutate.toml` a test's runs read, no file, under its own folder."""
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path / "config"))
    return tmp_path / "config" / "minionsfactory" / "mutate.toml"


def settings(file: Path, text: str) -> None:
    """Write `text` as the settings `file`, its folder made."""
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text)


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
    assert (status, printed[1:]) == (2, [])
    assert printed[0].startswith("mutate: working tree, ")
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
    assert printed[1:4] == [
        'killed calc.py:6 ret/none: return "big" if n >= 100 else "small"'
        " -> return None",
        'killed calc.py:6 cmp/>=: return "big" if n >= 100 else "small"'
        ' -> return "big" if n < 100 else "small"',
        'survived calc.py:6 const/plus1: return "big" if n >= 100 else "small"'
        ' -> return "big" if n >= (100 + 1) else "small"',
    ]
    assert printed[4:] == [
        "mutate: 2 killed, 1 survived, 0 invalid, 0 timeout, 0 skipped",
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
    assert (
        printed[-1] == "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )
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
        "mutate: 1 killed, 0 survived, 0 invalid, 1 timeout, 0 skipped",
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
        "mutate: 1 killed, 1 survived, 0 invalid, 0 timeout, 0 skipped",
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
    assert (
        printed[-1] == "mutate: 0 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )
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
        "mutate: 0 killed, 0 survived, 1 invalid, 0 timeout, 0 skipped",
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
        "mutate: 1 killed, 2 survived, 1 invalid, 0 timeout, 0 skipped",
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
    runs_on = [m for m in middle if m.end > LINES.index("b)")]
    assert runs_on
    assert MUTATE["shown"](LINES, runs_on[0])[0] == "y = (a + ..."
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
        capsys,
        repo,
        "calc.py:3",
        "--tests",
        "tests",
        "--operators",
        "arith",
        "--no-canary",
    )

    assert status == 1
    assert printed[1] == "survived calc.py:3 arith/+: return a + b -> return a - b"
    assert (repo / "calc.py").read_bytes() == CRLF.encode()


def test_a_mutant_that_does_not_parse_is_invalid(tmp_path: Path) -> None:
    repo = build_lines_repo(tmp_path / "repo")
    start = LINES.index("a < b")
    broken = MUTATE["Mutant"]("lines.py", 2, "cmp", "<", start, start + 5, "a <")

    found = try_mutant(repo, broken, ["no-such-command-runs"], 1)
    results = MUTATE["Results"](None)
    batch = MUTATE["Run"]([broken], ["no-such-command-runs"], 1, {}, False, 1, results)
    MUTATE["run_group"](batch, [1], repo)

    assert found == ("invalid", "")
    assert (batch.started, batch.reached) == (0, {1})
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
    assert (
        printed[-1] == "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )


@pytest.mark.slow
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
        "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )


def test_no_script_names_the_origins_module_path() -> None:
    spellings = (".".join(("tools", "mutate")), "/".join(("tools", "mutate")))
    prefix = "isekai" + "/"
    for path in (_SCRIPT, _SCRIPTS / "operators.py", Path(__file__)):
        text = path.read_text()
        assert not any(spelling in text for spelling in spellings), path
        assert prefix not in text, path


def rows(out: Path) -> list[list[str]]:
    """Return the fields of each line of the run folder's `results.tsv`."""
    return [line.split("\t") for line in (out / "results.tsv").read_text().splitlines()]


def verdicts(printed: list[str]) -> list[str]:
    """Return the verdict and the place of each mutant's printed line, in order."""
    return [
        " ".join(line.split(" ", 2)[:2])
        for line in printed
        if line.split(" ", 1)[0] in MUTATE["VERDICTS"] and " -> " in line
    ]


def test_a_commit_runs_in_a_clone_and_a_ref_that_names_none_refuses(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    head = _git(repo, "rev-parse", "HEAD")
    (repo / "calc.py").write_text(CALC.replace("a + b", "b + a"))
    out = tmp_path / "out"
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]

    status, printed, _ = run(
        capsys,
        repo,
        *on_add,
        "--operators",
        "arith",
        "--commit",
        "HEAD",
        "--out",
        str(out),
    )
    refused, nothing, refusal = run(capsys, repo, *on_add, "--commit", "nope")

    assert status == 0
    assert printed[0].startswith(f"mutate: commit {head}, python ")
    assert printed[1] == "killed calc.py:2 arith/+: return a + b -> return a - b"
    assert json.loads((out / "run.json").read_text())["commit"] == head
    assert (refused, nothing) == (2, [])
    assert refusal.startswith("mutate: refused: --commit nope names no commit in ")


MARKS_TESTS = """\
import os
from pathlib import Path

from calc import add, drain, label


def test_calc():
    root = Path(__file__).resolve().parent.parent
    (Path(os.environ["MUTATE_MARKS"]) / str(os.getpid())).write_text(str(root))
    assert add(2, 3) == 5
    assert label(5) == "small"
    assert label(500) == "big"
    assert drain(3) == 0
"""


def test_workers_run_in_a_copy_each(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    (repo / "tests" / "test_calc.py").write_text(MARKS_TESTS)
    _git(repo, "commit", "-q", "-am", "marks")
    marks = tmp_path / "marks"
    marks.mkdir()
    monkeypatch.setenv("MUTATE_MARKS", str(marks))
    every = ["calc.py", "--tests", "tests/test_calc.py", "--operators", "ret"]

    status, printed, _ = run(capsys, repo, *every, "--workers", "2")
    refused, _, refusal = run(capsys, repo, *every, "--workers", "0")

    assert status == 0
    assert sorted(verdicts(printed)) == [
        "killed calc.py:12",
        "killed calc.py:2",
        "killed calc.py:6",
    ]
    assert (
        printed[-1] == "mutate: 3 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )
    assert len({mark.read_text() for mark in marks.iterdir()}) == 2
    assert refused == 2
    assert "argument --workers: 0 is under 1" in refusal


HANG_TESTS = """\
import os
import time
from pathlib import Path

from calc import add


def test_add():
    if add(2, 3) != 5:
        root = Path(__file__).resolve().parent.parent
        Path(os.environ["MUTATE_MARK"]).write_text(f"{root}\\n{os.getpid()}\\n")
        time.sleep(60)
    assert add(2, 3) == 5
"""


def gone(pid: int) -> bool:
    """Return whether the process `pid` has ended, waiting up to five seconds."""
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.1)
    return False


def test_a_signal_clears_the_copies(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    pid_file = tmp_path / "pid"
    sleeper = [
        PY,
        "-c",
        "import os, time; open('pid', 'w').write(str(os.getpid())); time.sleep(60)",
    ]

    def interrupted(self: subprocess.Popen[str], timeout: float | None = None) -> None:
        for _ in range(100):
            if pid_file.exists() and pid_file.read_text():
                break
            time.sleep(0.05)
        raise MUTATE["Refused"]("stopped by SIGTERM")

    with monkeypatch.context() as patch:
        patch.setattr(subprocess.Popen, "communicate", interrupted)
        with pytest.raises(MUTATE["Refused"]):
            run_tests(tmp_path, sleeper, 60)
    assert gone(int(pid_file.read_text()))
    assert MUTATE["LIVE"].groups == set()

    repo = build_repo(tmp_path / "repo")
    (repo / "tests" / "test_calc.py").write_text(HANG_TESTS)
    _git(repo, "commit", "-q", "-am", "hang")
    mark, out = tmp_path / "mark", tmp_path / "out"
    child = subprocess.Popen(
        [PY, str(_SCRIPT), f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]
        + ["--operators", "arith", "--repo", str(repo), "--python", PY]
        + ["--out", str(out)],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        env={**os.environ, "MUTATE_MARK": str(mark)},
    )
    for _ in range(600):
        if mark.exists() and mark.read_text().endswith("\n"):
            break
        time.sleep(0.05)
    copy, test_pid = mark.read_text().splitlines()

    child.send_signal(signal.SIGTERM)
    _, refusal = child.communicate(timeout=60)

    assert child.returncode == 2
    assert refusal == "mutate: refused: stopped by SIGTERM\n"
    assert gone(int(test_pid))
    assert not Path(copy).exists()
    assert rows(out) == []


def test_a_run_with_a_survivor_leaves_the_target_status_empty(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    shutil.rmtree(repo / "models")
    on_label = [f"calc.py:{LABEL_LINE}", "--tests", "tests/test_calc.py"]

    status, _, _ = run(capsys, repo, *on_label, "--operators", "const")

    assert status == 1
    assert _git(repo, "status", "--short", "--ignored") == ""


def test_the_out_folder_holds_run_json_mutants_and_results(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    on_label = [f"calc.py:{LABEL_LINE}", "--tests", "tests/test_calc.py"]

    status, _, _ = run(
        capsys, small_repo, *on_label, "--operators", "ret,cmp,const", "--out", str(out)
    )

    assert status == 1
    assert json.loads((out / "run.json").read_text()) == {
        "commit": "working tree",
        "python": PY,
        "tests": ["tests/test_calc.py"],
        "pytest": [],
        "timeout": 300,
        "operators": ["ret", "cmp", "const"],
    }
    listed = [
        json.loads(line) for line in (out / "mutants.jsonl").read_text().splitlines()
    ]
    assert [(m["id"], m["line"], m["operator"], m["variant"]) for m in listed] == [
        (1, 6, "ret", "none"),
        (2, 6, "cmp", ">="),
        (3, 6, "const", "plus1"),
    ]
    assert [row[:2] for row in rows(out)] == [
        ["1", "killed"],
        ["2", "killed"],
        ["3", "survived"],
    ]
    assert rows(out)[0][3] == "tests/test_calc.py::test_label"
    assert rows(out)[2][3] == ""


def test_the_first_line_printed_says_what_run_json_says(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"

    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{ADD_LINE}",
        "--tests",
        "tests/test_calc.py",
        "--operators",
        "arith",
        "--timeout",
        "30",
        "--out",
        str(out),
    )

    held = json.loads((out / "run.json").read_text())
    assert status == 0
    assert (held["commit"], held["timeout"], held["operators"]) == (
        "working tree",
        30,
        ["arith"],
    )
    assert printed[0] == (
        f"mutate: working tree, python {PY}, tests tests/test_calc.py, "
        f"limit 30 s, operators arith, out {out}"
    )


@pytest.mark.slow
def test_a_resume_runs_only_the_ids_with_no_line(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py", "--out", str(out)]
    run(capsys, small_repo, *on_add)
    kept = (out / "results.tsv").read_text().splitlines()[:2]
    (out / "results.tsv").write_text("".join(f"{line}\n" for line in kept))

    status, printed, _ = run(capsys, small_repo, *on_add)

    assert status == 0
    assert verdicts(printed) == ["killed calc.py:2", "killed calc.py:2"]
    assert [row[0] for row in rows(out)] == ["1", "2", "3", "4"]
    assert (
        printed[-1] == "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"
    )


@pytest.mark.slow
def test_a_resumed_tally_counts_the_lines_of_earlier_runs(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    both = [
        f"calc.py:{LABEL_LINE}",
        f"calc.py:{ADD_LINE}",
        "--tests",
        "tests/test_calc.py",
    ]
    both += ["--operators", "const,arith", "--out", str(out)]
    run(capsys, small_repo, *both)
    survivor = (out / "results.tsv").read_text().splitlines()[0]
    (out / "results.tsv").write_text(f"{survivor}\n")

    status, printed, _ = run(capsys, small_repo, *both)

    assert survivor.split("\t")[:2] == ["1", "survived"]
    assert status == 1
    assert verdicts(printed) == ["killed calc.py:2"]
    assert printed[-2:] == [
        "mutate: 1 killed, 1 survived, 0 invalid, 0 timeout, 0 skipped",
        "survivor calc.py:6 const/plus1",
    ]


@pytest.mark.slow
def test_a_changed_list_or_value_refuses_and_names_the_folder(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    arith = ["--operators", "arith", "--out", str(out)]
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py", *arith]
    run(capsys, small_repo, *on_add)

    tests = run(
        capsys,
        small_repo,
        "calc.py:2",
        "--tests",
        "tests/test_calc.py::test_add",
        *arith,
    )
    listed = run(
        capsys, small_repo, "calc.py:11", "--tests", "tests/test_calc.py", *arith
    )
    allowed = run(capsys, small_repo, *on_add, "--full", "--workers", "2", "--cap", "5")

    assert tests[:2] == listed[:2] == (2, [])
    assert tests[2] == f"mutate: refused: {out} holds another run: tests differ\n"
    assert (
        listed[2] == f"mutate: refused: {out} holds another run: mutants.jsonl differ\n"
    )
    assert allowed[0] == 0
    assert [row[0] for row in rows(out)] == ["1"]


@pytest.mark.slow
def test_a_torn_last_line_is_passed_by(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]
    on_add += ["--operators", "ret,arith", "--out", str(out)]
    run(capsys, small_repo, *on_add)
    first = (out / "results.tsv").read_text().splitlines()[0]
    (out / "results.tsv").write_text(f"{first}\n2\tkil")

    status, printed, _ = run(capsys, small_repo, *on_add)
    results = (out / "results.tsv").read_text()
    (out / "results.tsv").write_text("x\tkilled\t0.1\t\n")
    garbled = run(capsys, small_repo, *on_add)
    (out / "results.tsv").write_text("9\tkilled\t0.1\t\n")
    stranger = run(capsys, small_repo, *on_add)

    assert status == 0
    assert verdicts(printed) == ["killed calc.py:2"]
    assert [line.split("\t")[0] for line in results.splitlines()] == ["1", "2"]
    assert results.count("\n") == 2
    assert garbled[0] == stranger[0] == 2
    assert "results.tsv line 1 is not a result" in garbled[2]
    assert "results.tsv line 1 names no mutant" in stranger[2]


def test_a_default_out_folder_is_under_the_state_folder(
    small_repo: Path, state_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    on_add = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]

    status, printed, _ = run(capsys, small_repo, *on_add, "--operators", "arith")

    folders = list(
        (state_home / "minionsfactory" / "mutate" / small_repo.name).iterdir()
    )
    assert status == 0
    assert len(folders) == 1
    assert (folders[0] / "run.json").is_file()
    assert printed[0].endswith(f", out {folders[0]}")


def test_a_line_stops_at_its_first_survivor(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    on_label = [f"calc.py:{LABEL_LINE}", "--tests", "tests/test_calc.py"]

    status, printed, _ = run(
        capsys, small_repo, *on_label, "--operators", "cmp,const,number"
    )

    assert status == 1
    assert verdicts(printed) == [
        "killed calc.py:6",
        "survived calc.py:6",
        "skipped calc.py:6",
        "skipped calc.py:6",
    ]
    assert printed[-3:] == [
        "mutate: 1 killed, 1 survived, 0 invalid, 0 timeout, 2 skipped",
        "survivor calc.py:6 const/plus1",
        "mutate: a line shows one survivor; --full shows all",
    ]


@pytest.mark.slow
def test_full_runs_the_skipped(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    out = tmp_path / "out"
    on_label = [f"calc.py:{LABEL_LINE}", "--tests", "tests/test_calc.py"]
    on_label += ["--operators", "cmp,const,number", "--out", str(out)]
    run(capsys, small_repo, *on_label)

    status, printed, _ = run(capsys, small_repo, *on_label, "--full")

    assert status == 1
    assert verdicts(printed) == ["survived calc.py:6", "survived calc.py:6"]
    assert [row[:2] for row in rows(out)][-2:] == [["3", "survived"], ["4", "survived"]]
    assert printed[-4:] == [
        "mutate: 1 killed, 3 survived, 0 invalid, 0 timeout, 0 skipped",
        "survivor calc.py:6 const/plus1",
        "survivor calc.py:6 number/int+1",
        "survivor calc.py:6 number/int-1",
    ]


@pytest.mark.slow
def test_the_cap_stops_a_run_and_exits_three(
    small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    tests = ["--tests", "tests/test_calc.py"]

    clean = run(capsys, small_repo, f"calc.py:{ADD_LINE}", *tests, "--cap", "2")
    found = run(
        capsys,
        small_repo,
        f"calc.py:{LABEL_LINE}",
        f"calc.py:{ADD_LINE}",
        *tests,
        "--operators",
        "const,arith",
        "--cap",
        "1",
    )

    assert clean[0] == 3
    assert clean[1][-2:] == [
        "mutate: the cap of 2 is reached: 2 left out, first calc.py:2 not reached",
        "mutate: 2 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped",
    ]
    assert found[0] == 1
    assert (
        "mutate: the cap of 1 is reached: 1 left out, first calc.py:2 not reached"
        in found[1]
    )


def tick_clock(monkeypatch: pytest.MonkeyPatch, step: float) -> None:
    """Make the script's clock move `step` seconds on each reading, with no sleep."""
    now = [0.0]

    def monotonic() -> float:
        now[0] += step
        return now[0]

    monkeypatch.setitem(main.__globals__, "time", SimpleNamespace(monotonic=monotonic))


@pytest.mark.slow
def test_the_budget_stops_a_run_and_exits_three(
    small_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tick_clock(monkeypatch, 100)

    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{ADD_LINE}",
        *("--tests", "tests/test_calc.py"),
        *("--budget", "150"),
    )

    assert status == 3
    assert printed[-2:] == [
        "mutate: the budget of 150 s is reached: 4 left out, "
        "first calc.py:2 not reached",
        "mutate: 0 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped",
    ]


@pytest.mark.slow
def test_a_budget_with_a_survivor_still_exits_three(
    small_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    tick_clock(monkeypatch, 1)

    status, printed, _ = run(
        capsys,
        small_repo,
        f"calc.py:{LABEL_LINE}",
        f"calc.py:{ADD_LINE}",
        *("--tests", "tests/test_calc.py"),
        *("--operators", "const,arith"),
        *("--budget", "5"),
    )

    assert status == 3
    assert printed[-3:] == [
        "mutate: the budget of 5 s is reached: 1 left out, first calc.py:2 not reached",
        "mutate: 0 killed, 1 survived, 0 invalid, 0 timeout, 0 skipped",
        "survivor calc.py:6 const/plus1",
    ]


def test_the_replay_and_the_turns_refuse_the_budget(
    small_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edits = edits_file(tmp_path, entry())

    replay = run(capsys, small_repo, "--edits", edits, "--budget", "5")
    turns = run(
        capsys,
        small_repo,
        *("--turns", str(tmp_path / "p.patch"), "--tests", "tests/test_calc.py"),
        *("--budget", "5"),
    )

    assert replay[:2] == turns[:2] == (2, [])
    assert replay[2] == "mutate: refused: --edits takes no --budget\n"
    assert turns[2] == "mutate: refused: --turns takes no --budget\n"


@pytest.mark.parametrize("given", ["0", "-1", "nan", "inf", "-inf"])
def test_a_budget_of_zero_or_less_is_refused(
    given: str, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    status, printed, refusal = run(capsys, small_repo, *ON_ADD, f"--budget={given}")
    unread = run(capsys, small_repo, *ON_ADD, "--budget", "soon")

    assert (status, printed) == (2, [])
    assert f"argument --budget: {given} is not a finite number over 0" in refusal
    assert unread[:2] == (2, [])
    assert "argument --budget: invalid seconds_over_zero value: 'soon'" in unread[2]


def test_the_settings_file_refuses_a_budget_key(
    small_repo: Path, settings_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings(settings_file, row("budget = 5").replace("REPO", str(small_repo)))

    refused_by(capsys, small_repo, settings_file, "repo 1: key budget is not known")


TEXT_TESTS = """\
from pathlib import Path


def test_add_is_written():
    text = (Path(__file__).parent.parent / "calc.py").read_text()
    assert "a + b" in text
"""


def build_text_repo(path: Path) -> Path:
    """Return `build_repo(path)` whose tests read `calc.py` as text, never import it."""
    build_repo(path)
    (path / "tests" / "test_calc.py").write_text(TEXT_TESTS)
    _git(path, "commit", "-q", "-am", "text")
    return path


def test_the_canary_refuses_tests_that_do_not_load_the_target(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_text_repo(tmp_path / "repo")
    out = tmp_path / "out"

    status, printed, refusal = run(
        capsys,
        repo,
        "calc.py:2",
        "--tests",
        "tests",
        "--operators",
        "arith",
        "--out",
        str(out),
    )

    assert status == 2
    assert len(printed) == 1
    assert refusal.startswith("mutate: refused: the tests pass with calc.py raising ")
    assert "--no-canary" in refusal
    assert not (out / "run.json").exists()
    assert (repo / "calc.py").read_text() == CALC


def test_no_canary_leaves_the_check_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_text_repo(tmp_path / "repo")

    status, printed, _ = run(
        capsys,
        repo,
        "calc.py:2",
        "--tests",
        "tests",
        "--operators",
        "arith",
        "--no-canary",
    )

    assert status == 0
    assert verdicts(printed) == ["killed calc.py:2"]


def test_a_full_disk_ends_as_a_refusal(
    tmp_path: Path,
    small_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    synced: list[int] = []
    real = os.fsync

    def full(descriptor: int) -> None:
        synced.append(descriptor)
        if len(synced) > 3:
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
        real(descriptor)

    monkeypatch.setattr(os, "fsync", full)
    out = tmp_path / "out"

    status, printed, refusal = run(
        capsys,
        small_repo,
        "calc.py:2",
        "--tests",
        "tests/test_calc.py",
        "--out",
        str(out),
    )

    assert status == 2
    assert verdicts(printed) == []
    assert refusal == f"mutate: refused: [Errno 28] {os.strerror(errno.ENOSPC)}\n"
    assert MUTATE["LIVE"].groups == set()


def test_a_git_call_past_its_timeout_ends_as_a_refusal(
    small_repo: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    def slow(command: list[str], *, timeout: float, **_: object) -> None:
        raise subprocess.TimeoutExpired(command, timeout)

    monkeypatch.setattr(subprocess, "run", slow)

    status, printed, refusal = run(capsys, small_repo, "calc.py:2", "--all")

    assert (status, printed) == (2, [])
    assert refusal == "mutate: refused: git rev-parse timed out\n"


def test_the_replay_refuses_the_flags_of_the_lines_form(
    small_repo: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    edits = edits_file(tmp_path, entry())

    capped = run(capsys, small_repo, "--edits", edits, "--cap", "2")
    spread = run(capsys, small_repo, "--edits", edits, "--workers", "2", "--full")

    assert capped[:2] == spread[:2] == (2, [])
    assert capped[2] == "mutate: refused: --edits takes no --cap\n"
    assert spread[2] == "mutate: refused: --edits takes no --workers, --full\n"


def test_the_replay_writes_no_results_without_out(
    small_repo: Path,
    tmp_path: Path,
    state_home: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    edits = edits_file(tmp_path, entry(replace="n < 100"))
    out = tmp_path / "out"

    bare = run(capsys, small_repo, "--edits", edits)
    kept = run(capsys, small_repo, "--edits", edits, "--out", str(out))

    assert bare[:2] == kept[:2]
    assert not state_home.exists()
    assert [row[:2] for row in rows(out)] == [["ED-X", "killed"]]
    assert rows(out)[0][3] == "tests/test_calc.py::test_label"


ON_ADD = [f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py"]
read_settings = MUTATE["read_settings"]
apply_settings = MUTATE["apply_settings"]
parse_args = MUTATE["parse_args"]
turns_of = MUTATE["turns_of"]


def refused_by(
    capsys: pytest.CaptureFixture[str], repo: Path, file: Path, *words: str
) -> None:
    """Check a run over `repo` is refused with a line that names `file` and `words`."""
    status, printed, refusal = run(capsys, repo, *ON_ADD)

    assert (status, printed) == (2, [])
    assert refusal.startswith(f"mutate: refused: {file}")
    for word in words:
        assert word in refusal


def test_a_settings_link_refuses(
    tmp_path: Path,
    small_repo: Path,
    settings_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    real = tmp_path / "real.toml"
    real.write_text("")
    settings_file.parent.mkdir(parents=True)
    settings_file.symlink_to(real)

    refused_by(capsys, small_repo, settings_file, "cannot be read")


def test_a_settings_folder_refuses(
    small_repo: Path, settings_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings_file.mkdir(parents=True)

    refused_by(capsys, small_repo, settings_file, "cannot be read: it is not a file")


def test_a_settings_file_over_the_bound_refuses(
    small_repo: Path, settings_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    bound = MUTATE["BOUND"]
    settings(settings_file, "#" * bound)
    at_the_bound = read_settings(small_repo)
    settings(settings_file, "#" * (bound + 1))

    refused_by(capsys, small_repo, settings_file, f"is over {bound} bytes")
    assert at_the_bound == {}


def test_settings_bytes_that_are_not_utf8_refuse(
    small_repo: Path, settings_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings_file.parent.mkdir(parents=True)
    settings_file.write_bytes(b"\xff\xfe")

    refused_by(capsys, small_repo, settings_file, "is not UTF-8")


def test_settings_that_are_not_toml_refuse(
    small_repo: Path, settings_file: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    settings(settings_file, "workers = \n")

    refused_by(capsys, small_repo, settings_file, "is not TOML")


def row(*lines: str) -> str:
    """Return a `[[repo]]` row of the placeholder path `REPO` and `lines`."""
    return "".join(["[[repo]]\n", 'path = "REPO"\n', *(f"{line}\n" for line in lines)])


@pytest.mark.parametrize(
    ("text", "said"),
    [
        ("colour = 1\n", "key colour is not known"),
        (row("shade = 1"), "repo 1: key shade is not known"),
    ],
)
def test_an_unknown_settings_key_refuses(
    text: str,
    said: str,
    small_repo: Path,
    settings_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    settings(settings_file, text.replace("REPO", str(small_repo)))

    refused_by(capsys, small_repo, settings_file, said)


@pytest.mark.parametrize(
    ("text", "said"),
    [
        (row('workers = "two"'), "repo 1: key workers is not a whole number of 1"),
        (row("workers = true"), "key workers is not a whole number"),
        (row("cap = 0"), "key cap is not a whole number"),
        (row("timeout = false"), "key timeout is not a number over 0"),
        (row("timeout = 0"), "key timeout is not a number over 0"),
        (row("python = 3"), "key python is not text"),
        (row("linked = [1]"), "key linked is not a list of text"),
        (row("pytest = 'x'"), "key pytest is not a list of text"),
        ("repo = 3\n", "key repo is not a list of tables"),
        ("repo = [1]\n", "repo 1 is not a table"),
        ("[[repo]]\nworkers = 2\n", "repo 1: key path is missing"),
    ],
)
def test_a_settings_value_of_the_wrong_kind_refuses(
    text: str,
    said: str,
    small_repo: Path,
    settings_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    settings(settings_file, text.replace("REPO", str(small_repo)))

    refused_by(capsys, small_repo, settings_file, said)


def test_a_missing_settings_file_is_the_defaults(small_repo: Path) -> None:
    args = parse_args(["calc.py", "--tests", "t"])
    held = read_settings(small_repo)

    apply_settings(args, held)

    assert held == {}
    assert (args.python, args.timeout, args.workers, args.cap) == (None, 300, 1, 2000)
    assert (args.linked, args.all_tests) == ((), ("tests",))
    assert (args.pytest, args.vitest) == ([], "ui")


def test_a_row_for_another_path_is_passed_by(
    tmp_path: Path, small_repo: Path, settings_file: Path
) -> None:
    link = tmp_path / "link"
    link.symlink_to(small_repo)
    other = tmp_path / "other"
    settings(
        settings_file,
        f'[[repo]]\npath = "{other}"\nworkers = 4\n\n'
        f'[[repo]]\npath = "{link}"\ncap = 7\n',
    )

    assert read_settings(small_repo) == {"path": str(link), "cap": 7}
    assert read_settings(other) == {"path": str(other), "workers": 4}


def test_a_flag_wins_over_the_row_over_the_default(
    small_repo: Path, settings_file: Path
) -> None:
    settings(
        settings_file,
        row(
            'python = "/row/python"',
            "timeout = 50",
            "workers = 3",
            "cap = 9",
            'linked = ["models"]',
            'all = ["suite"]',
            'pytest = ["-k", "a"]',
            'vitest = "web"',
        ).replace("REPO", str(small_repo)),
    )
    held = read_settings(small_repo)
    given = ["calc.py", "--tests", "t", "--timeout", "5", "--cap", "2"]
    flagged = parse_args([*given, "--python", "/flag/python"])
    unflagged = parse_args(["calc.py", "--tests", "t"])
    replay = parse_args(["--edits", "e.json"])
    turns = parse_args(["--turns", "p.patch", "--tests", "t"])

    for args in (flagged, unflagged, replay, turns):
        apply_settings(args, held)

    assert (flagged.python, flagged.timeout) == ("/flag/python", 5)
    assert (flagged.workers, flagged.cap) == (3, 2)
    assert (unflagged.python, unflagged.timeout) == ("/row/python", 50)
    assert (unflagged.workers, unflagged.cap) == (3, 9)
    assert (unflagged.linked, unflagged.all_tests) == (["models"], ["suite"])
    assert (unflagged.pytest, unflagged.vitest) == (["-k", "a"], "web")
    assert (replay.workers, replay.cap, turns.workers, turns.cap) == (None,) * 4


def test_a_row_sets_the_python_the_pytest_arguments_and_the_tests_of_all(
    tmp_path: Path, small_repo: Path, settings_file: Path
) -> None:
    settings(
        settings_file,
        row(
            f'python = "{PY}"',
            'all = ["tests/test_calc.py"]',
            'pytest = ["-k", "test_add"]',
        ).replace("REPO", str(small_repo)),
    )
    out = tmp_path / "out"
    on_label = [f"calc.py:{LABEL_LINE}", "--all", "--operators", "cmp"]

    status = main([*on_label, "--repo", str(small_repo), "--out", str(out)])

    held = json.loads((out / "run.json").read_text())
    assert status == 1
    assert (held["python"], held["tests"]) == (PY, ["tests/test_calc.py"])
    assert held["pytest"] == ["-k", "test_add"]
    assert [row[1] for row in rows(out)] == ["survived"]


def test_a_row_links_its_folders_into_the_copy(
    tmp_path: Path,
    settings_file: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = build_repo(tmp_path / "repo")
    (repo / "tests" / "test_linked.py").write_text(LINKED_TESTS)
    _git(repo, "add", "--", "tests/test_linked.py")
    _git(repo, "commit", "-q", "-m", "linked")
    on_add = [*ON_ADD[:1], "--tests", "tests/test_linked.py", "--no-canary"]

    bare = run(capsys, repo, *on_add)
    settings(settings_file, row('linked = ["models"]').replace("REPO", str(repo)))
    linked = run(capsys, repo, *on_add)

    assert bare[0] == 2
    assert "do not pass unmutated" in bare[2]
    assert linked[0] == 1


LINKED_TESTS = """\
from pathlib import Path


def test_models_are_linked():
    root = Path(__file__).resolve().parent.parent
    assert (root / "models" / "weights.bin").read_bytes() == b"w"
"""


def test_the_vitest_folder_comes_from_the_settings(
    tmp_path: Path,
    settings_file: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    repo = build_vitest_repo(tmp_path / "repo")
    _git(repo, "mv", "ui", "web")
    _git(repo, "commit", "-q", "-m", "web")
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    fake_npm(bin_dir)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    edits = edits_file(
        tmp_path,
        entry(
            path="web/limit.txt",
            find="limit = 10",
            replace="limit = 11",
            runner="vitest",
            tests=["web/src/limit.test.ts"],
        ),
    )

    unset = run(capsys, repo, "--edits", edits)
    settings(settings_file, row('vitest = "web"').replace("REPO", str(repo)))
    named = run(capsys, repo, "--edits", edits)

    assert unset[0] == 2
    assert "a vitest entry needs ui/node_modules" in unset[2]
    assert named[0] == 0
    assert named[1][0] == "killed web/limit.txt:1 ED-X: limit = 10 -> limit = 11"


def patch_of(repo: Path, name: str, *swaps: tuple[str, str]) -> str:
    """Return the `git diff` of `name` with each swap made, the file as it was."""
    path = repo / name
    original = path.read_text()
    text = original
    for old, new in swaps:
        text = text.replace(old, new)
    path.write_text(text)
    diff = subprocess.run(
        ["git", "diff"], cwd=repo, capture_output=True, text=True, check=True
    ).stdout
    path.write_text(original)
    return diff


def turns(
    capsys: pytest.CaptureFixture[str], repo: Path, patch: Path, *argv: str
) -> tuple[int, list[str], str]:
    """Return `run` of `--turns` for `patch` over the tests of `calc.py`, and `argv`."""
    return run(
        capsys, repo, "--turns", str(patch), "--tests", "tests/test_calc.py", *argv
    )


def test_turns_lists_the_one_test_a_patch_turns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(repo, "calc.py", ("a + b", "a - b")))

    status, printed, _ = turns(capsys, repo, patch)

    assert status == 0
    assert printed == [
        "tests/test_calc.py::test_add tests/test_calc.py:5 assert -1 == 5"
    ]
    assert (repo / "calc.py").read_text() == CALC
    assert _git(repo, "status", "--short") == "?? models/"


def test_turns_lists_each_failure_by_id_and_marks_places_it_cannot_pair() -> None:
    sure = "FAILED t.py::b - x\nFAILED t.py::a - y\n/c/t.py:3: E: x\n/c/t.py:9: E: y\n"
    odd = "FAILED t.py::b - x\n/c/t.py:3: E: x\n/c/t.py:9: E: teardown\n"

    assert turns_of(sure, Path("/c")) == [
        ("t.py::a", "t.py", "9", "E: y"),
        ("t.py::b", "t.py", "3", "E: x"),
    ]
    assert turns_of(odd, Path("/c")) == [("t.py::b", "?", "?", "")]
    erred = "ERROR t.py::c - boom\n/c/t.py:4: RuntimeError: boom\n"
    assert turns_of(erred, Path("/c")) == [
        ("t.py::c", "t.py", "4", "RuntimeError: boom")
    ]


def test_turns_lists_every_test_a_patch_turns(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    patch = tmp_path / "turn.patch"
    swaps = [("a + b", "a - b"), ("n >= 100", "n >= 1000")]
    patch.write_text(patch_of(repo, "calc.py", *swaps))

    status, printed, _ = turns(capsys, repo, patch)

    assert status == 0
    assert [line.split(" ")[0] for line in printed] == [
        "tests/test_calc.py::test_add",
        "tests/test_calc.py::test_label",
    ]


def test_turns_refuses_a_red_baseline(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    red = build_repo(tmp_path / "red", failing=True)
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(red, "calc.py", ("a + b", "a - b")))

    status, printed, refusal = turns(capsys, red, patch)

    assert (status, printed) == (2, [])
    assert "do not pass unmutated" in refusal


def test_turns_refuses_a_patch_that_does_not_apply(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    (repo / "notes.txt").write_text("one\n")
    _git(repo, "add", "--", "notes.txt")
    _git(repo, "commit", "-q", "-m", "notes")
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(repo, "notes.txt", ("one", "two")))
    (repo / "notes.txt").write_text("three\n")
    _git(repo, "commit", "-q", "-am", "moved")

    status, printed, refusal = turns(capsys, repo, patch)

    assert (status, printed) == (2, [])
    assert refusal.startswith(f"mutate: refused: {patch.resolve()} does not apply: ")


def test_turns_refuses_tests_that_end_with_no_result(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(repo, "calc.py", ("return a + b", "return a +")))

    status, printed, refusal = turns(capsys, repo, patch)

    assert (status, printed) == (2, [])
    assert "ended with no result (exit 2) after the patch" in refusal


def test_turns_refuses_what_it_does_not_take(
    tmp_path: Path, small_repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    patch = tmp_path / "turn.patch"
    patch.write_text("")
    edits = edits_file(tmp_path, entry())
    base = ["--turns", str(patch)]

    target = run(capsys, small_repo, *base, "calc.py", "--tests", "t")
    every = run(capsys, small_repo, *base, "--all")
    edited = run(capsys, small_repo, *base, "--tests", "t", "--edits", edits)
    bare = run(capsys, small_repo, *base)
    spread = run(capsys, small_repo, *base, "--tests", "t", "--cap", "2", "--full")

    assert [one[:2] for one in (target, every, edited, bare, spread)] == [(2, [])] * 5
    assert target[2] == every[2] == edited[2]
    assert target[2] == "mutate: refused: --turns takes no target, --all or --edits\n"
    assert bare[2] == "mutate: refused: --turns needs --tests\n"
    assert spread[2] == "mutate: refused: --turns takes no --cap, --full\n"


def test_turns_writes_turns_tsv_under_out(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(repo, "calc.py", ("a + b", "a - b")))
    out = tmp_path / "out"

    status, _, _ = turns(capsys, repo, patch, "--out", str(out))

    assert status == 0
    assert (out / "turns.tsv").read_text().splitlines() == [
        "tests/test_calc.py::test_add\ttests/test_calc.py\t5\tassert -1 == 5"
    ]


def test_turns_writes_no_file_without_out(
    tmp_path: Path, state_home: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = build_repo(tmp_path / "repo")
    patch = tmp_path / "turn.patch"
    patch.write_text(patch_of(repo, "calc.py", ("a + b", "a - b")))

    status, printed, _ = turns(capsys, repo, patch)

    assert (status, len(printed)) == (0, 1)
    assert not state_home.exists()
    assert not list(tmp_path.glob("**/turns.tsv"))


def test_a_run_file_that_does_not_parse_is_refused_not_a_crash(
    tmp_path: Path,
) -> None:
    (tmp_path / "run.json").write_text('{"commit": ')
    (tmp_path / "mutants.jsonl").write_text("")

    with pytest.raises(MUTATE["Refused"], match="does not parse"):
        MUTATE["read_run"](tmp_path, {}, [])


def test_a_fault_no_one_foresaw_exits_two_never_one(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def broken(argv: list[str]) -> int:
        raise IndexError("list index out of range")

    monkeypatch.setitem(main.__globals__, "dispatch", broken)

    status = main([])

    assert status == 2
    assert capsys.readouterr().err == (
        "mutate: refused: IndexError: list index out of range\n"
    )


def test_a_stopped_run_starts_no_more_tests(tmp_path: Path) -> None:
    live = MUTATE["Live"]()
    live.stop()

    with pytest.raises(MUTATE["Stopped"]):
        live.start([PY, "-c", "pass"], tmp_path)

    assert live.groups == set()


def test_a_timeout_does_not_wait_on_a_process_that_left_the_group(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setitem(run_tests.__globals__, "DRAIN_LIMIT", 0.2)
    detached = (
        "import subprocess, sys, time\n"
        "subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(5)'],"
        " start_new_session=True)\n"
        "time.sleep(60)\n"
    )

    started = time.monotonic()
    code, output = run_tests(tmp_path, [PY, "-c", detached], 0.5)

    assert (code, output) == (None, "")
    assert time.monotonic() - started < 4


SIGINT_TEST = """\
import signal


def test_sigint_is_not_ignored():
    assert signal.getsignal(signal.SIGINT) is not signal.SIG_IGN
"""

PATH_TEST = """\
import os


def test_path_is_the_expected_one():
    assert os.environ["PATH"] == os.environ["MUTATE_EXPECTED_PATH"]
"""

ALL_KILLED = "mutate: 4 killed, 0 survived, 0 invalid, 0 timeout, 0 skipped"

ENV_RUN = (f"calc.py:{ADD_LINE}", "--tests", "tests/test_calc.py", "tests/test_env.py")


def env_repo(path: Path, test_text: str) -> Path:
    """Return `path`, the calc repository plus `tests/test_env.py` of `test_text`."""
    build_repo(path)
    (path / "tests" / "test_env.py").write_text(test_text)
    _git(path, "add", "--", "tests/test_env.py")
    _git(path, "commit", "-q", "-m", "env")
    return path


@pytest.mark.slow
def test_a_test_process_starts_with_sigint_at_its_default(tmp_path: Path) -> None:
    repo = env_repo(tmp_path / "repo", SIGINT_TEST)
    ignoring = ["sh", "-c", 'trap "" INT; exec "$@"', "sh"]

    done = subprocess.run(
        [*ignoring, PY, str(_SCRIPT), *ENV_RUN, "--repo", str(repo), "--python", PY],
        capture_output=True,
        text=True,
        timeout=120,
    )

    assert done.returncode == 0, done.stderr
    assert done.stdout.splitlines()[-1] == ALL_KILLED


def only_git_on_path(bin_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Set the caller's `PATH` to `bin_dir`, which holds a link to `git` alone."""
    git = shutil.which("git")
    assert git is not None
    bin_dir.mkdir()
    (bin_dir / "git").symlink_to(git)
    monkeypatch.setenv("PATH", str(bin_dir))


def test_a_runner_with_no_path_leaves_the_tests_the_default_path_after_the_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("PATH", raising=False)
    live = MUTATE["Live"]()
    live.lead = "/lead"

    process = live.start([PY, "-c", "import os; print(os.environ['PATH'])"], tmp_path)
    printed, _ = process.communicate()
    live.end(process.pid)

    assert printed.strip() == f"/lead{os.pathsep}{os.defpath}"


@pytest.mark.slow
def test_the_tests_path_opens_with_the_folder_of_the_interpreter(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = env_repo(tmp_path / "repo", PATH_TEST)
    bin_dir = tmp_path / "bin"
    only_git_on_path(bin_dir, monkeypatch)
    expected = f"{Path(PY).parent}{os.pathsep}{bin_dir}"
    monkeypatch.setenv("MUTATE_EXPECTED_PATH", expected)

    status, printed, refusal = run(capsys, repo, *ENV_RUN)

    assert (status, printed[-1:]) == (0, [ALL_KILLED]), refusal


@pytest.mark.slow
def test_the_folder_of_an_interpreter_given_as_a_link_is_the_links(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = env_repo(tmp_path / "repo", PATH_TEST)
    bin_dir, link_dir = tmp_path / "bin", tmp_path / "linked-python"
    only_git_on_path(bin_dir, monkeypatch)
    link_dir.mkdir()
    (link_dir / "python").symlink_to(PY)
    monkeypatch.setenv("PYTHONPATH", str(Path(pytest.__file__).parent.parent))
    monkeypatch.setenv("MUTATE_EXPECTED_PATH", f"{link_dir}{os.pathsep}{bin_dir}")

    status = main([*ENV_RUN, "--repo", str(repo), "--python", str(link_dir / "python")])

    captured = capsys.readouterr()
    assert (status, captured.out.splitlines()[-1:]) == (0, [ALL_KILLED]), captured.err


def test_pin_git_returns_the_finished_text_call_under_its_options(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen: list[tuple[list[str], dict[str, object]]] = []
    done = subprocess.CompletedProcess([], 0, "out\n", "")

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return done

    monkeypatch.setattr(subprocess, "run", run)
    assert MUTATE["git"]("-C", "x", "status") is done
    guards = {"GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}
    assert seen == [
        (
            ["git", "-c", "core.fsmonitor=false"]
            + ["-c", "core.hooksPath=/dev/null", "-C", "x", "status"],
            {
                "cwd": Path(),
                "capture_output": True,
                "encoding": "utf-8",
                "env": {**os.environ, **guards},
                "errors": "replace",
                "input": None,
                "timeout": 120,
            },
        )
    ]


def test_pin_git_a_failed_exit_raises_with_its_stderr_as_text(tmp_path: Path) -> None:
    with pytest.raises(subprocess.CalledProcessError) as failed:
        MUTATE["git"]("-C", str(tmp_path), "apply", "--", str(tmp_path / "none.patch"))
    assert isinstance(failed.value.stderr, str)
    assert failed.value.stderr.strip()


def test_pin_git_a_missing_git_and_a_timeout_are_refused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(MUTATE["Refused"]) as gone:
        MUTATE["git"]("status")
    assert str(gone.value) == "git is missing"

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git"], 120)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(MUTATE["Refused"]) as late:
        MUTATE["git"]("status")
    assert str(late.value) == "git status timed out"


def test_pin_the_callers_read_what_git_prints(tmp_path: Path) -> None:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q")
    (root / "naïve name.py").write_text("x = 1\n")
    (root / "b.py").write_text("y = 2\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    sha = _git(root, "rev-parse", "HEAD")

    assert MUTATE["repo_root"](str(root)) == root.resolve()
    assert sorted(MUTATE["tracked_files"](root)) == ["b.py", "naïve name.py"]
    assert MUTATE["resolve_commit"](root, "HEAD") == sha
    assert MUTATE["resolve_commit"](root, None) is None
    with pytest.raises(MUTATE["Refused"]) as outside:
        MUTATE["repo_root"](str(tmp_path / "nowhere"))
    assert str(outside.value) == f"{tmp_path / 'nowhere'} is in no git repository"
    with pytest.raises(MUTATE["Refused"]) as unknown:
        MUTATE["resolve_commit"](root, "no-such-ref")
    assert str(unknown.value) == f"--commit no-such-ref names no commit in {root}"
