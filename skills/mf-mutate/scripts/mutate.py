# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Say which mutants of a region, or which edits of an edits file, the named tests kill.

`mutate.py <path>[:<lo>[-<hi>]] … (--tests … | --all)`, `--edits <json>`, `--turns <p>`.
Exit 0 no survivor · 1 a survivor · 2 refused · 3 cap or budget. Why: 0163-mutate D3.
"""

import argparse
import ast
import contextlib
import json
import math
import os
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
from collections.abc import Callable, Iterator, Sequence
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, nullcontext
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from types import FrameType
from typing import Any, NoReturn, cast

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.git
import mflib.layout
import mflib.statefile

RULES = runpy.run_path(str(Path(__file__).resolve().parent / "operators.py"))

BOUND = 65536

LINKED: tuple[str, ...] = ()

ALL = ("tests",)

DEFAULT_VITEST = "ui"

DEFAULT_WORKERS = 1

VENV_PYTHON = ".venv/bin/python"

RUNNERS = ("pytest", "vitest")

VERDICTS = ("killed", "survived", "invalid", "timeout", "skipped")

DEFAULT_TIMEOUT = 300

DEFAULT_CAP = 2000

TIMEOUT_FACTOR = 3

BASELINE_SECONDS = 1800

CALL_SECONDS = 120

TAIL_LINES = 20

WORKING_TREE = "working tree"

CANARY = b"raise RuntimeError('mutate: canary')\n"

DRAIN_LIMIT = 2.0

STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)

TARGET = re.compile(r"(?P<path>.+):(?P<lo>\d+)(?:-(?P<hi>\d+))?")

FAILED = re.compile(r"^FAILED (\S+)", re.MULTILINE)

TURNED = re.compile(r"^(?:FAILED|ERROR) (\S+)", re.MULTILINE)

LOCATED = re.compile(r"^(/.+?):(\d+): (.*)$", re.MULTILINE)


@dataclass(frozen=True)
class Mutant:
    """One span of a file, its new text, the operator, its variant and its line."""

    path: str
    line: int
    operator: str
    variant: str
    start: int
    end: int
    new: str

    def where(self) -> str:
        """Return the path, line, operator and variant a printed line names."""
        return f"{self.path}:{self.line} {self.operator}/{self.variant}"


@dataclass(frozen=True)
class Edit:
    """One text edit of a replay: `find` becomes `replace` once in `path`."""

    finding: str
    path: str
    find: str
    replace: str
    tests: tuple[str, ...]
    runner: str
    line: int
    equivalent: str | None


class Refused(Exception):
    """A run that stops before any verdict, with the reason as its message."""


class Stopped(Exception):
    """A test run a stopping run killed, which gives no verdict."""


def kill_group(group: int) -> None:
    """Kill the process group `group`, which may have ended already."""
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGKILL)


class Live:
    """The process groups of the tests in flight, and whether the run is stopping."""

    def __init__(self) -> None:
        """Hold no group, the run not stopping."""
        self.lock = threading.Lock()
        self.groups: set[int] = set()
        self.stopping = False
        self.lead = ""

    def start(self, command: Sequence[str], where: Path) -> subprocess.Popen[str]:
        """Return a started test run, the leader of its own session, held in flight."""
        environment = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}
        if self.lead:
            caller = os.environ.get("PATH", os.defpath)
            environment["PATH"] = os.pathsep.join(filter(None, (self.lead, caller)))
        with self.lock:
            if self.stopping:
                raise Stopped
            process = subprocess.Popen(
                command,
                cwd=where,
                env=environment,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                start_new_session=True,
            )
            self.groups.add(process.pid)
        return process

    def end(self, group: int) -> None:
        """Let go of the ended group `group`."""
        with self.lock:
            self.groups.discard(group)

    def stop(self) -> None:
        """Mark the run stopping and kill every group in flight."""
        with self.lock:
            self.stopping = True
            for group in self.groups:
                kill_group(group)


LIVE = Live()


def parse_target(text: str) -> tuple[str, int, int | None]:
    """Return `(path, lo, hi)` of `<path>[:<lo>[-<hi>]]`, `hi` None for no end.

    e.g. "calc.py:6" -> ("calc.py", 6, 6), "calc.py" -> ("calc.py", 1, None)
    """
    found = TARGET.fullmatch(text)
    if found is None:
        return text, 1, None
    lo = int(found["lo"])
    hi = int(found["hi"]) if found["hi"] is not None else lo
    if lo > hi:
        raise Refused(f"{text!r} starts past its end")
    return found["path"], lo, hi


def parse_operators(text: str | None) -> tuple[str, ...]:
    """Return the operators `--operators` names: the default set, a list or `all`.

    e.g. None -> `DEFAULT_OPERATORS`, "cmp,arith" -> ("cmp", "arith")
    """
    if text is None:
        return RULES["DEFAULT_OPERATORS"]
    known: tuple[str, ...] = RULES["OPERATORS"]
    if text == "all":
        return known
    names = tuple(text.split(","))
    unknown = [name for name in names if name not in known]
    if unknown:
        raise Refused(f"--operators names no operator {', '.join(unknown)}")
    return names


def git(*args: str) -> subprocess.CompletedProcess[str]:
    """Return the finished `git` call of `args`, raising on a non-zero exit."""
    try:
        done = mflib.git.run(Path(), *args, timeout=CALL_SECONDS)
    except mflib.git.Unavailable as failure:
        raise Refused(str(failure)) from None
    done.check_returncode()
    return done


def repo_root(given: str | None) -> Path:
    """Return the top of the repository `given`, or the working directory, is in."""
    where = given or "."
    try:
        top = git("-C", where, "rev-parse", "--show-toplevel").stdout
    except subprocess.CalledProcessError as failure:
        raise Refused(f"{where} is in no git repository") from failure
    return Path(top.strip())


def resolve_commit(root: Path, ref: str | None) -> str | None:
    """Return the full id of the commit `ref` names in `root`, None for no `ref`."""
    if ref is None:
        return None
    try:
        found = git(
            *("-C", str(root), "rev-parse", "--verify", "--quiet"),
            *("--end-of-options", f"{ref}^{{commit}}"),
        )
    except subprocess.CalledProcessError as failure:
        raise Refused(f"--commit {ref} names no commit in {root}") from failure
    return found.stdout.strip()


def interpreter(root: Path, given: str | None) -> str:
    """Return `--python`, else `.venv/bin/python` under `root`, or raise `Refused`."""
    chosen = given or str(root / VENV_PYTHON)
    if not Path(chosen).is_file():
        raise Refused(
            f"no interpreter at {chosen}: give --python, the key python of "
            f"mutate.toml, or {root / VENV_PYTHON}"
        )
    return chosen


def tools_folder(python: str) -> str:
    """Return the folder of `python` made absolute, no link followed.

    e.g. ".venv/bin/python" -> "<working folder>/.venv/bin"
    """
    return os.path.dirname(os.path.abspath(python))


def is_str(value: object) -> bool:
    """Return whether `value` is text."""
    return isinstance(value, str)


def is_strs(value: object) -> bool:
    """Return whether `value` is a list of text."""
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def is_count(value: object) -> bool:
    """Return whether `value` is a whole number of 1 or more, a boolean being none."""
    return type(value) is int and value >= 1


def is_seconds(value: object) -> bool:
    """Return whether `value` is a number over 0, a boolean being none."""
    return type(value) in (int, float) and cast("float", value) > 0


SETTING_KINDS: dict[str, tuple[Callable[[object], bool], str]] = {
    "path": (is_str, "text"),
    "python": (is_str, "text"),
    "linked": (is_strs, "a list of text"),
    "all": (is_strs, "a list of text"),
    "pytest": (is_strs, "a list of text"),
    "vitest": (is_str, "text"),
    "workers": (is_count, "a whole number of 1 or more"),
    "timeout": (is_seconds, "a number over 0"),
    "cap": (is_count, "a whole number of 1 or more"),
}


def check_row(path: Path, number: int, row: object) -> dict[str, Any]:
    """Return the `[[repo]]` row `number` of `path` as it is, or raise `Refused`.

    A key the tool does not know, a value of the wrong kind or no `path` is refused.
    """
    label = f"{path}: repo {number}"
    if not isinstance(row, dict):
        raise Refused(f"{label} is not a table")
    checked = cast("dict[str, Any]", row)
    for key, value in checked.items():
        if key not in SETTING_KINDS:
            raise Refused(f"{label}: key {key} is not known")
        holds, kind = SETTING_KINDS[key]
        if not holds(value):
            raise Refused(f"{label}: key {key} is not {kind}")
    if "path" not in checked:
        raise Refused(f"{label}: key path is missing")
    return checked


def read_settings(root: Path) -> dict[str, Any]:
    """Return the row of `mutate.toml` whose `path` is `root`, `{}` for none.

    A missing file is the defaults; any other fault is a `Refused` naming the file
    and the key. Why: 0163-mutate design D13.
    """
    path = mflib.layout.mutate_file()
    try:
        data = mflib.statefile.read_bytes(path, limit=BOUND + 1)
    except FileNotFoundError:
        return {}
    except OSError as failure:
        raise Refused(f"{path} cannot be read: {failure.strerror}") from failure
    if len(data) > BOUND:
        raise Refused(f"{path} is over {BOUND} bytes")
    try:
        table = tomllib.loads(data.decode())
    except UnicodeDecodeError as failure:
        raise Refused(f"{path} is not UTF-8: {failure}") from failure
    except tomllib.TOMLDecodeError as failure:
        raise Refused(f"{path} is not TOML: {failure}") from failure
    unknown = [key for key in table if key != "repo"]
    if unknown:
        raise Refused(f"{path}: key {unknown[0]} is not known")
    held = table.get("repo", [])
    if not isinstance(held, list):
        raise Refused(f"{path}: key repo is not a list of tables")
    rows = [check_row(path, n, row) for n, row in enumerate(held, 1)]
    here = root.resolve()
    matching = [r for r in rows if Path(r["path"]).expanduser().resolve() == here]
    return matching[0] if matching else {}


def first_set[T](*values: T | None) -> T:
    """Return the first of `values` that is not None."""
    return next(value for value in values if value is not None)


def apply_settings(args: argparse.Namespace, row: dict[str, Any]) -> None:
    """Give each flag left unset its value from `row`, else its default.

    The replay and the turns refuse `--workers` and `--cap`, so a row sets neither
    there. Why: 0163-mutate design D13.
    """
    args.python = args.python or row.get("python")
    args.timeout = first_set(args.timeout, row.get("timeout"), DEFAULT_TIMEOUT)
    args.linked = row.get("linked", LINKED)
    args.all_tests = row.get("all", ALL)
    args.pytest = row.get("pytest", [])
    args.vitest = row.get("vitest", DEFAULT_VITEST)
    if args.edits is None and args.turns is None:
        args.workers = first_set(args.workers, row.get("workers"), DEFAULT_WORKERS)
        args.cap = first_set(args.cap, row.get("cap"), DEFAULT_CAP)


def tracked_files(root: Path) -> list[str]:
    """Return the paths `git ls-files` lists under the repository top `root`."""
    listed = git("-C", str(root), "ls-files", "-z")
    return [path for path in listed.stdout.split("\0") if path]


EDIT_KEYS = ("finding", "path", "find", "replace", "tests")
EDIT_OPTIONAL = ("why", "equivalent", "runner")
EDIT_TEXTS = ("finding", "path", "find", "replace", "why", "equivalent", "runner")


def load_edit(root: Path, tracked: set[str], number: int, item: object) -> Edit:
    """Return the `Edit` of the `number`th entry, or raise `Refused` naming it."""
    if not isinstance(item, dict):
        raise Refused(f"entry {number} is not an object")
    entry = cast("dict[str, Any]", item)
    name = entry.get("finding")
    label = name if isinstance(name, str) else f"entry {number}"
    missing = [key for key in EDIT_KEYS if key not in entry]
    if missing:
        raise Refused(f"{label}: missing {', '.join(missing)}")
    unknown = sorted(set(entry) - {*EDIT_KEYS, *EDIT_OPTIONAL})
    if unknown:
        raise Refused(f"{label}: unknown {', '.join(unknown)}")
    for key in EDIT_TEXTS:
        if key in entry and not isinstance(entry[key], str):
            raise Refused(f"{label}: {key} is not text")
    tests = entry["tests"]
    if not isinstance(tests, list) or not tests:
        raise Refused(f"{label}: tests is not a non-empty list")
    if not all(isinstance(test, str) for test in tests):
        raise Refused(f"{label}: tests holds a name that is not text")
    runner = entry.get("runner", "pytest")
    if runner not in RUNNERS:
        raise Refused(f"{label}: runner is not pytest or vitest")
    path, find = entry["path"], entry["find"]
    if path not in tracked:
        raise Refused(f"{label}: {path} is not tracked")
    try:
        text = (root / path).read_bytes().decode()
    except (OSError, ValueError) as failure:
        raise Refused(f"{label}: {path} cannot be read as text: {failure}") from failure
    found = text.count(find)
    if found != 1:
        raise Refused(f"{label}: find occurs {found} times in {path}, not once")
    return Edit(
        finding=entry["finding"],
        path=path,
        find=find,
        replace=entry["replace"],
        tests=tuple(tests),
        runner=runner,
        line=text.count("\n", 0, text.index(find)) + 1,
        equivalent=entry.get("equivalent"),
    )


def load_edits(root: Path, path: str) -> list[Edit]:
    """Return the edits of the JSON array at `path`, or raise `Refused`.

    `path` is read as given; the entries name tracked files of `root`.
    """
    try:
        entries = json.loads(Path(path).read_text())
    except (OSError, ValueError) as failure:
        raise Refused(f"{path} cannot be read as JSON: {failure}") from failure
    if not isinstance(entries, list):
        raise Refused(f"{path} is not a JSON array")
    tracked = set(tracked_files(root))
    return [
        load_edit(root, tracked, number, entry)
        for number, entry in enumerate(entries, 1)
    ]


def link_folders(root: Path, into: Path, linked: Sequence[str]) -> None:
    """Link each folder of `linked` that `root` holds and `into` lacks into `into`."""
    for name in linked:
        source = root / name
        if source.is_dir() and not (into / name).exists():
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            (into / name).symlink_to(source)


def copy_tree(root: Path, into: Path, linked: Sequence[str] = LINKED) -> None:
    """Copy each tracked file of `root` that exists into `into` as a git repository.

    A file is copied by content, so a mutant never writes through a link into `root`;
    each folder of `linked` that `root` holds is then linked in.
    """
    for name in tracked_files(root):
        source = root / name
        if source.is_file():
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, into / name)
    git("-C", str(into), "init", "-q")
    git("-C", str(into), "add", "-A", "-f")
    link_folders(root, into, linked)


def make_copy(
    root: Path, into: Path, commit: str | None, linked: Sequence[str] = LINKED
) -> None:
    """Make `into` the tracked files of `root`, or a clone detached at `commit`.

    Each folder of `linked` that `root` holds is linked in. Why: 0163-mutate design D8.
    """
    if commit is None:
        copy_tree(root, into, linked)
        return
    git("clone", "-q", "--no-checkout", "--", str(root), str(into))
    git("-C", str(into), "checkout", "-q", "--detach", commit)
    link_folders(root, into, linked)


@contextmanager
def linked_modules(copy: Path, root: Path, vitest: str) -> Iterator[None]:
    """Link the `node_modules` of `root`'s folder `vitest` into `copy` for the block."""
    link = copy / vitest / "node_modules"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(root / vitest / "node_modules")
    try:
        yield
    finally:
        link.unlink()


def pytest_args(
    python: str,
    tests: Sequence[str],
    everything: bool,
    every: Sequence[str] = ALL,
    extra: Sequence[str] = (),
    stop: bool = True,
) -> list[str]:
    """Return the command of one `pytest` run under `python`.

    `everything` runs the folders of `every`, else the files or node ids given; `extra`
    comes before them, and `-x` stops the run at its first failure while `stop` holds.
    """
    chosen = list(every) if everything else list(tests)
    first = ["-x"] if stop else []
    return [
        python,
        "-m",
        "pytest",
        *first,
        "-q",
        "-p",
        "no:cacheprovider",
        *extra,
        *chosen,
    ]


def runner_args(
    runner: str,
    tests: Sequence[str],
    python: str,
    vitest: str = DEFAULT_VITEST,
    extra: Sequence[str] = (),
) -> list[str]:
    """Return the command of a `pytest` run, or vitest's arguments, for `tests`.

    Vitest matches a filter against the path from its folder `vitest`: that is removed.
    e.g. `runner_args("vitest", ["ui/src/a.test.ts"], …)` -> ["src/a.test.ts"]
    """
    if runner == "pytest":
        return pytest_args(python, tests, False, extra=extra)
    return [test.removeprefix(f"{vitest}/") for test in tests]


def run_tests(
    copy: Path,
    args: Sequence[str],
    timeout: float,
    runner: str = "pytest",
    vitest: str = DEFAULT_VITEST,
) -> tuple[int | None, str]:
    """Return the runner's `(exit code, output)` in `copy`, the code None on a timeout.

    The runner leads its own session, and a timeout or a fault kills the whole group,
    so no process a test started outlives the verdict. Why: 0163-mutate design D12.
    """
    if runner == "vitest":
        command, where = ["npm", "run", "test", "--", *args], copy / vitest
    else:
        command, where = list(args), copy
    with LIVE.start(command, where) as process:
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            kill_group(process.pid)
            try:
                process.communicate(timeout=DRAIN_LIMIT)
            except subprocess.TimeoutExpired:
                # A descendant outside the group holds the pipe: let go of it.
                if process.stdout is not None:
                    process.stdout.close()
            return None, ""
        except BaseException:
            kill_group(process.pid)
            raise
        finally:
            LIVE.end(process.pid)
    if LIVE.stopping:
        raise Stopped
    return process.returncode, output


def mutant_timeout(timeout: float, baseline: float) -> float:
    """Return the seconds one mutant may run: `timeout`, or more for a slow suite.

    No limit is shorter than a multiple of the unmutated baseline's own time.
    e.g. `mutant_timeout(300, 1.0)` -> 300, `mutant_timeout(0.1, 40.0)` -> 120.0
    """
    return max(timeout, TIMEOUT_FACTOR * baseline)


def verdict(code: int | None) -> str:
    """Return the verdict of a pytest exit code, None being a timeout.

    e.g. 0 -> "survived", 1 -> "killed", 2 -> "invalid"
    """
    if code is None:
        return "timeout"
    return {0: "survived", 1: "killed"}.get(code, "invalid")


def vitest_verdict(code: int | None, output: str) -> str:
    """Return the verdict of a vitest run: a kill needs a test that ran and failed.

    e.g. (1, "Tests  1 failed | 2 passed (3)") -> "killed", (1, "no tests") -> "invalid"
    """
    plain = re.sub(r"\x1b\[[0-9;]*m", "", output)
    ran = re.search(r"^\s*Tests\s.*\b[1-9]\d* failed", plain, re.MULTILINE)
    if code == 1 and ran is None:
        return "invalid"
    return verdict(code)


def first_failure(output: str) -> str:
    """Return the first test a run's output names as failed, empty for none.

    e.g. "FAILED tests/test_a.py::test_b - assert 1" -> "tests/test_a.py::test_b"
    """
    found = FAILED.search(output)
    return found[1] if found else ""


def breaks_python(name: str, data: bytes) -> bool:
    """Return whether `name` is a `.py` file that `data` leaves unparsed."""
    if Path(name).suffix != ".py":
        return False
    try:
        ast.parse(data)
    except (SyntaxError, ValueError):
        return True
    return False


def try_bytes(
    copy: Path,
    name: str,
    mutated: bytes,
    args: Sequence[str],
    timeout: float,
    runner: str = "pytest",
    vitest: str = DEFAULT_VITEST,
) -> tuple[str, str]:
    """Return the verdict of `name` holding `mutated` in `copy`, and the first failure.

    A `.py` file that does not parse is `invalid`, and no test runs. A vitest run
    that fails with no failed test, a file it could not transform, is `invalid` too.
    """
    if breaks_python(name, mutated):
        return "invalid", ""
    target = copy / name
    original = target.read_bytes()
    target.write_bytes(mutated)
    try:
        code, output = run_tests(copy, args, timeout, runner, vitest)
    finally:
        target.write_bytes(original)
    judged = vitest_verdict(code, output) if runner == "vitest" else verdict(code)
    return judged, first_failure(output)


def mutated(text: str, mutant: Mutant) -> str:
    """Return `text` with the span of `mutant` replaced by its new text."""
    return text[: mutant.start] + mutant.new + text[mutant.end :]


def try_mutant(
    copy: Path, mutant: Mutant, args: Sequence[str], timeout: float
) -> tuple[str, str]:
    """Return the verdict of `mutant` in `copy` and its first failure, file restored.

    The span is applied to the decoded bytes, so no newline is translated.
    """
    text = (copy / mutant.path).read_bytes().decode()
    return try_bytes(copy, mutant.path, mutated(text, mutant).encode(), args, timeout)


def try_edit(
    copy: Path, edit: Edit, args: Sequence[str], timeout: float, vitest: str
) -> tuple[str, str]:
    """Return the verdict of `edit` in `copy` and its first failure, file restored."""
    original = (copy / edit.path).read_bytes()
    changed = original.replace(edit.find.encode(), edit.replace.encode(), 1)
    return try_bytes(copy, edit.path, changed, args, timeout, edit.runner, vitest)


def shown(text: str, mutant: Mutant) -> tuple[str, str]:
    """Return the line the span of `mutant` starts on, before and after its edit.

    A span over several lines gets a mark that it runs on. Why: 0163-mutate design D9.
    """
    index = mutant.line - 1
    after = mutated(text, mutant).split("\n")[index:] or [""]
    more = " ..." if "\n" in text[mutant.start : mutant.end] + mutant.new else ""
    return text.split("\n")[index].strip() + more, after[0].strip() + more


def verdict_line(where: str, before: str, after: str, result: str) -> str:
    """Return the line that says what became of the mutant at `where`."""
    return f"{result} {where}: {before} -> {after}"


def report(results: Sequence[tuple[str, str]]) -> None:
    """Print the tally, each survivor and timeout, and a note if a line was thinned."""
    tally = [sum(result == name for _, result in results) for name in VERDICTS]
    killed, survived, invalid, timeout, skipped = tally
    print(
        f"mutate: {killed} killed, {survived} survived, "
        f"{invalid} invalid, {timeout} timeout, {skipped} skipped"
    )
    for where, result in results:
        if result == "survived":
            print(f"survivor {where}")
    for where, result in results:
        if result == "timeout":
            print(f"timeout {where}")
    if skipped:
        print("mutate: a line shows one survivor; --full shows all")


def write_synced(path: Path, text: str, mode: str = "w") -> None:
    """Write `text` to `path` whole, then sync it to the disk."""
    with path.open(mode) as file:
        file.write(text)
        file.flush()
        os.fsync(file.fileno())


class Results:
    """The one writer of a run's printed lines and its `results.tsv`, under a lock."""

    def __init__(self, path: Path | None) -> None:
        """Write `results.tsv` at `path`, or no file for None."""
        self.path = path
        self.lock = threading.Lock()

    def add(
        self, key: str, result: str, seconds: float, failed: str, line: str
    ) -> None:
        """Append the verdict's line to `results.tsv` and sync it, then print `line`."""
        with self.lock:
            if self.path is not None:
                row = f"{key}\t{result}\t{seconds:.3f}\t{failed}\n"
                write_synced(self.path, row, "a")
            print(line, flush=True)


def load_results(path: Path, count: int) -> dict[int, str]:
    """Return each id's newest verdict in `results.tsv`, a torn last line cut off.

    A whole line that is no result of an id up to `count` is a `Refused`.
    """
    data = path.read_bytes()
    whole = data[: data.rfind(b"\n") + 1]
    if len(whole) < len(data):
        with path.open("r+b") as file:
            file.truncate(len(whole))
    newest: dict[int, str] = {}
    for number, line in enumerate(whole.decode(errors="replace").splitlines(), 1):
        fields = line.split("\t")
        if len(fields) != 4 or fields[1] not in VERDICTS or not fields[0].isdigit():
            raise Refused(f"{path} line {number} is not a result")
        if not 1 <= int(fields[0]) <= count:
            raise Refused(f"{path} line {number} names no mutant")
        newest[int(fields[0])] = fields[1]
    return newest


def read_run(
    out: Path, settings: dict[str, Any], records: list[dict[str, Any]]
) -> dict[int, str] | None:
    """Return each id's newest verdict in the run folder `out`, None for a new one.

    A folder whose `run.json` or `mutants.jsonl` differs is a `Refused` naming it.
    """
    if not (out / "run.json").exists():
        return None
    try:
        held = json.loads((out / "run.json").read_text())
        lines = (out / "mutants.jsonl").read_text().splitlines()
        held_records = [json.loads(line) for line in lines]
    except ValueError as failure:
        raise Refused(f"{out} holds a run file that does not parse") from failure
    differ = [key for key in settings if held.get(key) != settings[key]]
    if held_records != records:
        differ.append("mutants.jsonl")
    if differ:
        raise Refused(f"{out} holds another run: {', '.join(differ)} differ")
    return load_results(out / "results.tsv", len(records))


def write_run(
    out: Path, settings: dict[str, Any], records: list[dict[str, Any]]
) -> None:
    """Write a new run folder: `mutants.jsonl`, an empty `results.tsv`, `run.json`."""
    out.mkdir(parents=True, exist_ok=True)
    write_synced(out / "mutants.jsonl", "".join(json.dumps(r) + "\n" for r in records))
    write_synced(out / "results.tsv", "")
    write_synced(out / "run.json", json.dumps(settings, indent=2) + "\n")


def out_folder(root: Path, given: str | None) -> Path:
    """Return `--out`, else a new folder by the moment under the state folder.

    e.g. `~/.local/state/minionsfactory/mutate/<root's name>/20261128-101500-000001`
    """
    if given is not None:
        return Path(given)
    moment = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    return mflib.layout.mutate_dir() / root.name / moment


@dataclass
class Run:
    """What the workers of one run of the lines form share."""

    mutants: Sequence[Mutant]
    command: Sequence[str]
    limit: float
    done: dict[int, str]
    full: bool
    cap: int
    results: Results
    started: int = 0
    capped: bool = False
    deadline: float | None = None
    late: bool = False
    reached: set[int] = field(default_factory=set)
    lock: threading.Lock = field(default_factory=threading.Lock)

    def claim(self) -> bool:
        """Return whether a test may start; at the cap or deadline, mark the run."""
        with self.lock:
            if self.capped or self.started >= self.cap:
                self.capped = True
                return False
            if self.deadline is not None and time.monotonic() >= self.deadline:
                self.late = True
                return False
            self.started += 1
            return True

    def record(
        self, number: int, text: str, result: str, seconds: float, failed: str
    ) -> None:
        """Print the mutant's line and write its verdict."""
        mutant = self.mutants[number - 1]
        line = verdict_line(mutant.where(), *shown(text, mutant), result)
        self.results.add(str(number), result, seconds, failed, line)
        with self.lock:
            self.reached.add(number)


def run_group(run: Run, group: Sequence[int], copy: Path) -> None:
    """Try the ids of one file's line in order in `copy`, past a survivor `skipped`.

    `--full` runs every id, and an id `skipped` before. Why: 0163-mutate design D10.
    """
    survived = any(run.done.get(number) == "survived" for number in group)
    for number in group:
        old = run.done.get(number)
        if old is not None and not (run.full and old == "skipped"):
            continue
        mutant = run.mutants[number - 1]
        text = (copy / mutant.path).read_bytes().decode()
        failed, seconds = "", 0.0
        if survived and not run.full:
            result = "skipped"
        elif breaks_python(mutant.path, mutated(text, mutant).encode()):
            result = "invalid"
        elif not run.claim():
            return
        else:
            started = time.monotonic()
            result, failed = try_mutant(copy, mutant, run.command, run.limit)
            seconds = time.monotonic() - started
        survived = survived or result == "survived"
        run.record(number, text, result, seconds, failed)


def run_groups(
    run: Run, groups: Sequence[Sequence[int]], copies: Sequence[Path]
) -> None:
    """Give each group, whole, to a worker holding a copy of its own.

    A fault or a signal stops the run: every test in flight is killed first.
    """
    free, held = list(copies), threading.Lock()

    def work(group: Sequence[int]) -> None:
        with held:
            copy = free.pop()
        try:
            run_group(run, group, copy)
        finally:
            with held:
                free.append(copy)

    with ThreadPoolExecutor(len(copies)) as pool:
        futures = [pool.submit(work, group) for group in groups]
        try:
            for future in futures:
                future.result()
        except BaseException:
            LIVE.stop()
            pool.shutdown(wait=False, cancel_futures=True)
            raise


def groups_of(mutants: Sequence[Mutant]) -> list[list[int]]:
    """Return the ids of each file's line, in the order the lines first come."""
    grouped: dict[tuple[str, int], list[int]] = {}
    for number, mutant in enumerate(mutants, 1):
        grouped.setdefault((mutant.path, mutant.line), []).append(number)
    return list(grouped.values())


def canary(copy: Path, paths: Sequence[str], args: Sequence[str], limit: float) -> None:
    """Refuse a run whose tests pass with a `.py` target raising first thing.

    Each target runs once, in the first copy. Why: 0163-mutate design D7.
    """
    for path in dict.fromkeys(p for p in paths if Path(p).suffix == ".py"):
        target = copy / path
        original = target.read_bytes()
        target.write_bytes(CANARY + original)
        try:
            code, _ = run_tests(copy, args, limit)
        finally:
            target.write_bytes(original)
        if code == 0:
            raise Refused(
                f"the tests pass with {path} raising first thing, so they do not "
                "load it from the copy; --no-canary runs a target they read as text"
            )


def positive(text: str) -> int:
    """Return the whole number `text` names, refusing one under 1."""
    number = int(text)
    if number < 1:
        raise argparse.ArgumentTypeError(f"{text} is under 1")
    return number


def seconds_over_zero(text: str) -> float:
    """Return the finite number of seconds `text` names, refusing 0, less and `nan`.

    e.g. "10800" -> 10800.0, "inf" -> refused
    """
    number = float(text)
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError(f"{text} is not a finite number over 0")
    return number


class Parser(argparse.ArgumentParser):
    """An argument parser whose errors are a `Refused`, not an exit."""

    def error(self, message: str) -> NoReturn:
        """Raise `Refused` with `message`."""
        raise Refused(message)


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    """Return the command line's targets, tests, flags, edits, timeout and places."""
    parser = Parser(prog="mutate.py", allow_abbrev=False)
    parser.add_argument("targets", nargs="*", metavar="path[:lo[-hi]]")
    parser.add_argument("--tests", nargs="+", default=[], metavar="TEST")
    parser.add_argument("--all", action="store_true", dest="everything")
    parser.add_argument("--edits", metavar="JSON")
    parser.add_argument("--turns", metavar="PATCH")
    parser.add_argument("--timeout", type=float)
    parser.add_argument("--repo", metavar="DIR")
    parser.add_argument("--python", metavar="PATH")
    parser.add_argument("--operators", metavar="NAMES")
    parser.add_argument("--commit", metavar="REF")
    parser.add_argument("--out", metavar="DIR")
    parser.add_argument("--workers", type=positive, metavar="N")
    parser.add_argument("--full", action="store_true")
    parser.add_argument("--cap", type=positive, metavar="N")
    parser.add_argument("--budget", type=seconds_over_zero, metavar="SECONDS")
    parser.add_argument("--no-canary", action="store_true", dest="no_canary")
    return parser.parse_args(argv)


def collect(
    root: Path, targets: Sequence[str], operators: Sequence[str]
) -> list[Mutant]:
    """Return the mutants whose span starts in each target, or raise `Refused`.

    A target with none, or a file that does not parse, is refused.
    """
    tracked = set(tracked_files(root))
    generate: Callable[[str, Sequence[str]], list[Any]] = RULES["generate"]
    mutants: list[Mutant] = []
    for target in targets:
        path, lo, hi = parse_target(target)
        if path not in tracked:
            raise Refused(f"{path} is not tracked")
        try:
            found = generate((root / path).read_bytes().decode(), operators)
        except (OSError, ValueError) as failure:
            raise Refused(f"{path} does not parse as Python: {failure}") from failure
        chosen = [
            Mutant(path, m.line, m.op, m.variant, m.start, m.end, m.repl)
            for m in found
            if lo <= m.line and (hi is None or m.line <= hi)
        ]
        if not chosen:
            raise Refused(f"{target} holds no mutant")
        mutants += chosen
    return mutants


def baseline_limit(
    copy: Path,
    args: Sequence[str],
    timeout: float,
    runner: str = "pytest",
    vitest: str = DEFAULT_VITEST,
) -> float:
    """Return the seconds a mutant of `args` may run, or raise `Refused` if red.

    The tests run unmutated in `copy`; the limit is `mutant_timeout` of that run.
    """
    started = time.monotonic()
    code, output = run_tests(copy, args, BASELINE_SECONDS, runner, vitest)
    timeout = mutant_timeout(timeout, time.monotonic() - started)
    if code != 0:
        tail = "\n".join(output.splitlines()[-TAIL_LINES:])
        raise Refused(
            f"the tests do not pass unmutated in a copy (exit {code}), "
            "so no mutant is tried; a test that reads the git history or an "
            f"untracked file fails in a copy\n{tail}"
        )
    return timeout


def run_lines(root: Path, args: argparse.Namespace, python: str) -> int:
    """Run the mutants of the targets in copies, write the run folder, return the exit.

    Why: 0163-mutate design D8, D9, D10 and D11; 0181-autonomous-plan design D28.
    """
    deadline = None if args.budget is None else time.monotonic() + args.budget
    if not args.targets:
        raise Refused("give a target or --edits")
    if bool(args.tests) == args.everything:
        raise Refused("give one of --tests and --all")
    operators = parse_operators(args.operators)
    commit = resolve_commit(root, args.commit)
    tests = list(args.all_tests) if args.everything else list(args.tests)
    command = pytest_args(python, tests, False, extra=args.pytest)
    out = out_folder(root, args.out)
    settings: dict[str, Any] = {
        "commit": commit or WORKING_TREE,
        "python": python,
        "tests": tests,
        "pytest": list(args.pytest),
        "timeout": args.timeout,
        "operators": list(operators),
    }
    with tempfile.TemporaryDirectory() as scratch:
        copies = [Path(scratch) / f"copy-{n}" for n in range(args.workers)]
        for copy in copies:
            make_copy(root, copy, commit, args.linked)
        mutants = collect(copies[0], args.targets, operators)
        records: list[dict[str, Any]] = [
            {"id": n, **asdict(m)} for n, m in enumerate(mutants, 1)
        ]
        done = read_run(out, settings, records)
        where = WORKING_TREE if commit is None else f"commit {commit}"
        extra = f", pytest {' '.join(args.pytest)}" if args.pytest else ""
        print(
            f"mutate: {where}, python {python}, tests {' '.join(tests)}{extra}, "
            f"limit {args.timeout:g} s, operators {','.join(operators)}, out {out}",
            flush=True,
        )
        held = done or {}
        todo = [
            n
            for n in range(1, len(mutants) + 1)
            if n not in held or (args.full and held[n] == "skipped")
        ]
        limit = baseline_limit(copies[0], command, args.timeout)
        if not args.no_canary:
            canary(copies[0], [mutants[n - 1].path for n in todo], command, limit)
        if done is None:
            write_run(out, settings, records)
        cap = args.cap
        results = Results(out / "results.tsv")
        run = Run(
            mutants, command, limit, held, args.full, cap, results, deadline=deadline
        )
        run_groups(run, groups_of(mutants), copies)
    if run.capped or run.late:
        left = [n for n in todo if n not in run.reached]
        first = mutants[left[0] - 1]
        reason = f"the budget of {args.budget:g} s" if run.late else f"the cap of {cap}"
        print(
            f"mutate: {reason} is reached: {len(left)} left out, "
            f"first {first.path}:{first.line} not reached"
        )
    newest = load_results(out / "results.tsv", len(mutants))
    report([(mutants[n - 1].where(), newest[n]) for n in sorted(newest)])
    if run.late:
        return 3
    if "survived" in newest.values():
        return 1
    return 3 if run.capped else 0


def refuse_lines_flags(form: str, args: argparse.Namespace) -> None:
    """Raise `Refused` if `args` holds a flag of the lines form, which `form` lacks."""
    given = {
        "--workers": args.workers,
        "--cap": args.cap,
        "--budget": args.budget,
        "--full": args.full,
    }
    taken = [flag for flag, value in given.items() if value]
    if taken:
        raise Refused(f"{form} takes no {', '.join(taken)}")


def run_edits(root: Path, args: argparse.Namespace, python: str) -> int:
    """Replay each edit of the edits file alone in one copy; return the exit.

    Each distinct list of tests runs green unmutated first, else a `Refused`; an edit
    with `equivalent` prints its reason and is not run. Why: 0163-mutate design D6, D9.
    """
    if args.targets or args.tests or args.everything:
        raise Refused("--edits takes no target, --tests or --all")
    refuse_lines_flags("--edits", args)
    commit = resolve_commit(root, args.commit)
    results = Results(None)
    if args.out is not None:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        results = Results(Path(args.out) / "results.tsv")
    found: list[tuple[str, str]] = []
    vitest = args.vitest
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch) / "repo"
        make_copy(root, copy, commit, args.linked)
        edits = load_edits(copy, args.edits)
        if any(e.runner == "vitest" for e in edits):
            if not (root / vitest / "node_modules").is_dir():
                raise Refused(
                    f"a vitest entry needs {vitest}/node_modules: "
                    f"run npm ci --prefix {vitest}"
                )
            if shutil.which("npm") is None:
                raise Refused("a vitest entry needs npm on PATH")
        limits: dict[tuple[str, tuple[str, ...]], float] = {}
        lists = dict.fromkeys(
            (e.runner, e.tests) for e in edits if e.equivalent is None
        )
        for runner, tests in lists:
            command = runner_args(runner, tests, python, vitest, args.pytest)
            with (
                linked_modules(copy, root, vitest)
                if runner == "vitest"
                else nullcontext()
            ):
                limits[runner, tests] = baseline_limit(
                    copy, command, args.timeout, runner, vitest
                )
        for edit in edits:
            where = f"{edit.path}:{edit.line} {edit.finding}"
            if edit.equivalent is not None:
                print(f"equivalent {where}: {edit.equivalent}", flush=True)
                continue
            command = runner_args(edit.runner, edit.tests, python, vitest, args.pytest)
            started = time.monotonic()
            with (
                linked_modules(copy, root, vitest)
                if edit.runner == "vitest"
                else nullcontext()
            ):
                result, failed = try_edit(
                    copy, edit, command, limits[edit.runner, edit.tests], vitest
                )
            before, after = first_line(edit.find), first_line(edit.replace)
            line = verdict_line(where, before, after, result)
            results.add(edit.finding, result, time.monotonic() - started, failed, line)
            found.append((where, result))
    report(found)
    return 1 if any(result == "survived" for _, result in found) else 0


def first_line(text: str) -> str:
    """Return the first line of `text`, empty for empty text."""
    return text.split("\n", 1)[0]


def turns_of(output: str, copy: Path) -> list[tuple[str, str, str, str]]:
    """Return `(id, file, line, message)` of each failed test of `output`, by id.

    A place is its `--tb=line` line, in order, where the lines match the failures.
    e.g. "FAILED t.py::a - x" -> ("t.py::a", "t.py", "3", "AssertionError: x")
    """
    failed = TURNED.findall(output)
    located = LOCATED.findall(output)
    if len(located) != len(failed):
        located = [("?", "?", "")] * len(failed)
    prefix = f"{copy.resolve()}/"
    return sorted(
        (name, file.removeprefix(prefix), line, message)
        for name, (file, line, message) in zip(failed, located, strict=True)
    )


def run_turns(root: Path, args: argparse.Namespace, python: str) -> int:
    """List the tests the patch of `--turns` turns, green before it and red after it.

    The tests run in one copy, without `-x`; `turns.tsv` is written under `--out` only.
    Why: 0163-mutate design D15.
    """
    if args.targets or args.everything or args.edits is not None:
        raise Refused("--turns takes no target, --all or --edits")
    if not args.tests:
        raise Refused("--turns needs --tests")
    refuse_lines_flags("--turns", args)
    patch = Path(args.turns).resolve()
    commit = resolve_commit(root, args.commit)
    command = pytest_args(python, args.tests, False, extra=args.pytest, stop=False)
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch) / "repo"
        make_copy(root, copy, commit, args.linked)
        limit = baseline_limit(copy, command, args.timeout)
        try:
            git("-C", str(copy), "apply", "--", str(patch))
        except subprocess.CalledProcessError as failure:
            reason = failure.stderr.strip()
            raise Refused(f"{patch} does not apply: {reason}") from failure
        code, output = run_tests(copy, [*command, "--tb=line", "-rfE"], limit)
        turned = turns_of(output, copy)
    if code not in (0, 1):
        raise Refused(f"the tests ended with no result (exit {code}) after the patch")
    for name, file, line, message in turned:
        print(f"{name} {file}:{line} {message}".rstrip(), flush=True)
    if args.out is not None:
        Path(args.out).mkdir(parents=True, exist_ok=True)
        rows = "".join("\t".join(row) + "\n" for row in turned)
        write_synced(Path(args.out) / "turns.tsv", rows)
    return 0


def dispatch(argv: Sequence[str]) -> int:
    """Run the form the command line names; return its exit, or raise `Refused`.

    A fault of the disk or a call past its limit is a `Refused`. Why: design D3.
    """
    try:
        args = parse_args(argv)
        root = repo_root(args.repo)
        apply_settings(args, read_settings(root))
        python = interpreter(root, args.python)
        LIVE.lead = tools_folder(python)
        if args.turns is not None:
            return run_turns(root, args, python)
        if args.edits is not None:
            return run_edits(root, args, python)
        return run_lines(root, args, python)
    except OSError as failure:
        raise Refused(str(failure)) from failure
    except subprocess.TimeoutExpired as failure:
        command = cast("list[str]", failure.cmd)
        raise Refused(f"{command[0]} ran past {failure.timeout:g} s") from failure


def on_signal(number: int, _frame: FrameType | None) -> NoReturn:
    """Raise `Refused` naming the signal, so the run clears up as a refusal does."""
    raise Refused(f"stopped by {signal.Signals(number).name}")


def main(argv: Sequence[str] | None = None) -> int:
    """Run the mutants or edits named; return the exit status, 0, 1, 2 or 3."""
    LIVE.stopping = False
    previous = {number: signal.signal(number, on_signal) for number in STOP_SIGNALS}
    try:
        return dispatch(sys.argv[1:] if argv is None else argv)
    except Refused as refusal:
        print(f"mutate: refused: {refusal}", file=sys.stderr)
        return 2
    except (ValueError, LookupError, subprocess.CalledProcessError) as failure:
        # Exit 1 is the survivor's alone, so a fault no one foresaw is a refusal.
        print(f"mutate: refused: {type(failure).__name__}: {failure}", file=sys.stderr)
        return 2
    finally:
        LIVE.lead = ""
        for number, handler in previous.items():
            signal.signal(number, handler or signal.SIG_DFL)


if __name__ == "__main__":
    raise SystemExit(main())
