# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""Say which mutants of a region, or which edits of an edits file, the named tests kill.

`mutate.py <path>[:<lo>[-<hi>]] … (--tests … | --all)` or `--edits <json>`, in a copy.
Exit 0 no survivor · 1 a survivor · 2 refused. Why: 0163-mutate design D3.
"""

import argparse
import ast
import json
import os
import re
import runpy
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager, nullcontext
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn, cast

RULES = runpy.run_path(str(Path(__file__).resolve().parent / "operators.py"))

LINKED: tuple[str, ...] = ()

ALL = ("tests",)

VITEST = "ui"

VENV_PYTHON = ".venv/bin/python"

RUNNERS = ("pytest", "vitest")

VERDICTS = ("killed", "survived", "invalid", "timeout")

DEFAULT_TIMEOUT = 300

TIMEOUT_FACTOR = 3

BASELINE_SECONDS = 1800

CALL_SECONDS = 120

TAIL_LINES = 20

TARGET = re.compile(r"(?P<path>.+):(?P<lo>\d+)(?:-(?P<hi>\d+))?")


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


def git(*args: str) -> subprocess.CompletedProcess[bytes]:
    """Return the finished `git` call of `args`, raising on a non-zero exit."""
    return subprocess.run(
        ["git", *args], capture_output=True, check=True, timeout=CALL_SECONDS
    )


def repo_root(given: str | None) -> Path:
    """Return the top of the repository `given`, or the working directory, is in."""
    where = given or "."
    try:
        top = git("-C", where, "rev-parse", "--show-toplevel").stdout
    except subprocess.CalledProcessError as failure:
        raise Refused(f"{where} is in no git repository") from failure
    return Path(os.fsdecode(top.strip()))


def interpreter(root: Path, given: str | None) -> str:
    """Return `--python`, else `.venv/bin/python` under `root`, or raise `Refused`."""
    chosen = given or str(root / VENV_PYTHON)
    if not Path(chosen).is_file():
        raise Refused(
            f"no interpreter at {chosen}: give --python, the key python of "
            f"mutate.toml, or {root / VENV_PYTHON}"
        )
    return chosen


def tracked_files(root: Path) -> list[str]:
    """Return the paths `git ls-files` lists under the repository top `root`."""
    listed = git("-C", str(root), "ls-files", "-z")
    return [os.fsdecode(path) for path in listed.stdout.split(b"\0") if path]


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
    for name in linked:
        source = root / name
        if source.is_dir() and not (into / name).exists():
            (into / name).parent.mkdir(parents=True, exist_ok=True)
            (into / name).symlink_to(source)


@contextmanager
def linked_modules(copy: Path, root: Path) -> Iterator[None]:
    """Link `root`'s vitest `node_modules` into `copy` for the block, then unlink it."""
    link = copy / VITEST / "node_modules"
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(root / VITEST / "node_modules")
    try:
        yield
    finally:
        link.unlink()


def pytest_args(
    python: str, tests: Sequence[str], everything: bool, every: Sequence[str] = ALL
) -> list[str]:
    """Return the command of one `pytest` run under `python`.

    `everything` runs the folders of `every`, else the files or node ids given.
    """
    chosen = list(every) if everything else list(tests)
    return [python, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *chosen]


def runner_args(runner: str, tests: Sequence[str], python: str) -> list[str]:
    """Return the command of a `pytest` run, or vitest's arguments, for `tests`.

    Vitest matches a filter against the path from its folder, so that is removed.
    e.g. `runner_args("vitest", ["ui/src/a.test.ts"], …)` -> ["src/a.test.ts"]
    """
    if runner == "pytest":
        return pytest_args(python, tests, False)
    return [test.removeprefix(f"{VITEST}/") for test in tests]


def run_tests(
    copy: Path, args: Sequence[str], timeout: float, runner: str = "pytest"
) -> tuple[int | None, str]:
    """Return the runner's `(exit code, output)` in `copy`, the code None on a timeout.

    The runner runs in its own session, and a timeout kills the whole group, so a
    process a test started does not outlive the verdict.
    """
    if runner == "vitest":
        command, where = ["npm", "run", "test", "--", *args], copy / VITEST
    else:
        command, where = list(args), copy
    with subprocess.Popen(
        command,
        cwd=where,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
    ) as process:
        try:
            output, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.communicate()
            return None, ""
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


def try_bytes(
    copy: Path,
    name: str,
    mutated: bytes,
    args: Sequence[str],
    timeout: float,
    runner: str = "pytest",
) -> str:
    """Return the verdict of `name` holding `mutated` in `copy`, then restore it.

    A `.py` file that does not parse is `invalid`, and no test runs. A vitest run
    that fails with no failed test, a file it could not transform, is `invalid` too.
    """
    target = copy / name
    original = target.read_bytes()
    if target.suffix == ".py":
        try:
            ast.parse(mutated)
        except (SyntaxError, ValueError):
            return "invalid"
    target.write_bytes(mutated)
    try:
        code, output = run_tests(copy, args, timeout, runner)
    finally:
        target.write_bytes(original)
    return vitest_verdict(code, output) if runner == "vitest" else verdict(code)


def mutated(text: str, mutant: Mutant) -> str:
    """Return `text` with the span of `mutant` replaced by its new text."""
    return text[: mutant.start] + mutant.new + text[mutant.end :]


def try_mutant(copy: Path, mutant: Mutant, args: Sequence[str], timeout: float) -> str:
    """Return the verdict of `mutant` in `copy`, the file restored after the run.

    The span is applied to the decoded bytes, so no newline is translated.
    """
    text = (copy / mutant.path).read_bytes().decode()
    return try_bytes(copy, mutant.path, mutated(text, mutant).encode(), args, timeout)


def try_edit(copy: Path, edit: Edit, args: Sequence[str], timeout: float) -> str:
    """Return the verdict of `edit` in `copy`, the file restored after the run."""
    original = (copy / edit.path).read_bytes()
    changed = original.replace(edit.find.encode(), edit.replace.encode(), 1)
    return try_bytes(copy, edit.path, changed, args, timeout, edit.runner)


def shown(text: str, mutant: Mutant) -> tuple[str, str]:
    """Return the line the span of `mutant` starts on, before and after its edit."""
    index = mutant.line - 1
    after = mutated(text, mutant).split("\n")[index:] or [""]
    return text.split("\n")[index].strip(), after[0].strip()


def verdict_line(where: str, before: str, after: str, result: str) -> str:
    """Return the line that says what became of the mutant at `where`."""
    return f"{result} {where}: {before} -> {after}"


def report(results: Sequence[tuple[str, str]]) -> None:
    """Print the count of each verdict, then each survivor and each timeout."""
    tally = [sum(result == name for _, result in results) for name in VERDICTS]
    killed, survived, invalid, timeout = tally
    print(
        f"mutate: {killed} killed, {survived} survived, "
        f"{invalid} invalid, {timeout} timeout"
    )
    for where, result in results:
        if result == "survived":
            print(f"survivor {where}")
    for where, result in results:
        if result == "timeout":
            print(f"timeout {where}")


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
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)
    parser.add_argument("--repo", metavar="DIR")
    parser.add_argument("--python", metavar="PATH")
    parser.add_argument("--operators", metavar="NAMES")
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
    copy: Path, args: Sequence[str], timeout: float, runner: str = "pytest"
) -> float:
    """Return the seconds a mutant of `args` may run, or raise `Refused` if red.

    The tests run unmutated in `copy`; the limit is `mutant_timeout` of that run.
    """
    started = time.monotonic()
    code, output = run_tests(copy, args, BASELINE_SECONDS, runner)
    timeout = mutant_timeout(timeout, time.monotonic() - started)
    if code != 0:
        tail = "\n".join(output.splitlines()[-TAIL_LINES:])
        raise Refused(
            f"the tests do not pass unmutated in a copy (exit {code}), "
            "so no mutant is tried; a test that reads the git history or an "
            f"untracked file fails in a copy\n{tail}"
        )
    return timeout


def run_mutants(
    root: Path, mutants: Sequence[Mutant], args: Sequence[str], timeout: float
) -> list[tuple[str, str]]:
    """Return where each mutant is with its verdict, tried alone in a copy of `root`.

    The tests run unmutated first, and a baseline that is not green is a `Refused`.
    A mutant's limit is `timeout`, or a multiple of that baseline's time if more.
    """
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch) / "repo"
        copy_tree(root, copy)
        timeout = baseline_limit(copy, args, timeout)
        results: list[tuple[str, str]] = []
        for mutant in mutants:
            text = (copy / mutant.path).read_bytes().decode()
            result = try_mutant(copy, mutant, args, timeout)
            line = verdict_line(mutant.where(), *shown(text, mutant), result)
            print(line, flush=True)
            results.append((mutant.where(), result))
    return results


def first_line(text: str) -> str:
    """Return the first line of `text`, empty for empty text."""
    return text.split("\n", 1)[0]


def run_edits(
    root: Path, edits: Sequence[Edit], timeout: float, python: str
) -> list[tuple[str, str]]:
    """Return where each edit that is run is with its verdict, tried alone in one copy.

    Each distinct list of tests runs green unmutated first, else a `Refused`; an edit
    with `equivalent` prints its reason and is not run. Why: 0163-mutate design D6.
    """
    if any(e.runner == "vitest" for e in edits):
        if not (root / VITEST / "node_modules").is_dir():
            raise Refused(
                f"a vitest entry needs {VITEST}/node_modules: "
                f"run npm ci --prefix {VITEST}"
            )
        if shutil.which("npm") is None:
            raise Refused("a vitest entry needs npm on PATH")
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch) / "repo"
        copy_tree(root, copy)
        limits: dict[tuple[str, tuple[str, ...]], float] = {}
        lists = dict.fromkeys(
            (e.runner, e.tests) for e in edits if e.equivalent is None
        )
        for runner, tests in lists:
            with linked_modules(copy, root) if runner == "vitest" else nullcontext():
                limits[runner, tests] = baseline_limit(
                    copy, runner_args(runner, tests, python), timeout, runner
                )
        results: list[tuple[str, str]] = []
        for edit in edits:
            where = f"{edit.path}:{edit.line} {edit.finding}"
            if edit.equivalent is not None:
                print(f"equivalent {where}: {edit.equivalent}", flush=True)
                continue
            args = runner_args(edit.runner, edit.tests, python)
            with (
                linked_modules(copy, root) if edit.runner == "vitest" else nullcontext()
            ):
                result = try_edit(copy, edit, args, limits[edit.runner, edit.tests])
            before, after = first_line(edit.find), first_line(edit.replace)
            print(verdict_line(where, before, after, result), flush=True)
            results.append((where, result))
    return results


def main(argv: Sequence[str] | None = None) -> int:
    """Run the mutants named; return the exit status, 0, 1 or 2."""
    try:
        args = parse_args(sys.argv[1:] if argv is None else argv)
        root = repo_root(args.repo)
        python = interpreter(root, args.python)
        if args.edits is not None:
            if args.targets or args.tests or args.everything:
                raise Refused("--edits takes no target, --tests or --all")
            edits = load_edits(root, args.edits)
            results = run_edits(root, edits, args.timeout, python)
        else:
            if not args.targets:
                raise Refused("give a target or --edits")
            if bool(args.tests) == args.everything:
                raise Refused("give one of --tests and --all")
            operators = parse_operators(args.operators)
            mutants = collect(root, args.targets, operators)
            chosen = pytest_args(python, args.tests, args.everything)
            results = run_mutants(root, mutants, chosen, args.timeout)
    except Refused as refusal:
        print(f"mutate: refused: {refusal}", file=sys.stderr)
        return 2
    report(results)
    return 1 if any(result == "survived" for _, result in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
