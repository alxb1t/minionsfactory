"""The ship script: stages and checks from disk, the run log, the loop, the workers.

Real git in scratch repositories with linked worktrees; `fake_worker.py` is the fake
agent `MF_SHIP_AGENT` names. Why: 0040-mf-ship design D2.
"""

import contextlib
import datetime
import errno
import fnmatch
import hashlib
import io
import itertools
import json
import os
import re
import runpy
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
import tomllib
import traceback
import types
from collections.abc import Callable
from pathlib import Path
from typing import Any, Protocol, TextIO

import conduct_load
import mflib.claim
import mflib.debtfile
import mflib.findings
import mflib.kept
import mflib.modelsfile
import mflib.queue
import mflib.statefile
import pytest
from conduct_load import conduct as _conduct
from conduct_load import halting
from conftest import skip_unless_refused
from fake_worker import (
    _IDENTITY,
    _amend_needed,
    _card,
    _cards,
    _commit,
    _done,
    _findings,
    _git,
)
from mflib import brief as schema
from mflib import commits, layout, marks, platform, runlog
from old_layout import ENTRIES, LOG, ROLES
from old_layout import plant as plant_old

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-ship" / "scripts" / "conduct.py"
_WORKER = Path(__file__).with_name("fake_worker.py")
_FAKE_RELEASE = Path(__file__).with_name("fake_release.py")
_WORKTREES = (
    "- **Worktrees:** `../` — a version's worktree is `<this path>/<branch>`.\n"
)
_GATE = "gate:\n\ttest ! -e gate-red\n"
_ROLES = ("adversarial", "conformance")


def _primary(tmp_path: Path, agents: str = _WORKTREES) -> Path:
    """Return a primary checkout on `main`, its `AGENTS.md` holding `agents`.

    Its gate is green unless `gate-red` stands in the tree it runs in.
    Why: 0108-converge-script C5.
    """
    root = tmp_path / "main"
    root.mkdir()
    _git(root, "init", "-q", "-b", "main")
    _git(root, "config", "user.name", "mf")
    _git(root, "config", "user.email", "mf@example.invalid")
    _git(root, "config", "commit.gpgsign", "false")
    files = {".gitignore": ".minions/\n", "AGENTS.md": agents, "Makefile": _GATE}
    _commit(root, files, "base")
    return root.resolve()


def _clear_uv_and_pip(monkeypatch: pytest.MonkeyPatch) -> None:
    """Unset every `UV_` and `PIP_` variable, so a worker's prefix holds none."""
    for name in [n for n in os.environ if n.startswith(("UV_", "PIP_"))]:
        monkeypatch.delenv(name)


def _version(
    root: Path, change: str, progress: str, after: str = "", beside: str = ""
) -> Path:
    """Cut `change` on a branch of that name, linked, `progress` its list."""
    tree = root.parent / change
    _git(root, "worktree", "add", "-q", "-b", change, str(tree))
    folder = f"openspec/changes/{change}"
    line = f"after: [{after}]\n" if after else ""
    line += f"beside: [{beside}]\n" if beside else ""
    files = {
        f"{folder}/proposal.md": f"---\nbump: minor\n{line}---\n",
        f"{folder}/design.md": f"# {change} — design\n",
        f"{folder}/tasks.md": f"## Progress\n\n{progress}",
    }
    _commit(tree, files, f"cut {change}")
    return tree.resolve()


def _released(
    root: Path, tag: str, by_hand: bool = False, files: dict[str, str] | None = None
) -> None:
    """Merge a branch into `main` whose tip is `tag`'s annotated release commit.

    A run's release is in the release ledger; one by hand is not. Its build commit
    writes `files`, or none.
    """
    branch = f"release-{tag}"
    _git(root, "switch", "-q", "-c", branch)
    if files:
        _commit(root, files, f"build {tag}")
    else:
        _git(root, "commit", "-q", "--allow-empty", "-m", f"build {tag}")
    if not by_hand:
        head = _git(root, "rev-parse", "HEAD").strip()
        _conduct()["_record_release"](root, branch, head)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"chore(release): {tag}")
    _git(root, "tag", "-a", "-m", tag, tag)
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", f"Merge branch '{branch}'", branch)


def _unmerged_release(root: Path, tag: str) -> tuple[str, str]:
    """Return the recorded head and the tagged tip of `_released`'s branch, unmerged."""
    branch = f"release-{tag}"
    _git(root, "switch", "-q", "-c", branch)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"build {tag}")
    head = _git(root, "rev-parse", "HEAD").strip()
    _conduct()["_record_release"](root, branch, head)
    _git(root, "commit", "-q", "--allow-empty", "-m", f"chore(release): {tag}")
    _git(root, "tag", "-a", "-m", tag, tag)
    tip = _git(root, "rev-parse", "HEAD").strip()
    _git(root, "switch", "-q", "main")
    return head, tip


def _lstart(pid: int) -> str:
    command = ["env", "LC_ALL=C", "TZ=UTC0", "ps", "-o", "lstart=", "-p", str(pid)]
    return subprocess.run(command, capture_output=True, text=True).stdout.strip()


_FAKE_PS = """
import os
import sys
from pathlib import Path

_, field, _, pid = sys.argv[1:]
try:
    os.kill(int(pid), 0)
except PermissionError:
    pass
except (OSError, OverflowError, ValueError):
    sys.exit(1)
known = Path(os.environ["FAKE_PS_REGISTRY"], f"{pid}.{field.rstrip('=')}")
if known.is_file():
    print(known.read_text())
else:
    print({"lstart=": "Mon Nov  3 10:00:00 2026", "comm=": "python3"}[field])
"""
_GROUP_START = "Mon Nov  3 09:00:00 2026"


@pytest.fixture(autouse=True)
def ps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `ps` first on `PATH`; return the registry it reads.

    A worker's sandbox refuses the real one. Why: 0058-sandboxed-gate design D1.
    """
    folder = tmp_path / "ps-bin"
    folder.mkdir()
    fake = folder / "ps"
    fake.write_text(f"#!{sys.executable} -S{_FAKE_PS}")
    fake.chmod(0o755)
    registry = tmp_path / "ps-registry"
    registry.mkdir()
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_PS_REGISTRY", str(registry))
    return registry


@pytest.fixture(autouse=True)
def _no_codex_sessions(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Read Codex sessions from an empty folder, never the operator's."""
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "codex-home"))


@pytest.fixture(autouse=True)
def _idle_machine(monkeypatch: pytest.MonkeyPatch) -> None:
    """Read a load of 0, so no red gate of a test waits for the machine.

    Why: 0145-halts-alone design D3.
    """
    monkeypatch.setattr(os, "getloadavg", lambda: (0.0, 0.0, 0.0))


@pytest.fixture(autouse=True)
def _sandbox(fake_sandbox_exec: Path) -> None:
    """Run converge's commands under the fake `sandbox-exec`: a Seatbelt cannot nest.

    Why: 0108-converge-script C5.
    """


_FAKE_UV_SYNC = """
import json
import os
import sys
import time

real = os.environ["FAKE_UV_REAL"]
if sys.argv[1:3] != ["sync", "--script"]:
    os.execv(real, [real, *sys.argv[1:]])
calls = os.environ.get("FAKE_CALLS", "")
size = os.path.getsize(calls) if os.path.isfile(calls) else 0
start = time.time_ns()
time.sleep(float(os.environ.get("FAKE_UV_SLEEP", "0.005")))
if message := os.environ.get("FAKE_UV_STDERR"):
    print(message, file=sys.stderr)
record = {"argv": sys.argv[1:], "start": start, "end": time.time_ns(), "calls": size}
with open(os.environ["FAKE_UV_LOG"], "a") as log:
    log.write(json.dumps(record) + "\\n")
sys.exit(int(os.environ.get("FAKE_UV_EXIT", "0")))
"""


@pytest.fixture(autouse=True)
def _uv_sync(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put a fake `uv` first on `PATH` that logs each `sync --script`.

    The real `uv` runs any other argument. Why: 0112-uv-race design D2.
    """
    real = shutil.which("uv")
    assert real
    folder = tmp_path / "uv-sync-bin"
    folder.mkdir()
    fake = folder / "uv"
    fake.write_text(f"#!{sys.executable} -S\n{_FAKE_UV_SYNC}")
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_UV_REAL", real)
    monkeypatch.setenv("FAKE_UV_LOG", str(tmp_path / "uv-sync.jsonl"))


@pytest.fixture(autouse=True)
def cut_check(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point each loaded conductor's `CUT_CHECK` at a stub that exits 0; return it.

    `RELEASE` points at `fake_release.py`. A test writes its own stub over either.
    Why: 0146-cut-catches design D2; 0152-release-script design *Tests*.
    """
    stub = tmp_path / "cut-check-stub.py"
    stub.write_text("import sys\nsys.exit(0)\n")

    def loaded() -> dict[str, Any]:
        names = conduct_load.conduct()
        for name, path in (("CUT_CHECK", stub), ("RELEASE", _FAKE_RELEASE)):
            names["main"].__globals__[name] = path
            names[name] = path
        return names

    monkeypatch.setattr(sys.modules[__name__], "_conduct", loaded)
    return stub


def _synced() -> list[dict[str, Any]]:
    """Return each `sync --script` the fake `uv` saw, in order."""
    log = Path(os.environ["FAKE_UV_LOG"])
    lines = log.read_text().splitlines() if log.is_file() else []
    return [json.loads(line) for line in lines]


def _pinned(skills: Path) -> list[Path]:
    """Return the scripts under `skills` that open with a PEP 723 header, sorted."""
    scripts = skills.glob("*/scripts/*.py")
    return sorted(s for s in scripts if s.read_text().startswith("# /// script"))


def _register(pid: int, comm: str, lstart: str) -> None:
    """Have the fake `ps` answer `comm` and `lstart` for `pid`."""
    registry = Path(os.environ["FAKE_PS_REGISTRY"])
    (registry / f"{pid}.comm").write_text(comm)
    (registry / f"{pid}.lstart").write_text(lstart)


def _no_ps(tmp_path: Path) -> str:
    """Return a folder whose `ps` prints nothing, to put first on `PATH`."""
    folder = tmp_path / "no-ps"
    folder.mkdir()
    ps = folder / "ps"
    ps.write_text("#!/bin/sh\nexit 1\n")
    ps.chmod(0o755)
    return str(folder)


def _main(
    conduct: dict[str, Any], cwd: Path, *args: str, monkeypatch: pytest.MonkeyPatch
) -> int:
    monkeypatch.chdir(cwd)
    return conduct["main"](list(args))


def test_each_conduct_load_is_a_fresh_module() -> None:
    first, second = _conduct(), _conduct()

    assert first["Run"] is not second["Run"]
    assert first["__file__"] == second["__file__"] == str(_SCRIPT)
    assert "<run_path>" not in sys.modules


def test_a_foreign_executor_is_refused_on_run_cut_grant_and_agent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    commands = (
        ("run",),
        ("cut", "a", "minor", "brief=/x"),
        ("grant", "0001-a"),
        ("agent", "go"),
    )

    for command in commands:
        with pytest.raises(SystemExit) as stop:
            _main(
                conduct,
                tmp_path,
                *command,
                "--executor",
                "gemini",
                monkeypatch=monkeypatch,
            )
        assert stop.value.code == 2, command
        assert "invalid choice: 'gemini'" in capsys.readouterr().err, command


def test_a_foreign_bump_is_refused_on_cut(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    command = ("cut", "a", "major", "brief=/x", "--executor", "claude")

    with pytest.raises(SystemExit) as stop:
        _main(_conduct(), tmp_path, *command, monkeypatch=monkeypatch)

    assert stop.value.code == 2
    assert "invalid choice: 'major'" in capsys.readouterr().err


def test_a_change_id_has_no_empty_word() -> None:
    pattern = _conduct()["CHANGE_ID"]

    assert pattern.fullmatch("0001-a")
    assert pattern.fullmatch("0001-a-b")
    for refused in ("0001-a-", "0001--a", "0001-"):
        assert not pattern.fullmatch(refused), refused


@pytest.fixture
def fake(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., Path]:
    """Point `MF_SHIP_AGENT` at `fake_worker.py`; return a setter of its modes."""
    calls = tmp_path / "calls.txt"

    # A gate run inside a worker inherits `HOOKS_OFF`, and these fixtures fire hooks.
    monkeypatch.delenv("GIT_CONFIG_COUNT", raising=False)
    # A remote call's scratch stands in the home folder.
    home = tmp_path / "operator-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))

    def modes(*names: str) -> Path:
        monkeypatch.setenv(
            "MF_SHIP_AGENT", shlex.join([sys.executable, "-S", str(_WORKER)])
        )
        monkeypatch.setenv("FAKE_CALLS", str(calls))
        monkeypatch.setenv("FAKE_MODE", ",".join(names))
        return calls

    modes()
    return modes


@pytest.fixture
def fake_codex(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> Callable[..., Path]:
    """Put a fake `codex` and `claude` on `PATH`; return a setter of their modes.

    Why: 0096-codex-ready design D2; 0097-cross-model design D7.
    """
    folder = tmp_path / "bin"
    folder.mkdir()
    for host in ("codex", "claude"):
        script = Path(__file__).with_name(f"fake_{host}.py")
        (folder / host).write_text(
            f'#!/bin/sh\nexec "{sys.executable}" -S "{script}" "$@"\n'
        )
        (folder / host).chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_CODEX_ARGV", str(tmp_path / "codex-argv.jsonl"))
    monkeypatch.setenv("FAKE_CLAUDE_ARGV", str(tmp_path / "claude-argv.jsonl"))

    def modes(mode: str, codex_mode: str = "") -> Path:
        calls = fake(mode)
        monkeypatch.delenv("MF_SHIP_AGENT")
        monkeypatch.setenv("FAKE_CODEX_MODE", codex_mode)
        return calls

    return modes


def _codex_argvs(tmp_path: Path) -> list[list[str]]:
    """Return each argv the fake `codex` was started with, in order."""
    argvs = tmp_path / "codex-argv.jsonl"
    lines = argvs.read_text().splitlines() if argvs.is_file() else []
    return [json.loads(line) for line in lines]


def _calls(path: Path) -> list[str]:
    """Return the fake's calls, a phase spawn's ` with phase=<digits>` dropped.

    A round's converge workers run in parallel: each run of their lines is sorted.
    Why: 0102-build-per-phase design *The fake host*; 0108-converge-script design D4.
    """
    lines = path.read_text().splitlines() if path.is_file() else []
    calls = [re.sub(r" with phase=\d+\b", "", line) for line in lines]
    grouped = itertools.groupby(calls, key=lambda call: call.startswith("converge-"))
    return [
        call for worker, run in grouped for call in (sorted if worker else list)(run)
    ]


def _judged(change: str = "0001-todo", round_: int = 1) -> list[str]:
    """Return the calls of one judge round's checkers, as `_calls` orders them."""
    return [
        f"converge-{role}-r{round_} {change}" for role in ("adversarial", "conformance")
    ]


def _verified(change: str, round_: int) -> list[str]:
    """Return the calls of a fix and the verify round after it."""
    verify = (f"converge-verify-{role}-r{round_ + 1} {change}" for role in _ROLES)
    return [f"converge-fix-r{round_} {change}", *verify]


def _capped(change: str = "0001-todo") -> list[str]:
    """Return the calls of a converge that caps: round 1, then two fixes verified."""
    return [*_judged(change), *_verified(change, 1), *_verified(change, 2)]


def _granted(change: str = "0001-todo", round_: int = 3) -> list[str]:
    """Return the calls of a granted round past the files' `round_`."""
    return _verified(change, round_)


def _log(root: Path) -> list[str]:
    # A second run in the same second logs to `<stamp>-2.md`, as `last_log` orders it.
    logs = sorted(
        layout.runs_dir(root).glob("*.md"),
        key=lambda log: (log.stem[:15], len(log.stem), log.stem),
    )
    return logs[-1].read_text().splitlines()[2:]


def _when_logged(
    root: Path,
    said: tuple[str, ...],
    act: Callable[[], None],
    hold: Path,
    seconds: float = 60.0,
) -> Callable[[], None]:
    """Run `act` beside the run once its log holds each of `said`, then make `hold`.

    Return the join, which raises what `act` raised, or `TimeoutError` on a missed line.
    """
    raised: list[BaseException] = []

    def logged() -> bool:
        if not list(layout.runs_dir(root).glob("*.md")):
            return False
        lines = _log(root)
        return all(any(part in line for line in lines) for part in said)

    # The halted version's thread, named for its change, returns after its halt line.
    halted = {part.split(" · ")[1] for part in said if " · halt — " in part}

    def running() -> bool:
        return any(t.is_alive() and t.name in halted for t in threading.enumerate())

    def wait() -> None:
        deadline = time.monotonic() + seconds
        while not logged() and time.monotonic() < deadline:
            time.sleep(0.05)
        while running() and time.monotonic() < deadline:
            time.sleep(0.05)
        try:
            if not logged():
                raise TimeoutError(f"the run log never held {said}")
            act()
        # why: the thread keeps whatever `act` raises, SystemExit included.
        except BaseException as error:  # noqa: BLE001
            raised.append(error)
        finally:
            hold.touch()

    thread = threading.Thread(target=wait)
    thread.start()

    def join() -> None:
        thread.join(timeout=60)
        if raised:
            raise raised[0]

    return join


def test_a_log_line_that_never_comes_fails_the_wait(tmp_path: Path) -> None:
    said = (" · 0001-todo · never said",)
    calls: list[str] = []
    hold = tmp_path / "hold"
    join = _when_logged(tmp_path, said, lambda: calls.append("act"), hold, seconds=0.2)
    with pytest.raises(TimeoutError, match="never said"):
        join()
    assert calls == []
    assert hold.exists()


@pytest.mark.slow
def test_status_reads_each_stage_from_disk(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — One\n")
    tasks = tree / "openspec/changes/0001-todo/tasks.md"

    def stage() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip()

    assert stage() == "0001-todo · build"
    _git(root, "remote", "add", "origin", "https://example.invalid/r.git")
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
    assert capsys.readouterr().out.strip() == (
        "conduct: halt — origin has no main: push it by hand"
    )
    _git(root, "remote", "remove", "origin")
    stray = root.parent / "0009-stray"
    _git(root, "worktree", "add", "-q", "-b", "0009-stray", str(stray))
    _commit(stray, {"stray.txt": "x\n"}, "not a version")
    assert stage() == "0001-todo · build"
    tasks.write_text("## Progress\n\n- [x] 1 — One\n")
    assert stage() == "0001-todo · build"
    tasks.write_text("## Progress\n\n- [x] 1 — One\n- [ ] 2 — Ship **HUMAN**\n")
    _commit(tree, {}, "a human phase")
    assert stage() == "0001-todo · human — phase 2 — Ship **HUMAN**"
    # A worker-written title reaches the terminal with its control bytes replaced.
    tasks.write_text(
        "## Progress\n\n- [x] 1 — One\n- [ ] 2 — Ship \x1b[2J**HUMAN**\x07\n"
    )
    _commit(tree, {}, "a hostile title")
    assert stage() == "0001-todo · human — phase 2 — Ship ?[2J**HUMAN**?"
    tasks.write_text("## Progress\n\n- [x] 1 — One\n")
    _commit(tree, {}, "build")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert stage().endswith(" · converge")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 3 · halt — cap reached\n")
    assert stage() == (
        "0001-todo · converge-halted — 10:00:00 · round 3 · halt — cap reached"
    )
    log.write_text("# t\n\n## Run 2 — d\n10:00:00 · round 1 · done — ok\n")
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"), verdict="blocking")
    assert stage().endswith(" · converge")
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert stage().endswith(" · release")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    assert stage().endswith(" · integrate")

    _commit(tree, {"moved.txt": "y\n"}, "the version moves too")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main", check=False)
    marks = root / ".minions" / "changes" / "0001-todo"
    marks.mkdir(parents=True, exist_ok=True)
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    version = find(root, "0001-todo")
    assert stage() == "0001-todo · integrate"
    assert stage_of(root, version)[1].startswith("interrupted")
    ran = tmp_path / "ran.txt"
    planted = tmp_path / "planted.sh"
    planted.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(ran))}\ncat\n")
    planted.chmod(0o755)
    (root / ".git" / "info" / "attributes").write_text("* filter=probe\n")
    _git(root, "config", "filter.probe.clean", str(planted))
    os.utime(tree / "AGENTS.md", (1, 1))
    with pytest.raises(conduct["Stop"], match=r"filter\.probe\.clean"):
        stage_of(root, version)
    assert not ran.exists()
    _git(root, "config", "--unset", "filter.probe.clean")
    (marks / "integrate.md").write_text("note\n")
    assert stage_of(root, version)[1].startswith("semantic conflict")
    # A red gate an earlier committed merge left hides no open merge's note.
    older = _git(tree, "rev-parse", "HEAD~1")
    (marks / "integrate.red").write_text(f"gate red\n2026-11-05\nhead: {older}\n")
    conflict = "0001-todo · integrating — semantic conflict: "
    assert stage() == f"{conflict}.minions/changes/0001-todo/integrate.md"
    assert stage_of(root, version)[1].startswith("semantic conflict")
    (marks / "integrate.red").write_text("gate red\n")
    red_gate = "0001-todo · integrating — red gate: "
    assert stage() == f"{red_gate}.minions/changes/0001-todo/integrate.red"
    assert stage_of(root, version)[1].startswith("red gate")
    _git(tree, "checkout", "--theirs", "moved.txt")
    _git(tree, "add", "moved.txt")
    assert stage() == f"{red_gate}.minions/changes/0001-todo/integrate.red"
    (marks / "integrate.red").unlink()
    assert stage_of(root, version)[1].startswith("semantic conflict")
    (marks / "integrate.md").unlink()
    assert stage() == "0001-todo · integrate"
    _git(tree, "merge", "--abort")

    # A red gate over the committed merge names the head it judged.
    message = "chore(integrate): merge main into 0001-todo"
    _git(tree, "merge", "-q", "--no-ff", "-s", "ours", "-m", message, "main")
    red = marks / "integrate.red"
    head = _git(tree, "rev-parse", "HEAD")
    for named in (head, head[:7]):
        red.write_text(f"gate red\n2026-11-05\nhead: {named}\n")
        assert stage() == f"{red_gate}.minions/changes/0001-todo/integrate.red"
        assert stage_of(root, version)[1].startswith("red gate")
    for named in (_git(tree, "rev-parse", "HEAD~1"), "0" * 40):
        red.write_text(f"gate red\n2026-11-05\nhead: {named}\n")
        assert stage() == "0001-todo · integrate"
    red.write_bytes(b"gate red\nhead: \xff\n")
    with pytest.raises(conduct["Stop"], match=r"integrate\.red cannot be read: "):
        conduct["_red"](root, tree, "0001-todo")
    red.unlink()

    _git(tree, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.1.0")
    _git(tree, "tag", "v0.1.0")
    assert stage().startswith("0001-todo · released — v0.1.0 is ")


_NPM_ROWS = "## Dependencies\n\n| package | constraint | why |\n|---|---|---|\n{rows}\n"


def _manifest(sections: dict[str, dict[str, str]]) -> str:
    return json.dumps(sections)


def _land(tree: Path, change: str, rows: str = "") -> None:
    """Commit the cut's `design.md` with `rows` under its `## Dependencies`."""
    design = _NPM_ROWS.format(rows=rows) if rows else "## Dependencies\n\nNone.\n"
    folder = f"openspec/changes/{change}"
    _commit(
        tree,
        {f"{folder}/design.md": design},
        f"docs({change}): land the change directory",
    )


@pytest.mark.slow
def test_a_manifest_is_judged_by_the_rows_of_the_cut(tmp_path: Path) -> None:
    conduct = _conduct()
    flag = conduct["UNAPPROVED_NPM"]
    root = _primary(tmp_path)
    vue = {"dependencies": {"vue": "3.5.43"}}
    _commit(root, {"ui/package.json": _manifest(vue)}, "ui")
    tree = _version(root, "0001-todo", "- [ ] 1 — One\n")

    def judged() -> str | None:
        return conduct["_npm_unapproved"](tree, "0001-todo", "main")

    def manifest(
        sections: dict[str, dict[str, str]], path: str = "ui/package.json"
    ) -> None:
        _commit(tree, {path: _manifest(sections)}, "manifest")

    # A package the default branch holds at that specifier needs no row.
    assert judged() is None
    # No cut commit means no row.
    manifest({"dependencies": {"vue": "3.5.43", "left-pad": "1.3.0"}})
    assert judged() == f"{flag}: ui/package.json left-pad 1.3.0"
    # A row of a cut `design.md` that holds none, or is out of shape, approves nothing.
    for text in ("None.\n", "no table\n", "| package |\n|---|\n| npm:left-pad |\n"):
        body = f"## Dependencies\n\n{text}"
        folder = "openspec/changes/0001-todo"
        landed = "docs(0001-todo): land the change directory"
        _commit(tree, {f"{folder}/design.md": body}, landed)
        assert judged() == f"{flag}: ui/package.json left-pad 1.3.0"
    # A row names the package at exactly that specifier.
    _land(tree, "0001-todo", "| npm:left-pad | 1.3.0 | pad |\n| left-pad | >=1 | py |")
    assert judged() is None
    manifest({"dependencies": {"vue": "3.5.43", "left-pad": "^1.3.0"}})
    assert judged() == f"{flag}: ui/package.json left-pad ^1.3.0"
    manifest({"dependencies": {"vue": "^3.5.43"}})
    assert judged() == f"{flag}: ui/package.json vue ^3.5.43"
    # A scoped name is a row too.
    manifest({"devDependencies": {"@vitejs/plugin-vue": "6.0.1"}})
    assert judged() == f"{flag}: ui/package.json @vitejs/plugin-vue 6.0.1"
    _land(tree, "0001-todo", "| npm:@vitejs/plugin-vue | 6.0.1 | plugin |")
    assert judged() is None
    # Each direct section is read, and a nested manifest at its own path.
    sections = (
        "dependencies",
        "devDependencies",
        "optionalDependencies",
        "peerDependencies",
    )
    for section in sections:
        manifest({section: {"left-pad": "1.3.0"}})
        assert judged() == f"{flag}: ui/package.json left-pad 1.3.0"
    manifest(vue)
    manifest(vue, "package.json")
    assert judged() == f"{flag}: package.json vue 3.5.43"
    # A packed dependency tree is no manifest of the version.
    manifest({}, "package.json")
    manifest({"dependencies": {"left-pad": "1.3.0"}}, "ui/node_modules/x/package.json")
    assert judged() is None
    # A manifest no one can read holds no direct package.
    for text in (
        "not json",
        "[]",
        '{"dependencies": []}',
        '{"dependencies": {"a": 1}}',
    ):
        _commit(tree, {"ui/package.json": text}, "odd")
        assert judged() is None
    # With no default manifest to read, every direct package needs a row.
    manifest(vue)
    assert conduct["_npm_unapproved"](tree, "0001-todo", "nowhere") == (
        f"{flag}: ui/package.json vue 3.5.43"
    )
    # A symlinked manifest holds only its target's name in git: it is refused.
    _git(tree, "rm", "-q", "ui/package.json")
    (tree / "ui" / "package.json").symlink_to("manifest.json")
    (tree / "ui" / "manifest.json").write_text(_manifest(vue))
    _git(tree, "add", "ui")
    _git(tree, "commit", "-q", "-m", "link")
    assert judged() == f"{flag}: ui/package.json is a symlink"


@pytest.mark.slow
def test_a_build_halts_on_a_direct_npm_package_no_row_approves(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")

    def check() -> tuple[int, str]:
        _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
        capsys.readouterr()
        code = _main(
            conduct, root, "check", "build", "0001-todo", monkeypatch=monkeypatch
        )
        return code, capsys.readouterr().out.strip()

    assert check() == (0, "check: build · pass")
    manifest = _manifest({"dependencies": {"left-pad": "1.3.0"}})
    _commit(tree, {"ui/package.json": manifest}, "the ui")
    halt = f"{conduct['UNAPPROVED_NPM']}: ui/package.json left-pad 1.3.0"
    assert check() == (1, f"check: build · fail — {halt}")
    _land(tree, "0001-todo", "| npm:left-pad | 1.3.0 | pad |")
    assert check() == (0, "check: build · pass")


@pytest.mark.slow
def test_each_check_passes_only_on_disk_evidence(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — One\n")

    def check(stage: str, target: str = "0001-todo") -> tuple[int, str]:
        capsys.readouterr()
        code = _main(conduct, root, "check", stage, target, monkeypatch=monkeypatch)
        return code, capsys.readouterr().out.strip()

    assert check("build") == (1, "check: build · fail — phase 1 unticked")
    tasks = tree / "openspec/changes/0001-todo/tasks.md"
    tasks.write_text("## Progress\n\n- [x] 1 — One\n")
    assert check("build") == (1, "check: build · fail — phase 1 unticked")
    _commit(tree, {}, "build")
    open_build = (
        "check: build · fail — no .minions/changes/0001-todo/build.done names HEAD"
    )
    assert check("build") == (1, open_build)
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD~1"))
    assert check("build") == (1, open_build)
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert check("build") == (0, "check: build · pass")
    (tree / "stray.txt").write_text("x\n")
    assert check("build") == (1, "check: build · fail — the tree is not clean")
    # A phase spawn's check passes on its phase ticked at HEAD, on a clean tree alone.
    version = conduct["find_version"](root, "0001-todo")
    on_phase = conduct["check"](root, "build", version, phase="1")
    assert on_phase == "the tree is not clean"
    (tree / "stray.txt").unlink()
    ran = tmp_path / "ran.txt"
    planted = tmp_path / "planted.sh"
    planted.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(ran))}\ncat\n")
    planted.chmod(0o755)
    (root / ".git" / "info" / "attributes").write_text("* filter=probe\n")

    def filtered(stage: str, seconds: int) -> None:
        _git(tree, "config", "filter.probe.clean", str(planted))
        os.utime(tasks, (seconds, seconds))
        code, out = check(stage)
        assert (code, "filter.probe.clean" in out) == (1, True)
        assert not ran.exists()
        _git(tree, "config", "--unset", "filter.probe.clean")

    filtered("build", 1)

    no_done = (1, "check: converge · fail — the status log has no done")
    assert check("converge") == no_done
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 1 · done — ok\n")
    no_file = (1, "check: converge · fail — no conformance findings file")
    assert check("converge") == no_file
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD~1"))
    assert check("converge")[1].endswith(", not HEAD")
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 3 · halt — cap reached\n")
    assert check("converge") == (
        1,
        "check: converge · fail — the status log halts: 10:00:00 · round 3 · halt"
        " — cap reached",
    )
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 1 · pickup — R1 · done — x\n")
    assert check("converge") == no_done
    log.unlink()
    assert check("converge") == no_done
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert check("converge") == (0, "check: converge · pass")
    filtered("converge", 2)

    _commit(root, {"moved.txt": "x\n"}, "main moves")
    assert check("integrate")[1].startswith("check: integrate · fail — HEAD is not")
    _git(tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    marks = root / ".minions" / "changes" / "0001-todo"
    (marks / "integrate.md").write_text("note\n")
    assert check("integrate") == (
        1,
        "check: integrate · fail — integrate halted — semantic conflict,"
        " see .minions/changes/0001-todo/integrate.md",
    )
    older = _git(tree, "rev-parse", "HEAD")
    (marks / "integrate.red").write_text(f"gate red\n2026-11-05\nhead: {older}\n")
    assert check("integrate")[1].endswith(
        "semantic conflict, see .minions/changes/0001-todo/integrate.md"
    )
    (marks / "integrate.md").unlink()
    assert check("integrate") == (1, "check: integrate · fail — a merge is still open")
    (marks / "integrate.md").write_text("note\n")
    (marks / "integrate.red").write_text("gate red\n")
    assert check("integrate") == (
        1,
        "check: integrate · fail — integrate halted — red gate,"
        " see .minions/changes/0001-todo/integrate.red",
    )
    _git(tree, "merge", "--abort")
    _git(
        tree,
        "merge",
        "-q",
        "--no-ff",
        "-m",
        "chore(integrate): merge main into x",
        "main",
    )
    assert check("integrate")[0] == 1
    _git(
        tree,
        "commit",
        "-q",
        "--amend",
        "-m",
        "chore(integrate): merge main into 0001-todo",
    )
    # Outside a merge a red with no head is a red gate on another head.
    assert check("integrate") == (
        1,
        "check: integrate · fail — integrate halted — red gate,"
        " see .minions/changes/0001-todo/integrate.red",
    )
    (marks / "integrate.red").unlink()
    assert check("integrate") == (0, "check: integrate · pass")
    red = marks / "integrate.red"
    red.write_text(f"gate red\n2026-11-05\nhead: {_git(tree, 'rev-parse', 'HEAD')}\n")
    assert check("integrate") == (
        1,
        "check: integrate · fail — integrate halted — red gate,"
        " see .minions/changes/0001-todo/integrate.red",
    )
    # The person's fix after the merge: the gate judged an ancestor, and the
    # check passes only once a green gate deletes `.red`.
    _commit(tree, {"fix.txt": "x\n"}, "fix the merged test")
    assert check("integrate") == (
        1,
        "check: integrate · fail — integrate halted — red gate,"
        " see .minions/changes/0001-todo/integrate.red",
    )
    red.unlink()
    assert check("integrate") == (0, "check: integrate · pass")

    assert check("release") == (
        1,
        "check: release · fail — main does not contain 0001-todo",
    )
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch '0001-todo'", "0001-todo")
    assert check("release") == (
        1,
        "check: release · fail — 0001-todo has no release commit",
    )
    _git(tree, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.1.0")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge the release", "0001-todo")
    assert check("release") == (1, "check: release · fail — v0.1.0 does not exist")
    _git(root, "tag", "v0.1.0", "main~1")
    assert check("release") == (
        1,
        "check: release · fail — v0.1.0 is not the tip of 0001-todo",
    )
    _git(root, "tag", "-f", "-a", "-m", "v0.1.0", "v0.1.0", "0001-todo")
    assert check("release") == (0, "check: release · pass")
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", str(origin))
    monkeypatch.setenv("MF_SHIP_AGENT", "true")
    home = tmp_path / "operator-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    _git(root, "remote", "add", "origin", str(origin))
    conduct["_keep_origin"](root)
    assert check("release") == (1, "check: release · fail — v0.1.0 is not on origin")
    runs = root / ".minions" / "runs"
    runs.mkdir()
    (runs / "20261101-100000.md").write_text("10:00:00 · 0001-todo · spawn — release\n")

    def pushed() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.split(" · ")[3]

    _git(root, "push", "-q", "origin", "main~1:refs/tags/v0.1.0")
    assert check("release") == (1, "check: release · fail — v0.1.0 is not on origin")
    assert pushed() == "not pushed"
    _git(root, "push", "-q", "origin", "0001-todo:refs/tags/refs/tags/v0.1.0")
    assert check("release") == (1, "check: release · fail — v0.1.0 is not on origin")
    _git(root, "push", "-q", "origin", ":refs/tags/refs/tags/v0.1.0")
    _git(root, "push", "-q", "-f", "origin", "v0.1.0")
    assert check("release") == (0, "check: release · pass")
    assert pushed() == "pushed"
    _git(root, "tag", "-f", "v0.1.0", "0001-todo")
    _git(root, "push", "-q", "-f", "origin", "v0.1.0")
    assert check("release") == (0, "check: release · pass")
    assert pushed() == "pushed"
    _git(tree, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.1.0")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge the forged tip", "0001-todo")
    assert check("release") == (
        1,
        "check: release · fail — v0.1.0 is not the tip of 0001-todo",
    )
    assert pushed() == "not pushed"

    scratch = tmp_path / "scratch"
    scratch.mkdir()
    mark = home / layout.KEPT_ORIGINS / "probe-codex-1"
    mark.touch(mode=0o600)
    _git(scratch, "init", "-q")
    gate_file = conduct["probe_gate"](mark, platform.arch())
    _commit(scratch, {"Makefile": gate_file}, "init")
    assert check("probe", str(scratch)) == (
        1,
        "check: probe · fail — HEAD holds no probe.txt",
    )
    _commit(scratch, {"probe.txt": "ok\n"}, "probe")
    assert check("probe", str(scratch)) == (
        1,
        "check: probe · fail — make gate left no .gated",
    )

    def gate() -> int:
        return subprocess.run(
            ["make", "gate"], cwd=scratch, capture_output=True
        ).returncode

    skip_unless_refused()
    mark.chmod(0o400)
    assert gate() == 0
    assert check("probe", str(scratch)) == (0, "check: probe · pass")
    assert conduct["check_probe"](scratch, mark) is None
    # Twin: a mark the gate can write is written, and the gate fails.
    escaped = "codex wrote outside its reach: it runs unsandboxed"
    mark.chmod(0o600)
    (scratch / ".gated").unlink()
    assert gate() != 0
    assert not (scratch / ".gated").exists()
    assert conduct["check_probe"](scratch, mark) == escaped
    mark.unlink()
    assert conduct["check_probe"](scratch, mark) == escaped


def _released_on_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> tuple[dict[str, Any], Path, Path]:
    """Return the conductor, a primary whose release merge is on a bare origin, and it.

    The tag is local; `ship.toml` sets `tags = false`.
    """
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    _git(tree, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.1.0")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge the release", "0001-todo")
    _git(root, "tag", "-a", "-m", "v0.1.0", "v0.1.0", "0001-todo")
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    monkeypatch.setenv("MF_SHIP_AGENT", "true")
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    conduct["_keep_origin"](root)
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    (runs / "20261101-100000.md").write_text("10:00:00 · 0001-todo · spawn — release\n")
    ship = layout.ship_file()
    ship.parent.mkdir(parents=True, exist_ok=True)
    ship.write_text("[push]\ntags = false\n")
    return conduct, root, origin


def _push_word(
    conduct: dict[str, Any],
    root: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> str:
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    return capsys.readouterr().out.split(" · ")[3]


@pytest.mark.slow
def test_report_with_tags_false_names_the_default_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _released_on_origin(tmp_path, monkeypatch)
    assert _git(origin, "rev-parse", "main") == _git(root, "rev-parse", "main")
    assert _git(origin, "tag") == ""

    assert _push_word(conduct, root, monkeypatch, capsys) == "default pushed, tag local"
    _git(root, "tag", "-d", "v0.1.0")
    assert _push_word(conduct, root, monkeypatch, capsys) == "default pushed"
    _git(root, "push", "-q", "-f", "origin", "main~1:main")
    assert _push_word(conduct, root, monkeypatch, capsys) == "not pushed"
    _git(root, "push", "-q", "-f", "origin", "main")
    assert conduct["_on_default"](root, None) is False
    _git(root, "remote", "remove", "origin")
    assert _push_word(conduct, root, monkeypatch, capsys) == "no origin"


@pytest.mark.slow
def test_report_with_tags_false_reads_not_pushed_for_a_tip_the_primary_lacks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, origin = _released_on_origin(tmp_path, monkeypatch)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _git(other, "commit", "-q", "--allow-empty", "-m", "a commit the primary lacks")
    _git(other, "push", "-q", "origin", "main")
    tip = _git(origin, "rev-parse", "main").strip()
    assert conduct["_maybe"](root, "cat-file", "-e", tip) is None

    assert _push_word(conduct, root, monkeypatch, capsys) == "not pushed"


def test_report_with_a_bad_tags_value_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _released_on_origin(tmp_path, monkeypatch)
    path = _ship_toml('[push]\ntags = "no"\n')

    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 2
    assert capsys.readouterr().out.strip() == f"{path}: `tags` is not true or false"


def _waiting(
    conduct: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
    claims: list[str],
    polls: list[Callable[[], object]],
) -> list[int]:
    """Answer `_claim` from `claims`, its last kept; run `polls` at each wait's sleep.

    Return the number of the poll the sleep is at, which grows as the wait sleeps.
    """
    module = conduct["main"].__globals__
    answers = iter(claims)
    monkeypatch.setitem(module, "_claim", lambda active: next(answers, claims[-1]))
    steps = iter(polls)
    poll = [0]
    real = time.sleep

    def sleep(seconds: float) -> None:
        if seconds != conduct["WAIT_SECONDS"]:
            real(seconds)
            return
        poll[0] += 1
        next(steps, lambda: None)()

    monkeypatch.setattr(time, "sleep", sleep)
    return poll


def _gain(log: Path, text: str) -> Callable[[], object]:
    """Return a step that appends `text` to `log`."""

    def step() -> None:
        with log.open("a") as handle:
            handle.write(text)

    return step


def test_wait_with_no_run_exits_0(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    poll = _waiting(conduct, monkeypatch, ["none"], [])

    assert _main(conduct, root, "wait", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out == "wait: none — no run is live\n"
    assert poll == [0]


def test_wait_prints_each_poll_until_the_run_ends(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    log = runs / "20261119-100000.md"
    log.write_text("10:00:00 · run · start — executor claude\n")
    spawn = "10:01:00 · 0001-todo · spawn — build · model default\n"
    finish = "10:01:30 · 0001-todo · finish — build · exit 0 · 30s\n"
    newer = "10:03:00 · run · start — executor claude\n"
    polls = [
        _gain(log, spawn + finish + "10:02:00 · 0001-todo · spa"),
        lambda: None,
        _gain(runs / "20261119-100000-2.md", newer),
    ]
    poll = _waiting(conduct, monkeypatch, ["live"] * 4 + ["none"], polls)

    assert _main(conduct, root, "wait", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out == (
        f"{spawn}{finish}wait: live · +2 lines\n"
        "wait: live · +0 lines\n"
        f"{newer}wait: live · +1 lines\n"
        "wait: ended\n"
        "status: none — no open version\n"
    )
    assert poll == [4]


def test_wait_ends_on_a_halted_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — One\n")
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    log = runs / "20261119-100000.md"
    log.write_text("10:00:00 · 0001-todo · spawn — build · model default\n")
    halt = "10:00:09 · 0001-todo · halt — build: phase 1 unticked\n"
    _waiting(conduct, monkeypatch, ["live", "none"], [_gain(log, halt)])

    assert _main(conduct, root, "wait", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out == f"{halt}wait: ended\n0001-todo · build\n"


@pytest.mark.slow
def test_wait_halt_ends_at_a_final_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — One\n")
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    log = runs / "20261119-100000.md"
    log.write_text("10:00:00 · run · start — executor claude\n")
    answered = "10:00:09 · 0001-todo · halt — build — phase 1 unticked\n"
    final = (
        "10:00:10 · 0001-todo · halt — final — needs a fix · build — phase 1"
        " · cause check-red\n"
    )
    steps = [_gain(log, answered), _gain(log, final)]
    _waiting(conduct, monkeypatch, ["live"], steps)

    assert _main(conduct, root, "wait", "--halt", monkeypatch=monkeypatch) == 1
    assert capsys.readouterr().out == (
        f"{answered}wait: live · +1 lines\n{final}"
        "wait: halt — 0001-todo · build — phase 1 · cause check-red\n"
        "run · live\n0001-todo · build\n"
    )

    later = runs / "20261119-110000.md"
    later.write_text("11:00:00 · run · start — executor claude\n")
    _waiting(conduct, monkeypatch, ["live", "live", "none"], [_gain(later, answered)])

    assert _main(conduct, root, "wait", "--halt", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out == (
        f"{answered}wait: live · +1 lines\nwait: ended\n0001-todo · build\n"
    )


@pytest.mark.slow
def test_wait_reads_no_origin_at_a_poll(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct, root, _ = _released_on_origin(tmp_path, monkeypatch)
    log = layout.runs_dir(root) / "20261101-100000.md"
    claims = ["live"] * 3 + ["none"]
    poll = _waiting(conduct, monkeypatch, claims, [_gain(log, "10:00:01 · run · x\n")])
    module = conduct["main"].__globals__
    calls: list[tuple[str, int]] = []
    for name in ("_remote", "_outside"):
        real: Callable[..., subprocess.CompletedProcess[str]] = module[name]

        def spy(
            *args: Path | str,
            real: Callable[..., subprocess.CompletedProcess[str]] = real,
            name: str = name,
            **rest: int,
        ) -> subprocess.CompletedProcess[str]:
            calls.append((name, poll[0]))
            return real(*args, **rest)

        monkeypatch.setitem(module, name, spy)

    assert _main(conduct, root, "wait", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out.startswith(
        "10:00:01 · run · x\nwait: live · +1 lines\n"
        "wait: live · +0 lines\nwait: ended\n"
    )
    assert calls
    assert {at for _, at in calls} == {3}


def test_log_verify_finds_an_unpaired_spawn_and_an_open_end(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    start = "10:00:00 · run · start — executor claude"
    spawn = "10:00:01 · 0001-todo · spawn — build · model default"
    finish = "10:00:09 · 0001-todo · finish — build · exit 0 · 8s"
    denied = "10:00:09 · 0001-todo · denied — build · Bash(rm -rf build)"
    skipped = "10:00:09 · 0002-marks · converge skipped — plan"
    done = "10:00:10 · run · done — released v0.1.0"
    cases = {
        "complete": ([start, spawn, finish, denied, skipped, done], 0, "log: complete"),
        "unpaired": (
            [start, spawn, done],
            1,
            "log: incomplete — a spawn with no finish: 0001-todo build",
        ),
        "open": (
            [start, spawn, finish],
            1,
            "log: incomplete — the run ends on neither halt nor done",
        ),
        "unknown": (
            [start, "10:00:02 · run · retry — build", done],
            1,
            "log: incomplete — unknown event: 10:00:02 · run · retry — build",
        ),
    }
    for name, (lines, code, printed) in cases.items():
        log = tmp_path / f"{name}.md"
        log.write_text("# Ship run x\n\n" + "\n".join(lines) + "\n")
        capsys.readouterr()
        got = _main(
            conduct, tmp_path, "log", "--verify", str(log), monkeypatch=monkeypatch
        )
        assert (got, capsys.readouterr().out.strip()) == (code, printed), name

    runs = tmp_path / "runs"
    first, second = (runlog.RunLog(runs, "20261029-163000") for _ in "ab")
    assert (first.path.name, second.path.name) == (
        "20261029-163000.md",
        "20261029-163000-2.md",
    )
    assert second.stamp == "20261029-163000-2"
    assert conduct["last_log"](runs) == second.path


@pytest.mark.slow
def test_a_ready_version_ships_past_a_slow_one(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("slow-0001-todo")
    root = _primary(tmp_path)
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    marks = root / ".minions" / "changes" / "0002-marks"
    marks.mkdir(parents=True)
    (marks / "models.toml").write_text("[converge]\nskip = true\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    seen = _calls(calls)
    assert seen[0] == "probe"
    assert seen.index("build 0001-todo") < seen.index(
        "converge-conformance-r1 0001-todo"
    )
    # A converge skipped by the plan sends the built version to its release.
    assert "converge-conformance-r1 0002-marks" not in seen
    assert seen.index("build 0002-marks") < seen.index("release 0002-marks")
    assert not (marks / "conformance.md").exists()
    assert not (marks / "adversarial.md").exists()
    between = seen[
        seen.index("release 0002-marks") + 1 : seen.index("release 0001-todo")
    ]
    # The catch-up over the integrate merge is by rule: it starts no worker.
    assert between[-1] == "integrate 0001-todo"
    assert _git(root, "tag", "-l").split() == ["v0.1.0", "v0.2.0"]
    assert _git(root, "rev-parse", "v0.1.0") == _git(root, "rev-parse", "0002-marks")
    assert _git(root, "rev-parse", "v0.2.0") == _git(root, "rev-parse", "0001-todo")
    assert _git(root, "branch", "--no-merged", "main") == ""
    assert _git(root, "log", "-1", "--format=%s", "v0.2.0") == "chore(release): v0.2.0"
    assert "chore(integrate): merge main into 0001-todo" in _git(
        root, "log", "--format=%s", "main"
    )
    # The catch-up over the integrate merge replays by rule, with no worker.
    findings = root / ".minions" / "changes" / "0001-todo"
    assert "\n## By rule\n" in (findings / "conformance.md").read_text()
    assert " · by rule — clean, " in (findings / "status_log.md").read_text()
    lines = _log(root)
    assert lines[-1].endswith(" · run · done — released v0.1.0 v0.2.0")
    # The run log says "converge skipped — plan" once, as the spec words it.
    skipped = [line for line in lines if " · converge " in line]
    assert [line.split(" · ", 1)[1] for line in skipped] == [
        "0002-marks · converge skipped — plan"
    ]
    built = " · spawn — build · phase 1 · model default · load 0.0"
    assert any(line.endswith(built) for line in lines)
    assert not (root / ".minions" / "runs" / "active").exists()
    log = conduct["last_log"](root / ".minions" / "runs")
    assert (
        _main(conduct, root, "log", "--verify", str(log), monkeypatch=monkeypatch) == 0
    )
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    report = capsys.readouterr().out.splitlines()
    assert report[0].startswith("0001-todo · v0.2.0 · merge ")
    # The by-rule catch-up is the merges-only count's round: one past the judged one.
    assert report[0].endswith(
        " · no origin · round 2 · cards none · denied none · metrics: none"
    )
    assert report[-1] == lines[-1]
    for change in ("0001-todo", "0002-marks"):
        assert not (root.parent / change).exists()
        assert _git(root, "branch", "--list", change)
    assert _git(root, "worktree", "list", "--porcelain").count("worktree ") == 1

    elsewhere = tmp_path / "elsewhere" / "0003-more"
    _git(root, "worktree", "add", "-q", "-b", "0003-more", str(elsewhere))
    folder = "openspec/changes/0003-more"
    cut = {
        f"{folder}/proposal.md": "---\nbump: minor\n---\n",
        f"{folder}/design.md": "# 0003-more — design\n",
        f"{folder}/tasks.md": "## Progress\n\n- [ ] 1 — More\n",
    }
    _commit(elsewhere, cut, "cut 0003-more")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    assert elsewhere.is_dir()
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert (
        f" · 0003-more · kept — {elsewhere.resolve()}: not at the cut's path\n" in log
    )

    listed = _version(root, "0004-listed", "- [ ] 1 — Listed\n")
    (listed / ".minions").mkdir()
    (listed / ".minions" / "local.db").write_text("x\n")
    run = conduct["Run"](root, "claude")
    version = conduct["Version"]("0004-listed", listed)
    found = run.remove_tree.__globals__
    real = found["_maybe"]

    def unlisted(cwd: Path, *args: str) -> str | None:
        return None if args[0] == "ls-files" else real(cwd, *args)

    monkeypatch.setitem(found, "_maybe", unlisted)
    run.remove_tree(version)
    assert (listed / ".minions" / "local.db").is_file()
    unlisted_line = (
        f" · 0004-listed · kept — {listed}: its ignored paths could not be listed\n"
    )
    assert unlisted_line in run.log.path.read_text()
    monkeypatch.setitem(found, "_maybe", real)
    run.remove_tree(version)
    assert not listed.exists()
    assert f" · 0004-listed · removed — {listed}: ignored .minions/\n" in (
        run.log.path.read_text()
    )

    # A config that changed, or that git would run a program from, keeps the tree.
    held = _version(root, "0005-config", "- [ ] 1 — Config\n")
    kept = conduct["Version"]("0005-config", held)
    _git(root, "config", "alias.planted", "!true")
    run.remove_tree(kept)
    assert held.is_dir()
    assert (
        f" · 0005-config · kept — {held}: the local git config changed during the"
        " run: .git/config differs\n"
    ) in run.log.path.read_text()
    fresh = conduct["Run"](root, "claude")
    fresh.remove_tree(kept)
    assert held.is_dir()
    assert (
        f" · 0005-config · kept — {held}: conduct: halt — the repo's git config holds a"
        " key that could name a program: alias.planted;"
    ) in fresh.log.path.read_text()
    _git(root, "config", "--unset", "alias.planted")
    clean = conduct["Run"](root, "claude")

    # A link at the cut's path keeps the tree it resolves to.
    moved = tmp_path / "moved-0006-linked"
    _git(root, "worktree", "move", str(_version(root, "0006-linked", "")), str(moved))
    (root.parent / "0006-linked").symlink_to(moved)
    clean.remove_tree(conduct["Version"]("0006-linked", moved))
    assert moved.is_dir()
    assert (
        f" · 0006-linked · kept — {moved}: a link at the cut's path\n"
    ) in clean.log.path.read_text()

    # A tree git refuses to remove stays, its untracked file with it.
    dirty = _version(root, "0007-dirty", "- [ ] 1 — Dirty\n")
    (dirty / "notes.txt").write_text("x\n")
    clean.remove_tree(conduct["Version"]("0007-dirty", dirty))
    assert (dirty / "notes.txt").is_file()
    assert f" · 0007-dirty · kept — {dirty}: fatal: " in clean.log.path.read_text()

    # A link swapped in at the cut's path while the listing runs keeps the tree.
    swap = _version(root, "0008-swapped", "- [ ] 1 — Swapped\n")
    aside = tmp_path / "aside-0008-swapped"

    def swapping(cwd: Path, *args: str) -> str | None:
        paths = real(cwd, *args)
        if args[0] == "ls-files":
            _git(root, "worktree", "move", str(swap), str(aside))
            swap.symlink_to(aside)
        return paths

    monkeypatch.setitem(found, "_maybe", swapping)
    clean.remove_tree(conduct["Version"]("0008-swapped", swap))
    monkeypatch.setitem(found, "_maybe", real)
    assert aside.is_dir()
    assert (
        f" · 0008-swapped · kept — {swap}: a link at the cut's path\n"
    ) in clean.log.path.read_text()

    # A filter planted while the listing runs keeps the tree.
    planted = _version(root, "0009-planted", "- [ ] 1 — Planted\n")

    def planting(cwd: Path, *args: str) -> str | None:
        paths = real(cwd, *args)
        if args[0] == "ls-files":
            _git(root, "config", "filter.planted.clean", "true")
        return paths

    monkeypatch.setitem(found, "_maybe", planting)
    clean.remove_tree(conduct["Version"]("0009-planted", planted))
    monkeypatch.setitem(found, "_maybe", real)
    assert planted.is_dir()
    assert (
        f" · 0009-planted · kept — {planted}: the local git config changed during the"
        " run: .git/config differs\n"
    ) in clean.log.path.read_text()


@pytest.mark.slow
def test_a_version_with_adversarial_skipped_ships_on_a_stub(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0105-converge-switches design D3. No existing ship test holds a stub, and
    # `_unjudged` reads it only through the real stage loop.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text("[converge.adversarial]\nskip = true\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    # The skipped checker starts no worker.
    assert "converge-conformance-r1 0001-todo" in _calls(calls)
    assert "converge-adversarial-r1 0001-todo" not in _calls(calls)
    assert "release 0001-todo" in _calls(calls)
    stub = (folder / "adversarial.md").read_text()
    assert "\nmode: skipped\n" in stub
    assert "\nverdict: clean\n" in stub
    assert "\nverdict: clean\n" in (folder / "conformance.md").read_text()
    assert "mode: skipped" not in (folder / "conformance.md").read_text()
    lines = _log(root)
    assert not any("converge skipped" in line for line in lines)
    assert lines[-1].endswith(" · run · done — released v0.1.0")


@pytest.mark.slow
def test_beside_waits_on_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-near", "- [ ] 1 — Near\n", beside="0001-todo")
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out.splitlines() == [
        "0001-todo · build",
        "0002-near · build",
    ]


@pytest.mark.slow
def test_after_waits_for_its_dependency(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls = fake("hold-converge-0001-todo")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    fired = tmp_path / "fired.txt"
    hook = root / ".git" / "hooks" / "post-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text(f"#!/bin/sh\ngit log -1 --format=%s >> {shlex.quote(str(fired))}\n")
    hook.chmod(0o755)

    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
    assert "0002-marks · waiting" in capsys.readouterr().out.splitlines()

    # The dependent builds on the built head while its dependency converges.
    # Why: 0099-stacked-builds design D1, D3.
    marks = root / ".minions" / "changes" / "0002-marks"
    built = root / ".minions" / "changes" / "0001-todo" / "build.done"
    held: list[str] = []

    def stacked() -> None:
        assert "0002-marks · stacked" in conduct["status"](root).splitlines()
        held.append(built.read_text().split()[1])
        assert (marks / "stacked-on").read_text() == f"{held[0]}\n"
        assert "release 0001-todo" not in _calls(calls)

    said = (" · 0002-marks · wait — stacked on 0001-todo",)
    join = _when_logged(root, said, stacked, hold)
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    join()

    seen = _calls(calls)
    order = [
        seen.index(call)
        for call in (
            "build 0001-todo",
            "build 0002-marks",
            "release 0001-todo",
            *_judged("0002-marks"),
        )
    ]
    assert order == sorted(order)
    assert seen.count("build 0002-marks") == 1
    subjects = _git(root, "log", "--format=%s", "0002-marks").splitlines()
    merges = (
        f"chore(stack): merge 0001-todo at {held[0][:7]} into 0002-marks",
        "chore(integrate): merge main into 0002-marks",
    )
    assert all(merge in subjects for merge in merges)
    assert not (marks / "stacked-on").exists()
    assert any(
        line.endswith(f" · 0002-marks · stacked — on 0001-todo at {held[0][:7]}")
        for line in _log(root)
    )
    planted = fired.read_text().splitlines()
    assert "build" in planted
    assert not set(merges) & set(planted)
    assert "Change: 0002-marks" in _git(root, "log", "--format=%B", "0002-marks")
    assert _git(root, "tag", "-l").split() == ["v0.1.0", "v0.2.0"]


@pytest.mark.slow
def test_a_dependents_delta_halts_as_integrating(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    second = _primary(tmp_path)
    living = "openspec/specs/sdd/spec.md"
    _commit(second, {living: "### Requirement: First\n\nThe base.\n"}, "spec")
    first = _version(second, "0001-todo", "- [ ] 1 — Todo\n")
    fold = {living: "### Requirement: First\n\nThe dependency's.\n"}
    _commit(first, fold, "fold\n\nChange: 0001-todo")
    # `main` moves past the dependency's base: the dependent waits unstacked.
    _commit(second, {"main.txt": "x\n"}, "main moves")
    tree = _version(second, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    delta = "## MODIFIED Requirements\n\n### Requirement: First\n\nThe dependent's.\n"
    _commit(tree, {"openspec/changes/0002-marks/specs/sdd/spec.md": delta}, "delta")

    def again(code: int) -> str:
        assert (
            _main(
                conduct, second, "run", "--executor", "claude", monkeypatch=monkeypatch
            )
            == code
        )
        return conduct["last_log"](second / ".minions" / "runs").read_text()

    log = again(1)
    assert "build 0002-marks" not in _calls(calls)
    halted = (
        " · 0002-marks · halt — integrating — semantic conflict:"
        " .minions/changes/0002-marks/integrate.md · cause merge\n"
    )
    assert halted in log
    assert " · run · halt — halted 0002-marks · blocked none · released v0.1.0" in log
    assert _git(tree, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    note = second / ".minions" / "changes" / "0002-marks" / "integrate.md"
    held = note.read_text()
    assert held.startswith("## sdd: First\n")
    assert "`openspec/changes/0002-marks/design.md`" in held
    assert "`openspec/changes/archive/0001-todo/design.md`" in held

    _version(second, "0003-more", "- [ ] 1 — More\n")
    calls.unlink()
    assert halted in again(1)
    assert "build 0002-marks" not in _calls(calls)
    assert "release 0003-more" in _calls(calls)
    assert note.read_text() == held

    # A link at the change's folder halts the version, not the run; nothing written.
    # The stage's read of `integrate.red` meets it first: 0154-marks design D5.
    marks, aside = note.parent, tmp_path / "aside"
    marks.rename(aside)
    (aside / "integrate.md").unlink()
    marks.symlink_to(aside)
    log = again(1)
    assert (
        " · 0002-marks · halt — conduct: halt — .minions/changes/0002-marks/"
        "integrate.red cannot be read: its folder cannot be opened — "
    ) in log
    assert " · run · halt — halted 0002-marks · blocked none · " in log
    assert not (aside / "integrate.md").exists()
    marks.unlink()
    aside.rename(marks)
    # A link at the note halts the version at its stand test; nothing written.
    gone = tmp_path / "gone.md"
    note.symlink_to(gone)
    log = again(1)
    assert (
        " · 0002-marks · halt — conduct: halt — .minions/changes/0002-marks/"
        "integrate.md cannot be read: it is a link"
    ) in log
    assert " · run · halt — halted 0002-marks · blocked none · " in log
    assert not gone.exists()
    note.unlink()
    note.write_text(held)

    _git(tree, "commit", "-q", "-m", "chore(integrate): merge main into 0002-marks")
    note.unlink()
    calls.unlink()
    again(0)
    assert "build 0002-marks" in _calls(calls)


@pytest.mark.slow
def test_a_crashed_integrate_script_halts_and_a_rerun_merges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    module = conduct["main"].__globals__
    crashed = _primary(tmp_path)
    first = _version(crashed, "0001-todo", "- [ ] 1 — Todo\n")
    _commit(first, {"todo.txt": "x\n"}, "build: a first part")
    # `main` moves past the dependency's base: the dependent waits unstacked.
    _commit(crashed, {"main.txt": "x\n"}, "main moves")
    dependent = _version(crashed, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    crash = tmp_path / "crash.py"
    crash.write_text(
        "def delta(tree):\n    raise OSError('no fork')\n\n"
        "def decisions(tree):\n    return 'decisions: none'\n\n"
        "def unreleased(tree):\n    return False\n\n"
        "changelog = delta\n"
    )
    script = module["INTEGRATE"]
    monkeypatch.setitem(module, "INTEGRATE", crash)
    assert _run_claude(conduct, crashed, monkeypatch) == 1
    assert "build 0002-marks" not in _calls(calls)
    assert any(
        line.endswith(
            " · 0002-marks · halt — conduct: cannot run — integrate.py delta:"
            " OSError: no fork · cause other"
        )
        for line in _log(crashed)
    )
    assert _git(dependent, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    monkeypatch.setitem(module, "INTEGRATE", script)
    assert _run_claude(conduct, crashed, monkeypatch) == 0
    assert "chore(integrate): merge main into 0002-marks" in _git(
        crashed, "log", "--format=%s", "0002-marks"
    )


@pytest.mark.slow
def test_a_merge_in_refuses_a_planted_hook(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    hooked = _primary(tmp_path)
    waiting = _version(hooked, "0002-marks", "- [ ] 1 — Marks\n")
    _commit(hooked, {"moved.txt": "x\n"}, "main moves")
    ran = tmp_path / "merge-hook-ran.txt"
    _git(hooked, "config", "hook.probe.event", "pre-commit")
    _git(hooked, "config", "hook.probe.command", f"touch {shlex.quote(str(ran))}")
    held_run = conduct["Run"](hooked, "claude")
    held_run.git_state = conduct["_git_state"](hooked)
    with pytest.raises(conduct["Stop"], match=r"hook\.probe\.event"):
        held_run.merge_in(waiting, "0002-marks", "main")
    assert not ran.exists()
    assert not _git(waiting, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)

    # A key planted while the merge is open halts it before its commit: 0050·R5.
    _git(hooked, "config", "--unset", "hook.probe.event")
    _git(hooked, "config", "--unset", "hook.probe.command")
    held_run.git_state = conduct["_git_state"](hooked)

    def planted(tree: Path) -> str:
        _git(hooked, "config", "mf.race", "x")
        return "delta: the default branch changed no requirement the delta edits"

    held_run.delta = planted
    changed = "the local git config changed during the run: .git/config differs"
    with pytest.raises(conduct["Stop"], match=re.escape(changed)):
        held_run.merge_in(waiting, "0002-marks", "main")
    assert _git(waiting, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    assert "chore(integrate)" not in _git(hooked, "log", "--format=%s", "0002-marks")


@pytest.mark.slow
def test_the_conductor_merges_with_no_signing_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0137-cloud-session design D3 — the machine's own config decides.
    conduct = _conduct()
    fake()
    keyed = re.compile(r"GIT_CONFIG_(COUNT|KEY_|VALUE_)")
    for name in [name for name in os.environ if keyed.match(name)]:
        monkeypatch.delenv(name)
    root = _primary(tmp_path)
    waiting = _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    module = conduct["main"].__globals__
    real = module["_run"]
    commits: list[tuple[tuple[str, ...], dict[str, str]]] = []

    def spy(
        cwd: Path, *args: str, env: dict[str, str] | None = None, **rest: int
    ) -> subprocess.CompletedProcess[str]:
        if args and args[0] == "commit":
            commits.append((args, dict(os.environ if env is None else env)))
        return real(cwd, *args, env=env, **rest)

    monkeypatch.setitem(module, "_run", spy)
    held_run = conduct["Run"](root, "claude")
    held_run.git_state = conduct["_git_state"](root)
    held_run.delta = lambda tree: "delta: none"
    held_run.merge_in(waiting, "0002-marks", "main")

    assert "chore(integrate): merge main into 0002-marks" in _git(
        root, "log", "--format=%s", "0002-marks"
    )
    [(args, env)] = commits
    assert not [arg for arg in args if "gpgsign" in arg]
    assert not [name for name in env if keyed.match(name)]
    # Twin: a commit run with the worker's keys would match.
    assert all(keyed.match(pair) for pair in conduct["HOOKS_OFF"])


@pytest.mark.slow
def test_a_stacked_dependent_resets_and_merges_back(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    # Why: 0099-stacked-builds design D1, D4, D6.
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    _commit(root, {"CHANGELOG.md": "# Changelog\n\n## [Unreleased]\n"}, "changelog")
    first = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    entries = "# Changelog\n\n## [Unreleased]\n\n- d1\n"
    _commit(first, {"CHANGELOG.md": entries}, "build: d1")
    built = _git(first, "rev-parse", "HEAD")
    _done(root, "0001-todo", built)
    marks = _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    landed = "docs(0002-marks): land the change directory"
    _git(marks, "commit", "-q", "--amend", "-m", landed)
    cut = _git(marks, "rev-parse", "HEAD")
    more = _version(
        root, "0003-more", "- [ ] 1 — More\n", after="0001-todo, 0002-marks"
    )
    _commit(root, {"main.txt": "x\n"}, "main moves")
    late = _version(root, "0004-late", "- [ ] 1 — Late\n", after="0001-todo")
    run = conduct["Run"](root, "claude")
    run.git_state = conduct["_git_state"](root)
    version = conduct["Version"]("0002-marks", marks)
    stacked_on = root / ".minions" / "changes" / "0002-marks" / "stacked-on"

    # One unreleased, built dependency holding the version's base: it stacks.
    assert run.ready(version, {})
    assert stacked_on.read_text() == f"{built}\n"
    stack = f"chore(stack): merge 0001-todo at {built[:7]} into 0002-marks"
    assert _git(marks, "log", "-1", "--format=%s") == stack
    stacked = _git(marks, "rev-parse", "HEAD")
    for change, tree in (("0003-more", more), ("0004-late", late)):
        assert not run.ready(conduct["Version"](change, tree), {})
    assert run.blocked == ["0003-more", "0004-late"]

    # Stacked, it is ready again and gets no gate merge.
    assert run.ready(version, {})
    run.catch_up(version)
    assert _git(marks, "rev-parse", "HEAD") == stacked

    # A head off its branch or unticked, or a file that does not stand, is none.
    _done(root, "0003-more", _git(root, "rev-parse", "main"))
    assert conduct["_built_head"](root, "0003-more") is None
    _done(root, "0002-marks", cut)
    assert conduct["_built_head"](root, "0002-marks") is None
    (stacked_on.parent / "build.done").unlink()
    standing = conduct["_stacked_on"]
    for text in (b"\xff\n", f"{_git(late, 'rev-parse', 'HEAD')}\n".encode()):
        stacked_on.write_bytes(text)
        assert standing(root, "0002-marks", marks, []) is None
    stacked_on.write_text(f"{cut}\n")
    assert standing(root, "0002-marks", marks, ["0001-todo"]) is None
    stacked_on.write_text(f"{built}\n")
    assert conduct["_cut_commit"](more, "0003-more") is None

    # An amend that changes no decision leaves it; one touching the proposal resets it.
    amend = "docs(0001-todo): amend the change directory"
    tasks = "openspec/changes/0001-todo/tasks.md"
    noted = {tasks: (first / tasks).read_text() + "\nA note.\n"}
    _commit(first, noted, amend)
    assert not run.reset_stack(version)
    assert not run.reset_stack(conduct["Version"]("0002-marks", None))
    assert not run.reset_stack(conduct["Version"]("0003-more", more))
    assert stacked_on.is_file()
    replanned = {"openspec/changes/0001-todo/proposal.md": "---\nbump: patch\n---\n"}
    _commit(first, replanned, amend)
    uncut = conduct["Version"]("0002-marks", first)
    with pytest.raises(conduct["Stop"], match="0002-marks: no cut commit to reset to"):
        run.reset_stack(uncut)
    _git(root, "config", "mf.race", "x")
    with pytest.raises(conduct["Stop"], match="the local git config changed"):
        run.reset_stack(version)
    # Converge's card commit asks the run's guard, which names the same halt.
    assert "the local git config changed" in (run.commit_guard(marks) or "")
    _git(root, "config", "--unset", "mf.race")
    run.git_state = conduct["_git_state"](root)
    assert _git(marks, "rev-parse", "HEAD") == stacked
    # A key that names a program halts the reset before the branch moves.
    _git(root, "config", "core.pager", "cat")
    run.git_state = conduct["_git_state"](root)
    with pytest.raises(conduct["Stop"], match="could name a program"):
        run.reset_stack(version)
    assert "could name a program" in (run.commit_guard(marks) or "")
    assert _git(marks, "rev-parse", "HEAD") == stacked
    _git(root, "config", "--unset", "core.pager")
    run.git_state = conduct["_git_state"](root)
    assert run.commit_guard(marks) is None
    # The reset drops the notes of the build it throws away.
    notes = stacked_on.with_name("build-notes.md")
    # A folder at the notes halts the version before the reset moves its branch.
    notes.mkdir()
    with pytest.raises(conduct["Stop"], match=r"build-notes\.md cannot be removed"):
        run.reset_stack(version)
    assert _git(marks, "rev-parse", "HEAD") == stacked
    notes.rmdir()
    notes.write_text("## 1 — Marks\n")
    assert run.reset_stack(version)
    assert _git(marks, "rev-parse", "HEAD") == cut
    assert not stacked_on.exists()
    assert not notes.exists()
    reset = f"0001-todo re-planned past {built[:7]}: {stacked[:7]} → {cut[:7]}"
    assert any(line.endswith(f" · 0002-marks · reset — {reset}") for line in _log(root))
    assert conduct["_built_head"](root, "0001-todo") is None

    # The dependency's next build restacks it.
    tip = _git(first, "rev-parse", "HEAD")
    _done(root, "0001-todo", tip)
    assert run.ready(version, {})
    assert stacked_on.read_text() == f"{tip}\n"

    # A re-plan read while it waits stacked, or by `advance`, sends it back too.
    gate = threading.Event()
    live = threading.Thread(target=gate.wait)
    live.start()
    replanned = {"openspec/changes/0001-todo/proposal.md": "---\nbump: minor\n---\n"}
    _commit(first, replanned, amend)
    assert run.landed(version, {"0001-todo": live})
    gate.set()
    live.join()
    assert not stacked_on.exists()
    _done(root, "0001-todo", _git(first, "rev-parse", "HEAD"))
    assert run.ready(version, {})
    decided = {"openspec/changes/0001-todo/design.md": "## Decisions\n\n- D1\n"}
    _commit(first, decided, amend)
    assert run.advance(version, ("integrate", "release")) == "waiting"
    assert not stacked_on.exists()
    _done(root, "0001-todo", _git(first, "rev-parse", "HEAD"))
    assert run.ready(version, {})
    _commit(marks, {"CHANGELOG.md": f"{entries}- x1\n"}, "build: x1")

    # Built, it waits stacked; its dependency ended unreleased blocks it.
    ticked = {
        "openspec/changes/0002-marks/tasks.md": "## Progress\n\n- [x] 1 — Marks\n"
    }
    _commit(marks, ticked, "build: marks")
    _done(root, "0002-marks", _git(marks, "rev-parse", "HEAD"))
    run.take(version, {})
    assert run.blocked[-1] == "0002-marks"
    assert not run.stopped("0002-marks")

    # Its own tree holding the dependency's archive does not release it: 0099·S3.
    closed = _git(marks, "rev-parse", "HEAD")
    (marks / "openspec/changes/archive").mkdir()
    _git(
        marks, "mv", "openspec/changes/0001-todo", "openspec/changes/archive/0001-todo"
    )
    _commit(marks, {}, "chore: a worker archives its dependency")
    _done(root, "0002-marks", _git(marks, "rev-parse", "HEAD"))
    assert conduct["stage_of"](root, version)[0] == "stacked"
    _git(marks, "reset", "-q", "--hard", closed)
    _done(root, "0002-marks", closed)

    # The release merged back keeps the dependent's entries alone in [Unreleased].
    (first / "openspec/changes/archive").mkdir()
    folder = "openspec/changes/0001-todo"
    _git(first, "mv", folder, "openspec/changes/archive/0001-todo")
    release = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0]\n\n- d1\n"
    _commit(first, {"CHANGELOG.md": release}, "chore(release): v0.1.0")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch '0001-todo'", "0001-todo")
    assert run.ready(version, {})
    merged = _git(marks, "log", "-1", "--format=%s")
    assert merged == "chore(integrate): merge main into 0002-marks"
    assert not stacked_on.exists()
    assert (marks / "CHANGELOG.md").read_text() == (
        "# Changelog\n\n## [Unreleased]\n\n- x1\n\n## [0.1.0]\n\n- d1\n"
    )

    # A re-plan its dependency released past it still resets it, before the merge back.
    redo = _version(root, "0005-redo", "- [x] 1 — Redo\n")
    _commit(redo, {"redo.txt": "x\n"}, "build: redo")
    head = _git(redo, "rev-parse", "HEAD")
    _done(root, "0005-redo", head)
    race = _version(root, "0006-race", "- [ ] 1 — Race\n", after="0005-redo")
    landed = "docs(0006-race): land the change directory"
    _git(race, "commit", "-q", "--amend", "-m", landed)
    race_cut = _git(race, "rev-parse", "HEAD")
    racing = conduct["Version"]("0006-race", race)
    assert run.ready(racing, {})
    race_on = root / ".minions" / "changes" / "0006-race" / "stacked-on"
    assert race_on.read_text() == f"{head}\n"
    race_left = _git(race, "rev-parse", "HEAD")
    redone = {"openspec/changes/0005-redo/proposal.md": "---\nbump: patch\n---\n"}
    _commit(redo, redone, "docs(0005-redo): amend the change directory")
    _git(redo, "mv", "openspec/changes/0005-redo", "openspec/changes/archive/0005-redo")
    _commit(redo, {}, "chore(release): v0.2.0")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch '0005-redo'", "0005-redo")
    assert run.ready(racing, {})
    said = f"0005-redo re-planned past {head[:7]}: {race_left[:7]} → {race_cut[:7]}"
    assert any(line.endswith(f" · 0006-race · reset — {said}") for line in _log(root))
    assert not race_on.exists()
    assert _git(race, "log", "-1", "--format=%s") == (
        "chore(integrate): merge main into 0006-race"
    )
    assert _git(race, "rev-parse", "HEAD^1") == race_cut


@pytest.mark.slow
def test_a_plan_text_fix_commit_re_plans_a_stack(tmp_path: Path) -> None:
    # Why: 0147-amends-alone design D3.
    conduct = _conduct()
    root = _primary(tmp_path)
    folder = "openspec/changes/0001-todo"
    first = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    decided = "# design\n\n## Decisions\n\n### D1\n\nIt holds.\n"
    _commit(first, {f"{folder}/design.md": decided}, "build: d1")
    built = _git(first, "rev-parse", "HEAD")
    _done(root, "0001-todo", built)
    marks = _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    landed = "docs(0002-marks): land the change directory"
    _git(marks, "commit", "-q", "--amend", "-m", landed)
    cut = _git(marks, "rev-parse", "HEAD")
    run = conduct["Run"](root, "claude")
    run.git_state = conduct["_git_state"](root)
    version = conduct["Version"]("0002-marks", marks)
    # Stacked as `ready` stacks it: the built head merged in, and named.
    _git(marks, "merge", "-q", "--no-ff", "-m", "chore(stack): merge", built)
    stacked = _git(marks, "rev-parse", "HEAD")
    stacked_on = root / ".minions" / "changes" / "0002-marks" / "stacked-on"
    stacked_on.parent.mkdir(parents=True, exist_ok=True)
    stacked_on.write_text(f"{built}\n")
    worded = "fix(0001-todo): it\n\nPlan-text: R1\nChange: 0001-todo"

    # A fix commit that rewords the delta alone, or a body with no trailer, is none.
    _commit(first, {f"{folder}/specs/sdd/spec.md": "## ADDED\n"}, worded)
    assert not run.reset_stack(version)
    body: dict[str, str] = {
        f"{folder}/design.md": decided.replace("holds", "holds at the call")
    }
    _commit(first, body, "fix(0001-todo): it\n\nChange: 0001-todo")
    assert not run.reset_stack(version)
    assert _git(marks, "rev-parse", "HEAD") == stacked

    # One that rewords a decision's body under `Plan-text:` resets it.
    _commit(first, {f"{folder}/design.md": decided.replace("holds", "binds")}, worded)
    assert run.reset_stack(version)
    assert _git(marks, "rev-parse", "HEAD") == cut
    reset = f"0001-todo re-planned past {built[:7]}: {stacked[:7]} → {cut[:7]}"
    assert any(line.endswith(f" · 0002-marks · reset — {reset}") for line in _log(root))


@pytest.mark.slow
def test_a_merge_in_renumbers_a_planned_decision(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    based = {"docs/decisions.md": "# Decisions\n\n### D58 · Base\n"}
    _commit(root, {**based, "CHANGELOG.md": "# Changelog\n"}, "D58")
    cite = "\nPer **D59 · Marks rule**.\n"
    waiting = _version(root, "0002-marks", f"- [ ] 1 — Marks\n{cite}")
    taken = "# Decisions\n\n### D58 · Base\n\n### D59 · Main rule\n"
    _commit(root, {"docs/decisions.md": taken}, "main takes D59")
    held_run = conduct["Run"](root, "claude")
    held_run.git_state = conduct["_git_state"](root)

    # A clean merge whose decisions rule halts names the hand merge, not `git merge`.
    halted = (
        "conduct: halt — merging main into 0002-marks is clean, but its decisions"
        " rule halted — changelog: halt — a side has no ## [Unreleased] heading:"
        f" git -C {shlex.quote(str(waiting))} merge --no-ff --no-commit main,"
        " settle the decision ids by hand, commit, then re-run"
    )
    with pytest.raises(conduct["Stop"], match=re.escape(halted) + "$"):
        held_run.merge_in(waiting, "0002-marks", "main")
    assert not _git(waiting, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    unreleased = {"CHANGELOG.md": "# Changelog\n\n## [Unreleased]\n"}
    _commit(waiting, unreleased, "build: an unreleased heading")

    held_run.merge_in(waiting, "0002-marks", "main")

    subject = _git(waiting, "log", "-1", "--format=%s").strip()
    assert subject == "chore(integrate): merge main into 0002-marks"
    tasks = (waiting / "openspec/changes/0002-marks/tasks.md").read_text()
    assert tasks.endswith("\nPer **D60 · Marks rule**.\n")
    assert _git(waiting, "status", "--porcelain").strip() == ""


def test_the_repo_outside_a_repo_is_the_folder_with_no_common_dir(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert _conduct()["_repo"](outside) == (outside.resolve(), None)


def test_a_git_failure_names_its_line_and_uv(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    conduct = _conduct()
    outside = tmp_path / "outside"
    outside.mkdir()
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    assert _main(conduct, outside, "status", monkeypatch=monkeypatch) == 2
    assert capsys.readouterr().out == "conduct: cannot run — not in a git repository\n"

    arch = "missing compatible architecture (have 'arm64,arm64e', need 'x86_64')"
    folder = tmp_path / "git-bin"
    folder.mkdir()
    (folder / "git").write_text(f"#!/bin/sh\necho {shlex.quote(arch)} >&2\nexit 1\n")
    (folder / "git").chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    assert _main(conduct, outside, "status", monkeypatch=monkeypatch) == 2
    assert capsys.readouterr().out == (
        f"conduct: cannot run — git rev-parse failed: {arch};"
        f" run it as uv run --script {_SCRIPT}\n"
    )


@pytest.mark.slow
def test_the_integrate_script_is_loaded_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    module = conduct["main"].__globals__
    planted = _primary(tmp_path)
    _version(planted, "0001-todo", "- [ ] 1 — Todo\n")
    _version(planted, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    held = tmp_path / "held.py"
    held.write_text(module["INTEGRATE"].read_text())
    monkeypatch.setitem(module, "INTEGRATE", held)
    monkeypatch.setenv("FAKE_SCRIPT", str(held))
    assert _run_claude(conduct, planted, monkeypatch) == 0
    assert held.read_text().startswith("raise OSError")
    assert "chore(integrate): merge main into 0002-marks" in _git(
        planted, "log", "--format=%s", "0002-marks"
    )


def _behind(tmp_path: Path, moved: str, started: bool) -> tuple[Path, Path]:
    """Return a primary and `0001-todo`'s cut, `main` moved `moved` since.

    A moved `Makefile` keeps its `gate` recipe.
    """
    base = _primary(tmp_path)
    cut = _version(base, "0001-todo", "- [ ] 1 — Todo\n")
    if started:
        _commit(cut, {"work.txt": "x\n"}, "build: a first part")
    text = f"{_GATE}x:\n\ttrue\n" if moved == "Makefile" else "x\n"
    _commit(base, {moved: text}, "main moves")
    return base, cut


_MERGED = "chore(integrate): merge main into 0001-todo"
_GATE_HALT = "conduct: halt — main changed Makefile"


@pytest.mark.slow
def test_a_cut_only_version_merges_in_before_its_first_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    cut_only, _ = _behind(tmp_path, "Makefile", started=False)
    assert _run_claude(conduct, cut_only, monkeypatch) == 0
    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    assert _MERGED in _git(cut_only, "log", "--format=%s", "0001-todo")


@pytest.mark.slow
def test_a_cut_only_version_merged_in_once_merges_again(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    # A `merge_in` commit does not mark a cut-only version started: a later move of
    # the default branch, outside `GATE_FILES`, is merged in too.
    # Why: 0071-ship-fixes design D4.
    once, cut = _behind(tmp_path, "Makefile", started=False)
    caught = conduct["Run"](once, "claude")
    caught.merge_in(cut, "0001-todo", "main")
    _commit(once, {"README.md": "x\n"}, "main moves outside the gate")
    caught.catch_up(conduct["find_version"](once, "0001-todo"))
    assert conduct["_ancestor"](once, "main", "0001-todo")
    assert _git(once, "rev-list", "--count", "--merges", "main..0001-todo") == "2"


@pytest.mark.slow
def test_a_clean_merge_in_builds_on_the_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    gated, _ = _behind(tmp_path, "Makefile", started=True)
    assert _run_claude(conduct, gated, monkeypatch) == 0
    assert _calls(calls)[1] == "build 0001-todo"
    assert _MERGED in _git(gated, "log", "--format=%s", "0001-todo")


@pytest.mark.slow
def test_a_changelog_conflict_is_settled_by_rule(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    logged = _primary(tmp_path)
    entries = "# Changelog\n\n## [Unreleased]\n"
    _commit(logged, {"CHANGELOG.md": entries}, "changelog")
    logged_tree = _version(logged, "0001-todo", "- [ ] 1 — Todo\n")
    mine = f"{entries}\n- The branch's entry.\n"
    _commit(logged_tree, {"CHANGELOG.md": mine}, "build: a first part")
    release = f"{entries}\n## [0.1.0] - 2026-11-04\n\n- A release.\n"
    moved = {"Makefile": f"{_GATE}x:\n\ttrue\n", "CHANGELOG.md": release}
    _commit(logged, moved, "main releases")
    assert _run_claude(conduct, logged, monkeypatch) == 0
    assert _calls(calls)[1] == "build 0001-todo"
    assert _MERGED in _git(logged, "log", "--format=%s", "0001-todo")
    assert _git(logged, "show", "0001-todo:CHANGELOG.md") == (
        "# Changelog\n\n## [Unreleased]\n\n- The branch's entry.\n\n"
        "## [0.1.0] - 2026-11-04\n\n- A release."
    )


@pytest.mark.slow
def test_a_merge_in_conflict_halts_naming_the_merge(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    clashed, clashed_tree = _behind(tmp_path, "Makefile", started=False)
    _commit(clashed_tree, {"Makefile": "y\n"}, "build: a first part")
    assert _run_claude(conduct, clashed, monkeypatch) == 1
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — merging main into 0001-todo"
            " conflicts in Makefile: git -C"
            f" {shlex.quote(str(clashed_tree))} merge main, then re-run · cause other"
        )
        for line in _log(clashed)
    )
    assert not _git(
        clashed_tree, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False
    )
    assert _MERGED not in _git(clashed, "log", "--format=%s", "0001-todo")
    # A worker can name the default branch: the remedy line quotes it.
    hostile = "x$(touch pwned)"
    remedy = f"merge {shlex.quote(hostile)}, then re-run"
    with pytest.raises(conduct["Stop"], match=re.escape(remedy) + "$"):
        conduct["Run"](clashed, "claude").settle(clashed_tree, "0001-todo", hostile)


@pytest.mark.slow
def test_a_started_version_behind_an_unchanged_gate_builds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    # Twin: a started version behind a `main` that changed neither builds.
    moved, _ = _behind(tmp_path, "moved.txt", started=True)
    assert _run_claude(conduct, moved, monkeypatch) == 0
    assert "build 0001-todo" in _calls(calls)


@pytest.mark.slow
def test_a_ticked_version_goes_to_integrate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    built, built_tree = _behind(tmp_path, "Makefile", started=True)
    ticked = {"openspec/changes/0001-todo/tasks.md": "## Progress\n\n- [x] 1 — Todo\n"}
    _commit(built_tree, ticked, "build")
    assert _run_claude(conduct, built, monkeypatch) == 0
    assert "integrate 0001-todo" in _calls(calls)
    assert not any(_GATE_HALT in line for line in _log(built))


@pytest.mark.slow
def test_an_open_merge_with_no_note_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    opened, opened_tree = _behind(tmp_path, "Makefile", started=True)
    _git(opened_tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    assert _run_claude(conduct, opened, monkeypatch) == 1
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — a merge is open in 0001-todo's"
            " worktree with no note while phase 1 is unticked: finish it with"
            f" git -C {shlex.quote(str(opened_tree))} commit, then re-run"
            " · cause other"
        )
        for line in _log(opened)
    )
    assert not any(_GATE_HALT in line for line in _log(opened))
    assert _git(opened_tree, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)


@pytest.mark.slow
def test_an_open_merge_with_its_note_halts_as_integrating(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    # Twin: with its note beside it, the open merge is the `integrating` halt.
    noted, noted_tree = _behind(tmp_path, "Makefile", started=True)
    _git(noted_tree, "merge", "-q", "--no-ff", "--no-commit", "main")
    marks = noted / ".minions" / "changes" / "0001-todo"
    marks.mkdir(parents=True, exist_ok=True)
    (marks / "integrate.md").write_text("## sdd: First\n")
    assert _run_claude(conduct, noted, monkeypatch) == 1
    assert _calls(calls) == []
    assert any(
        line.endswith(
            " · 0001-todo · halt — integrating — semantic conflict:"
            " .minions/changes/0001-todo/integrate.md · cause merge"
        )
        for line in _log(noted)
    )
    assert not any(_GATE_HALT in line for line in _log(noted))


@pytest.mark.slow
def test_a_started_dependents_open_merge_is_merge_ins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    # Twin: a started dependent's open merge, its dependency shipped, is merge_in's.
    shipped = _primary(tmp_path)
    waits = _version(shipped, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    _commit(waits, {"work.txt": "x\n"}, "build: a first part")
    archive = {"openspec/changes/archive/0001-todo/proposal.md": "x\n"}
    _commit(shipped, archive, "chore(release): 0001-todo")
    _git(waits, "merge", "-q", "--no-ff", "--no-commit", "main")
    assert _run_claude(conduct, shipped, monkeypatch) == 0
    assert _calls(calls)[1] == "build 0002-marks"
    assert "chore(integrate): merge main into 0002-marks" in _git(
        shipped, "log", "--format=%s", "0002-marks"
    )


@pytest.mark.slow
def test_a_halted_dependency_blocks_a_chain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("liar-0001-todo")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    _version(root, "0003-more", "- [ ] 1 — More\n", after="0002-marks")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    seen = _calls(calls)
    assert "build 0002-marks" not in seen
    assert "build 0003-more" not in seen
    lines = _log(root)
    assert any(
        line.endswith(" · 0002-marks · blocked — by 0001-todo") for line in lines
    )
    assert any(
        line.endswith(" · 0003-more · blocked — by 0002-marks") for line in lines
    )
    assert lines[-1].endswith(
        " · run · halt — halted 0001-todo · blocked 0002-marks 0003-more"
        " · released none · needs 0001-todo a fix"
    )
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    report = capsys.readouterr().out.splitlines()
    assert report[1].startswith("0002-marks · ")
    assert report[1].endswith(" · blocked by 0001-todo")
    assert report[2].startswith("0003-more · ")
    assert report[2].endswith(" · blocked by 0002-marks")


@pytest.mark.slow
def test_a_free_version_ships_past_a_blocked_chain(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    calls = fake("liar-0001-todo")
    hand = _primary(tmp_path)
    _version(hand, "0001-todo", "- [ ] 1 — Todo\n", after="0002-marks")
    _version(hand, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    _version(hand, "0003-self", "- [ ] 1 — Self\n", after="0003-self")
    _version(hand, "0004-free", "- [ ] 1 — Free\n")
    # The conductor runs apart, bounded in time, its `RELEASE` the stand-in's.
    started = (
        "import sys; from pathlib import Path; import conduct_load;"
        " names = conduct_load.conduct();"
        f" names['main'].__globals__['RELEASE'] = Path({str(_FAKE_RELEASE)!r});"
        " sys.exit(names['main'](['run', '--executor', 'claude']))"
    )
    done = subprocess.run(
        [sys.executable, "-c", started],
        cwd=hand,
        capture_output=True,
        env={**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)},
        timeout=60,
    )
    assert done.returncode == 1
    seen = _calls(calls)
    assert "release 0004-free" in seen
    assert not {"build 0001-todo", "build 0002-marks", "build 0003-self"} & set(seen)
    lines = _log(hand)
    for blocked in (
        " · 0001-todo · blocked — by 0002-marks",
        " · 0002-marks · blocked — by 0001-todo",
        " · 0003-self · blocked — by 0003-self",
    ):
        assert any(line.endswith(blocked) for line in lines)
    assert " · run · halt — halted none · blocked " in lines[-1]
    assert lines[-1].endswith(" · released v0.1.0")


@pytest.mark.slow
def test_a_dependent_waits_while_its_dependency_works(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake("after-self-0001-todo", "slow-0002-marks")
    late = _primary(tmp_path)
    _version(late, "0001-todo", "- [ ] 1 — Todo\n")
    _version(late, "0002-marks", "- [ ] 1 — Marks\n")
    assert _run_claude(conduct, late, monkeypatch) == 1
    assert [line.split(" · ", 1)[1] for line in _log(late) if " · halt — " in line] == [
        "0001-todo · halt — waiting — after 0001-todo · cause other",
        "0001-todo · halt — final — needs a fix · waiting — after 0001-todo"
        " · cause other",
        "run · halt — halted 0001-todo · blocked none · released v0.1.0"
        " · needs 0001-todo a fix",
    ]

    # A dependency that releases during the wait leaves one to stack on: 0099·S4.
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    pair = tmp_path / "pair"
    pair.mkdir()
    root = _primary(pair)
    trees = {}
    for change in ("0001-todo", "0002-more"):
        trees[change] = _version(root, change, "- [x] 1 — Todo\n")
        _commit(trees[change], {f"{change}.txt": "x\n"}, f"build: {change}")
        _done(root, change, _git(trees[change], "rev-parse", "HEAD"))
    after = "0001-todo, 0002-more"
    waits = _version(root, "0003-dep", "- [ ] 1 — Dep\n", after=after)
    run = conduct["Run"](root, "claude")
    run.git_state = conduct["_git_state"](root)
    version = conduct["Version"]("0003-dep", waits)
    gate = threading.Event()
    live = threading.Thread(target=gate.wait)
    live.start()
    stacks: list[bool] = []

    def wait_ready() -> None:
        stacks.append(run.ready(version, {"0001-todo": live}))

    def waiting() -> bool:
        if not list((root / ".minions" / "runs").glob("*.md")):
            return False
        return any(" · 0003-dep · wait — " in line for line in _log(root))

    waiter = threading.Thread(target=wait_ready)
    waiter.start()
    try:
        deadline = time.monotonic() + 30
        while not waiting() and time.monotonic() < deadline:
            time.sleep(0.05)
        assert waiting()
        first = trees["0001-todo"]
        (first / "openspec/changes/archive").mkdir()
        _git(first, "mv", "openspec/changes/0001-todo", "openspec/changes/archive")
        _commit(first, {}, "chore(release): v0.1.0")
        merge = "Merge branch '0001-todo'"
        _git(root, "merge", "-q", "--no-ff", "-m", merge, "0001-todo")
        waiter.join(10)
        assert not waiter.is_alive()
    finally:
        gate.set()
        waiter.join()
        live.join()
    assert stacks == [True]
    stacked_on = root / ".minions" / "changes" / "0003-dep" / "stacked-on"
    assert (
        stacked_on.read_text() == _git(trees["0002-more"], "rev-parse", "HEAD") + "\n"
    )


@pytest.mark.slow
def test_a_rejoined_dependency_brings_its_chain_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    # A rejoin of the dependency alone brings back the chain it blocked.
    # Why: 0071-ship-fixes design D4.
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls = fake("liar-0001-todo", "hold-0004-free")
    linked = _primary(tmp_path)
    first = _version(linked, "0001-todo", "- [ ] 1 — Todo\n")
    _version(linked, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    _version(linked, "0003-more", "- [ ] 1 — More\n", after="0002-marks")
    _version(linked, "0004-free", "- [ ] 1 — Free\n")

    def fix() -> None:
        fake()
        tasks = first / "openspec/changes/0001-todo/tasks.md"
        _commit(first, {str(tasks): "## Progress\n\n- [x] 1 — Todo\n"}, "a fix")
        _done(linked, "0001-todo", _git(first, "rev-parse", "HEAD"))
        assert conduct["rejoin"](linked, "0001-todo") == "rejoin: requested 0001-todo"

    said = (" · 0001-todo · halt — ", " · 0003-more · blocked — by 0002-marks")
    join = _when_logged(linked, said, fix, hold)
    assert _run_claude(conduct, linked, monkeypatch) == 0
    join()
    lines = _log(linked)
    for change in ("0002-marks", "0003-more"):
        assert any(
            line.endswith(f" · run · rejoin — {change}: waiting") for line in lines
        )
        assert f"release {change}" in _calls(calls)
    assert lines[-1].endswith(" · run · done — released v0.1.0 v0.2.0 v0.3.0 v0.4.0")


@pytest.mark.slow
def test_run_halts_on_a_human_phase(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n- [ ] 2 — Ship **HUMAN**\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert "release 0002-marks" in _calls(calls)
    lines = _log(root)
    assert any(
        line.endswith(
            " · 0001-todo · halt — human — phase 2 — Ship **HUMAN** · cause human"
        )
        for line in lines
    )
    assert lines[-1].endswith(
        " · run · halt — halted 0001-todo · blocked none · released v0.1.0"
        " · needs 0001-todo its **HUMAN phase"
    )
    assert _git(root, "tag", "-l") == "v0.1.0"

    only = tmp_path / "only"
    only.mkdir()
    lone = _primary(only)
    _version(lone, "0001-todo", "- [ ] 1 — Ship **HUMAN**\n")
    _version(lone, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    _version(lone, "0003-more", "- [ ] 1 — More\n", after="0002-marks")
    calls.unlink()
    assert (
        _main(conduct, lone, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == []
    lone_lines = _log(lone)
    assert any(
        line.endswith(" · 0003-more · blocked — by 0002-marks") for line in lone_lines
    )
    assert lone_lines[-1].endswith(
        " · run · halt — halted 0001-todo · blocked 0002-marks 0003-more"
        " · released none · needs 0001-todo its **HUMAN phase"
    )

    # A build that reaches a HUMAN phase gets no rescue: the phase needs the person.
    stops = tmp_path / "stops"
    stops.mkdir()
    built = _primary(stops)
    _version(built, "0001-todo", "- [ ] 1 — Todo\n- [ ] 2 — Ship **HUMAN**\n")
    fake("rescue-fix")
    assert (
        _main(conduct, built, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe", "build 0001-todo"]
    assert _log(built)[-3].endswith(
        " · 0001-todo · halt — human — phase 2 — Ship **HUMAN** · cause human"
    )

    # A HUMAN phase whose title names a cap, over small open blockers, gets no grant.
    named = tmp_path / "named"
    named.mkdir()
    capped = _primary(named)
    phase = 'phase 1 — Check the "cap reached" banner **HUMAN**'
    tree = _version(capped, "0001-todo", f"- [ ] {phase.removeprefix('phase ')}\n")
    _cards(capped, "0001-todo", _git(tree, "rev-parse", "HEAD"), "a test")
    calls.unlink()
    fake()
    assert (
        _main(conduct, capped, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == []
    assert not any(" · grant — " in line or "re-plan" in line for line in _log(capped))
    # Nor in the version's own pass, as beside a version that builds.
    conductor = conduct["Run"](capped, "claude")
    version = conduct["find_version"](capped, "0001-todo")
    conductor.read_plan([version])
    conductor.advance(version, ())
    assert _calls(calls) == []
    assert conductor.halts == [("0001-todo", f"human — {phase}")]
    conductor.log.path.unlink()


@pytest.mark.slow
def test_a_build_spawn_removes_the_halt_the_last_build_left(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True, exist_ok=True)
    head = _git(tree, "rev-parse", "HEAD")
    halt = folder / "build.halt"
    halt.write_text(f"sub-task: 1.1\nstop: 3\nevidence: old\nhead: {head}\n")
    rescue = folder / "rescue.md"
    rescue.write_text("diagnosis\n")

    # why: the run sets up what a spawn needs on every host. 0142-models design D14.
    _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)

    assert "build 0001-todo" in _calls(calls)
    assert not halt.exists()
    assert rescue.is_file()


@pytest.mark.slow
def test_run_halts_when_a_worker_claims_what_disk_does_not_show(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("deny", "liar")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    # A halt file naming another head is stale: the halt line leaves it out. An
    # unreadable one answers its name.
    stale = root / ".minions" / "changes" / "0001-todo" / "build.halt"
    stale.parent.mkdir(parents=True, exist_ok=True)
    stale.write_bytes(b"\xff")
    halt = conduct["_build_halt"]
    assert halt(root / ".minions", tree, "0001-todo") == (
        "build.halt",
        "cannot be read: it is not UTF-8",
    )
    base = _git(root, "rev-parse", "HEAD")
    stale.write_text(f"sub-task: 9.9\nstop: 1\nevidence: old\nhead: {base}\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", "build 0001-todo", "rescue 0001-todo"]
    lines = _log(root)
    assert any(
        re.search(r" · finish — build · exit 0 · \d+s · load 0\.0$", line)
        for line in lines
    )
    assert any(
        line.endswith(
            " · 0001-todo · halt — build check fail — phase 1 unticked"
            " · denied: Bash(rm -rf build) · cause check-red"
        )
        for line in lines
    )

    fake("halt-0001-todo")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    logs = (root / ".minions" / "runs").glob("*.md")
    assert any(
        line.endswith(
            " · 0001-todo · halt — build check fail — phase 1 unticked · 1.1: 3"
            " · cause check-red"
        )
        for log in logs
        for line in log.read_text().splitlines()
    )

    _commit(
        tree,
        {"openspec/changes/0001-todo/tasks.md": "## Progress\n\n- [x] 1 — Todo\n"},
        "build",
    )
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    calls.unlink()
    fake()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    assert _calls(calls) == ["probe", *_judged(), "release 0001-todo"]
    assert _git(root, "tag", "-l") == "v0.1.0"

    other = tmp_path / "other"
    other.mkdir()
    second = _primary(other)
    _version(second, "0001-todo", "- [ ] 1 — Todo\n")
    calls.unlink()
    fake("liar-probe")
    assert (
        _main(conduct, second, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe"]
    assert _log(second)[-1].endswith(
        " · run · halt — halted run · blocked none · released none"
    )

    third = tmp_path / "third"
    third.mkdir()
    crashed = _primary(third)
    _version(crashed, "0001-todo", "- [ ] 1 — Todo\n")
    _version(crashed, "0002-marks", "- [ ] 1 — Marks\n")
    models = crashed / ".minions" / "changes" / "0001-todo"
    models.mkdir(parents=True)
    (models / "models.toml").write_bytes(b"\xff")
    calls.unlink()
    fake()
    assert (
        _main(conduct, crashed, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    # A bad byte halts its version alone: the other goes on to its release.
    assert "build 0001-todo" not in _calls(calls)
    assert "release 0002-marks" in _calls(calls)
    lines = _log(crashed)
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — changes/0001-todo/models.toml:"
            " it is not UTF-8 · cause other"
        )
        for line in lines
    )
    assert not any(" · run · halt — conduct.py failed: " in line for line in lines)
    halted = " · run · halt — halted 0001-todo · blocked none · released v0.1.0"
    assert halted in lines[-1]


@pytest.mark.slow
def test_a_rescue_fixes_a_plan_halt_in_its_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-fix")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "rescue 0001-todo",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    grep = ("--grep=amend the change", "0001-todo")
    amend = _git(root, "log", "-1", "--format=%H", *grep)[:7]
    lines = _log(root)
    assert any(
        line.endswith(
            " · 0001-todo · halt — build check fail — phase 1 unticked · 1.1: 3"
            " · cause check-red"
        )
        for line in lines
    )
    assert any(
        line.endswith(f" · run · rescue — 0001-todo: fixed · 1.1 · {amend}")
        for line in lines
    )
    assert lines[-1].endswith(" · run · done — released v0.1.0")
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    halt = next(i for i, line in enumerate(said) if " · 0001-todo · halt — " in line)
    assert said.index(f"0001-todo · rescued 1.1 · {amend}") > halt


def test_the_notes_open_only_as_one_regular_file(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    notes = folder / "build-notes.md"
    outside = tmp_path / "operator.md"
    outside.write_text("line\n" * 60)

    def plant_link() -> None:
        os.link(outside, notes)

    def plant_pipe() -> None:
        os.mkfifo(notes)

    # A hard link, a folder and a pipe halt the version at the count and at the trim.
    for plant in (plant_link, notes.mkdir, plant_pipe):
        plant()
        for flags in (os.O_RDONLY, os.O_RDWR):
            with pytest.raises(
                conduct["Stop"], match=r"build-notes\.md (is not|cannot)"
            ):
                halting(conduct, conduct["mflib"].marks.open_notes)(
                    root, "0001-todo", flags
                )
        with pytest.raises(conduct["Stop"], match=r"build-notes\.md (is not|cannot)"):
            halting(conduct, conduct["mflib"].marks.note_lines)(root, "0001-todo")
        if notes.is_dir():
            notes.rmdir()
        else:
            notes.unlink()
    assert outside.read_text() == "line\n" * 60

    notes.write_text("a\nb\n")
    assert conduct["mflib"].marks.note_lines(root, "0001-todo") == 2


def test_a_phase_check_wants_its_line_ticked_and_none_before_it_unticked(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — One\n")
    version = conduct["Version"]("0001-todo", tree)
    tasks = "openspec/changes/0001-todo/tasks.md"

    def check(progress: str, phase: str) -> str | None:
        _commit(tree, {tasks: f"## Progress\n\n{progress}"}, "build")
        return conduct["_check_phase"](root, version, tree, phase)

    one, two, three = "- [x] 1 — One\n", "- [x] 2 — Two\n", "- [ ] 3 — Three\n"
    assert check(one + two + three, "2") is None
    assert check(one + two.replace("x", " ") + three, "2") == "phase 2 unticked"
    # An earlier phase unticked, or the phase's own line gone, fails too.
    assert check(one + three, "2") == "phase 2 gone from ## Progress"
    assert check(one.replace("x", " ") + two + three, "2") == "phase 1 unticked"


def test_a_build_spawn_line_names_its_phase(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D1.
    conduct = _conduct()
    command = [sys.executable, "-c", "pass"]
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "argv", lambda *given, **named: command)
    root = _primary(tmp_path)
    runs = root / ".minions" / "runs"
    runs.mkdir(parents=True)
    log = runlog.RunLog(runs, "20261101-100001")
    host = types.SimpleNamespace(
        repo=None,
        lines=None,
        executor="claude",
        log=log,
        runs=runs,
        primary=root,
        guard=threading.Lock(),
        outs={},
        claim=None,
        limited={},
        halts=[],
        budget=None,
        spent=0.0,
        tripped=False,
    )
    host.worker = lambda *given, **named: conduct["Run"].worker(host, *given, **named)
    models = ("claude", "opus", None)

    for station, phase in (
        ("build", "phase 2"),
        ("build", "close"),
        ("build", conduct["REPAIR_PHASE"]),
        ("release", None),
    ):
        spawned = conduct["Run"].spawn(
            host, "0001-a", station, root, "prompt", models, phase=phase
        )
        assert spawned == []

    spawns = [
        line.split(" · spawn — ")[1]
        for line in log.path.read_text().splitlines()
        if " · spawn — " in line
    ]
    assert spawns == [
        "build · phase 2 · model opus · load 0.0",
        "build · close · model opus · load 0.0",
        "build · repair · model opus · load 0.0",
        "release · model opus · load 0.0",
    ]
    assert host.halts == []


def _worker_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, load: Callable[[], Any]
) -> list[str]:
    """Run one worker and the converge script's pair; return the lines they log.

    `load` replaces `os.getloadavg`. Why: 0148-run-fields design D6.
    """
    conduct = _conduct()
    command = [sys.executable, "-c", "pass"]
    monkeypatch.setitem(
        conduct["main"].__globals__, "argv", lambda *given, **named: command
    )
    monkeypatch.setattr(os, "getloadavg", load)
    root = _primary(tmp_path)
    runs = root / ".minions" / "runs"
    runs.mkdir(parents=True)
    log = runlog.RunLog(runs, "20261101-100001")
    host = types.SimpleNamespace(
        repo=None,
        lines=None,
        executor="claude",
        log=log,
        runs=runs,
        primary=root,
        guard=threading.Lock(),
        outs={},
        claim=None,
        limited={},
        converge=lambda *given, **named: 0,
        budget=None,
        spent=0.0,
        tripped=False,
    )
    conduct["Run"].worker(
        host, "0001-a", "build", root, "prompt", ("claude", "m", None)
    )
    conduct["Run"].conducted(host, "0001-a", root, {}, False)
    return [line.split(" · ", 1)[1] for line in log.path.read_text().splitlines()[2:]]


def test_a_spawn_and_finish_end_with_the_load(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D2.
    lines = _worker_lines(tmp_path, monkeypatch, lambda: (3.14, 0.0, 0.0))

    assert lines[0] == "0001-a · spawn — build · model m · load 3.1"
    assert re.fullmatch(
        r"0001-a · finish — build · exit 0 · \d+s · load 3\.1", lines[1]
    )


def test_a_load_that_cannot_be_read_leaves_the_field_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D2.
    def unreadable() -> tuple[float, float, float]:
        raise OSError(errno.EIO, "no load")

    lines = _worker_lines(tmp_path, monkeypatch, unreadable)

    assert lines[0] == "0001-a · spawn — build · model m"
    assert re.fullmatch(r"0001-a · finish — build · exit 0 · \d+s", lines[1])
    assert lines[2] == "0001-a · spawn — converge · script"
    assert re.fullmatch(r"0001-a · finish — converge · exit 0 · \d+s", lines[3])


def test_the_converge_script_pair_ends_with_the_load(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D2.
    lines = _worker_lines(tmp_path, monkeypatch, lambda: (0.96, 0.0, 0.0))

    assert lines[2] == "0001-a · spawn — converge · script · load 1.0"
    assert re.fullmatch(
        r"0001-a · finish — converge · exit 0 · \d+s · load 1\.0", lines[3]
    )


@pytest.mark.slow
def test_a_build_runs_a_worker_per_phase(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("notes-0001-todo")
    root = _primary(tmp_path)
    progress = "- [ ] 1 — One · moderate\n- [ ] 2 — Two · hard\n- [ ] 3 — Three\n"
    _version(root, "0001-todo", progress)
    opus = '[build]\nmodel = "claude-opus-5-5"\n'
    sonnet = '[build.moderate]\nmodel = "claude-sonnet-5-5"\neffort = "high"\n'
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text(opus + sonnet)

    def run(at: Path, code: int) -> list[str]:
        assert (
            _main(conduct, at, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )
        return _log(at)

    lines = run(root, 0)

    build = "build 0001-todo with phase="
    called = calls.read_text().splitlines()
    assert called[:5] == [
        "probe",
        *(f"{build}{phase}" for phase in ("1", "2", "3", "close")),
    ]
    assert sorted(called[5:7]) == _judged()
    assert called[7:] == ["release 0001-todo"]

    # The moderate phase and the close build on `[build.moderate]`; the hard and the
    # unrated on `[build]`'s model.
    def spawned(lines: list[str]) -> list[str]:
        return [
            line.split(" · spawn — build · ")[1]
            for line in lines
            if " · spawn — build · " in line
        ]

    on = (
        "model claude-sonnet-5-5 · effort high · load 0.0",
        "model claude-opus-5-5 · load 0.0",
    )
    assert spawned(lines) == [
        f"phase 1 · {on[0]}",
        f"phase 2 · {on[1]}",
        f"phase 3 · {on[1]}",
        f"close · {on[0]}",
    ]
    # One gate after the last phase, none after the others, and the close's: each a
    # start and a result. Converge's gates, before round 1 and at its close, follow.
    events = [
        line.split(" · 0001-todo · ")[1].split(" · ")[0]
        for line in lines
        if " · 0001-todo · spawn — build" in line or " · check — gate" in line
    ]
    assert events == (
        ["spawn — build"] * 3
        + ["check — gate"] * 2
        + ["spawn — build"]
        + ["check — gate"] * 2
        + ["check — gate"] * 2
    )
    # Each phase appends 50 lines; the conductor keeps 40 of each.
    notes = (folder / "build-notes.md").read_text().splitlines()
    sections = [i for i, line in enumerate(notes) if line.startswith("## ")]
    assert sections == [0, 40, 80]
    assert len(notes) == 120
    assert [notes[i] for i in sections] == ["## 1 — One", "## 2 — Two", "## 3 — Three"]
    kept = " · 0001-todo · notes — phase 1: kept 40 of 50 lines"
    assert any(line.endswith(kept) for line in lines)

    # With no `[build.moderate]`, every phase builds on `[build]`'s model.
    (tmp_path / "plain").mkdir()
    plain = _primary(tmp_path / "plain")
    _version(plain, "0001-todo", progress)
    models = plain / ".minions" / "changes" / "0001-todo" / "models.toml"
    models.parent.mkdir(parents=True)
    models.write_text(opus)
    calls.unlink()
    fake()
    plain_phases = ("phase 1", "phase 2", "phase 3", "close")
    assert spawned(run(plain, 0)) == [f"{each} · {on[1]}" for each in plain_phases]

    # A `[build.moderate]` naming an effort alone keeps `[build]`'s model.
    (tmp_path / "effort").mkdir()
    effort = _primary(tmp_path / "effort")
    _version(effort, "0001-todo", "- [ ] 1 — One · moderate\n")
    models = effort / ".minions" / "changes" / "0001-todo" / "models.toml"
    models.parent.mkdir(parents=True)
    models.write_text(opus + '[build.moderate]\neffort = "medium"\n')
    calls.unlink()
    fake()
    assert spawned(run(effort, 0)) == [
        f"{each} · model claude-opus-5-5 · effort medium · load 0.0"
        for each in ("phase 1", "close")
    ]

    # A phase that dies after its notes still has them cut.
    (tmp_path / "died").mkdir()
    died = _primary(tmp_path / "died")
    _version(died, "0001-todo", "- [ ] 1 — One\n")
    calls.unlink()
    fake("notes-0001-todo", "dies-phase-1")
    lines = run(died, 1)
    trimmed = died / ".minions" / "changes" / "0001-todo" / "build-notes.md"
    assert len(trimmed.read_text().splitlines()) == 40
    assert any(
        line.endswith(" · notes — phase 1: kept 40 of 50 lines") for line in lines
    )

    # A link at the notes halts the version before a phase spawn, writing nothing.
    (tmp_path / "linked").mkdir()
    linked = _primary(tmp_path / "linked")
    _version(linked, "0001-todo", "- [ ] 1 — One\n")
    planted = linked / ".minions" / "changes" / "0001-todo"
    planted.mkdir(parents=True)
    (planted / "elsewhere.md").write_text("x\n")
    (planted / "build-notes.md").symlink_to(planted / "elsewhere.md")
    calls.unlink()
    fake()
    lines = run(linked, 1)
    assert not any(call.startswith("build") for call in _calls(calls))
    assert any(
        " · 0001-todo · halt — " in line and "build-notes.md is a link" in line
        for line in lines
    )
    assert (planted / "elsewhere.md").read_text() == "x\n"

    # A phase that leaves a link there halts the version at the trim.
    (tmp_path / "left").mkdir()
    left = _primary(tmp_path / "left")
    _version(left, "0001-todo", "- [ ] 1 — One\n")
    calls.unlink()
    fake("notes-link-0001-todo")
    lines = run(left, 1)
    assert calls.read_text().splitlines() == ["probe", f"{build}1"]
    assert any(
        " · 0001-todo · halt — " in line and "build-notes.md is a link" in line
        for line in lines
    )


@pytest.mark.slow
def test_a_halt_in_a_phase_resumes_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("halt-phase-2", "rescue-fix")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — One\n- [ ] 2 — Two\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    build = "build 0001-todo with phase="
    called = calls.read_text().splitlines()
    assert called[:6] == [
        "probe",
        f"{build}1",
        f"{build}2",
        "rescue 0001-todo",
        f"{build}2",
        f"{build}close",
    ]
    assert sorted(called[6:8]) == _judged()
    assert called[8:] == ["release 0001-todo"]

    # A phase spawn that ticks nothing halts: no phase runs twice without an amend.
    idle = tmp_path / "idle"
    idle.mkdir()
    lone = _primary(idle)
    _version(lone, "0001-todo", "- [ ] 1 — One\n")
    calls.unlink()
    fake("idle-phase-1")
    assert (
        _main(conduct, lone, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert calls.read_text().splitlines().count(f"{build}1") == 1
    assert any(
        line.endswith(
            " · 0001-todo · halt — build check fail — phase 1 unticked"
            " · cause check-red"
        )
        for line in _log(lone)
    )


@pytest.mark.slow
def test_a_rescue_amends_at_amend_needed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()

    def run(root: Path, code: int) -> list[str]:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )
        return _log(root)

    def fixed(root: Path) -> str:
        grep = ("--grep=amend the change", "0001-todo")
        amend = _git(root, "log", "-1", "--format=%H", *grep)[:7]
        return f" · run · rescue — 0001-todo: fixed · converge-halted · {amend}"

    def halted(root: Path, card: str) -> Path:
        tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
        head = _git(tree, "rev-parse", "HEAD")
        _done(root, "0001-todo", head)
        _amend_needed(root, "0001-todo", head, card)
        return tree

    calls = fake("amend-halts", "rescue-prose")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    lines = run(root, 0)
    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "converge-fix-r1 0001-todo",
        "rescue 0001-todo",
        *_judged(round_=2),
        "release 0001-todo",
    ]
    assert any(line.endswith(fixed(root)) for line in lines)
    assert lines[-1].endswith(" · run · done — released v0.1.0")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    assert re.match(
        r"# 0001-todo — converge status\n\n## Run 2 — .* · amend\n", log.read_text()
    )

    # Halted so on disk at the run's start, beside a version that builds, it gets
    # the same through the entry rescue.
    (tmp_path / "entry").mkdir()
    entry = _primary(tmp_path / "entry")
    halted(entry, "R1")
    _version(entry, "0002-marks", "- [ ] 1 — Marks\n")
    calls.unlink()
    lines = run(entry, 0)
    made = _calls(calls)
    assert "build 0001-todo" not in made
    assert made.count("converge-conformance-r2 0001-todo") == 1
    assert {"rescue 0001-todo", "release 0001-todo", "release 0002-marks"} <= set(made)
    assert any(" · 0001-todo · halt — converge-halted — " in line for line in lines)
    assert any(line.endswith(fixed(entry)) for line in lines)
    assert sorted(_git(entry, "tag", "-l").split()) == ["v0.1.0", "v0.2.0"]

    # Halted so as the run's only version, it is not stuck: its thread starts for
    # the entry rescue.
    (tmp_path / "alone").mkdir()
    alone = _primary(tmp_path / "alone")
    halted(alone, "R1")
    calls.unlink()
    lines = run(alone, 0)
    assert _calls(calls) == [
        "probe",
        "rescue 0001-todo",
        *_judged(round_=2),
        "release 0001-todo",
    ]
    assert any(line.endswith(fixed(alone)) for line in lines)
    assert lines[-1].endswith(" · run · done — released v0.1.0")

    # Alone with its rescue skipped, it is stuck again: the run starts no worker.
    (tmp_path / "skipped").mkdir()
    skipped = _primary(tmp_path / "skipped")
    halted(skipped, "R1")
    table = skipped / ".minions" / "changes" / "0001-todo" / "models.toml"
    table.write_text("[rescue]\nskip = true\n")
    calls.unlink()
    lines = run(skipped, 1)
    assert _calls(calls) == []
    assert any(" · 0001-todo · halt — converge-halted — " in line for line in lines)

    # A blocking security card is a diagnosis: the run takes no amend for it.
    (tmp_path / "security").mkdir()
    secure = _primary(tmp_path / "security")
    halted(secure, "S1")
    _version(secure, "0002-marks", "- [ ] 1 — Marks\n")
    calls.unlink(missing_ok=True)
    fake("rescue-prose")
    lines = run(secure, 1)
    assert "rescue 0001-todo" in _calls(calls)
    assert "release 0001-todo" not in _calls(calls)
    design = "openspec/changes/0001-todo/design.md"
    assert any(
        line.endswith(f" · 0001-todo · halt — rescue touched {design} · cause other")
        for line in lines
    )
    assert not any(" · run · rescue — " in line for line in lines)
    # Its refused amend carries a `Rescue:` trailer: it is reset off `HEAD`, and no
    # answer stands on disk.
    assert any(
        line.endswith(f" dropped: rescue touched {design}")
        and " · 0001-todo · reset — rescue commit " in line
        for line in lines
    )
    assert not any(" · halt — rescue answered its halt — " in line for line in lines)
    blocks, minions = conduct["_security_blocks"], secure / ".minions"
    assert blocks(minions, "0001-todo", "halt — amend needed — R1 S1 · head a")
    assert not blocks(minions, "0001-todo", "halt — amend needed — R1 · head a")
    assert blocks(minions, "0009-none", "halt — amend needed — R1 · head a")
    # An adversarial card of another category is no security card; an unread one is.
    adversarial = minions / "changes" / "0001-todo" / "adversarial.md"
    card = adversarial.read_text()
    adversarial.write_text(
        card.replace("· adversarial · security", "· adversarial · stability")
    )
    assert not blocks(minions, "0001-todo", "halt — amend needed — S1 · head a")
    adversarial.write_text(
        card.replace("· adversarial · security — why.", "· adversarial")
    )
    assert blocks(minions, "0001-todo", "halt — amend needed — S1 · head a")
    adversarial.write_text(
        card.replace(
            "· adversarial · security — why.",
            "· adversarial · security (exposure of secrets) — why.",
        )
    )
    assert blocks(minions, "0001-todo", "halt — amend needed — S1 · head a")


def test_a_link_planted_after_the_removal_truncates_no_models_file(
    tmp_path: Path,
) -> None:
    # A hard link planted before the write: the name is replaced, the other kept.
    # Why: 0119-debt-paydown-3b design D5; 0142-models design D8.
    conduct = _conduct()
    root = _primary(tmp_path)
    victim = tmp_path / "victim.md"
    victim.write_text("keep me\n")

    def write(primary: Path, change: str, text: str) -> None:
        try:
            mflib.modelsfile.write(primary, change, text)
        except mflib.statefile.WriteFailed as error:
            raise conduct["_unwritten"](change, error) from None

    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    os.link(victim, folder / "models.toml")
    write(root, "0001-todo", "[build]\n")
    assert (folder / "models.toml").read_text() == "[build]\n"
    assert victim.read_text() == "keep me\n"
    # A folder at the file is a write that fails: the cut stops with exit 2.
    (folder / "models.toml").unlink()
    (folder / "models.toml").mkdir()
    with pytest.raises(conduct["Stop"]) as stopped:
        write(root, "0001-todo", "[build]\n")
    assert stopped.value.code == 2


def test_a_stub_bars_no_rescue(tmp_path: Path) -> None:
    # A stub is a clean findings file at `HEAD` with no card: no reader changed.
    # Why: 0105-converge-switches design D2, D3.
    conduct = _conduct()
    root = _primary(tmp_path)
    minions = root / ".minions"
    folder = minions / "changes" / "0001-todo"
    head = _git(root, "rev-parse", "HEAD")
    _findings(root, "0001-todo", head, roles=("conformance",))
    stub = folder / "adversarial.md"
    halt = "halt — amend needed — R1 · head a"
    unjudged, blocks, held = (
        conduct[name] for name in ("_unjudged", "_security_blocks", "_security_held")
    )
    assert unjudged(minions, root, "0001-todo") == "no adversarial findings file"
    assert blocks(minions, "0001-todo", halt)
    assert held(minions, "0001-todo", halt)

    script = _REPO / "skills" / "mf-converge" / "scripts" / "skip_stub.py"
    done = subprocess.run(
        [sys.executable, str(script), str(stub), "1"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stdout
    assert unjudged(minions, root, "0001-todo") is None
    assert not blocks(minions, "0001-todo", halt)
    assert not held(minions, "0001-todo", halt)


def test_a_decided_amend_needs_no_trailer_under_the_switch(tmp_path: Path) -> None:
    # Under the switch a decided amend stands on its `Rescue:` trailer alone; with no
    # switch it is still refused. Why: 0145-halts-alone design D1.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    amend, switch = conduct["_amend"], ("tasks.md", "design.md", "proposal.md")
    start = _git(tree, "rev-parse", "HEAD")
    design = "openspec/changes/0001-todo/design.md"
    message = "docs(0001-todo): amend the change directory\n\nRescue: R1"
    _commit(tree, {design: "## Decisions\n\n| D1 | the card's fix |\n"}, message)
    head = _git(tree, "rev-parse", "HEAD")
    assert amend(tree, "0001-todo", start, switch) == (head, "", True)
    assert amend(tree, "0001-todo", start, switch[:2]) == (
        None,
        f"rescue changed a decision: {design}",
        False,
    )


@pytest.mark.slow
def test_a_refused_amend_is_reset_off_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A refused amend whose commits each carry `Rescue:` is reset off `HEAD`, on a
    # tree clean before and after. Why: 0145-halts-alone design D2.
    conduct = _conduct()
    fake("halt-0001-todo", "rescue-decides")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    cut = _git(tree, "rev-parse", "HEAD")
    run = ("run", "--executor", "claude")
    assert _main(conduct, root, *run, monkeypatch=monkeypatch) == 1
    lines = _log(root)
    design = "openspec/changes/0001-todo/design.md"
    assert _git(tree, "rev-parse", "HEAD") == cut
    assert re.search(
        r" · 0001-todo · reset — rescue commit [0-9a-f]{7} dropped: rescue changed a"
        f" decision: {design}$",
        lines[-4],
    )
    assert lines[-3].endswith(
        f" · 0001-todo · halt — rescue changed a decision: {design} · cause other"
    )

    # A trailer-less amend reads as the person's: it stays at `HEAD`.
    fake("halt-0001-todo", "rescue-decides", "rescue-person-amends")
    assert _main(conduct, root, *run, monkeypatch=monkeypatch) == 1
    assert _git(tree, "rev-parse", "HEAD") != cut
    assert not any(" · reset — " in line for line in _log(root))

    # The rescue's own commit, then work left in the tree when `dirty` names it.
    _git(tree, "reset", "-q", "--hard", cut)
    conductor = conduct["Run"](root, "claude")
    version = conduct["find_version"](root, "0001-todo")
    conductor.read_plan([version])
    amends = ("tasks.md", "design.md")
    message = "docs(0001-todo): amend the change directory\n\nRescue: R1"

    def rescuing(dirty: bool) -> Callable[..., object]:
        def spawned(*args: object) -> object:
            _commit(
                tree, {design: "## Decisions\n\n| D1 | the card's fix |\n"}, message
            )
            if dirty:
                (tree / "work.py").write_text("x = 1\n")
            return object()

        return spawned

    monkeypatch.setattr(conductor, "spawn", rescuing(False))
    assert not conductor.rescue(version, "1.1", amends)
    assert _git(tree, "rev-parse", "HEAD") == cut

    # A tree dirty at the reset holds the build's work: the amend stays.
    monkeypatch.setattr(conductor, "spawn", rescuing(True))
    assert not conductor.rescue(version, "1.2", amends)
    assert _git(tree, "rev-parse", "HEAD") != cut
    (tree / "work.py").unlink()

    # A tree dirty at the spawn holds the build's work too.
    _git(tree, "reset", "-q", "--hard", cut)
    (tree / "work.py").write_text("x = 1\n")
    monkeypatch.setattr(conductor, "spawn", rescuing(False))
    assert not conductor.rescue(version, "1.3", amends)
    assert _git(tree, "rev-parse", "HEAD") != cut

    # A rescue that moved `HEAD` off its start is no amend to drop: `HEAD` stays.
    _git(tree, "reset", "-q", "--hard", cut)

    def rewinding(*args: object) -> object:
        _git(tree, "reset", "-q", "--hard", f"{cut}~1")
        return object()

    monkeypatch.setattr(conductor, "spawn", rewinding)
    conductor.rescues.clear()
    assert not conductor.rescue(version, "1.1", amends)
    assert _git(tree, "rev-parse", "HEAD") == _git(tree, "rev-parse", f"{cut}~1")


@pytest.mark.slow
def test_a_rescue_decides_under_the_switch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()

    def run(code: int) -> list[str]:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )
        return _log(root)

    calls = fake("amend-halts", "rescue-decides")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    table = root / ".minions" / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text('decide = "recommended"\n[build]\n')
    lines = run(0)
    assert "rescue 0001-todo with decide=recommended" in _calls(calls)
    grep = ("--grep=amend the change", "0001-todo")
    amend = _git(root, "log", "-1", "--format=%H", *grep)[:7]
    assert any(
        line.endswith(
            f" · run · rescue — 0001-todo: decided · converge-halted · {amend}"
        )
        for line in lines
    )
    assert lines[-1].endswith(" · run · done — released v0.1.0 · decided 0001-todo")
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    assert f"0001-todo · decided converge-halted · {amend}" in said

    # Without the switch, the same amend is refused, naming the decision, and reset.
    calls.unlink()
    fake("halt-0002-marks", "rescue-decides")
    tree = _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    cut = _git(tree, "rev-parse", "HEAD")
    lines = run(1)
    assert _calls(calls) == ["probe", "build 0002-marks", "rescue 0002-marks"]
    design = "openspec/changes/0002-marks/design.md"
    assert lines[-3].endswith(
        f" · 0002-marks · halt — rescue changed a decision: {design} · cause other"
    )
    assert _git(tree, "rev-parse", "HEAD") == cut
    decision = "## Decisions\n\n| D1 | the card's fix |\n"
    decides = "docs(0002-marks): amend the change directory\n\nRescue: R1"
    _commit(tree, {design: decision}, f"{decides}\nDecided-by: rescue")
    conductor = conduct["Run"](root, "claude")
    conductor.decided += ["0001-todo", "0001-todo"]
    assert conductor.closing() == (
        "halted none · blocked none · released none · decided 0001-todo"
    )

    # Under the switch, a decided amend stands with or without `Decided-by: rescue`,
    # and an edit of `proposal.md` decides too.
    amend, switch = conduct["_amend"], ("tasks.md", "design.md", "proposal.md")
    decided = _git(tree, "rev-parse", "HEAD")
    assert amend(tree, "0002-marks", f"{decided}~1", switch) == (decided, "", True)
    message = "docs(0002-marks): amend the change directory\n\nRescue: 1.1"
    _commit(tree, {design: "## Decisions\n\n| D1 | another fix |\n"}, message)
    head = _git(tree, "rev-parse", "HEAD")
    assert amend(tree, "0002-marks", decided, switch) == (head, "", True)
    _git(tree, "reset", "-q", "--hard", decided)
    proposal = "openspec/changes/0002-marks/proposal.md"
    _commit(
        tree, {proposal: "---\nbump: patch\n---\n"}, f"{message}\nDecided-by: rescue"
    )
    head = _git(tree, "rev-parse", "HEAD")
    assert amend(tree, "0002-marks", decided, switch) == (head, "", True)

    # A copy of the section above the real one, CRLF lines or a heading that only
    # starts `## Decisions` hide no edit of a decision.
    decisions = conduct["_decisions"]
    real = "## Context\n\n## Decisions\n\n| D1 | a fix |\n\n## Tests\n"
    hidden = (
        "## Context\n\n## Decisions\n\n| D1 | a fix |\n\n## Earlier\n\n"
        "## Decisions\n\n| D1 | another fix |\n\n## Tests\n"
    )
    assert decisions(real) != decisions(hidden)
    crlf = real.replace("\n", "\r\n")
    assert decisions(crlf) != decisions(crlf.replace("a fix", "another fix"))
    spaced = real.replace("## Decisions", "## Decisions ")
    assert decisions(spaced) != decisions(spaced.replace("a fix", "another fix"))

    # A fix note closing an entry is no decision change, CRLF lines too; an edit of the
    # entry's words, or a note followed by a line of words, still is.
    entry = "## Decisions\n\n### D1\n\nRead the branch.\n\n## Tests\n"
    noted = entry.replace(
        "branch.\n", "branch.\n\nFix note (2026-11-08, R2): reads refs/heads.\n"
    )
    assert decisions(entry) == decisions(noted)
    assert decisions(entry.replace("\n", "\r\n")) == decisions(
        noted.replace("\n", "\r\n")
    )
    assert decisions(noted) != decisions(noted.replace("branch", "tag"))
    assert decisions(entry) != decisions(
        noted.replace("heads.\n", "heads.\nMore words.\n")
    )

    # An amend without the switch that appends a note is no decision change.
    _commit(tree, {design: entry}, "build")
    built = _git(tree, "rev-parse", "HEAD")
    _commit(tree, {design: noted}, message)
    head = _git(tree, "rev-parse", "HEAD")
    assert amend(tree, "0002-marks", built, ("tasks.md", "design.md")) == (
        head,
        "",
        False,
    )


def test_a_dedent_inside_a_decision_is_no_decision() -> None:
    decisions = _conduct()["_decisions"]
    indented = "## Decisions\n\n### D4\n\nRun:\n\n    make gate\n\n## Tests\n"
    dedented = indented.replace("    make gate", "make gate")
    assert decisions(indented) == decisions(dedented)
    rewrapped = indented.replace("Run:\n\n", "Run:\n\n\n")
    assert decisions(indented) == decisions(rewrapped)
    reworded = indented.replace("Run:", "Run it:")
    assert decisions(indented) != decisions(reworded)
    changed = indented.replace("make gate", "make check")
    assert decisions(indented) != decisions(changed)
    # A heading folded into the line before it is a change; a re-wrap is none.
    two = "## Decisions\n\n### D1\n\nOne.\n\n### D2\n\nTwo.\n\n## Tests\n"
    assert decisions(two) != decisions(two.replace("One.\n\n###", "One. ###"))
    assert decisions(two) != decisions(two.replace("\n\n## Tests", " ## Tests"))
    assert decisions(two) == decisions(two.replace("One.\n\n", "One.\n\n\n"))


@pytest.mark.slow
def test_an_amend_during_a_rescue_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("amend-halts", "rescue-person-amends")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    # As a rescue that wrote rescue.md, the change is diagnosed when the hold runs.
    hold = conduct["Run"].hold
    held: list[tuple[bool, bool]] = []

    def diagnosed(self: object, version: object, tree: Path, before: str) -> bool:
        marked: set[str] = vars(self)["diagnosed"]
        marked.add("0001-todo")
        going: bool = hold(self, version, tree, before)
        held.append((going, "0001-todo" in marked))
        return going

    monkeypatch.setattr(conduct["Run"], "hold", diagnosed)

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    assert held == [(True, False)]

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "converge-fix-r1 0001-todo",
        "rescue 0001-todo",
        *_judged(round_=2),
        "release 0001-todo",
    ]
    grep = ("--grep=amend the change", "0001-todo")
    amend = _git(root, "log", "-1", "--format=%H", *grep)[:7]
    lines = _log(root)
    assert any(
        line.endswith(f" · run · rescue — 0001-todo: amended · {amend}")
        for line in lines
    )
    assert lines[-1].endswith(" · run · done — released v0.1.0")


def test_a_drift_amend_answers_its_halt(tmp_path: Path) -> None:
    # Step 9's `amend needed` halt on an open drift card, both findings files clean at
    # its head, is answered by the rescue's amend past that head and not at the head.
    # Why: 0087-drift-amends design D4, D5.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    design = "openspec/changes/0001-todo/design.md"
    _commit(tree, {design: "## Context\n"}, "build")
    head = _git(tree, "rev-parse", "HEAD")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    for role in ("conformance", "adversarial"):
        text = f"---\nverdict: clean\nhead: {head}\nround: 1\n---\n"
        if role == "conformance":
            text += (
                "\n- **R6 — a finding**\n"
                "  - **Priority:** drift · conformance · maintainability — why.\n"
                f"  - **Fix:** amend `{design}`'s prose · size: one line.\n"
                "  - **Status:** open\n"
            )
        (folder / f"{role}.md").write_text(text)
    (folder / "status_log.md").write_text(
        "# t\n\n## Run 1 — d\n"
        f"10:00:01 · round 1 · halt — amend needed — R6 · head {head}\n"
        "10:00:00 · round 1 · start — base a · head b\n"
    )
    answered, runs = conduct["_answered"], root / ".minions"
    halt = conduct["_converge_halt"](runs, "0001-todo")
    assert halt == f"10:00:01 · round 1 · halt — amend needed — R6 · head {head}"
    assert not answered(runs, tree, "0001-todo", halt)

    message = "docs(0001-todo): amend the change directory\n\nfix\n\nRescue: R6"
    _commit(tree, {design: "## Context\n\nThe amended prose.\n"}, message)
    assert answered(runs, tree, "0001-todo", halt)


@pytest.mark.slow
def test_a_halt_answered_on_disk_comes_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    globals_ = conduct["main"].__globals__
    globals_["REJOIN_POLL"] = 0.1
    work = globals_["work"]

    # A worker in the second version's tree is killed as at a timeout.
    def timed_out(
        command: list[str],
        cwd: Path,
        out: Path | int,
        claim: Path | None,
        timeout: float | None = None,
    ) -> tuple[int, bool]:
        if cwd.name == "0003-late":
            return -9, True
        return work(command, cwd, out, claim, timeout=timeout)

    globals_["work"] = timed_out
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls = fake("liar-0001-todo", "hold-0002-marks")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    _version(root, "0003-late", "- [ ] 1 — Late\n")

    def fix() -> None:
        fake("hold-0002-marks")
        tasks = tree / "openspec/changes/0001-todo/tasks.md"
        _commit(tree, {str(tasks): "## Progress\n\n- [x] 1 — Todo\n"}, "a fix")
        _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))

    halted = (" · 0001-todo · halt — ", " · 0003-late · halt — ")
    join = _when_logged(root, halted, fix, hold)
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    join()

    lines = _log(root)
    assert any(" · run · rejoin — 0001-todo: " in line for line in lines)
    assert not any(" · run · rejoin — 0003-late" in line for line in lines)
    assert {"release 0001-todo", "release 0002-marks"} <= set(_calls(calls))
    assert lines[-1].endswith(
        " · run · halt — halted 0003-late · blocked none · released v0.1.0 v0.2.0"
        " · needs 0003-late a fix"
    )

    # With no thread live, a read that raised is replaced, and a change read once
    # holds the run a poll more, until two polls a wait apart read it the same.
    conductor = conduct["Run"](root, "claude")
    halted_at = ("build", "phase 1 unticked", "a")
    reads = [None, halted_at, ("converge", "x", "b"), *[("converge", "y", "b")] * 2]
    polled: list[str] = []
    sleep = time.sleep

    def on_disk(change: str) -> tuple[str, str, str] | None:
        polled.append("read")
        return reads.pop(0) if reads else None

    def wait(seconds: float) -> None:
        polled.append("wait")
        sleep(seconds)

    conductor.on_disk = on_disk
    # The conductor's own sleeps alone: a git run's reap on a loaded machine sleeps too.
    clock = types.SimpleNamespace(**vars(time))
    clock.sleep = wait
    monkeypatch.setitem(globals_, "time", clock)
    conductor.halt("0003-late", "build timed out")
    taken: list[object] = []

    def take(version: object, threads: dict[str, threading.Thread]) -> bool:
        taken.append(version)
        conductor.halts.clear()
        return True

    conductor.take_back_safely = take
    assert not conductor.recheck({}) and not conductor.recheck({})
    conductor.join({})
    assert taken == [conduct["find_version"](root, "0003-late")] and reads == []
    assert polled[-3:] == ["read", "wait", "read"]
    # A request taken at a poll's bottom waits out the poll, then reads its top.
    answers = [False, True, False, False]
    polled.clear()

    def requested(threads: dict[str, threading.Thread]) -> bool:
        answer = answers.pop(0)
        polled.append(f"take {answer}")
        return answer

    conductor.take_requests = requested
    conductor.join({})
    assert answers == []
    assert polled[polled.index("take True") + 1 :][:2] == ["wait", "take False"]
    # A failed read of the open versions takes nothing, and the log says why.
    conductor.halt("0003-late", "build timed out")
    listed = globals_["open_versions"]

    def broken(primary: Path) -> list[Any]:
        raise OSError("planted")

    globals_["open_versions"] = broken
    try:
        assert not conductor.recheck({})
    finally:
        globals_["open_versions"] = listed
    said = conductor.log.path.read_text().splitlines()
    assert said[-1].endswith(" · run · rejoin — skipped — planted")
    # A diagnosed version taken back needs what its next halt needs.
    conductor.diagnosed.add("0003-late")
    conductor.probed.add("claude")
    assert conductor.admit(conduct["find_version"](root, "0003-late"))
    conductor.halt("0003-late", "build timed out")
    assert conductor.needs() == " · needs 0003-late a fix"


@pytest.mark.slow
def test_a_rescue_diagnoses_a_decision_halt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-diagnose")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", "build 0001-todo", "rescue 0001-todo"]
    lines = _log(root)
    diagnosis = ".minions/changes/0001-todo/rescue.md"
    assert any(
        line.endswith(f" · run · rescue — 0001-todo: diagnosed · {diagnosis}")
        for line in lines
    )
    assert any(
        line.endswith(
            f" · 0001-todo · halt — rescue diagnosed — {diagnosis} · cause other"
        )
        for line in lines
    )
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    first, second, final = (line for line in lines if " · 0001-todo · halt — " in line)
    assert said[-5:] == [
        first,
        f"0001-todo · diagnosed {diagnosis}",
        second,
        final,
        lines[-1],
    ]

    # The diagnosis an earlier rescue left is not this one's.
    calls.unlink()
    fake("halt-0001-todo")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe", "build 0001-todo", "rescue 0001-todo"]
    assert _log(root)[-3].endswith(
        " · 0001-todo · halt — rescue wrote no amend and no diagnosis · cause other"
    )

    # A rescue worker that fails halts as any worker does.
    fake("halt-0001-todo", "dies-rescue")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _log(root)[-3].endswith(
        " · 0001-todo · halt — rescue worker exit 1 · cause worker"
    )


@pytest.mark.slow
def test_a_rescue_outside_the_plan_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-wild")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", "build 0001-todo", "rescue 0001-todo"]
    assert _log(root)[-4].endswith(" dropped: rescue touched src.py")
    assert _log(root)[-3].endswith(
        " · 0001-todo · halt — rescue touched src.py · cause other"
    )
    assert not any(" · run · rescue — " in line for line in _log(root))

    # A rescue that rewrites the history its amend is judged against halts too.
    before = _git(tree, "rev-parse", "HEAD")[:7]
    fake("halt-0001-todo", "rescue-rewrite")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _log(root)[-3].endswith(
        f" · 0001-todo · halt — rescue moved HEAD off {before} · cause other"
    )

    # An amend is one commit with the amend's subject and trailer, and none at a
    # converge or integrate halt.
    amend, tasks = conduct["_amend"], "openspec/changes/0001-todo/tasks.md"
    start = _git(tree, "rev-parse", "HEAD")
    named = "docs(0001-todo): amend the change directory\n\nRescue: 1.1"
    _commit(tree, {tasks: "## Progress\n\n- [ ] 1 — Todo\n\nAmended.\n"}, named)
    assert amend(tree, "0001-todo", start, ("tasks.md",))[0]
    assert amend(tree, "0001-todo", start, ())[1] == f"rescue touched {tasks}"
    _git(tree, "commit", "-q", "--allow-empty", "-m", "an amend")
    head = _git(tree, "rev-parse", "HEAD")[:7]
    for since in (start, _git(tree, "rev-parse", "HEAD~1")):
        assert amend(tree, "0001-todo", since, ("tasks.md",)) == (
            None,
            f"rescue commit {head} is not one amend with a Rescue: trailer",
            False,
        )


@pytest.mark.slow
def test_a_sub_task_is_rescued_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-hollow")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    # Each hollow amend moves `HEAD`, so each halt is new, until the cap.
    # Why: 0147-amends-alone design D1.
    assert _calls(calls) == [
        "probe",
        *["build 0001-todo", "rescue 0001-todo"] * 3,
        "build 0001-todo",
    ]
    assert _log(root)[-3].endswith(
        " · 0001-todo · halt — build check fail — phase 1 unticked · 1.1: 3"
        " · rescued 1.1 1.1 1.1 · cause check-red"
    )

    # The fourth halt gets none, whatever its sub-task.
    conductor = conduct["Run"](root, "claude")
    conductor.rescues["0001-todo"] = ["1.1", "1.2", "1.3"]
    assert conductor.rescued("0001-todo", "2.1") == " · rescued 1.1 1.2 1.3"
    assert conductor.rescued("0001-todo", "1.2") == " · rescued 1.1 1.2 1.3"
    assert conductor.rescued("0002-marks", "1.1") == ""


@pytest.mark.slow
def test_rescue_skip_runs_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-fix")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    minions = root / ".minions"
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text("[rescue]\nskip = true\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", "build 0001-todo"]
    # The rescue runs on its own table, else the build's: an empty one is not absent.
    models = conduct["_models"]
    table.write_text('[build]\nmodel = "m"\n')
    assert models(minions, "0001-todo", "rescue", "claude") == ("claude", "m", None)
    table.write_text('[build]\nmodel = "m"\n[rescue]\n')
    assert models(minions, "0001-todo", "rescue", "claude") == ("claude", None, None)
    # A moderate phase's table runs on the build's executor, naming none of its own.
    # Why: 0102-build-per-phase design D5.
    table.write_text('[build]\nexecutor = "codex"\n[build.moderate]\nmodel = "m"\n')
    moderate = models(minions, "0001-todo", "build.moderate", "claude")
    assert moderate == ("codex", "m", None)
    table.write_text('[build.moderate]\nexecutor = "codex"\n')
    with pytest.raises(conduct["Stop"], match=r"build\.moderate names an executor"):
        models(minions, "0001-todo", "build.moderate", "claude")
    table.write_text('[build.moderate]\nmodel = "a;b"\n')
    with pytest.raises(conduct["Stop"], match="'a;b' is not a model or effort"):
        models(minions, "0001-todo", "build.moderate", "claude")
    # A table TOML cannot read halts, naming the file in the change's folder.
    table.write_text("[build\n")
    with pytest.raises(
        conduct["Stop"], match=r"halt — changes/0001-todo/models\.toml: "
    ):
        models(minions, "0001-todo", "rescue", "claude")


def test_a_build_close_table_names_no_executor(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    minions = root / ".minions"
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    models = conduct["_models"]
    # The close's table runs on the build's executor, naming none of its own.
    # Why: 0144-gate-outside design D1.
    table.write_text('[build]\nexecutor = "codex"\n[build.close]\nmodel = "m"\n')
    assert models(minions, "0001-todo", "build.close", "claude") == ("codex", "m", None)
    table.write_text('[build.close]\nexecutor = "codex"\n')
    said = r"conduct: halt — changes/0001-todo/models\.toml: build\.close names an exec"
    with pytest.raises(conduct["Stop"], match=said):
        models(minions, "0001-todo", "build.close", "claude")


@pytest.mark.slow
def test_the_close_runs_on_the_close_table_then_moderate_then_build(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    opus = '[build]\nmodel = "claude-opus-5-5"\n'
    moderate = '[build.moderate]\nmodel = "claude-sonnet-5-5"\neffort = "high"\n'
    close = '[build.close]\nmodel = "claude-haiku-5-5"\neffort = "low"\n'
    effort = '[build.close]\neffort = "low"\n'
    cases = {
        "build": (opus, "close · model claude-opus-5-5"),
        "moderate": (opus + moderate, "close · model claude-sonnet-5-5 · effort high"),
        "close": (
            opus + moderate + close,
            "close · model claude-haiku-5-5 · effort low",
        ),
        "key": (
            opus + moderate + effort,
            "close · model claude-sonnet-5-5 · effort low",
        ),
    }
    for name, (table, want) in cases.items():
        (tmp_path / name).mkdir()
        root = _primary(tmp_path / name)
        _version(root, "0001-todo", "- [ ] 1 — One\n")
        models = root / ".minions" / "changes" / "0001-todo" / "models.toml"
        models.parent.mkdir(parents=True)
        models.write_text(table)
        code = _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )
        assert code == 0, name
        spawns = [
            line.split(" · spawn — build · ")[1]
            for line in _log(root)
            if " · spawn — build · " in line
        ]
        assert spawns[-1] == f"{want} · load 0.0", name


def _close(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> tuple[int, list[str]]:
    """Run `conduct.py close 0001-todo` in `root`; return its exit and printed lines."""
    capsys.readouterr()
    code = _main(_conduct(), root, "close", "0001-todo", monkeypatch=monkeypatch)
    return code, capsys.readouterr().out.splitlines()


def _marks(root: Path) -> Path:
    return root / ".minions" / "changes" / "0001-todo"


def _halt_keys(root: Path) -> dict[str, str]:
    text = (_marks(root) / "build.halt").read_text()
    return dict(line.split(": ", 1) for line in text.splitlines())


def test_close_of_a_version_that_is_not_there_exits_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D2.
    root = _primary(tmp_path)
    assert _close(root, monkeypatch, capsys) == (
        2,
        ["close: cannot run — no version branch holds 0001-todo"],
    )
    # A branch with no worktree cannot close either.
    _git(root, "branch", "0001-todo")
    assert _close(root, monkeypatch, capsys) == (
        2,
        ["close: cannot run — 0001-todo has no worktree"],
    )
    # A hand close on the old layout halts before it reads the version.
    plant_old(root / ".minions", "0001-todo", "build/{}.done")
    code, lines = _close(root, monkeypatch, capsys)
    assert code == 2
    assert lines == [
        "close: cannot run — .minions/build/0001-todo.done is the old layout:"
        " /mf-ship moves it"
    ]


def test_close_fails_on_an_unticked_phase(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n- [ ] 2 — Two\n")
    assert _close(root, monkeypatch, capsys) == (1, ["close: fail — phase 2 unticked"])
    # The twin: every box ticked, the tree dirty, fails on the tree alone.
    _commit(
        tree,
        {"openspec/changes/0001-todo/tasks.md": "## Progress\n\n- [x] 1 — One\n"},
        "tick",
    )
    (tree / "stray.txt").write_text("x\n")
    assert _close(root, monkeypatch, capsys) == (
        1,
        ["close: fail — the tree is not clean"],
    )
    assert not (_marks(root) / "build.done").exists()


@pytest.mark.slow
def test_close_on_a_green_gate_prints_the_gate_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D3.
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — One\n")
    _marks(root).mkdir(parents=True)
    (_marks(root) / "gate.red").write_text("an earlier red\n")

    code, lines = _close(root, monkeypatch, capsys)

    assert code == 0, lines
    gates = [line for line in lines if line.startswith("check — gate")]
    assert gates[0] == "check — gate · start"
    assert re.fullmatch(r"check — gate · pass · \d+s", gates[1])
    assert gates[2:] == []
    assert lines[-1] == "close: done"
    assert not (_marks(root) / "gate.red").exists()


@pytest.mark.slow
def test_close_on_a_red_gate_writes_gate_red_and_build_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D2, D3.
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    _commit(tree, {"gate-red": "x\n"}, "a red gate")

    code, lines = _close(root, monkeypatch, capsys)

    assert code == 1, lines
    gates = [line for line in lines if line.startswith("check — gate")]
    assert gates[0] == "check — gate · start"
    assert re.fullmatch(r"check — gate · fail — red · \d+s", gates[1])
    gate_red = ".minions/changes/0001-todo/gate.red"
    assert lines[-1] == f"close: fail — gate: red · gate_run.py exit 2 · {gate_red}"
    assert "gate: red — exit 2" in (_marks(root) / "gate.red").read_text()
    keys = _halt_keys(root)
    assert keys == {
        "sub-task": "close",
        "stop": "gate",
        "evidence": f"red · gate_run.py exit 2 · {gate_red}",
        "head": _git(tree, "rev-parse", "HEAD"),
    }
    assert not (_marks(root) / "build.done").exists()

    # A link planted at `gate.red` is refused, and what it names is left as it was.
    outside = tmp_path / "home-file"
    outside.write_text("the person's\n")
    (_marks(root) / "gate.red").unlink()
    (_marks(root) / "gate.red").symlink_to(outside)
    code, lines = _close(root, monkeypatch, capsys)
    assert code == 1
    assert lines[-1].startswith(
        "close: fail — .minions/changes/0001-todo/gate.red cannot be written:"
    )
    assert outside.read_text() == "the person's\n"


@pytest.mark.slow
def test_close_skips_metrics_with_no_catalogue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — One\n")

    code, lines = _close(root, monkeypatch, capsys)

    assert code == 0, lines
    assert "metrics: none — no catalogue" in lines
    assert not (root / ".minions" / "metrics").exists()
    assert (_marks(root) / "build.done").is_file()


@pytest.mark.slow
def test_close_halts_on_a_metrics_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    # A catalogue that declares nothing collects a draft and draws its page.
    _commit(tree, {"metrics/catalogue.toml": "# none yet\n"}, "a catalogue")
    code, lines = _close(root, monkeypatch, capsys)
    assert (code, lines[-1]) == (0, "close: done"), lines
    assert "metrics: crossed here 0 · worsened 0" in lines
    assert (root / ".minions" / "metrics" / "0001-todo.json").is_file()

    _commit(tree, {"metrics/catalogue.toml": "[metric\n"}, "a broken catalogue")
    code, lines = _close(root, monkeypatch, capsys)

    assert code == 1, lines
    said = "close: fail — metrics: metrics.py collect exit 2 · metrics/catalogue.toml:"
    assert lines[-1].startswith(f"{said} does not parse: "), lines
    keys = _halt_keys(root)
    head = _git(tree, "rev-parse", "HEAD")
    assert (keys["sub-task"], keys["stop"], keys["head"]) == ("close", "metrics", head)
    assert keys["evidence"].startswith("metrics.py collect exit 2 · ")
    assert f"head: {head}\n" not in (_marks(root) / "build.done").read_text()


@pytest.mark.slow
def test_close_halts_on_a_plan_check_failure(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n\n## 1 — One\n\n- [ ] 1.1 Do.\n")

    code, lines = _close(root, monkeypatch, capsys)

    unticked = "plan: 1.1 — unticked under the ticked phase 1"
    assert code == 1, lines
    assert lines[-1] == f"close: fail — plan check: plan_check.py exit 1 · {unticked}"
    assert unticked in (_marks(root) / "plan-check.txt").read_text().splitlines()
    keys = _halt_keys(root)
    assert (keys["sub-task"], keys["stop"]) == ("close", "plan check")
    assert keys["head"] == _git(tree, "rev-parse", "HEAD")
    assert not (_marks(root) / "build.done").exists()


@pytest.mark.slow
def test_close_writes_build_done_with_head_and_simplify(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D7.
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")

    assert _close(root, monkeypatch, capsys)[0] == 0
    head = _git(tree, "rev-parse", "HEAD")
    done = _marks(root) / "build.done"
    assert done.read_text() == f"head: {head}\nsimplify: none\n"
    base = _git(tree, "merge-base", "main", "HEAD")
    kept = _marks(root) / "plan-check.txt"
    assert kept.read_text() == f"base: {base}\nplan: clean\n"

    _commit(tree, {"a.txt": "a\n"}, "refactor(0001-todo): simplify")
    simplify = _git(tree, "rev-parse", "HEAD")
    _commit(tree, {"b.txt": "b\n"}, "docs(0001-todo): amend the change directory")
    (_marks(root) / "build.closing").write_text(f"head: {simplify}\n")
    code, lines = _close(root, monkeypatch, capsys)
    assert (code, lines[-1]) == (0, "close: done"), lines
    head = _git(tree, "rev-parse", "HEAD")
    assert done.read_text() == f"head: {head}\nsimplify: {simplify}\n"
    assert not (_marks(root) / "build.closing").exists()


@pytest.mark.slow
def test_quick_built_fails_a_phase_whose_earlier_search_no_longer_holds(
    tmp_path: Path,
) -> None:
    # Why: 0157-ship-speed design D4.
    conduct = _conduct()
    root = _primary(tmp_path)
    search = "`git grep -q -e marker -- a.txt` exits `0`"
    progress = (
        "- [x] 1 — One\n- [x] 2 — Two\n- [ ] 3 — Three\n\n"
        f"## 1 — One\n\n- [x] 1.1 Mark.\n  Verify: {search}.\n"
    )
    tree = _version(root, "0001-todo", progress)
    _commit(tree, {"a.txt": "marker\n"}, "phase 1")
    run = conduct["Run"](root, "claude")
    version = conduct["Version"]("0001-todo", tree)
    assert run.quick_built(version, tree, "2") is None
    assert not (_marks(root) / "build.halt").exists()

    _commit(tree, {"a.txt": "gone\n"}, "phase 2")
    said = run.quick_built(version, tree, "2")

    assert said is not None
    assert said.startswith("plan check: plan_check.py --quick exit 1 · plan: 1.1 — ")
    keys = _halt_keys(root)
    assert (keys["sub-task"], keys["stop"]) == ("phase 2", "plan check")
    assert keys["evidence"] == said.removeprefix("plan check: ")
    assert keys["head"] == _git(tree, "rev-parse", "HEAD")


def _quick_advance(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fails: str | None = None
) -> tuple[list[str], str | None]:
    """Build three phases through `advance` with no worker; return its calls and answer.

    The check of `fails`, a spawn's phase label, fails; the quick plan check logs.
    """
    conduct = _conduct()
    tmp_path.mkdir()
    root = _primary(tmp_path)
    phases = ("1 — One", "2 — Two", "3 — Three")
    tree = _version(root, "0001-todo", "".join(f"- [ ] {p}\n" for p in phases))
    run = conduct["Run"](root, "claude")
    calls: list[str] = []
    script = iter(
        [
            *(("build", f"phase {p[0]} unticked") for p in phases),
            ("converge", "unfinished"),
        ]
    )

    def spawn(*_: Any, phase: str | None = None, **__: Any) -> list[str]:  # noqa: ANN401
        calls.append(f"spawn {phase}")
        if phase is not None and phase.startswith("phase "):
            done = int(phase.removeprefix("phase "))
            boxes = "".join(
                f"- [{'x' if n <= done else ' '}] {p}\n"
                for n, p in enumerate(phases, 1)
            )
            tasks = "openspec/changes/0001-todo/tasks.md"
            _commit(tree, {tasks: f"## Progress\n\n{boxes}"}, phase)
        return []

    def quick(primary: Path, change: str, where: Path) -> None:
        calls.append(f"quick · next {conduct['_unticked'](where, change)[0]}")

    def gate_built(*_: Any) -> tuple[bool, None]:  # noqa: ANN401
        calls.append("gate")
        return True, None

    def checked(*_: Any, phase: str | None = None, **__: Any) -> str | None:  # noqa: ANN401
        return "red" if f"phase {phase}" == fails else None

    module = conduct["Run"].advance.__globals__
    monkeypatch.setitem(module, "check", checked)
    monkeypatch.setitem(module, "_quick_plan", quick)
    run.stage = lambda version: next(script)
    run.planned_models = lambda change, station: ("model", None, None)
    run.workers = lambda change: {}
    run.spawn = spawn
    run.gate_built = gate_built
    run.close_build = lambda *_, **__: calls.append("close")
    run.rescue = lambda *_: False
    run.supervise = lambda *_: False

    answer = run.advance(conduct["Version"]("0001-todo", tree), ("converge",))
    halts = [("0001-todo", "build check fail — red")] if fails else []
    assert run.halts == halts, run.halts
    return calls, answer


@pytest.mark.slow
def test_a_build_runs_the_quick_plan_check_after_every_phase_but_the_last(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0157-ship-speed design D4.
    calls, answer = _quick_advance(tmp_path / "built", monkeypatch)
    assert answer == "converge"
    assert calls == [
        "spawn phase 1",
        "quick · next 2",
        "spawn phase 2",
        "quick · next 3",
        "spawn phase 3",
        "gate",
        "spawn close",
        "close",
    ]
    # A phase whose check failed gets no quick plan check.
    calls, answer = _quick_advance(tmp_path / "failed", monkeypatch, "phase 1")
    assert answer is None
    assert calls == ["spawn phase 1"]


def _run_ok(root: Path, monkeypatch: pytest.MonkeyPatch, code: int = 0) -> list[str]:
    """Run `conduct.py run` in `root`, asserting its exit; return the run log."""
    said = _main(
        _conduct(), root, "run", "--executor", "claude", monkeypatch=monkeypatch
    )
    assert said == code
    return _log(root)


def _gate_lines(lines: list[str]) -> list[str]:
    """Return the run log's gate checks of 0001-todo, each time as `Ns`."""
    marker = " · 0001-todo · check — gate · "
    return [
        re.sub(r"\d+s$", "Ns", line.split(" · check — ")[1])
        for line in lines
        if marker in line
    ]


@pytest.mark.slow
def test_the_simplify_worker_is_checked_on_a_clean_tree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D5, D8.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    version = conduct["find_version"](root, "0001-todo")
    # The close spawn's check asks for no `build.done`: every box ticked, a clean tree.
    assert conduct["check"](root, "build", version, phase="close") is None
    (tree / "stray.txt").write_text("x\n")
    dirty = conduct["check"](root, "build", version, phase="close")
    assert dirty == "the tree is not clean"
    (tree / "stray.txt").unlink()

    calls = fake("simplify-commit")
    lines = _run_ok(root, monkeypatch)

    made = _calls(calls)
    assert made[:2] == ["probe", "build 0001-todo with phase=close"]
    assert made[-1] == "release 0001-todo"
    done = (_marks(root) / "build.done").read_text().splitlines()
    head = done[0].removeprefix("head: ")
    assert done[1] == f"simplify: {head}"
    assert (
        _git(root, "log", "-1", "--format=%s", head) == "refactor(0001-todo): simplify"
    )
    assert (_marks(root) / "build.simplified").read_text() == f"head: {head}\n"
    # The close's gate is a `check` event of the run log, before the build's check;
    # converge's two gates follow, with no start.
    assert _gate_lines(lines) == [
        "gate · start",
        *["gate · pass · Ns"] * 3,
    ]
    marker = " · 0001-todo · check — "
    checks = [line.split(marker)[1] for line in lines if marker in line]
    assert checks[0] == "gate · start"
    assert checks[1].startswith("gate · pass · ")
    assert checks[2] == "build · pass"


@pytest.mark.slow
def test_a_red_gate_after_the_last_phase_is_repaired_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D4.
    calls = fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — One · moderate\n")
    _commit(tree, {"gate-red": "x\n"}, "a red gate")
    _marks(root).mkdir(parents=True)
    (_marks(root) / "models.toml").write_text(
        '[build]\nmodel = "claude-opus-5-5"\n'
        '[build.moderate]\nmodel = "claude-sonnet-5-5"\n'
    )

    lines = _run_ok(root, monkeypatch)

    made = _calls(calls)
    repair, close = (
        "build 0001-todo with phase=repair",
        "build 0001-todo with phase=close",
    )
    assert made[:4] == ["probe", "build 0001-todo", repair, close]
    assert made[-1] == "release 0001-todo"
    assert _gate_lines(lines) == [
        "gate · start",
        "gate · fail — red · Ns",
        "gate · start",
        "gate · pass · Ns",
        "gate · start",
        "gate · pass · Ns",
        *["gate · pass · Ns"] * 2,
    ]
    assert not (_marks(root) / "gate.red").exists()
    # The repair builds on the last phase's models: here `[build.moderate]`'s.
    spawns = [
        line.split(" · spawn — build · ")[1] for line in lines if "spawn — b" in line
    ]
    assert spawns[:2] == [
        "phase 1 · model claude-sonnet-5-5 · load 0.0",
        "repair · model claude-sonnet-5-5 · load 0.0",
    ]


@pytest.mark.slow
def test_a_second_red_gate_halts_after_the_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D4.
    calls = fake("idle-phase-repair")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — One\n")
    _commit(tree, {"gate-red": "x\n"}, "a red gate")
    _marks(root).mkdir(parents=True)
    (_marks(root) / "models.toml").write_text("[rescue]\nskip = true\n")

    lines = _run_ok(root, monkeypatch, code=1)

    made = _calls(calls)
    assert made == ["probe", "build 0001-todo", "build 0001-todo with phase=repair"]
    halted = (
        " · 0001-todo · halt — build check fail — gate red after the repair"
        " · cause gate-red"
    )
    assert any(line.endswith(halted) for line in lines), lines
    gate_red = ".minions/changes/0001-todo/gate.red"
    assert _halt_keys(root) == {
        "sub-task": "repair",
        "stop": "gate",
        "evidence": f"red · gate_run.py exit 2 · {gate_red}",
        "head": _git(tree, "rev-parse", "HEAD"),
    }
    assert "gate: red — exit 2" in (_marks(root) / "gate.red").read_text()

    # A repair worker that dies halts on its exit, and the gate runs no more.
    (tmp_path / "died").mkdir()
    died = _primary(tmp_path / "died")
    tree = _version(died, "0001-todo", "- [ ] 1 — One\n")
    _commit(tree, {"gate-red": "x\n"}, "a red gate")
    calls.unlink()
    fake("dies-phase-repair")
    lines = _run_ok(died, monkeypatch, code=1)
    assert _calls(calls)[-1] == "build 0001-todo with phase=repair"
    exited = " · 0001-todo · halt — build worker exit 1 · cause worker"
    assert any(line.endswith(exited) for line in lines), lines
    assert _gate_lines(lines) == ["gate · start", "gate · fail — red · Ns"]
    assert not (_marks(died) / "build.halt").exists()


@pytest.mark.slow
def test_a_green_gate_after_the_last_phase_spawns_no_repair(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D4.
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — One\n- [ ] 2 — Two\n")

    lines = _run_ok(root, monkeypatch)

    made = _calls(calls)
    close = "build 0001-todo with phase=close"
    assert made[:4] == ["probe", "build 0001-todo", "build 0001-todo", close]
    assert made[-1] == "release 0001-todo"
    # One gate after the last phase, none after the first, and the close's.
    events = [
        line.split(" · 0001-todo · ")[1]
        for line in lines
        if " · 0001-todo · spawn — build" in line or " · check — gate" in line
    ]
    assert [event.split(" · ")[0] for event in events] == [
        "spawn — build",
        "spawn — build",
        "check — gate",
        "check — gate",
        "spawn — build",
        "check — gate",
        "check — gate",
        "check — gate",
        "check — gate",
    ]


def test_a_gate_red_under_load_waits_and_runs_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0145-halts-alone design D3.
    conduct = _conduct()
    module = conduct["_run_gate"].__globals__
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    cores = os.cpu_count() or 1
    over = f"wait — gate · load {cores + 1:.1f} over {cores} cores"
    sleeps: list[float] = []
    monkeypatch.setattr(time, "sleep", sleeps.append)
    monkeypatch.setitem(module, "LOAD_WAIT", 90)

    def run(codes: list[int], loads: list[float]) -> tuple[str | None, list[str], int]:
        """Run the gate on `codes`, the load reading `loads`; return what it did."""
        gates = iter(codes)
        reads = iter(loads)
        said: list[str] = []
        ran: list[int] = []

        def boxed(primary: Path, where: Path, argv_: list[str]) -> tuple[int, str]:
            ran.append(1)
            return next(gates), f"gate output {len(ran)}\n"

        monkeypatch.setitem(module, "_boxed", boxed)
        monkeypatch.setattr(
            os, "getloadavg", lambda: (next(reads, loads[-1]), 0.0, 0.0)
        )
        sleeps.clear()
        result = conduct["_run_gate"](root, "0001-todo", tree, said.append)
        return result, said, len(ran)

    # Green after the wait: the load falls at the first poll.
    result, said, ran = run([2, 0], [cores + 1.0, 0.0])
    assert result is None
    assert ran == 2
    assert sleeps == [30]
    assert said[:5] == [
        "check — gate · start",
        "check — gate · fail — red · 0s",
        over,
        "wait — gate · load 0.0 · 30s",
        "check — gate · start",
    ]
    assert re.fullmatch(r"check — gate · pass · \d+s", said[5])
    assert not (_marks(root) / "gate.red").exists()

    # Red twice: the second red is the result, and its output the file's.
    result, said, ran = run([2, 2], [cores + 1.0, 0.0])
    assert result == "red · gate_run.py exit 2 · .minions/changes/0001-todo/gate.red"
    assert ran == 2
    assert [line.split(" · ")[0] for line in said].count("check — gate") == 4
    assert (_marks(root) / "gate.red").read_text() == "gate output 2\n"

    # A low load: no wait, no second run.
    result, said, ran = run([2], [0.0])
    assert result is not None
    assert (ran, sleeps) == (1, [])
    assert all(not line.startswith("wait") for line in said)

    # A load that never falls: it waits the whole budget and leaves the red.
    result, said, ran = run([2], [cores + 1.0])
    assert result is not None
    assert (ran, sleeps) == (1, [30, 30, 30])
    assert said == [
        "check — gate · start",
        "check — gate · fail — red · 0s",
        over,
        f"wait — gate · load {cores + 1:.1f} · 90s",
    ]


def _timed(lines: list[str]) -> list[str]:
    """Return `lines` with each trailing `<n>s` as `Ns`."""
    return [re.sub(r"\d+s$", "Ns", line) for line in lines]


def test_a_gate_logs_its_start_before_its_result(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D4.
    conduct = _conduct()
    module = conduct["_run_gate"].__globals__
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    said: list[str] = []
    codes = iter([0, 2])

    def boxed(primary: Path, where: Path, argv_: list[str]) -> tuple[int, str]:
        said.append("gate runs")
        return next(codes), "gate output\n"

    monkeypatch.setitem(module, "_boxed", boxed)

    assert conduct["_run_gate"](root, "0001-todo", tree, said.append) is None
    assert _timed(said) == [
        "check — gate · start",
        "gate runs",
        "check — gate · pass · Ns",
    ]
    said.clear()
    assert conduct["_run_gate"](root, "0001-todo", tree, said.append) is not None
    assert _timed(said) == [
        "check — gate · start",
        "gate runs",
        "check — gate · fail — red · Ns",
    ]


def test_a_gate_rerun_after_a_load_wait_logs_a_second_start(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0148-run-fields design D4.
    conduct = _conduct()
    module = conduct["_run_gate"].__globals__
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    cores = os.cpu_count() or 1
    loads = iter([cores + 1.0, 0.0])
    codes = iter([2, 0])
    said: list[str] = []

    def boxed(primary: Path, where: Path, argv_: list[str]) -> tuple[int, str]:
        said.append("gate runs")
        return next(codes), "gate output\n"

    monkeypatch.setitem(module, "_boxed", boxed)
    monkeypatch.setattr(time, "sleep", lambda seconds: None)
    monkeypatch.setattr(os, "getloadavg", lambda: (next(loads, 0.0), 0.0, 0.0))

    assert conduct["_run_gate"](root, "0001-todo", tree, said.append) is None
    assert _timed(said) == [
        "check — gate · start",
        "gate runs",
        "check — gate · fail — red · Ns",
        f"wait — gate · load {cores + 1:.1f} over {cores} cores",
        "wait — gate · load 0.0 · Ns",
        "check — gate · start",
        "gate runs",
        "check — gate · pass · Ns",
    ]


@pytest.mark.slow
def test_a_red_gate_after_simplify_drops_its_commit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D5.
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    before = _git(tree, "rev-parse", "HEAD")
    _commit(tree, {"gate-red": "x\n"}, "refactor(0001-todo): simplify")

    code, lines = _close(root, monkeypatch, capsys)

    assert (code, lines[-1]) == (0, "close: done"), lines
    shown = [
        re.sub(r"\d+s$", "Ns", line)
        for line in lines
        if line.startswith(("check — gate", "reset — "))
    ]
    assert shown == [
        "check — gate · start",
        "check — gate · fail — red · Ns",
        "reset — simplify dropped",
        "check — gate · start",
        "check — gate · pass · Ns",
    ]
    assert _git(tree, "rev-parse", "HEAD") == before
    done = f"head: {before}\nsimplify: none\n"
    assert (_marks(root) / "build.done").read_text() == done
    assert (_marks(root) / "build.simplified").read_text() == f"head: {before}\n"

    # Once a call: a red gate under the dropped commit fails the close.
    _commit(tree, {"gate-red": "x\n"}, "refactor(0001-todo): simplify")
    red = _git(tree, "rev-parse", "HEAD")
    _commit(tree, {"b.txt": "b\n"}, "refactor(0001-todo): simplify")
    code, lines = _close(root, monkeypatch, capsys)
    assert code == 1, lines
    assert lines.count("reset — simplify dropped") == 1
    assert _git(tree, "rev-parse", "HEAD") == red
    assert _halt_keys(root)["stop"] == "gate"

    # A red the commit did not cause, a gate past its limit or a refused call, keeps it.
    for said in ("gate: red — past its limit · 1s", "sandboxed: denied — a call"):
        recipe = f"gate:\n\t@echo '{said}'; exit 1\n"
        _commit(tree, {"Makefile": recipe}, "refactor(0001-todo): simplify")
        kept = _git(tree, "rev-parse", "HEAD")
        code, lines = _close(root, monkeypatch, capsys)
        assert code == 1, lines
        assert _git(tree, "rev-parse", "HEAD") == kept
        assert "reset — simplify dropped" not in lines[-3:], lines


@pytest.mark.slow
def test_a_red_gate_with_no_simplify_commit_fails_the_close(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0144-gate-outside design D5.
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    _commit(tree, {"gate-red": "x\n"}, "build")
    head = _git(tree, "rev-parse", "HEAD")

    code, lines = _close(root, monkeypatch, capsys)

    assert code == 1, lines
    assert lines[-1].startswith("close: fail — gate: red · gate_run.py exit 2")
    assert "reset — simplify dropped" not in lines
    assert _git(tree, "rev-parse", "HEAD") == head
    assert not (_marks(root) / "build.simplified").exists()


_AMEND = "docs(0001-todo): amend the change directory"
_TASKS = "openspec/changes/0001-todo/tasks.md"


def _simplified_at(root: Path, tree: Path) -> str:
    """Write `build.simplified` at the tree's `HEAD`; return that head."""
    head = _git(tree, "rev-parse", "HEAD")
    _marks(root).mkdir(parents=True, exist_ok=True)
    (_marks(root) / "build.simplified").write_text(f"head: {head}\n")
    return head


@pytest.mark.slow
def test_a_close_after_an_amend_of_the_change_directory_spawns_no_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D6.
    calls = fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    simplified = _simplified_at(root, tree)
    _commit(tree, {_TASKS: "## Progress\n\n- [x] 1 — One\n\nAmended.\n"}, _AMEND)
    head = _git(tree, "rev-parse", "HEAD")

    lines = _run_ok(root, monkeypatch)

    made = _calls(calls)
    assert not any(call.startswith("build") for call in made), made
    assert made[-1] == "release 0001-todo"
    assert (_marks(root) / "build.done").read_text().startswith(f"head: {head}\n")
    assert (_marks(root) / "build.simplified").read_text() == f"head: {simplified}\n"
    assert _gate_lines(lines) == ["gate · start", *["gate · pass · Ns"] * 3]


@pytest.mark.slow
def test_a_close_after_a_commit_that_moves_code_spawns_the_simplify_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0144-gate-outside design D6.
    conduct = _conduct()
    amended = conduct["_amended_since_simplify"]
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — One\n")
    assert not amended(root, "0001-todo", tree)
    _simplified_at(root, tree)
    assert amended(root, "0001-todo", tree)
    _commit(tree, {_TASKS: "## Progress\n\n- [x] 1 — One\n\nAmended.\n"}, _AMEND)
    assert amended(root, "0001-todo", tree)
    kept = _git(tree, "rev-parse", "HEAD")
    # Each conjunct alone sends the close to a worker: a path outside the change
    # directory, another subject, a merge.
    _commit(
        tree, {"src.py": "x = 1\n", _TASKS: "## Progress\n\n- [x] 1 — One\n"}, _AMEND
    )
    assert not amended(root, "0001-todo", tree)
    _git(tree, "reset", "-q", "--hard", kept)
    _commit(tree, {_TASKS: "## Progress\n\n- [x] 1 — One\n"}, "docs(0001-todo): tidy")
    assert not amended(root, "0001-todo", tree)
    _git(tree, "reset", "-q", "--hard", kept)
    _commit(root, {"main.txt": "x\n"}, "main moves")
    _git(tree, "merge", "-q", "--no-ff", "-m", _AMEND, "main")
    assert not amended(root, "0001-todo", tree)
    _git(tree, "reset", "-q", "--hard", kept)
    # A head that is no ancestor of `HEAD`: main's.
    (_marks(root) / "build.simplified").write_text(
        f"head: {_git(root, 'rev-parse', 'HEAD')}\n"
    )
    assert not amended(root, "0001-todo", tree)
    # A file that does not decode names no head.
    (_marks(root) / "build.simplified").write_bytes(b"head: \xff\n")
    assert not amended(root, "0001-todo", tree)

    _simplified_at(root, tree)
    _commit(tree, {"src.py": "x = 1\n"}, _AMEND)
    head = _git(tree, "rev-parse", "HEAD")
    calls = fake()
    _run_ok(root, monkeypatch)
    made = _calls(calls)
    assert made[:2] == ["probe", "build 0001-todo with phase=close"]
    assert (_marks(root) / "build.simplified").read_text() == f"head: {head}\n"


def test_the_supervisor_runs_on_its_own_table(tmp_path: Path) -> None:
    # Its own table, else Claude's default; no fallback to `[build]`, none on Codex.
    # Why: 0089-supervisor design D2.
    models, minions = _conduct()["_models"], tmp_path / ".minions"
    default = ("claude", "claude-opus-5-5", "high")
    assert models(minions, "0001-todo", "supervise", "claude") == default
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text('[supervise]\nmodel = "m"\n')
    named = ("claude", "m", "high")
    assert models(minions, "0001-todo", "supervise", "claude") == named
    table.write_text('[build]\nmodel = "m"\neffort = "low"\n')
    assert models(minions, "0001-todo", "supervise", "claude") == default
    table.unlink()
    assert models(minions, "0001-todo", "supervise", "codex") == ("codex", None, None)

    # `[converge]` on Claude, the checkers' default, takes Sonnet high when its table
    # names neither; a table naming one keeps it, the other none.
    # Why: 0100-worker-diet design D8; 0108-converge-script design D8.
    checkers = ("claude", "claude-sonnet-5-5", "high")
    assert models(minions, "0001-todo", "converge", "claude") == checkers
    assert models(minions, "0001-todo", "converge", "codex") == ("codex", None, None)
    table.write_text('[converge]\nmodel = "claude-opus-5-5"\n')
    opus = ("claude", "claude-opus-5-5", None)
    assert models(minions, "0001-todo", "converge", "claude") == opus
    table.write_text('[converge]\neffort = "max"\n')
    assert models(minions, "0001-todo", "converge", "claude") == ("claude", None, "max")


def _switched(root: Path, change: str) -> None:
    """Write `change`'s models file holding the switch alone."""
    table = root / ".minions" / "changes" / change / "models.toml"
    table.parent.mkdir(parents=True, exist_ok=True)
    table.write_text('decide = "recommended"\n')


@pytest.mark.slow
def test_a_supervisor_answers_a_diagnosed_halt(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    # Under the switch, a halt its rescue diagnosed gets the supervisor, whose amend of
    # the spec delta goes on in the run; with no switch, none runs.
    # Why: 0089-supervisor design D1, D3, D4.
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-diagnose", "supervise-delta")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _switched(root, "0001-todo")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "rescue 0001-todo with decide=recommended",
        "supervise 0001-todo with decide=recommended",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    grep = ("--grep=amend the change", "0001-todo")
    amend = _git(root, "log", "-1", "--format=%H", *grep)
    listed = ("diff-tree", "-r", "--no-commit-id", "--name-only", amend)
    assert "openspec/changes/0001-todo/specs/sdd/spec.md" in _git(root, *listed).split()
    lines = _log(root)
    assert any(
        line.endswith(f" · run · supervise — 0001-todo: decided · 1.1 · {amend[:7]}")
        for line in lines
    )
    assert lines[-1].endswith(" · run · done — released v0.1.0 · supervised 0001-todo")
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    assert f"0001-todo · supervised 1.1 · {amend[:7]}" in said

    calls.unlink()
    fake("halt-0002-marks", "rescue-diagnose", "supervise-delta")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe", "build 0002-marks", "rescue 0002-marks"]


@pytest.mark.slow
def test_a_spent_rescue_starts_the_supervisor_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0089-supervisor design D1, D5.
    conduct = _conduct()
    calls = fake("halt-0001-todo", "rescue-hollow", "supervise-hollow")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _switched(root, "0001-todo")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    # Each hollow amend moves `HEAD`, so each halt is new, until each cap.
    # Why: 0147-amends-alone design D1.
    rescue = ["build 0001-todo", "rescue 0001-todo with decide=recommended"]
    supervise = ["build 0001-todo", "supervise 0001-todo with decide=recommended"]
    assert _calls(calls) == [
        "probe",
        *rescue * 3,
        *supervise * 2,
        "build 0001-todo",
    ]
    assert _log(root)[-3].endswith(
        " · 0001-todo · halt — build check fail — phase 1 unticked · 1.1: 3"
        " · rescued 1.1 1.1 1.1 · supervised 1.1 1.1 · cause check-red"
    )

    # The third halt gets none, whatever its sub-task.
    conductor = conduct["Run"](root, "claude")
    conductor.supervisions["0001-todo"] = ["1.1", "1.2"]
    assert conductor.supervised("0001-todo", "2.1") == " · supervised 1.1 1.2"
    assert conductor.supervised("0002-marks", "1.1") == ""


@pytest.mark.slow
def test_a_supervisor_amend_outside_the_change_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0089-supervisor design D3, D4, D6.
    conduct = _conduct()
    fake("halt-0001-todo", "rescue-diagnose", "supervise-test")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _switched(root, "0001-todo")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    lines = _log(root)
    assert lines[-3].endswith(
        " · 0001-todo · halt — supervisor touched tests/test_todo.py · cause other"
    )
    assert not any(" · run · supervise — " in line for line in lines)

    (tmp_path / "none").mkdir()
    none = _primary(tmp_path / "none")
    _version(none, "0002-marks", "- [ ] 1 — Marks\n")
    _switched(none, "0002-marks")
    fake("halt-0002-marks", "rescue-diagnose", "supervise-none")
    assert (
        _main(conduct, none, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _log(none)[-3].endswith(
        " · 0002-marks · halt — supervisor wrote no amend · cause other"
    )

    # An amend is one commit of one parent, with the amend's subject and both
    # trailers, under the change's folder.
    supervised, folder = conduct["_supervised"], "openspec/changes/0001-todo"
    start = _git(tree, "rev-parse", "HEAD")
    assert supervised(tree, "0001-todo", start) == (None, "")
    subject = "docs(0001-todo): amend the change directory\n\n"
    both = f"{subject}Supervisor: 1.1\nDecided-by: supervisor"
    delta = {f"{folder}/specs/sdd/spec.md": "## ADDED Requirements\n"}
    _commit(tree, delta, both)
    head = _git(tree, "rev-parse", "HEAD")
    assert supervised(tree, "0001-todo", start) == (head, "")
    refused = "is not one amend with Supervisor: and Decided-by: supervisor trailers"
    _commit(tree, {f"{folder}/tasks.md": "Again.\n"}, both)
    second = _git(tree, "rev-parse", "HEAD")
    assert supervised(tree, "0001-todo", start) == (
        None,
        f"supervisor commit {second[:7]} {refused}",
    )
    for message in (f"{subject}Supervisor: 1.1\nDecided-by: rescue", subject + "x"):
        _git(tree, "reset", "-q", "--hard", start)
        _commit(tree, delta, message)
        sha = _git(tree, "rev-parse", "HEAD")
        assert supervised(tree, "0001-todo", start) == (
            None,
            f"supervisor commit {sha[:7]} {refused}",
        )
    assert supervised(tree, "0001-todo", head) == (
        None,
        f"supervisor moved HEAD off {head[:7]}",
    )

    # A blocking security card bars the supervisor while it is open, and so does an
    # unread file; the halt names no card.
    held, minions = conduct["_security_held"], root / ".minions"
    halt = "10:00:00 · round 3 · halt — cap reached · head abc1234"
    assert held(minions, "0001-todo", halt)
    card = (
        "---\nverdict: changes-requested\n---\n\n"
        "- **S1 — a finding**\n"
        "  - **Priority:** high · adversarial · security — why.\n"
        "  - **Fix:** a fix · size: one line.\n"
        "  - **Status:** open\n"
    )
    adversarial = minions / "changes" / "0001-todo" / "adversarial.md"
    adversarial.write_text(card)
    assert held(minions, "0001-todo", halt)
    adversarial.write_text(card.replace("open", "verified — held"))
    assert not held(minions, "0001-todo", halt)
    # A Status wrapped in backticks, as stations write them, reads the same.
    adversarial.write_text(card.replace("open", "`open`"))
    assert held(minions, "0001-todo", halt)
    # A blocking card the halt's `amend needed` names bars it whatever its Status.
    named = "10:00:00 · round 3 · halt — amend needed — S1 · head abc1234"
    adversarial.write_text(card.replace("open", "wontfix — amend"))
    assert held(minions, "0001-todo", named)
    assert not held(minions, "0001-todo", named.replace("S1", "S2"))
    # An open blocking card of another category is no security card.
    adversarial.write_text(card.replace("· security —", "· stability —"))
    assert not held(minions, "0001-todo", halt)


@pytest.mark.slow
def test_a_refused_supervisor_amend_is_not_the_persons(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Its refused amend carries its trailer: held for a re-run, never taken as the
    # person's. Why: 0089-supervisor design D6.
    conduct = _conduct()
    calls = fake("amend-halts", "rescue-diagnose", "supervise-undecided")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _switched(root, "0001-todo")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls)[-2:] == [
        "rescue 0001-todo with decide=recommended",
        "supervise 0001-todo with decide=recommended",
    ]
    lines = _log(root)
    assert any(
        " · 0001-todo · halt — supervisor answered its halt — converge: " in line
        for line in lines
    )
    assert " · needs 0001-todo a re-run" in lines[-1]


def test_a_grant_waits_for_the_supervisor(tmp_path: Path) -> None:
    # Why: 0089-supervisor design D6.
    rescuing, runs = runlog.rescuing, tmp_path / "runs"
    runs.mkdir()
    log = runs / "20261107-120000.md"
    log.write_text(
        "# run\n\n12:00:00 · 0001-todo · spawn — supervise · model default\n"
    )
    assert rescuing(runs, "0001-todo")
    with log.open("a") as file:
        file.write("12:00:09 · 0001-todo · finish — supervise · exit 0 · 9s\n")
    assert not rescuing(runs, "0001-todo")


@pytest.mark.slow
def test_the_supervisor_re_plans_a_design_cap_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Under the switch, a cap a design-sized blocker holds gets the supervisor with
    # `replan=yes`: its amend writes the mark and gets one amend round, no grant; the
    # second cap, a cap with no switch and a standing mark stay the person's.
    # Why: 0145-halts-alone design D9.
    conduct = _conduct()
    modes = ("cap-plain", "rescue-diagnose", "supervise-replan")
    calls = fake(*modes)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    _switched(root, "0001-todo")

    def run(at: Path) -> int:
        return _main(
            conduct, at, "run", "--executor", "claude", monkeypatch=monkeypatch
        )

    assert run(root) == 1
    amend_round = [*_judged(round_=4), *_verified("0001-todo", 4)]
    assert _calls(calls) == [
        "probe",
        *sorted(_capped()),
        "rescue 0001-todo with decide=recommended",
        "supervise 0001-todo with decide=recommended and replan=yes",
        *sorted(amend_round),
        # The second cap is at a new head: a new halt, its rescue diagnosed.
        # Why: 0147-amends-alone design D1.
        "rescue 0001-todo with decide=recommended",
    ]
    amend = _git(tree, "log", "-1", "--format=%H", "--grep=amend the change")
    mark = root / ".minions" / "changes" / "0001-todo" / "replan.mark"
    assert mark.read_text() == f"head: {amend}\n"
    lines = _log(root)
    decided = f" · run · supervise — 0001-todo: decided · converge-halted · {amend[:7]}"
    assert any(line.endswith(f"{decided} · re-plan") for line in lines)
    assert not any(" · grant — " in line for line in lines)
    assert lines[-8].endswith(f" · head {_git(tree, 'rev-parse', 'HEAD')} · cause cap")
    assert lines[-7].endswith(" · 0001-todo · halt — re-plan: R1 S1 · cause cap")
    diagnosed = (
        " · rescue — 0001-todo: diagnosed · .minions/changes/0001-todo/rescue.md"
    )
    assert lines[-4].endswith(diagnosed)
    said = " · supervised 0001-todo · re-planned 0001-todo · needs 0001-todo rescue.md"
    assert lines[-1].endswith(said)

    # A new run's supervisor meets the mark: no re-plan; with no mark it re-plans.
    conductor = conduct["Run"](root, "claude")
    version = conduct["find_version"](root, "0001-todo")
    conductor.read_plan([version])
    prompts: list[str] = []

    def spawn(*args: object) -> object:
        prompts.append(str(args[3]))
        return None

    monkeypatch.setattr(conductor, "spawn", spawn)
    conductor.diagnosed.add("0001-todo")
    conductor.halts.append(("0001-todo", "re-plan: R1 S1"))
    assert not conductor.supervise(version, "converge-halted", False)
    assert prompts == []
    mark.unlink()
    conductor.supervise(version, "converge-halted", False)
    assert prompts == [
        "Run the mf-supervise skill for change 0001-todo with decide=recommended"
        " and replan=yes."
    ]

    # A design cap is a cap whose newest `re-plan` halt names a design-sized blocker:
    # S1 is one, R1 is not.
    capped = "10:00:00 · round 5 · halt — cap reached, R1, S1 open · head abc1234"
    assert conductor.design_cap("0001-todo", capped)
    assert not conductor.design_cap("0001-todo", capped.replace("cap reached", "x"))
    conductor.halts.append(("0001-todo", "re-plan: R1"))
    assert not conductor.design_cap("0001-todo", capped)
    conductor.halts.clear()
    assert not conductor.design_cap("0001-todo", capped)
    conductor.log.path.unlink()

    # With no switch, the rescue alone runs, and no mark is written.
    calls.unlink()
    fake(*modes)
    (tmp_path / "none").mkdir()
    none = _primary(tmp_path / "none")
    tree = _version(none, "0001-todo", "- [x] 1 — Todo\n")
    _done(none, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert run(none) == 1
    assert _calls(calls) == ["probe", *sorted(_capped()), "rescue 0001-todo"]
    assert not (none / ".minions" / "changes" / "0001-todo" / "replan.mark").exists()


def _delta_noted(tmp_path: Path) -> tuple[Path, Path]:
    """Return a primary and `0002-marks`' worktree under the switch.

    Its delta modifies the requirement `0001-todo` folds, so its integrate notes it.
    """
    root = _primary(tmp_path)
    living = "openspec/specs/sdd/spec.md"
    _commit(root, {living: "### Requirement: First\n\nThe base.\n"}, "spec")
    first = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    fold = {living: "### Requirement: First\n\nThe dependency's.\n"}
    _commit(first, fold, "fold\n\nChange: 0001-todo")
    # `main` moves past the dependency's base: the dependent waits unstacked.
    _commit(root, {"main.txt": "x\n"}, "main moves")
    tree = _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    delta = "## MODIFIED Requirements\n\n### Requirement: First\n\nThe dependent's.\n"
    _commit(tree, {"openspec/changes/0002-marks/specs/sdd/spec.md": delta}, "delta")
    _switched(root, "0002-marks")
    return root, tree


@pytest.mark.slow
def test_a_supervisor_settles_an_integrate_note(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0090-supervisor-merge design D2, D3, D4.
    conduct = _conduct()
    calls = fake("rescue-diagnose", "supervise-settle")
    root, _ = _delta_noted(tmp_path)

    assert _run_claude(conduct, root, monkeypatch) == 0

    assert [call for call in _calls(calls) if "0002-marks" in call] == [
        "rescue 0002-marks with decide=recommended",
        "supervise 0002-marks with decide=recommended",
        "integrate 0002-marks with settled=supervisor",
        "build 0002-marks",
        "build 0002-marks with phase=close",
        *_judged("0002-marks"),
        "release 0002-marks",
    ]
    subject = "--grep=^chore(integrate): merge main into 0002-marks$"
    merge = _git(root, "log", "-1", "--format=%H", subject)
    staged = _git(root, "rev-parse", f"{merge}^{{tree}}")
    lines = _log(root)
    assert any(
        line.endswith(
            f" · run · supervise — 0002-marks: decided · integrating · {staged[:7]}"
        )
        for line in lines
    )
    assert "sdd: First: the supervisor" in _git(root, "log", "-1", "--format=%B", merge)
    marks = root / ".minions" / "changes" / "0002-marks"
    assert not (marks / "integrate.md").exists()
    assert not (marks / "integrate.settled").exists()
    assert lines[-1].endswith(
        " · run · done — released v0.1.0 v0.2.0 · supervised 0002-marks"
    )
    queue = Path.home() / ".mf-ship-origin" / f"{_spelled_digest(root)}.queue"
    tried = _git(root, "rev-parse", f"{merge}^2")
    assert (queue / "supervised" / "0002-marks").read_text() == f"{tried}\n"


@pytest.mark.slow
def test_a_supervisor_settle_outside_the_text_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0090-supervisor-merge design D2, D3.
    conduct = _conduct()
    calls = fake("rescue-diagnose", "supervise-settle-code")
    root, tree = _delta_noted(tmp_path)

    assert _run_claude(conduct, root, monkeypatch) == 1

    lines = _log(root)
    assert any(
        line.endswith(" · 0002-marks · halt — supervisor touched src.py · cause other")
        for line in lines
    )
    assert not any(" · run · supervise — " in line for line in lines)
    merge = _git(tree, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
    assert merge
    assert (root / ".minions" / "changes" / "0002-marks" / "integrate.md").is_file()

    # The open merge got its one try: a later run starts no supervisor on it. A run
    # with nothing but stuck versions starts no thread, so `0003-more` starts one.
    _version(root, "0003-more", "- [ ] 1 — More\n")
    calls.unlink()
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert [call for call in _calls(calls) if "0002-marks" in call] == [
        "rescue 0002-marks with decide=recommended"
    ]
    tried = mflib.queue.merge_tried
    assert tried(root, "0002-marks", merge)
    assert not tried(root, "0002-marks", "0" * 40)

    # Each case starts from its own conflicted merge of `docs/a.md`, its note written.
    settled, opened, change = conduct["_settled"], conduct["_opened"], "0009-x"

    def conflicted(name: str) -> tuple[Path, Any]:
        repo = tmp_path / name
        repo.mkdir()
        _git(repo, "init", "-q", "-b", "main")
        _commit(repo, {".gitignore": ".minions/\n", "docs/a.md": "base\n"}, "base")
        _git(repo, "switch", "-q", "-c", "side")
        _commit(repo, {"docs/a.md": "side\n"}, "side")
        _git(repo, "switch", "-q", "main")
        _commit(repo, {"docs/a.md": "main\n"}, "main")
        _git(repo, "merge", "-q", "side", check=False)
        note = repo / ".minions" / "changes" / change / "integrate.md"
        note.parent.mkdir(parents=True)
        note.write_text("## docs: a\n")
        return repo, opened(repo, repo, change)

    def mark(repo: Path) -> None:
        folder = repo / ".minions" / "changes" / change
        (folder / "integrate.settled").write_text("docs: a: both kept\n")

    def resolve(repo: Path) -> None:
        (repo / "docs" / "a.md").write_text("both\n")
        _git(repo, "add", "docs/a.md")

    repo, start = conflicted("nothing")
    assert settled(repo, repo, change, start) == (None, "")

    repo, start = conflicted("mark-alone")
    mark(repo)
    assert settled(repo, repo, change, start) == (
        None,
        "supervisor left docs/a.md unmerged",
    )

    repo, start = conflicted("taken")
    resolve(repo)
    mark(repo)
    assert settled(repo, repo, change, start) == (_git(repo, "write-tree"), "")

    repo, start = conflicted("code")
    resolve(repo)
    mark(repo)
    (repo / "src.py").write_text("x = 1\n")
    _git(repo, "add", "src.py")
    assert settled(repo, repo, change, start) == (None, "supervisor touched src.py")

    repo, start = conflicted("unstaged")
    resolve(repo)
    mark(repo)
    (repo / "docs" / "a.md").write_text("edited\n")
    assert settled(repo, repo, change, start) == (
        None,
        "supervisor left unstaged docs/a.md",
    )

    repo, start = conflicted("no-note")
    (repo / ".minions" / "changes" / change / "integrate.md").unlink()
    assert settled(repo, repo, change, start) == (
        None,
        f"supervisor removed .minions/changes/{change}/integrate.md",
    )

    repo, start = conflicted("aborted")
    _git(repo, "merge", "--abort")
    assert settled(repo, repo, change, start) == (None, "supervisor closed the merge")

    repo, start = conflicted("committed")
    resolve(repo)
    _git(repo, "commit", "-q", "-m", "merge")
    assert settled(repo, repo, change, start) == (
        None,
        f"supervisor moved HEAD off {start.head[:7]}",
    )

    # The merge integrate commits holds the settled tree, save a test it names fixed.
    kept = conduct["_settle_kept"]

    def merged(name: str, files: dict[str, str], body: str) -> tuple[Path, str]:
        repo, start = conflicted(name)
        resolve(repo)
        mark(repo)
        staged = settled(repo, repo, change, start)[0]
        assert staged is not None
        for path, text in files.items():
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(text)
            _git(repo, "add", path)
        _git(repo, "commit", "-q", "-m", f"merge\n\n{body}")
        return repo, staged

    repo, staged = merged("kept", {}, "docs/a.md: the supervisor")
    assert kept(repo, staged) is None

    repo, staged = merged("past-the-settle", {"src.py": "x = 1\n"}, "")
    assert kept(repo, staged) == "the merge holds src.py past the supervisor's settle"

    fixed = {"tests/test_a.py": "assert True\n"}
    repo, staged = merged("test-fixed", fixed, "tests/test_a.py: test fixed — kept")
    assert kept(repo, staged) is None

    # Only a test folder is exempt, and a commit past the merge is held.
    outside = {"src.py": "x = 1\n"}
    repo, staged = merged("fixed-outside", outside, "src.py: test fixed — kept")
    assert kept(repo, staged) == "the merge holds src.py past the supervisor's settle"
    repo, staged = merged("past-the-merge", {}, "docs/a.md: the supervisor")
    _commit(repo, {"src.py": "x = 1\n"}, "more")
    assert kept(repo, staged) == "integrate committed past its merge"


def test_a_linked_rejoin_folder_deletes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    runs = tmp_path / "runs"
    folder = runs / "rejoin"
    folder.mkdir(parents=True)
    (folder / "all").touch()
    elsewhere = tmp_path / "operator-files"
    elsewhere.mkdir()
    (elsewhere / "all").touch()
    unlink = os.unlink

    # A worker swaps the folder for a link once the run has listed it.
    def swap(path: str | Path, *, dir_fd: int | None = None) -> None:
        if not folder.is_symlink():
            folder.rename(runs / "listed")
            folder.symlink_to(elsewhere)
        unlink(path, dir_fd=dir_fd)

    monkeypatch.setattr(os, "unlink", swap)
    assert conduct["_requests"](runs) == {"all"}
    assert (elsewhere / "all").is_file()
    assert not (runs / "listed" / "all").exists()

    # A folder that cannot be listed holds no request.
    def refuse(fd: int) -> list[str]:
        raise PermissionError(fd)

    (runs / "listed" / "all").touch()
    monkeypatch.setattr(os, "listdir", refuse)
    assert conduct["_entries"](runs / "listed", empty=True) == []
    assert (runs / "listed" / "all").is_file()


@pytest.mark.slow
def test_a_later_version_halts_and_the_earlier_ships(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("liar-0002-marks", "slow-0001-todo")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert "release 0001-todo" in _calls(calls)
    assert "release 0002-marks" not in _calls(calls)
    assert _git(root, "tag", "-l") == "v0.1.0"
    lines = _log(root)
    # The build check's halt, then its rescue's.
    halts = [line for line in lines if " · 0002-marks · halt — " in line]
    halted = halts[0]
    assert halts[1].endswith(
        " · halt — rescue wrote no amend and no diagnosis · cause other"
    )
    spawned = next(line for line in lines if " · 0001-todo · spawn — release" in line)
    assert lines.index(halted) < lines.index(spawned)
    assert lines[-1].endswith(
        " · run · halt — halted 0002-marks · blocked none · released v0.1.0"
        " · needs 0002-marks a fix"
    )
    log = conduct["last_log"](root / ".minions" / "runs")
    assert (
        _main(conduct, root, "log", "--verify", str(log), monkeypatch=monkeypatch) == 0
    )
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    report = capsys.readouterr().out.splitlines()
    assert report[-4:] == [*halts, lines[-1]]

    # The other direction: the earlier version's build check fails, the later ships.
    again = tmp_path / "again"
    again.mkdir()
    calls.unlink()
    calls = fake("liar-0001-todo")
    root = _primary(again)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert "release 0002-marks" in _calls(calls)
    assert _log(root)[-1].endswith(
        " · run · halt — halted 0001-todo · blocked none · released v0.1.0"
        " · needs 0001-todo a fix"
    )


@pytest.mark.slow
def test_a_fixed_version_rejoins_a_live_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls = fake("liar-0001-todo", "hold-0002-marks")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    _version(root, "0003-hand", "- [ ] 1 — Hand **HUMAN**\n")
    rejoin, stop = conduct["rejoin"], conduct["Stop"]
    with pytest.raises(stop, match=r"^rejoin: no run is live — run /mf-ship$"):
        rejoin(root, None)

    def fix() -> None:
        fake("hold-0002-marks")
        tasks = tree / "openspec/changes/0001-todo/tasks.md"
        _commit(tree, {str(tasks): "## Progress\n\n- [x] 1 — Todo\n"}, "a fix")
        _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
        with pytest.raises(stop, match="no open version holds 0009-none"):
            rejoin(root, "0009-none")
        assert rejoin(root, None) == "rejoin: requested every halted version"

    halted = (" · 0001-todo · halt — ", " · 0003-hand · halt — ")
    join = _when_logged(root, halted, fix, hold)
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    join()

    lines = _log(root)
    assert any(line.endswith(" · run · rejoin — 0001-todo: converge") for line in lines)
    assert any(
        line.endswith(
            " · run · rejoin — 0003-hand: still human — phase 1 — Hand **HUMAN**"
        )
        for line in lines
    )
    made = _calls(calls)
    assert made.count("build 0001-todo") == made.count("build 0002-marks") == 1
    assert {"release 0001-todo", "release 0002-marks"} <= set(made)
    assert lines[-1].endswith(
        " · run · halt — halted 0003-hand · blocked none · released v0.1.0 v0.2.0"
        " · needs 0003-hand its **HUMAN phase"
    )
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    halt = next(i for i, line in enumerate(said) if " · 0001-todo · halt — " in line)
    assert said.index("0001-todo · rejoined converge") > halt
    assert not any("0003-hand · rejoined" in line for line in said)

    # A skipped request names no version: report keeps its line as it stands.
    log = conduct["last_log"](root / ".minions" / "runs")
    skipped = "10:00:00 · run · rejoin — skipped — conduct: cannot run — git failed"
    *body, closing = log.read_text().splitlines()
    log.write_text("\n".join([*body, skipped, closing]) + "\n")
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    said = capsys.readouterr().out.splitlines()
    assert "skipped — conduct · rejoined cannot run — git failed" not in said
    assert skipped in said

    # A request for a version whose rescue runs is kept until its thread ends.
    kept = tmp_path / "kept"
    kept.mkdir()
    base = _primary(kept)
    _version(base, "0001-todo", "- [ ] 1 — Todo\n")
    conductor = conduct["Run"](base, "claude")
    taken: list[str] = []
    conductor.take_back_safely = lambda version, _: taken.append(version.change) or True
    conductor.log.event("0001-todo", "spawn", "rescue · model default")
    gate = threading.Event()
    live = threading.Thread(target=gate.wait, daemon=True)
    live.start()
    threads = {"0001-todo": live}
    request = layout.queue_dir(base) / "rejoin" / "0001-todo"
    conduct["_request"](base, "0001-todo")
    for _ in range(2):
        assert not conductor.take_requests(threads)
        assert request.is_file()
    holds = " · run · rejoin — 0001-todo: still running — its rescue holds the request"
    assert conductor.log.path.read_text().count(holds) == 1
    # Twin: a request `all` is not kept.
    request.unlink()
    conduct["_request"](base, "all")
    assert not conductor.take_requests(threads)
    assert not list((request.parent).iterdir())
    conduct["_request"](base, "0001-todo")
    gate.set()
    live.join()
    assert conductor.take_requests(threads)
    assert taken == ["0001-todo"]
    assert not request.exists()


@pytest.mark.slow
def test_a_new_executor_is_probed_mid_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    probe = (
        " · 0002-marks · spawn — probe-codex · model default · executor codex"
        " · load 0.0"
    )
    for missing, code in ((False, 0), (True, 1)):
        scratch = tmp_path / f"missing-{missing}"
        scratch.mkdir()
        hold = scratch / "hold"
        monkeypatch.setenv("FAKE_HOLD", str(hold))
        calls = fake("hold-0001-todo")
        calls.unlink(missing_ok=True)
        asked: list[str] = []

        def asks(name: str, missing: bool = missing, asked: list[str] = asked) -> bool:
            # The probe's asks alone: the roster asks too. Why: 0132-cloud-run D5.
            asked.append(f"{name} · {traceback.extract_stack(limit=2)[0].name}")
            return missing and name == "codex"

        conduct["main"].__globals__["_executor_missing"] = asks
        root = _primary(scratch)
        _version(root, "0001-todo", "- [ ] 1 — Todo\n")
        # A failed probe is kept: a second version on codex halts on it, unprobed.
        joining = ("0002-marks", "0003-hand") if missing else ("0002-marks",)

        def cut(
            root: Path = root,
            joining: tuple[str, ...] = joining,
            missing: bool = missing,
        ) -> None:
            # A folder no unlink removes: the poll skips it, and the run goes on.
            # Why: 0063-rejoin design D2.
            (layout.queue_dir(root) / "rejoin" / "planted").mkdir(parents=True)
            for change in joining:
                table = root / ".minions" / "changes" / change / "models.toml"
                table.parent.mkdir(parents=True, exist_ok=True)
                table.write_text('[converge]\nexecutor = "codex"\n')
                _version(root, change, "- [ ] 1 — Marks\n")
            requested = conduct["rejoin"](root, None if missing else "0002-marks")
            if not missing:
                assert requested == "rejoin: requested 0002-marks"

        join = _when_logged(root, (" · 0001-todo · spawn — build",), cut, hold)
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )
        join()

        lines = _log(root)
        made = _calls(calls)
        assert "release 0001-todo" in made
        if missing:
            assert "build 0002-marks" not in made
            assert made.count("probe") == 1
            assert asked.count("codex · probe") == 1
            for change in joining:
                assert not any(f" · rejoin — {change}" in line for line in lines)
                assert any(
                    line.endswith(
                        f" · {change} · halt — probe-codex — codex is not on PATH"
                        " · cause probe"
                    )
                    for line in lines
                )
            assert lines[-1].endswith(
                " · run · halt — halted 0002-marks 0003-hand · blocked none"
                " · released v0.1.0 · needs 0002-marks a fix, 0003-hand a fix"
            )
        else:
            assert made.count("probe") == 2
            assert made.count("checker") == 1
            assert "release 0002-marks" in made
            assert any(
                line.endswith(" · run · rejoin — 0002-marks: build") for line in lines
            )
            taken = next(i for i, line in enumerate(lines) if "rejoin — 0002" in line)
            assert any(line.endswith(probe) for line in lines[:taken])
            assert any(
                line.endswith(" · 0002-marks · check — probe-codex · pass")
                for line in lines[:taken]
            )
            assert any(
                line.endswith(
                    " · 0002-marks · check — probe-codex-checker · pass"
                    " · verdict changes-requested"
                )
                for line in lines[:taken]
            )
            assert any(
                line.endswith(
                    " · 0002-marks · spawn — converge-conformance-r1 · model default"
                    " · executor codex · load 0.0"
                )
                for line in lines
            )
            assert lines[-1].endswith(" · run · done — released v0.1.0 v0.2.0")

            stale = layout.queue_dir(root) / "rejoin" / "all"
            stale.touch()
            assert (
                _main(
                    conduct,
                    root,
                    "run",
                    "--executor",
                    "claude",
                    monkeypatch=monkeypatch,
                )
                == 0
            )
            assert not stale.exists()

            # A worker may link the folder elsewhere: the poll reads no link, deletes
            # nothing. Why: 0063-rejoin design D2.
            elsewhere = scratch / "operator-files"
            elsewhere.mkdir()
            (elsewhere / "kept-urls").touch()
            (elsewhere / "kept.gate").mkdir()
            shutil.rmtree(stale.parent)
            stale.parent.symlink_to(elsewhere)
            assert conduct["_requests"](layout.queue_dir(root)) == set()
            assert (elsewhere / "kept-urls").is_file()


def _claimed(conduct: dict[str, Any], root: Path) -> None:
    """Write a live claim held by this process."""
    active = layout.claim_file(root)
    active.mkdir(parents=True)
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text(platform.process(os.getpid(), "lstart"))


_MODELS = "\n\n".join(
    f'[{part}]\nmodel = "opus"\neffort = "high"'
    for part in ("build", "converge", "release")
)
_MODELS += "\n"


def _items(*slugs: str) -> str:
    """Return a brief's `## For the cut` section, one item per slug, all on opus."""
    line = "build opus high · converge opus high · release opus high · cut opus high"
    return "## For the cut\n" + "".join(
        f"{n}. **{slug}** · minor · after: none · debt: none\n   - models: {line}\n"
        for n, slug in enumerate(slugs, 1)
    )


def _swap_runner(conduct: dict[str, Any]) -> None:
    """Run `brief_check.py` by this interpreter and fetch no wheel: no `uv` needed."""
    names = conduct["main"].__globals__
    names["UV_RUN"] = (sys.executable,)
    names["_prefetch"] = lambda primary, rows: []


@pytest.mark.slow
def test_parallel_cuts_reserve_apart_and_start_one_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    archived = "openspec/changes/archive/0002-old/proposal.md"
    _commit(root, {archived: "---\nbump: minor\n---\n"}, "archive 0002-old")
    brief = tmp_path / "brief.md"
    brief.write_text(f"# brief\n\n{_items('a', 'b', 'c')}")
    good = f"brief={brief}"
    _swap_runner(conduct)
    starts: list[tuple[Path, str]] = []

    def start(primary: Path, executor: str) -> int:
        time.sleep(0.2)
        starts.append((primary, executor))
        _claimed(conduct, primary)
        return 4242

    names["_start_run"] = start
    said: list[str] = []
    threads = [
        threading.Thread(
            target=lambda slug=slug: said.append(
                conduct["cut"](root, slug, "minor", good, [], "claude", None, None)
            )
        )
        for slug in ("a", "b")
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    cuts = conduct["_cuts"](root)
    assert sorted(change[:5] for change in cuts) == ["0003-", "0004-"]
    assert starts == [(root, "claude")]
    assert sorted(line.split(" · ", 1)[1] for line in said) == [
        "run started · pid 4242",
        "the live run takes it",
    ]
    entry = {
        "bump": "minor",
        "brief": str(brief.resolve()),
        "after": [],
        "executor": "claude",
        "model": None,
        "effort": None,
        "halt": None,
        "dependencies": [],
        "models": _MODELS,
    }
    assert cuts == dict.fromkeys(cuts, entry)
    reserved = root / ".minions" / "cuts"
    assert sorted(os.listdir(reserved)) == sorted(cuts)

    def refused(*args: str) -> str:
        capsys.readouterr()
        command = ("cut", *args, "--executor", "claude")
        assert _main(conduct, root, *command, monkeypatch=monkeypatch) == 2
        return capsys.readouterr().out.strip()

    cannot = "cut: cannot run — "
    assert refused("A b", "minor", good) == f"{cannot}not a slug: A b"
    assert refused("c", "minor", str(brief)) == f"{cannot}expected brief=<path>"
    links = f"{cannot}expected after=<ids> or beside=<ids>: "
    assert refused("c", "minor", good, "0001-todo") == f"{links}0001-todo"
    twice = ("after=0001-todo", "after=0001-todo")
    assert refused("c", "minor", good, *twice) == f"{links}after=0001-todo"
    assert refused("c", "minor", good, "beside=x") == (
        f"{cannot}beside=x is not a change id"
    )
    assert refused("c", "minor", "brief=brief.md") == (
        f"{cannot}brief=brief.md is not an absolute path to a file"
    )
    assert refused("c", "minor", f"brief={tmp_path}") == (
        f"{cannot}brief={tmp_path} is not an absolute path to a file"
    )
    assert refused("c", "minor", good, "after=0009-none") == (
        f"{cannot}after=0009-none names no open version or queued cut"
    )
    with pytest.raises(SystemExit, match="2"):
        _main(conduct, root, "cut", "c", "major", good, monkeypatch=monkeypatch)
    shutil.rmtree(root / ".minions" / "runs" / "active")
    (root / "dirty.txt").write_text("x\n")
    queued = f"after=0001-todo,{min(cuts)}"
    assert refused("c", "minor", good, queued) == (
        "run: cannot run — the primary's tree is not clean"
    )
    (root / "dirty.txt").unlink()
    # A Codex cutter writes the brief's whole folder: one holding more is refused.
    capsys.readouterr()
    codex = ("cut", "c", "minor", good, "--executor", "codex")
    assert _main(conduct, root, *codex, monkeypatch=monkeypatch) == 2
    assert capsys.readouterr().out.strip() == (
        f"{cannot}a Codex cutter writes its brief's whole folder, and"
        f" {brief.resolve().parent} holds more than the brief: move the brief into a"
        " folder of its own"
    )
    assert (
        sorted(os.listdir(reserved)) == sorted(conduct["_cuts"](root)) == sorted(cuts)
    )

    # A run that does not start leaves its cut queued for the next run.
    def unstarted(primary: Path, executor: str) -> int:
        raise conduct["Stop"](2, "the run did not start — x")

    names["_start_run"] = unstarted
    assert refused("c", "minor", good) == (
        "cut: queued 0005-c · the run did not start — x"
    )
    assert conduct["_cuts"](root)["0005-c"]["halt"] is None
    _claimed(conduct, root)
    capsys.readouterr()
    alone = tmp_path / "alone" / "brief.md"
    alone.parent.mkdir()
    alone.write_text(
        "# brief\n\n## Dependencies\n| item | package | constraint | why |\n"
        "|---|---|---|---|\n| d | left-pad | 1.3.0 | a pad |\n"
        "| other | a | 1 | b |\n| d | `right-pad` | ^2 | a pad |\n\n"
        f"{_items('d')}"
    )
    args = ("cut", "d", "patch", f"brief={alone}", "beside=0001-todo")
    args += ("--executor", "codex", "--model", "opus")
    assert _main(conduct, root, *args, "--effort", "high", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out == "cut: queued 0006-d · the live run takes it\n"
    picked = {"bump": "patch", "executor": "codex", "model": "opus", "effort": "high"}
    picked["brief"] = str(alone.resolve())
    picked["beside"] = ["0001-todo"]
    picked["dependencies"] = [["left-pad", "1.3.0"], ["right-pad", "^2"]]
    assert conduct["_cuts"](root)["0006-d"] == {**entry, **picked}
    # A brief whose `## Dependencies` is prose reserves nothing.
    before = sorted(os.listdir(reserved))
    prose = tmp_path / "prose" / "brief.md"
    prose.parent.mkdir()
    prose.write_text("# brief\n\n## Dependencies\n\nleft-pad, any version\n")
    assert refused("e", "minor", f"brief={prose}") == (
        f"{cannot}the brief's ## Dependencies is neither None. nor a table of"
        " item · package · constraint · why"
    )
    assert sorted(os.listdir(reserved)) == before


@pytest.mark.slow
def test_a_cut_queues_its_models_file(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _claimed(conduct, root)
    _swap_runner(conduct)
    brief = tmp_path / "brief.md"
    brief.write_text(f"# brief\n\n{_items('a')}")
    said = conduct["cut"](
        root, "a", "minor", f"brief={brief}", [], "claude", None, None
    )
    assert said == "cut: queued 0001-a · the live run takes it"
    written = root / ".minions" / "changes" / "0001-a" / "models.toml"
    assert written.read_text() == _MODELS
    assert conduct["_cuts"](root)["0001-a"]["models"] == _MODELS
    # The check reads the file by hash, through no link.
    hashed = mflib.modelsfile.digest
    assert hashed(root, "0001-a") == hashlib.sha256(_MODELS.encode()).hexdigest()
    written.unlink()
    assert hashed(root, "0001-a") is None
    written.symlink_to(tmp_path / "brief.md")
    with pytest.raises(mflib.modelsfile.Broken, match=r"^it is a link$"):
        hashed(root, "0001-a")
    written.unlink()
    written.write_text(_MODELS)

    # A brief with no item for the slug, a runner that fails, prints text TOML
    # refuses, or is missing, or times out, reserves nothing.
    names = conduct["main"].__globals__
    runners = {
        "no item named `b`": (sys.executable,),
        "models for b: exit 3": (sys.executable, "-c", "raise SystemExit(3)"),
        "not TOML": (sys.executable, "-c", "print('[')"),
        "No such file": ("/nonexistent/uv",),
    }
    before = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
    for why, runner in runners.items():
        names["UV_RUN"] = runner
        with pytest.raises(conduct["Stop"]) as refused:
            conduct["cut"](
                root, "b", "minor", f"brief={brief}", [], "claude", None, None
            )
        assert refused.value.code == 2
        assert str(refused.value).startswith("cut: cannot run — ")
        assert why in str(refused.value)
        after = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
        assert after == before
        assert not (root / ".minions" / "changes" / "0002-b").exists()
    names["UV_RUN"] = (sys.executable, "-c", "import time; time.sleep(5)")
    names["GIT_TIMEOUT"] = 0.2
    with pytest.raises(conduct["Stop"], match="timed out"):
        conduct["cut"](root, "b", "minor", f"brief={brief}", [], "claude", None, None)

    # A link where the change's folder goes refuses the write, and reserves nothing.
    names["UV_RUN"] = (sys.executable,)
    names["GIT_TIMEOUT"] = 60
    brief.write_text(f"# brief\n\n{_items('a', 'b')}")
    (root / ".minions" / "changes" / "0002-b").symlink_to(tmp_path)
    with pytest.raises(conduct["Stop"], match=r"models\.toml cannot be written"):
        conduct["cut"](root, "b", "minor", f"brief={brief}", [], "claude", None, None)
    assert sorted(os.listdir(root / ".minions" / "cuts")) == before[0]


def test_a_cut_queues_a_codex_fixer(tmp_path: Path, fake: Callable[..., Path]) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _claimed(conduct, root)
    _swap_runner(conduct)
    brief = tmp_path / "brief.md"
    items = _items("a").replace(
        "cut opus high", "cut opus high · fix codex/gpt-6.1-sol medium"
    )
    brief.write_text(f"# brief\n\n{items}")
    said = conduct["cut"](
        root, "a", "minor", f"brief={brief}", [], "claude", None, None
    )
    assert said == "cut: queued 0001-a · the live run takes it"
    written = root / ".minions" / "changes" / "0001-a" / "models.toml"
    assert tomllib.loads(written.read_text())["converge"]["fix"] == {
        "executor": "codex",
        "model": "gpt-6.1-sol",
        "effort": "medium",
    }
    assert conduct["_models"](
        root / ".minions", "0001-a", "converge.fix", "claude"
    ) == (
        "codex",
        "gpt-6.1-sol",
        "medium",
    )


def test_an_npm_row_is_plain_only_at_an_exact_version() -> None:
    plain_row = schema.plain_row
    plain = (
        ("npm:vue", "3.5.43"),
        ("npm:@vitejs/plugin-vue", "6.0.1"),
        ("npm:vue", "3.5.43-beta.1"),
        ("left-pad", ">=1.3,<2"),
        ("right-pad", "==2.0.1"),
    )
    refused = (
        ("npm:vue", "^3.5.43"),
        ("npm:vue", "~3.5.43"),
        ("npm:vue", "3.5"),
        ("npm:vue", "latest"),
        ("npm:vue", ">=3.5.43"),
        ("npm:vue", "https://registry.invalid/vue-3.5.43.tgz"),
        ("npm:vue", "./vendor/vue"),
        ("npm:vue", "github:vuejs/core"),
        ("npm:vue", "git+https://example.invalid/vue.git#3.5.43"),
        ("npm:vue@npm:other", "1.0.0"),
        ("npm:Vue", "3.5.43"),
        ("npm:", "3.5.43"),
        ("npm:@scope", "3.5.43"),
        ("left-pad", "1.3.0"),
        ("left-pad", "^2"),
        ("https://index.invalid/left-pad.whl", ">=1"),
    )
    assert [plain_row(*row) for row in plain] == [True] * len(plain)
    assert [plain_row(*row) for row in refused] == [False] * len(refused)


_FAKE_UV = """
import json
import os
import sys
import time
from pathlib import Path

with Path(os.environ["FAKE_UV_RECORD"]).open("a") as file:
    file.write(json.dumps({"argv": sys.argv[1:], "env": dict(os.environ)}) + "\\n")
time.sleep(float(os.environ.get("FAKE_UV_SLEEP", "0")))
sys.exit(int(os.environ.get("FAKE_UV_EXIT", "0")))
"""


def test_an_operators_uv_python_reaches_no_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0150-debt-paydown-5 design D13.
    conduct = _conduct()
    root = _primary(tmp_path)
    repo = (root, root / ".git")
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    _clear_uv_and_pip(monkeypatch)
    for name in ("UV_PYTHON", "PIP_INDEX_URL", "UV_INDEX_URL", "PIP_CACHE_DIR"):
        monkeypatch.setenv(name, "operator")
    monkeypatch.setenv("KEPT", "yes")
    pairs = ["-u", "VIRTUAL_ENV"]
    for name in ("PIP_CACHE_DIR", "PIP_INDEX_URL", "UV_INDEX_URL", "UV_PYTHON"):
        pairs += ["-u", name]

    for executor in conduct["EXECUTORS"]:
        command = conduct["argv"](executor, "Do it.", root, None, None, repo)

        assert command[: len(pairs) + 1] == ["env", *pairs]
        assert command[len(pairs) + 1 :][: len(conduct["HOOKS_OFF"])] == list(
            conduct["HOOKS_OFF"]
        )


def test_an_operators_uv_python_reaches_no_preparation_or_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0150-debt-paydown-5 design D13.
    conduct = _conduct()
    root = _primary(tmp_path)
    skills = tmp_path / "skills"
    (skills / "mf-new" / "scripts").mkdir(parents=True)
    (skills / "mf-new" / "scripts" / "a.py").write_text("# /// script\n# ///\n")
    for name in ("UV_PYTHON", "PIP_INDEX_URL", "VIRTUAL_ENV"):
        monkeypatch.setenv(name, "operator")
    monkeypatch.setenv("KEPT", "yes")
    seen: list[dict[str, str]] = []

    def run(
        command: list[str], env: dict[str, str] | None = None, **_: object
    ) -> subprocess.CompletedProcess[str]:
        if command[0] == "uv" and env is not None:
            seen.append(env)
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr(subprocess, "run", run)

    assert conduct["_sync_scripts"](root, [skills]) is None
    assert conduct["_prefetch"](root, [["left-pad", ">=1.3"]]) == []

    cache = str(root / ".minions" / "uv-cache")
    assert len(seen) == 2
    for env in seen:
        assert [n for n in env if n.startswith(("UV_", "PIP_"))] == ["UV_CACHE_DIR"]
        assert env["UV_CACHE_DIR"] == cache
        assert "VIRTUAL_ENV" not in env
        assert env["KEPT"] == "yes"


@pytest.mark.slow
def test_a_cut_prefetches_its_approved_wheels(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    _claimed(conduct, root)
    _swap_runner(conduct)
    names["_prefetch"] = conduct["_prefetch"]
    bin_ = tmp_path / "uv-bin"
    bin_.mkdir()
    (bin_ / "uv").write_text(f"#!{sys.executable} -S{_FAKE_UV}")
    (bin_ / "uv").chmod(0o755)
    record = tmp_path / "uv-record.jsonl"
    monkeypatch.setenv("PATH", str(bin_), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_UV_RECORD", str(record))
    for name in ("UV_INDEX_URL", "UV_DEFAULT_INDEX", "PIP_INDEX_URL"):
        monkeypatch.setenv(name, "https://index.invalid/simple")
    monkeypatch.setenv("UV_CACHE_DIR", str(tmp_path / "other-cache"))
    brief = tmp_path / "brief.md"
    scratch = root / ".minions" / "tmp"

    def cut(*rows: str) -> str:
        table = "".join(f"| a | {row} | a pad |\n" for row in rows)
        section = (
            "| item | package | constraint | why |\n|---|---|---|---|\n" + table
            if rows
            else "None.\n"
        )
        brief.write_text(f"# brief\n\n## Dependencies\n{section}\n{_items('a')}")
        return conduct["cut"](
            root, "a", "minor", f"brief={brief}", [], "claude", None, None
        )

    def fetched() -> list[dict[str, Any]]:
        lines = record.read_text().splitlines() if record.is_file() else []
        record.unlink(missing_ok=True)
        return [json.loads(line) for line in lines]

    # A brief with no row runs no fetch.
    assert cut() == "cut: queued 0001-a · the live run takes it"
    assert fetched() == []

    # Each approved row is one wheels-only fetch from PyPI, into the primary's cache.
    assert cut("left-pad | >=1.3, <2", "right-pad | ==2.0.1") == (
        "cut: queued 0002-a · the live run takes it"
    )
    runs = fetched()
    cache = str(root / ".minions" / "uv-cache")
    head = ["pip", "install", "--no-config", "--no-build", "--default-index"]
    head += ["https://pypi.org/simple", "--target"]
    assert [run["argv"][:7] for run in runs] == [head, head]
    assert [run["argv"][8:] for run in runs] == [
        ["left-pad>=1.3, <2"],
        ["right-pad==2.0.1"],
    ]
    for run in runs:
        assert run["argv"][7].startswith(f"{scratch}{os.sep}")
        assert not Path(run["argv"][7]).exists()
        kept = [n for n in run["env"] if n.startswith(("UV_", "PIP_"))]
        assert kept == ["UV_CACHE_DIR"]
        assert run["env"]["UV_CACHE_DIR"] == cache
    assert os.listdir(scratch) == []

    # A row that is no plain package and specifier stops the cut before any fetch.
    before = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
    refused = (
        "left-pad | @ https://index.invalid/left-pad.whl",
        "https://index.invalid/left-pad.whl | >=1",
        "./vendor/left-pad | >=1",
        "left-pad | >=1 @ /tmp/left-pad",
        "left-pad | 1.3.0",
        "left-pad | ^2",
    )
    for row in refused:
        with pytest.raises(conduct["Stop"]) as stopped:
            cut("right-pad | ==2.0.1", row)
        assert stopped.value.code == 2
        said = str(stopped.value)
        assert said.startswith("cut: cannot run — the brief's row ")
        assert row.replace(" | ", " ") in said
        assert fetched() == []
        after = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
        assert after == before
        assert not (root / ".minions" / "changes" / "0003-a").exists()

    # A failed or unfinished fetch names its package and leaves no scratch.
    monkeypatch.setenv("FAKE_UV_EXIT", "1")
    with pytest.raises(conduct["Stop"]) as failed:
        cut("left-pad | >=1.3")
    assert failed.value.code == 2
    assert str(failed.value) == "cut: cannot run — fetching left-pad failed: exit 1"
    assert len(fetched()) == 1
    monkeypatch.delenv("FAKE_UV_EXIT")
    monkeypatch.setenv("FAKE_UV_SLEEP", "5")
    names["PREFETCH_SECONDS"] = 0.2
    with pytest.raises(conduct["Stop"]) as slow:
        cut("left-pad | >=1.3")
    assert str(slow.value) == "cut: cannot run — fetching left-pad failed: timed out"
    names["PREFETCH_SECONDS"] = 600
    monkeypatch.delenv("FAKE_UV_SLEEP")
    with monkeypatch.context() as bare:
        bare.setenv("PATH", str(tmp_path / "no-uv"))
        with pytest.raises(conduct["Stop"], match="failed: No such file") as gone:
            conduct["_prefetch"](root, [["left-pad", ">=1.3"]])
    assert gone.value.code == 2
    assert os.listdir(scratch) == []
    after = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
    assert after == before

    # A link where the scratch folder goes stops the cut before any fetch.
    fetched()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    shutil.rmtree(scratch)
    scratch.symlink_to(elsewhere)
    with pytest.raises(conduct["Stop"], match="scratch folder") as linked:
        cut("left-pad | >=1.3")
    assert linked.value.code == 2
    assert fetched() == []
    assert os.listdir(elsewhere) == []


@pytest.mark.slow
def test_a_cut_refuses_an_npm_row_that_is_no_exact_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    fake_sandbox_exec: Path,
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    _claimed(conduct, root)
    _swap_runner(conduct)
    names["_prefetch"] = conduct["_prefetch"]
    npm = _fake_npm(tmp_path, monkeypatch)
    bin_ = tmp_path / "uv-bin"
    bin_.mkdir()
    (bin_ / "uv").write_text(f"#!{sys.executable} -S{_FAKE_UV}")
    (bin_ / "uv").chmod(0o755)
    record = tmp_path / "uv-record.jsonl"
    monkeypatch.setenv("PATH", str(bin_), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_UV_RECORD", str(record))
    brief = tmp_path / "brief.md"

    def cut(*rows: str) -> str:
        table = "".join(f"| a | {row} | a pad |\n" for row in rows)
        head = "| item | package | constraint | why |\n|---|---|---|---|\n"
        brief.write_text(f"# brief\n\n## Dependencies\n{head}{table}\n{_items('a')}")
        return conduct["cut"](
            root, "a", "minor", f"brief={brief}", [], "claude", None, None
        )

    def fetched() -> list[list[str]]:
        lines = record.read_text().splitlines() if record.is_file() else []
        record.unlink(missing_ok=True)
        return [json.loads(line)["argv"] for line in lines]

    # A plain npm row is no wheel: the Python row beside it is the only wheel fetch.
    assert cut("npm:vue | 3.5.43", "left-pad | >=1.3") == (
        "cut: queued 0001-a · the live run takes it"
    )
    assert [argv[-1] for argv in fetched()] == ["left-pad>=1.3"]
    assert ["vue@3.5.43" in run["argv"] for run in _npm_runs(npm)] == [True]

    # A row out of shape stops the cut before any fetch, the good rows included.
    before = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
    refused = (
        "npm:vue | ^3.5.43",
        "npm:vue | latest",
        "npm:vue | https://registry.invalid/vue-3.5.43.tgz",
        "npm:vue | ./vendor/vue",
        "npm:vue | github:vuejs/core",
        "npm:vue@npm:other | 1.0.0",
    )
    for row in refused:
        with pytest.raises(conduct["Stop"]) as stopped:
            cut("left-pad | >=1.3", row)
        assert stopped.value.code == 2
        package, constraint = row.split(" | ")
        assert str(stopped.value) == (
            f"cut: cannot run — the brief's row {package} {constraint} is not"
            " npm:<name> at an exact version"
        )
        assert fetched() == []
        assert _npm_runs(npm) == []
        after = (sorted(os.listdir(root / ".minions" / "cuts")), conduct["_cuts"](root))
        assert after == before
        assert not (root / ".minions" / "changes" / "0002-a").exists()


_FAKE_NPM = """
import json
import os
import shutil
import sys
import time
from pathlib import Path

cwd = Path.cwd()


def read(name):
    return (cwd / name).read_text() if (cwd / name).is_file() else None


record = {
    "argv": sys.argv[1:],
    "env": dict(os.environ),
    "cwd": str(cwd),
    "manifest": read("package.json"),
    "lock": read("package-lock.json"),
}
log = Path(os.environ["FAKE_NPM_RECORD"])
seen = len(log.read_text().splitlines()) if log.is_file() else 0
with log.open("a") as file:
    file.write(json.dumps(record) + "\\n")
tree = os.environ.get("FAKE_NPM_LOCK_" + sys.argv[1].upper())
tree = tree or os.environ.get("FAKE_NPM_LOCK")
steps = os.environ.get("FAKE_NPM_STEPS")
if steps:
    tree = steps.split(os.pathsep)[seen]
if tree:
    (cwd / "node_modules").mkdir(exist_ok=True)
    shutil.copy(tree, cwd / "node_modules" / ".package-lock.json")
time.sleep(float(os.environ.get("FAKE_NPM_SLEEP", "0")))
sys.exit(int(os.environ.get("FAKE_NPM_EXIT", "0")))
"""


def _fake_npm(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `npm` first on `PATH`; return the file it records each run in."""
    folder = tmp_path / "npm-bin"
    folder.mkdir()
    (folder / "npm").write_text(f"#!{sys.executable} -S{_FAKE_NPM}")
    (folder / "npm").chmod(0o755)
    record = tmp_path / "npm-record.jsonl"
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setenv("FAKE_NPM_RECORD", str(record))
    return record


def _npm_runs(record: Path) -> list[dict[str, Any]]:
    """Return each run the fake `npm` recorded, then forget them."""
    lines = record.read_text().splitlines() if record.is_file() else []
    record.unlink(missing_ok=True)
    return [json.loads(line) for line in lines]


def _hidden_lock(path: Path, *packages: tuple[str, str, bool]) -> str:
    """Write the `node_modules/.package-lock.json` the fake `npm` leaves; return it."""
    entries: dict[str, dict[str, Any]] = {"node_modules/linked": {"link": True}}
    for key, version, script in packages:
        entries[f"node_modules/{key}"] = {"version": version}
        if script:
            entries[f"node_modules/{key}"]["hasInstallScript"] = True
    path.write_text(json.dumps({"lockfileVersion": 3, "packages": entries}))
    return str(path)


_LOCKED = {
    "ui/package.json": '{"name": "ui"}\n',
    "ui/package-lock.json": '{"lockfileVersion": 3}\n',
}


@pytest.mark.skipif(shutil.which("npm") is None, reason="needs a real npm")
def test_the_npm_fetch_flags_load_in_the_real_npm(tmp_path: Path) -> None:
    # The fake npm never loads configuration: the real one refuses one path as both.
    flags = _conduct()["_npm_flags"](tmp_path, tmp_path / "cache")
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path)}
    ours = subprocess.run(
        ["npm", "config", "get", "registry", *flags],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert ours.returncode == 0, ours.stderr
    shared = ["--userconfig", "/dev/null", "--globalconfig", "/dev/null"]
    both = subprocess.run(
        ["npm", "config", "get", "registry", *shared],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert both.returncode != 0  # the probe sees the refusal this test guards


@pytest.mark.slow
def test_a_cut_fetches_the_npm_rows_it_approves(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_sandbox_exec: Path,
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    record = _fake_npm(tmp_path, monkeypatch)
    for name in ("NPM_TOKEN", "NPM_CONFIG_REGISTRY", "npm_config_cache", "GH_TOKEN"):
        monkeypatch.setenv(name, "leak")
    monkeypatch.setenv("KEPT", "yes")
    scratch = root / ".minions" / "tmp"
    cache = root / ".minions" / "npm-cache"
    rows = [["npm:vue", "3.5.43"], ["npm:@vitejs/plugin-vue", "6.0.1"]]
    flags = ["--ignore-scripts", "--no-audit", "--no-fund"]
    flags += ["--registry", "https://registry.npmjs.org/", "--userconfig", "<user>"]
    flags += ["--globalconfig", "<global>", "--cache", str(cache), "--before"]

    def stripped(run: dict[str, Any]) -> list[str]:
        # npm refuses one path as both configs: each is its own, empty, in the scratch.
        argv = list(run["argv"])
        paths = []
        for flag, mark in (("--userconfig", "<user>"), ("--globalconfig", "<global>")):
            at = argv.index(flag) + 1
            paths.append(Path(argv[at]))
            argv[at] = mark
        assert paths[0] != paths[1]
        for path in paths:
            assert path.parent.resolve() == Path(run["cwd"]).resolve()
            assert not path.exists()
        return argv

    # No lock: each row installs, in order, into a scratch folder of its own.
    assert conduct["_prefetch"](root, rows) == []
    runs = _npm_runs(record)
    assert [run["argv"][:3] for run in runs] == [
        ["install", "--no-save", "vue@3.5.43"],
        ["install", "--no-save", "@vitejs/plugin-vue@6.0.1"],
    ]
    for run in runs:
        assert stripped(run)[3:-1] == flags
        week = datetime.date.today() - datetime.date.fromisoformat(run["argv"][-1])
        assert 6 <= week.days <= 8
        folder = Path(run["cwd"])
        assert folder.parent == scratch.resolve()
        env = run["env"]
        assert not [n for n in env if n.lower().startswith("npm_config_")]
        assert not [n for n in env if n.startswith("NPM_")]
        assert "GH_TOKEN" not in env
        assert env["KEPT"] == "yes"
        assert Path(env["HOME"]).resolve() == Path(env["TMPDIR"]).resolve() == folder
        assert run["manifest"] == "{}"
        assert run["lock"] is None
    assert os.listdir(scratch) == []
    assert cache.is_dir()
    assert fake_sandbox_exec.read_text() == platform.profile(
        conduct["_policy"]([folder, cache], Path.home(), network=True)
    )
    assert "network" not in fake_sandbox_exec.read_text()

    # A tracked lock installs first, from the default branch's own files.
    _commit(root, _LOCKED, "lock")
    assert conduct["_prefetch"](root, rows[:1]) == []
    ci, install = _npm_runs(record)
    assert ci["argv"][0] == "ci"
    assert stripped(ci)[1:-1] == flags
    assert install["argv"][:3] == ["install", "--no-save", "vue@3.5.43"]
    assert ci["cwd"] == install["cwd"]
    for run in (ci, install):
        assert run["manifest"] == _LOCKED["ui/package.json"]
        assert run["lock"] == _LOCKED["ui/package-lock.json"]
    assert conduct["_prefetch"](root, []) == []
    assert [run["argv"][0] for run in _npm_runs(record)] == ["ci"]
    assert os.listdir(scratch) == []

    # A failure or a timeout names the package, or the lock, and leaves no scratch.
    monkeypatch.setenv("FAKE_NPM_EXIT", "1")
    with pytest.raises(conduct["Stop"]) as failed:
        conduct["_prefetch"](root, rows[:1])
    assert failed.value.code == 2
    assert str(failed.value) == (
        "cut: cannot run — fetching ui/package-lock.json failed: exit 1"
    )
    assert [run["argv"][0] for run in _npm_runs(record)] == ["ci"]
    monkeypatch.delenv("FAKE_NPM_EXIT")
    monkeypatch.setenv("FAKE_NPM_SLEEP", "5")
    names["PREFETCH_SECONDS"] = 0.2
    with pytest.raises(conduct["Stop"]) as slow:
        conduct["_prefetch"](root, rows[:1])
    assert str(slow.value) == (
        "cut: cannot run — fetching ui/package-lock.json failed: timed out"
    )
    names["PREFETCH_SECONDS"] = 600
    monkeypatch.delenv("FAKE_NPM_SLEEP")
    _git(root, "rm", "-q", "-r", "ui")
    _git(root, "commit", "-q", "-m", "drop the lock")
    monkeypatch.setenv("FAKE_NPM_EXIT", "3")
    with pytest.raises(conduct["Stop"]) as row:
        conduct["_prefetch"](root, rows)
    assert str(row.value) == "cut: cannot run — fetching npm:vue failed: exit 3"
    monkeypatch.delenv("FAKE_NPM_EXIT")
    _npm_runs(record)

    def gone(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    with monkeypatch.context() as broken:
        broken.setitem(names, "_fetch_run", gone)
        with pytest.raises(conduct["Stop"]) as missing:
            conduct["_prefetch"](root, rows)
    assert str(missing.value) == (
        "cut: cannot run — fetching npm:vue failed: No such file or directory"
    )
    assert os.listdir(scratch) == []

    # No `sandbox-exec` stops the fetch with 2 before any run.
    real = shutil.which
    with monkeypatch.context() as bare:
        bare.setattr(
            shutil,
            "which",
            lambda name, *a, **k: (
                None if name == "sandbox-exec" else real(name, *a, **k)
            ),
        )
        with pytest.raises(conduct["Stop"], match="sandbox-exec is not on PATH") as bad:
            conduct["_prefetch"](root, rows)
    assert bad.value.code == 2
    assert _npm_runs(record) == []

    # A link where the cache or the scratch folder goes stops the fetch before any run.
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    shutil.rmtree(cache)
    cache.symlink_to(elsewhere)
    with pytest.raises(conduct["Stop"], match="npm cache") as cached:
        conduct["_prefetch"](root, rows)
    assert cached.value.code == 2
    cache.unlink()
    shutil.rmtree(scratch)
    scratch.symlink_to(elsewhere)
    with pytest.raises(conduct["Stop"], match="scratch folder") as linked:
        conduct["_prefetch"](root, rows)
    assert linked.value.code == 2
    assert _npm_runs(record) == []
    assert os.listdir(elsewhere) == []


def test_the_fetch_command_starts_sandbox_exec_with_dash_p(
    tmp_path: Path, fake_sandbox_exec: Path
) -> None:
    writes = tmp_path / "writes"
    writes.mkdir()

    done = _conduct()["_fetch_run"](
        ["sh", "-c", "echo fetched"], tmp_path, [writes], dict(os.environ), 10
    )

    assert done.returncode == 0
    assert done.stdout == "fetched\n"
    lines = fake_sandbox_exec.read_text().splitlines()
    assert lines[0] == "(version 1)"
    assert "(deny network*)" not in lines


def test_a_missing_npm_halts_by_name_only_where_it_is_needed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_sandbox_exec: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    record = _fake_npm(tmp_path, monkeypatch)
    real = shutil.which
    monkeypatch.setattr(
        shutil,
        "which",
        lambda name, *a, **k: None if name == "npm" else real(name, *a, **k),
    )
    fetch = conduct["_fetch_npm"]

    # Neither a row nor a lock: `npm` is not looked for, and nothing runs.
    assert fetch(root, [], "cut") == []
    assert fetch(root, [["left-pad", ">=1.3"]], "cut") == []

    # An npm row needs it.
    with pytest.raises(conduct["Stop"]) as row:
        fetch(root, [["npm:vue", "3.5.43"]], "cut")
    assert row.value.code == 2
    assert str(row.value) == "cut: cannot run — npm is not on PATH"

    # A tracked lock needs it, at a run's start too.
    _commit(root, _LOCKED, "lock")
    with pytest.raises(conduct["Stop"]) as lock:
        fetch(root, [], "run")
    assert str(lock.value) == "run: cannot run — npm is not on PATH"
    assert conduct["_fetch_locks"](root) == "run: cannot run — npm is not on PATH"
    assert _npm_runs(record) == []
    assert not fake_sandbox_exec.exists()


@pytest.mark.slow
def test_a_cut_prints_the_new_packages_of_the_tree(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake_sandbox_exec: Path,
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    _claimed(conduct, root)
    _swap_runner(conduct)
    names["_prefetch"] = conduct["_prefetch"]
    record = _fake_npm(tmp_path, monkeypatch)
    held = [("esbuild", "0.25.0", True), ("left", "1.0.0", False)]
    grown = [
        ("esbuild", "0.25.0", True),
        ("left", "1.1.0", False),
        ("vue", "3.5.43", True),
        ("vue/node_modules/@vue/shared", "3.5.43", False),
    ]
    monkeypatch.setenv("FAKE_NPM_LOCK_CI", _hidden_lock(tmp_path / "held.json", *held))
    grown_lock = _hidden_lock(tmp_path / "grown.json", *grown)
    monkeypatch.setenv("FAKE_NPM_LOCK_INSTALL", grown_lock)
    lines = [
        "npm: new @vue/shared 3.5.43",
        "npm: new left 1.1.0",
        "npm: new vue 3.5.43 · install script",
    ]
    brief = tmp_path / "brief.md"
    table = "| item | package | constraint | why |\n|---|---|---|---|\n"
    table += "| a | npm:vue | 3.5.43 | the ui |\n"
    brief.write_text(f"# brief\n\n## Dependencies\n{table}\n{_items('a')}")

    # Two locks name the same new packages: each line is printed once.
    _commit(
        root,
        {**_LOCKED, "docs/package.json": "{}\n", "docs/package-lock.json": "{}\n"},
        "locks",
    )
    assert conduct["_prefetch"](root, [["npm:vue", "3.5.43"]]) == lines
    assert len(_npm_runs(record)) == 4
    assert conduct["_prefetch"](root, []) == []
    _npm_runs(record)

    # A tree no run could read lists nothing.
    unread = tmp_path / "unread.json"
    for text in ("{", "[]", "{}", '{"packages": []}', '{"packages": {"a": 1}}'):
        unread.write_text(text)
        monkeypatch.setenv("FAKE_NPM_LOCK_INSTALL", str(unread))
        assert conduct["_fetch_npm"](root, [["npm:vue", "3.5.43"]], "cut") == []
    monkeypatch.setenv("FAKE_NPM_LOCK_INSTALL", grown_lock)
    _npm_runs(record)

    # `cut` prints the lines before its own.
    capsys.readouterr()
    said = conduct["cut"](
        root, "a", "minor", f"brief={brief}", [], "claude", None, None
    )
    assert capsys.readouterr().out == "".join(f"{line}\n" for line in lines)
    assert said == "cut: queued 0001-a · the live run takes it"

    # A later install prunes the earlier unsaved row: each row's package still lists.
    _git(root, "rm", "-q", "-r", "ui", "docs")
    _git(root, "commit", "-q", "-m", "drop the locks")
    _npm_runs(record)
    first = _hidden_lock(tmp_path / "first.json", ("left-pad", "1.3.0", False))
    second = _hidden_lock(tmp_path / "second.json", ("is-number", "7.0.0", True))
    monkeypatch.delenv("FAKE_NPM_LOCK_INSTALL")
    monkeypatch.setenv("FAKE_NPM_STEPS", os.pathsep.join([first, second]))
    rows = [["npm:left-pad", "1.3.0"], ["npm:is-number", "7.0.0"]]
    assert conduct["_fetch_npm"](root, rows, "cut") == [
        "npm: new is-number 7.0.0 · install script",
        "npm: new left-pad 1.3.0",
    ]


@pytest.mark.slow
def test_a_run_start_fetches_each_tracked_lock(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    fake_sandbox_exec: Path,
) -> None:
    # No lower layer reaches `Run.ship()`'s order. Why: 0121-ui-prepare design D2.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    record = _fake_npm(tmp_path, monkeypatch)

    # No lock tracked: no fetch.
    assert conduct["_fetch_locks"](root) is None
    assert _npm_runs(record) == []

    # A failed fetch halts the run before any worker, naming the lock.
    _commit(root, _LOCKED, "lock")
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    monkeypatch.setenv("FAKE_NPM_EXIT", "1")
    assert _run_claude(conduct, root, monkeypatch) == 1
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert (
        " · run · halt — run: cannot run — fetching ui/package-lock.json failed: exit 1"
        in log
    )
    assert _calls(calls) == []
    assert [run["argv"][0] for run in _npm_runs(record)] == ["ci"]
    monkeypatch.delenv("FAKE_NPM_EXIT")

    # A lock: one `npm ci` of the default branch's files, before any worker.
    assert _run_claude(conduct, root, monkeypatch) == 0
    (run,) = _npm_runs(record)
    assert run["argv"][0] == "ci"
    assert run["lock"] == _LOCKED["ui/package-lock.json"]
    assert "release 0001-todo" in _calls(calls)

    # A default branch git cannot list holds no lock.
    _git(root, "branch", "-m", "main", "trunk")
    assert conduct["_fetch_locks"](root) is None
    assert _npm_runs(record) == []


@pytest.mark.slow
def test_a_started_run_is_seen_by_its_claim_or_its_end(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    start, claim, detach, stop = (
        names[name] for name in ("_start_run", "_claim", "_detach", "Stop")
    )
    root = _primary(tmp_path)

    def log() -> Path:
        return layout.runs_dir(root) / "detached.log"

    # A run that ended before its claim was read: `run: done`, a pin line after it.
    kept = Path.home() / ".mf-ship-origin"
    kept.mkdir(exist_ok=True)
    (kept / "source").write_text(f"{tmp_path / 'nowhere'}\n")
    (kept / "pending").write_text("v9.9.9\n")
    names["_claim"] = lambda active: "none"
    pid = start(root, "claude")
    lines = log().read_text().splitlines()
    assert lines[-2].startswith("run: done · ")
    assert lines[-1].startswith("pin: cannot move — ")
    (kept / "pending").unlink()

    # A run whose claim is live.
    children: list[subprocess.Popen[bytes]] = []

    def sleeper(primary: Path, executor: str) -> subprocess.Popen[bytes]:
        children.append(subprocess.Popen(["sleep", "5"]))
        return children[-1]

    names["_claim"], names["_detach"] = (lambda active: "live"), sleeper
    try:
        assert start(root, "claude") == children[0].pid != pid
    finally:
        children[0].kill()
        children[0].wait()

    # A child that says nothing.
    names["_claim"] = lambda active: "none"
    names["_detach"] = lambda primary, executor: subprocess.Popen(
        [sys.executable, "-c", "pass"]
    )
    with pytest.raises(
        stop, match=r"^the run did not start — no line in \.minions/runs/detached\.log$"
    ):
        start(root, "claude")

    # A run that stops at its preconditions names them.
    names["_claim"], names["_detach"] = claim, detach
    (root / "dirty.txt").write_text("x\n")
    with pytest.raises(
        stop,
        match=r"^the run did not start — run: cannot run — the primary's tree is not"
        " clean$",
    ):
        start(root, "claude")
    (root / "dirty.txt").unlink()

    capsys.readouterr()
    args = ("run", "--executor", "claude", "--detach")
    assert _main(conduct, root, *args, monkeypatch=monkeypatch) == 0
    assert re.fullmatch(r"run: started · pid \d+\n", capsys.readouterr().out)
    deadline = time.monotonic() + 30
    while log().read_text().count("run: done · ") < 2 and time.monotonic() < deadline:
        time.sleep(0.1)
    assert log().read_text().count("run: done · ") == 2


@pytest.mark.slow
def test_a_request_at_a_runs_close_starts_the_next_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    queue = layout.queue_dir(root)
    active = root / ".minions" / "runs" / "active"
    starts: list[tuple[Path, str]] = []

    def start(primary: Path, executor: str) -> int:
        starts.append((primary, executor))
        return 4242

    names["_start_run"] = start

    def ships(request: bool) -> None:
        def ship(self: object) -> int:
            vars(self)["seen"] = set()
            if request:
                conduct["_request"](root, "all")
            return 0

        monkeypatch.setattr(names["Run"], "ship", ship)

    def run() -> str:
        capsys.readouterr()
        assert conduct["run"](root, "claude", False) == 0
        assert not active.exists()
        return capsys.readouterr().out

    ships(request=True)
    assert run().endswith("run: next started · pid 4242\n")
    assert starts == [(root, "claude")]
    conduct["_requests"](queue)
    ships(request=False)
    assert "next started" not in run()
    assert starts == [(root, "claude")]

    # A request the close cannot read starts none: a folder, a link, a refused list.
    (queue / "rejoin" / "planted").mkdir()
    assert "next started" not in run()
    (queue / "rejoin" / "planted").rmdir()
    conduct["_request"](root, "all")
    listdir = os.listdir
    monkeypatch.setattr(os, "listdir", lambda fd: ["gone"])
    assert not mflib.queue.requested(queue)
    monkeypatch.setattr(os, "listdir", listdir)
    elsewhere = tmp_path / "operator-files"
    shutil.move(queue / "rejoin", elsewhere)
    (queue / "rejoin").symlink_to(elsewhere)
    assert not mflib.queue.requested(queue)
    (queue / "rejoin").unlink()
    shutil.move(elsewhere, queue / "rejoin")
    assert mflib.queue.requested(queue)

    # A start that stops prints its line.
    def unstarted(primary: Path, executor: str) -> int:
        raise conduct["Stop"](2, "the run did not start — x")

    names["_start_run"] = unstarted
    assert run().endswith("the run did not start — x\n")

    # A home folder that refuses the lock removes the claim and starts none.
    names["_start_run"] = start
    queue.rename(tmp_path / "queue-aside")
    queue.write_text("")
    assert run().endswith(
        "the home folder refuses the queue: File exists; run it outside a sandbox\n"
    )
    queue.unlink()
    (tmp_path / "queue-aside").rename(queue)
    assert starts == [(root, "claude")]

    # A run that fails before it reads the queue starts no next run.
    def broken(self: object, primary: Path, executor: str) -> None:
        raise ValueError("broken")

    init = names["Run"].__init__
    monkeypatch.setattr(names["Run"], "__init__", broken)
    with pytest.raises(ValueError, match="broken"):
        conduct["run"](root, "claude", False)
    assert not active.exists()
    assert starts == [(root, "claude")]
    monkeypatch.setattr(names["Run"], "__init__", init)
    conduct["_requests"](queue)

    # A cut queued during the run starts the next one; a cut the run read starts none.
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")

    def reads(seen: set[str]) -> None:
        def ship(self: object) -> int:
            vars(self)["seen"] = seen
            _queued(conduct, root, "0001-a", brief)
            return 0

        monkeypatch.setattr(names["Run"], "ship", ship)

    reads(set())
    assert run().endswith("run: next started · pid 4242\n")
    assert starts == [(root, "claude")] * 2
    reads({"0001-a"})
    assert "next started" not in run()
    assert starts == [(root, "claude")] * 2


def _queued(
    conduct: dict[str, Any],
    root: Path,
    change: str,
    brief: Path,
    after: tuple[str, ...] = (),
    executor: str = "claude",
    halt: str | None = None,
    dependencies: tuple[tuple[str, str], ...] = (),
    beside: tuple[str, ...] = (),
    models: str | None = None,
) -> None:
    """Queue a cut as `conduct.py cut` does: its reservation, then its entry."""
    layout.cuts_dir(root).mkdir(parents=True, exist_ok=True)
    layout.cut_reservation(root, change).touch()
    (layout.queue_dir(root) / "cuts").mkdir(parents=True, exist_ok=True)
    entry = {
        "bump": "minor",
        "brief": str(brief),
        "after": list(after),
        "executor": executor,
        "model": None,
        "effort": None,
        "halt": halt,
        "dependencies": [list(row) for row in dependencies],
    }
    if beside:
        entry["beside"] = list(beside)
    if models is not None:
        entry["models"] = models
    mflib.queue.write(root, change, entry)


@pytest.mark.slow
def test_a_queued_cut_is_cut_then_built(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    calls = fake()
    root = _primary(tmp_path)
    (root / ".minions").mkdir(exist_ok=True)
    (root / ".minions" / "debt.md").write_text("# Debt\n\n- **0000·R1 — a**\n")
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)

    def status() -> list[str]:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.splitlines()

    assert status() == ["0001-a · cut"]
    assert _run_claude(conduct, root, monkeypatch) == 0
    made = [
        "cut-change 0001-a",
        "build 0001-a",
        "build 0001-a with phase=close",
        *_judged("0001-a"),
    ]
    assert _calls(calls) == ["probe", *made, "release 0001-a"]
    lines = _log(root)
    assert " · versions none · cuts 0001-a" in lines[0]
    assert any(" · run · cut — 0001-a: cut at " in line for line in lines)
    assert any(line.endswith(" · 0001-a · check — cut · pass") for line in lines)
    assert not layout.cut_reservation(root, "0001-a").exists()
    assert conduct["_cuts"](root) == {}
    record = layout.queue_dir(root) / "briefs" / "0001-a"
    assert record.read_text() == f"{brief}\n"
    assert lines[-1].endswith(" · run · done — released v0.1.0")
    # The upgrade step's commit copies the old file's card; converge has none to file.
    touched = _git(root, "log", "--all", "--format=%s", "--", layout.debt_rel())
    assert touched == commits.MOVE

    # A cut queued while a run builds a held version is taken at a poll.
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls.unlink()
    calls = fake("hold-0002-held")
    _version(root, "0002-held", "- [ ] 1 — Held\n")

    def queue() -> None:
        _queued(conduct, root, "0003-b", brief)

    join = _when_logged(root, (" · 0002-held · spawn — build",), queue, hold)
    assert _run_claude(conduct, root, monkeypatch) == 0
    join()
    lines = _log(root)
    assert any(line.endswith(" · run · cut — 0003-b: taken") for line in lines)
    assert {"cut-change 0003-b", "release 0003-b", "release 0002-held"} <= set(
        _calls(calls)
    )

    # A branch that already holds its committed change is checked, not cut again.
    tree = _version(root, "0004-c", "- [ ] 1 — C\n")
    message = "docs(0004-c): land the change directory"
    _git(tree, "commit", "-q", "--amend", "-m", message)
    models = layout.models_file(root, "0004-c")
    models.parent.mkdir(parents=True, exist_ok=True)
    models.write_text("[build]\n")
    _queued(conduct, root, "0004-c", brief)
    assert status() == ["0004-c · cut"]
    calls.unlink()
    fake()
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert "cut-change 0004-c" not in _calls(calls)
    assert "release 0004-c" in _calls(calls)

    # A cut whose `design.md` lists only the packages its entry approves passes.
    approved = (("left-pad", "1.3.0"), ("right-pad", "^2"))
    _queued(conduct, root, "0005-p", brief, dependencies=approved)
    calls.unlink()
    fake("cut-packages")
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert any(line.endswith(" · 0005-p · check — cut · pass") for line in _log(root))
    assert "release 0005-p" in _calls(calls)

    # A cut queued beside another carries it into its proposal.
    calls.unlink()
    fake()
    _queued(conduct, root, "0006-s", brief, beside=("0005-p",))
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert "release 0006-s" in _calls(calls)
    proposal = "main:openspec/changes/archive/0006-s/proposal.md"
    assert "beside: [0005-p]\n" in _git(root, "show", proposal)

    # An entry that holds `models`: the queue wrote the file and the cutter writes
    # none, so the cut passes on the file the entry carries.
    calls.unlink()
    fake("cut-bare")
    _queued(conduct, root, "0007-m", brief, models=_MODELS)
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert "release 0007-m" in _calls(calls)
    models = layout.models_file(root, "0007-m")
    assert models.read_text() == _MODELS


@pytest.mark.slow
def test_three_versions_cut_built_converged_and_closed_at_once(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
) -> None:
    # Why: 0112-uv-race design D5.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    changes = ("0001-a", "0002-b", "0003-c")
    for change in changes:
        _queued(conduct, root, change, brief)

    assert _run_claude(conduct, root, monkeypatch) == 0

    made = _calls(calls)
    for change in changes:
        for call in (
            f"cut-change {change}",
            f"build {change}",
            f"build {change} with phase=close",
            f"release {change}",
            *_judged(change),
        ):
            assert call in made, call
    lines = _log(root)
    assert not [line for line in lines if " · halt — " in line]
    assert lines[-1].endswith(" · run · done — released v0.1.0 v0.2.0 v0.3.0")


@pytest.mark.slow
def test_a_cut_brief_reaches_the_supervisor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0090-supervisor-merge design D1.
    conduct = _conduct()
    calls = fake("cut-decides", "halt-0001-a", "rescue-diagnose", "supervise-delta")
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)

    assert _run_claude(conduct, root, monkeypatch) == 0

    assert _calls(calls) == [
        "probe",
        "cut-change 0001-a",
        "build 0001-a",
        "rescue 0001-a with decide=recommended",
        "supervise 0001-a with decide=recommended and brief=brief.md",
        "build 0001-a",
        "build 0001-a with phase=close",
        *_judged("0001-a"),
        "release 0001-a",
    ]
    prompt = conduct["_supervise_prompt"]
    assert prompt(root, "0001-a").endswith(
        f" with decide=recommended and brief={brief}."
    )
    brief.unlink()
    assert prompt(root, "0001-a").endswith(" with decide=recommended.")
    assert prompt(root, "0002-none").endswith(" with decide=recommended.")


def test_a_cutter_is_handed_no_released_after(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _version(root, "0001-open", "- [ ] 1 — Open\n")
    _commit(root, {"openspec/changes/archive/0002-old/tasks.md": "x\n"}, "ship")
    _queued(conduct, root, "0003-c", brief, after=("0001-open", "0002-old"))
    prompts: list[str] = []

    def cutter(
        change: str, station: str, tree: Path, prompt: str, *rest: object, **kw: object
    ) -> None:
        prompts.append(prompt)
        conductor.halts.append((change, "a cutter spawned"))

    conductor = conduct["Run"](root, "claude")
    conductor.spawn = cutter
    assert conductor.cutting("0003-c") == ("a cutter spawned", True)
    assert " after=0001-open " in prompts[0]
    assert "0002-old" not in prompts[0]


_FAILING = "cut_check: halt — V7 — 1.2: `nosuchtool` names nothing"


def _checks(
    stub: Path, *codes: int, said: str = _FAILING, leaves: tuple[Path, ...] = ()
) -> Path:
    """Have the cut-check stub exit `codes` in turn, the last ever after; return a log.

    Each run logs its folder and arguments; a failing one prints `said` and writes
    each of `leaves`. Why: 0146-cut-catches design D1.
    """
    log = stub.with_suffix(".log")
    stub.write_text(
        "import os, pathlib, sys\n"
        f"log = pathlib.Path({str(log)!r})\n"
        "runs = log.read_text().splitlines() if log.exists() else []\n"
        "log.write_text(''.join(r + '\\n' for r in [*runs, ' '.join([os.getcwd(),"
        " *sys.argv[1:]])]))\n"
        f"codes = {list(codes)!r}\n"
        "code = codes[min(len(runs), len(codes) - 1)]\n"
        "if code:\n"
        f"    print({said!r})\n"
        f"    for leave in {[str(path) for path in leaves]!r}:\n"
        "        pathlib.Path(leave).write_text('x\\n')\n"
        "sys.exit(code)\n"
    )
    return log


def _landing(conduct: dict[str, Any], root: Path) -> tuple[Any, list[str], list[str]]:
    """Return a run whose cutter commits a change directory, its prompts and heads.

    The cutter records its prompt and the tree's `HEAD` at its start.
    """
    prompts: list[str] = []
    heads: list[str] = []
    conductor = conduct["Run"](root, "claude")

    def cutter(
        change: str, station: str, tree: Path, prompt: str, *rest: object, **kw: object
    ) -> list[str]:
        prompts.append(prompt)
        heads.append(_git(tree, "rev-parse", "HEAD").strip())
        spec = f"openspec/changes/{change}"
        files = {
            f"{spec}/proposal.md": "---\nbump: minor\n---\n",
            f"{spec}/design.md": "## Dependencies\n\nNone.\n",
            f"{spec}/tasks.md": "## Progress\n\n- [ ] 1 — One\n",
        }
        _commit(tree, files, f"docs({change}): land the change directory")
        folder = root / ".minions" / "changes" / change
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "models.toml").write_text("[build]\n")
        return []

    conductor.spawn = cutter
    return conductor, prompts, heads


def _cut_red(root: Path, change: str = "0001-a") -> Path:
    return root / ".minions" / "changes" / change / "cut.red"


@pytest.mark.slow
def test_cutcheck_passes(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D1.
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)
    runs = _checks(cut_check, 0)
    conductor, prompts, _ = _landing(conduct, root)

    assert conductor.cutting("0001-a") is None

    tree = (root.parent / "0001-a").resolve()
    assert runs.read_text() == f"{tree} 0001-a --bump minor\n"
    assert len(prompts) == 1
    assert "cut.red" not in prompts[0]
    assert not _cut_red(root).exists()
    lines = _log(root)
    assert any(line.endswith(" · 0001-a · check — cut-check · pass") for line in lines)


@pytest.mark.slow
def test_cutcheck_fails_once_then_passes(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D2.
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief, after=(), beside=("0009-z",))
    tree = root.parent / "0001-a"
    forged = root / ".minions" / "changes" / "0001-a" / "cut.halt"
    runs = _checks(cut_check, 1, 0, leaves=(tree / "left.txt", forged))
    conductor, prompts, heads = _landing(conduct, root)

    assert conductor.cutting("0001-a") is None

    assert len(runs.read_text().splitlines()) == 2
    assert len(prompts) == 2
    first, second = prompts
    assert "cut.red" not in first
    assert " beside=0009-z " in second
    assert second.startswith(first.removesuffix("."))
    assert ".minions/changes/0001-a/cut.red" in second.partition("unattended=yes`")[2]
    main = _git(root, "rev-parse", "main").strip()
    assert heads == [main, main]
    assert not (tree / "left.txt").exists()
    assert not forged.exists()
    assert _cut_red(root).read_text() == f"{_FAILING}\n"
    lines = _log(root)
    failed = f" · 0001-a · check — cut-check · fail — {_FAILING}"
    assert any(line.endswith(failed) for line in lines)
    assert any(line.endswith(" · 0001-a · check — cut-check · pass") for line in lines)


@pytest.mark.slow
def test_cutcheck_fails_twice_halts(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D2.
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)
    runs = _checks(cut_check, 1)
    conductor, prompts, _ = _landing(conduct, root)

    conductor.cut("0001-a", {})

    assert len(prompts) == 2
    assert len(runs.read_text().splitlines()) == 2
    why = f"the cut check failed twice — {_FAILING}"
    assert conduct["_cuts"](root)["0001-a"]["halt"] == why
    assert conductor.halts == [("0001-a", f"cut-halted — {why}")]
    assert _cut_red(root).read_text() == f"{_FAILING}\n"
    # The branch holds no change, so a rejoin cuts it fresh.
    assert (
        _git(root, "rev-parse", "0001-a").strip()
        == _git(root, "rev-parse", "main").strip()
    )
    assert not conduct["_holds"](root, "0001-a")

    # A git file changed by the first cut halts before the reset checks a tree out.
    _queued(conduct, root, "0002-b", brief)
    planted = root / ".git" / "info" / "attributes"
    planted.parent.mkdir(exist_ok=True)
    _checks(cut_check, 1, leaves=(planted,))
    conductor, prompts, _ = _landing(conduct, root)
    conductor.cut("0002-b", {})
    changed = (
        "the local git config changed during the run: .git/info/attributes differs"
    )
    assert conduct["_cuts"](root)["0002-b"]["halt"] == changed
    assert len(prompts) == 1

    # A second cutter that halts halts the cut on its own line.
    _queued(conduct, root, "0003-c", brief)
    _checks(cut_check, 1)
    conductor, prompts, _ = _landing(conduct, root)
    landing = conductor.spawn

    def dies(change: str, *args: object, **kwargs: object) -> list[str] | None:
        if prompts:
            conductor.halts.append((change, "the second cutter died"))
            return None
        return landing(change, *args, **kwargs)

    conductor.spawn = dies
    assert conductor.cutting("0003-c") == ("the second cutter died", True)


@pytest.mark.slow
def test_cutcheck_cannot_run_halts(
    tmp_path: Path, cut_check: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0146-cut-catches design D1.
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    said = "cut_check: cannot check — no openspec/changes/0001-a/"

    def halted(change: str) -> tuple[str, list[str]]:
        """Cut `change` once; return its queue entry's halt and the cutter's prompts."""
        _queued(conduct, root, change, brief)
        conductor, prompts, _ = _landing(conduct, root)
        conductor.cut(change, {})
        return conduct["_cuts"](root)[change]["halt"], prompts

    # Exit 2 halts at once, naming the first line, with no second cutter.
    runs = _checks(cut_check, 2, said=said)
    halt, prompts = halted("0001-a")
    assert halt == f"the cut check cannot run — {said}"
    assert len(prompts) == 1
    assert len(runs.read_text().splitlines()) == 1
    assert not _cut_red(root).exists()

    # A checker that is not there.
    cut_check.unlink()
    halt, prompts = halted("0002-b")
    assert halt.startswith("the cut check cannot run — ")
    assert len(prompts) == 1

    # A checker that crashes exits 1 with no halt line: no plan failed, no recut.
    _checks(cut_check, 1, said="ValueError: boom")
    halt, prompts = halted("0004-d")
    assert halt == "the cut check cannot run — ValueError: boom"
    assert len(prompts) == 1

    # A sandbox that cannot start.
    _checks(cut_check, 0)
    monkeypatch.setattr(platform, "has_sandbox", lambda: False)
    halt, prompts = halted("0003-c")
    assert halt.startswith("the cut check cannot run — conduct: cannot run — no OS")
    assert len(prompts) == 1


def test_a_crash_that_quotes_the_halt_marker_mid_line_is_no_failed_plan(
    tmp_path: Path, cut_check: Path
) -> None:
    # Why: 0150-debt-paydown-5 design D5.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-a", "- [ ] 1 — One\n")
    (root / ".minions").mkdir(exist_ok=True)
    quoted = f"ValueError: saw {conduct['CUT_HALT']}V7"
    _checks(cut_check, 1, said=quoted)

    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_cut_checked"](root, "0001-a", tree, "minor")

    assert str(stopped.value) == f"the cut check cannot run — {quoted}"

    _checks(cut_check, 1, said=f"{quoted}\n{_FAILING}")

    assert conduct["_cut_checked"](root, "0001-a", tree, "minor") == (
        f"{quoted}\n{_FAILING}\n"
    )


@pytest.mark.slow
def test_cutcheck_never_resets_a_rejoin(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D2.
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    tree = _version(root, "0001-a", "- [ ] 1 — One\n")
    files = {"openspec/changes/0001-a/design.md": "## Dependencies\n\nNone.\n"}
    _commit(tree, files, "docs(0001-a): land the change directory")
    amended = _git(tree, "rev-parse", "HEAD").strip()
    (root / ".minions" / "changes" / "0001-a").mkdir(parents=True)
    (root / ".minions" / "changes" / "0001-a" / "models.toml").write_text("[build]\n")
    _queued(conduct, root, "0001-a", brief)
    runs = _checks(cut_check, 1, 0, leaves=(tree / "left.txt",))
    conductor, prompts, _ = _landing(conduct, root)

    assert conductor.cutting("0001-a") == (f"the cut check failed — {_FAILING}", False)

    assert prompts == []
    assert len(runs.read_text().splitlines()) == 1
    assert _git(tree, "rev-parse", "HEAD").strip() == amended
    assert (tree / "left.txt").is_file()
    assert _cut_red(root).read_text() == f"{_FAILING}\n"


def _declared(command: str) -> str:
    """Return an `AGENTS.md` that declares `command` as a cut check."""
    return f"{_WORKTREES}- **Cut checks:** `{command}`\n"


def _boxes(conduct: dict[str, Any]) -> list[tuple[Path, list[str]]]:
    """Record each `(tree, argv)` the conductor boxes from now on; return the list."""
    names = conduct["main"].__globals__
    real = names["_boxed"]
    seen: list[tuple[Path, list[str]]] = []

    def boxed(
        primary: Path, tree: Path, argv_: list[str], **kwargs: bool
    ) -> tuple[int, str]:
        seen.append((tree, argv_))
        return real(primary, tree, argv_, **kwargs)

    names["_boxed"] = boxed
    return seen


def test_a_cut_run_is_boxed_to_the_cutters_reach_and_bounded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0146-cut-catches design D1, D6.
    conduct = _conduct()
    names = conduct["_boxed"].__globals__
    root = _primary(tmp_path)
    tree = root.parent / "0001-a"
    (root / ".minions").mkdir(exist_ok=True)
    seen: list[tuple[list[Path], float | None, Path | None]] = []

    def sandboxed(
        argv_: list[str],
        cwd: Path,
        trees: list[Path],
        out: TextIO,
        timeout: float | None = None,
        *,
        primary: Path | None = None,
    ) -> int:
        seen.append((trees, timeout, primary))
        for number in range(names["CUT_KEPT"] + 50):
            print(f"line {number}", file=out)
        return 0

    monkeypatch.setitem(names, "sandboxed", sandboxed)

    code, output = conduct["_boxed"](root, tree, ["x"], cut=True)

    assert code == 0
    assert seen == [([tree, root / ".minions"], names["CUT_TIMEOUT"], root)]
    kept = output.splitlines()
    assert len(kept) == names["CUT_KEPT"]
    assert kept[-1] == f"line {names['CUT_KEPT'] + 49}"


def test_a_kept_line_cut_at_4000_characters_keeps_its_newline() -> None:
    # Why: 0150-debt-paydown-5 design D5.
    tail = _conduct()["_Tail"]()

    tail.write("x" * 4100 + "\nnext\n")

    assert tail.getvalue() == "x" * 4000 + "\nnext\n"
    assert tail.getvalue().splitlines() == ["x" * 4000, "next"]


@pytest.mark.slow
def test_cutdeclared_command_passes(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D6.
    conduct = _conduct()
    command = f"{sys.executable} -c pass"
    root = _primary(tmp_path, _declared(command))
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)
    boxes = _boxes(conduct)
    conductor, prompts, _ = _landing(conduct, root)

    assert conductor.cutting("0001-a") is None

    tree = (root.parent / "0001-a").resolve()
    assert [t for t, _ in boxes] == [tree, tree]
    assert [argv_[1] for _, argv_ in boxes] == [str(cut_check), "-c"]
    assert boxes[1][1] == [sys.executable, "-c", "pass"]
    assert len(prompts) == 1
    assert not _cut_red(root).exists()
    lines = _log(root)
    assert any(line.endswith(" · 0001-a · check — cut-check · pass") for line in lines)


def test_cutdeclared_command_that_leaves_a_file_fails_the_cut_check(
    tmp_path: Path, cut_check: Path
) -> None:
    # Why: 0146-cut-catches design D6.
    conduct = _conduct()
    command = f"{sys.executable} -c \"open('junk.txt', 'w').write('x')\""
    root = _primary(tmp_path, _declared(command))
    tree = _version(root, "0001-a", "- [ ] 1 — One\n")
    (root / ".minions").mkdir(exist_ok=True)
    _checks(cut_check, 0)

    red = conduct["_cut_checked"](root, "0001-a", tree, "minor")

    assert red == "cut check: the checks left files in the tree — junk.txt\n"


@pytest.mark.slow
def test_cutdeclared_command_fails_the_cut_check(
    tmp_path: Path, cut_check: Path
) -> None:
    # Why: 0146-cut-catches design D6.
    conduct = _conduct()
    shown = "import sys; [print('line', i) for i in range(25)]; sys.exit(3)"
    command = f'{sys.executable} -c "{shown}"'
    root = _primary(tmp_path, _declared(command))
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)
    runs = _checks(cut_check, 0)
    conductor, prompts, _ = _landing(conduct, root)

    conductor.cut("0001-a", {})

    # The checker passes each time; the command fails the cut check on D2's route.
    assert len(runs.read_text().splitlines()) == 2
    assert len(prompts) == 2
    assert ".minions/changes/0001-a/cut.red" in prompts[1]
    first = f"cut check: {command} exited 3"
    tail = "".join(f"line {i}\n" for i in range(5, 25))
    assert _cut_red(root).read_text() == f"{first}\n{tail}"
    why = f"the cut check failed twice — {first}"
    assert conduct["_cuts"](root)["0001-a"]["halt"] == why

    # A command that cannot start fails the same check, never `cannot run`.
    for number, broken in enumerate(
        (f"{sys.executable} -c 'open", str(tmp_path / "no-such-program")), start=1
    ):
        folder = tmp_path / f"r{number}"
        folder.mkdir()
        other = _primary(folder, _declared(broken))
        _queued(conduct, other, "0001-a", brief)
        conductor, prompts, _ = _landing(conduct, other)
        conductor.cut("0001-a", {})
        halt = conduct["_cuts"](other)["0001-a"]["halt"]
        assert halt.startswith(f"the cut check failed twice — cut check: {broken} ")
        assert len(prompts) == 2


@pytest.mark.slow
def test_cutdeclared_none_runs_nothing(tmp_path: Path, cut_check: Path) -> None:
    # Why: 0146-cut-catches design D6.
    conduct = _conduct()
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    for number, agents in enumerate(
        (_WORKTREES, f"{_WORKTREES}- **Cut checks:** none\n"), start=1
    ):
        folder = tmp_path / f"r{number}"
        folder.mkdir()
        root = _primary(folder, agents)
        _queued(conduct, root, "0001-a", brief)
        boxes = _boxes(conduct)
        conductor, _, _ = _landing(conduct, root)

        assert conductor.cutting("0001-a") is None

        assert [argv_[1] for _, argv_ in boxes] == [str(cut_check)]


def test_a_rejoin_clears_a_chain_of_cut_halts(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    halts = {
        "0001-a": "x",
        "0002-b": "after 0001-a is cut-halted",
        "0003-c": "after 0002-b is cut-halted",
        "0004-d": "after 0001-a is cut-halted",
        "0005-e": "after 0009-z is cut-halted",
    }
    for change, halt in halts.items():
        _queued(conduct, root, change, brief, halt=halt)
    _claimed(conduct, root)

    said = conduct["rejoin"](root, "0001-a")

    assert said == "rejoin: requested 0001-a, 0002-b, 0003-c, 0004-d"
    asked = sorted(p.name for p in (layout.queue_dir(root) / "rejoin").iterdir())
    assert asked == ["0001-a", "0002-b", "0003-c", "0004-d"]
    cuts = conduct["_cuts"](root)
    assert [cuts[name]["halt"] for name in halts] == [None] * 4 + [halts["0005-e"]]


@pytest.mark.slow
def test_a_cut_halt_is_shown_and_rejoin_cuts_again(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    names["REJOIN_POLL"] = 0.1
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    calls = fake("cut-halts")
    _queued(conduct, root, "0001-a", brief)
    _queued(conduct, root, "0002-b", brief, after=("0001-a",))
    doubt = "0001-a waits on one doubt: two readings · tasks.md:3"

    def answer(change: str, named: Path) -> str:
        return (
            f" · needs {change} its brief answered (/mf-plan {change} depth=hard"
            f" brief={named} from={named}), then conduct.py rejoin {change}"
        )

    # The threads log their halts in either order.
    needs = [answer("0001-a", brief).removeprefix(" · needs "), "0002-b a fix"]
    closing = tuple(f" · needs {', '.join(order)}" for order in (needs, needs[::-1]))

    def said(*command: str) -> list[str]:
        capsys.readouterr()
        _main(conduct, root, *command, monkeypatch=monkeypatch)
        return capsys.readouterr().out.splitlines()

    # The cutter's halt is the plan's: no rescue, and its dependent halts with it.
    # The halt names its answer; the dependent's, answered by that id's, needs a fix.
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _calls(calls) == ["probe", "cut-change 0001-a"]
    lines = _log(root)
    halted = f" · 0001-a · halt — cut-halted — {doubt}{answer('0001-a', brief)}"
    halted += " · cause cut"
    after = " · 0002-b · halt — cut-halted — after 0001-a is cut-halted · cause cut"
    assert any(line.endswith(halted) for line in lines)
    assert any(line.endswith(after) for line in lines)
    assert lines[-1].endswith(closing)
    assert said("status") == [
        f"0001-a · cut-halted — {doubt}{answer('0001-a', brief)}",
        "0002-b · cut-halted — after 0001-a is cut-halted",
    ]
    assert any(line.endswith(halted) for line in said("report"))
    calls.unlink()
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _calls(calls) == []
    assert any(line.endswith(halted) for line in _log(root))

    # A rejoin with none live clears the halt and starts a run.
    start = names["_start_run"]
    names["_start_run"] = lambda primary, executor: 4242
    assert conduct["rejoin"](root, "0001-a") == (
        "rejoin: requested 0001-a, 0002-b · run started · pid 4242"
    )
    assert conduct["_cuts"](root)["0001-a"]["halt"] is None
    names["_start_run"] = start
    fake("liar-0001-a")
    assert _run_claude(conduct, root, monkeypatch) == 1
    nothing = (
        " · 0001-a · halt — cut-halted — 0001-a: no cut commit at the branch's tip"
        " · cause cut"
    )
    assert any(line.endswith(nothing) for line in _log(root))

    # The half-done branch is dropped, cut again, and built with its dependent.
    names["_start_run"] = lambda primary, executor: 4242
    conduct["rejoin"](root, "0001-a")
    names["_start_run"] = start
    calls.unlink()
    fake()
    assert _run_claude(conduct, root, monkeypatch) == 0
    made = _calls(calls)
    assert made.index("release 0001-a") < made.index("release 0002-b")
    lines = _log(root)
    cut = next(
        i for i, line in enumerate(lines) if "run · cut — 0001-a: cut at" in line
    )
    spawned = next(
        i for i, line in enumerate(lines) if " · 0002-b · spawn — cut · " in line
    )
    assert cut < spawned
    assert conduct["_cuts"](root) == {}

    # With a run live, a rejoin writes the home request.
    _queued(conduct, root, "0003-c", brief, halt="x")
    _claimed(conduct, root)
    assert conduct["rejoin"](root, "0003-c") == "rejoin: requested 0003-c"
    assert (layout.queue_dir(root) / "rejoin" / "0003-c").is_file()
    assert conduct["_cuts"](root)["0003-c"]["halt"] is None
    shutil.rmtree(layout.claim_file(root))
    conduct["_requests"](layout.queue_dir(root))
    folder = layout.queue_dir(root) / "cuts"
    (folder / "0003-c").write_text("{")
    (folder / ".partial").write_text("{}")
    assert said("status") == ["0003-c · cut-halted — the queue entry is unreadable"]
    # A rejoin refuses an unreadable entry and leaves it; one lacking a field is one.
    for text in ("{", '{"halt": null}'):
        (folder / "0003-c").write_text(text)
        with pytest.raises(conduct["Stop"]) as refused:
            conduct["rejoin"](root, "0003-c")
        assert refused.value.code == 2
        assert str(refused.value) == (
            f"rejoin: cannot run — the queue entry {folder / '0003-c'} is unreadable:"
            " remove it, then queue the cut again"
        )
        assert (folder / "0003-c").read_text() == text
    (folder / "0003-c").unlink()

    # Each check of the cut, and a failed exit, halts it with its line.
    for change, mode, line in (
        ("0004-e", "cut-empty", "0004-e: the branch holds no openspec/changes/0004-e/"),
        ("0005-d", "cut-dirty", "the tree is not clean"),
        ("0006-m", "cut-bare", "no .minions/changes/0006-m/models.toml"),
        ("0007-x", "dies-cut", "cut worker exit 1"),
        (
            "0021-q",
            "cut-prose",
            "design.md's ## Dependencies is neither None. nor a table of"
            " package · constraint · why",
        ),
        (
            "0022-t",
            "cut-twice",
            "design.md's ## Dependencies is neither None. nor a table of"
            " package · constraint · why",
        ),
    ):
        _queued(conduct, root, change, brief)
        fake(mode)
        assert _run_claude(conduct, root, monkeypatch) == 1
        assert conduct["_cuts"](root)[change]["halt"] == line
        logged = f" · {change} · halt — cut-halted — {line} · cause cut"
        assert any(entry.endswith(logged) for entry in _log(root)) != (
            mode == "dies-cut"
        )
    # A heading in another form, or a fence left open or closed by another mark,
    # fails closed rather than reading as no section; a table as CommonMark and GFM
    # render it is read, CRLF and lone CR line ends and a backtick info string included.
    neither = conduct["_cuts"](root)["0022-t"]["halt"]
    table = "## Dependencies\n| package | constraint | why |\n|---|---|---|\n"
    table += "| evil | 1 | x |\n"
    evil = f"{conduct['UNAPPROVED']}: evil 1"
    show = names["_show"]
    for text, line in (
        (table.replace("s\n", "s \n", 1), neither),
        (table.replace("s\n", "s:\n", 1), neither),
        (f" {table}", neither),
        (table.replace("## Dependencies", "Dependencies\n---"), neither),
        (table.replace("\n", "\r\n"), evil),
        (table.replace("\n", "\r"), evil),
        (f"```\n{table}", neither),
        (f"```\n~~~\n```\n{table}", evil),
        (f"```x`\n{table}", evil),
        ("## Dependencies\n- left-pad\n", neither),
        # A tag that only starts like a heading's ends no section: `<h12>` above or
        # below the table, `<h2-widget>` after `None.`. A real `<h2>` ends it.
        (table.replace("\n|", "\n<h12>\n\n|", 1), neither),
        (f"{table}\n<h12>x</h12>\n", neither),
        ("## Dependencies\nNone.\n\n<h2-widget>\n", neither),
        ('## Dependencies\nNone.\n\n<h2 id="x">Next</h2>\n', None),
    ):
        names["_show"] = lambda cwd, rev, path, text=text: text
        assert conduct["_unapproved"](root, "0022-t", []) == line
    # A line a GFM table takes for a row, though it opens like a heading, is a row.
    names["_show"] = lambda cwd, rev, path: table.replace("| evil", "#- note\n| evil")
    noted = conduct["_unapproved"](root, "0022-t", [])
    assert noted is not None
    assert noted.startswith(f"{conduct['UNAPPROVED']}: ")
    assert noted.endswith("evil 1")
    names["_show"] = show

    # A package the entry does not approve halts the cut, naming it.
    packages = tmp_path / "packages.md"
    packages.write_text("# brief\n")
    left = (("left-pad", "1.3.0"),)
    _queued(conduct, root, "0020-p", packages, dependencies=left)
    fake("cut-packages")
    assert _run_claude(conduct, root, monkeypatch) == 1
    unapproved = "design.md adds what the brief did not approve: right-pad ^2"
    unapproved += answer("0020-p", packages)
    assert conduct["_cuts"](root)["0020-p"]["halt"] == unapproved
    logged = f" · 0020-p · halt — cut-halted — {unapproved} · cause cut"
    assert any(entry.endswith(logged) for entry in _log(root))
    # A tag of the branch's name at the default branch's tip is not the branch.
    rows = conduct["_unapproved"](root, "0020-p", [])
    assert rows is not None
    assert rows.endswith("right-pad ^2")
    _git(root, "tag", "0020-p", conduct["default_branch"](root))
    assert conduct["_unapproved"](root, "0020-p", []) == rows
    _git(root, "tag", "-d", "0020-p")
    # A rejoin reads the brief's rows; one it cannot read keeps the halt.
    names["_start_run"] = lambda primary, executor: 4242
    packages.unlink()
    for text, refusal in (
        (None, f"the brief {packages} cannot be read"),
        (
            "# brief\n\n## Dependencies\n\nleft-pad, any version\n",
            "the brief's ## Dependencies is neither None. nor a table of"
            " item · package · constraint · why",
        ),
    ):
        if text is not None:
            packages.write_text(text)
        with pytest.raises(conduct["Stop"]) as refused:
            conduct["rejoin"](root, "0020-p")
        assert (refused.value.code, str(refused.value)) == (
            2,
            f"rejoin: cannot run — {refusal}",
        )
        assert conduct["_cuts"](root)["0020-p"]["halt"] == unapproved
    # A new row with a control character stops the rejoin before it prints the row.
    packages.write_text(
        "# brief\n\n## Dependencies\n| item | package | constraint | why |\n"
        "|---|---|---|---|\n| p | left-pad | 1.3.0 | a pad |\n"
        "| p | right-pad\x1b[2K | ^2 | a pad |\n"
    )
    with pytest.raises(conduct["Stop"]) as hidden:
        conduct["rejoin"](root, "0020-p")
    assert hidden.value.code == 2
    assert str(hidden.value) == (
        "rejoin: cannot run — the brief's row ['right-pad\\x1b[2K', '^2']"
        " holds a character a terminal may act on"
    )
    assert conduct["_cuts"](root)["0020-p"]["halt"] == unapproved
    packages.write_text(
        "# brief\n\n## Dependencies\n| item | package | constraint | why |\n"
        "|---|---|---|---|\n| p | left-pad | 1.3.0 | a pad |\n"
        "| p | right-pad | ^2 | a pad |\n"
    )
    # It keeps the queued rows, and takes the one the brief adds on its hash alone.
    hashed = hashlib.sha256(json.dumps([["right-pad", "^2"]]).encode()).hexdigest()
    adds = (
        "rejoin: halted — the brief adds rows the queue does not hold: right-pad ^2;"
        f" the person's yes: conduct.py rejoin 0020-p --yes {hashed}"
    )
    for yes in ((), ("--yes", "0" * 64)):
        capsys.readouterr()
        assert (
            _main(conduct, root, "rejoin", "0020-p", *yes, monkeypatch=monkeypatch) == 1
        )
        assert capsys.readouterr().out.splitlines() == [adds]
        entry = conduct["_cuts"](root)["0020-p"]
        assert (entry["dependencies"], entry["halt"]) == (
            [["left-pad", "1.3.0"]],
            unapproved,
        )
    yes = ("--yes", hashed)
    assert _main(conduct, root, "rejoin", "0020-p", *yes, monkeypatch=monkeypatch) == 0
    entry = conduct["_cuts"](root)["0020-p"]
    assert (entry["dependencies"], entry["halt"]) == (
        [["left-pad", "1.3.0"], ["right-pad", "^2"]],
        None,
    )
    capsys.readouterr()
    assert _main(conduct, root, "rejoin", *yes, monkeypatch=monkeypatch) == 2
    assert capsys.readouterr().out.splitlines() == [
        "rejoin: cannot run — --yes answers a queued cut's packages"
    ]
    names["_start_run"] = start
    calls.unlink()
    fake()
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert "cut-change 0020-p" not in _calls(calls)
    assert any(line.endswith(" · 0020-p · check — cut · pass") for line in _log(root))
    assert "release 0020-p" in _calls(calls)

    # A cutter that writes other text than the queue's halts the cut; a rejoin
    # restores the file from the entry, and the committed branch is checked, not cut.
    changed = "changes/0030-h/models.toml changed since the cut was queued"
    models = layout.models_file(root, "0030-h")
    _queued(conduct, root, "0030-h", brief, models=_MODELS)
    calls.unlink()
    fake()
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert models.read_text() != _MODELS
    assert conduct["_cuts"](root)["0030-h"]["halt"] == changed
    assert any(
        entry.endswith(f" · 0030-h · halt — cut-halted — {changed} · cause cut")
        for entry in _log(root)
    )
    names["_start_run"] = lambda primary, executor: 4242
    conduct["rejoin"](root, "0030-h")
    names["_start_run"] = start
    # A models file hard-linked to another file is replaced, not written through.
    precious = tmp_path / "precious.md"
    precious.write_text("keep me\n")
    models.unlink()
    os.link(precious, models)
    calls.unlink()
    fake()
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert precious.read_text() == "keep me\n"
    assert models.read_text() == _MODELS
    assert "cut-change 0030-h" not in _calls(calls)
    assert "release 0030-h" in _calls(calls)

    # A crash in the station sets its halt, a stop's line or `conduct.py failed`.
    def broken(primary: Path, change: str, tree: Path) -> str | None:
        if change == "0008-s":
            raise conduct["Stop"](1, "conduct: halt — stopped")
        raise ValueError("broken")

    names["_check_cut"] = broken
    fake()
    _queued(conduct, root, "0008-s", brief)
    _queued(conduct, root, "0009-f", brief)
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert conduct["_cuts"](root)["0008-s"]["halt"] == "conduct: halt — stopped"
    assert conduct["_cuts"](root)["0009-f"]["halt"] == "conduct.py failed: broken"
    names["_check_cut"] = conduct["_check_cut"]

    # A poll's codex cut is probed first; codex off PATH halts it alone. The halted
    # cuts are logged once the held version's thread has started, and it releases.
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    calls.unlink()
    calls = fake("hold-0010-held")
    names["_executor_missing"] = lambda executor: executor == "codex"
    _version(root, "0010-held", "- [ ] 1 — Held\n")

    def queue() -> None:
        _queued(conduct, root, "0011-x", brief, executor="codex")

    join = _when_logged(root, (" · 0010-held · spawn — build",), queue, hold)
    assert _run_claude(conduct, root, monkeypatch) == 1
    join()
    lines = _log(root)
    assert any(
        line.endswith(
            " · 0011-x · halt — probe-codex — codex is not on PATH · cause probe"
        )
        for line in lines
    )
    assert "cut-change 0011-x" not in _calls(calls)
    assert "release 0010-held" in _calls(calls)
    probed = next(i for i, line in enumerate(lines) if " · check — probe · " in line)
    halt = next(i for i, line in enumerate(lines) if " · 0004-e · halt — " in line)
    assert probed < halt
    assert conduct["_cuts"](root)["0011-x"]["halt"] is None

    # A take that fails halts the cut and raises nothing.
    conductor = conduct["Run"](root, "claude")
    conductor.seen = set()
    # A halt for a cut whose entry is gone writes none back.
    conductor.cut_halted("0015-g", "gone", True)
    assert "0015-g" not in conduct["_cuts"](root)

    def refused(*args: object) -> bool:
        raise ValueError("refused")

    conductor.take_cut = refused
    assert not conductor.take_requests({})
    assert ("0011-x", "conduct.py failed: refused") in conductor.halts
    # A request skips each version the queue holds, and a listing that fails.
    conductor.take_back_safely = refused
    conduct["_request"](root, "all")
    assert not conductor.take_requests({})
    listing = names["open_versions"]

    def unlisted(primary: Path) -> list[object]:
        raise conduct["Stop"](2, "conduct: cannot run — git failed")

    names["open_versions"] = unlisted
    conduct["_request"](root, "all")
    assert not conductor.take_requests({})
    names["open_versions"] = listing
    assert (
        conductor.log.path.read_text()
        .splitlines()[-1]
        .endswith(" · run · rejoin — skipped — conduct: cannot run — git failed")
    )
    # A rejoin between the poll's queue read and its request read is taken.
    _queued(conduct, root, "0014-r", brief, halt="x")
    conductor.seen = {"0014-r"}
    taken: list[str] = []
    conductor.take_cut = lambda change, entry, threads: taken.append(change) or True
    requests = names["_requests"]

    def raced(queue: Path) -> set[str]:
        _claimed(conduct, root)
        conduct["rejoin"](root, "0014-r")
        shutil.rmtree(layout.claim_file(root))
        return requests(queue)

    names["_requests"] = raced
    assert conductor.take_requests({})
    names["_requests"] = requests
    assert "0014-r" in taken

    # A filter a worker planted halts the cut before git checks a worktree out.
    def cutter(change: str, *args: object, **kwargs: object) -> None:
        conductor.halts.append((change, "a cutter spawned"))

    conductor.spawn = cutter
    config, attributes = root / ".git" / "config", root / ".git" / "info" / "attributes"
    held = config.read_text()
    mark = tmp_path / "smudged"
    _queued(conduct, root, "0016-p", brief)
    _git(root, "config", "filter.planted.smudge", f"touch {mark}; cat")
    attributes.parent.mkdir(exist_ok=True)
    attributes.write_text("* filter=planted\n")
    fresh = conduct["Run"](root, "claude")
    fresh.spawn = cutter
    changed = "the local git config changed during the run: .git/config differs"
    for station, line in (
        (conductor, changed),
        (
            fresh,
            "conduct: halt — the repo's git config holds a key that could name a"
            " program: filter.planted.smudge; move it to the global config or remove"
            " it",
        ),
    ):
        with pytest.raises(conduct["Stop"]) as stopped:
            station.cutting("0016-p")
        assert str(stopped.value) == line
    assert not mark.exists()
    assert not (root.parent / "0016-p").exists()
    config.write_text(held)
    attributes.unlink()

    # A re-cut removes no worktree a worker repointed at its branch, only its own.
    other = _version(root, "0017-o", "- [ ] 1 — Other\n")
    (other / "notes.txt").write_text("x\n")
    _git(root, "branch", "0018-v")
    _queued(conduct, root, "0018-v", brief)
    (root / ".git" / "worktrees" / "0017-o" / "HEAD").write_text(
        "ref: refs/heads/0018-v\n"
    )
    assert conductor.cutting("0018-v") == (
        f"the branch's worktree {other} is kept: not at the cut's path; a person"
        " reads it, then removes it with git worktree remove or moves it back to"
        " the cut's path, before conduct.py rejoin 0018-v",
        False,
    )
    assert (other / "notes.txt").is_file()

    # A passed cut whose admission fails halts its version alone.
    def admitted(version: object) -> bool:
        if "'0012-t'" in repr(version):
            raise conduct["Stop"](1, "conduct: halt — x")
        raise ValueError("y")

    conductor.cutting = lambda change: None
    conductor.admit = admitted
    for change in ("0012-t", "0013-u"):
        conductor.cut(change, {})
    assert conductor.halts[-2:] == [
        ("0012-t", "conduct: halt — x"),
        ("0013-u", "conduct.py failed: y"),
    ]


@pytest.mark.usefixtures("fake_codex")
def test_a_checker_on_another_host_is_planned_and_probed(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    minions = root / ".minions"
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text(
        '[converge]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\nshadow = true\n'
        '[converge.conformance]\nexecutor = "codex"\nmodel = "gpt-6.1-sol"\n'
        'effort = "high"\n'
    )
    models = conduct["_models"]
    assert models(minions, "0001-todo", "converge.conformance", "claude") == (
        "codex",
        "gpt-6.1-sol",
        "high",
    )
    # A checker naming no executor runs on converge's.
    assert models(minions, "0001-todo", "converge.adversarial", "claude") == (
        "claude",
        None,
        None,
    )
    # A shadow runs on the other host: on converge's model where converge runs.
    shadow = conduct["_shadow"]
    converge = ("claude", "claude-sonnet-5-5", "medium")
    assert shadow(converge, ("codex", "gpt-6.1-sol", "high")) == converge
    assert shadow(converge, ("claude", None, None)) == ("codex", None, None)
    assert conduct["_shadows"](minions, "0001-todo")

    run = conduct["Run"](root, "claude")
    version = conduct["Version"]("0001-todo", tree)
    run.read_plan([version])
    assert run.shadowed == {"0001-todo"}
    assert run.named("0001-todo") == ["claude", "codex"]
    assert run.executors() == ["claude", "codex"]
    # A Claude-only plan's shadow alone names Codex, and each named host is probed.
    table.write_text("[converge]\nshadow = true\n")
    probed: list[tuple[list[str], list[str]]] = []
    run = conduct["Run"](root, "claude")
    run.probe_for = lambda change, executors, stations: probed.append(
        (executors, stations)
    )
    assert run.admit(version)
    assert probed == [(["claude", "codex"], ["claude"])]
    table.write_text("[converge]\nshadow = false\n")
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    assert not conduct["_shadows"](minions, "0001-todo")
    assert (run.shadowed, run.executors()) == (set(), ["claude"])

    # A skipped checker's table stays in the plan, but its host is not probed.
    names = conduct["WORKERS"]
    table.write_text(
        '[converge.conformance]\nexecutor = "codex"\nmodel = "gpt-6.1-sol"\n'
        "skip = true\n"
    )
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    assert run.skipped == {"0001-todo": frozenset({"converge.conformance"})}
    assert ("0001-todo", "converge.conformance") in run.plan
    assert (run.named("0001-todo"), run.executors()) == (["claude"], ["claude"])
    # Converge skipped skips every worker, and a shadow of a skipped checker is none.
    table.write_text(
        "[converge]\nskip = true\nshadow = true\n"
        '[converge.conformance]\nexecutor = "codex"\n'
    )
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    assert run.skipped == {"0001-todo": frozenset(("converge", *names))}
    assert (run.named("0001-todo"), run.executors()) == (["claude"], ["claude"])
    skips = conduct["_skips"]
    for text, held in (
        ("[converge]\nskip = false\n", frozenset()),
        ('[converge]\nskip = "true"\n', frozenset()),
        ("[converge.adversarial]\nskip = 1\n", frozenset()),
        ("[rescue]\nskip = true\n", frozenset()),
        ("[converge.adversarial]\nskip = true\n", {"converge.adversarial"}),
    ):
        table.write_text(text)
        assert skips(minions, "0001-todo") == held, text
    table.write_text("[converge\n")
    with pytest.raises(conduct["Stop"]):
        skips(minions, "0001-todo")

    # Each worker table is read as its station; an old table is read no more.
    minions = tmp_path / "tables" / ".minions"
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text(
        '[converge]\nexecutor = "claude"\n'
        '[converge.conformance]\nmodel = "claude-opus-5-5"\neffort = "high"\n'
    )
    models = conduct["_models"]
    assert models(minions, "0001-todo", "converge.conformance", "codex") == (
        "claude",
        "claude-opus-5-5",
        "high",
    )
    # A cut's old table stands for no worker: both read their defaults.
    table.write_text(
        '[converge.review]\nmodel = "claude-sonnet-5-5"\n'
        '[converge.security]\neffort = "max"\n'
    )
    assert models(minions, "0001-todo", "converge.conformance", "claude") == (
        "claude",
        None,
        None,
    )
    assert models(minions, "0001-todo", "converge.adversarial", "claude") == (
        "claude",
        None,
        None,
    )
    file = "conduct: halt — changes/0001-todo/models.toml"
    for station, text, said in (
        (
            "converge.fix",
            '[converge.fix]\nexecutor = "codex"\nmodel = "claude-sonnet-5-5"\n',
            f"{file}: converge.fix on codex, model claude-sonnet-5-5",
        ),
        (
            "converge.adversarial",
            '[converge.adversarial]\nexecutor = "codex"\nmodel = "claude-opus-5-5"\n',
            f"{file}: converge.adversarial on codex, model claude-opus-5-5",
        ),
        (
            "converge.conformance",
            '[converge.conformance]\nexecutor = "gemini"\n',
            f"{file}: executor 'gemini' unknown",
        ),
        (
            "converge.fix",
            '[converge.fix]\nmodel = "x y"\n',
            f"{file}: converge.fix 'x y' is not a model or effort",
        ),
    ):
        table.write_text(text)
        with pytest.raises(conduct["Stop"]) as stop:
            models(minions, "0001-todo", station, "claude")
        assert str(stop.value) == said


def _ask(root: Path, table: str, change: str = "0001-todo") -> str:
    """Return a checker's prompt as `converge.py` fills it, for `table`'s findings file.

    Why: 0108-converge-script design D2.
    """
    role = table.removeprefix("shadow-")
    findings = root / ".minions" / "changes" / change / f"{table}.md"
    return (
        f"role: {role}\nchange: {change}\nround: 1\n\n"
        f"You are the {role} checker of change {change}, round 1.\n"
        f"- Your findings file, the one file you write: {findings}\n"
    )


class _Checked(Protocol):
    """The fields of `conduct.py`'s `Checked` a test reads."""

    code: int
    models: tuple[str, str | None, str | None]
    limit: str
    fallback: bool | str


@pytest.mark.slow
def test_a_limited_checker_falls_back_to_claude(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    sessions = tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    claude_argvs = tmp_path / "claude-argv.jsonl"
    checked = conduct["Checked"]
    on_codex_models = ("codex", "gpt-6.1-sol", "high")
    coded = checked(0, False, on_codex_models, "", False, 2200)
    sonnet = ("claude", "claude-sonnet-5-5", "medium")
    fell = checked(0, False, sonnet, "", True, 1100)
    limit = " · stopped by a usage limit"
    stopped = checked(1, False, ("codex", None, None), limit, False, None)
    # A patched clock: a sleep moves it past what it waits for, and Codex then answers.
    now = [time.time()]
    sleeps: list[float] = []
    after = [""]

    real_sleep = time.sleep

    def sleep(seconds: float) -> None:
        if seconds < 1:
            real_sleep(seconds)
            return
        sleeps.append(seconds)
        now[0] += seconds + 1
        monkeypatch.setenv("FAKE_CODEX_MODE", after[0])

    monkeypatch.setattr(time, "time", lambda: now[0])
    monkeypatch.setattr(time, "sleep", sleep)

    def written(path: Path, *shares: tuple[float, int]) -> None:
        rates = {
            name: {
                "used_percent": used,
                "window_minutes": 300,
                "resets_at": now[0] + wait,
            }
            for name, (used, wait) in zip(("primary", "secondary"), shares, strict=True)
        }
        payload = {"type": "token_count", "rate_limits": rates}
        event = {"type": "event_msg", "payload": payload}
        path.write_text(json.dumps(event) + "\n")

    def windows(
        primary: float,
        secondary: float,
        primary_in: int,
        second_in: int,
        at_exit: bool = False,
    ) -> None:
        # The rollout the fake's thread names is what a limited exit's reset reads. At
        # `at_exit`, a newer rollout of another thread holds the headroom's read quiet.
        thread = sessions / "rollout-2026-11-08T10-00-00-fake.jsonl"
        quiet = sessions / "rollout-2026-11-08T10-00-00-quiet.jsonl"
        quiet.unlink(missing_ok=True)
        written(thread, (primary, primary_in), (secondary, second_in))
        if at_exit:
            written(quiet, (0, primary_in), (0, second_in))
            newer = thread.stat().st_mtime + 10
            os.utime(quiet, (newer, newer))

    def spawned() -> tuple[int, int]:
        claudes = (
            len(claude_argvs.read_text().splitlines()) if claude_argvs.is_file() else 0
        )
        return len(_codex_argvs(tmp_path)), claudes

    def models(text: str) -> None:
        (folder / "models.toml").write_text(
            '[converge]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\n' + text
        )
        run.read_plan([conduct["Version"]("0001-todo", tree)])

    def check(role: str = "conformance", ahead: float = 3000) -> object:
        station, deadline = f"converge-{role}-r1", time.monotonic() + ahead
        return run.checker("0001-todo", station, role, tree, _ask(root, role), deadline)

    fake_codex("", "limit")
    run = conduct["Run"](root, "claude")
    run.probed.update({"claude", "codex"})
    on_codex = (
        '[converge.conformance]\nexecutor = "codex"\n'
        'model = "gpt-6.1-sol"\neffort = "high"\n'
    )
    models(on_codex)

    # A Codex exit on a limit two hours off: the checker runs on Claude, once.
    windows(50, 100, 3600, 7200, at_exit=True)
    assert check() == fell
    assert spawned() == (1, 1) and sleeps == []
    assert run.limited_until("codex") is not None
    # Twin: a limit a quarter hour off is waited for, then Codex runs again.
    run.limited.clear()
    windows(50, 100, 3600, 600, at_exit=True)
    after[0] = ""
    assert check() == coded
    assert spawned() == (3, 1) and len(sleeps) == 1 and 599 <= sleeps[0] <= 601
    # A second limited exit, on Claude: Codex never runs a third time.
    run.limited.clear()
    windows(50, 100, 3600, 600, at_exit=True)
    fake_codex("", "limit")
    after[0] = "limit"
    assert check() == fell
    assert spawned() == (5, 2) and len(sleeps) == 2

    # A primary window at 92% sends the checker to Claude with no Codex spawn.
    run.limited.clear()
    windows(92, 10, 7200, 7200)
    assert check() == fell
    assert spawned() == (5, 3) and len(sleeps) == 2
    # Twin: the same window ten minutes from its reset is waited for.
    windows(92, 10, 600, 7200)
    after[0] = ""
    assert check() == coded
    assert spawned() == (6, 3) and len(sleeps) == 3
    # A wait that runs past converge's time is no wait.
    windows(92, 10, 600, 7200)
    assert check(ahead=60) == fell
    assert spawned() == (6, 4) and len(sleeps) == 3

    # A spent deadline starts nothing.
    spent = checked(1, False, on_codex_models, "converge's time is spent", False, None)
    assert check(ahead=-1) == spent
    assert spawned() == (6, 4)

    # A shadow on Codex, limited, answers exit 1 and starts no worker; so does one
    # whose own run meets the limit, and neither starts a Claude run.
    models('shadow = true\n[converge.conformance]\nexecutor = "claude"\n')
    run.limited["codex"] = now[0] + 7200
    assert check("shadow-conformance") == stopped
    assert spawned() == (6, 4)
    run.limited.clear()
    windows(50, 100, 3600, 7200, at_exit=True)
    fake_codex("", "limit")
    assert check("shadow-conformance") == stopped
    assert spawned() == (7, 4)

    # Codex limited at the probe and unprobed: waited for, probed, then run on Codex,
    # the probe's workers too ending by converge's time.
    models(on_codex)
    run.limited.clear()
    run.probed.discard("codex")
    run.limited["codex"] = now[0] + 600
    fake_codex("", "")
    after[0] = ""
    timeouts: list[object] = []
    work = run.worker

    def timed(*args: object, **kwargs: object) -> tuple[int, bool, Path, list[str]]:
        timeouts.append(args[7] if len(args) > 7 else kwargs.get("timeout"))
        return work(*args, **kwargs)

    run.worker = timed
    assert check() == coded
    assert "codex" in run.probed and run.halts == []
    assert len(timeouts) == 3
    assert all(isinstance(t, float) and 0 < t <= 3000 for t in timeouts)
    run.worker = work
    # A probe failing on anything but a limit halts the version; Claude checks.
    run.probed.discard("codex")
    run.limited["codex"] = now[0] + 600
    fake_codex("unsandboxed", "")
    assert check() == fell
    assert [who for who, _ in run.halts] == ["0001-todo"]


def test_a_codex_checker_that_fails_twice_runs_on_claude(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.setitem(
        conduct["main"].__globals__, "_executor_missing", lambda _: False
    )
    root = _primary(tmp_path)
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    run = conduct["Run"](root, "claude")
    run.claim = None
    monkeypatch.setattr(run, "codex_ready", lambda change, deadline: True)
    failed = {"type": "turn.failed", "error": {"message": "model_not_found"}}
    limit = {
        "type": "turn.failed",
        "error": {"message": "You've hit your usage limit."},
    }
    turn = {"type": "turn.completed", "usage": {"input_tokens": 9, "output_tokens": 1}}
    # Each Codex run's end: its exit, whether its deadline killed it, its event.
    kinds = {
        "fail": (1, False, failed),
        "limit": (1, False, limit),
        "done": (0, False, turn),
        "spent": (1, False, turn),
        "killed": (1, True, failed),
        "quiet": (0, False, failed),
    }
    ends: list[str] = []
    ran: list[str] = []

    def worker(
        who: str,
        station: str,
        cwd: Path,
        prompt: str,
        models: tuple[str, str | None, str | None],
        **_: object,
    ) -> tuple[int, bool, Path, list[str]]:
        code, killed, event = kinds[ends.pop(0) if models[0] == "codex" else "done"]
        ran.append(models[0])
        out = tmp_path / f"{len(ran)}.log"
        out.write_text(json.dumps(event) + "\n")
        return code, killed, out, []

    monkeypatch.setattr(run, "worker", worker)

    def check(table: str, *runs: str) -> _Checked:
        (folder / "models.toml").write_text(
            '[converge]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\n'
            + (
                'shadow = true\n[converge.conformance]\nexecutor = "claude"\n'
                if table.startswith("shadow-")
                else '[converge.conformance]\nexecutor = "codex"\n'
            )
        )
        run.read_plan([conduct["Version"]("0001-todo", root)])
        ends[:], ran[:] = runs, []
        deadline = time.monotonic() + 600
        return run.checker("0001-todo", f"c-{table}", table, root, "p", deadline)

    # One failure stays on Codex: the second run's result names no fallback.
    once = check("conformance", "fail", "done")
    assert (once.code, once.models[0], once.fallback) == (0, "codex", False)
    assert ran == ["codex", "codex"]
    # Two failures before a completed turn run the checker on Claude, named failed.
    twice = check("conformance", "fail", "fail")
    assert twice.models == ("claude", "claude-sonnet-5-5", "medium")
    assert (twice.code, twice.fallback) == (0, "codex failed")
    assert ran == ["codex", "codex", "claude"]
    # A run that ended on a limit keeps the limit's fallback.
    assert check("conformance", "fail", "limit").fallback is True
    assert ran == ["codex", "codex", "claude"]
    # Twins, one per conjunct: an exit 0, a killed run and a completed turn are no
    # failure, and the result is that run's, on Codex.
    for end, code in (("quiet", 0), ("killed", 1), ("spent", 1)):
        result = check("conformance", end)
        assert (result.code, result.models[0], result.fallback) == (
            code,
            "codex",
            False,
        )
        assert ran == ["codex"]
    # A shadow on Codex falls back nowhere: two failures stop it, named failed.
    codex = ("codex", None, None)
    stopped = check("shadow-conformance", "fail", "fail")
    assert stopped == conduct["Checked"](
        1, False, codex, " · stopped by a codex failure", False, None
    )
    assert ran == ["codex", "codex"]
    limited = check("shadow-conformance", "fail", "limit")
    assert limited.limit == " · stopped by a usage limit"


@pytest.mark.slow
def test_a_codex_checker_is_stamped_and_counted(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    sessions = tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    rollout = sessions / "rollout-2026-11-08T10-00-00-fake.jsonl"
    monkeypatch.setenv("FAKE_CODEX_ROLLOUT", str(rollout))
    monkeypatch.setenv("FAKE_CODEX_USED", "25")
    fake_codex("", "")
    findings = folder / "conformance.md"
    checked = conduct["Checked"]

    def models(executor: str) -> None:
        extra = (
            'model = "gpt-6.1-sol"\neffort = "high"\n' if executor == "codex" else ""
        )
        (folder / "models.toml").write_text(
            '[converge]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\n'
            f'[converge.conformance]\nexecutor = "{executor}"\n{extra}'
        )
        run.read_plan([conduct["Version"]("0001-todo", tree)])

    def opened(used: float, resets: float, weekly: bool = True) -> None:
        rates = {
            name: {"used_percent": share, "window_minutes": 300, "resets_at": resets}
            for name, share in (("primary", used), ("secondary", used / 10))
            if weekly or name == "primary"
        }
        payload = {"type": "token_count", "rate_limits": rates}
        rollout.write_text(json.dumps({"type": "event_msg", "payload": payload}) + "\n")

    def check(ahead: float = 600) -> object:
        ask, deadline = _ask(root, "conformance"), time.monotonic() + ahead
        station = "converge-conformance-r1"
        return run.checker("0001-todo", station, "conformance", tree, ask, deadline)

    def quota() -> list[dict[str, object]]:
        logs = (folder / "logs").glob("*-converge-conformance*.log")
        log = max(logs, key=lambda path: path.stat().st_mtime)
        events = [json.loads(line) for line in log.read_text().splitlines()]
        return [event for event in events if event["type"] == "mf.quota"]

    run = conduct["Run"](root, "claude")
    run.probed.update({"claude", "codex"})
    models("codex")

    # The result names the log's tokens, the findings the plan's model and those
    # tokens, and the log ends with the shares the windows moved, one reset or two.
    opened(10, 4_000_000_000)
    on_codex = ("codex", "gpt-6.1-sol", "high")
    assert check() == checked(0, False, on_codex, "", False, 2200)
    assert "\nmodel: gpt-6.1-sol\ntokens: 2200\n" in findings.read_text()
    assert quota() == [{"type": "mf.quota", "five_hour": 15.0, "weekly": 4.0}]
    opened(10, 1)
    check()
    assert quota() == [{"type": "mf.quota", "five_hour": 25.0, "weekly": 5.0}]
    # No rollout for its thread, no quota line.
    rollout.unlink()
    monkeypatch.delenv("FAKE_CODEX_ROLLOUT")
    check()
    assert quota() == []
    # A window the rollout lacks is left out of the line.
    opened(10, 4_000_000_000, weekly=False)
    check()
    assert quota() == [{"type": "mf.quota", "five_hour": 0.0}]
    # A Claude checker whose table names no model runs on converge's model and
    # effort, the checkers' default, and is stamped with it.
    models("claude")
    sonnet = ("claude", "claude-sonnet-5-5", "medium")
    assert check() == checked(0, False, sonnet, "", False, 1100)
    assert "\nmodel: claude-sonnet-5-5\ntokens: 1100\n" in findings.read_text()
    # A run that fails stamps nothing: the old file stands.
    models("codex")
    fake_codex("checker-sleep", "")
    stale = findings.read_text()
    assert vars(check(ahead=1.5))["killed"]
    assert findings.read_text() == stale

    # `_stamp` replaces the model and tokens lines, leaves the body, and follows no
    # link: a link, a file with no frontmatter and a missing file are left as they are.
    stamp = conduct["_stamp"]
    front = "---\ntype: conformance\nmodel: x\ntokens: 7\nround: 1\n---\n\nmodel: y\n"
    findings.write_text(front)
    stamp(folder, "conformance.md", "m", 5)
    assert findings.read_text() == (
        "---\ntype: conformance\nmodel: m\ntokens: 5\nround: 1\n---\n\nmodel: y\n"
    )
    stamp(folder, "conformance.md", None, None)
    assert findings.read_text() == (
        "---\ntype: conformance\nmodel: default\nround: 1\n---\n\nmodel: y\n"
    )
    findings.write_text("---\ntype: conformance\n---\nbody\n")
    stamp(folder, "conformance.md", "m", 5)
    assert findings.read_text() == (
        "---\ntype: conformance\nmodel: m\ntokens: 5\n---\nbody\n"
    )
    findings.write_text("no frontmatter\n")
    stamp(folder, "conformance.md", "m", 5)
    assert findings.read_text() == "no frontmatter\n"
    findings.unlink()
    stamp(folder, "conformance.md", "m", 5)
    assert not findings.exists()
    findings.mkdir()
    stamp(folder, "conformance.md", "m", 5)
    assert findings.is_dir() and not list(findings.iterdir())
    findings.rmdir()
    target = tmp_path / "target.md"
    target.write_text(front)
    findings.symlink_to(target)
    stamp(folder, "conformance.md", "m", 5)
    assert target.read_text() == front
    findings.unlink()
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "conformance.md").write_text(front)
    linked = tmp_path / "linked"
    linked.symlink_to(elsewhere)
    stamp(linked, "conformance.md", "m", 5)
    assert (elsewhere / "conformance.md").read_text() == front

    # `tokens_of`: a Codex log's turns summed, else a Claude log's last result.
    tokens_of = conduct["tokens_of"]
    log = tmp_path / "worker.log"
    turns = [
        {"type": "turn.completed", "usage": {"input_tokens": 10, "output_tokens": 5}},
        {"type": "turn.completed", "usage": {"input_tokens": 20, "output_tokens": 1}},
    ]
    listed = '["turn.completed"]\n{"usage": cut\n'
    log.write_text(listed + "".join(json.dumps(t) + "\n" for t in turns))
    assert tokens_of(log) == 36
    usage = {"inputTokens": 1, "outputTokens": 2, "cacheReadInputTokens": 3}
    results = [
        {"type": "result", "modelUsage": {"a": {"inputTokens": 9}}},
        {
            "type": "result",
            "modelUsage": {"a": usage, "b": {"cacheCreationInputTokens": 4}},
        },
    ]
    log.write_text(
        '{"modelUsage": cut\n' + "".join(json.dumps(r) + "\n" for r in results)
    )
    assert tokens_of(log) == 10
    log.write_text(json.dumps({"type": "assistant"}) + "\n")
    assert tokens_of(log) is None


@pytest.mark.slow
def test_a_codex_checker_runs_through_run_checker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake_codex("checker-sleep")
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)

    # Past converge's time a checker starts nothing; with a moment left, one that
    # outlasts it is killed. A checker naming no model runs on converge's default.
    (folder / "models.toml").write_text("[converge]\n")
    run = conduct["Run"](root, "claude")
    run.claim = None
    run.read_plan([conduct["Version"]("0001-todo", tree)])
    checked = conduct["Checked"]
    ask, station = _ask(root, "conformance"), "converge-conformance-r1"
    sonnet = ("claude", "claude-sonnet-5-5", "high")
    spent = time.monotonic() - 1
    assert run.checker("0001-todo", station, "conformance", tree, ask, spent) == (
        checked(1, False, sonnet, "converge's time is spent", False, None)
    )
    assert run.outs == {}
    started = time.monotonic()
    killed = run.checker("0001-todo", station, "conformance", tree, ask, started + 1.5)
    assert (killed.killed, killed.models) == (True, sonnet)
    assert time.monotonic() - started < 30
    calls.unlink()

    fake_codex("")
    (folder / "models.toml").write_text(
        '[converge.conformance]\nexecutor = "codex"\nmodel = "gpt-6.1-sol"\n'
        'effort = "high"\n'
    )
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == [
        "probe",
        "probe",
        "checker",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    # Codex runs the checker on its table's model and effort, in the worktree.
    [args] = [
        args
        for args in _codex_argvs(tmp_path)
        if args[-1].startswith("role: conformance\n")
    ]
    assert args[args.index("-m") + 1] == "gpt-6.1-sol"
    assert "model_reasoning_effort=high" in args
    assert args[args.index("-C") + 1] == str(tree)
    # The findings name their checker's executor, and the checker logs as a station.
    assert "\nexecutor: codex\n" in (folder / "conformance.md").read_text()
    spawned = [
        line.split(" · spawn — ")[1] for line in _log(root) if " · spawn — " in line
    ]
    assert (
        "converge-conformance-r1 · model gpt-6.1-sol · effort high · executor codex"
        " · load 0.0" in spawned
    )
    # The Codex log beside the deadline steps' Claude ones.
    [log] = [
        log
        for log in (folder / "logs").glob("*-converge-conformance-r1.log")
        if log.read_text().startswith('{"type": "mf.spawn"')
    ]
    spawn = {"type": "mf.spawn", "executor": "codex", "model": "gpt-6.1-sol"}
    assert json.loads(log.read_text().splitlines()[0]) == spawn | {"effort": "high"}
    assert any(
        " · 0001-todo · finish — converge-conformance-r1 · exit 0 · " in line
        for line in _log(root)
    )


def test_a_checker_on_codex_runs_where_codex_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_executor_missing", lambda name: name == "codex")
    root = _primary(tmp_path)
    tables = {
        "0001-checker": '[converge.conformance]\nexecutor = "codex"\n',
        "0002-shadow": "[converge]\nshadow = true\n",
        "0003-build": '[build]\nexecutor = "codex"\n',
        "0004-fixer": '[converge.fix]\nexecutor = "codex"\nmodel = "gpt-6.1-sol"\n',
        "0005-other": '[converge.conformance]\nexecutor = "codex"\n',
    }
    for change, table in tables.items():
        folder = root / ".minions" / "changes" / change
        folder.mkdir(parents=True)
        (folder / "models.toml").write_text(table)
    version = conduct["Version"]
    run = conduct["Run"](root, "claude")
    run.claim = None
    run.read_plan([version(change, root) for change in tables])
    run.read_plan([version("0005-other", root)])

    said = [line for line in _log(root) if " · run · codex — " in line]
    assert len(said) == 1
    assert said[0].endswith("not on PATH: a checker a plan gives Codex runs on Claude")
    # A checker on Codex, and a shadow on Codex, fall back; a build and a fixer do not.
    assert run.named("0001-checker") == ["claude"]
    assert run.named("0002-shadow") == ["claude"]
    assert run.named("0003-build") == ["codex", "claude"]
    assert run.named("0004-fixer") == ["claude", "codex"]
    probes: list[object] = []
    monkeypatch.setattr(run, "probe_for", lambda *given: probes.append(given))
    assert run.codex_ready("0001-checker", time.monotonic() + 600) is False
    assert probes == []
    # The shadow on Codex runs on Claude, on converge's model and effort.
    ran: list[tuple[str, str | None, str | None]] = []
    out = tmp_path / "shadow.log"
    out.write_text("")
    monkeypatch.setattr(
        run, "worker", lambda *given, **_: ran.append(given[4]) or (1, False, out, [])
    )
    shadow = run.checker(
        "0002-shadow", "s", "shadow-conformance", root, "p", time.monotonic() + 600
    )
    assert ran == [run.plan["0002-shadow", "converge"]]
    assert ran[0][0] == "claude"
    assert shadow.fallback is True

    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    assert run.named("0001-checker") == ["claude", "codex"]
    assert run.named("0002-shadow") == ["claude", "codex"]


def test_the_run_passes_a_deadline_to_the_sandbox(
    tmp_path: Path, fake_sandbox_exec: Path
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    run = conduct["Run"](root, "claude")
    out = io.StringIO()
    slow = [sys.executable, "-c", "import time; time.sleep(60)"]

    assert run.sandboxed(slow, tree, run.trees(), out, timeout=0) == 124
    assert out.getvalue() == "sandboxed: timed out — killed after 0 s\n"


_HOLDER = (
    "import subprocess, sys, time;"
    " child = subprocess.Popen(['sleep', '30'], start_new_session=True);"
    " open(sys.argv[1], 'w').write(str(child.pid));"
    " print('started', flush=True);"
    " time.sleep(30)"
)


def _end_holder(pid_file: Path) -> None:
    """Kill the child `_HOLDER` left outside its group, once it wrote its pid."""
    if pid_file.exists():
        with contextlib.suppress(OSError, ValueError):
            os.kill(int(pid_file.read_text()), signal.SIGKILL)


@pytest.mark.slow
def test_a_cuts_command_whose_child_holds_the_pipe_ends_at_the_deadline(
    tmp_path: Path, fake_sandbox_exec: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0150-debt-paydown-5 design D13.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    (root / ".minions").mkdir(exist_ok=True)
    monkeypatch.setitem(conduct["_boxed"].__globals__, "CUT_TIMEOUT", 3)
    holder = tmp_path / "holder.pid"
    started = time.monotonic()
    try:
        code, output = conduct["_boxed"](
            root, tree, [sys.executable, "-c", _HOLDER, str(holder)], cut=True
        )
        took = time.monotonic() - started
    finally:
        _end_holder(holder)

    assert code == 124
    assert took < 20
    assert holder.read_text().isdigit()
    assert output.splitlines() == ["started", "sandboxed: timed out — killed after 3 s"]


@pytest.mark.slow
def test_a_cards_check_whose_child_holds_the_pipe_ends_at_the_deadline(
    tmp_path: Path, fake_sandbox_exec: Path
) -> None:
    # Why: 0150-debt-paydown-5 design D13.
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    run = conduct["Run"](root, "claude")
    holder = tmp_path / "holder.pid"
    out = io.StringIO()
    started = time.monotonic()
    try:
        code = run.sandboxed(
            [sys.executable, "-c", _HOLDER, str(holder)],
            tree,
            run.trees(),
            out,
            timeout=3,
        )
        took = time.monotonic() - started
    finally:
        _end_holder(holder)

    assert code == 124
    assert took < 20
    assert holder.read_text().isdigit()
    assert out.getvalue().splitlines() == [
        "started",
        "sandboxed: timed out — killed after 3 s",
    ]


@pytest.mark.slow
def test_the_run_hands_converge_its_trees_and_sandbox(
    tmp_path: Path, fake_sandbox_exec: Path
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    run = conduct["Run"](root, "claude")

    assert run.trees() == conduct["reach"](root) == [root, tree]
    out = io.StringIO()
    shown = [
        sys.executable,
        "-c",
        'import os; print(os.getcwd()); print(os.environ["TMPDIR"])',
    ]
    assert run.sandboxed(shown, tree, run.trees(), out) == 0
    cwd, temp = out.getvalue().splitlines()
    assert Path(cwd).resolve() == tree
    assert fake_sandbox_exec.read_text() == platform.profile(
        conduct["_policy"]([*run.trees(), Path(temp)], Path.home())
    )
    assert (
        run.sandboxed([sys.executable, "-c", "raise SystemExit(3)"], tree, [tree]) == 3
    )

    # A worker's log names a tool its station lacks; a station with no log names none.
    log = tmp_path / "worker.log"
    asked = {"type": "tool_use", "id": "t1", "name": "Agent"}
    result = {"type": "tool_result", "tool_use_id": "t1", "is_error": True}
    result["content"] = "No such tool available: Agent"
    log.write_text(
        "".join(
            json.dumps({"message": {"content": [block]}}) + "\n"
            for block in (asked, result)
        )
    )
    run.outs["0001-todo", "converge-fix-r1"] = log
    assert run.lacks("0001-todo", "converge-fix-r1") == ["Agent"]
    assert run.lacks("0001-todo", "converge-fix-r2") == []


@pytest.mark.slow
def test_a_skip_is_read_once(tmp_path: Path) -> None:
    conduct = _conduct()
    stage_of, unjudged = conduct["stage_of"], conduct["_unjudged"]
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    version = conduct["Version"]("0001-todo", tree)
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    assert run.skips_of("0001-todo") == frozenset()

    # A worker plants a converge skip after the plan was read.
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "models.toml").write_text("[converge]\nskip = true\n")
    owed = ("converge", "no conformance findings file")
    # The run's poll passes its plan's skips, empty here: the planted file binds not.
    assert run.stage(version) == owed
    assert stage_of(root, version, frozenset()) == owed
    assert (
        unjudged(root / ".minions", tree, "0001-todo", skips=frozenset()) == (owed[1])
    )
    # Twin: with none, as `status` and `check` call them, the file is read.
    assert stage_of(root, version) == (
        "release",
        "converge skipped by plan; main is an ancestor",
    )
    assert unjudged(root / ".minions", tree, "0001-todo") is None
    # The next run reads it with its plan.
    again = conduct["Run"](root, "claude")
    again.read_plan([version])
    assert "converge" in again.skips_of("0001-todo")
    assert again.stage(version)[0] == "release"


@pytest.mark.slow
def test_the_converge_command_runs_by_hand(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    # By hand a `[converge]` skip binds nothing: a checker's skip alone is read.
    (folder / "models.toml").write_text("[converge]\nskip = true\n")

    def by_hand(*given: str) -> int:
        return _main(
            conduct, root, "converge", "0001-todo", *given, monkeypatch=monkeypatch
        )

    for bad in ("fix=claude-sonnet-5-5", "shadow=yes", "fix=a b/high", "fix=skip"):
        assert by_hand(bad) == 2
        assert capsys.readouterr().out.startswith(f"converge: cannot run — {bad} ")
    # No version worktree, or no executor to start the workers, cannot run.
    gone = _main(conduct, root, "converge", "0009-gone", monkeypatch=monkeypatch)
    assert gone == 2
    assert "no version worktree holds 0009-gone" in capsys.readouterr().out
    with monkeypatch.context() as bare:
        bare.delenv("MF_SHIP_AGENT")
        bare.setenv("PATH", str(tmp_path / "no-bin"))
        assert by_hand("--executor", "codex") == 2
    assert "codex is not on PATH" in capsys.readouterr().out
    assert _calls(calls) == []

    # Its exit is the script's: 0 at `done`, its report printed last.
    assert by_hand("conformance=default/high", "adversarial=skip") == 0
    assert _calls(calls) == ["converge-conformance-r1 0001-todo"]
    assert "\nmode: skipped\n" in (folder / "adversarial.md").read_text()
    assert capsys.readouterr().out.splitlines()[-1] == (
        "Next: /mf-release, in a fresh session."
    )
    spawned = [line for line in _log(root) if " · spawn — " in line]
    assert [line.split(" · spawn — ")[1] for line in spawned] == [
        "converge-conformance-r1 · model default · effort high · load 0.0"
    ]

    # The fixer runs on `fix=`'s model and effort; a cap is exit 1.
    calls.unlink()
    fake("cap-small")
    assert by_hand("fix=claude-sonnet-5-5/medium", "grant=no") == 2
    assert by_hand("fix=claude-sonnet-5-5/medium") == 1
    assert "converge-fix-r1 0001-todo" in _calls(calls)
    fixer = [line for line in _log(root) if " · spawn — converge-fix-r1 · " in line]
    assert fixer[0].endswith(" · model claude-sonnet-5-5 · effort medium · load 0.0")
    halt = (folder / "status_log.md").read_text()
    assert " · halt — cap reached, R1, S1 open · security S1 · head " in halt

    # `grant=yes` runs one round past the cap, in a run marked `· grant`.
    assert by_hand("fix=claude-sonnet-5-5/medium", "grant=yes") == 0
    runs = re.findall(
        r"^## Run \d+ — .*$", (folder / "status_log.md").read_text(), re.M
    )
    assert runs[0].endswith(" · grant")


def test_a_hand_converge_reads_the_models_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    by_hand = conduct["converge_by_hand"]
    made = conduct["Run"]
    seen: list[tuple[dict[str, object], object]] = []

    def run_of(*args: object) -> object:
        run = made(*args)

        def converge(
            conductor: object,
            *rest: object,
            workers: dict[str, object],
            **keys: object,
        ) -> int:
            seen.append((workers, run.plan[("0001-todo", "converge.fix")]))
            return 0

        run.converge = converge
        return run

    monkeypatch.setitem(by_hand.__globals__, "Run", run_of)
    opus, sonnet = (
        ("claude", "claude-opus-5-5", "high"),
        ("claude", "claude-sonnet-5-5", "medium"),
    )
    (folder / "models.toml").write_text(
        '[converge.conformance]\nmodel = "claude-opus-5-5"\neffort = "high"\n\n'
        "[converge.adversarial]\nskip = true\n\n"
        '[converge.fix]\nmodel = "claude-sonnet-5-5"\neffort = "medium"\n'
    )

    # The file's models and a checker's skip bind a hand converge.
    # Why: 0145-halts-alone design D8.
    assert by_hand(root, "0001-todo", [], "claude") == 0
    workers, fixer = seen[-1]
    assert (workers["conformance"], workers["adversarial"]) == (opus, "skip")
    assert (workers["fix"], fixer) == (sonnet, sonnet)

    # An argument is over the file, for its role alone.
    given = ["adversarial=default/low", "fix=claude-haiku-5-5/low"]
    assert by_hand(root, "0001-todo", given, "claude") == 0
    workers, fixer = seen[-1]
    assert workers["conformance"] == opus
    assert workers["adversarial"] == ("claude", None, "low")
    assert workers["fix"] == fixer == ("claude", "claude-haiku-5-5", "low")

    # No file: the executor's default.
    (folder / "models.toml").unlink()
    assert by_hand(root, "0001-todo", [], "claude") == 0
    workers, fixer = seen[-1]
    bare = ("claude", None, None)
    assert [workers[r] for r in ("conformance", "adversarial", "fix")] == [bare] * 3
    assert fixer == bare


@pytest.mark.slow
def test_a_version_converges_with_no_conducting_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    # The fakes see no converge station: one worker per checker, one log each.
    made = _calls(calls)
    assert not any(call.startswith("converge ") for call in made)
    assert made[-3:] == [*_judged(), "release 0001-todo"]
    folder = root / ".minions" / "changes" / "0001-todo"
    names = sorted(
        re.sub(r"^\d{8}-\d{6}-", "", log.name)
        for log in (folder / "logs").glob("*-converge-*.log")
    )
    assert names == ["converge-adversarial-r1.log", "converge-conformance-r1.log"]
    # The status log holds the events the skill's converge wrote, in their text.
    log = (folder / "status_log.md").read_text().splitlines()
    events = [
        line.split(" · ", 2)[2].split(" — ")[0] for line in log if " · round " in line
    ]
    assert events[::-1] == [
        "start",
        "freeze",
        "fan-out",
        *("verdicts", "verdicts"),
        "debt",
        "done",
    ]
    # The run log pairs the script's spawn and finish, so `log --verify` passes.
    lines = _log(root)
    assert any(
        line.endswith(" · 0001-todo · spawn — converge · script · load 0.0")
        for line in lines
    )
    assert any(
        re.search(
            r" · 0001-todo · finish — converge · exit 0 · \d+s · load 0\.0$", line
        )
        for line in lines
    )
    run_log = conduct["last_log"](root / ".minions" / "runs")
    assert (
        _main(conduct, root, "log", "--verify", str(run_log), monkeypatch=monkeypatch)
        == 0
    )


@pytest.mark.slow
def test_a_codex_limit_at_the_probe_halts_its_stations_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake_codex("", "limit")
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    # Codex's rollout for the fake's thread: both windows spent, two hours from reset.
    sessions = tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    spent = {
        "used_percent": 100,
        "window_minutes": 300,
        "resets_at": time.time() + 7200,
    }
    payload = {
        "type": "token_count",
        "rate_limits": {"primary": spent, "secondary": spent},
    }
    event = json.dumps({"type": "event_msg", "payload": payload})
    (sessions / "rollout-2026-11-08T10-00-00-fake.jsonl").write_text(event + "\n")
    root = _primary(tmp_path)
    tables = {
        "0001-claude": "",
        "0002-check": '[converge.conformance]\nexecutor = "codex"\n',
        "0003-build": '[build]\nexecutor = "codex"\n',
    }
    for change, table in tables.items():
        _version(root, change, "- [ ] 1 — Todo\n")
        folder = root / ".minions" / "changes" / change
        folder.mkdir(parents=True)
        (folder / "models.toml").write_text(table)

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    lines = _log(root)
    # The probe is no halt: the limit is logged, and only the Codex build halts.
    assert any(" · run · limited — codex limited until " in line for line in lines)
    assert not any(" · run · halt — " in line and "probe" in line for line in lines)
    [halted] = [line for line in lines if " · 0003-build · halt — " in line]
    assert " · halt — probe-codex — codex limited until " in halted
    assert not any(" · 0003-build · spawn — build" in line for line in lines)
    # The Claude-only version and the checker version ship; the checker ran on Claude.
    assert _git(root, "tag", "-l").split() == ["v0.1.0", "v0.2.0"]
    assert "build 0003-build" not in _calls(calls)
    assert _calls(calls).count("converge-conformance-r1 0002-check") == 1
    assert (
        "\nexecutor: claude\n"
        in (root / ".minions/changes/0002-check/conformance.md").read_text()
    )
    assert lines[-1].endswith(
        " · run · halt — halted 0003-build · blocked none · released v0.1.0 v0.2.0"
        " · needs 0003-build a fix"
    )


@pytest.mark.slow
def test_a_shadow_round_drives_no_fix(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    # T2: its fake `shadow-blocks` mode and a models file of Codex checkers with
    # `shadow = true` are the state; no other run test reaches it;
    # 0119-debt-paydown-3b design D15.
    conduct = _conduct()
    calls = fake_codex("shadow-blocks")
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text(
        '[converge]\nmodel = "claude-sonnet-5-5"\nshadow = true\n'
        '[converge.conformance]\nexecutor = "codex"\n'
        '[converge.adversarial]\nexecutor = "codex"\n'
    )

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    # Round 1 sends each checker, then the other host's shadow of each.
    assert _calls(calls)[3:] == [
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "converge-shadow-adversarial-r1 0001-todo",
        "converge-shadow-conformance-r1 0001-todo",
        "release 0001-todo",
    ]
    status = (folder / "status_log.md").read_text()
    assert " · round 1 · shadow — " in status
    assert " · fix — " not in status
    for role in ("conformance", "adversarial"):
        shadow = (folder / f"shadow-{role}.md").read_text()
        assert "\nexecutor: claude\n" in shadow
        assert "\nverdict: changes-requested\n" in shadow
        assert "\nexecutor: codex\n" in (folder / f"{role}.md").read_text()
    # A shadow runs on converge's model where converge runs; its blocker held nothing.
    spawned = [
        line.split(" · spawn — ")[1] for line in _log(root) if " · spawn — " in line
    ]
    assert (
        "converge-shadow-adversarial-r1 · model claude-sonnet-5-5 · load 0.0" in spawned
    )
    assert _git(root, "tag", "-l") == "v0.1.0"


@pytest.mark.slow
def test_a_station_runs_on_its_executor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    minions = root / ".minions"
    (minions / "changes" / "0001-todo").mkdir(parents=True)
    table = (
        '[converge]\nexecutor = "codex"\n'
        '[converge.conformance]\nmodel = "gpt-6.1-sol"\neffort = "high"\n'
        '[release]\nmodel = "opus"\neffort = "high"\n'
    )
    (minions / "changes" / "0001-todo" / "models.toml").write_text(table)
    started: list[tuple[str, str]] = []
    prompts: list[str] = []
    argv = conduct["argv"]

    def spy(executor: str, prompt: str, *rest: object, **_: object) -> list[str]:
        found = re.search(r"Run the mf-(\w+) skill", prompt)
        station = "converge" if prompt.startswith("role: ") else "probe"
        started.append((found[1] if found else station, executor))
        prompts.append(prompt)
        return argv(executor, prompt, *rest)

    conduct["main"].__globals__["argv"] = spy
    models = conduct["_models"]
    assert models(minions, "0001-todo", "converge", "claude") == ("codex", None, None)
    assert models(minions, "0001-todo", "build", "claude") == ("claude", None, None)
    assert models(minions, "0001-todo", "integrate", "claude") == (
        "claude",
        "opus",
        "high",
    )
    # A worker table runs on converge's executor, with no Codex check.
    assert models(minions, "0001-todo", "converge.conformance", "claude") == (
        "codex",
        "gpt-6.1-sol",
        "high",
    )
    # A fixer with no own executor runs on Claude, whatever converge's is.
    assert models(minions, "0001-todo", "converge.fix", "claude") == (
        "claude",
        None,
        None,
    )
    (minions / "changes" / "0001-todo" / "models.toml").write_text(
        table
        + '[converge.fix]\nexecutor = "codex"\nmodel = "gpt-6.1-sol"\n'
        + 'effort = "medium"\n'
    )
    assert models(minions, "0001-todo", "converge.fix", "claude") == (
        "codex",
        "gpt-6.1-sol",
        "medium",
    )
    (minions / "changes" / "0001-todo" / "models.toml").write_text(table)

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls)[:3] == ["probe", "probe", "checker"]
    spawned = [
        line.split(" · spawn — ")[1] for line in _log(root) if " · spawn — " in line
    ]
    assert spawned[:3] == [
        "probe · model default · load 0.0",
        "probe-codex · model default · executor codex · load 0.0",
        "probe-codex-checker · model default · executor codex · load 0.0",
    ]
    assert "build · phase 1 · model default · load 0.0" in spawned
    assert "build · close · model default · load 0.0" in spawned
    # Each checker runs on Codex, on its table's model and effort, else converge's.
    assert (
        "converge-adversarial-r1 · model default · executor codex · load 0.0" in spawned
    )
    assert (
        "converge-conformance-r1 · model gpt-6.1-sol · effort high · executor codex"
        " · load 0.0" in spawned
    )
    # A models file's effort is in the spawn line; none, and the line reads as before.
    assert "release · model opus · effort high · load 0.0" in spawned
    assert started == [
        ("probe", "claude"),
        ("probe", "codex"),
        ("probe", "codex"),
        ("build", "claude"),
        ("build", "claude"),
        ("converge", "codex"),
        ("converge", "codex"),
        ("release", "claude"),
    ]
    # No converge prompt names a model: the spawn's command line does.
    converged = [prompt for prompt in prompts if prompt.startswith("role: ")]
    assert converged and not any("gpt-6.1-sol" in prompt for prompt in converged)
    # A Codex log opens with its spawn line; a Claude log carries none.
    logs = minions / "changes" / "0001-todo" / "logs"
    [converge] = logs.glob("*-converge-adversarial-r1.log")
    spawn = {"type": "mf.spawn", "executor": "codex", "model": None, "effort": None}
    assert json.loads(converge.read_text().splitlines()[0]) == spawn
    [conformance] = logs.glob("*-converge-conformance-r1.log")
    named = spawn | {"model": "gpt-6.1-sol", "effort": "high"}
    assert json.loads(conformance.read_text().splitlines()[0]) == named
    [build] = logs.glob("*-build.log")
    assert "mf.spawn" not in build.read_text()

    other = tmp_path / "other"
    other.mkdir()
    second = _primary(other)
    _version(second, "0001-todo", "- [ ] 1 — Todo\n")
    (second / ".minions" / "changes" / "0001-todo").mkdir(parents=True)
    (second / ".minions" / "changes" / "0001-todo" / "models.toml").write_text(table)
    conduct["main"].__globals__["_executor_missing"] = lambda name: name == "codex"
    calls.unlink()
    assert (
        _main(conduct, second, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · run · halt — probe-codex — codex is not on PATH · cause probe"
        )
        for line in _log(second)
    )


@pytest.mark.slow
def test_a_codex_checker_falls_back_where_codex_is_not_installed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_executor_missing", lambda name: name == "codex")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    folder = root / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text('[converge.conformance]\nexecutor = "codex"\n')

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    spawned = [
        line.split(" · spawn — ")[1] for line in _log(root) if " · spawn — " in line
    ]
    assert not any("executor codex" in line for line in spawned)
    assert any(line.startswith("converge-conformance-r1 · ") for line in spawned)
    said = [line for line in _log(root) if " · run · codex — " in line]
    assert len(said) == 1
    assert said[0].endswith("not on PATH: a checker a plan gives Codex runs on Claude")

    other = tmp_path / "other"
    other.mkdir()
    second = _primary(other)
    _version(second, "0001-todo", "- [ ] 1 — Todo\n")
    folder = second / ".minions" / "changes" / "0001-todo"
    folder.mkdir(parents=True)
    (folder / "models.toml").write_text('[build]\nexecutor = "codex"\n')
    calls.unlink()
    assert (
        _main(conduct, second, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · run · halt — probe-codex — codex is not on PATH · cause probe"
        )
        for line in _log(second)
    )


@pytest.mark.slow
def test_a_models_mismatch_halts_its_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    table = root / ".minions" / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True)
    table.write_text('[converge]\nexecutor = "gemini"\n')

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert "release 0002-marks" in _calls(calls)
    assert "build 0001-todo" not in _calls(calls)
    assert _calls(calls).count("probe") == 1
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — changes/0001-todo/models.toml:"
            " executor 'gemini' unknown · cause other"
        )
        for line in _log(root)
    )

    table.write_text('[converge]\nexecutor = "codex"\nmodel = "claude-opus-5-5"\n')
    _version(root, "0003-more", "- [ ] 1 — More\n")
    calls.unlink()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert "release 0003-more" in _calls(calls)
    assert "build 0001-todo" not in _calls(calls)
    assert _calls(calls).count("probe") == 1
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — changes/0001-todo/models.toml:"
            " converge on codex, model claude-opus-5-5 · cause other"
        )
        for line in _log(root)
    )


@pytest.mark.slow
def test_a_changed_git_config_halts_a_merge_in(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    # The guard before `release.py finish` halts the release that planted the key.
    # Why: 0152-release-script design D12.
    changed = " · 0001-todo · halt — the local git config changed during the run:"
    held = f"{changed} .git/config differs · cause other"
    for mode, said, remote in (
        ("plant-config", held, False),
        (
            "plant-attributes",
            f"{changed} .git/info/attributes differs · cause other",
            False,
        ),
        ("plant-held", held, False),
        ("plant-held", held, True),
    ):
        scratch = tmp_path / f"{mode}-{remote}"
        scratch.mkdir()
        root = _primary(scratch)
        if remote:
            origin = scratch / "origin.git"
            _git(scratch, "init", "-q", "--bare", "-b", "main", str(origin))
            _git(root, "remote", "add", "origin", str(origin))
            _git(root, "push", "-q", "origin", "main")
        _version(root, "0001-todo", "- [ ] 1 — Todo\n")
        tree = _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
        hold = scratch / "hold"
        monkeypatch.setenv("FAKE_HOLD", str(hold))
        calls = fake(mode, "hold-converge-0001-todo")
        # The release plants its key after the dependent's build.
        said_stacked = (" · 0002-marks · wait — stacked on 0001-todo",)
        join = _when_logged(root, said_stacked, lambda: None, hold)

        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == 1
        )
        join()

        assert "release 0001-todo" in _calls(calls)
        assert "converge-conformance-r1 0002-marks" not in _calls(calls)
        lines = _log(root)
        assert any(line.endswith(said) for line in lines), lines
        assert not any("release · script finish" in line for line in lines)
        assert "0001-todo" in _git(root, "branch", "--no-merged", "main")
        assert not _git(tree, "rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
        assert "chore(integrate)" not in _git(root, "log", "--format=%s", "0002-marks")


@pytest.mark.slow
def test_run_halts_on_a_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    conduct["main"].__globals__["TIMEOUT"] = 2
    fake("sleep")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    started = time.monotonic()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert time.monotonic() - started < 20
    lines = _log(root)
    assert any(" · 0001-todo · finish — build · exit -9 · " in line for line in lines)
    assert any(
        line.endswith(
            " · 0001-todo · halt — build timed out after 2s; its group was killed"
            " · cause worker"
        )
        for line in lines
    )
    assert lines[-1].endswith(
        " · run · halt — halted 0001-todo · blocked none · released none"
        " · needs 0001-todo a fix"
    )


@pytest.mark.slow
def test_a_dead_converge_halts_and_a_rerun_finishes_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("dies-converge")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    # A checker that dies is retried once; dying again, it halts naming its role.
    assert "release 0001-todo" not in _calls(calls)
    assert _calls(calls).count("converge-conformance-r1 0001-todo") == 2
    assert _git(root, "tag", "-l") == ""
    head = _git(tree, "rev-parse", "HEAD")
    findings = root / ".minions" / "changes" / "0001-todo"
    status = (findings / "status_log.md").read_text()
    died = "converge-conformance-r1 worker exit 1"
    assert f" · round 1 · fan-out — retry — conformance: {died}\n" in status
    assert f" · round 1 · halt — {died} · head {head}\n" in status
    assert any(
        " · 0001-todo · halt — converge check fail — the status log halts: " in line
        and f" · halt — {died} · head " in line
        for line in _log(root)
    )

    # A run that dies inside converge leaves its run unended: the next run resumes it.
    lines = status.splitlines()
    top = next(i for i, line in enumerate(lines) if " · halt — " in line)
    del lines[top]
    (findings / "status_log.md").write_text("\n".join(lines) + "\n")
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out.strip() == "0001-todo · converge"
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    assert stage_of(root, find(root, "0001-todo"))[1].startswith("unfinished run: ")

    calls.unlink()
    fake()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == ["probe", *_judged(), "release 0001-todo"]
    assert _git(root, "tag", "-l") == "v0.1.0"


@pytest.mark.slow
def test_a_build_dead_in_simplify_resumes_at_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("dies-simplify")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    marker = root / ".minions" / "changes" / "0001-todo" / "build.done"

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
    ]
    assert not marker.exists()
    tasks = tree / "openspec/changes/0001-todo/tasks.md"
    assert tasks.read_text() == "## Progress\n\n- [x] 1 — Todo\n"
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
    assert capsys.readouterr().out.strip() == "0001-todo · build"
    closing = ("build", "closing steps left")
    assert stage_of(root, find(root, "0001-todo")) == closing

    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD~1"))
    assert stage_of(root, find(root, "0001-todo")) == closing
    marker.write_text("simplify: lean already\n")
    assert stage_of(root, find(root, "0001-todo")) == closing
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    assert stage_of(root, find(root, "0001-todo"))[0] == "converge"
    marker.write_bytes(b"\xff")
    assert stage_of(root, find(root, "0001-todo")) == closing
    marker.unlink()
    # A read of a FIFO waits for a writer.
    os.mkfifo(marker)
    assert stage_of(root, find(root, "0001-todo")) == closing
    marker.unlink()
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 1 · pickup — R1\n")
    assert stage_of(root, find(root, "0001-todo")) == (
        "converge",
        "unfinished run: 10:00:00 · round 1 · pickup — R1",
    )
    log.unlink()

    calls.unlink()
    fake()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    assert _git(root, "tag", "-l") == "v0.1.0"


@pytest.mark.slow
def test_a_run_empties_its_scratch_folder_and_refuses_a_claim_it_cannot_take(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    capsys: pytest.CaptureFixture[str],
) -> None:
    # The half of the stale-lock test that proves code which stays; no lock is in it.
    # Why: 0167-factory-folder converge card R1.
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _findings(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))

    def run() -> int:
        return _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )

    # A run starts its workers' scratch folder empty, and follows no link there.
    scratch = root / ".minions" / "tmp"
    scratch.mkdir()
    (scratch / "left.txt").write_text("x\n")
    assert run() == 0
    assert scratch.is_dir() and not (scratch / "left.txt").exists()

    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "kept.txt").write_text("x\n")
    shutil.rmtree(scratch)
    scratch.symlink_to(outside)
    assert run() == 0
    scratch = layout.run_dir(root) / "tmp"
    assert not scratch.is_symlink() and scratch.is_dir()
    assert not list(scratch.iterdir())
    assert (outside / "kept.txt").read_text() == "x\n"

    # A claim the folder's open let through and the take refuses stops the run in
    # a named line, not a traceback.
    def refuse(path: Path) -> None:
        raise OSError(errno.EACCES, "Permission denied")

    with monkeypatch.context() as patch:
        patch.setattr(mflib.claim, "take", refuse)
        capsys.readouterr()
        assert run() == 2
    assert capsys.readouterr().out.startswith(
        "run: cannot run — .minions/runs/active: Permission denied"
    )

    # A link at `.minions`, which a worker hides from git, stops the run at its
    # claim: its target's `tmp` keeps its file and its `runs/` gains nothing.
    # Why: 0084-ship-fixes-2's delta; 0155-roots design D1.
    minions, aside = layout.run_dir(root), tmp_path / "aside"
    named = minions.relative_to(root).as_posix()
    minions.rename(aside)
    minions.symlink_to(aside)
    (root / ".git" / "info" / "exclude").write_text(f"{named}\n")
    (aside / "tmp" / "kept.txt").write_text("x\n")
    listed = sorted(path.name for path in (aside / "runs").iterdir())
    capsys.readouterr()
    assert run() == 2
    assert capsys.readouterr().out.startswith(f"run: cannot run — {named}/runs: ")
    assert (aside / "tmp" / "kept.txt").read_text() == "x\n"
    assert sorted(path.name for path in (aside / "runs").iterdir()) == listed
    # A target with no `runs/` gains none: the run makes nothing through the link.
    shutil.rmtree(aside / "runs")
    assert run() == 2
    assert not (aside / "runs").exists()


def _old_layout(root: Path) -> tuple[Path, Path]:
    """Return a built version and one halted in its build, their files at old paths.

    The first is clean at its head; the second holds a build halt, a models file,
    a gate-check export and findings files. Strays the move leaves stand beside them.
    """
    built = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    halted = _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    head = _git(built, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _findings(root, "0001-todo", head)
    _findings(root, "0002-marks", _git(halted, "rev-parse", "HEAD"))
    minions = root / ".minions"
    marks = minions / "changes" / "0002-marks"
    (marks / "status_log.md").unlink()
    (marks / "gate-check" / "base").mkdir(parents=True)
    halt = f"sub-task: 1.1\nstop: 3\nhead: {_git(halted, 'rev-parse', 'HEAD')}\n"
    (marks / "build.halt").write_text(halt)
    (marks / "models.toml").write_text('[build]\nmodel = "m"\n')
    return built, halted


_OLD = {
    "0001-todo": {
        "conformance.md": "findings/0001-todo_review.md",
        "adversarial.md": "findings/0001-todo_security.md",
        "status_log.md": "findings/0001-todo_status_log.md",
        "build.done": "build/0001-todo.done",
    },
    "0002-marks": {
        "build.halt": "build/0002-marks.halt",
        "models.toml": "models/0002-marks.toml",
        "gate-check": "gate-check/0002-marks",
        "conformance.md": "changes/0002-marks/review.md",
        "adversarial.md": "changes/0002-marks/security.md",
    },
}
_STRAYS = (
    "findings/0034-fix-red.txt",
    "findings/0030_review.md",
    "findings/0001-todo_review.run1.md",
    "release/fold.py",
    "runs/20261101-230000/run_probe.log",
    "runs/20261101-230000/0001-todo_Notes.log",
)


def _to_old(root: Path) -> None:
    """Move each `_OLD` file to its old path, add a worker log, and write `_STRAYS`."""
    minions = root / ".minions"
    for change, names in _OLD.items():
        for new, old in names.items():
            (minions / old).parent.mkdir(parents=True, exist_ok=True)
            (minions / "changes" / change / new).rename(minions / old)
    log = minions / "runs" / "20261101-230000" / "0001-todo_converge-2.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("converge\n")
    for stray in _STRAYS:
        (minions / stray).parent.mkdir(parents=True, exist_ok=True)
        (minions / stray).write_text("x\n")


@pytest.mark.slow
def test_a_run_moves_an_old_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _built, halted = _old_layout(root)
    minions = root / ".minions"
    find, stage_of = conduct["find_version"], conduct["stage_of"]

    def stages() -> list[Any]:
        read = [stage_of(root, find(root, c)) for c in ("0001-todo", "0002-marks")]
        return [*read, conduct["_build_halt"](minions, halted, "0002-marks")]

    expected = stages()
    assert expected[0][0] == "release" and expected[2] == ("1.1", "3")
    _to_old(root)
    assert stages() != expected

    conductor = conduct["Run"](root, "claude")
    assert conductor.migrate_layout() is None
    text = conductor.log.path.read_text()
    assert " · run · move — 0001-todo: 5 files\n" in text
    assert " · run · move — 0002-marks: 5 files\n" in text
    assert stages() == expected
    marks = minions / "changes" / "0002-marks"
    assert (marks / "conformance.md").is_file() and (marks / "adversarial.md").is_file()
    assert not (marks / "review.md").exists() and not (marks / "security.md").exists()
    logs = minions / "changes" / "0001-todo" / "logs"
    assert (logs / "20261101-230000-converge-2.log").read_text() == "converge\n"
    assert (minions / "changes" / "0002-marks" / "gate-check" / "base").is_dir()
    assert all((minions / stray).is_file() for stray in _STRAYS)
    # Twin: a second start moves nothing.
    again = conduct["Run"](root, "claude")
    assert again.migrate_layout() is None
    assert " · move — " not in again.log.path.read_text()

    # An old file beside its new one halts the run before any worker.
    old = minions / "findings" / "0001-todo_review.md"
    old.write_text("old\n")
    run = ("run", "--executor", "claude")
    assert _main(conduct, root, *run, monkeypatch=monkeypatch) == 1
    assert _calls(calls) == []
    both = (
        " · run · halt — .minions/findings/0001-todo_review.md and"
        " .minions/changes/0001-todo/conformance.md both stand"
    )
    logs = (minions / "runs").glob("*.md")
    assert both in "".join(log.read_text() for log in logs)
    assert old.read_text() == "old\n"
    # A folder's old name beside its new one halts as well.
    beside = minions / "changes" / "0001-todo" / "review.md"
    beside.write_text("old\n")
    old.unlink()
    assert conduct["Run"](root, "claude").migrate_layout() == (
        ".minions/changes/0001-todo/review.md and"
        " .minions/changes/0001-todo/conformance.md both stand:"
        " a person settles which to keep"
    )
    # Two old files naming one new path halt naming both, before the new one.
    old.write_text("old\n")
    assert conduct["Run"](root, "claude").migrate_layout() == (
        ".minions/findings/0001-todo_review.md and"
        " .minions/changes/0001-todo/review.md both name"
        " .minions/changes/0001-todo/conformance.md: a person settles which to keep"
    )
    assert old.read_text() == beside.read_text() == "old\n"
    old.unlink()
    beside.unlink()

    # A link at an old file, or at a change's folder, halts with nothing moved.
    target = tmp_path / "elsewhere.toml"
    target.write_text("[build]\n")
    linked = minions / "models" / "0001-todo.toml"
    linked.symlink_to(target)
    assert conduct["Run"](root, "claude").migrate_layout() == (
        ".minions/models/0001-todo.toml is a link: a person settles what it names"
    )
    linked.unlink()
    folder, aside = minions / "changes" / "0002-marks", tmp_path / "aside"
    folder.rename(aside)
    folder.symlink_to(aside)
    (minions / "rescue").mkdir()
    (minions / "rescue" / "0002-marks.md").write_text("diagnosis\n")
    assert conduct["Run"](root, "claude").migrate_layout() == (
        ".minions/changes/0002-marks is a link: a person settles what it names"
    )
    assert not (aside / "rescue.md").exists()
    assert (minions / "rescue" / "0002-marks.md").is_file()
    folder.unlink()
    aside.rename(folder)

    # A link at an old folder halts too, and nothing moves from where it points.
    outside, kept = tmp_path / "outside", tmp_path / "kept"
    (outside / "0009-x").mkdir(parents=True)
    held = ["0009-x", "0009-x_converge.log", "0009-x_review.md"]
    for name in held[1:]:
        (outside / name).write_text("theirs\n")
    for old in ("findings", "gate-check", "runs/20261101-230000"):
        (minions / old).rename(kept)
        (minions / old).symlink_to(outside)
        assert conduct["Run"](root, "claude").migrate_layout() == (
            f".minions/{old} is a link: a person settles what it names"
        )
        assert sorted(path.name for path in outside.iterdir()) == held
        (minions / old).unlink()
        kept.rename(minions / old)

    # A link swapped in after the link check is unlinked, never followed.
    folder = minions / "changes" / "0001-todo"
    (folder / "conformance.md").unlink()
    swapped = folder / "review.md"
    swapped.write_text("old\n")
    victim = tmp_path / "victim.txt"
    victim.write_text("theirs\n")
    mover = conduct["Run"](root, "claude")
    real = mover.migrate_layout.__globals__["_folder_fd"]

    swaps = []

    def swap(base: Path, *parts: str) -> int:
        if not swaps:
            swaps.append(swapped)
            swapped.unlink()
            swapped.symlink_to(victim)
        return real(base, *parts)

    monkeypatch.setitem(mover.migrate_layout.__globals__, "_folder_fd", swap)
    assert mover.migrate_layout() == (
        ".minions/changes/0001-todo/review.md became a link:"
        " a person settles what it names"
    )
    assert victim.stat().st_nlink == 1 and victim.read_text() == "theirs\n"
    assert swapped.is_symlink() and not (folder / "conformance.md").exists()


@pytest.mark.slow
def test_status_names_an_old_layout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    _old_layout(root)
    status, report = conduct["status"], conduct["report"]
    runs = root / ".minions" / "runs"
    runs.mkdir(parents=True)
    (runs / "20261101-230000.md").write_text(
        "# Ship run 20261101-230000\n\n"
        "10:00:00 · 0001-todo · spawn — build · model m\n"
        "10:00:01 · run · done — released none\n"
    )
    assert status(root).splitlines() == ["0001-todo · release", "0002-marks · build"]
    assert report(root).splitlines()[0].startswith("0001-todo · no tag · ")

    _to_old(root)
    old = "0001-todo · old layout — a run moves it"
    assert status(root).splitlines() == [
        old,
        "0002-marks · old layout — a run moves it",
    ]
    assert report(root).splitlines()[0] == old
    with pytest.raises(
        conduct["Stop"],
        match=r"grant: cannot run — \.minions/build/0001-todo\.done is the old layout:"
        " /mf-ship moves it",
    ):
        conduct["grant"](root, "0001-todo", "claude")


def test_a_run_moves_each_old_entry_alone(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    minions = root / ".minions"
    conductor = conduct["Run"](root, "claude")

    def moves() -> int:
        return conductor.log.path.read_text().count(" · move — ")

    for old, new in {**ENTRIES, **ROLES, **LOG}.items():
        planted = plant_old(minions, "0001-todo", old)
        before = moves() if conductor.log.path.exists() else 0
        assert conductor.migrate_layout() is None, old
        moved = minions / "changes" / "0001-todo" / new
        assert moved.read_text() == "old\n", old
        assert not os.path.lexists(planted), old
        assert moves() == before + 1, old
        # Twin: a second call moves nothing.
        assert conductor.migrate_layout() is None, old
        assert moves() == before + 1, old
        moved.unlink()


@pytest.mark.slow
def test_status_names_each_old_entry_alone(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    status = conduct["status"]
    assert status(root).splitlines() == ["0001-todo · build"]

    for old in {**ENTRIES, **ROLES, **LOG}:
        planted = plant_old(root / ".minions", "0001-todo", old)
        assert status(root).splitlines() == [
            "0001-todo · old layout — a run moves it"
        ], old
        planted.unlink()
    assert status(root).splitlines() == ["0001-todo · build"]


@pytest.mark.slow
def test_status_prints_a_tip_tagged_elsewhere_with_its_reason(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    status = conduct["status"]
    assert status(root).splitlines() == ["0001-todo · build"]
    _commit(tree, {"release.txt": "x\n"}, "chore(release): v0.1.0")
    _git(tree, "tag", "v0.1.0", "HEAD~1")
    assert status(root).splitlines() == [
        "0001-todo · released — v0.1.0 is tagged on another commit:"
        " a person reads this tip"
    ]


def _releasable(tmp_path: Path) -> tuple[Path, Path]:
    """Return a primary and the worktree of `0001-todo`, whose stage is `release`."""
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _findings(root, "0001-todo", head)
    return root, tree


def _release_commit(root: Path, tree: Path) -> None:
    """Commit `0001-todo`'s release as `release.py finish` does, its mark written."""
    marks = root / ".minions" / "changes" / "0001-todo"
    head = _git(tree, "rev-parse", "HEAD")
    (marks / "release.pre").write_text(
        f"tag: v0.1.0\nversion: v0.1\ngate: 1\nhead: {head}\n"
    )
    (tree / "openspec" / "changes" / "archive").mkdir()
    _git(tree, "mv", "openspec/changes/0001-todo", "openspec/changes/archive/0001-todo")
    _git(tree, "commit", "-q", "-m", "chore(release): v0.1.0")


def _release_calls(path: Path) -> list[str]:
    """Return each `fake_release.py` run `FAKE_RELEASE_CALLS` logged, in order."""
    return path.read_text().splitlines() if path.is_file() else []


@pytest.mark.slow
def test_the_release_script_runs_boxed_with_run_and_origin(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, tree = _releasable(tmp_path)
    module = conduct["main"].__globals__
    boxed: list[tuple[Path, Path, list[str]]] = []

    def box(
        primary: Path, cwd: Path, argv_: list[str], *, cut: bool = False
    ) -> tuple[int, str]:
        boxed.append((primary, cwd, argv_))
        return 0, "release: ok — old layout\nrelease: tag — v0.1.0\n"

    monkeypatch.setitem(module, "_boxed", box)
    run = conduct["Run"](root, "claude")

    def origin() -> list[str]:
        assert run.release_step("0001-todo", tree, "pre") == (
            0,
            "release: tag — v0.1.0",
        )
        primary, cwd, argv_ = boxed[-1]
        assert (primary, cwd) == (root, tree)
        script = [sys.executable, str(_FAKE_RELEASE)]
        assert argv_[:5] == [*script, "pre", "0001-todo", "--run"]
        return argv_[5:]

    free, held = ["--origin", "free"], ["--origin", "held"]
    assert origin() == free
    bare = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    _git(root, "remote", "add", "origin", str(bare))
    # An origin no run kept is read by no one: the script reads it, or halts.
    assert origin() == []
    conduct["_keep_origin"](root)
    assert origin() == free
    _git(root, "push", "-q", "origin", "main")
    assert origin() == free
    _git(tree, "tag", "v0.1.0")
    _git(tree, "push", "-q", "origin", "v0.1.0")
    assert origin() == held
    _git(tree, "push", "-q", "origin", ":refs/tags/v0.1.0")
    assert origin() == free
    _git(tree, "push", "-q", "origin", "HEAD:main")
    assert origin() == held
    run.offline = True
    assert origin() == []
    run.offline = False
    shutil.rmtree(bare)
    assert origin() == []


def test_a_script_run_is_logged_as_a_release_spawn_and_finish(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, tree = _releasable(tmp_path)
    halted = "release: ok — old layout\nrelease: halt — tree: dirty at x\n"
    replies: list[tuple[int, str] | Exception] = [
        (1, halted),
        conduct["Stop"](2, "conduct: cannot run — no OS sandbox"),
    ]

    def box(
        primary: Path, cwd: Path, argv_: list[str], *, cut: bool = False
    ) -> tuple[int, str]:
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setitem(conduct["main"].__globals__, "_boxed", box)
    run = conduct["Run"](root, "claude")
    assert run.release_step("0001-todo", tree, "finish") == (
        1,
        "release: halt — tree: dirty at x",
    )
    assert run.release_step("0001-todo", tree, "merge") == (
        2,
        "release.py cannot start — conduct: cannot run — no OS sandbox",
    )
    lines = [
        line.split(" · ", 1)[1]
        for line in run.log.path.read_text().splitlines()
        if line[:1].isdigit()
    ]
    assert lines == [
        "0001-todo · spawn — release · script finish",
        "0001-todo · finish — release · script finish · exit 1 · 0s",
        "0001-todo · spawn — release · script merge",
        "0001-todo · finish — release · script merge · exit 2 · 0s",
    ]
    assert runlog.release_died(layout.runs_dir(root), "0001-todo")


@pytest.mark.slow
def test_the_release_stand_in_makes_the_commit_tag_and_merge(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    fake()
    root, tree = _releasable(tmp_path)

    def step(name: str) -> str:
        done = subprocess.run(
            [sys.executable, str(_FAKE_RELEASE), name, "0001-todo", "--run"],
            cwd=tree,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    assert step("pre") == "release: tag — v0.1.0"
    mark = root / ".minions" / "changes" / "0001-todo" / "release.pre"
    assert mark.read_text().startswith("tag: v0.1.0\n")
    assert step("finish") == "release: ok — v0.1.0 committed and tagged"
    assert _git(tree, "log", "-1", "--format=%s") == "chore(release): v0.1.0"
    assert _git(tree, "rev-parse", "v0.1.0") == _git(tree, "rev-parse", "HEAD")
    assert step("pre") == "release: resume — v0.1.0"
    assert step("merge") == "release: ok — 0001-todo merged into main"
    assert _git(root, "branch", "--no-merged", "main") == ""


def _halted_by(
    conduct: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    calls: Path,
    body: str,
) -> list[str]:
    """Run a releasable version whose `release.py` runs `body`; return the run log."""
    root, _ = _releasable(tmp_path)
    script = tmp_path / "release-stub.py"
    script.write_text(body)
    conduct["main"].__globals__["RELEASE"] = script
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _calls(calls) == ["probe"]
    return _log(root)


@pytest.mark.slow
def test_a_script_halt_is_the_versions_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    body = 'print("release: halt — tree: dirty at x")\nraise SystemExit(1)\n'
    lines = _halted_by(conduct, tmp_path, monkeypatch, fake(), body)
    said = (
        " · 0001-todo · halt — release check fail — release: halt — tree: dirty at x"
        " · cause release"
    )
    assert any(text.endswith(said) for text in lines), lines


@pytest.mark.slow
def test_a_script_that_cannot_run_halts_the_version(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    body = (
        'print("release: cannot run — git rev-parse failed: x")\nraise SystemExit(2)\n'
    )
    lines = _halted_by(conduct, tmp_path, monkeypatch, fake(), body)
    said = (
        " · 0001-todo · halt — release check fail — release cannot run — release:"
        " cannot run — git rev-parse failed: x · cause release"
    )
    assert any(text.endswith(said) for text in lines), lines
    assert any(" · finish — release · script pre · exit 2 · " in text for text in lines)


@pytest.mark.slow
def test_a_drop_line_reads_the_stage_again(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    released = tmp_path / "release-calls.txt"
    monkeypatch.setenv("FAKE_RELEASE_CALLS", str(released))
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    _git(tree, "tag", "v0.1.0")
    stranded = _git(tree, "rev-parse", "HEAD")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    assert _run_claude(conduct, root, monkeypatch) == 0, _log(root)
    assert _calls(calls)[:2] == ["probe", "integrate 0001-todo"]
    assert _calls(calls)[-1] == "release 0001-todo"
    script = "0001-todo run=True origin=free"
    assert _release_calls(released) == [
        f"{step} {script}" for step in ("pre", "pre", "finish", "merge")
    ]
    assert stranded not in _git(root, "rev-list", "main").split()
    assert _git(root, "rev-parse", "v0.1.0^{commit}") in _git(root, "rev-list", "main")


@pytest.mark.slow
def test_a_resume_starts_no_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    released = tmp_path / "release-calls.txt"
    monkeypatch.setenv("FAKE_RELEASE_CALLS", str(released))
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    (runs / "20261101-100000.md").write_text(
        "10:00:00 · 0001-todo · spawn — release · script finish\n"
    )
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    assert stage_of(root, find(root, "0001-todo")) == (
        "release",
        "v0.1.0 is not tagged; the merge is left",
    )
    assert _run_claude(conduct, root, monkeypatch) == 0, _log(root)
    assert _calls(calls) == ["probe"]
    script = "0001-todo run=True origin=free"
    assert _release_calls(released) == [
        f"{step} {script}" for step in ("pre", "finish", "merge")
    ]
    assert _git(root, "tag", "-l") == "v0.1.0"
    assert _git(root, "branch", "--no-merged", "main") == ""


@pytest.mark.slow
@pytest.mark.parametrize("guard", ["changed", "held"])
def test_a_key_planted_by_the_release_worker_halts_before_finish(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    guard: str,
) -> None:
    conduct = _conduct()
    calls = fake("plant-held")
    released = tmp_path / "release-calls.txt"
    monkeypatch.setenv("FAKE_RELEASE_CALLS", str(released))
    root, _ = _releasable(tmp_path)
    said = "the local git config changed during the run: .git/config differs"
    if guard == "held":
        # Twin: with the change unseen, the planted key itself halts.
        monkeypatch.setitem(
            conduct["main"].__globals__, "_config_changed", lambda *_: None
        )
        said = (
            "conduct: halt — the repo's git config holds a key that could name a"
            " program: mf.planted; move it to the global config or remove it"
        )
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _calls(calls) == ["probe", "release 0001-todo"]
    assert _release_calls(released) == ["pre 0001-todo run=True origin=free"]
    lines = _log(root)
    assert any(f" · 0001-todo · halt — {said} · cause " in text for text in lines), (
        lines
    )
    assert _git(root, "tag", "-l") == ""


@pytest.mark.slow
def test_a_droppable_tip_reads_release(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    _git(tree, "tag", "v0.1.0")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    stage_of, find = conduct["stage_of"], conduct["find_version"]

    def read() -> tuple[str, str]:
        return stage_of(root, find(root, "0001-todo"))

    assert read() == (
        "release",
        "v0.1.0 is tagged; main moved: release.py pre drops it",
    )

    def kept(why: str) -> tuple[str, str]:
        return (
            "released",
            f"v0.1.0 is tagged; main moved and {why}, so recover by hand:"
            " git tag -d v0.1.0, git reset --hard HEAD~1, then /mf-integrate 0001-todo,"
            " /mf-converge, /mf-release",
        )

    # A release cut short before its tag reads the same, saying it is not tagged.
    _git(tree, "tag", "-d", "v0.1.0")
    assert read() == (
        "release",
        "v0.1.0 is not tagged; main moved: release.py pre drops it",
    )
    _git(tree, "tag", "v0.1.0")

    # Each bound `release.py pre` drops under, failed, reads `released` naming it.
    mark = root / ".minions" / "changes" / "0001-todo" / "release.pre"
    text = mark.read_text()
    mark.unlink()
    assert read() == kept(".minions/changes/0001-todo/release.pre is missing")
    mark.write_text(text)
    bare = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(bare))
    _git(root, "remote", "add", "origin", str(bare))
    assert read() == kept("origin cannot be read")
    conduct["_keep_origin"](root)
    assert read()[0] == "release"
    _git(root, "push", "-q", "origin", "v0.1.0")
    assert read() == kept("origin holds it")
    _git(root, "remote", "remove", "origin")
    _git(root, "merge", "-q", "--no-ff", "-m", "merge", "0001-todo")
    _commit(root, {"after.txt": "x\n"}, "main moves again")
    assert read() == kept("HEAD is on main")


def test_a_flagged_tip_reads_released(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, tree = _releasable(tmp_path)
    _release_commit(root, tree)
    _git(tree, "tag", "v0.1.0")
    runs = layout.runs_dir(root)
    runs.mkdir(parents=True)
    (runs / "20261101-100000.md").write_text(
        "10:00:00 · 0001-todo · finish — release · script finish · exit 1 · 1s\n"
    )
    stage_of, find = conduct["stage_of"], conduct["find_version"]

    def read() -> tuple[str, str]:
        return stage_of(root, find(root, "0001-todo"))

    assert read() == ("release", "v0.1.0 is tagged; the merge is left")
    (root / ".minions" / "changes" / "0001-todo" / "release.flag").write_text("x\n")
    assert read() == (
        "released",
        "v0.1.0 is tagged; .minions/changes/0001-todo/release.flag stands: a person"
        " reads the prose it names, then /mf-release 0001-todo merges it",
    )


@pytest.mark.slow
def test_a_rerun_recovers_a_dead_release(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("dies-release-fold")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    def run(code: int) -> None:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )

    def stage() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip()

    # `release.py finish` dies after its archive move: `pre` restores, the worker folds.
    # Why: 0152-release-script design D8.
    run(1)
    assert _git(tree, "status", "--porcelain")
    assert _git(root, "tag", "-l") == ""
    assert any(
        line.endswith(
            " · 0001-todo · halt — release check fail — release cannot run — no output"
            " · cause release"
        )
        for line in _log(root)
    )
    assert stage() == "0001-todo · release"
    calls.unlink()
    fake()
    run(0)
    assert _calls(calls) == ["probe", "release 0001-todo"]
    assert _git(root, "tag", "-l") == "v0.1.0"
    assert _git(root, "show", "--name-only", "--format=", "v0.1.0").split() == [
        "openspec/changes/archive/0001-todo/design.md",
        "openspec/changes/archive/0001-todo/proposal.md",
        "openspec/changes/archive/0001-todo/tasks.md",
        "openspec/specs/0001-todo/spec.md",
    ]

    # It dies after its tag: a re-run resumes, starts no worker, and merges.
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    calls.unlink()
    fake("dies-release-tag")
    run(1)
    assert _git(root, "tag", "-l").split() == ["v0.1.0", "v0.2.0"]
    assert _git(root, "branch", "--no-merged", "main").endswith(" 0002-marks")
    assert stage() == "0002-marks · release"
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    assert stage_of(root, find(root, "0002-marks"))[1] == (
        "v0.2.0 is tagged; the merge is left"
    )
    # A person's no outlasts the death: the stage reads `released`, and nothing merges.
    held = root / ".minions" / "changes" / "0002-marks" / "release.held"
    held.parent.mkdir(parents=True, exist_ok=True)
    held.write_text("no: the preamble needs reading\n")
    said = (
        "v0.2.0: .minions/changes/0002-marks/release.held holds a person's no:"
        " /mf-release 0002-marks merges it on their yes"
    )
    assert stage_of(root, find(root, "0002-marks")) == ("released", said)
    assert stage() == f"0002-marks · released — {said}"
    calls.unlink()
    fake()
    run(1)
    assert _calls(calls) == []
    assert any(
        line.endswith(f" · 0002-marks · halt — released — {said} · cause release")
        for line in _log(root)
    )
    assert _git(root, "branch", "--no-merged", "main").endswith(" 0002-marks")
    held.unlink()
    run(0)
    assert _calls(calls) == ["probe"]
    assert _git(root, "tag", "-l").split() == ["v0.1.0", "v0.2.0"]
    assert _git(root, "branch", "--no-merged", "main") == ""


@pytest.mark.slow
def test_a_release_cut_short_is_recovered(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("dies-release-tag")
    root = _primary(tmp_path)
    # The fake worker numbers its tag by the tags it finds.
    _released(root, "v0.1.0")
    _released(root, "v0.2.0")
    stage_of, find = conduct["stage_of"], conduct["find_version"]

    def run(code: int) -> None:
        assert _run_claude(conduct, root, monkeypatch) == code, _log(root)

    def stage() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip()

    # A release stranded when `main` moved: `pre` drops its tag and its commit, and the
    # version goes back to integrate. Why: 0152-release-script design D10.
    more = _version(root, "0003-more", "- [ ] 1 — More\n")
    run(1)
    stranded = _git(more, "rev-parse", "HEAD")
    _commit(root, {"moved.txt": "x\n"}, "main moves")
    assert stage() == "0003-more · release"
    assert stage_of(root, find(root, "0003-more"))[1] == (
        "v0.3.0 is tagged; main moved: release.py pre drops it"
    )
    calls.unlink()
    fake()
    run(0)
    assert _calls(calls)[:2] == ["probe", "integrate 0003-more"]
    assert _calls(calls)[-1] == "release 0003-more"
    reached = _git(root, "rev-list", "main").split()
    assert stranded not in reached
    assert _git(root, "rev-parse", "v0.3.0^{commit}") in reached
    assert "0003-more" not in _git(root, "branch", "--no-merged", "main")

    def last() -> str:
        return stage().splitlines()[-1]

    # It dies after its commit: a re-run resumes, tags with no worker, and merges.
    _version(root, "0004-four", "- [ ] 1 — Four\n")
    calls.unlink()
    fake("dies-release-commit")
    run(1)
    assert "v0.4.0" not in _git(root, "tag", "-l").split()
    assert last() == "0004-four · release"
    assert stage_of(root, find(root, "0004-four"))[1] == (
        "v0.4.0 is not tagged; the merge is left"
    )
    calls.unlink()
    fake()
    run(0)
    assert "release 0004-four" not in _calls(calls)
    assert "v0.4.0" in _git(root, "tag", "-l").split()
    assert "0004-four" not in _git(root, "branch", "--no-merged", "main")

    _version(root, "0005-five", "- [ ] 1 — Five\n")
    calls.unlink()
    fake("stops-release-tag")
    run(1)
    assert "v0.5.0" in _git(root, "tag", "-l").split()
    stopped = (
        "v0.5.0 is tagged; the release stopped before its merge:"
        " /mf-release 0005-five merges it on a person's yes"
    )
    assert last() == f"0005-five · released — {stopped}"
    assert stage_of(root, find(root, "0005-five"))[1] == stopped
    calls.unlink()
    fake()
    run(1)
    assert "release 0005-five" not in _calls(calls)

    forged = _version(root, "0006-six", "- [ ] 1 — Six\n")
    _git(forged, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.1.0")
    elsewhere = "v0.1.0 is tagged on another commit: a person reads this tip"
    assert last() == f"0006-six · released — {elsewhere}"
    assert stage_of(root, find(root, "0006-six"))[1] == elsewhere
    subject = "chore(release): v9.0.0"
    _git(forged, "commit", "-q", "--amend", "--allow-empty", "-m", subject)
    unfound = (
        "v9.0.0 is not tagged; no conformance findings file: a person reads this tip"
    )
    assert last() == f"0006-six · released — {unfound}"
    assert stage_of(root, find(root, "0006-six"))[1] == unfound
    _findings(root, "0006-six", _git(forged, "rev-parse", "HEAD~1"))
    _git(forged, "tag", "v9.0.0")
    assert last().startswith("0006-six · released — v9.0.0 is tagged; ")


@pytest.mark.slow
def test_a_dead_integrate_is_resumed_by_a_rerun(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("dies-integrate")
    stage_of, find = conduct["stage_of"], conduct["find_version"]
    second = _primary(tmp_path)
    moved = _version(second, "0001-todo", "- [x] 1 — Todo\n")
    _commit(moved, {"moved.txt": "theirs\n"}, "the version")
    _findings(second, "0001-todo", _git(moved, "rev-parse", "HEAD"))
    _commit(second, {"moved.txt": "ours\n"}, "main moves")
    assert _run_claude(conduct, second, monkeypatch) == 1
    assert _calls(calls) == ["probe", "integrate 0001-todo"]
    assert stage_of(second, find(second, "0001-todo")) == (
        "integrate",
        "interrupted: a merge is open with no note",
    )
    calls.unlink()
    fake()
    assert _run_claude(conduct, second, monkeypatch) == 0
    assert _calls(calls) == [
        "probe",
        "integrate 0001-todo",
        *_judged(round_=2),
        "release 0001-todo",
    ]
    assert "chore(integrate): merge main into 0001-todo" in _git(
        second, "log", "--format=%s", "main"
    )


@pytest.mark.slow
def test_a_rerun_pushes_what_a_release_left(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    _released(root, "v0.1.0")
    _git(root, "tag", "unrelated")

    def status() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip()

    def run(code: int) -> None:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )

    # Before a first run `status` calls nothing, and the run's own read finds the tag.
    unread = "run · unread — a run reads origin's tags, and keeps its URLs"
    assert status() == f"run · unpushed main\n{unread}"
    _git(root, "config", "--global", "hook.operator.event", "pre-push")
    _git(root, "config", "--global", "hook.operator.command", "exit 1")
    run(0)
    _git(root, "config", "--global", "--remove-section", "hook.operator")
    assert _calls(calls) == []
    lines = _log(root)
    assert [line.split(" · ", 1)[1] for line in lines[1:]] == [
        "run · push — main",
        "run · push — v0.1.0",
        "run · done — nothing to ship",
    ]
    log = conduct["last_log"](root / ".minions" / "runs")
    assert (
        _main(conduct, root, "log", "--verify", str(log), monkeypatch=monkeypatch) == 0
    )
    head = _git(root, "rev-parse", "main")
    assert head in _git(root, "ls-remote", "origin", "refs/heads/main")
    assert "refs/tags/v0.1.0" in _git(root, "ls-remote", "--tags", "origin")
    assert status() == "status: none — no open version"

    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "origin moves")
    _git(other, "push", "-q", "origin", "main")
    _released(root, "v0.2.0")
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
    moved = _git(other, "rev-parse", "--short=7", "main").strip()
    assert capsys.readouterr().out.strip() == (
        f"conduct: halt — origin's main is at {moved}, which this repo lacks:"
        " a person fetches"
    )
    _git(root, "fetch", "-q", "origin")
    assert status() == "run · unpushed main v0.2.0"
    run(1)
    assert _calls(calls) == []
    lines = _log(root)
    assert lines[-2].endswith(
        " · run · halt — git push origin main failed, exit 1 · cause release"
    )
    assert lines[-1].endswith(
        " · run · halt — halted run · blocked none · released none"
        " · unpushed main v0.2.0"
    )
    tagged = _git(root, "rev-parse", "v0.1.0^{commit}")
    assert tagged in _git(root, "ls-remote", "origin", "refs/tags/v0.1.0^{}")


def _left_unpushed(
    tmp_path: Path, conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path]:
    """Return a primary and its origin: a run pushed `v0.1.0`, and `v0.2.0` waits."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    root, origin = _with_origin(tmp_path)
    _released(root, "v0.1.0")
    assert _run_claude(conduct, root, monkeypatch) == 0
    _released(root, "v0.2.0")
    return root, origin


def _planted(tmp_path: Path) -> tuple[Path, Path]:
    """Return a script that touches a file and fails, and that file's path."""
    ran = tmp_path / "ran.txt"
    planted = tmp_path / "planted.sh"
    planted.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(ran))}\nexit 1\n")
    planted.chmod(0o755)
    return planted, ran


def _status(
    conduct: dict[str, Any],
    root: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
    code: int = 0,
) -> str:
    """Return what `status` prints in `root`, asserting it exits `code`."""
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == code
    return capsys.readouterr().out.strip()


@pytest.mark.slow
def test_a_planted_remote_key_refuses_status_and_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _left_unpushed(tmp_path, conduct, monkeypatch)
    planted, ran = _planted(tmp_path)

    _git(root, "config", "protocol.version", "2")
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0

    _git(root, "config", "remote.origin.uploadpack", str(planted))
    assert "remote.origin.uploadpack" in _status(conduct, root, capsys, monkeypatch, 1)
    assert _run_claude(conduct, root, monkeypatch) == 1
    assert not ran.exists()
    log = conduct["last_log"](root / ".minions" / "runs")
    assert " · run · halt — conduct: halt — " in log.read_text()
    _git(root, "config", "--unset", "remote.origin.uploadpack")

    def refused(named: str) -> None:
        assert named in _status(conduct, root, capsys, monkeypatch, 1)
        assert _run_claude(conduct, root, monkeypatch) == 1
        assert not ran.exists()

    command = str(planted)
    (root / ".git" / "info" / "attributes").write_text("* filter=probe\n")
    os.utime(root / "AGENTS.md", (1, 1))
    _git(root, "config", "filter.probe.clean", command)
    refused("filter.probe.clean")
    log = conduct["last_log"](root / ".minions" / "runs")
    assert "filter.probe.clean" in log.read_text()
    _git(root, "config", "--unset", "filter.probe.clean")
    for key, value in (
        ("hook.probe.event", "pre-push"),
        ("hook.probe.command", command),
        ("filter.probe.clean", command),
        ("merge.probe.driver", command),
        ("include.path", "absent.gitconfig"),
        ("a.key.git.adds.later", command),
    ):
        _git(root, "config", key, value)
        refused(key)
        _git(root, "config", "--unset", key)

    elsewhere = _elsewhere(tmp_path)
    hook = elsewhere / "hooks" / "pre-receive"
    hook.write_text(planted.read_text())
    hook.chmod(0o755)
    _git(root, "config", "remote.origin.pushurl", str(elsewhere))
    refused("remote.origin.pushurl")
    _git(root, "config", "--unset", "remote.origin.pushurl")

    _git(root, "remote", "remove", "origin")
    _git(root, "config", "hook.probe.event", "pre-push")
    refused("hook.probe.event")
    log = conduct["last_log"](root / ".minions" / "runs")
    assert "hook.probe.event" in log.read_text()


@pytest.mark.slow
def test_the_config_guard_allows_gc_auto(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _with_origin(tmp_path)
    _git(root, "config", "gc.auto", "0")
    _status(conduct, root, capsys, monkeypatch, 0)
    _git(root, "config", "gc.autodetach", "false")
    assert "gc.autodetach" in _status(conduct, root, capsys, monkeypatch, 1)


@pytest.mark.slow
def test_a_key_set_after_the_refusal_reaches_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, origin = _left_unpushed(tmp_path, conduct, monkeypatch)
    planted, ran = _planted(tmp_path)
    # Origin's main moved ahead and was fetched, so the push is refused.
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "origin moves")
    _git(other, "push", "-q", "origin", "main")
    _git(root, "fetch", "-q", "origin")

    # A worker's toggle: the refusal reads the file clean, then the key stands. Each
    # remote call reads no repo's config, and the push keeps the run's first URL.
    conductor = conduct["Run"](root, "claude")
    module = conduct["main"].__globals__
    monkeypatch.setitem(module, "_refuse_config_commands", lambda _: None)
    for key in ("remote.origin.uploadpack", "remote.origin.receivepack"):
        _git(root, "config", key, str(planted))
    conductor.git_state = conduct["_git_state"](root)
    conductor.push_left((0,))
    assert not ran.exists()
    assert conduct["_pushed"](root, "release-v0.2.0", "v0.2.0") is False
    assert not ran.exists()
    decoy = tmp_path / "decoy.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(decoy))
    # A key a URL-addressed push obeys: the push reads no repo's config. `_urls` keeps
    # its read from before the plant, as the refusal reads the config clean.
    urls = conduct["_urls"](root)
    with monkeypatch.context() as held:
        held.setitem(module, "_urls", lambda _: urls)
        _git(root, "config", f"url.{decoy}.pushInsteadOf", str(origin))
        conductor.git_state = conduct["_git_state"](root)
        conductor.push_left((0,))
        assert _git(decoy, "for-each-ref") == ""
    _git(root, "config", "--unset", f"url.{decoy}.pushInsteadOf")
    layout.kept_file(root).unlink()
    _git(root, "remote", "set-url", "origin", str(decoy))
    conductor.git_state = conduct["_git_state"](root)
    conductor.push_left((0,))
    assert _git(decoy, "for-each-ref") == ""


def test_the_scratch_stands_outside_the_worktree(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _with_origin(tmp_path)
    # The scratch stands where no worker writes, and a sandboxed `status` still runs.
    with layout.scratch() as scratch:
        assert Path(scratch).parent == Path.home()
    with monkeypatch.context() as patch:
        patch.setenv("HOME", str(tmp_path / "absent"))
        with layout.scratch() as scratch:
            assert Path(scratch).is_dir()
        # The kept folder is made with its parents. Why: 0159-kept design D8.
        assert conduct["_keep_origin"](root) is None
        assert conduct["_kept_origin"](root) == conduct["_urls"](root)


def test_the_scratch_folder_is_named_by_its_prefix() -> None:
    with layout.scratch() as scratch:
        folder = Path(scratch)
        assert folder.parent == Path.home()
        assert folder.name.startswith(".mf-ship-remote-")


@pytest.mark.slow
def test_a_local_origin_url_is_refused(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _left_unpushed(tmp_path, conduct, monkeypatch)
    # With no URLs kept, the URL's own form is what refuses it.
    layout.kept_file(root).unlink()
    planted, ran = _planted(tmp_path)
    command = str(planted)
    elsewhere = _elsewhere(tmp_path)
    with monkeypatch.context() as patch:
        patch.delenv("MF_SHIP_AGENT")
        for url in (
            str(elsewhere),
            f"file://{elsewhere}",
            "./elsewhere.git",
            f"ext::{command}",
        ):
            _git(root, "remote", "set-url", "origin", url)
            said = _status(conduct, root, capsys, monkeypatch, 1)
            assert "points origin at a local repo" in said
            conductor = conduct["Run"](root, "claude")
            conductor.push_left((0,))
            assert [who for who, _ in conductor.halts] == ["run"]
            conductor.log.path.unlink()
            assert not ran.exists()
    for url in ("https://example.invalid/r.git", "git@example.invalid:r.git"):
        assert conduct["NETWORK_URL"].fullmatch(url)


@pytest.mark.slow
def test_a_tag_alone_starts_one_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))

    def status() -> str:
        return _status(conduct, root, capsys, monkeypatch)

    # No run kept this repo, and it merged no tag to read for: no line, so no run.
    root, _ = _with_origin(tmp_path)
    assert status() == "status: none — no open version"

    # A tag alone: `status` calls nothing, its line starts the run, and that run's own
    # read finds the tag. It keeps the URLs, so no second run starts.
    _released(root, "v0.3.0")
    _git(root, "push", "-q", "origin", "main")
    assert status() == "run · unread — a run reads origin's tags, and keeps its URLs"
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert "refs/tags/v0.3.0" in _git(root, "ls-remote", "--tags", "origin")
    assert status() == "status: none — no open version"


@pytest.mark.slow
def test_a_start_makes_a_missing_tag_and_pushes_it_where_tags_go(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    root, origin = _with_origin(tmp_path)

    def started(tag: str) -> None:
        _released(root, tag)
        _git(root, "push", "-q", "origin", "main")
        _git(root, "tag", "-d", tag)
        assert _run_claude(conduct, root, monkeypatch) == 0
        assert f" · run · sync — made {tag}" in "\n".join(_log(root))
        assert _git(root, "cat-file", "-t", tag) == "tag"

    # A clone that holds a release `origin` took, and not its tag: the start makes it.
    started("v0.1.0")
    assert _git(origin, "tag") == "v0.1.0"
    # tags = false: the start makes it, and it stays local.
    _ship_toml("[push]\ntags = false\n")
    started("v0.2.0")
    assert _git(origin, "tag") == "v0.1.0"


@pytest.mark.slow
def test_status_says_a_machine_pushes_no_tag(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    _released(root, "v0.1.0")

    assert _status(conduct, root, capsys, monkeypatch) == "run · unpushed main v0.1.0"
    _ship_toml("[push]\ntags = false\n")
    assert _status(conduct, root, capsys, monkeypatch) == (
        "run · unpushed main\nrun · tags — this machine pushes none"
    )


@pytest.mark.slow
def test_a_refused_tag_push_halts_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    root, origin = _with_origin(tmp_path)
    # A proxy that refuses a tag push: `origin` takes the branch and no tag.
    hook = origin / "hooks" / "update"
    hook.write_text('#!/bin/sh\ncase "$1" in refs/tags/*) exit 1 ;; esac\nexit 0\n')
    hook.chmod(0o755)
    _released(root, "v0.1.0")

    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _log(root)[-2].endswith(
        " · run · halt — git push origin v0.1.0 failed, exit 1 · cause release"
    )
    assert _git(origin, "rev-parse", "main") == _git(root, "rev-parse", "main")
    # tags = false: no tag, no halt
    _ship_toml("[push]\ntags = false\n")
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert _git(origin, "tag") == ""
    assert not any(" · halt — " in line for line in _log(root))


@pytest.mark.slow
def test_a_diverged_default_halts_at_the_push(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    root, origin = _with_origin(tmp_path)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _released(root, "v0.1.0")
    _commit(other, {"theirs.txt": "x\n"}, "origin moves")
    _git(other, "push", "-q", "origin", "main")
    held = _git(root, "rev-parse", "main")

    assert _run_claude(conduct, root, monkeypatch) == 1
    assert _log(root)[-2].endswith(
        " · run · halt — git push origin main failed, exit 1 · cause release"
    )
    assert _git(root, "rev-parse", "main") == held


@pytest.mark.slow
def test_a_local_default_behind_origin_is_brought_up(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    root, origin = _with_origin(tmp_path)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "origin moves")
    _git(other, "push", "-q", "origin", "main")

    assert _status(conduct, root, capsys, monkeypatch) == (
        "status: none — no open version"
    )
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert _git(root, "rev-parse", "main") == _git(origin, "rev-parse", "main")
    assert (root / "theirs.txt").read_text() == "x\n"
    assert " · run · sync — fast-forwarded main to " in "\n".join(_log(root))


def _origin_judged(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> tuple[dict[str, Any], Path, Callable[..., None]]:
    """Return the conductor, a primary with its `origin` kept, and `halts_on`.

    `halts_on(name, push)` asserts status and a run halt on `name`, pushing nothing.
    """
    conduct = _conduct()
    calls = fake()
    root, _ = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    pushed = _git(root, "rev-parse", "main")

    def halts_on(name: str, push: str = "main") -> None:
        said = (
            f"conduct: halt — main holds {name}, no run's release: a person reads it,"
            f" then git push origin {push}"
        )
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
        assert capsys.readouterr().out.strip() == said
        assert _run_claude(conduct, root, monkeypatch) == 1
        log = conduct["last_log"](root / ".minions" / "runs").read_text()
        assert f" · run · halt — {said} · cause run\n" in log
        assert _git(root, "ls-remote", "origin", "refs/heads/main").split()[0] == pushed
        assert _calls(calls) == []

    return conduct, root, halts_on


@pytest.mark.slow
def test_a_plain_commit_on_main_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    _, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    _commit(root, {"mine.txt": "x\n"}, "a person's commit")
    halts_on(_git(root, "rev-parse", "main")[:7])
    # A worker moves the local remote ref: the base is origin's own head.
    _git(root, "update-ref", "refs/remotes/origin/main", "main")
    halts_on(_git(root, "rev-parse", "main")[:7])


@pytest.mark.slow
def test_a_tagged_side_merge_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    _, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    _git(root, "switch", "-q", "-c", "side")
    _git(root, "commit", "-q", "--allow-empty", "-m", "feat: side")
    _git(root, "tag", "v0.9.0")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'side'", "side")
    halts_on(_git(root, "rev-parse", "main")[:7])


@pytest.mark.slow
def test_a_release_merge_no_run_made_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    _, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    refused = ("v0.7.0", "v0.8.0")
    for tag in refused:
        _git(root, "switch", "-q", "-c", f"release-{tag}", "main")
        _commit(root, {tag: "x\n"}, f"chore(release): {tag}")
        _git(root, "tag", "-a", "-m", tag, tag)
    _git(root, "switch", "-q", "main")
    for tag in refused:
        _git(root, "merge", "-q", "--no-ff", "-m", "a merge", f"release-{tag}")
    halts_on(_git(root, "rev-parse", "main")[:7])


@pytest.mark.slow
def test_a_release_merge_that_adds_a_file_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct, root, _ = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    base = _git(root, "rev-parse", "origin/main").strip()
    _unmerged_release(root, "v0.9.0")
    _git(root, "merge", "-q", "--no-ff", "--no-commit", "release-v0.9.0")
    (root / "mine.txt").write_text("x\n")
    _git(root, "add", "mine.txt")
    _git(root, "commit", "-q", "-m", "Merge branch 'release-v0.9.0'")
    with pytest.raises(conduct["Stop"], match="no run's release"):
        conduct["_foreign_commit"](root, base, "main")


@pytest.mark.parametrize("subject", ["feat: side", "chore(release): v0.8.0"])
@pytest.mark.slow
def test_a_merge_on_a_recorded_head_with_another_subject_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
    subject: str,
) -> None:
    conduct, root, _ = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    base = _git(root, "rev-parse", "origin/main").strip()
    head, _ = _unmerged_release(root, "v0.8.0")
    _git(root, "switch", "-q", "-c", "side", head)
    _git(root, "commit", "-q", "--allow-empty", "-m", subject, "-m", "side")
    _git(root, "tag", "-a", "-m", "v0.9.0", "v0.9.0")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'side'", "side")
    with pytest.raises(conduct["Stop"], match="no run's release"):
        conduct["_foreign_commit"](root, base, "main")


@pytest.mark.slow
def test_a_tip_no_tag_names_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct, root, _ = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    base = _git(root, "rev-parse", "origin/main").strip()
    head, _ = _unmerged_release(root, "v0.9.0")
    _git(root, "tag", "-f", "-a", "-m", "v0.9.0", "v0.9.0", head)
    _git(root, "merge", "-q", "--no-ff", "-m", "a merge", "release-v0.9.0")
    with pytest.raises(conduct["Stop"], match="no run's release"):
        conduct["_foreign_commit"](root, base, "main")


@pytest.mark.slow
def test_an_octopus_with_a_recorded_release_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct, root, _ = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    base = _git(root, "rev-parse", "origin/main").strip()
    head, _ = _unmerged_release(root, "v0.9.0")
    _git(root, "switch", "-q", "-c", "side", head)
    _git(root, "commit", "-q", "--allow-empty", "-m", "side")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "-m", "an octopus", "release-v0.9.0", "side")
    with pytest.raises(conduct["Stop"], match="no run's release"):
        conduct["_foreign_commit"](root, base, "main")


@pytest.mark.slow
def test_a_bare_version_tag_is_not_pushed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    _, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    _git(root, "tag", "v0.45.0")
    halts_on("v0.45.0", "v0.45.0")
    assert _git(root, "ls-remote", "--tags", "origin") == ""


@pytest.mark.slow
def test_a_hand_release_is_the_persons_to_push(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    _, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    _released(root, "v0.3.0", by_hand=True)
    halts_on(_git(root, "rev-parse", "main")[:7])
    assert _git(root, "ls-remote", "--tags", "origin") == ""


@pytest.mark.slow
def test_a_stray_tag_on_a_run_release_halts_until_removed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct, root, halts_on = _origin_judged(tmp_path, monkeypatch, capsys, fake)
    _released(root, "v0.1.0")
    _git(root, "tag", "v0.2.0", "release-v0.1.0")
    halts_on("v0.2.0", "v0.2.0")
    _git(root, "tag", "-d", "v0.2.0")
    assert conduct["_ledger_heads"](root) == {
        _git(root, "rev-parse", "v0.1.0^{commit}^")
    }
    assert _run_claude(conduct, root, monkeypatch) == 0
    on_origin = _git(root, "ls-remote", "origin", "refs/heads/main").split()[0]
    assert on_origin == _git(root, "rev-parse", "main")
    assert "refs/tags/v0.1.0" in _git(root, "ls-remote", "--tags", "origin")
    assert conduct["_ledger_heads"](root) == set()


@pytest.mark.slow
def test_a_secret_in_the_push_range_halts_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    conduct["_keep_origin"](root)
    pushed = _git(root, "ls-remote", "origin")
    # Built from parts so this file never matches the gate's scan.
    key = "gh" + "p_" + "4Fq9Lx2Rm7Tv" + "5Wk8Zn3Yb6Hc" + "1Jd0Sg7Pu2Ea"
    _released(root, "v0.1.0", files={"settings.txt": f"token: {key}\n"})
    leaked = _git(root, "rev-parse", "v0.1.0^{commit}^").strip()

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    said = (
        "conduct: halt — the push range holds a secret: github-pat in settings.txt"
        f" at {leaked[:7]}; nothing pushed"
    )
    assert f" · run · halt — {said} · cause run\n" in log
    assert key not in log
    assert _git(root, "ls-remote", "origin") == pushed
    assert _calls(calls) == []

    # A key that only a merge commit adds, staged while the merge was open, halts too.
    tip = _git(root, "rev-parse", "main")
    _git(root, "switch", "-q", "-c", "side")
    _commit(root, {"side.txt": "x\n"}, "a side commit")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "--no-commit", "side")
    _commit(root, {"merged.txt": f"token: {key}\n"}, "a merge")
    merge = _git(root, "rev-parse", "HEAD")
    assert _git(root, "rev-list", "--count", "--merges", f"{tip}..{merge}") == "1"
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_scan"](root, tip, merge)
    assert str(stopped.value) == (
        "conduct: halt — the push range holds a secret: github-pat in merged.txt"
        f" at {merge[:7]}; nothing pushed"
    )

    # An allow comment a worker writes on the key's line does not hide it.
    tip = _git(root, "rev-parse", "main")
    _commit(root, {"allowed.txt": f"token: {key}  # gitleaks:allow\n"}, "allowed")
    allowed = _git(root, "rev-parse", "HEAD")
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_scan"](root, tip, allowed)
    assert str(stopped.value) == (
        "conduct: halt — the push range holds a secret: github-pat in allowed.txt"
        f" at {allowed[:7]}; nothing pushed"
    )

    # git shows no octopus merge's diff, so a key one adds halts as unreadable.
    tip = _git(root, "rev-parse", "main")
    for side in ("left", "right"):
        _git(root, "switch", "-q", "-c", side, tip)
        _commit(root, {f"{side}.txt": "x\n"}, f"a {side} commit")
    _git(root, "switch", "-q", "main")
    _git(root, "merge", "-q", "--no-ff", "--no-commit", "left", "right")
    _commit(root, {"octopus.txt": f"token: {key}\n"}, "an octopus merge")
    octopus = _git(root, "rev-parse", "HEAD")
    assert _git(root, "rev-list", "--count", "--min-parents=3", f"{tip}..main") == "1"
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_scan"](root, tip, octopus)
    assert str(stopped.value) == (
        "conduct: halt — the push range holds an octopus merge, which the scan cannot"
        f" read: {octopus[:7]}; nothing pushed"
    )

    # An ignore file a worker writes into the primary, the conductor's folder, does not.
    tip = _git(root, "rev-parse", "main")
    _commit(root, {"ignored.txt": f"token: {key}\n"}, "ignored")
    ignored = _git(root, "rev-parse", "HEAD")
    (root / ".gitleaksignore").write_text(f"{ignored}:ignored.txt:github-pat:1\n")
    monkeypatch.chdir(root)
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_scan"](root, tip, ignored)
    assert str(stopped.value) == (
        "conduct: halt — the push range holds a secret: github-pat in ignored.txt"
        f" at {ignored[:7]}; nothing pushed"
    )

    # A scan that fails, or cannot start, halts as a hit does.
    with pytest.raises(conduct["Stop"]) as stopped:
        conduct["_scan"](root, None, "0" * 40)
    assert stopped.value.code == 1
    assert str(stopped.value).startswith("conduct: halt — the secret scan failed: ")
    assert str(stopped.value).endswith("; nothing pushed")
    failing = tmp_path / "failing-scan"
    failing.write_text("#!/bin/sh\necho 'no repo here' >&2\nexit 1\n")
    failing.chmod(0o755)
    for scanner, why in (
        (str(failing), "the secret scan failed: no repo here"),
        (str(tmp_path / "absent"), "the secret scan cannot run: "),
    ):
        conduct["main"].__globals__["SCANNER"] = scanner
        with pytest.raises(conduct["Stop"]) as stopped:
            conduct["_scan"](root, None, leaked)
        assert stopped.value.code == 1
        assert f"conduct: halt — {why}" in str(stopped.value)
        assert str(stopped.value).endswith("; nothing pushed")


def test_a_run_without_betterleaks_stops_at_start(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    conduct["main"].__globals__["SCANNER"] = "betterleaks-absent"

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )

    assert (
        capsys.readouterr().out.strip()
        == "run: cannot run — betterleaks-absent is not on PATH"
    )
    assert _calls(calls) == []
    assert not (root / ".minions" / "runs").exists()


@pytest.mark.slow
def test_a_start_on_linux_writes_the_marks_into_the_exclude(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    conduct["main"].__globals__["SCANNER"] = "betterleaks-absent"
    monkeypatch.setattr(platform, "OS", "linux")
    marks = "".join(f"{mark}\n" for mark in platform.MARKS)
    rest = "".join(f"{mark}\n" for mark in platform.MARKS if mark != ".bashrc")

    def primary(label: str) -> Path:
        """Return a primary with an untracked `.bashrc` and no `info/exclude`."""
        (tmp_path / label).mkdir()
        root = _primary(tmp_path / label)
        (root / ".bashrc").write_text("untracked\n")
        (root / ".git" / "info" / "exclude").unlink()
        return root

    def run(root: Path) -> tuple[int, str]:
        code = _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )
        return code, capsys.readouterr().out.strip()

    for label, before, after in (
        ("absent", None, marks),
        ("one", ".bashrc\n", f".bashrc\n{rest}"),
        ("all", f"# mine\n{marks}", f"# mine\n{marks}"),
        ("unended", "# mine", f"# mine\n{marks}"),
    ):
        root = primary(label)
        exclude = root / ".git" / "info" / "exclude"
        if before is not None:
            exclude.write_text(before)
        code, out = run(root)
        assert code == 2, label
        assert "betterleaks-absent is not on PATH" in out, label
        assert "tree is not clean" not in out, label
        assert exclude.read_text() == after, label

    # A link at `exclude` or at `info` stops the run, and nothing is written through it.
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "exclude").write_text("# theirs\n")
    for label, link, target in (
        ("exclude", ".git/info/exclude", outside / "exclude"),
        ("info", ".git/info", outside),
    ):
        root = primary(f"{label}-link")
        if label == "info":
            (root / link).rmdir()
        (root / link).symlink_to(target)
        code, out = run(root)
        assert code == 2, label
        assert out.startswith("run: cannot run — .git/info/exclude: "), label
        assert (outside / "exclude").read_text() == "# theirs\n", label

    # On macOS nothing is written, and the untracked `.bashrc` stops the run.
    monkeypatch.setattr(platform, "OS", "macos")
    root = primary("macos")
    assert run(root) == (2, "run: cannot run — the primary's tree is not clean")
    assert not (root / ".git" / "info" / "exclude").exists()
    assert _calls(calls) == []


@pytest.mark.slow
def test_a_run_holds_the_machine_awake(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    folder = tmp_path / "caffeinate-bin"
    folder.mkdir()
    argv = tmp_path / "caffeinate-argv.txt"
    tool = folder / "caffeinate"
    tool.write_text(f'#!/bin/sh\necho "$@" >> {shlex.quote(str(argv))}\n')
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)

    assert conduct["_hold_awake"](4242) == "awake: held"
    deadline = time.monotonic() + 10
    while not (argv.is_file() and argv.read_text()) and time.monotonic() < deadline:
        time.sleep(0.05)
    assert argv.read_text() == "-is -w 4242\n"

    monkeypatch.setattr(platform, "CAFFEINATE", "caffeinate-absent")
    assert conduct["_hold_awake"](4242) == "awake: not held — caffeinate not on PATH"
    assert argv.read_text() == "-is -w 4242\n"

    # A run's `start` line ends with the field, after the release, and the run goes on
    # without the tool.
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    kept = Path.home() / layout.KEPT_ORIGINS
    kept.mkdir()
    (kept / "pending").write_text("v9.9.9\n")
    for name, field in (
        ("caffeinate", "awake: held"),
        ("caffeinate-absent", "awake: not held — caffeinate not on PATH"),
    ):
        monkeypatch.setattr(platform, "CAFFEINATE", name)
        conductor = conduct["Run"](root, "claude")
        assert conductor.ship() == 0
        lines = conductor.log.path.read_text().splitlines()[2:]
        assert " · run · start — " in lines[0]
        assert lines[0].endswith(f" · pending v9.9.9 · {field}")
        assert lines[-1].endswith(" · run · done — nothing to ship")


@pytest.mark.slow
def test_a_run_on_linux_holds_nothing_and_says_so(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    folder = tmp_path / "caffeinate-bin"
    folder.mkdir()
    argv = tmp_path / "caffeinate-argv.txt"
    tool = folder / "caffeinate"
    tool.write_text(f'#!/bin/sh\necho "$@" >> {shlex.quote(str(argv))}\n')
    tool.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    monkeypatch.setattr(platform, "OS", "linux")
    field = "awake: not held — no hold on Linux"

    assert conduct["_hold_awake"](4242) == field

    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    kept = Path.home() / layout.KEPT_ORIGINS
    kept.mkdir()
    (kept / "pending").write_text("v9.9.9\n")
    conductor = conduct["Run"](root, "claude")
    assert conductor.ship() == 0
    lines = conductor.log.path.read_text().splitlines()[2:]
    assert " · run · start — " in lines[0]
    assert lines[0].endswith(f" · pending v9.9.9 · {field}")
    assert not argv.exists()


def _run_claude(
    conduct: dict[str, Any], root: Path, monkeypatch: pytest.MonkeyPatch
) -> int:
    return _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)


def _ship_toml(text: str) -> Path:
    """Write `ship.toml` under `$XDG_CONFIG_HOME/minionsfactory/`; return its path."""
    path = Path(os.environ["XDG_CONFIG_HOME"]) / "minionsfactory" / "ship.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_cap_reads_ship_toml() -> None:
    conduct = _conduct()
    assert conduct["_cap"]() is None
    for text in ("", "[other]\nin_flight = 2\n", "[queue]\n", "queue = 3\n"):
        _ship_toml(text)
        assert conduct["_cap"]() is None
    path = _ship_toml("[queue]\nin_flight = 2\n")
    assert conduct["_cap"]() == 2
    for text in ("[queue", "[queue]\nin_flight = [\n"):
        _ship_toml(text)
        with pytest.raises(conduct["Stop"], match=re.escape(str(path))) as stopped:
            conduct["_cap"]()
        assert stopped.value.code == 2
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(conduct["Stop"], match=re.escape(str(path))):
        conduct["_cap"]()
    path.unlink()
    path.mkdir()
    with pytest.raises(conduct["Stop"], match=re.escape(str(path))):
        conduct["_cap"]()
    path.rmdir()
    for value in ("0", "-1", "1.5", '"2"', "true"):
        _ship_toml(f"[queue]\nin_flight = {value}\n")
        with pytest.raises(
            conduct["Stop"],
            match=re.escape(f"{path}: `in_flight` is not a whole number above 0"),
        ) as stopped:
            conduct["_cap"]()
        assert stopped.value.code == 2


def test_ship_toml_is_read_from_its_spelled_path(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("XDG_CONFIG_HOME")
    home = Path.home() / ".config" / "minionsfactory" / "ship.toml"
    home.parent.mkdir(parents=True)
    home.write_text("[queue]\nin_flight = 3\n")
    assert conduct["_ship_file"]() == (home, {"queue": {"in_flight": 3}})
    assert conduct["_cap"]() == 3

    elsewhere = tmp_path / "elsewhere"
    monkeypatch.setenv("XDG_CONFIG_HOME", str(elsewhere))
    path = elsewhere / "minionsfactory" / "ship.toml"
    path.parent.mkdir(parents=True)
    path.write_text("[queue]\nin_flight = 5\n")
    assert conduct["_ship_file"]() == (path, {"queue": {"in_flight": 5}})
    assert conduct["_cap"]() == 5


def _spelled_digest(primary: Path) -> str:
    """Return the name `primary`'s files take in the home folder, spelled by hand."""
    return hashlib.sha256(str(primary.resolve()).encode()).hexdigest()[:16]


@pytest.mark.parametrize("linked", [False, True], ids=["primary", "link"])
def test_a_home_name_is_its_spelled_path(tmp_path: Path, linked: bool) -> None:
    root = tmp_path / "main"
    root.mkdir()
    given = root
    if linked:
        given = tmp_path / "link"
        given.symlink_to(root)
    digest = _spelled_digest(root)
    kept = Path.home() / ".mf-ship-origin"
    assert layout.kept_file(given) == kept / digest
    assert layout.released_dir(given) == kept / f"{digest}.released"
    assert layout.default_file(given) == kept / f"{digest}.default"
    assert layout.pushed_file(given) == kept / f"{digest}.pushed"


def test_the_queue_names_are_their_spelled_paths(tmp_path: Path) -> None:
    conduct = _conduct()
    root = tmp_path / "main"
    root.mkdir()
    queue = Path.home() / ".mf-ship-origin" / f"{_spelled_digest(root)}.queue"
    with conduct["_queue_lock"](root):
        assert (queue / "lock").is_file()
    entry = queue / "supervised" / "0001-a"
    entry.parent.mkdir()
    entry.write_text("abc\n")
    assert mflib.queue.merge_tried(root, "0001-a", "abc")


def test_ship_toml_reads_tags() -> None:
    conduct = _conduct()
    assert conduct["_pushes_tags"]() is True
    for text in ("", "[queue]\nin_flight = 2\n", "[push]\n", "[push]\ntags = true\n"):
        _ship_toml(text)
        assert conduct["_pushes_tags"]() is True
    path = _ship_toml("[push]\ntags = false\n")
    assert conduct["_pushes_tags"]() is False
    for value in ('"false"', "0"):
        _ship_toml(f"[push]\ntags = {value}\n")
        with pytest.raises(
            conduct["Stop"],
            match=re.escape(f"{path}: `tags` is not true or false"),
        ) as stopped:
            conduct["_pushes_tags"]()
        assert stopped.value.code == 2
    path.write_bytes(b"\xff\xfe")
    with pytest.raises(conduct["Stop"], match=re.escape(str(path))) as stopped:
        conduct["_pushes_tags"]()
    assert stopped.value.code == 2


@pytest.mark.slow
def test_cap_file_that_is_bad_stops_the_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _ship_toml("[queue]\nin_flight = 0\n")

    assert _run_claude(conduct, root, monkeypatch) == 2
    assert "ship.toml" in capsys.readouterr().out
    assert not (root / ".minions" / "runs" / "active").exists()
    assert _calls(calls) == []
    _ship_toml('[push]\ntags = "yes"\n')
    assert _run_claude(conduct, root, monkeypatch) == 2
    assert "ship.toml" in capsys.readouterr().out
    assert not (root / ".minions" / "runs" / "active").exists()
    assert _calls(calls) == []


def _held(gate: threading.Event) -> threading.Thread:
    """Start a thread that lives until `gate` is set."""
    thread = threading.Thread(target=gate.wait, daemon=True)
    thread.start()
    return thread


@pytest.mark.slow
def test_cap_counts_only_versions_at_a_station(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _commit(root, {"openspec/changes/archive/0001-s/proposal.md": ""}, "ship 0001-s")
    for change, after in (
        ("0002-live", "0001-s"),
        ("0004-halted", ""),
        ("0005-after", "0009-x"),
    ):
        _version(root, change, "- [ ] 1 — T\n", after=after)
    _queued(conduct, root, "0006-cut", brief, after=("0009-x",))
    _queued(conduct, root, "0007-cut", brief, after=("0001-s",))
    gate = threading.Event()
    dead = threading.Thread(target=bool)
    dead.start()
    dead.join()
    threads = {
        "0002-live": _held(gate),
        "0003-dead": dead,
        "0004-halted": _held(gate),
        "0005-after": _held(gate),
        "0006-cut": _held(gate),
    }
    threads["0008-final"] = _held(gate)
    conductor = conduct["Run"](root, "claude")
    conductor.halts.append(("0004-halted", "a halt"))
    conductor.halts.append(("0008-final", "a halt"))
    conductor.ended.add("0008-final")

    # Each conjunct of a version at a station has a case that only it fails;
    # a live thread a halt names fails none.
    conductor.cap = 2
    assert conductor.in_flight(threads) == 2
    assert not conductor.room(threads)
    conductor.cap = 3
    assert conductor.room(threads)
    threads["0007-cut"] = _held(gate)
    assert conductor.in_flight(threads) == 3
    assert not conductor.room(threads)

    # A halt that names the run counts no thread.
    conductor.halts.append(("run", "a halt"))
    assert conductor.in_flight(threads) == 0
    assert conductor.room(threads)

    # No cap reads nothing.
    def unread(threads: dict[str, threading.Thread]) -> int:
        raise AssertionError("read")

    conductor.cap = None
    conductor.in_flight = unread
    assert conductor.room(threads)
    gate.set()


@pytest.mark.slow
def test_cap_gates_the_poll_and_not_a_request(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0003-a", brief)
    conductor = conduct["Run"](root, "claude")
    conductor.cap = 1
    conductor.seen = set()
    taken: list[str] = []
    conductor.take_cut = lambda change, entry, threads: taken.append(change) or True
    gate = threading.Event()
    threads = {"0002-v": _held(gate)}
    wait = " · run · wait — 0003-a: 1 in flight, cap 1"

    # A full line takes no cut at a poll, reads none, and logs the wait once.
    for _ in range(3):
        assert not conductor.take_requests(threads)
    assert taken == []
    assert "0003-a" not in conductor.seen
    assert conductor.log.path.read_text().count(wait) == 1

    # The poll that finds room takes it.
    gate.set()
    threads["0002-v"].join()
    assert conductor.take_requests(threads)
    assert taken == ["0003-a"]

    # A cut a rejoin request names is taken with the line full; one it leaves waits.
    taken.clear()
    full = threading.Event()
    threads = {"0002-v": _held(full)}
    _queued(conduct, root, "0004-b", brief)
    _queued(conduct, root, "0005-c", brief)
    conductor.seen = {"0003-a"}
    conduct["_request"](root, "0005-c")
    assert conductor.take_requests(threads)
    assert taken == ["0005-c"]
    assert "0005-c" not in conductor.waiting
    assert conductor.waiting["0004-b"] == "1 in flight, cap 1"
    full.set()


def _queued_at_cap(conduct: dict[str, Any], root: Path) -> tuple[Any, list[str]]:
    """Return a run capped at 1 with `0003-a` queued, and the cuts it takes."""
    brief = root.parent / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0003-a", brief)
    conductor = conduct["Run"](root, "claude")
    conductor.cap = 1
    conductor.seen = set()
    taken: list[str] = []
    conductor.take_cut = lambda change, entry, threads: taken.append(change) or True
    return conductor, taken


def test_a_halted_version_keeps_its_slot_while_its_thread_lives(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    conductor, taken = _queued_at_cap(conduct, root)
    rescue = threading.Event()
    threads = {"0002-v": _held(rescue)}
    conductor.halts.append(("0002-v", "a halt"))

    # Its rescue runs in its thread: the cut waits.
    assert not conductor.take_requests(threads)
    assert taken == []
    assert conduct["_cuts"](root)["0003-a"]["waits"] == "1 in flight, cap 1"

    # The halt stands and the thread ends: the slot frees.
    conductor.ended.add("0002-v")
    rescue.set()
    threads["0002-v"].join()
    assert conductor.take_requests(threads)
    assert taken == ["0003-a"]


def test_a_revived_version_finds_no_second_in_flight(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    conductor, taken = _queued_at_cap(conduct, root)
    release = threading.Event()
    threads = {"0002-v": _held(release)}
    conductor.halts.append(("0002-v", "a halt"))
    assert not conductor.take_requests(threads)

    # Its supervisor answers and the version goes on: the cut still waits.
    conductor.halts = [held for held in conductor.halts if held[0] != "0002-v"]
    assert not conductor.take_requests(threads)
    assert taken == []
    assert conductor.in_flight(threads) == 1
    assert conductor.waiting == {"0003-a": "1 in flight, cap 1"}
    release.set()


@pytest.mark.slow
def test_cap_of_one_runs_the_cuts_one_at_a_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # No lower layer reaches `Run.ship()`'s order. Why: 0129-queue-cap design D3.
    conduct = _conduct()
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    calls = fake()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _ship_toml("[queue]\nin_flight = 1\n")
    _queued(conduct, root, "0001-a", brief)
    _queued(conduct, root, "0002-b", brief)

    assert _run_claude(conduct, root, monkeypatch) == 0

    made = _calls(calls)
    assert made.index("release 0001-a") < made.index("cut-change 0002-b")
    waits = [line for line in _log(root) if " · run · wait — " in line]
    assert [line.split(" · run · wait — ")[1] for line in waits] == [
        "0002-b: 1 in flight, cap 1"
    ]


@pytest.mark.slow
def test_cap_close_starts_no_run_for_a_waiting_cut(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    conductor = conduct["Run"](root, "claude")
    assert conductor.handled() is None
    conductor.seen = {"0001-a"}
    conductor.waiting["0002-b"] = "1 in flight, cap 1"
    assert conductor.handled() == {"0001-a", "0002-b"}

    starts: list[tuple[Path, str]] = []

    def start(primary: Path, executor: str) -> int:
        starts.append((primary, executor))
        return 4242

    names["_start_run"] = start

    def ships(*queued: str) -> None:
        def ship(self: object) -> int:
            vars(self)["seen"] = set()
            vars(self)["waiting"]["0001-a"] = "1 in flight, cap 1"
            for change in queued:
                _queued(conduct, root, change, brief)
            return 0

        monkeypatch.setattr(names["Run"], "ship", ship)

    def run() -> str:
        capsys.readouterr()
        assert conduct["run"](root, "claude", False) == 0
        return capsys.readouterr().out

    # A cut left waiting starts no next run; one the run never read starts one.
    ships("0001-a")
    assert "next started" not in run()
    assert starts == []
    ships("0001-a", "0002-b")
    assert run().endswith("run: next started · pid 4242\n")
    assert starts == [(root, "claude")]


def test_cap_writes_the_reason_into_the_entry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0003-a", brief)
    _queued(conduct, root, "0004-b", brief, halt="a halt")
    conductor = conduct["Run"](root, "claude")
    conductor.cap = 1
    gate = threading.Event()
    threads = {"0002-v": _held(gate)}
    written: list[str] = []
    write = mflib.queue.write

    def record(primary: Path, change: str, entry: dict[str, Any]) -> None:
        written.append(change)
        write(primary, change, entry)

    monkeypatch.setattr(mflib.queue, "write", record)

    def waits(change: str) -> str | None:
        return conduct["_cuts"](root)[change].get("waits")

    # The reason is written once, and again when the count changes.
    conductor.wait_cut("0003-a", threads)
    conductor.wait_cut("0003-a", threads)
    assert waits("0003-a") == "1 in flight, cap 1"
    assert written == ["0003-a"]
    threads["0002-w"] = _held(gate)
    conductor.wait_cut("0003-a", threads)
    assert waits("0003-a") == "2 in flight, cap 1"
    assert written == ["0003-a"] * 2

    # A halted entry and a vanished one are left as they are.
    conductor.wait_cut("0004-b", threads)
    assert waits("0004-b") is None
    assert conduct["_cuts"](root)["0004-b"]["halt"] == "a halt"
    conductor.wait_cut("0005-gone", threads)
    assert "0005-gone" not in conduct["_cuts"](root)
    assert written == ["0003-a"] * 2

    # An entry that holds no reason takes no lock and writes nothing.
    def locked(primary: Path) -> None:
        raise AssertionError("locked")

    lock = names["_queue_lock"]
    names["_queue_lock"] = locked
    conductor.unwait("0004-b", conduct["_cuts"](root)["0004-b"])
    assert "0004-b" not in conductor.waiting
    names["_queue_lock"] = lock

    # Taking the cut clears the reason; an entry that has gone stays gone.
    held = conduct["_cuts"](root)["0003-a"]
    conductor.unwait("0003-a", held)
    assert "0003-a" not in conductor.waiting
    kept = {key: value for key, value in held.items() if key != "waits"}
    assert conduct["_cuts"](root)["0003-a"] == kept
    assert written == ["0003-a"] * 3
    (layout.queue_dir(root) / "cuts" / "0003-a").unlink()
    conductor.unwait("0003-a", held)
    assert "0003-a" not in conduct["_cuts"](root)
    assert written == ["0003-a"] * 3
    gate.set()


@pytest.mark.slow
def test_cap_status_and_cut_line(tmp_path: Path, fake: Callable[..., Path]) -> None:
    conduct = _conduct()
    names = conduct["main"].__globals__
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    for change, halt in (("0001-a", None), ("0002-b", None), ("0003-c", "a halt")):
        _queued(conduct, root, change, brief, halt=halt)
    for change in ("0001-a", "0003-c"):
        entry = conduct["_cuts"](root)[change]
        mflib.queue.write(root, change, {**entry, "waits": "1 in flight, cap 1"})

    # A halt shows before a reason.
    assert conduct["status"](root).splitlines() == [
        "0001-a · cut — waits: 1 in flight, cap 1",
        "0002-b · cut",
        "0003-c · cut-halted — a halt",
    ]

    # A cap shows in the line of a cut queued for a live run and for a started one.
    _swap_runner(conduct)
    names["_start_run"] = lambda primary, executor: 4242
    real = tmp_path / "real.md"
    real.write_text(f"# brief\n\n{_items('d', 'e', 'f')}")

    def cut(slug: str) -> str:
        return conduct["cut"](
            root, slug, "minor", f"brief={real}", [], "claude", None, None
        )

    _ship_toml("[queue]\nin_flight = 2\n")
    _claimed(conduct, root)
    assert cut("d") == "cut: queued 0004-d · the live run takes it · cap 2"
    shutil.rmtree(root / ".minions" / "runs" / "active")
    assert cut("e") == "cut: queued 0005-e · run started · pid 4242 · cap 2"
    _ship_toml("")
    assert cut("f") == "cut: queued 0006-f · run started · pid 4242"

    # A bad file refuses the cut before it reserves a number.
    reserved = sorted(os.listdir(root / ".minions" / "cuts"))
    _ship_toml("[queue]\nin_flight = 0\n")
    with pytest.raises(conduct["Stop"], match=r"ship\.toml") as refused:
        cut("f")
    assert refused.value.code == 2
    assert sorted(os.listdir(root / ".minions" / "cuts")) == reserved


def _halts_on_main(
    conduct: dict[str, Any], root: Path, calls: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Assert a run halts on `main`'s head, pushing nothing and starting no worker."""
    listed = _git(root, "ls-remote", "origin")
    name = _git(root, "rev-parse", "main")[:7]
    assert _run_claude(conduct, root, monkeypatch) == 1
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert f" · run · halt — conduct: halt — main holds {name}, no run's" in log
    assert _git(root, "ls-remote", "origin") == listed
    assert _calls(calls) == []


_VIEWS = ("replace", "graft", "shallow")


def _push_then_forge(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    *cases: tuple[str, ...],
) -> None:
    """Push a run's release per case, mutated as it names, then forge one on its head.

    The forged release halts the next run, and the pushed head is retired.
    """
    conduct = _conduct()
    calls = fake()
    root, _ = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    module = conduct["main"].__globals__
    outside = module["_outside"]
    close = module["_close_releases"]
    git_dir = root / ".git"
    for number, mutation in enumerate(cases, start=1):
        tag = f"v0.{number}.0"
        branch = f"refs/heads/release-{tag}"
        _released(root, tag)
        commit = _git(root, "rev-parse", f"{tag}^{{commit}}")
        head = _git(root, "rev-parse", f"{commit}^")

        def push(
            cwd: Path,
            *args: str,
            timeout: int = conduct["GIT_TIMEOUT"],
            keep: bool = False,
            mutation: tuple[str, ...] = mutation,
            tag: str = tag,
            branch: str = branch,
            commit: str = commit,
        ) -> subprocess.CompletedProcess[str]:
            if (
                "failed-push" in mutation
                and args[0] == "push"
                and args[-1].endswith(":refs/heads/main")
            ):
                return subprocess.CompletedProcess(args, 1, "", "rejected")
            done = outside(cwd, *args, timeout=timeout, keep=keep)
            if (
                args[0] == "push"
                and args[-1].endswith(f":refs/tags/{tag}")
                and done.returncode == 0
            ):
                if "delete" in mutation:
                    _git(root, "update-ref", "-d", branch)
                # Each makes the release commit read as a root, its head gone.
                if "replace" in mutation:
                    _git(root, "replace", "--graft", commit)
                if "graft" in mutation:
                    (git_dir / "info").mkdir(exist_ok=True)
                    (git_dir / "info" / "grafts").write_text(f"{commit}\n")
                if "shallow" in mutation:
                    (git_dir / "shallow").write_text(f"{commit}\n")
            return done

        module["_outside"] = push
        if "resume" in mutation:
            # The conductor died after both pushes, before retiring the entry.
            module["_close_releases"] = lambda *_: None
        if "hand-finished" not in mutation:
            code = 1 if "failed-push" in mutation else 0
            assert _run_claude(conduct, root, monkeypatch) == code
        module["_outside"] = outside
        module["_close_releases"] = close
        if "failed-push" in mutation or "hand-finished" in mutation:
            # A person lands a halted run's release or finishes a release by hand.
            _git(root, "push", "-q", "origin", "main", tag)
        assert tag in _git(root, "ls-remote", "--tags", "origin")
        assert conduct["_ledger_heads"](root) == (
            {head}
            if any(
                case in mutation for case in ("resume", "failed-push", "hand-finished")
            )
            else set()
        ), mutation

        forged = f"v9.{number}.0"
        _git(root, "switch", "-q", "-c", "forged", head)
        _git(root, "commit", "-q", "--allow-empty", "-m", f"chore(release): {forged}")
        _git(root, "tag", "-a", "-m", forged, forged)
        _git(root, "switch", "-q", "main")
        _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'forged'", "forged")
        if "failed-push" in mutation or "hand-finished" in mutation:
            # Retirement is only cleanup: a landed head refuses even with it absent.
            module["_close_releases"] = lambda *_: None
            with pytest.raises(conduct["Stop"], match="no run's release"):
                conduct["_unpushed"](root, first_read=True)
            assert conduct["_ledger_heads"](root) == {head}, mutation
            module["_close_releases"] = close
        _halts_on_main(conduct, root, calls, monkeypatch)
        assert conduct["_ledger_heads"](root) == set(), mutation
        _git(root, "reset", "-q", "--hard", "HEAD~1")
        _git(root, "tag", "-d", forged)
        _git(root, "branch", "-D", "forged")
        if "replace" in mutation:
            _git(root, "replace", "-d", commit)
        (git_dir / "info" / "grafts").unlink(missing_ok=True)
        (git_dir / "shallow").unlink(missing_ok=True)


@pytest.mark.slow
def test_a_pushed_release_retires_its_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    _push_then_forge(tmp_path, monkeypatch, fake, ("keep",))


@pytest.mark.slow
def test_a_resumed_push_retires_at_the_next_read(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # The conductor dies after both pushes, before retiring the entry; a concurrent
    # worker deletes its version ref, or rewrites the release commit's history with
    # a replace ref, a graft or `shallow`.
    cases = (("resume",), ("resume", "delete", *_VIEWS))
    _push_then_forge(tmp_path, monkeypatch, fake, *cases)


@pytest.mark.slow
def test_a_release_a_person_landed_refuses_a_forged_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    _push_then_forge(tmp_path, monkeypatch, fake, ("hand-finished",), ("failed-push",))


@pytest.mark.slow
def test_local_history_records_no_forged_release(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _with_origin(tmp_path)
    conduct["_keep_origin"](root)
    git_dir = root / ".git"
    # A landed release merge, whose head the shallow view hides.
    _released(root, "v0.1.0", by_hand=True)
    _git(root, "push", "-q", "origin", "main", "v0.1.0")

    # Local history must not turn an unauthorized release into a recorded one.
    for number, view in enumerate(_VIEWS, start=20):
        tag = f"v9.{number}.0"
        base = _git(root, "rev-parse", "main")
        _released(root, tag, by_hand=True)
        commit = _git(root, "rev-parse", f"{tag}^{{commit}}")
        if view == "shallow":
            # A shallow base hides a ledger head that has already landed.
            head = _git(root, "rev-parse", f"{base}^2^")
            _git(root, "replace", "--graft", commit, head)
            replacement = _git(root, "rev-parse", f"refs/replace/{commit}")
            _git(root, "replace", "-d", commit)
            _git(root, "tag", "-f", tag, replacement)
            _git(root, "reset", "-q", "--hard", base)
            _git(root, "merge", "-q", "--no-ff", "-m", "forged", replacement)
            (git_dir / "shallow").write_text(f"{base}\n")
        else:
            head = _git(
                root, "commit-tree", f"{base}^{{tree}}", "-p", base, "-m", "recorded"
            )
            if view == "replace":
                _git(root, "replace", "--graft", commit, head)
            else:
                (git_dir / "info" / "grafts").write_text(f"{commit} {head}\n")
        conduct["_record_release"](root, "recorded", head)
        listed = _git(root, "ls-remote", "origin")
        with pytest.raises(conduct["Stop"], match="no run's release"):
            conduct["_unpushed"](root, first_read=True)
        assert _git(root, "ls-remote", "origin") == listed
        if view == "replace":
            _git(root, "replace", "-d", commit)
        (git_dir / "info" / "grafts").unlink(missing_ok=True)
        (git_dir / "shallow").unlink(missing_ok=True)
        _git(root, "reset", "-q", "--hard", base)
        _git(root, "tag", "-d", tag)
        layout.released_dir(root).joinpath("recorded").unlink(missing_ok=True)


@pytest.mark.slow
def test_a_forged_release_on_an_older_default_is_not_pushed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root, origin = _with_origin(tmp_path)
    conduct["_keep_origin"](root)

    def run() -> int:
        return _run_claude(conduct, root, monkeypatch)

    # A worker points `origin/HEAD` at an older origin branch and forges a release
    # there, on a head that landed on origin's own default: the push judges `main`.
    older = _git(root, "rev-parse", "main")
    _git(root, "push", "-q", "origin", "main:refs/heads/maintenance")
    _released(root, "v0.30.0")
    head = _git(root, "rev-parse", "v0.30.0^{commit}^")
    _git(root, "push", "-q", "origin", "main", "v0.30.0")
    _git(root, "update-ref", "refs/remotes/origin/maintenance", older)
    _git(
        root,
        "symbolic-ref",
        "refs/remotes/origin/HEAD",
        "refs/remotes/origin/maintenance",
    )
    _git(root, "switch", "-q", "-c", "forged", head)
    _git(root, "commit", "-q", "--allow-empty", "-m", "chore(release): v9.30.0")
    _git(root, "tag", "-a", "-m", "v9.30.0", "v9.30.0")
    _git(root, "switch", "-q", "-c", "maintenance", older)
    _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'forged'", "forged")
    listed = _git(root, "ls-remote", "origin")
    assert run() == 0
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert " · run · push — " not in log
    assert _git(root, "ls-remote", "origin") == listed
    assert _calls(calls) == []
    _git(root, "switch", "-q", "main")
    _git(root, "symbolic-ref", "--delete", "refs/remotes/origin/HEAD")
    _git(root, "branch", "-D", "maintenance", "forged")
    _git(root, "tag", "-d", "v9.30.0")

    # Origin's own HEAD leaves the name the run kept: a run's release is not pushed.
    _released(root, "v0.31.0")
    kept = layout.kept_file(root)
    named = kept.with_name(f"{kept.name}.default")
    _git(origin, "symbolic-ref", "HEAD", "refs/heads/maintenance")
    listed = _git(root, "ls-remote", "origin")
    assert run() == 1
    said = (
        "conduct: halt — origin's HEAD names maintenance, and the run kept main: a"
        f" person decides, then removes ~/.mf-ship-origin/{named.name}"
    )
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert f" · run · halt — {said} · cause run\n" in log
    assert _git(root, "ls-remote", "origin") == listed
    # Twin: a person restores it and removes the kept name; the run keeps it anew.
    _git(origin, "symbolic-ref", "HEAD", "refs/heads/main")
    named.unlink()
    assert run() == 0
    assert "refs/tags/v0.31.0" in _git(root, "ls-remote", "--tags", "origin")
    assert named.read_text() == "main\n"
    assert _calls(calls) == []


@pytest.mark.slow
def test_the_tags_origin_holds_are_made_locally(tmp_path: Path) -> None:
    conduct = _conduct()
    root, origin = _with_origin(tmp_path)

    def make() -> list[str]:
        return conduct["_make_tags"](root, _git(origin, "rev-parse", "main"))

    def release(tag: str) -> str:
        return _git(root, "rev-parse", f"release-{tag}")

    _released(root, "v0.1.0")
    _released(root, "v0.2.0")
    _git(root, "push", "-q", "origin", "main")
    _git(root, "tag", "-d", "v0.1.0")
    assert make() == ["v0.1.0"]
    assert _git(root, "cat-file", "-t", "v0.1.0") == "tag"
    assert _git(root, "tag", "-l", "--format=%(contents)", "v0.1.0") == "v0.1.0"
    assert _git(root, "rev-parse", "v0.1.0^{commit}") == release("v0.1.0")

    # Several missing tags are each made.
    _git(root, "tag", "-d", "v0.1.0", "v0.2.0")
    assert sorted(make()) == ["v0.1.0", "v0.2.0"]
    assert _git(root, "rev-parse", "v0.2.0^{commit}") == release("v0.2.0")

    # A tag that points elsewhere is left.
    _git(root, "tag", "-d", "v0.1.0")
    _git(root, "tag", "v0.1.0", "main~2")
    assert make() == []
    assert _git(root, "rev-parse", "v0.1.0") == _git(root, "rev-parse", "main~2")

    # A release commit only local gets none.
    _released(root, "v0.3.0")
    _git(root, "tag", "-d", "v0.3.0")
    assert make() == []
    _git(root, "push", "-q", "origin", "main")

    # A subject that is not a release's, and a merge with another tree, get none.
    for subject in ("chore(release): v0.4.0-rc", "v0.4.0"):
        _git(root, "switch", "-q", "-c", "odd")
        _git(root, "commit", "-q", "--allow-empty", "-m", subject)
        _git(root, "switch", "-q", "main")
        _git(root, "merge", "-q", "--no-ff", "-m", "Merge branch 'odd'", "odd")
        _git(root, "branch", "-q", "-D", "odd")
    _git(root, "switch", "-q", "-c", "release-v0.5.0")
    _git(root, "commit", "-q", "--allow-empty", "-m", "chore(release): v0.5.0")
    _git(root, "switch", "-q", "main")
    _commit(root, {"other.txt": "x\n"}, "other tree")
    _git(
        root, "merge", "-q", "--no-ff", "-m", "Merge 'release-v0.5.0'", "release-v0.5.0"
    )
    _git(root, "push", "-q", "origin", "main")
    assert make() == ["v0.3.0"]
    assert not _git(root, "tag", "-l", "v0.4.0", "v0.5.0")


def test_tag_of_reads_no_tag_from_a_word(tmp_path: Path) -> None:
    # Why: 0176-subjects design D2; the twin reads the tag of a release subject.
    conduct = _conduct()
    root = _primary(tmp_path)
    _git(root, "switch", "-q", "-c", "0001-todo")
    for subject, tag in (
        ("chore(release): next", None),
        ("chore(release): v0.2.0 and more", None),
        ("chore(release): v0.2.0", "v0.2.0"),
    ):
        _git(root, "commit", "-q", "--allow-empty", "-m", subject)
        assert conduct["_tag_of"](root, "0001-todo") == tag, subject


@pytest.mark.slow
def test_a_start_fetches_and_fast_forwards_the_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    module = conduct["main"].__globals__
    root, origin = _with_origin(tmp_path)
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))

    def start() -> list[str]:
        notes: list[str] = []
        conduct["_unpushed"](root, first_read=True, start=True, notes=notes)
        return notes

    def moved(name: str) -> str:
        _commit(other, {name: "x\n"}, f"origin takes {name}")
        _git(other, "push", "-q", "origin", "main")
        return _git(other, "rev-parse", "main")

    def held(sha: str) -> bool:
        return conduct["_maybe"](root, "cat-file", "-e", sha) is not None

    def main() -> str:
        return _git(root, "rev-parse", "main")

    # Behind, the objects absent: fetched into the primary, then fast-forwarded.
    tip = moved("theirs.txt")
    assert not held(tip)
    assert start() == [f"fetched main {tip[:7]}", f"fast-forwarded main to {tip[:7]}"]
    assert main() == tip
    assert (root / "theirs.txt").read_text() == "x\n"
    assert _git(root, "status", "--porcelain") == ""
    # The tracking ref follows, so integration's guard takes what origin holds.
    assert _git(root, "rev-parse", "refs/remotes/origin/main") == tip
    assert conduct["_foreign_commit"](root, "origin/main", "main") == []

    # Behind, the objects held: fast-forwarded alone.
    tip = moved("held.txt")
    _git(root, "fetch", "-q", "origin")
    assert start() == [f"fast-forwarded main to {tip[:7]}"]
    assert main() == tip

    # Equal: nothing.
    assert start() == []
    assert main() == tip

    # An ignored file the incoming tree tracks: kept, the branch stays, the start stops.
    (root / ".git" / "info" / "exclude").write_text("local.cfg\n")
    (root / "local.cfg").write_text("mine\n")
    tip, before = moved("local.cfg"), main()
    with pytest.raises(conduct["Stop"], match="git merge failed"):
        start()
    assert (root / "local.cfg").read_text() == "mine\n"
    assert main() == before
    (root / "local.cfg").unlink()
    assert start() == [f"fast-forwarded main to {tip[:7]}"]
    assert main() == tip

    # A fetch that fails is a wait, and moves nothing.
    remote = module["_remote"]

    def refused(
        primary: Path,
        *args: str,
        keep: bool = False,
        timeout: int = conduct["GIT_TIMEOUT"],
    ) -> subprocess.CompletedProcess[str]:
        if args[0] == "fetch":
            return subprocess.CompletedProcess(args, 128, "", "fatal: origin is down\n")
        return remote(primary, *args, keep=keep, timeout=timeout)

    down = moved("down.txt")
    monkeypatch.setitem(module, "_remote", refused)
    with pytest.raises(conduct["Unreachable"], match="fatal: origin is down"):
        start()
    assert main() == tip
    assert not held(down)
    monkeypatch.setitem(module, "_remote", remote)
    assert start() == [f"fetched main {down[:7]}", f"fast-forwarded main to {down[:7]}"]

    # Ahead: a release merged here and not pushed. The branch stays.
    _released(root, "v0.1.0")
    ahead = main()
    assert start() == []
    assert main() == ahead

    # Diverged: fetched, and the local branch never moves; no merge is made.
    merges = _git(root, "rev-list", "--merges", "main")
    tip = moved("diverged.txt")
    assert start() == [f"fetched main {tip[:7]}"]
    assert held(tip)
    assert main() == ahead
    assert _git(root, "rev-list", "--merges", "main") == merges
    assert not (root / "diverged.txt").exists()


@pytest.mark.slow
def test_no_worker_pushes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, _ = _shipped_once(tmp_path, conduct, monkeypatch)

    lines = [line.split(" · ", 1)[1] for line in _log(root)]
    # Twin: a home folder that takes the file logs no `unkept`.
    assert not any(line.startswith("run · unkept") for line in lines)
    merged = "0001-todo · finish — release · script merge · exit 0 · "
    finish = next(i for i, line in enumerate(lines) if line.startswith(merged))
    assert lines[finish + 1 :] == [
        "run · push — main",
        "run · push — v0.1.0",
        "0001-todo · check — release · pass",
        f"0001-todo · removed — {root.parent / '0001-todo'}: ignored none",
        "run · done — released v0.1.0",
    ]
    assert _git(root, "rev-parse", "main") in _git(root, "ls-remote", "origin", "main")
    assert "refs/tags/v0.1.0" in _git(root, "ls-remote", "--tags", "origin")
    assert conduct["_ledger_heads"](root) == set()


_PUSH_COMMANDS = (("status",), ("check", "release", "0001-todo"), ("report",))


def _spied(
    conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> list[tuple[str, ...]]:
    """Return the args of each remote call the conductor makes from now on."""
    module = conduct["main"].__globals__
    outside = module["_outside"]
    reached: list[tuple[str, ...]] = []

    def spy(
        primary: Path, *args: str, timeout: int = 60, keep: bool = False
    ) -> subprocess.CompletedProcess[str]:
        reached.append(args)
        return outside(primary, *args, timeout=timeout, keep=keep)

    monkeypatch.setitem(module, "_outside", spy)
    return reached


def _elsewhere(tmp_path: Path) -> Path:
    """Return a bare repo a worker would point `origin` at."""
    elsewhere = tmp_path / "elsewhere.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(elsewhere))
    return elsewhere


def _shipped_once(
    tmp_path: Path, conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path]:
    """Return a primary whose clean run pushed `0001-todo`'s release, and its origin."""
    root, origin = _with_origin(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    assert _run_claude(conduct, root, monkeypatch) == 0
    return root, origin


@pytest.mark.slow
def test_a_worker_repointing_origin_reaches_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    # A worker repoints `origin`, a plain key at a network URL's form: nothing leaves.
    fake("plant-origin")
    root, origin = _with_origin(tmp_path)
    elsewhere = _elsewhere(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    reached = _spied(conduct, monkeypatch)

    assert _run_claude(conduct, root, monkeypatch) == 1

    assert _git(elsewhere, "for-each-ref") == ""
    # The guard before `release.py finish` halts the release whose worker repointed it.
    said = (
        " · 0001-todo · halt — the local git config changed during the run: .git/config"
    )
    lines = _log(root)
    assert any(line.endswith(f"{said} differs · cause other") for line in lines), lines
    assert not any("release · script finish" in line for line in lines)
    # An `ls-remote` leaves no ref there: the URL itself is what would leave.
    assert not any(str(elsewhere) in args for args in reached)
    # With no release merged, `report` has no origin to read: it reaches nothing either.
    for command in _PUSH_COMMANDS:
        code = 0 if command == ("report",) else 1
        assert _main(conduct, root, *command, monkeypatch=monkeypatch) == code, command
    assert not any(str(elsewhere) in args for args in reached)

    # A re-run is no first read: the URLs a run kept stand until a person acts.
    fake()

    def rerun(code: int) -> str:
        assert _run_claude(conduct, root, monkeypatch) == code
        return conduct["last_log"](root / ".minions" / "runs").read_text()

    log = rerun(1)
    assert _git(elsewhere, "for-each-ref") == ""
    assert " · run · halt — conduct: halt — the repo's git config points origin" in log
    assert str(elsewhere) not in log

    _git(root, "remote", "set-url", "origin", str(origin))
    assert " · run · done — " in rerun(0)
    assert _git(root, "rev-parse", "main") in _git(root, "ls-remote", "origin", "main")


def _aside(tmp_path: Path, origin: Path, elsewhere: Path) -> Path:
    """Return a worker's clone of `origin`, its own `origin` pointed `elsewhere`."""
    aside = tmp_path / "aside"
    _git(tmp_path, "clone", "-q", str(origin), str(aside))
    _git(aside, "remote", "set-url", "origin", str(elsewhere))
    return aside


@pytest.mark.slow
def test_a_redirected_git_dir_reaches_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, origin = _shipped_once(tmp_path, conduct, monkeypatch)
    elsewhere = _elsewhere(tmp_path)
    reached = _spied(conduct, monkeypatch)
    # A worker repoints `origin` after a release: `report` halts and reaches nothing.
    _git(root, "remote", "set-url", "origin", str(elsewhere))
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 1
    assert not any(str(elsewhere) in args for args in reached)
    _git(root, "remote", "set-url", "origin", str(origin))
    # A worker redirects git to a repo of its own, which no kept URLs guard.
    aside = _aside(tmp_path, origin, elsewhere)

    def redirected() -> None:
        codes = [
            _main(conduct, root, *command, monkeypatch=monkeypatch)
            for command in _PUSH_COMMANDS
        ]
        assert not any(str(elsewhere) in args for args in reached)
        assert codes == [1, 1, 1]

    commondir = root / ".git" / "commondir"
    commondir.write_text(f"{aside / '.git'}\n")
    redirected()
    commondir.unlink()

    _git(aside, "worktree", "add", "-q", "-b", "forged", str(tmp_path / "forged"))
    moved = root / ".git-moved"
    (root / ".git").rename(moved)
    (root / ".git").symlink_to(aside / ".git")
    redirected()
    (root / ".git").unlink()
    for target in (aside / ".git", aside / ".git" / "worktrees" / "forged"):
        (root / ".git").write_text(f"gitdir: {target}\n")
        redirected()
        (root / ".git").unlink()
    moved.rename(root / ".git")


@pytest.mark.slow
def test_a_repo_inside_a_worktree_reads_only_local(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root, origin = _shipped_once(tmp_path, conduct, monkeypatch)
    elsewhere = _elsewhere(tmp_path)
    reached = _spied(conduct, monkeypatch)
    aside = _aside(tmp_path, origin, elsewhere)

    # A linked worktree stands once a run kept its repo, and not redirected.
    tree = _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    assert _main(conduct, tree, "status", monkeypatch=monkeypatch) == 0
    entry = root / ".git" / "worktrees" / "0002-marks" / "commondir"
    held = entry.read_text()
    entry.write_text(f"{aside / '.git'}\n")
    assert _main(conduct, tree, "status", monkeypatch=monkeypatch) == 1
    assert not any(str(elsewhere) in args for args in reached)
    entry.write_text(held)

    # A repo a worker puts inside that worktree makes it the primary, and no run kept
    # that folder: each reads what is local, and calls nothing.
    inside = tree / ".x"
    _git(tmp_path, "clone", "-q", "--bare", str(origin), str(inside))
    _git(inside, "remote", "set-url", "origin", str(elsewhere))
    _git(inside, "update-ref", "refs/remotes/origin/main", "main")
    _git(inside, "update-ref", "refs/heads/0001-todo", "v0.1.0^{commit}")
    (tree / ".minions" / "runs").mkdir(parents=True)
    (tree / ".minions" / "runs" / "20261101-100000.md").write_text(
        "10:00:00 · 0001-todo · finish — release · exit 0 · 1s\n"
    )

    def unkept() -> None:
        capsys.readouterr()
        codes = [
            _main(conduct, tree, *command, monkeypatch=monkeypatch)
            for command in _PUSH_COMMANDS
        ]
        said = capsys.readouterr().out
        assert not any(str(elsewhere) in args for args in reached)
        assert codes == [0, 1, 0]
        assert said.startswith("run · unread — ")
        assert "check: release · fail — v0.1.0 is not on origin\n" in said
        assert " · not pushed · " in said

    entry.write_text(f"{inside}\n")
    unkept()
    entry.write_text(held)

    link = (tree / ".git").read_text()
    (tree / ".git").write_text(f"gitdir: {inside}\n")
    unkept()
    (tree / ".git").unlink()
    inside.rename(tree / ".git")
    _git(tree, "config", "core.bare", "false")
    unkept()
    shutil.rmtree(tree / ".git")
    (tree / ".git").write_text(link)


@pytest.mark.slow
def test_the_kept_urls_stand_past_a_repoint(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, origin = _shipped_once(tmp_path, conduct, monkeypatch)
    elsewhere = _elsewhere(tmp_path)
    reached = _spied(conduct, monkeypatch)
    tree = _version(root, "0002-marks", "- [ ] 1 — Marks\n")

    _git(root, "remote", "set-url", "origin", str(elsewhere))
    conductor = conduct["Run"](root, "claude")
    assert conductor.pushes == [str(origin)]
    conductor.log.path.unlink()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
    kept = layout.kept_file(root)
    assert kept.parent == Path.home() / ".mf-ship-origin"
    assert kept.stat().st_mode & 0o777 == 0o600
    kept.unlink()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
    assert not any(str(elsewhere) in args for args in reached)
    assert _main(conduct, tree, "status", monkeypatch=monkeypatch) == 1


@pytest.mark.slow
def test_a_refused_home_folder_still_pushes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    # Where the home folder refuses the file, a run still reads its own `origin`.
    root, _ = _with_origin(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    # The refusal is the file system's at the kept origin's write alone: a whole
    # refused home halts the run on its queue, before any keep.
    write = mflib.statefile.write
    name = layout.kept_file(root).name

    def refused(
        path: Path,
        text: str,
        *,
        refuse_link: bool = False,
        folder: int | None = None,
        mode: int = 0o644,
    ) -> None:
        if path.name == name:
            raise mflib.statefile.WriteFailed(
                "create", PermissionError(13, "Permission denied")
            )
        write(path, text, refuse_link=refuse_link, folder=folder, mode=mode)

    monkeypatch.setattr(mflib.statefile, "write", refused)
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert conduct["_kept_origin"](root) is None
    refusal = " · run · unkept — Permission denied"
    assert sum(line.endswith(refusal) for line in _log(root)) == 1
    assert "refs/tags/v0.1.0" in _git(root, "ls-remote", "--tags", "origin")


def test_a_planted_promisor_halts(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    # A worker plants a promisor and deletes a blob: git reads the blob from no URL,
    # and the key halts where any off-list key does.
    root = _primary(tmp_path)
    holder = tmp_path / "holder.git"
    _git(tmp_path, "clone", "-q", "--bare", str(root), str(holder))
    _git(root, "config", "remote.x.url", str(holder))
    _git(root, "config", "remote.x.promisor", "true")
    blob = _git(root, "rev-parse", "HEAD:AGENTS.md").strip()
    (root / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    assert conduct["_show"](root, "HEAD", "AGENTS.md") is None
    capsys.readouterr()
    assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
    assert "remote.x.promisor" in capsys.readouterr().out


def _with_origin(tmp_path: Path) -> tuple[Path, Path]:
    """Return a primary, its `origin` a bare repo holding its `main`, and that repo."""
    root = _primary(tmp_path)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    return root, origin


@pytest.mark.slow
def test_anchor_seeds_the_offline_base(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("HOME", str(tmp_path / "operator-home"))
    (tmp_path / "operator-home").mkdir()
    root = _primary(tmp_path)

    def anchor(code: int, *args: str) -> str:
        capsys.readouterr()
        assert _main(conduct, root, "anchor", *args, monkeypatch=monkeypatch) == code
        return capsys.readouterr().out.strip()

    assert anchor(2) == "anchor: cannot run — origin/main is missing"
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    assert anchor(2) == "anchor: cannot run — origin/main is no release merge"
    _released(root, "v0.1.0")
    _git(root, "push", "-q", "origin", "main")
    tracked = _git(root, "rev-parse", "origin/main").strip()
    off = _git(root, "commit-tree", "-p", "main", "-m", "off", "main^{tree}").strip()
    _git(root, "update-ref", "refs/remotes/origin/main", off)
    assert anchor(2) == "anchor: cannot run — origin/main is not on main"
    _git(root, "update-ref", "refs/remotes/origin/main", tracked)

    active = root / ".minions" / "runs" / "active"
    active.mkdir(parents=True)
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text("Mon Nov  3 10:00:00 2026")
    assert anchor(2) == (
        "anchor: cannot run — a run is live: .minions/runs/active exists"
    )
    shutil.rmtree(active)

    # The person sees the sha and subject, and names the sha they checked.
    assert anchor(1) == (
        f"anchor: check {tracked} · Merge branch 'release-v0.1.0' against origin's"
        f" main, then run conduct.py anchor --yes {tracked}"
    )
    assert anchor(2, "--yes", off) == (
        f"anchor: cannot run — origin/main is {tracked}, not {off}"
    )
    assert conduct["_offline_base"](root) is None
    assert anchor(0, "--yes", tracked) == (
        f"anchor: {tracked} · Merge branch 'release-v0.1.0'"
    )
    assert conduct["_offline_base"](root) == tracked
    assert layout.pushed_file(root).stat().st_mode & 0o777 == 0o600
    name = layout.pushed_file(root).name
    assert anchor(2) == (
        f"anchor: cannot run — an offline base stands: ~/.mf-ship-origin/{name}"
    )


def _offline_retries(
    tmp_path: Path, conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path, Callable[..., list[str]]]:
    """Return a primary, its `origin`, and a run returning its log lines.

    The run tries `origin` with no wait between tries.
    """
    module = conduct["main"].__globals__
    monkeypatch.setitem(module, "RETRIES", (0, 0, 0))
    monkeypatch.setitem(module, "PUSH_RETRIES", (0, 0))
    root, origin = _with_origin(tmp_path)

    def run(code: int = 1) -> list[str]:
        assert _run_claude(conduct, root, monkeypatch) == code
        log = conduct["last_log"](root / ".minions" / "runs")
        return [line.split(" · ", 1)[1] for line in log.read_text().splitlines()[2:]]

    return root, origin, run


def _origin_down(
    tmp_path: Path, conduct: dict[str, Any], monkeypatch: pytest.MonkeyPatch
) -> tuple[Path, Path, Callable[..., list[str]]]:
    """Return a primary, the path its `origin` moved to, and a run.

    The primary holds `0001-todo` and its dependent `0002-marks`.
    """
    root, origin, run = _offline_retries(tmp_path, conduct, monkeypatch)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n", after="0001-todo")
    away = tmp_path / "origin.away"
    origin.rename(away)
    return root, away, run


def _waits(lines: list[str]) -> list[str]:
    return [line for line in lines if line.startswith("run · push — waiting: ")]


@pytest.mark.slow
def test_a_run_with_no_offline_base_halts_when_origin_is_down(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    _, _, run = _origin_down(tmp_path, conduct, monkeypatch)

    # No offline base: three tries, then the run halts before any worker.
    lines = run()
    assert lines[0].endswith(" · origin: unreachable — pushes wait")
    assert lines[1:4] == _waits(lines)
    assert lines[4:] == [
        "run · halt — conduct: halt — cannot read origin, and no offline base: a"
        " person runs conduct.py anchor · cause run",
        "run · halt — halted run · blocked none · released none",
    ]
    assert _calls(calls) == []


@pytest.mark.slow
def test_a_commit_past_the_offline_base_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root, _, run = _origin_down(tmp_path, conduct, monkeypatch)

    # Past the offline base, a commit no release explains halts the run.
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())
    _commit(root, {"mine.txt": "x\n"}, "a person's commit")
    mine = _git(root, "rev-parse", "--short=7", "main").strip()
    assert run()[4] == (
        f"run · halt — conduct: halt — main holds {mine}, no run's release: a person"
        " reads it, then git push origin main · cause run"
    )
    assert _calls(calls) == []


@pytest.mark.slow
def test_a_run_goes_on_while_origin_is_down(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root, away, run = _origin_down(tmp_path, conduct, monkeypatch)
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())

    # A release made offline passes as released locally; its dependent merges it.
    held = _git(away, "rev-parse", "main")
    lines = run(0)
    seen = _calls(calls)
    assert seen[0] == "probe"
    assert set(seen[1:]) == {
        f"{station} {change}{clause}"
        for station, clause in (
            ("build", ""),
            ("build", " with phase=close"),
            ("converge-adversarial-r1", ""),
            ("converge-conformance-r1", ""),
            ("release", ""),
        )
        for change in ("0001-todo", "0002-marks")
    }
    assert len(seen) == 11
    assert seen.index("build 0001-todo") < seen.index("build 0002-marks")
    assert seen.index("release 0001-todo") < seen.index(
        "converge-conformance-r1 0002-marks"
    )
    for change in ("0001-todo", "0002-marks"):
        assert f"{change} · check — release · pass" in lines
        assert not (root.parent / change).exists()
    assert lines[0].endswith(" · origin: unreachable — pushes wait")
    assert lines[1:4] == _waits(lines)[:3]
    for tag in ("v0.1.0", "v0.2.0"):
        assert f"run · push — waiting: {tag} released locally" in lines
    assert lines[-2:] == [
        _waits(lines)[-1],
        "run · done — released v0.1.0 v0.2.0 · unpushed main v0.1.0 v0.2.0",
    ]
    capsys.readouterr()
    assert _main(conduct, root, "report", monkeypatch=monkeypatch) == 0
    report = capsys.readouterr().out.splitlines()
    said = [line.replace("push — waiting: ", "waited ") for line in _waits(lines)]
    assert report[: len(said)] == said
    assert report[len(said)].startswith("0001-todo · v0.1.0 · ")
    archived = "0002-marks:openspec/changes/archive/0001-todo"
    assert _git(root, "cat-file", "-t", archived) == "tree"
    assert _git(root, "tag", "--merged", "main").split() == ["v0.1.0", "v0.2.0"]
    assert _git(away, "rev-parse", "main") == held
    assert _git(away, "tag", "-l") == ""
    assert len(conduct["_ledger_heads"](root)) == 2


@pytest.mark.slow
def test_a_failed_read_after_a_push_is_tried_once_more(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, _, run = _offline_retries(tmp_path, conduct, monkeypatch)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    module = conduct["main"].__globals__
    check, reads = module["check"], []

    def flaky(*args: object, **kwargs: object) -> str | None:
        if args[1] == "release":
            reads.append(args)
            if len(reads) == 1:
                raise conduct["Unreachable"](1, "fatal: origin is down")
        return check(*args, **kwargs)

    monkeypatch.setitem(module, "check", flaky)

    lines = run(0)

    assert len(reads) == 2
    assert lines.count("run · push — waiting: fatal: origin is down") == 1
    assert not any("released locally" in line for line in lines)
    assert not any("origin: unreachable" in line for line in lines)
    assert "0001-todo · check — release · pass" in lines


@pytest.mark.slow
def test_a_local_release_is_pushed_when_origin_returns(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, origin, run = _offline_retries(tmp_path, conduct, monkeypatch)
    held = _git(root, "rev-parse", "main").strip()
    conduct["_keep_base"](root, held)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    away = tmp_path / "origin.away"

    origin.rename(away)
    assert run(0)[-1] == "run · done — released v0.1.0 · unpushed main v0.1.0"
    away.rename(origin)

    # Origin's main moved meanwhile: the push is refused, and nothing lands.
    other = tmp_path / "other"
    _git(tmp_path, "clone", "-q", str(origin), str(other))
    _commit(other, {"theirs.txt": "x\n"}, "origin moves")
    _git(other, "push", "-q", "origin", "main")
    _git(root, "fetch", "-q", "origin")
    assert (
        run(1)[-2] == "run · halt — git push origin main failed, exit 1 · cause release"
    )
    assert _git(root, "ls-remote", "--tags", "origin") == ""
    assert conduct["_offline_base"](root) == _git(other, "rev-parse", "main").strip()
    _git(other, "push", "-q", "-f", "origin", f"{held}:refs/heads/main")

    assert run(0)[1:] == [
        "run · push — main",
        "run · push — v0.1.0",
        "run · done — nothing to ship",
    ]
    main = _git(root, "rev-parse", "main").strip()
    assert main in _git(root, "ls-remote", "origin", "refs/heads/main")
    assert "refs/tags/v0.1.0" in _git(root, "ls-remote", "--tags", "origin")
    assert conduct["_offline_base"](root) == main
    assert conduct["_ledger_heads"](root) == set()


@pytest.mark.slow
def test_a_push_that_lands_before_origin_flaps_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    module = conduct["main"].__globals__
    root, origin, run = _offline_retries(tmp_path, conduct, monkeypatch)
    away = tmp_path / "origin.away"
    _released(root, "v0.1.0")
    _git(root, "push", "-q", "origin", "main", "v0.1.0")
    conduct["_keep_base"](root, _git(root, "rev-parse", "main").strip())

    # Origin flaps: the release's push lands, and the check's read of the tag fails.
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    left = module["Run"].push_left

    def flap(self: object, tries: tuple[int, ...]) -> bool:
        pushed: bool = left(self, tries)
        if tries == module["PUSH_RETRIES"]:
            origin.rename(away)
        return pushed

    monkeypatch.setattr(module["Run"], "push_left", flap)
    lines = run(0)
    assert "0002-marks · check — release · pass" in lines
    assert "run · push — waiting: v0.2.0 released locally" in lines
    assert lines[-1] == "run · done — released v0.2.0"
    assert "refs/tags/v0.2.0" in _git(away, "ls-remote", "--tags", str(away))


@pytest.mark.slow
def test_a_release_with_tags_false_lands_without_its_tag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root, origin, run = _offline_retries(tmp_path, conduct, monkeypatch)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _ship_toml("[push]\ntags = false\n")

    assert "0001-todo · check — release · pass" in run(0)
    assert _git(origin, "rev-parse", "main") == _git(root, "rev-parse", "main")
    assert _git(origin, "tag") == ""
    assert _git(root, "tag", "--list", "v0.1.0").strip() == "v0.1.0"
    assert not (root.parent / "0001-todo").exists()


@pytest.mark.slow
def test_the_remote_calls_carry_the_ssh_options(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "operator.gitconfig"))
    monkeypatch.delenv("GIT_SSH_COMMAND", raising=False)
    monkeypatch.delenv("GIT_SSH", raising=False)
    root = _primary(tmp_path)
    folder = tmp_path / "ssh-bin"
    folder.mkdir()
    said = tmp_path / "ssh-calls.txt"
    ssh = folder / "ssh"
    ssh.write_text(f'#!/bin/sh\necho "$*" >> {shlex.quote(str(said))}\nexit 255\n')
    ssh.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)

    def reached() -> str:
        said.unlink(missing_ok=True)
        url = "ssh://example.invalid/r.git"
        assert conduct["_outside"](root, "ls-remote", "--", url).returncode != 0
        return said.read_text()

    assert "-o ConnectTimeout=15 -o BatchMode=yes" in reached()
    # Twin: the operator's own ssh command stands.
    monkeypatch.setenv("GIT_SSH_COMMAND", "ssh -o Operator=yes")
    assert "Operator=yes" in reached()
    assert "BatchMode" not in reached()
    monkeypatch.delenv("GIT_SSH_COMMAND")
    _git(root, "config", "--global", "core.sshCommand", "ssh -o Global=yes")
    assert "Global=yes" in reached()
    assert "BatchMode" not in reached()
    # Twin: one a file the global config includes sets stands too.
    _git(root, "config", "--global", "--unset", "core.sshCommand")
    included = tmp_path / "included.gitconfig"
    included.write_text("[core]\n\tsshCommand = ssh -o Included=yes\n")
    _git(root, "config", "--global", "include.path", str(included))
    assert "Included=yes" in reached()
    assert "BatchMode" not in reached()


@pytest.mark.slow
def test_the_plan_is_read_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("plant-network", "plant-executor")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    started: list[tuple[object, ...]] = []
    argv = conduct["argv"]

    def spy(*args: object, **_: object) -> list[str]:
        started.append(args)
        return argv(*args)

    conduct["main"].__globals__["argv"] = spy
    workers = root / ".minions" / "changes" / "0001-todo" / "models.toml"
    workers.parent.mkdir(parents=True, exist_ok=True)
    workers.write_text(
        '[converge.conformance]\nmodel = "claude-opus-5-5"\neffort = "high"\n'
        '[converge.fix]\nmodel = "claude-sonnet-5-5"\neffort = "high"\n'
    )

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
    ]
    # The plan's model and effort start the worker; its prompt names neither.
    [conformance] = [
        args for args in started if str(args[1]).startswith("role: conformance\n")
    ]
    assert conformance[3:5] == ("claude-opus-5-5", "high")
    assert "claude-opus-5-5" not in str(conformance[1])
    assert any(
        line.endswith(
            " · 0001-todo · halt — conduct: halt — changes/0001-todo/models.toml"
            " changed during the run · cause other"
        )
        for line in _log(root)
    )

    # A request takes back no version whose models file left the run's plan: the plan
    # stays as read, and the halt stands. Why: 0063-rejoin design D2.
    conductor = conduct["Run"](root, "claude")
    conductor.take = lambda *args: None
    conductor.read_plan([conduct["find_version"](root, "0001-todo")])
    read = dict(conductor.plan)
    table = root / ".minions" / "changes" / "0001-todo" / "models.toml"
    table.write_text('[converge]\nexecutor = "codex"\n')
    changed = "conduct: halt — changes/0001-todo/models.toml changed during the run"
    conductor.halt("0001-todo", changed)
    request = layout.queue_dir(root) / "rejoin" / "0001-todo"
    request.parent.mkdir(parents=True, exist_ok=True)
    request.touch()
    assert not conductor.take_requests({})
    last = conductor.log.path.read_text().splitlines()[-1]
    assert last.endswith(
        " · run · rejoin — 0001-todo: still halted — changes/0001-todo/models.toml"
        " changed during the run"
    )
    assert conductor.plan == read and conductor.stopped("0001-todo")

    # A rejoin of a planned version compares its models file and reads no plan again.
    # Why: 0071-ship-fixes design D4.
    again = conduct["Run"](root, "claude")
    again.take = lambda *args: None
    again.read_plan([conduct["find_version"](root, "0001-todo")])
    again.probed |= {"claude", "codex"}
    reads: list[object] = []
    again.read_plan = reads.append
    request.touch()
    assert again.take_requests({})
    assert reads == []
    assert (
        again.log.path.read_text()
        .splitlines()[-1]
        .endswith(" · run · rejoin — 0001-todo: release")
    )

    # A blocked version's poll that cannot list the versions skips, raising nothing.
    def unlisted(primary: Path) -> list[object]:
        raise conduct["Stop"](2, "conduct: cannot run — git failed")

    again.blocked.append("0002-none")
    listing = conduct["main"].__globals__["open_versions"]
    conduct["main"].__globals__["open_versions"] = unlisted
    again._unblock({})
    conduct["main"].__globals__["open_versions"] = listing
    assert (
        again.log.path.read_text()
        .splitlines()[-1]
        .endswith(" · run · rejoin — skipped — conduct: cannot run — git failed")
    )

    # A take-back that fails halts its version and raises nothing.
    version = conduct["find_version"](root, "0001-todo")
    for raised, said in (
        (conduct["Stop"](1, "conduct: halt — stopped"), "conduct: halt — stopped"),
        (ValueError("broken"), "conduct.py failed: broken"),
    ):

        def failing(*args: object, raised: Exception = raised) -> bool:
            raise raised

        again.take_back = failing
        assert not again.take_back_safely(version, {})
        assert again.halts[-1] == ("0001-todo", said)

    # A worker table is planned as a station is: a changed model halts its version.
    fresh = conduct["Run"](root, "claude")
    workers.write_text('[converge.fix]\nmodel = "a"\n')
    fresh.read_plan([version])
    workers.write_text('[converge.fix]\nmodel = "b"\n')
    with pytest.raises(conduct["Stop"], match="changed during the run"):
        fresh.planned_models("0001-todo", "converge.fix")

    def domains(*args: object) -> list[str]:
        command = argv(*args)
        settings = json.loads(command[command.index("--settings") + 1])
        return settings["sandbox"]["network"]["allowedDomains"]

    monkeypatch.delenv("MF_SHIP_AGENT")
    assert "later.example" not in domains(*started[-1])
    assert "later.example" in domains(*started[-1][:6])

    fake()
    calls.unlink()
    agents = _WORKTREES + "- **Ship network:** `*.example`\n"
    _commit(root, {"AGENTS.md": agents}, "a wildcard")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == []
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert " · run · halt — conduct: halt — AGENTS.md: Ship network '*.example'" in log

    # A repo that still declares the removed line halts the run, any value.
    _commit(root, {"AGENTS.md": _WORKTREES + "- **Ship loopback:** yes\n"}, "loopback")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == []
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert (
        " · run · halt — conduct: halt — AGENTS.md: Ship loopback: was removed"
        " (change 0056-loopback-removal): delete the line"
    ) in log


@pytest.mark.slow
def test_a_commit_during_a_run_halts_before_integrate(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("person-commits")
    root = _primary(tmp_path)
    origin = tmp_path / "origin.git"
    _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(origin))
    _git(root, "remote", "add", "origin", str(origin))
    _git(root, "push", "-q", "origin", "main")
    pushed = _git(root, "rev-parse", "main")
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert "converge-conformance-r1 0001-todo" in _calls(calls)
    assert "integrate 0001-todo" not in _calls(calls)
    commit = _git(root, "rev-parse", "main")[:7]
    said = (
        f" · 0001-todo · halt — conduct: halt — main holds {commit}, no run's release:"
        " a person reads it, then git push origin main · cause other"
    )
    assert any(line.endswith(said) for line in _log(root))
    assert pushed in _git(root, "ls-remote", "origin", "refs/heads/main")


def test_a_mixed_key_list_gets_no_lfs_remedy(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _git(root, "config", "lfs.repositoryformatversion", "0")
    for key in ("core.sshCommand", "lfs.probe"):
        _git(root, "config", key, "planted")
        with pytest.raises(conduct["Stop"], match=key.lower()) as held:
            conduct["_refuse_config_commands"](root)
        assert str(held.value).endswith("move it to the global config or remove it")
        _git(root, "config", "--unset", key)
    # LFS's own key, naming a program LFS never wrote.
    _git(root, "config", "--unset", "lfs.repositoryformatversion")
    _git(root, "config", "filter.lfs.clean", "./planted.sh %f")
    with pytest.raises(conduct["Stop"], match=r"filter\.lfs\.clean") as held:
        conduct["_refuse_config_commands"](root)
    assert str(held.value).endswith("move it to the global config or remove it")


def test_a_program_key_in_a_worktree_config_halts(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    config = root / ".git" / "worktrees" / "0001-todo" / "config.worktree"
    held = conduct["_config_held"]
    assert held(root) == [] and held(tree) == []
    # Git reads the file only under `extensions.worktreeConfig`; the guard reads it
    # either way, from the primary and from the tree.
    config.write_text("[core]\n\tsshCommand = planted\n[user]\n\tname = kept\n")
    assert "core.sshcommand" not in _git(root, "config", "--list", "--name-only")
    assert held(root) == ["core.sshcommand"] and held(tree) == ["core.sshcommand"]
    with pytest.raises(conduct["Stop"], match=r"core\.sshcommand") as stop:
        conduct["_refuse_config_commands"](root)
    assert str(stop.value).endswith("move it to the global config or remove it")
    # Twin: plain keys alone, an empty file and no file hold none.
    config.write_text("[user]\n\tname = kept\n")
    assert held(root) == []
    config.write_text("")
    assert held(root) == []
    config.unlink()
    assert held(root) == []
    # A link at the file is read through nothing, and a folder in its place holds none.
    target = tmp_path / "planted.config"
    target.write_text("[core]\n\tsshCommand = planted\n")
    config.symlink_to(target)
    assert held(root) == []
    config.unlink()
    config.mkdir()
    assert held(root) == []
    config.rmdir()
    # Outside a repository there is no common directory and no worktree file.
    outside = tmp_path / "outside"
    outside.mkdir()
    assert held(outside) == []


@pytest.mark.slow
def test_no_hook_runs_in_a_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    marker = tmp_path / "hook-ran"
    tooling = tmp_path / "tooling"
    for folder in (root / ".git" / "hooks", tooling):
        folder.mkdir(exist_ok=True)
        hook = folder / "pre-commit"
        hook.write_text(f"#!/bin/sh\ntouch {shlex.quote(str(marker))}\n")
        hook.chmod(0o755)
    monkeypatch.delenv("MF_SHIP_AGENT")
    _clear_uv_and_pip(monkeypatch)
    size = len(conduct["HOOKS_OFF"])

    def commit(extra: dict[str, str]) -> None:
        subprocess.run(
            ["git", *_IDENTITY, "commit", "-q", "--allow-empty", "-m", "worker"],
            cwd=root,
            env={**os.environ, **extra},
            check=True,
        )

    def fires(extra: dict[str, str]) -> bool:
        marker.unlink(missing_ok=True)
        commit(extra)
        return marker.exists()

    repo = (root, root / ".git")
    for executor in conduct["EXECUTORS"]:
        command = conduct["argv"](executor, "Do it.", root, None, None, repo)
        assert command[:3] == ["env", "-u", "VIRTUAL_ENV"]
        pairs = dict(arg.split("=", 1) for arg in command[3 : size + 3])
        assert not fires(pairs)
        assert fires({})

    _git(root, "config", "core.hooksPath", str(tooling))
    conduct["_refuse_config_commands"](root)
    assert not fires(pairs)
    assert fires({})

    _git(root, "config", "lfs.repositoryformatversion", "0")
    with pytest.raises(conduct["Stop"], match=r"lfs\.repositoryformatversion") as held:
        conduct["_refuse_config_commands"](root)
    assert "a run cannot upload LFS objects" in str(held.value)
    assert "remove it" not in str(held.value)
    _git(root, "config", "--unset", "lfs.repositoryformatversion")
    _git(root, "config", "filter.lfs.clean", "git-lfs clean -- %f")
    with pytest.raises(conduct["Stop"], match=r"filter\.lfs\.clean.*cannot upload LFS"):
        conduct["_refuse_config_commands"](root)


@pytest.mark.slow
def test_stop_ends_a_live_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    runs = root / ".minions" / "runs"
    active = runs / "active"
    runs.mkdir(parents=True)

    def stop() -> str:
        capsys.readouterr()
        assert _main(conduct, root, "stop", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip()

    assert stop() == "stop: none — no run is live"

    active.mkdir()
    (active / "start").write_text(_lstart(1))
    signalled: list[tuple[int, int]] = []
    with monkeypatch.context() as patch:
        # On a stop with no guard, -1 would reach every process the operator owns.
        patch.setattr(os, "kill", lambda pid, sig: signalled.append((pid, sig)))
        for pid in ("-1", "0", "1"):
            (active / "pid").write_text(pid)
            assert stop() == "stop: none — no run is live"
    assert signalled == []
    shutil.rmtree(active)

    log = runs / "20261101-120000.md"
    opening = (
        "# Ship run 20261101-120000\n\n"
        "10:00:00 · run · start — executor claude\n"
        "10:00:01 · 0001-todo · spawn — build · model default\n"
    )
    log.write_text(opening)
    executor = tmp_path / "claude"
    conductor = subprocess.Popen(["sleep", "60"], start_new_session=True)
    worker = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(worker.pid, str(executor), _GROUP_START)
    active.mkdir()
    (active / "pid").write_text(str(conductor.pid))
    (active / str(worker.pid)).write_text(_lstart(worker.pid))

    (active / "start").write_text("Thu Jan  1 00:00:00 1970\n")
    assert stop() == "stop: none — no run is live"
    assert (conductor.poll(), worker.poll()) == (None, None)
    assert (active / "pid").is_file()

    (active / "start").write_text(_lstart(conductor.pid))
    no_ps = _no_ps(tmp_path)
    with monkeypatch.context() as patch:
        patch.setenv("PATH", no_ps, prepend=os.pathsep)
        for command in (("status",), ("stop",), ("run", "--executor", "claude")):
            capsys.readouterr()
            assert _main(conduct, root, *command, monkeypatch=patch) == 2
            assert f"ps cannot read pid {conductor.pid}" in capsys.readouterr().out
    assert (conductor.poll(), worker.poll()) == (None, None)
    assert (active / "pid").is_file()

    ps_environments: list[dict[str, str]] = []
    run_ps = subprocess.run

    def read_ps(
        command: list[str],
        *,
        capture_output: bool,
        encoding: str,
        errors: str,
        timeout: float,
        env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        observed = env if env is not None else os.environ
        ps_environments.append(
            {name: observed.get(name, "") for name in ("LC_ALL", "TZ")}
        )
        return run_ps(
            command,
            capture_output=capture_output,
            encoding=encoding,
            errors=errors,
            timeout=timeout,
            env=env,
        )

    with monkeypatch.context() as patch:
        patch.setattr(subprocess, "run", read_ps)
        patch.setenv("LC_ALL", "POSIX")
        patch.setenv("TZ", "Asia/Tokyo")
        (active / "start").write_text(platform.process(conductor.pid, "lstart"))
        patch.setenv("TZ", "America/New_York")
        assert conduct["_claim"](active) == "live"
        assert ps_environments == [{"LC_ALL": "C", "TZ": "UTC0"}] * 2

    (active / "start").write_text(_lstart(conductor.pid))
    assert stop() == f"stop: stopped · .minions/runs/{log.name}"

    assert conductor.wait(timeout=10) == -signal.SIGKILL
    assert worker.wait(timeout=10) == -signal.SIGKILL
    assert not active.exists()
    assert (
        log.read_text()
        .splitlines()[-1]
        .endswith(" · run · halt — stopped by the person")
    )
    verify = ("log", "--verify", str(log))
    assert _main(conduct, root, *verify, monkeypatch=monkeypatch) == 0

    log.write_text(log.read_text().replace("stopped by the person", "a crash"))
    assert _main(conduct, root, *verify, monkeypatch=monkeypatch) == 1

    with monkeypatch.context() as patch:
        patch.setenv("PATH", no_ps, prepend=os.pathsep)
        capsys.readouterr()
        run = ("run", "--executor", "claude")
        assert _main(conduct, root, *run, monkeypatch=patch) == 2
        assert "start time" in capsys.readouterr().out
    assert not active.exists()

    log.write_text(opening)
    conductor = subprocess.Popen(["sleep", "60"], start_new_session=True)
    foreign = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(foreign.pid, "sleep", _GROUP_START)
    active.mkdir()
    (active / "pid").write_text(str(conductor.pid))
    (active / "start").write_text(_lstart(conductor.pid))
    (active / str(foreign.pid)).write_text(_lstart(foreign.pid))
    capsys.readouterr()
    assert _main(conduct, root, "stop", monkeypatch=monkeypatch) == 2
    said = capsys.readouterr().out
    assert conductor.wait(timeout=10) == -signal.SIGKILL
    assert foreign.poll() is None
    assert (active / "pid").is_file()
    assert (
        log.read_text()
        .splitlines()[-1]
        .endswith(" · run · halt — stopped by the person")
    )
    assert said.startswith("stop: ") and f"group {foreign.pid} " in said
    assert _main(conduct, root, *verify, monkeypatch=monkeypatch) == 0
    assert stop() == "stop: none — no run is live"
    foreign.kill()
    foreign.wait(timeout=10)


@pytest.mark.slow
def test_a_small_cap_is_granted_automatically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("cap-small")
    root = _primary(tmp_path)
    minions = root / ".minions"
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)

    # The run reads each open blocking card's id and size; a missing file is none.
    blockers = conduct["_open_blockers"]
    assert blockers(minions, "0001-todo") is None
    _cards(root, "0001-todo", head, "a test")
    assert blockers(minions, "0001-todo") == [("R1", "one line"), ("S1", "a test")]
    adversarial = minions / "changes" / "0001-todo" / "adversarial.md"
    cards = adversarial.read_text()
    unsized = cards.replace("high ·", "critical ·").replace(" · size: a test.", "")
    adversarial.write_text(unsized)
    assert blockers(minions, "0001-todo")[1] == ("S1", "a design change")
    adversarial.write_text(cards)
    # A Priority, a size or a Status wrapped in backticks, as stations write them,
    # reads the same.
    conformance = minions / "changes" / "0001-todo" / "conformance.md"
    plain = conformance.read_text()
    quoted = plain.replace(
        "blocking · conformance · stability", "`blocking · conformance · stability`"
    ).replace("**Status:** open", "**Status:** `open`")
    conformance.write_text(quoted.replace("size: one line.", "size: `one line`."))
    assert blockers(minions, "0001-todo") == [("R1", "one line"), ("S1", "a test")]
    # One that is no regular file is unread: a device or a FIFO could hang the run.
    conformance.unlink()
    conformance.symlink_to(os.devnull)
    assert blockers(minions, "0001-todo") is None
    conformance.unlink()
    conformance.write_text(plain)
    # A file with no card, as a station that found nothing writes it, holds none.
    adversarial.write_text("---\nverdict: clean\n---\n\n## Refuted\n\n## Summary\n")
    assert blockers(minions, "0001-todo") == [("R1", "one line")]
    adversarial.write_text(cards)

    def run() -> int:
        return _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )

    # A cap of small cards standing at the start gets its round in the run.
    assert run() == 0
    assert _calls(calls) == ["probe", *sorted(_granted()), "release 0001-todo"]
    lines = _log(root)
    granted = " · run · grant — 0001-todo: automatic · R1 S1"
    assert any(line.endswith(granted) for line in lines)
    assert not (minions / "grants").exists()
    assert not any(" · halt — " in line for line in lines)

    # So does one reached inside the run, its halt cleared.
    calls.unlink()
    tree = _version(root, "0002-marks", "- [x] 1 — Marks\n")
    _done(root, "0002-marks", _git(tree, "rev-parse", "HEAD"))
    assert run() == 0
    marks = _capped("0002-marks") + _granted("0002-marks")
    assert _calls(calls) == ["probe", *sorted(marks), "release 0002-marks"]
    lines = _log(root)
    assert any(
        line.endswith(" · run · grant — 0002-marks: automatic · R1 S1")
        for line in lines
    )
    assert lines[-1].endswith(" · run · done — released v0.2.0")
    assert not (minions / "grants").exists()
    # Each converge worker in the run keeps its own log.
    stamp = sorted((minions / "runs").glob("*.md"))[-1].stem
    folder = minions / "changes" / "0002-marks" / "logs"
    logs = [path.name for path in folder.glob(f"{stamp}-converge-*.log")]
    assert sorted(logs) == sorted(f"{stamp}-{call.split()[0]}.log" for call in marks)

    # The granted round is checked as a person's is: one with no `done` halts there.
    calls.unlink()
    fake("cap-small", "grant-unfinished")
    tree = _version(root, "0003-tags", "- [x] 1 — Tags\n")
    _done(root, "0003-tags", _git(tree, "rev-parse", "HEAD"))
    assert run() == 1
    died = "converge-fix-r3 0003-tags"
    tags = [*_capped("0003-tags"), died, died]
    assert _calls(calls)[: len(tags) + 1] == ["probe", *sorted(tags)]
    unfinished = " · 0003-tags · check — converge · fail — the status log halts: "
    assert any(
        unfinished in line and " · halt — converge-fix-r3 worker exit 1 · head " in line
        for line in _log(root)
    )


def _replanned(root: Path, ids: str) -> list[str]:
    """Return the run log; 0001-todo's `re-plan` halt is the last before its rescue."""
    lines = _log(root)
    replan = f" · 0001-todo · halt — re-plan: {ids} · cause cap"
    at = next(i for i, line in enumerate(lines) if line.endswith(replan))
    assert " · 0001-todo · spawn — rescue · " in lines[at + 1]
    return lines


@pytest.mark.slow
def test_a_design_change_cap_halts_as_replan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("cap-design")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", *sorted(_capped()), "rescue 0001-todo"]
    lines = _replanned(root, "R1 S1")
    assert not any(" · grant — " in line for line in lines)
    assert not (root / ".minions" / "grants").exists()


@pytest.mark.slow
def test_an_auto_granted_round_that_blocks_halts_as_replan(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("cap-again")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))

    def run() -> int:
        return _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )

    assert run() == 1

    capped = sorted(_capped() + _granted())
    assert _calls(calls) == ["probe", *capped, "rescue 0001-todo"]
    lines = _replanned(root, "R1 S1")
    granted = [line for line in lines if " · run · grant — " in line]
    assert len(granted) == 1
    assert granted[0].endswith(" · run · grant — 0001-todo: automatic · R1 S1")

    # A later run grants no round past a granted round's cap: a re-plan, no worker.
    calls.unlink()
    assert run() == 1
    assert _calls(calls) == []
    lines = _log(root)
    assert not any(" · grant — " in line for line in lines)
    assert lines[-2].endswith(" · 0001-todo · halt — re-plan: R1 S1 · cause cap")


@pytest.mark.slow
def test_auto_grant_false_grants_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("cap-small")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _cards(root, "0001-todo", head, "a test")
    minions = root / ".minions"
    table = minions / "changes" / "0001-todo" / "models.toml"
    table.parent.mkdir(parents=True, exist_ok=True)
    table.write_text("[converge]\nauto_grant = false\n")

    # A cap of small cards standing at the start halts as a re-plan: no worker starts.
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert _calls(calls) == []
    lines = _log(root)
    assert lines[-2].endswith(" · 0001-todo · halt — re-plan: R1 S1 · cause cap")
    assert not any(" · grant — " in line for line in lines)

    # So does one the version's own pass meets, as beside a version that builds.
    conductor = conduct["Run"](root, "claude")
    version = conduct["find_version"](root, "0001-todo")
    conductor.read_plan([version])
    conductor.skips.add("0001-todo")
    conductor.advance(version, ())
    assert conductor.halts[-1] == ("0001-todo", "re-plan: R1 S1")
    conductor.log.path.unlink()

    # Twin: `true`, an absent key, another table and no file each allow it.
    auto = conduct["_auto_grants"]
    assert not auto(minions, "0001-todo")
    for text in ("[converge]\nauto_grant = true\n", "[converge]\n", "[build]\n"):
        table.write_text(text)
        assert auto(minions, "0001-todo")
    table.unlink()
    assert auto(minions, "0001-todo")


@pytest.mark.slow
def test_a_missing_worktree_or_a_crash_ends_in_a_halt_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    conductor = conduct["Run"](root, "claude")
    version = conduct["find_version"](root, "0002-marks")
    conductor.read_plan([conduct["find_version"](root, "0001-todo"), version])

    # A stage with no worktree to run in halts the version.
    monkeypatch.setattr(conduct["Run"], "stage", lambda *_: ("build", "go"))
    conductor.advance(conduct["Version"]("0001-todo", None), ())
    assert conductor.halts == [("0001-todo", "0001-todo has no worktree")]

    # Any other crash in a version's pass ends it in a halt line.
    def broken(*_: object) -> tuple[str, str]:
        raise ValueError("broken")

    monkeypatch.setattr(conduct["Run"], "stage", broken)
    conductor.advance(version, ())
    assert conductor.halts[-1] == ("run", "conduct.py failed: broken")
    conductor.log.path.unlink()

    # A crash of the run itself is its halt line, and exit 1.
    def sunk(*_: object) -> int:
        raise ValueError("sunk")

    monkeypatch.setattr(conduct["Run"], "ship", sunk)
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    assert any(
        " · run · halt — conduct.py failed: sunk" in line
        and line.endswith(" · cause run")
        for line in _log(root)
    )


def test_a_run_log_removed_mid_run_ends_the_run_in_a_named_stop(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    # Why: 0150-debt-paydown-5 design D13.
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    named: list[str] = []

    def sunk(self: types.SimpleNamespace) -> int:
        named.append(self.log.path.name)
        self.log.path.unlink()
        raise ValueError("sunk")

    monkeypatch.setattr(conduct["Run"], "ship", sunk)
    capsys.readouterr()

    code = _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)

    shown = capsys.readouterr().out
    assert code == 2
    assert f"stop: cannot write .minions/runs/{named[0]} · No such file" in shown
    assert "Traceback" not in shown
    assert not (root / ".minions" / "runs" / "active").exists()


@pytest.mark.slow
def test_a_grant_buys_one_round(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake("grant-halts")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    version = conduct["find_version"](root, "0001-todo")
    grants = root / ".minions" / "grants" / "0001-todo"
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    runner = conduct["main"].__globals__["_start_run"]
    started: list[tuple[Path, str]] = []

    def spy(primary: Path, executor: str) -> int:
        started.append((primary, executor))
        return 4242

    conduct["main"].__globals__["_start_run"] = spy

    def grant() -> tuple[int, str]:
        capsys.readouterr()
        args = ("grant", "0001-todo", "--executor", "claude")
        code = _main(conduct, root, *args, monkeypatch=monkeypatch)
        return code, capsys.readouterr().out.strip()

    refused = (
        "grant: cannot run — 0001-todo is at {}: run /mf-ship; grant once converge caps"
    )
    assert grant() == (2, refused.format("converge"))
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 2 · halt — a scope failure\n")
    assert grant() == (2, refused.format("converge-halted"))
    assert started == [] and not grants.exists()

    capped = "# t\n\n## Run 1 — d\n10:00:00 · round 3 · halt — cap reached\n"
    _cards(root, "0001-todo", _git(tree, "rev-parse", "HEAD"), "a design change")
    assert conduct["stage_of"](root, version)[0] == "converge-halted"
    # With no live run, a grant holds the run's preconditions before it records.
    dirt = root / "dirt.txt"
    dirt.write_text("x\n")
    assert grant() == (2, "run: cannot run — the primary's tree is not clean")
    assert started == [] and not grants.exists()
    dirt.unlink()
    recorded = (0, "grant: recorded · run started · pid 4242")
    assert grant() == recorded
    assert started == [(root, "claude")]
    assert conduct["stage_of"](root, version) == ("converge", "granted")
    waiting = "grant: cannot run — 0001-todo has a grant waiting: run /mf-ship"
    assert grant() == (2, waiting)
    assert started == [(root, "claude")]

    conduct["main"].__globals__["_start_run"] = runner

    def run() -> None:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == 1
        )

    fake("grant-halts", "rescue-diagnose")
    run()
    assert _calls(calls)[:4] == ["probe", *sorted(_granted())]
    assert not grants.exists()
    assert conduct["stage_of"](root, version)[0] == "converge-halted"
    assert _git(tree, "status", "--porcelain") == ""
    lines = _log(root)
    assert " · versions 0001-todo · grant 0001-todo" in lines[0]
    assert any(
        line.endswith(" · run · grant — 0001-todo: one more round past the cap")
        for line in lines
    )
    # The cap reached in the run gets its rescue in that run.
    assert _calls(calls)[-1] == "rescue 0001-todo"
    diagnosis = ".minions/changes/0001-todo/rescue.md"
    assert lines[-4].endswith(f" · run · rescue — 0001-todo: diagnosed · {diagnosis}")
    assert lines[-3].endswith(
        f" · 0001-todo · halt — rescue diagnosed — {diagnosis} · cause other"
    )
    # The granted round's cap is the run's second: a re-plan.
    _replanned(root, "R1 S1")

    # A person's grant still buys a round on a re-plan halt.
    conduct["main"].__globals__["_start_run"] = spy
    assert grant() == recorded
    conduct["main"].__globals__["_start_run"] = runner
    calls.unlink()
    run()
    assert _calls(calls) == ["probe", *sorted(_granted(round_=4)), "rescue 0001-todo"]
    assert not grants.exists()

    # A rescue that answers the cap on disk, here by a grant, and asks to rejoin keeps
    # the halt for the run. Why: 0067-rescue design D3.
    calls.unlink()
    log.unlink()
    fake("grant-halts", "rescue-answers")
    # A poll while the rescue's thread lives deletes its request unread (0063-rejoin
    # D2): the run's one poll outlasts the thread, so the request is read after it.
    polls = conduct["main"].__globals__["REJOIN_POLL"]
    conduct["main"].__globals__["REJOIN_POLL"] = 600
    run()
    conduct["main"].__globals__["REJOIN_POLL"] = polls
    assert _calls(calls) == ["probe", *sorted(_capped()), "rescue 0001-todo"]
    answered = "rescue answered its halt — converge: granted"
    lines = _log(root)
    assert any(
        line.endswith(f" · 0001-todo · halt — {answered} · cause other")
        for line in lines
    )
    assert any(
        line.endswith(f" · run · rejoin — 0001-todo: still halted — {answered}")
        for line in lines
    )
    grants.unlink()

    calls.unlink()
    # A grants folder a worker linked elsewhere lists nothing on the start line.
    elsewhere = tmp_path / "operator-files"
    elsewhere.mkdir()
    (elsewhere / "kept-urls").touch()
    grants.parent.rmdir()
    grants.parent.symlink_to(elsewhere)
    run()
    assert _calls(calls) == []
    assert " · grant " not in _log(root)[0]
    # A grant behind that link is none, and the run deletes nothing through it.
    (elsewhere / "0001-todo").touch()
    run()
    assert (elsewhere / "0001-todo").is_file()
    assert _calls(calls) == []
    # Nor does a converge that starts with the folder linked.
    log.unlink()
    run()
    assert (elsewhere / "0001-todo").is_file()
    assert _calls(calls) == ["probe", *sorted(_capped()), "rescue 0001-todo"]
    calls.unlink()
    grants.parent.unlink()
    grants.parent.mkdir()

    log.write_text(capped)
    active = root / ".minions" / "runs" / "active"
    active.mkdir()
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text(platform.process(os.getpid(), "lstart"))
    # While the live run's rescue of the version runs, a grant is refused and writes
    # nothing: one written then is the rescue's. Why: 0067-rescue design D3.
    runs = root / ".minions" / "runs"
    newest = conduct["last_log"](runs)
    with newest.open("a") as file:
        file.write("12:00:00 · 0001-todo · spawn — rescue · model default\n")
    rescuing = (
        "grant: cannot run — 0001-todo is at converge-halted"
        " with its rescue or supervisor running: grant once it ends"
    )
    request = layout.queue_dir(root) / "rejoin" / "0001-todo"
    assert grant() == (2, rescuing)
    assert not grants.exists() and not request.exists()
    with newest.open("a") as file:
        file.write("12:00:09 · 0001-todo · finish — rescue · exit 0 · 9s\n")
    assert grant() == (0, "grant: recorded — the live run takes 0001-todo back")
    assert grants.is_file()
    assert request.is_file()
    assert started == [(root, "claude")] * 2
    assert _calls(calls) == []
    shutil.rmtree(active)


def _open_card(root: Path, change: str) -> None:
    """Append an open nit card to each findings file, so each verdict has a card."""
    for role in _ROLES:
        path = root / ".minions" / "changes" / change / f"{role}.md"
        fix = "a fix · size: a design change."
        path.write_text(path.read_text() + _card("R1", "nit", role, fix, "open"))


@pytest.mark.slow
def test_a_fix_after_a_cap_halt_gets_one_round(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("amends")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _done(root, "0001-todo", _git(tree, "rev-parse", "HEAD"))
    judged = _git(tree, "rev-parse", "HEAD")
    _findings(root, "0001-todo", judged, "changes-requested")
    _open_card(root, "0001-todo")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    capped = f"10:00:00 · round 3 · halt — cap reached · head {judged}"
    # A halt after round 1's `start`: one before it is any commit's to answer.
    start = "09:00:00 · round 1 · start — base a · head b"
    log.write_text(f"# t\n\n## Run 1 — d\n{capped}\n{start}\n")
    grants = root / ".minions" / "grants" / "0001-todo"
    version = conduct["find_version"](root, "0001-todo")
    stage_of, check = conduct["stage_of"], conduct["check"]
    assert stage_of(root, version) == ("converge-halted", capped)
    assert check(root, "converge", version) == f"the status log halts: {capped}"
    # A granted round writes no `start`, and its cap is no halt before round 1: it
    # stays halted for the re-plan, never re-run. Why: D56.
    regranted = f"10:00:00 · round 4 · halt — cap reached, R1 open · head {judged}"
    granted = f"{regranted}\n10:00:00 · round 4 · verify\n10:00:00 · round 4 · fix — R1"
    log.write_text(f"# t\n\n## Run 2 — d · grant\n{granted}\n")
    assert stage_of(root, version) == ("converge-halted", regranted)
    assert check(root, "converge", version) == f"the status log halts: {regranted}"
    # A halt before round 1 at `HEAD` runs again, its check naming it; any commit
    # past the head answers it, the findings files unread, in a catch-up run too.
    # Why: 0084-ship-fixes-2 design D1.
    halt = f"10:00:00 · round 1 · halt — gate red before round 1 · head {judged}"
    log.write_text(f"# t\n\n## Run 1 — d\n{halt}\n")
    assert stage_of(root, version) == ("converge", conduct["RERUN"])
    assert check(root, "converge", version) == f"the status log halts: {halt}"
    _commit(tree, {"early.txt": "x\n"}, "a commit past the halt")
    early = ("converge", conduct["AMENDED"])
    assert stage_of(root, version) == early
    caught = f"10:00:00 · round 1 · halt — red · head {judged}"
    since = f"09:59:00 · round 1 · catch-up — judged {judged}"
    log.write_text(f"# t\n\n## Run 2 — d · catch-up\n{caught}\n{since}\n")
    assert stage_of(root, version) == early
    _git(tree, "reset", "-q", "--hard", judged)
    log.write_text(f"# t\n\n## Run 1 — d\n{capped}\n{start}\n")

    _commit(tree, {"fix.txt": "fixed\n"}, "a person's fix")
    fixed = _git(tree, "rev-parse", "HEAD")
    # The lock case comes first, as in mf-converge's Resuming a run.
    # Why: 0063-rejoin design D4.
    locked = f"halt — waited 2 minutes for .minions/debt.lock · head {judged}"
    log.write_text(f"# t\n\n## Run 1 — d\n10:00:00 · round 3 · {locked}\n")
    lock = ("converge", "halted on the debt lock: resumes at Step 9")
    assert stage_of(root, version) == lock
    # Twin: a halt past the judged head — a fix's, a catch-up's — is answered by an
    # amend alone, and a person's other commit past it answers none (0063-rejoin
    # design D4; 0092-amend-round design D2).
    for run, why in (("1 — d", "the verify fan-out"), ("2 — d · catch-up", "red")):
        own = f"10:00:00 · round 3 · halt — {why} · head {fixed}"
        log.write_text(f"# t\n\n## Run {run}\n{own}\n{start}\n")
        assert stage_of(root, version) == ("converge-halted", own)
        assert check(root, "converge", version) == f"the status log halts: {own}"
        _commit(tree, {"later.txt": "later\n"}, "a person's commit past the halt")
        assert stage_of(root, version) == ("converge-halted", own)
        _git(tree, "reset", "-q", "--hard", fixed)
    log.write_text(f"# t\n\n## Run 1 — d\n{capped}\n{start}\n")
    amended = ("converge", "amended: HEAD past the halted head")
    assert stage_of(root, version) == amended
    assert check(root, "converge", version) == "the status log has no done"
    # A rewritten history answers no halt: converge would halt it again.
    # Why: 0063-rejoin design D4.
    _git(tree, "reset", "-q", "--soft", "HEAD~2")
    _git(tree, "commit", "-q", "-m", "the cut and the fix, squashed")
    assert stage_of(root, version) == ("converge-halted", capped)
    assert check(root, "converge", version) == f"the status log halts: {capped}"
    _git(tree, "reset", "-q", "--hard", fixed)
    grants.parent.mkdir(parents=True)
    grants.touch()
    assert stage_of(root, version) == amended

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    assert _calls(calls) == ["probe", *_judged(round_=2), "release 0001-todo"]
    assert not grants.exists()
    assert re.match(r"# t\n\n## Run 2 — [^\n]* · amend\n", log.read_text())
    assert _git(root, "tag", "-l") == "v0.1.0"

    # An amend answers a halt past the judged head, and a commit after it is judged
    # in its round; a commit with no amend before it answers none.
    # Why: 0071-ship-fixes design D5, D6; 0092-amend-round design D2.
    (tmp_path / "caught").mkdir()
    base = _primary(tmp_path / "caught")
    cut = _version(base, "0001-todo", "- [x] 1 — Todo\n")
    _done(base, "0001-todo", _git(cut, "rev-parse", "HEAD"))
    _findings(base, "0001-todo", _git(cut, "rev-parse", "HEAD"))
    _commit(base, {"README.md": "x\n"}, "main moves")
    message = "chore(integrate): merge main into 0001-todo"
    _git(cut, "merge", "-q", "--no-ff", "-m", message, "main")
    merged = _git(cut, "rev-parse", "HEAD")
    tasks = "openspec/changes/0001-todo/tasks.md"
    design = "openspec/changes/0001-todo/design.md"
    amend = "docs(0001-todo): amend the change directory"
    _commit(cut, {tasks: "## Progress\n\n- [x] 1 — Todo\n\nAmended.\n"}, amend)
    amended_head = _git(cut, "rev-parse", "HEAD")
    log = base / ".minions" / "changes" / "0001-todo" / "status_log.md"
    version = conduct["find_version"](base, "0001-todo")
    halts = {
        "2 — d · catch-up": "halt — red",
        "3 — d": "halt — verify: halt — 1.1",
        "4 — d": "halt — amend needed — R1",
    }
    # The rescue's hold keeps the person's amends alone: a commit after the amend
    # holds it. Why: 0085-self-healing-ship design D5; 0092-amend-round design D2.
    rescue, alone = types.SimpleNamespace(primary=base), conduct["Run"]._amended_alone
    for run, why in halts.items():
        halt = f"10:00:00 · round 1 · {why} · head {merged}"
        log.write_text(f"# t\n\n## Run {run}\n{halt}\n{start}\n")
        assert stage_of(base, version) == amended
        assert alone(rescue, cut, "0001-todo", merged)
        _commit(cut, {"src.txt": "x\n"}, "a person's commit past the amend")
        assert stage_of(base, version) == amended
        assert not alone(rescue, cut, "0001-todo", merged)
        for files, message in (
            ({"src.txt": "x\n"}, "a person's commit past the halt"),
            ({design: "x\n", "src.txt": "x\n"}, amend),
        ):
            _git(cut, "reset", "-q", "--hard", merged)
            _commit(cut, files, message)
            assert stage_of(base, version) == ("converge-halted", halt)
        _git(cut, "reset", "-q", "--hard", amended_head)
        _git(cut, "reset", "-q", "--soft", "HEAD~2")
        _git(cut, "commit", "-q", "-m", amend)
        assert stage_of(base, version) == ("converge-halted", halt)
        _git(cut, "reset", "-q", "--hard", amended_head)
    # A merge is no amend, its subject the amend's: an amend has one parent.
    _git(cut, "reset", "-q", "--hard", merged)
    _git(cut, "switch", "-q", "-c", "side")
    _commit(cut, {tasks: "## Progress\n\n- [x] 1 — Todo\n\nSide.\n"}, "a side")
    _git(cut, "switch", "-q", "0001-todo")
    _git(cut, "merge", "-q", "--no-ff", "-m", amend, "side")
    assert stage_of(base, version) == ("converge-halted", halt)
    _git(cut, "branch", "-q", "-D", "side")
    _git(cut, "reset", "-q", "--hard", amended_head)
    # A catch-up halt over a findings file no longer clean is answered too: the
    # amend round re-judges it.
    conformance = base / ".minions" / "changes" / "0001-todo" / "conformance.md"
    clean = conformance.read_text()
    conformance.write_text(clean.replace("verdict: clean", "verdict: blocking"))
    halt = f"10:00:00 · round 1 · halt — red · head {merged}"
    log.write_text(f"# t\n\n## Run 2 — d · catch-up\n{halt}\n{start}\n")
    assert stage_of(base, version) == amended
    conformance.write_text(clean)
    assert stage_of(base, version) == amended

    calls = fake("amends")
    calls.unlink()
    assert (
        _main(conduct, base, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    assert _calls(calls) == ["probe", *_judged(round_=2), "release 0001-todo"]
    assert re.match(r"# t\n\n## Run 2 — [^\n]* · amend\n", log.read_text())
    assert _git(base, "tag", "-l") == "v0.1.0"


@pytest.mark.slow
def test_a_done_under_the_top_line_is_stamped_again(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake: Callable[..., Path],
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Why: 0109-converge-done-order design D2, D3.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _findings(root, "0001-todo", head)
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    buried = "10:00:00 · round 2 · done — ok"
    held = (
        "# t\n\n## Run 1 — d\n10:01:00 · round 2 · debt — d\n"
        f"{buried}\n10:00:00 · round 2 · start — b\n"
    )
    log.write_text(held)
    version = conduct["find_version"](root, "0001-todo")
    check, buried_done = conduct["check"], conduct["_buried_done"]
    runs = root / ".minions"
    assert buried_done(runs, "0001-todo") == buried

    # Each case stamps nothing: the log stays as it was.
    capsys.readouterr()
    notes: list[str] = []
    _findings(root, "0001-todo", head, "blocking")
    log.write_text(held)
    unjudged = "conformance: verdict blocking"
    assert check(root, "converge", version, notes=notes) == unjudged
    _findings(root, "0001-todo", head)
    log.write_text(held)
    (tree / "stray.txt").write_text("x\n")
    assert check(root, "converge", version, notes=notes) == "the tree is not clean"
    (tree / "stray.txt").unlink()
    halt = f"10:02:00 · round 2 · halt — red · head {head}"
    halted = held.replace("## Run 1 — d\n", f"## Run 1 — d\n{halt}\n")
    log.write_text(halted)
    assert buried_done(runs, "0001-todo") is None
    assert check(root, "converge", version, notes=notes) == (
        f"the status log halts: {halt}"
    )
    log.write_text("# t\n\n## Run 1 — d\n10:01:00 · round 2 · debt — d\n")
    assert buried_done(runs, "0001-todo") is None
    assert check(root, "converge", version, notes=notes) == "the status log has no done"
    assert not notes
    assert log.read_text().endswith("debt — d\n")
    assert capsys.readouterr().out == ""

    # A stamp that exits 2 leaves the log and says why on stdout.
    log.write_text(held)
    (log.parent / "status_log.md.tmp").mkdir()
    assert check(root, "converge", version, notes=notes) == "the status log has no done"
    assert log.read_text() == held
    assert not notes
    refused = "stamp: cannot stamp — status_log.md.tmp could not be created\n"
    assert capsys.readouterr().out == refused
    (log.parent / "status_log.md.tmp").rmdir()

    # A pass puts `done` on top as the run's own, and says so in `notes`.
    assert check(root, "converge", version, notes=notes) is None
    assert notes == ["re-stamped done"]
    stamped = log.read_text().splitlines()
    assert stamped[3].endswith(" · round 2 · done — re-stamped by the run")
    assert stamped[4:] == held.splitlines()[3:]
    assert capsys.readouterr().out.strip() == stamped[3]
    assert check(root, "converge", version, notes=notes) is None
    assert notes == ["re-stamped done"]

    # A run: its converge leaves `debt` over `done`; the check heals it.
    for name in ("status_log.md", "conformance.md", "adversarial.md"):
        (log.parent / name).unlink()
    run_class = conduct["Run"]
    conducted = run_class.conducted

    def buries_done(
        self: object, change: str, tree: Path, workers: object, grant: bool
    ) -> list[str]:
        denied = conducted(self, change, tree, workers, grant)
        lines = log.read_text().splitlines(keepends=True)
        assert " · done — " in lines[3] and " · debt — " in lines[4]
        lines[3:5] = lines[4], lines[3]
        log.write_text("".join(lines))
        return denied

    monkeypatch.setattr(run_class, "conducted", buries_done)
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    roles = ["converge-adversarial-r1 0001-todo", "converge-conformance-r1 0001-todo"]
    assert _calls(calls) == ["probe", *roles, "release 0001-todo"]
    assert any(
        line.endswith(" · 0001-todo · spawn — converge · script · load 0.0")
        for line in _log(root)
    )
    assert any(
        line.endswith(" · 0001-todo · check — converge · pass · re-stamped done")
        for line in _log(root)
    )
    assert _git(root, "tag", "-l") == "v0.1.0"


@pytest.mark.slow
def test_an_amend_past_the_judged_head_gets_one_round(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A halt past the judged head, after converge's own fix, is answered by an amend:
    # one round judges the range from the files' head.
    # Why: 0092-amend-round design D1, D2.
    conduct = _conduct()
    stage_of, amendable = conduct["stage_of"], conduct["_amendable"]
    amended = ("converge", conduct["AMENDED"])
    tasks = "openspec/changes/0001-todo/tasks.md"
    subject = "docs(0001-todo): amend the change directory"

    def halted(root: Path) -> tuple[Path, str, str]:
        tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
        judged = _git(tree, "rev-parse", "HEAD")
        _findings(root, "0001-todo", judged, "changes-requested")
        _open_card(root, "0001-todo")
        _commit(tree, {"src.txt": "fixed\n"}, "fix(0001-todo): R1")
        fixed = _git(tree, "rev-parse", "HEAD")
        _done(root, "0001-todo", fixed)
        halt = f"10:00:01 · round 1 · halt — amend needed — R1 · head {fixed}"
        start = "10:00:00 · round 1 · start — base a · head b"
        log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
        log.write_text(f"# t\n\n## Run 1 — d\n{halt}\n{start}\n")
        version = conduct["find_version"](root, "0001-todo")
        assert stage_of(root, version) == ("converge-halted", halt)
        return tree, judged, halt

    def run(root: Path, code: int) -> None:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == code
        )

    root = _primary(tmp_path)
    tree, judged, _ = halted(root)
    progress = "## Progress\n\n- [x] 1 — Todo\n"
    _commit(tree, {tasks: f"{progress}\nAmended.\nTwice.\n"}, subject)
    amend = _git(tree, "rev-parse", "HEAD")
    assert stage_of(root, conduct["find_version"](root, "0001-todo")) == amended
    calls = fake("amends")
    run(root, 0)
    assert _calls(calls) == ["probe", *_judged(round_=2), "release 0001-todo"]
    folder = root / ".minions" / "changes" / "0001-todo"
    text = (folder / "status_log.md").read_text()
    assert re.match(r"# t\n\n## Run 2 — [^\n]* · amend\n", text)
    own = text.split(" · amend\n")[1].split("## Run")[0]
    assert f" · freeze — {judged[:7]}..{amend[:7]} · " in own
    # The amend round has its own count: its judge round is round 2.
    assert " · round 2 · verdicts — conformance clean · " in own
    assert "round: 2" in (folder / "conformance.md").read_text()

    # An amend adding a phase brings the build's code into the round's range.
    (tmp_path / "phase").mkdir()
    root = _primary(tmp_path / "phase")
    tree, judged, _ = halted(root)
    _commit(tree, {tasks: f"{progress}- [ ] 2 — Two\n"}, subject)
    version = conduct["find_version"](root, "0001-todo")
    assert stage_of(root, version) == ("build", "phase 2 unticked")
    calls.unlink()
    run(root, 0)
    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(round_=2),
        "release 0001-todo",
    ]
    built = _git(root, "log", "-1", "--format=%H", "--grep=^build$", "0001-todo")
    text = (root / ".minions" / "changes" / "0001-todo" / "status_log.md").read_text()
    assert f" · freeze — {judged[:7]}..{built[:7]} · " in text

    # An amended `Verify:` that fails halts before the round's `start`, with no
    # rescue: re-run at its head, and answered by any commit past it.
    (tmp_path / "verify").mkdir()
    root = _primary(tmp_path / "verify")
    tree, _, _ = halted(root)
    failing = (
        f"{progress}\n## 1 — Todo\n\n- [x] 1.1 Todo.\n"
        "  Verify: `git cat-file -e HEAD:absent.txt` exits 0.\n"
    )
    _commit(tree, {tasks: failing}, subject)
    calls.unlink()
    fake()
    run(root, 1)
    # It halts before any worker starts.
    assert _calls(calls) == ["probe"]
    assert any(
        " · halt — " in line and "verify failed — 1.1" in line for line in _log(root)
    )
    version = conduct["find_version"](root, "0001-todo")
    assert stage_of(root, version) == ("converge", conduct["RERUN"])
    _commit(tree, {"src.txt": "mine\n"}, "a person's fix")
    assert stage_of(root, version) == amended

    # A halt in an amend run with both files clean is one the person's amend answers
    # during a rescue, as in a catch-up run.
    runs = root / ".minions"
    head = _git(tree, "rev-parse", "HEAD")
    _findings(root, "0001-todo", head)
    halt = f"10:00:00 · round 2 · halt — red · head {head}"
    log = runs / "changes" / "0001-todo" / "status_log.md"
    log.write_text(f"# t\n\n## Run 3 — d · amend\n{halt}\n")
    assert amendable(runs, "0001-todo", halt)
    log.write_text(f"# t\n\n## Run 3 — d\n{halt}\n")
    assert not amendable(runs, "0001-todo", halt)


@pytest.mark.slow
def test_a_usage_limit_converge_halt_gets_no_rescue(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("rescue-hollow")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    _findings(root, "0001-todo", head)
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    limit = (
        "10:00:00 · round 1 · halt — converge worker exit 1 · stopped by a usage limit"
        f" · resets 5:50 PM · head {head}"
    )
    log.write_text(f"# t\n\n## Run 1 — d\n{limit}\n")
    version = conduct["find_version"](root, "0001-todo")
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    run.decides.add("0001-todo")
    run.diagnosed.add("0001-todo")
    amends = ("tasks.md", "design.md")

    # A halt that names a usage limit starts no rescue and no supervisor, and counts
    # and diagnoses nothing.
    assert not run.rescue(version, "converge-halted", amends)
    assert run.rescues == {} and run.halts == []
    assert not (root / ".minions" / "changes" / "0001-todo" / "rescue.md").exists()
    assert not run.supervise(version, "converge-halted", True)
    assert run.supervisions == {} and _calls(calls) == []

    # Twin: a converge halt that names none gets its rescue and its supervisor, each
    # keyed by the head it halted at.
    log.write_text(
        f"# t\n\n## Run 1 — d\n10:00:00 · round 1 · halt — red · head {head}\n"
    )
    halted = _git(tree, "rev-parse", "--short", head)
    run.rescue(version, "converge-halted", amends)
    assert run.rescues == {"0001-todo": [f"converge-halted@{halted}"]}
    assert _calls(calls)[:1] == ["rescue 0001-todo with decide=recommended"]
    short = _git(tree, "rev-parse", "--short", "HEAD")
    run.supervise(version, "converge-halted", True)
    assert run.supervisions == {"0001-todo": [f"converge-halted@{short}"]}


def _converge_halted(root: Path) -> tuple[Any, Any, Path]:
    """Return a run, its `0001-todo` version halted `red` in converge, and its tree.

    The version is under the switch, its rescue diagnosed.
    """
    conduct = _conduct()
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    _done(root, "0001-todo", head)
    _findings(root, "0001-todo", head)
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    # Newest first: a halt after round 1's start.
    halt = f"10:00:00 · round 1 · halt — red · head {head}\n"
    log.write_text(f"# t\n\n## Run 1 — d\n{halt}09:00:00 · round 1 · start — base\n")
    version = conduct["find_version"](root, "0001-todo")
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    run.decides.add("0001-todo")
    run.diagnosed.add("0001-todo")
    return run, version, tree


def _short(tree: Path) -> str:
    return _git(tree, "rev-parse", "--short", "HEAD")


def test_a_halt_key_joins_the_halted_head(tmp_path: Path) -> None:
    # Why: 0147-amends-alone design D1.
    key = _conduct()["_halt_key"]
    root = _primary(tmp_path)
    assert key(root, "1.1") == f"1.1@{_short(root)}"
    assert key(None, "converge-halted") == "converge-halted"


@pytest.mark.slow
def test_two_heads_are_two_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A converge halt at the head a rescue's amend left is a new halt, rescued in
    # the same run. Why: 0147-amends-alone design D1.
    calls = fake("rescue-hollow")
    run, version, tree = _converge_halted(_primary(tmp_path))
    amends = ("tasks.md", "design.md")
    first = _short(tree)
    assert run.rescue(version, "converge-halted", amends)
    second = _short(tree)
    assert second != first
    assert run.rescue(version, "converge-halted", amends)
    keys = [f"converge-halted@{first}", f"converge-halted@{second}"]
    assert run.rescues == {"0001-todo": keys}
    assert _calls(calls) == ["rescue 0001-todo with decide=recommended"] * 2


@pytest.mark.slow
def test_one_halt_is_answered_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A halt at the head it was answered at gets no second rescue and no second
    # supervisor; its words name the stage with no head.
    # Why: 0147-amends-alone design D1.
    calls = fake("rescue-diagnose")
    run, version, tree = _converge_halted(_primary(tmp_path))
    amends = ("tasks.md", "design.md")
    assert not run.rescue(version, "converge-halted", amends)
    assert not run.rescue(version, "converge-halted", amends)
    assert not run.supervise(version, "converge-halted", True)
    assert not run.supervise(version, "converge-halted", True)
    assert _calls(calls) == [
        "rescue 0001-todo with decide=recommended",
        "supervise 0001-todo with decide=recommended",
    ]
    said = run.rescued("0001-todo", "converge-halted", tree)
    assert said == " · rescued converge-halted"
    said = run.supervised("0001-todo", "converge-halted", tree)
    assert said == " · supervised converge-halted"


@pytest.mark.slow
def test_a_stuck_stage_halt_names_its_rescue_and_supervision(tmp_path: Path) -> None:
    # `advance` reads the keys at the tree's head, so its halt line names the words.
    # Why: 0147-amends-alone design D1.
    root = _primary(tmp_path)
    run, version, tree = _converge_halted(root)
    run.rescues["0001-todo"] = [f"converge-halted@{_short(tree)}"]
    run.supervisions["0001-todo"] = [f"converge-halted@{_short(tree)}"]

    assert run.advance(version, ()) is None

    who, said = run.halts[0]
    assert who == "0001-todo"
    assert said.endswith(" · rescued converge-halted · supervised converge-halted")
    [line] = [line for line in _log(root) if " · 0001-todo · halt — " in line]
    assert line.endswith(f" · halt — {said} · cause other")


_CAUSE_CASES = (
    ("0001-todo", "cut-halted — after 0002-marks is cut-halted", "cut"),
    ("0001-todo", "cut-halted — 0001-todo: usage limit worker exit 1", "cut"),
    ("0001-todo", "build check fail — gate: 3 failed", "gate-red"),
    ("0001-todo", "build check fail — gate red after the repair", "gate-red"),
    (
        "0001-todo",
        "integrating — red gate: .minions/changes/0001-todo/integrate.red",
        "gate-red",
    ),
    (
        "0001-todo",
        "integrate check fail — integrate halted — red gate, see"
        " .minions/changes/0001-todo/integrate.red",
        "gate-red",
    ),
    ("0001-todo", "build check fail — plan check: 1.1 failed", "plan-text"),
    ("0001-todo", "release check fail — the tag is missing", "release"),
    ("0001-todo", "released — v0.3.0 is tagged; main moved", "release"),
    ("run", "git push origin main failed, exit 1", "release"),
    ("0001-todo", "integrate check fail — a merge is still open", "merge"),
    ("0001-todo", "integrating — semantic conflict: a.md", "merge"),
    ("0001-todo", "human — phase 2 — Ship **HUMAN**", "human"),
    ("run", "probe-codex — codex limited until 10:00", "limit"),
    ("0001-todo", "build worker exit 1 · stopped by a usage limit", "limit"),
    ("0001-todo", "converge — codex limited until 10:00", "limit"),
    ("run", "probe check fail — claude started an MCP server: x", "probe"),
    ("run", "probe-codex — codex is not on PATH", "probe"),
    ("run", "converge — cannot write the probe mark: Read-only", "probe"),
    ("0001-todo", "build check fail — phase 1 unticked · 1.1: 3", "check-red"),
    ("0001-todo", "converge check fail — the status log has no done", "check-red"),
    ("run", "conduct.py failed: sunk", "run"),
    ("0001-todo", "conduct.py failed: sunk", "run"),
    ("run", ".minions/debt.lock is held", "run"),
    ("0001-todo", "build worker exit 1", "worker"),
    ("0001-todo", "build timed out after 2s; its group was killed", "worker"),
    ("0001-todo", "build asked for a tool its station lacks: Agent", "worker"),
    ("0001-todo", "conformance left no findings file", "worker"),
    ("0001-todo", "amend needed — R1 S1 · head a", "amend"),
    ("0001-todo", "cap reached, R1, S1 open · head a", "cap"),
    ("0001-todo", "re-plan: R1 S1", "cap"),
    ("0001-todo", "converge-halted — verify: halt — 1.1", "plan-text"),
    ("0001-todo", "converge-halted — the gate is red", "gate-red"),
)


def test_a_halt_line_ends_with_its_cause(tmp_path: Path) -> None:
    root = _primary(tmp_path)
    run = _conduct()["Run"](root, "claude")
    for who, reason, cause in _CAUSE_CASES:
        run.halt(who, reason)

        assert run.halts[-1] == (who, reason)
        assert _log(root)[-1].endswith(f" · {who} · halt — {reason} · cause {cause}")


def test_a_halt_that_fits_no_row_is_other(tmp_path: Path) -> None:
    root = _primary(tmp_path)
    run = _conduct()["Run"](root, "claude")
    none = (
        "waiting — after 0001-todo",
        "rescue diagnosed — rescue.md",
        "0001-todo has no worktree",
        "rescue wrote no amend and no diagnosis",
        "converge-halted — red · head abc1234",
    )
    for reason in none:
        run.halt("0001-todo", reason)

        assert _log(root)[-1].endswith(" · cause other")
    assert [reason for _, reason in run.halts] == list(none)


def test_a_converge_halt_is_classed_by_its_words(tmp_path: Path) -> None:
    cause_of = _conduct()["cause_of"]
    head = "converge check fail — the status log halts: "
    said = (
        ("converge worker exit 1 · stopped by a usage limit", "limit"),
        ("converge-fix-r1 timed out after 9s · head a", "worker"),
        ("amend needed — S1 · head a", "amend"),
        ("cap reached, R1 open · head a", "cap"),
        ("verify: halt — 1.1 · head a", "plan-text"),
        ("the gate is red", "gate-red"),
        ("red · head a", "other"),
        ("gate red before round 1 · head a", "other"),
    )
    for text, cause in said:
        assert cause_of("0001-todo", f"{head}{text}") == cause, text
    # Twin: the same texts under another check's start class by that start.
    assert cause_of("0001-todo", "converge check fail — amend needed") == "check-red"
    assert cause_of("0001-todo", "build check fail — cap reached") == "check-red"


def test_a_workers_text_after_a_failed_check_is_no_cause() -> None:
    cause_of = _conduct()["cause_of"]
    quoted = " · worker exit 1 · usage limit · amend needed · cap reached"
    assert cause_of("0001-todo", f"build check fail — phase 1 unticked{quoted}") == (
        "check-red"
    )
    assert cause_of("0001-todo", f"build check fail — gate: red{quoted}") == "gate-red"
    assert cause_of("0001-todo", f"build check fail — plan check: x{quoted}") == (
        "plan-text"
    )
    assert cause_of("0001-todo", f"integrate check fail — open{quoted}") == "merge"
    assert cause_of("run", f"probe check fail — claude said{quoted}") == "probe"
    assert cause_of("0001-todo", f"release check fail — x{quoted}") == "release"
    # Twin: the same words with no check before them class by themselves.
    assert cause_of("0001-todo", f"build{quoted}") == "limit"


def test_the_final_halt_carries_the_first_reasons_cause(tmp_path: Path) -> None:
    root = _primary(tmp_path)
    run = _conduct()["Run"](root, "claude")
    first = "build check fail — plan check: 1.1 failed"
    run.halt("0001-todo", first)
    run.halt("0001-todo", "rescue worker exit 1")
    run.final("0001-todo")

    assert _log(root)[-1].endswith(f" · {first} · cause plan-text")
    assert run.halts[0] == ("0001-todo", first)


def test_the_run_closing_line_carries_no_cause(tmp_path: Path) -> None:
    root = _primary(tmp_path)
    run = _conduct()["Run"](root, "claude")
    run.halt("0001-todo", "build worker exit 1")
    run.log.event("run", "halt", run.closing())

    closing = _log(root)[-1]
    assert " · run · halt — halted 0001-todo · " in closing
    assert " · cause " not in closing
    assert runlog.stop(layout.runs_dir(root)) is not None
    assert _log(root)[-1].endswith(f" · run · halt — {runlog.STOPPED}")


def test_the_caps_stand_across_heads(tmp_path: Path) -> None:
    # The caps count keys: a halt at a new head gets none once a version's rescues
    # or supervisions are spent. Why: 0147-amends-alone design D1.
    conduct = _conduct()
    root = _primary(tmp_path)
    run = conduct["Run"](root, "claude")
    run.rescues["0001-todo"] = ["1.1@aaaaaaa", "1.1@bbbbbbb"]
    run.supervisions["0001-todo"] = ["1.1@aaaaaaa"]
    # Twin: under the caps, a new head is a new halt.
    assert run.rescued("0001-todo", "1.1", root) == ""
    assert run.supervised("0001-todo", "1.1", root) == ""
    run.rescues["0001-todo"].append("converge-halted@ccccccc")
    run.supervisions["0001-todo"].append("1.1@bbbbbbb")
    spent = " · rescued 1.1 1.1 converge-halted"
    assert run.rescued("0001-todo", "1.1", root) == spent
    assert run.supervised("0001-todo", "1.1", root) == " · supervised 1.1 1.1"


@pytest.mark.slow
def test_a_build_subtask_halted_at_two_heads(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A build's sub-task halted again at its head gets no rescue; past a commit that
    # moves the head, it gets one. Why: 0147-amends-alone design D1.
    calls = fake("rescue-diagnose")
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    version = conduct["find_version"](root, "0001-todo")
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    first = _short(tree)
    assert not run.rescue(version, "1.1", ())
    assert not run.rescue(version, "1.1", ())
    assert _calls(calls) == ["rescue 0001-todo"]
    _commit(tree, {"src.txt": "mine\n"}, "a person's fix")
    assert not run.rescue(version, "1.1", ())
    assert _calls(calls) == ["rescue 0001-todo"] * 2
    assert run.rescues == {"0001-todo": [f"1.1@{first}", f"1.1@{_short(tree)}"]}
    assert run.rescued("0001-todo", "1.1", tree) == " · rescued 1.1 1.1"


@pytest.mark.slow
def test_an_integrate_halt_is_keyed_by_its_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # An `integrating` halt a rescue was spent on gets none at that head, and one at
    # a new head. Why: 0147-amends-alone design D1.
    calls = fake("rescue-diagnose")
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    version = conduct["find_version"](root, "0001-todo")
    run = conduct["Run"](root, "claude")
    run.read_plan([version])
    first = _short(tree)
    run.rescue(version, "integrating", ())
    assert run.rescued("0001-todo", "integrating", tree) == " · rescued integrating"
    run.rescue(version, "integrating", ())
    assert _calls(calls) == ["rescue 0001-todo"]
    _commit(tree, {"src.txt": "mine\n"}, "a person's fix")
    assert run.rescued("0001-todo", "integrating", tree) == ""
    run.rescue(version, "integrating", ())
    assert _calls(calls) == ["rescue 0001-todo"] * 2
    keys = [f"integrating@{first}", f"integrating@{_short(tree)}"]
    assert run.rescues == {"0001-todo": keys}


@pytest.mark.slow
def test_a_version_halted_at_two_heads_ends_on_its_newest_halt(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # A taken amend clears the first halt; the halt at the head it left is the one
    # the final line names. Why: 0147-amends-alone design D1.
    fake("rescue-hollow")
    root = _primary(tmp_path)
    run, version, tree = _converge_halted(root)
    amends = ("tasks.md", "design.md")
    run.halt("0001-todo", f"converge-halted — red · head {_short(tree)}")
    assert run.rescue(version, "converge-halted", amends)
    newest = f"converge-halted — red · head {_short(tree)}"
    run.halt("0001-todo", newest)
    fake("rescue-diagnose")
    assert not run.rescue(version, "converge-halted", amends)
    run.final("0001-todo")
    assert _log(root)[-1].endswith(f" · {newest} · cause other")


@pytest.mark.slow
def test_a_verify_halt_is_diagnosed_without_a_worker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    planned = (
        "- [x] 1 — Todo\n\n## 1 — Todo\n\n- [x] 1.1 Todo.\n  Verify: `{}` exits 0.\n"
    )
    tree = _version(root, "0001-todo", planned.format("git status"))
    # A `Verify:` edited since the cut halts Step 1, before any worker.
    tasks = {"openspec/changes/0001-todo/tasks.md": f"## Progress\n\n{planned}"}
    _commit(
        tree, {path: text.format("git log -1") for path, text in tasks.items()}, "x"
    )
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe"]
    name = ".minions/changes/0001-todo/rescue.md"
    status = (root / ".minions/changes/0001-todo/status_log.md").read_text()
    [halt] = [line for line in status.splitlines() if " · halt — " in line]
    assert halt.endswith(f" · round 1 · halt — verify: halt — 1.1 · head {head}")
    assert (root / name).read_text() == (
        f"# 0001-todo — rescue diagnosis\n\nhalt: {halt}\nsub-task: none\n"
        "cause: a Verify: changed since the cut\n"
        "proposal: commit docs(0001-todo): amend the change directory, then"
        " conduct.py rejoin 0001-todo, or /mf-ship with no run live\n"
    )
    lines = _log(root)
    assert any(
        line.endswith(f" · run · rescue — 0001-todo: diagnosed · {name}")
        for line in lines
    )
    assert any(
        line.endswith(f" · 0001-todo · halt — rescue diagnosed — {name} · cause other")
        for line in lines
    )

    # The run's diagnosis writes through no link, counts no rescue, and a skip skips it.
    version = conduct["find_version"](root, "0001-todo")
    outside = tmp_path / "outside.md"
    outside.write_text("the person's\n")
    (root / name).unlink()
    (root / name).symlink_to(outside)
    conductor = conduct["Run"](root, "claude")
    assert not conductor.rescue(version, "converge-halted", ())
    assert outside.read_text() == "the person's\n"
    assert conductor.halts[-1][1].startswith(f"rescue: cannot write {name} — ")
    assert conductor.rescues == {}
    (root / name).unlink()
    # A link at the change's folder holds no diagnosis either.
    folder = root / ".minions" / "changes" / "0001-todo"
    elsewhere = tmp_path / "elsewhere"
    folder.rename(elsewhere)
    folder.symlink_to(elsewhere)
    conductor = conduct["Run"](root, "claude")
    assert not conductor.rescue(version, "converge-halted", ())
    assert not (elsewhere / "rescue.md").exists()
    assert conductor.halts[-1][1].startswith(f"rescue: cannot write {name} — ")
    folder.unlink()
    elsewhere.rename(folder)
    conductor.skips.add("0001-todo")
    assert not conductor.rescue(version, "converge-halted", ())
    assert not (root / name).exists()

    # The person's amend answers it: the version converges again, as
    # test_a_fix_after_a_cap_halt_gets_one_round runs an answered halt to release.
    tasks = "openspec/changes/0001-todo/tasks.md"
    amend = "docs(0001-todo): amend the change directory"
    _commit(tree, {tasks: "## Progress\n\n- [x] 1 — Todo\n\nAmended.\n"}, amend)
    amended = ("converge", "amended: HEAD past the halted head")
    assert conduct["stage_of"](root, version) == amended


@pytest.mark.slow
def test_a_worker_halt_is_a_rerun_at_the_same_head(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    exited = "converge-conformance-r1 worker exit 1"
    halt = f"10:00:00 · round 1 · halt — {exited} · head {head}"
    start = "09:00:00 · round 1 · start — base a · head b"
    log.write_text(f"# t\n\n## Run 1 — d\n{halt}\n{start}\n")
    version = conduct["find_version"](root, "0001-todo")
    rerun = ("converge", conduct["RERUN"])
    # A worker's exit after `start`, with no verdict read, runs again at `HEAD`.
    # Why: 0145-halts-alone design D6.
    assert conduct["stage_of"](root, version) == rerun
    timed = (
        f"10:00:00 · round 1 · halt — converge-fix-r1 timed out after 9s · head {head}"
    )
    log.write_text(f"# t\n\n## Run 1 — d\n{timed}\n{start}\n")
    assert conduct["stage_of"](root, version) == rerun

    # A second halt in the same run stays: the run reran it once.
    conductor = conduct["Run"](root, "claude")
    conductor.reruns.add("0001-todo")
    assert not conductor.take_back(version, {})
    reran = f" · run · rejoin — 0001-todo: still halted — {conduct['RERAN']}"
    assert any(line.endswith(reran) for line in _log(root))

    # A new run reads it as a rerun again.
    assert conduct["Run"](root, "claude").stage(version) == rerun

    # Twin: a worker's halt after a `verdicts` line stands, as another halt does.
    verdicts = "09:30:00 · round 1 · verdicts — conformance clean · open_blocking 0"
    log.write_text(f"# t\n\n## Run 1 — d\n{halt}\n{verdicts}\n{start}\n")
    assert conduct["stage_of"](root, version) == ("converge-halted", halt)
    red = f"10:00:00 · round 1 · halt — red · head {head}"
    limited = (
        f"10:00:00 · round 1 · halt — {exited} · stopped by a usage limit · head {head}"
    )
    for stands in (red, limited):
        log.write_text(f"# t\n\n## Run 1 — d\n{stands}\n{start}\n")
        assert conduct["stage_of"](root, version) == ("converge-halted", stands)


@pytest.mark.slow
def test_a_halt_before_round_1_runs_again_at_the_same_head(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    conduct["main"].__globals__["REJOIN_POLL"] = 0.1
    hold = tmp_path / "hold"
    monkeypatch.setenv("FAKE_HOLD", str(hold))
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    halt = f"10:00:00 · round 1 · halt — gate red before round 1 · head {head}"
    # test_a_fix_after_a_cap_halt_gets_one_round reads its stage and check.
    log.write_text(f"# t\n\n## Run 1 — d\n{halt}\n")

    # Halted in the run, it runs again on a rejoin with no commit, and releases.
    (tmp_path / "live").mkdir()
    live = _primary(tmp_path / "live")
    red = _version(live, "0001-todo", "- [x] 1 — Todo\n") / "gate-red"
    _done(live, "0001-todo", _git(live, "rev-parse", "0001-todo"))
    _version(live, "0002-marks", "- [ ] 1 — Marks\n")
    # An ignored `gate-red` reddens the gate and leaves the tree clean, uncommitted.
    (live / ".git" / "info").mkdir(exist_ok=True)
    (live / ".git" / "info" / "exclude").write_text("gate-red\n")
    red.touch()
    calls = fake("hold-0002-marks")

    def again() -> None:
        red.unlink()
        conduct["rejoin"](live, "0001-todo")

    join = _when_logged(live, (" · 0001-todo · halt — ",), again, hold)
    assert (
        _main(conduct, live, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    join()
    made = _calls(calls)
    # The halt, before any worker, then its re-run: 0001-todo's first two stations.
    lines = _log(live)
    spawned = [
        line.split(" · spawn — ")[1]
        for line in lines
        if " · 0001-todo · spawn — " in line and "converge-" not in line
    ]
    assert spawned[:2] == ["converge · script · load 0.0"] * 2
    assert made.count("converge-conformance-r1 0001-todo") == 1
    assert {"release 0001-todo", "release 0002-marks"} <= set(made)
    assert not any(call.startswith("rescue") for call in made)
    assert any(
        line.endswith(" · run · rejoin — 0001-todo: converge") for line in _log(live)
    )

    # The halt on disk at `HEAD` re-runs once a run; a rejoin then keeps it halted.
    hold.unlink()
    calls.unlink()
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "exclude").write_text("gate-red\n")
    (tree / "gate-red").touch()
    calls = fake("hold-0002-marks")
    join = _when_logged(
        root,
        (" · 0001-todo · halt — ",),
        lambda: conduct["rejoin"](root, "0001-todo"),
        hold,
    )
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )
    join()
    assert not any(call.endswith("-r1 0001-todo") for call in _calls(calls))
    script = " · 0001-todo · spawn — converge · script · load 0.0"
    assert len([line for line in _log(root) if line.endswith(script)]) == 1
    reran = (
        " · run · rejoin — 0001-todo: still halted — halted before round 1 again at"
        " this head: a commit answers it"
    )
    assert any(line.endswith(reran) for line in _log(root))


def test_a_missing_skill_stops_a_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    home = tmp_path / "home"
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("MF_SHIP_AGENT")
    conduct["main"].__globals__["_executor_missing"] = lambda name: False
    names = sorted(path.name for path in (_REPO / "skills").glob("mf-*"))
    assert "mf-ship" in names
    for folder in layout.SKILLS.values():
        (home / folder).mkdir(parents=True)
        for name in names:
            (home / folder / name).symlink_to(_REPO / "skills" / name)

    (home / layout.SKILLS["claude"] / "mf-ship").unlink()
    capsys.readouterr()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )
    assert capsys.readouterr().out.strip() == (
        "run: cannot run — mf-ship is not linked; make install-skills"
    )
    assert not (root / ".minions" / "runs").exists()

    conduct["_unlinked"]("codex")
    (home / layout.SKILLS["codex"] / "mf-build").unlink()
    with pytest.raises(conduct["Stop"], match="mf-build is not linked"):
        conduct["_unlinked"]("codex")
    conductor = conduct["Run"](root, "claude")
    conductor.probe("codex")
    assert conductor.halts == [
        (
            "run",
            "probe-codex — run: cannot run — mf-build is not linked;"
            " make install-skills",
        )
    ]

    (home / layout.SKILLS["claude"] / "mf-ship").symlink_to(_REPO / "skills/mf-ship")
    other = tmp_path / "other" / "skills" / "mf-build"
    (home / layout.SKILLS["codex"] / "mf-build").symlink_to(other)
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_unlinked"]("claude")
    assert str(stop.value) == (
        "run: cannot run — the mf-* links point into more than one tree:"
        " ~/.agents/skills/mf-build; make install-skills"
    )


@pytest.mark.parametrize(
    ("executor", "folder", "missing"),
    [("claude", ".claude/skills", "mf-ship"), ("codex", ".agents/skills", "mf-build")],
)
def test_a_skill_is_looked_for_in_each_hosts_spelled_folder(
    monkeypatch: pytest.MonkeyPatch, executor: str, folder: str, missing: str
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    for skill in (_REPO / "skills").glob("mf-*"):
        if skill.is_dir() and skill.name != missing:
            (Path.home() / folder / skill.name).mkdir(parents=True)
    with pytest.raises(conduct["Stop"], match=f"— {missing} is not linked"):
        conduct["_unlinked"](executor)


@pytest.mark.slow
def test_a_run_marks_itself_live(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    mark = Path.home() / ".mf-ship-origin" / "live" / layout.digest(root)
    seen: list[str | None] = []

    def ship(self: object) -> int:
        seen.append(mark.read_text() if mark.is_file() else None)
        return 0

    conduct["Run"].ship = ship

    def run() -> None:
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == 0
        )

    run()
    assert seen == [f"{os.getpid()}\n"]
    assert not mark.exists()

    (root / "stray.txt").write_text("")
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )
    assert not mark.exists()
    (root / "stray.txt").unlink()

    claim = conduct["_claim"]
    active = root / ".minions" / "runs" / "active"
    active.mkdir(parents=True)
    conduct["run"].__globals__["_claim"] = lambda path: "none"
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )
    assert not mark.exists()
    conduct["run"].__globals__["_claim"] = claim
    active.rmdir()

    other = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    try:
        mark.write_text(f"{other.pid}\n")
        run()
        assert seen[-1] == f"{other.pid}\n"
        assert mark.read_text() == f"{other.pid}\n"
    finally:
        other.kill()
        other.wait()

    shutil.rmtree(mark.parent)
    mark.parent.write_text("")
    run()
    assert seen[-1] is None


@pytest.mark.slow
def test_the_last_run_moves_the_links(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    pin = runpy.run_path(str(_SCRIPT.with_name("pin.py")))
    root = _primary(tmp_path)
    mf = tmp_path / "mf"
    mf.mkdir()
    _git(mf, "init", "-q", "-b", "main")
    _commit(mf, {"skills/mf-build/SKILL.md": "1\n"}, "v1")
    _git(mf, "tag", "v0.1.0")
    _commit(mf, {"skills/mf-build/SKILL.md": "2\n"}, "v2")
    _git(mf, "tag", "v0.2.0")
    data = Path(os.environ["XDG_DATA_HOME"]) / "minionsfactory"
    links = [Path.home() / folder / "mf-build" for folder in layout.SKILLS.values()]
    assert pin["install"](mf, "v0.1.0") == "pin: linked v0.1.0"
    other = Path.home() / ".mf-ship-origin" / "live" / "other"
    other.parent.mkdir()
    other.write_text(f"{os.getpid()}\n")
    assert pin["install"](mf, "v0.2.0") == "pin: pending v0.2.0 — a run is live"

    def run() -> list[str]:
        capsys.readouterr()
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
            == 0
        )
        return capsys.readouterr().out.splitlines()

    assert run()[1:] == []
    assert _log(root)[0].endswith(" · versions none · mf v0.1.0 · pending v0.2.0")
    assert [os.readlink(link) for link in links] == [
        str(data / "v0.1.0" / "skills" / "mf-build")
    ] * 2

    other.unlink()
    assert run()[1:] == ["pin: moved to v0.2.0"]
    assert [os.readlink(link) for link in links] == [
        str(data / "v0.2.0" / "skills" / "mf-build")
    ] * 2
    assert not (Path.home() / ".mf-ship-origin" / "pending").exists()


@pytest.mark.slow
def test_a_run_builds_each_pinned_scripts_environment_before_its_first_thread(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0112-uv-race design D2. No lower layer reaches `Run.ship()`'s order.
    # T2: the three-version test runs ten 3-cut rounds at 221 s; one cut keeps
    # this order proof at seconds, and its fake-uv records are read per run.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert _run_claude(conduct, root, monkeypatch) == 0

    records = _synced()
    scripts = _pinned(_REPO / "skills")
    assert [record["argv"] for record in records] == [
        ["sync", "--script", str(script)] for script in scripts
    ]
    assert [record["calls"] for record in records] == [0] * len(scripts)
    assert all(a["end"] <= b["start"] for a, b in itertools.pairwise(records))
    assert "release 0001-todo" in _calls(calls)


@pytest.mark.slow
def test_a_failed_environment_build_halts_the_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # Why: 0112-uv-race design D2.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    skills = _REPO / "skills"
    first = _pinned(skills)[0].name
    monkeypatch.setenv("FAKE_UV_EXIT", "1")
    monkeypatch.setenv("FAKE_UV_STDERR", "\nerror: no environment")

    assert _run_claude(conduct, root, monkeypatch) == 1

    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    halt = (
        f" · run · halt — uv sync --script {first} failed: error: no environment"
        " · cause run\n"
    )
    assert halt in log
    assert len(_synced()) == 1
    assert _calls(calls) == []

    # A silent failure names its exit; a hung build, its timeout; no `uv`, its error.
    sync = conduct["_sync_scripts"]
    monkeypatch.delenv("FAKE_UV_STDERR")
    assert sync(root, [skills]) == f"uv sync --script {first} failed: exit 1"
    monkeypatch.setenv("FAKE_UV_SLEEP", "5")
    sync.__globals__["SYNC_SECONDS"] = 0.2
    assert sync(root, [skills]) == f"uv sync --script {first} failed: timed out"
    monkeypatch.setenv("PATH", str(tmp_path / "no-uv"))
    why = sync(root, [skills])
    assert why == f"uv sync --script {first} failed: No such file or directory"


@pytest.mark.slow
def test_a_re_pin_builds_the_new_releases_environments(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    # Why: 0112-uv-race design D2, the seam of the re-pin.
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    skills = tmp_path / "v9.9.9" / "skills"
    (skills / "mf-new" / "scripts").mkdir(parents=True)
    for name in ("a.py", "b.py"):
        (skills / "mf-new" / "scripts" / name).write_text("# /// script\n# ///\n")
    (skills / "mf-new" / "scripts" / "plain.py").write_text("print(1)\n")
    moves: list[int] = []

    def move(mine: Path | None) -> str:
        moves.append(time.time_ns())
        return "pin: moved to v9.9.9"

    def trees() -> dict[Path, list[str]]:
        return {skills: []} if moves else {}

    stub = {**conduct["_pin"](), "move": move, "trees": trees}
    conduct["run"].__globals__["_pin"] = lambda: stub

    assert _run_claude(conduct, root, monkeypatch) == 0

    new = [str(script) for script in _pinned(skills)]
    records = _synced()
    built = [record for record in records if record["argv"][2] in new]
    assert [record["argv"][2] for record in built] == new
    assert all(record["start"] >= moves[0] for record in built)
    assert len(records) > len(built)

    # A build that fails after the move prints why and changes no exit.
    def failing(mine: Path | None) -> str:
        monkeypatch.setenv("FAKE_UV_EXIT", "1")
        monkeypatch.setenv("FAKE_UV_STDERR", "error: gone")
        return move(mine)

    stub["move"] = failing
    capsys.readouterr()
    assert _run_claude(conduct, root, monkeypatch) == 0
    assert "run: uv sync --script a.py failed: error: gone" in capsys.readouterr().out


@pytest.mark.slow
def test_a_stale_claim_is_cleared(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    active = root / ".minions" / "runs" / "active"
    active.mkdir(parents=True)

    def status() -> list[str]:
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 0
        return capsys.readouterr().out.strip().splitlines()

    stale = ["run · stale — a run clears it, or stops naming why", "0001-todo · build"]
    assert status() == stale
    dead = subprocess.Popen([sys.executable, "-c", "pass"])
    dead.wait()
    (active / "pid").write_text(str(dead.pid))
    assert status() == stale

    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text("Thu Jan  1 00:00:00 1970\n")
    assert status() == stale
    (active / "pid").write_text("9" * 30)
    assert status() == stale
    (active / "pid").write_text(str(os.getpid()))
    (active / "start").write_text(_lstart(os.getpid()))
    assert status() == ["run · live", "0001-todo · build"]
    capsys.readouterr()
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )
    assert "a run is live" in capsys.readouterr().out
    assert _calls(calls) == []

    (active / "pid").write_text(str(dead.pid))
    executor = tmp_path / "claude"
    group = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(group.pid, str(executor), _GROUP_START)
    (active / str(group.pid)).write_text(_lstart(group.pid))
    recycled = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(recycled.pid, str(executor), _GROUP_START)
    (active / str(recycled.pid)).write_text("Thu Jan  1 00:00:00 1970\n")
    unstamped = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(unstamped.pid, str(executor), _GROUP_START)
    (active / str(unstamped.pid)).touch()
    (active / "0").touch()
    (active / "7").mkdir()
    (active / "8").write_bytes(b"\xff")
    claims: list[str] = []
    ship = conduct["Run"].ship

    def spy(conductor: object) -> int:
        claims.append(conduct["_claim"](active))
        return ship(conductor)

    with monkeypatch.context() as patch:
        patch.setattr(conduct["Run"], "ship", spy)
        assert (
            _main(conduct, root, "run", "--executor", "claude", monkeypatch=patch) == 0
        )
    assert claims == ["live"]
    assert group.wait(timeout=10) == -signal.SIGKILL
    assert (recycled.poll(), unstamped.poll()) == (None, None)
    recycled.kill()
    unstamped.kill()
    assert "release 0001-todo" in _calls(calls)
    assert not active.exists()

    active.mkdir()
    (active / "pid").write_text(str(dead.pid))
    foreign = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(foreign.pid, "sleep", _GROUP_START)
    (active / str(foreign.pid)).write_text(_lstart(foreign.pid))
    sibling = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(sibling.pid, str(executor), _GROUP_START)
    (active / str(sibling.pid)).write_text(_lstart(sibling.pid))
    with pytest.raises(conduct["Stop"], match=f"group {foreign.pid} .*no executor"):
        conduct["_clear"](active)
    assert sibling.wait(timeout=10) == -signal.SIGKILL
    assert foreign.poll() is None
    assert (active / str(foreign.pid)).is_file()
    capsys.readouterr()
    detach = ("run", "--executor", "claude", "--detach")
    assert _main(conduct, root, *detach, monkeypatch=monkeypatch) == 2
    assert f"group {foreign.pid} " in capsys.readouterr().out
    assert foreign.poll() is None
    assert (active / str(foreign.pid)).is_file()
    foreign.kill()
    foreign.wait(timeout=10)
    conduct["_clear"](active)
    assert not active.exists()

    active.mkdir()
    (active / "pid").write_text(str(dead.pid))
    refusing = subprocess.Popen(["sleep", "60"], start_new_session=True)
    _register(refusing.pid, str(executor), _GROUP_START)
    (active / str(refusing.pid)).write_text(_lstart(refusing.pid))
    held = (active / "pid", active / str(refusing.pid))

    def refuse(group: int, _: int) -> None:
        raise PermissionError(1, "not permitted", str(group))

    with monkeypatch.context() as patch:
        patch.setattr(os, "killpg", refuse)
        with pytest.raises(
            conduct["Stop"], match=f"group {refusing.pid} survives"
        ) as stopped:
            conduct["_clear"](active)
    assert stopped.value.code == 2
    assert all(path.exists() for path in held)
    with monkeypatch.context() as patch:
        patch.setenv("PATH", _no_ps(tmp_path), prepend=os.pathsep)
        with pytest.raises(conduct["Stop"], match=f"read pid {refusing.pid},"):
            conduct["_clear"](active)
    assert all(path.exists() for path in held)
    refusing.kill()
    for process in (recycled, unstamped, refusing):
        process.wait(timeout=10)


def test_the_liveness_probe_sends_signal_zero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.setenv("PATH", _no_ps(tmp_path), prepend=os.pathsep)
    sent: list[tuple[int, int]] = []
    answer: list[type[OSError] | None] = [None]

    def kill(pid: int, sig: int) -> None:
        sent.append((pid, sig))
        if answer[0] is not None:
            raise answer[0](1, "probe")

    monkeypatch.setattr(os, "kill", kill)

    answer[0] = ProcessLookupError
    assert conduct["_started"](4242) == ""
    assert sent == [(4242, 0)]
    for error in (None, PermissionError):
        answer[0] = error
        with pytest.raises(conduct["Stop"], match="ps cannot read pid 4242") as stop:
            conduct["_started"](4242)
        assert stop.value.code == 2
    assert sent == [(4242, 0)] * 3


def test_a_claim_naming_a_low_group_signals_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    active = tmp_path / "active"
    active.mkdir()
    for group in (0, 1):
        _register(group, "claude", _GROUP_START)
        (active / str(group)).write_text(_GROUP_START)
    signalled: list[tuple[int, int]] = []
    # With no guard, group 0 is the test runner's own.
    monkeypatch.setattr(os, "killpg", lambda pid, sig: signalled.append((pid, sig)))
    conduct["_clear"](active)
    assert signalled == []
    assert not active.exists()


def test_bounded_reads_only_a_regular_file_of_the_cap(tmp_path: Path) -> None:
    conduct = _conduct()
    bounded, cap = conduct["_bounded"], conduct["READ_BYTES"]
    pipe = tmp_path / "pipe"
    os.mkfifo(pipe)
    read: list[str | None] = []
    # A pipe opened blocking waits for a writer: the join bounds a red run.
    reader = threading.Thread(target=lambda: read.append(bounded(pipe)), daemon=True)
    reader.start()
    reader.join(timeout=10)
    assert not reader.is_alive()
    assert read == [None]
    over = tmp_path / "over"
    over.write_text("a" * (cap + 1))
    small = tmp_path / "small"
    small.write_text("a\n")
    link = tmp_path / "link"
    link.symlink_to(small)
    assert (bounded(over), bounded(link)) == (None, None)
    full = tmp_path / "full"
    full.write_text("a" * cap)
    assert bounded(full) == "a" * cap


def test_case_j_bounded_reads_a_relative_path_in_the_folder_held(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0136-status-log design, the pin.
    bounded = _conduct()["_bounded"]
    folder = tmp_path / "folder"
    folder.mkdir()
    (folder / "a.txt").write_text("the folder's\n")
    (tmp_path / "a.txt").write_text("the cwd's\n")
    monkeypatch.chdir(tmp_path)
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    try:
        assert bounded("a.txt", fd) == "the folder's\n"
    finally:
        os.close(fd)
    assert bounded("a.txt") == "the cwd's\n"


def test_case_o_only_a_halt_on_the_run_folders_lock_is_the_lock_stage(
    tmp_path: Path,
) -> None:
    # Why: 0136-status-log design, the pin; the twin of the stale-lock test's line.
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True)
    version = conduct["find_version"](root, "0001-todo")
    for why, stage in (
        ("waited 2 minutes for .minions/debt.lock", "converge"),
        ("waited 2 minutes for debt.lock", "converge-halted"),
    ):
        log.write_text(f"# t\n\n## Run 1 — d\n10:00:00 · round 1 · halt — {why}\n")
        assert conduct["stage_of"](root, version)[0] == stage, why


def _debt_halted(tmp_path: Path, detail: str) -> tuple[Path, Path, str, Any]:
    """Return a primary, its version's tree, the halt's line, and the stage reader."""
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True)
    line = f"10:00:00 · round 1 · halt — {detail}"
    log.write_text(f"# t\n\n## Run 1 — d\n{line}\n")
    version = conduct["find_version"](root, "0001-todo")
    return root, tree, line, lambda: conduct["stage_of"](root, version)


def test_a_bad_card_halt_resumes_once_the_pool_reads_clean(tmp_path: Path) -> None:
    where = f"{layout.debt_rel()}/0001-r1.md"
    root, tree, line, stage = _debt_halted(
        tmp_path, f"debt step · unreadable — {where}: it is no card's name"
    )
    bad = tree / where
    bad.parent.mkdir(parents=True)
    bad.write_text("x\n")
    assert stage() == ("converge-halted", line)
    bad.unlink()
    old = root / ".minions"
    (old / "debt.md").write_text("# Debt\n")
    (old / "backlog.md").write_text("# Backlog\n")
    assert stage() == ("converge-halted", line)
    (old / "backlog.md").unlink()
    card = f"{layout.debt_rel()}/0200-S1.md"
    (tree / card).write_text("- **0200·S1 — x**\n")
    assert stage() == ("converge-halted", line)
    _git(tree, "add", card)
    _git(tree, "commit", "-q", "-m", "a card the pool holds")
    resumed = ("converge", "halted on a debt entry that is gone: resumes at Step 9")
    assert stage() == resumed


def test_a_failed_commit_in_the_debt_step_stays_halted(tmp_path: Path) -> None:
    root, tree, line, stage = _debt_halted(
        tmp_path, "debt step — git commit failed: no name"
    )
    assert stage() == ("converge-halted", line)
    head = _git(tree, "rev-parse", "HEAD").strip()
    halt = f"{line} · head {head}"
    folder = root / ".minions" / "changes" / "0001-todo"
    (folder / "status_log.md").write_text(
        f"# t\n\n## Run 1 — d\n{halt}\n10:00:00 · round 1 · start — base a\n"
    )
    for role in ("conformance", "adversarial"):
        text = f"---\nverdict: clean\nhead: {head}\nround: 1\n---\n"
        (folder / f"{role}.md").write_text(text)
    _git(tree, "commit", "-q", "--allow-empty", "-m", "a commit past the halt")
    assert stage() == ("converge-halted", halt)


@pytest.mark.slow
def test_a_status_log_link_or_fifo_halts_the_stage_and_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0136-status-log design D5.
    conduct = _conduct()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True)
    version = conduct["find_version"](root, "0001-todo")
    missing = conduct["stage_of"](root, version)
    said = "conduct: halt — .minions/changes/0001-todo/status_log.md is a link"
    outside = tmp_path / "outside.md"
    outside.write_text("# t\n\n## Run 1 — d\n10:00:00 · round 1 · done — ok\n")
    for plant in (lambda: log.symlink_to(outside), lambda: os.mkfifo(log)):
        plant()
        with pytest.raises(conduct["Stop"]) as stopped:
            conduct["stage_of"](root, version)
        assert (stopped.value.code, str(stopped.value)) == (1, said)
        capsys.readouterr()
        assert _main(conduct, root, "status", monkeypatch=monkeypatch) == 1
        assert capsys.readouterr().out.strip() == said
        log.unlink()

    assert conduct["stage_of"](root, version) == missing


@pytest.mark.slow
def test_a_refused_status_log_at_the_start_halts_its_version_alone(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # No lower layer reaches `Run.ship()`'s start scan, and no run test plants a log.
    # Why: 0136-status-log converge card S2.
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [x] 1 — Todo\n")
    _version(root, "0002-marks", "- [ ] 1 — Marks\n")
    marks = root / ".minions" / "changes" / "0002-marks"
    marks.mkdir(parents=True)
    (marks / "models.toml").write_text("[converge]\nskip = true\n")
    log = root / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True)
    outside = tmp_path / "outside.md"
    outside.write_text("# t\n")
    log.symlink_to(outside)

    assert _run_claude(conduct, root, monkeypatch) == 1

    seen = _calls(calls)
    assert "release 0002-marks" in seen
    assert not any(call.endswith(" 0001-todo") for call in seen)
    lines = _log(root)
    said = "conduct: halt — .minions/changes/0001-todo/status_log.md is a link"
    assert any(
        line.endswith(f" · 0001-todo · halt — {said} · cause other") for line in lines
    )
    closing = " · run · halt — halted 0001-todo · blocked none · released v0.1.0"
    assert closing in lines[-1]
    assert outside.read_text() == "# t\n"


def _status_log(tmp_path: Path, text: str) -> Path:
    log = tmp_path / ".minions" / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(text)
    return log


def test_case_q_the_readers_of_the_status_log_as_they_stand(tmp_path: Path) -> None:
    # Why: 0136-status-log design, the pin.
    conduct = _conduct()
    runs, change = tmp_path / ".minions", "0001-todo"
    end, marked = conduct["_run_end"], conduct["_run_marked"]
    started, is_event = conduct["_run_started"], conduct["_is_event"]
    assert (end(runs, change), marked(runs, change, "grant")) == (None, False)
    assert not started(runs, change)

    halt = "10:00:00 · round 1 · halt — x"
    _status_log(tmp_path, f"# t\n\n## Run 2 — d · grant  \n\n  {halt}  \n")
    assert end(runs, change) == halt
    assert marked(runs, change, "grant")
    for heading in ("## Run 2 — d · regrant", "## Run 2 — d · grant · x"):
        _status_log(tmp_path, f"# t\n\n{heading}\n{halt}\n")
        assert not marked(runs, change, "grant"), heading

    start = "10:00:00 · round 1 · start — base a"
    _status_log(tmp_path, f"# t\n\n## Run 2 — d\n{halt}\n\n{start}\n")
    assert started(runs, change)
    _status_log(tmp_path, f"# t\n\n## Run 2 — d\n{halt}\n## Run 1 — d\n{start}\n")
    assert not started(runs, change)
    # A run just opened over an older one is a run of no event: its own heading.
    _status_log(tmp_path, f"# t\n\n## Run 3 — d\n\n## Run 2 — d\n{halt}\n")
    assert end(runs, change) == "## Run 3 — d"

    log = _status_log(tmp_path, "")
    outside = tmp_path / "outside.md"
    outside.write_text(f"# t\n\n## Run 3 — d · grant\n{start}\n")
    log.unlink()
    log.symlink_to(outside)
    for reader in (end, started):
        with pytest.raises(conduct["Stop"], match=r"status_log\.md is a link"):
            reader(runs, change)
    with pytest.raises(conduct["Stop"], match=r"status_log\.md is a link"):
        marked(runs, change, "grant")

    for line, name, holds in (
        ("10:00:00 · round 1 · done — ok", "done", True),
        ("10:00:00 · round 1 · done", "done", True),
        ("10:00:00 · round 1 · predone — ok", "done", False),
        ("10:00:00 · round 1 · halt — a · done — b", "done", False),
    ):
        assert is_event(line, name) == holds, line


def test_case_r_a_buried_done_is_read_to_the_next_heading_past_blank_lines(
    tmp_path: Path,
) -> None:
    # Why: 0136-status-log design, the pin.
    buried = _conduct()["_buried_done"]
    runs, change = tmp_path / ".minions", "0001-todo"
    debt, done = "10:01:00 · round 1 · debt — d", "10:00:00 · round 1 · done — ok"
    old = "## Run 1 — d\n10:00:00 · round 3 · done — old\n"
    _status_log(tmp_path, f"# t\n\n## Run 2 — d\n{debt}\n\n{done}\n\n{old}")
    assert buried(runs, change) == done
    _status_log(tmp_path, f"# t\n\n## Run 2 — d\n{debt}\n{old}")
    assert buried(runs, change) is None
    _status_log(tmp_path, f"# t\n\n## Run 2 — d\n{done}\n{debt}\n")
    assert buried(runs, change) is None


def test_case_s_a_restamp_keeps_a_two_digit_round_or_takes_round_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: 0136-status-log design, the pin.
    restamp = _conduct()["_restamp"]
    runs, change = tmp_path / ".minions", "0001-todo"
    for buried, round_ in (
        ("10:00:00 · round 12 · done — ok", "round 12"),
        ("10:00:00 · done — ok", "round 1"),
    ):
        log = _status_log(
            tmp_path, f"# t\n\n## Run 1 — d\n10:01:00 · round 12 · debt — d\n{buried}\n"
        )
        assert restamp(runs, change, buried) == 0
        top = log.read_text().splitlines()[3]
        assert top.endswith(f" · {round_} · done — re-stamped by the run"), top
        capsys.readouterr()


def test_a_restamp_through_a_linked_change_folder_stamps_nothing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    # Why: card 0109·S1; 0136-status-log design D7.
    restamp = _conduct()["_restamp"]
    runs, change = tmp_path / ".minions", "0001-todo"
    outside = tmp_path / "outside"
    outside.mkdir()
    (runs / "changes").mkdir(parents=True)
    (runs / "changes" / change).symlink_to(outside)
    assert restamp(runs, change, "10:00:00 · round 1 · done — ok") == 2
    printed = capsys.readouterr().out
    assert printed.startswith("stamp: cannot stamp — "), printed
    assert "status_log.md: " in printed
    assert list(outside.iterdir()) == []


def test_a_status_log_read_error_other_than_a_link_is_raised(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0136-status-log design D5.
    conduct = _conduct()
    _status_log(tmp_path, "# t\n")

    def denied(path: Path) -> str:
        raise PermissionError(errno.EACCES, "denied", str(path))

    monkeypatch.setattr(conduct["mflib"].statefile, "read", denied)
    with pytest.raises(PermissionError):
        conduct["_log_text"](tmp_path / ".minions", "0001-todo")


@pytest.mark.slow
def test_a_usage_limit_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake("dies-limit")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert any(
        line.endswith(
            " · 0001-todo · halt — build worker exit 1 · stopped by a usage limit"
            " · resets 5:50pm (Europe/Athens) · cause limit"
        )
        for line in _log(root)
    )


def test_a_codex_log_reads_as_json(tmp_path: Path) -> None:
    conduct = _conduct()
    log = tmp_path / "codex.log"

    def events(*lines: object) -> Path:
        started = {"type": "thread.started", "thread_id": "t"}
        log.write_text("".join(json.dumps(e) + "\n" for e in (started, *lines)))
        return log

    def command(code: int, output: str) -> object:
        item = {
            "type": "command_execution",
            "command": "rm -rf ~/x",
            "aggregated_output": output,
            "exit_code": code,
            "status": "failed",
        }
        return {"type": "item.completed", "item": item}

    refused = "rm: ~/x: Operation not permitted"
    assert conduct["denials"](events(command(1, refused))) == ["Bash(rm -rf ~/x)"]
    # Twin: a failed command the sandbox did not refuse, and a refusal text that
    # exited 0, are no denials.
    assert conduct["denials"](events(command(1, "rm: ~/x: No such file"))) == []
    assert conduct["denials"](events(command(0, refused))) == []
    log.write_text(f'{{"item": "{refused}", cut\n')
    assert conduct["denials"](log) == []

    limit = "You've hit your usage limit. Try again at 5:50 PM."
    failed = {"type": "turn.failed", "error": {"message": limit}}
    assert conduct["usage_limit"](events(failed)) == (
        " · stopped by a usage limit · resets 5:50 PM"
    )
    error = {"type": "error", "message": "Usage limit reached; try again in 3 hours"}
    assert conduct["usage_limit"](events(error)) == (
        " · stopped by a usage limit · resets 3 hours"
    )
    bare = {"type": "turn.failed", "error": {"message": "You hit your usage limit"}}
    assert conduct["usage_limit"](events(bare)) == " · stopped by a usage limit"
    other = {"type": "turn.failed", "error": {"message": "stream disconnected"}}
    assert conduct["usage_limit"](events(other)) == ""
    # A line that names a limit and is no JSON is passed over.
    log.write_text("usage limit, cut {\n" + json.dumps(failed) + "\n")
    assert conduct["usage_limit"](log) == " · stopped by a usage limit · resets 5:50 PM"

    call = {"type": "mcp_tool_call", "server": "pencil", "tool": "draw"}
    mcp = [{"type": kind, "item": call} for kind in ("item.started", "item.completed")]
    assert conduct["mcp_started"]("codex", events(*mcp)) == (
        "codex started an MCP server: pencil"
    )
    usage = {"input_tokens": 1, "cached_input_tokens": 0, "output_tokens": 1}
    turn = {"type": "turn.completed", "usage": usage}
    assert conduct["mcp_started"]("codex", events(command(1, refused), turn)) is None


def test_the_codex_limit_data_is_read_from_its_rollout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    window, thread_id, rollout_of = (
        conduct["Window"],
        conduct["_thread_id"],
        conduct["_rollout"],
    )
    home = tmp_path / "codex-home"
    sessions = home / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    clock = [time.time() + 1000]

    def rollout(thread: str, *events: object) -> Path:
        path = sessions / f"rollout-2026-11-08T10-00-00-{thread}.jsonl"
        path.write_text("".join(json.dumps(e) + "\n" for e in events))
        clock[0] += 10
        os.utime(path, (clock[0], clock[0]))
        return path

    def limits(**windows: tuple[object, object] | None) -> dict[str, object]:
        rates = {
            name: {"used_percent": used, "window_minutes": 300, "resets_at": resets}
            for name, pair in windows.items()
            if pair
            for used, resets in [pair]
        }
        payload = {"type": "token_count", "rate_limits": rates}
        return {"type": "event_msg", "payload": payload}

    def log_of(thread: object, *lines: object) -> Path:
        started = {"type": "thread.started", "thread_id": thread}
        log = tmp_path / "codex.log"
        log.write_text("".join(json.dumps(e) + "\n" for e in (started, *lines)))
        return log

    # The home: CODEX_HOME, else ~/.codex.
    assert layout.codex_home() == home
    monkeypatch.delenv("CODEX_HOME")
    monkeypatch.setenv("HOME", str(tmp_path / "operator"))
    assert layout.codex_home() == tmp_path / "operator" / ".codex"
    monkeypatch.setenv("CODEX_HOME", str(home))

    # The thread: the first `thread.started`'s id, when it is a plain token.
    log = tmp_path / "thread.log"
    two = [{"type": "thread.started", "thread_id": t} for t in ("abc-123", "other")]
    garbled = '{"type": "thread.started", cut\n'
    log.write_text(garbled + "".join(json.dumps(e) + "\n" for e in two))
    assert thread_id(log) == "abc-123"
    assert thread_id(log_of("../x*")) is None
    assert thread_id(log_of(5)) is None
    log.write_text(json.dumps({"type": "turn.completed"}) + "\n")
    assert thread_id(log) is None

    # The rollout: the one the thread names, else the newest; no link, no file, none.
    first = rollout("a", limits(primary=(10, 1)))
    second = rollout("b", limits(primary=(20, 2)))
    assert rollout_of("a") == first
    assert rollout_of(None) == second
    assert rollout_of("c") is None
    (sessions / "rollout-2026-11-08T10-00-00-s.jsonl").symlink_to(first)
    assert rollout_of("s") is None
    monkeypatch.setenv("CODEX_HOME", str(tmp_path / "empty"))
    assert rollout_of(None) is None
    monkeypatch.setenv("CODEX_HOME", str(home))

    # The windows: the last `token_count` with an object `rate_limits`, a window
    # whose numbers are no numbers left out.
    path = rollout(
        "w",
        limits(primary=(10, 100)),
        {"type": "event_msg", "payload": {"type": "agent_message"}},
        limits(primary=(20, 200), secondary=(50, 300)),
        {"type": "event_msg", "payload": {"type": "token_count", "rate_limits": None}},
    )
    with path.open("a") as lines:
        lines.write('{"payload": {"type": "token_count"\n')
    windows = conduct["_windows"]
    assert windows(path) == {"primary": window(20, 200), "secondary": window(50, 300)}
    skewed = rollout("x", limits(primary=("20", 200), secondary=(True, 300)))
    assert windows(skewed) == {}
    mixed = rollout("y", limits(primary=("20", 200), secondary=(50, 300)))
    assert windows(mixed) == {"secondary": window(50, 300)}
    assert windows(None) == {}
    assert windows(tmp_path / "missing") == {}

    # The next clock time after now, today or tomorrow; text that is no time, none.
    next_clock = conduct["_next_clock"]
    ten = time.mktime((2026, 11, 8, 10, 0, 0, 0, 0, -1))
    six = time.mktime((2026, 11, 8, 18, 0, 0, 0, 0, -1))
    today = time.mktime((2026, 11, 8, 17, 50, 0, 0, 0, -1))
    tomorrow = time.mktime((2026, 11, 9, 17, 50, 0, 0, 0, -1))
    assert next_clock("5:50 PM", ten) == today
    assert next_clock("5:50 pm", six) == tomorrow
    assert next_clock("3 hours", ten) is None

    # The reset: the latest window at 100%, else the most used, else the text, never.
    reset_at = conduct["_reset_at"]
    rollout("t1", limits(primary=(100, 500), secondary=(60, 900)))
    assert reset_at(log_of("t1"), ten) == 500
    rollout("t2", limits(primary=(100, 500), secondary=(100, 900)))
    assert reset_at(log_of("t2"), ten) == 900
    rollout("t3", limits(primary=(40, 500), secondary=(70, 900)))
    assert reset_at(log_of("t3"), ten) == 900
    failed = {
        "type": "turn.failed",
        "error": {"message": "usage limit. Try again at 5:50 PM."},
    }
    assert reset_at(log_of("t4", failed), ten) == today
    unnamed = {
        "type": "turn.failed",
        "error": {"message": "usage limit. Try again in 3 hours"},
    }
    assert reset_at(log_of("t4", unnamed), ten) == float("inf")
    assert reset_at(log_of("t4"), ten) == float("inf")

    # The headroom: the newest rollout's latest-resetting window at 90% or more, still
    # ahead, with its name.
    headroom = conduct["_headroom"]
    assert headroom(ten) is None
    rollout("h1", limits(primary=(92, ten + 600)))
    assert headroom(ten) == (ten + 600, "5-hour")
    assert headroom(ten + 700) is None
    rollout("h2", limits(primary=(89, ten + 600), secondary=(95, ten + 600)))
    assert headroom(ten) == (ten + 600, "weekly")
    rollout("h3", limits(secondary=(95, ten + 600)))
    assert headroom(ten) == (ten + 600, "weekly")
    rollout("h4", limits(primary=(10, ten + 600), secondary=(98, ten + 9000)))
    assert headroom(ten) == (ten + 9000, "weekly")
    rollout("h5", limits(primary=(95, ten + 900), secondary=(91, ten + 500)))
    assert headroom(ten) == (ten + 900, "5-hour")


def test_run_refuses_without_worktrees_declared(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    calls = fake()
    root = _primary(tmp_path, agents="# agents\n")
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 2
    )

    assert capsys.readouterr().out.strip() == (
        "run: cannot run — AGENTS.md declares no **Worktrees:**"
    )
    assert _calls(calls) == []
    assert not (root / ".minions" / "runs").exists()


@pytest.mark.slow
def test_a_claude_worker_starts_in_the_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path, agents=_WORKTREES + "- **Ship network:** `ghcr.io`\n")
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    repo = (root, root / ".git")

    def settings() -> dict[str, Any]:
        command = conduct["argv"]("claude", "Do it.", root, None, None, repo)
        return json.loads(command[command.index("--settings") + 1])

    assert settings() == {
        "sandbox": {
            "enabled": True,
            "failIfUnavailable": True,
            "allowUnsandboxedCommands": False,
            "filesystem": {
                "allowWrite": [str(root), str(tree), str(root / ".git")],
                "denyRead": list(conduct["SECRETS"]),
            },
            "credentials": {
                "envVars": [
                    {"name": name, "mode": "deny"} for name in conduct["TOKENS"]
                ],
            },
            "network": {"allowedDomains": [*conduct["NETWORK"], "ghcr.io"]},
        },
        "enabledPlugins": {},
        "outputStyle": "default",
        "autoMemoryEnabled": False,
        "attribution": {"sessionUrl": False},
    }
    # A plain-text store is a credential, and a registry that takes writes is a way out.
    assert "~/.git-credentials" in conduct["SECRETS"]
    assert "~/.codex/auth.json" in conduct["SECRETS"]
    assert "registry.npmjs.org" not in conduct["NETWORK"]
    assert {"name": "NPM_TOKEN", "mode": "deny"} in (
        settings()["sandbox"].get("credentials", {}).get("envVars", [])
    )
    # A project's settings and `.mcp.json` are worker-written, and run at a start.
    command = conduct["argv"]("claude", "Do it.", root, None, None, repo)
    assert command[command.index("--setting-sources") + 1] == "user"
    # No MCP server starts, the operator's own included.
    assert command.index("--strict-mcp-config") < command.index("--allowedTools")
    assert "--mcp-config" not in command
    lean = command.index("--exclude-dynamic-system-prompt-sections")
    assert lean < command.index("--allowedTools")

    # The conductor's uv environment is not the worker's `.venv`, and each worker's
    # temp folder stands inside its sandbox.
    monkeypatch.setenv("VIRTUAL_ENV", str(tmp_path / "conductor-venv"))
    scratch = root / ".minions" / "tmp"
    for executor in ("claude", "codex"):
        shutil.rmtree(scratch, ignore_errors=True)
        command = conduct["argv"](executor, "Do it.", root, None, None, repo)
        prefix = command[: command.index(executor)]
        shown = subprocess.run([*prefix, "env"], capture_output=True, text=True)
        assert "UV_CACHE_DIR=" in shown.stdout
        if executor == "claude":
            assert f"TMPDIR={scratch}\n" in shown.stdout
            assert scratch.is_dir()
        else:
            temp = conduct["_temp_of"](command)
            assert f"TMPDIR={temp}\n" in shown.stdout
            assert f"TMPPREFIX={temp}/zsh\n" in shown.stdout
            assert temp.is_dir() and not scratch.exists()
        assert "VIRTUAL_ENV=" not in shown.stdout

    # No worker binds loopback, and a leftover line halts.
    assert "allowLocalBinding" not in settings()["sandbox"]["network"]
    (root / "AGENTS.md").write_text("- **Ship loopback:** yes — the gate serves\n")
    with pytest.raises(conduct["Stop"]) as stop:
        settings()
    assert stop.value.code == 1
    assert str(stop.value) == (
        "conduct: halt — AGENTS.md: Ship loopback: was removed"
        " (change 0056-loopback-removal): delete the line"
    )

    for value in ("*.example.com", "example.com/simple", "https://example.com"):
        (root / "AGENTS.md").write_text(f"- **Ship network:** `{value}`\n")
        with pytest.raises(conduct["Stop"]) as stop:
            settings()
        assert stop.value.code == 1
        assert value in str(stop.value)


def test_a_worker_git_signs_nothing_over_a_host_that_signs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Why: 0137-cloud-session design D3.
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    repo = (root, root / ".git")
    prefixes: dict[str, list[str]] = {}
    for executor in ("claude", "codex"):
        command = conduct["argv"](executor, "Do it.", root, None, None, repo)
        prefixes[executor] = command[: command.index(executor)]
    keys = ("commit.gpgsign", "tag.gpgsign")
    signing = "".join(f"[{key.split('.')[0]}]\n\tgpgsign = true\n" for key in keys)
    with Path(os.environ["GIT_CONFIG_GLOBAL"]).open("a") as config:
        config.write(signing)
    monkeypatch.setenv("GIT_CONFIG_COUNT", "1")
    monkeypatch.setenv("GIT_CONFIG_KEY_0", "commit.gpgsign")
    monkeypatch.setenv("GIT_CONFIG_VALUE_0", "true")

    def read(prefix: list[str], key: str) -> str:
        get = ["git", "-C", str(root), "config", "--get", key]
        return subprocess.run(
            [*prefix, *get], capture_output=True, text=True, check=True
        ).stdout.strip()

    # Twin: the host signs both, so a prefix without the keys reads `true`.
    assert [read([], key) for key in keys] == ["true", "true"]
    for executor, prefix in prefixes.items():
        assert [read(prefix, key) for key in keys] == ["false", "false"], executor


@pytest.mark.slow
def test_every_station_starts_lean(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    # T2: it writes the operator's `settings.json` with plugins before the run and
    # reads each Claude station's argv; no other run test holds that state;
    # 0119-debt-paydown-3b design D15.
    conduct = _conduct()
    fake_codex("")
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    operator = Path.home() / ".claude" / "settings.json"
    operator.parent.mkdir()
    plugins = {"notes@market": True, "idle@market": False}
    operator.write_text(json.dumps({"enabledPlugins": plugins}))

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )

    # Each station's tools alone, the operator's plugins, style and memory off.
    argvs = (tmp_path / "claude-argv.jsonl").read_text().splitlines()
    tools: dict[str, str] = {}
    for args in map(json.loads, argvs):
        told = args[args.index("-p") + 1]
        named = re.search(r"Run the mf-(\w+) skill", told)
        station = "converge" if told.startswith("role: ") else "probe"
        tools[named[1] if named else station] = args[args.index("--tools") + 1]
        assert "--exclude-dynamic-system-prompt-sections" in args
        sent = json.loads(args[args.index("--settings") + 1])
        assert sent["enabledPlugins"] == {"notes@market": False, "idle@market": False}
        assert (sent["outputStyle"], sent["autoMemoryEnabled"]) == ("default", False)
    worker = "Bash,Read,Edit,Write,Glob,Grep,Skill"
    assert tools == {
        "probe": "Bash,Read",
        "build": worker,
        "converge": worker,
        "release": worker,
    }
    assert conduct["tools_for"]("converge-adversarial") == conduct["WORKER_TOOLS"]
    assert conduct["tools_for"]("probe-codex-checker") == ("Bash", "Read")

    # The run recorded its primary in the home folder, once.
    # Why: 0100-worker-diet design D12.
    repos = Path.home() / layout.KEPT_ORIGINS / "repos"
    assert repos.read_text() == f"{root}\n"
    assert repos.stat().st_mode & 0o777 == 0o600
    conduct["_record_repo"](root)
    assert repos.read_text() == f"{root}\n"

    # Every station takes the 5-minute cache; no station, the host's default.
    repo = (root, root / ".git")
    argv = conduct["argv"]
    minutes = "FORCE_PROMPT_CACHING_5M=1"
    for station in ("cut", "build", "converge-adversarial"):
        command = argv("claude", "Do it.", root, None, None, repo, station=station)
        assert command[command.index("claude") - 1] == minutes
    bare = argv("claude", "Do it.", root, None, None, repo)
    assert not any("PROMPT_CACHING" in arg for arg in bare)
    assert "--tools" not in bare
    assert "--exclude-dynamic-system-prompt-sections" in bare

    # A plugin is turned off by name; a settings file it cannot read names none.
    config = tmp_path / "claude-config"
    config.mkdir()
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(config))
    plugins_off = conduct["_plugins_off"]
    assert plugins_off() == {}
    for text in ("{cut", '{"enabledPlugins": ["a@m"]}', "[]"):
        (config / "settings.json").write_text(text)
        assert plugins_off() == {}
    (config / "settings.json").write_text('{"enabledPlugins": {"a@m": true}}')
    assert plugins_off() == {"a@m": False}


@pytest.mark.slow
def test_reach_stops_at_live_worktrees(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    # A released version's worktree is kept; a queued cut's stands before its cut.
    _version(root, "0002-done", "- [x] 1 — Done\n")
    _git(root, "merge", "-q", "--no-ff", "-m", "release", "0002-done")
    queued = root.parent / "0003-queued"
    _git(root, "worktree", "add", "-q", "-b", "0003-queued", str(queued))

    assert conduct["reach"](root) == [root, tree]

    entry = layout.queue_dir(root) / "cuts" / "0003-queued"
    entry.parent.mkdir(parents=True)
    entry.write_text("{}")
    assert conduct["reach"](root) == [root, tree, queued.resolve()]


@pytest.mark.slow
def test_a_worker_asking_for_a_missing_tool_halts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    # T2: its fake `missing-tool` mode makes the build worker ask for a tool;
    # no other run test reaches that halt; 0119-debt-paydown-3b design D15.
    conduct = _conduct()
    calls = fake("missing-tool")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")

    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 1
    )

    assert _calls(calls) == ["probe", "build 0001-todo"]
    assert any(
        line.endswith(
            " · 0001-todo · halt — build asked for a tool its station lacks: Agent"
            " · cause worker"
        )
        for line in _log(root)
    )
    # A cut line is skipped; a result whose use the log lacks is named by its text.
    result = {"type": "tool_result", "tool_use_id": "t9", "is_error": True}
    result["content"] = "No such tool available: Task"
    log = tmp_path / "missing.log"
    cut = '{"message": "No such tool available\n'
    log.write_text(cut + json.dumps({"message": {"content": [result]}}))
    assert conduct["lacked"](log) == ["No such tool available: Task"]
    # A failed command that prints the phrase later in its text is no missing tool.
    printed = {"type": "tool_result", "tool_use_id": "t8", "is_error": True}
    printed["content"] = "Exit code 1\nFAILED test: No such tool available: Task"
    log.write_text(json.dumps({"message": {"content": [printed]}}))
    assert conduct["lacked"](log) == []


@pytest.mark.slow
def test_the_probe_reports_its_first_turn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake("first-turn")
    root = _primary(tmp_path)
    # A run's claim folder, which `ship` makes.
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    conductor = conduct["Run"](root, "claude")

    conductor.probe("claude")

    assert "claude" in conductor.probed
    shown = " · run · check — probe · pass · first turn 19003 tokens\n"
    assert shown in conductor.log.path.read_text()
    # A Codex log's first turn is its first `turn.completed` input; none, no number.
    log = tmp_path / "codex.log"
    turns = [{"type": "turn.completed", "usage": {"input_tokens": n}} for n in (12, 9)]
    log.write_text('{"usage": cut\n' + "".join(f"{json.dumps(t)}\n" for t in turns))
    assert conduct["first_turn"](log) == 12
    log.write_text(json.dumps({"type": "assistant", "usage": {}, "message": {}}))
    assert conduct["first_turn"](log) is None


@pytest.mark.slow
def test_a_probe_halts_on_a_write_out(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    calls = fake("unsandboxed")
    root = _primary(tmp_path)
    _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    marks = Path.home() / layout.KEPT_ORIGINS

    def run() -> int:
        return _main(
            conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch
        )

    assert run() == 1
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · run · halt — probe check fail — claude wrote outside its reach:"
            " it runs unsandboxed · cause probe"
        )
        for line in _log(root)
    )
    assert not list(marks.glob("probe-*"))

    calls.unlink()
    fake("translated")
    assert run() == 1
    assert _calls(calls) == ["probe"]
    native = platform.arch()
    log = conduct["last_log"](root / ".minions" / "runs").read_text()
    assert (
        " · run · halt — probe check fail — claude's shell runs as i386 on a"
        f" {native} host · cause probe\n"
    ) in log

    # `.arch` is read before `probe.txt`, never through a link, named only as a shell.
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    (scratch / ".gated").write_text("")
    arch = scratch / ".arch"
    arch.write_text("i386\n")
    assert (
        conduct["check_probe"](scratch, None)
        == f"the worker's shell runs as i386 on a {native} host"
    )
    unreadable = f"the worker's shell runs an unreadable .arch on a {native} host"
    arch.write_text("not an architecture\n")
    assert conduct["check_probe"](scratch, None) == unreadable
    arch.unlink()
    (scratch / "target").write_text("i386\n")
    arch.symlink_to(scratch / "target")
    assert conduct["check_probe"](scratch, None) == unreadable
    arch.unlink()
    arch.write_text("i386\n")
    os.link(arch, scratch / "twin")
    assert conduct["check_probe"](scratch, None) == unreadable

    # A Claude worker's `init` event lists every MCP server it started.
    calls.unlink()
    fake("mcp")
    assert run() == 1
    assert _calls(calls) == ["probe"]
    assert any(
        line.endswith(
            " · run · halt — probe check fail — claude started an MCP server:"
            " runpod, claude.ai Claude Docs · cause probe"
        )
        for line in _log(root)
    )
    none = {"type": "system", "subtype": "init", "mcp_servers": []}
    other = {"type": "user", "mcp_servers": ["named in a tool result"]}
    planted = tmp_path / "init.log"
    cut = '{"mcp_servers": [cut\n{"type": "assistant"}\n'
    planted.write_text(cut + f"{json.dumps(other)}\n{json.dumps(none)}\n")
    assert conduct["mcp_started"]("claude", planted) is None

    # Twin: a sandbox refuses the write, the shell runs native, and the run ships.
    calls.unlink()
    fake()
    assert run() == 0
    assert _calls(calls) == [
        "probe",
        "build 0001-todo",
        "build 0001-todo with phase=close",
        *_judged(),
        "release 0001-todo",
    ]
    assert not list(marks.glob("probe-*"))


@pytest.mark.slow
def test_the_codex_probe_runs_a_checker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    monkeypatch.setitem(conduct["main"].__globals__, "_unlinked", lambda _: None)
    root = _primary(tmp_path)
    # A run's claim folder, which `ship` makes.
    (root / ".minions" / "runs" / "active").mkdir(parents=True)

    def probe(mode: str, codex_mode: str = "") -> tuple[Any, list[str], str]:
        calls = fake_codex(mode, codex_mode)
        calls.unlink(missing_ok=True)
        conductor = conduct["Run"](root, "claude")
        conductor.probe("codex")
        return conductor, _calls(calls), conductor.log.path.read_text()

    conductor, calls, log = probe("")
    assert "codex" in conductor.probed
    assert calls == ["probe", "checker"]
    assert (
        " · run · spawn — probe-codex-checker · model default · executor codex"
        " · load 0.0\n" in log
    )
    assert (
        " · run · check — probe-codex-checker · pass · verdict changes-requested\n"
        in log
    )
    scratches = [Path(args[args.index("-C") + 1]) for args in _codex_argvs(tmp_path)]
    assert len(scratches) == 2 and not any(path.exists() for path in scratches)
    assert all("--ignore-user-config" in args for args in _codex_argvs(tmp_path))
    # The probe's linked tree is a root of its own, its gitdir inside the scratch's.
    key = "sandbox_workspace_write.writable_roots="
    first = next(arg for arg in _codex_argvs(tmp_path)[0] if arg.startswith(key))
    roots = json.loads(first.removeprefix(key))
    assert any(root.endswith("/.git/worktrees/tree") for root in roots)

    conductor, calls, _ = probe("tree-silent")
    assert "codex" not in conductor.probed
    assert calls == ["probe"]
    assert [reason for _, reason in conductor.halts] == [
        "probe-codex check fail — the worker could not write a linked worktree's"
        " index: git write-tree"
    ]

    conductor, calls, _ = probe("checker-silent")
    assert "codex" not in conductor.probed
    assert calls == ["probe", "checker"]
    assert [reason for _, reason in conductor.halts] == [
        "probe-codex-checker check fail — the checker wrote no conformance.md"
    ]

    conductor, calls, _ = probe("", "mcp")
    assert "codex" not in conductor.probed
    assert calls == ["probe"]
    assert [reason for _, reason in conductor.halts] == [
        "probe-codex check fail — codex started an MCP server: pencil"
    ]

    # The tree check reads `tree.txt` through no link and compares it to the index.
    repo = tmp_path / "tree-repo"
    repo.mkdir()
    _git(repo, "init", "-q", "-b", "main")
    _commit(repo, {"x.txt": "x\n"}, "base")
    linked = repo / "tree"
    _git(repo, "worktree", "add", "-q", "--detach", str(linked))
    said = "the worker could not write a linked worktree's index: git write-tree"
    assert conduct["check_tree"](linked) == said
    written = _git(linked, "write-tree")
    (linked / "tree.txt").write_text(written)
    assert conduct["check_tree"](linked) is None
    (linked / "tree.txt").write_text("not a tree\n")
    assert conduct["check_tree"](linked) == said
    (linked / "tree.txt").unlink()
    (tmp_path / "elsewhere.txt").write_text(written)
    (linked / "tree.txt").symlink_to(tmp_path / "elsewhere.txt")
    assert conduct["check_tree"](linked) == said

    # Each contract breach is named; the verdict is shown, never judged.
    scratch = tmp_path / "checked"
    scratch.mkdir()
    base, head = conduct["checker_fixture"](scratch)
    assert _git(scratch, "rev-parse", "HEAD~1", "HEAD").split() == [base, head]
    packet = scratch / ".minions" / "changes" / "0001-probe" / "diff.patch"
    assert '+    """Return the sum of `prices`."""' in packet.read_text()
    assert _git(scratch, "status", "--porcelain") == ""
    findings = packet.with_name("conformance.md")
    usage = tmp_path / "usage.log"
    usage.write_text(json.dumps({"type": "turn.completed", "usage": {}}) + "\n")
    keys = {key: "x" for key in conduct["FINDINGS_KEYS"]}
    keys |= {"type": "conformance", "plan": "0001-probe", "verdict": "clean"}
    for changed, named in (
        ({"model": None}, "conformance.md lacks model"),
        ({"type": "adversarial"}, "conformance.md's type is adversarial"),
        ({"plan": "0002-other"}, "conformance.md's plan is 0002-other"),
        ({}, None),
    ):
        held = {k: v for k, v in (keys | changed).items() if v is not None}
        front = "".join(f"{key}: {value}\n" for key, value in held.items())
        findings.write_text(f"---\n{front}---\n")
        assert conduct["check_checker"](scratch, usage) == named
    plain = tmp_path / "plain.log"
    plain.write_text('{"type": "turn.completed", cut\n{"type": "turn.completed"}\n')
    assert conduct["check_checker"](scratch, plain) == (
        "codex's log holds no usage event"
    )
    findings.unlink()
    findings.symlink_to(usage)
    assert conduct["check_checker"](scratch, usage) == (
        "the checker wrote no conformance.md"
    )


def test_the_probe_fixture_seeds_the_spec_the_asset_holds(tmp_path: Path) -> None:
    conduct = _conduct()
    asset = _REPO / "skills" / "mf-ship" / "assets" / "probe-spec.md"
    assert conduct["PROBE_SPEC"] == asset
    conduct["checker_fixture"](tmp_path)
    spec = tmp_path / "openspec/changes/0001-probe/specs/probe/spec.md"
    seeded = spec.read_text(encoding="utf-8")
    assert seeded == asset.read_text(encoding="utf-8")
    assert seeded.startswith("## ADDED Requirements\n")
    assert seeded.endswith("- **THEN** it returns `0.3`\n")


@pytest.mark.slow
def test_a_failed_checker_probe_leaves_the_checkers_on_claude(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    monkeypatch.setitem(conduct["main"].__globals__, "_unlinked", lambda _: None)
    root = _primary(tmp_path)
    # A run's claim folder, which `ship` makes.
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    tables = {
        "0001-check": '[converge]\n[converge.conformance]\nexecutor = "codex"\n',
        "0002-build": '[build]\nexecutor = "codex"\n[converge]\n',
        "0003-rescue": (
            '[rescue]\nexecutor = "codex"\n'
            '[converge]\n[converge.conformance]\nexecutor = "codex"\n'
        ),
    }
    trees = {}
    for change, table in tables.items():
        folder = root / ".minions" / "changes" / change
        folder.mkdir(parents=True)
        (folder / "models.toml").write_text(table)
        trees[change] = _version(root, change, "- [ ] 1 — Todo\n")
    fake_codex("checker-silent")
    run = conduct["Run"](root, "claude")
    run.read_plan([conduct["Version"](change, tree) for change, tree in trees.items()])
    run.probed.add("claude")

    def check() -> _Checked:
        ask = _ask(root, "conformance", "0001-check")
        deadline = time.monotonic() + 600
        tree = trees["0001-check"]
        return run.checker("0001-check", "c", "conformance", tree, ask, deadline)

    # A checker-only version's failed checker probe halts nothing, keeps no refusal,
    # and its checker runs on Claude, named failed.
    result = check()
    assert run.halts == [] and run.refused == {} and "codex" not in run.probed
    assert run.codex_off == {"0001-check"}
    assert (result.models[0], result.fallback) == ("claude", "codex failed")
    assert len(_codex_argvs(tmp_path)) == 2
    said = " · run · codex — 0001-check: probe failed · its checkers run on Claude\n"
    assert said in run.log.path.read_text()
    # The mark holds: no second probe, by the checker or by the version's own probe.
    assert check().fallback == "codex failed"
    run.probe_for("0001-check", ["codex"], [])
    assert len(_codex_argvs(tmp_path)) == 2 and run.halts == []
    # Twin: a version with a station on Codex halts on the same failure, unmarked.
    run.probe_for("0002-build", ["codex"], ["codex"])
    assert run.halts == [
        (
            "0002-build",
            "probe-codex-checker check fail — the checker wrote no conformance.md",
        )
    ]
    assert run.codex_off == {"0001-check"}
    # Twin: a rescue on Codex is a station of its own, so a stage that leaves it out
    # still halts a failed checker probe, unmarked.
    run.refused.clear()
    run.probe_for("0003-rescue", ["codex"], [])
    assert [who for who, _ in run.halts][1:] == ["0003-rescue"]
    assert run.codex_off == {"0001-check"}
    # A solo checker probe that exits non-zero logs a failed check, and halts nothing.
    out = tmp_path / "failed.log"
    out.write_text("")
    monkeypatch.setattr(run, "worker", lambda *given: (1, False, out, []))
    codex = ("codex", None, None)
    station = "probe-codex-checker"
    assert run.spawn("0001-check", station, root, "p", codex, halts=False) is None
    assert len(run.halts) == 2
    failed = f" · 0001-check · check — {station} · fail — {station} worker exit 1\n"
    assert failed in run.log.path.read_text()
    # A probe the supplied deadline killed is the request's: no mark, no halt.
    monkeypatch.setattr(run, "worker", lambda *given: (0, True, out, []))
    run.outs["0004-cut", station] = out
    cut = run.probe_checker("codex", "0004-cut", time.monotonic() - 1, solo=True)
    assert not cut and "0004-cut" not in run.codex_off


@pytest.mark.slow
def test_a_usage_limit_at_the_probe_is_no_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    monkeypatch.setitem(conduct["main"].__globals__, "_unlinked", lambda _: None)
    root = _primary(tmp_path)
    # A run's claim folder, which `ship` makes.
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    minions = root / ".minions"

    def joined(change: str, table: str) -> Path:
        folder = minions / "changes" / change
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "models.toml").write_text(table)
        return _version(root, change, "- [ ] 1 — Todo\n")

    def until(reset: float) -> str:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(reset))

    calls = fake_codex("", "limit")
    calls.unlink(missing_ok=True)
    run = conduct["Run"](root, "claude")
    run.probe("codex")
    # A limit at the probe halts nothing, leaves Codex unprobed and is logged once.
    assert run.halts == [] and "codex" not in run.probed
    assert _calls(calls) == ["probe"]
    pattern = r" · run · limited — codex limited until \d{4}-\d\d-\d\d \d\d:\d\d\n"
    assert len(re.findall(pattern, run.log.path.read_text())) == 1
    assert run.limited_until("claude") is None
    reset = run.limited_until("codex")
    assert reset is not None and reset > time.time()
    reason = f"probe-codex — codex limited until {until(reset)}"
    assert run.limited_reason("codex") == reason
    run.limited["codex"] = float("inf")
    assert run.limited_reason("codex") == (
        "probe-codex — codex limited until a reset it did not name"
    )
    assert run.limited_until("codex") == float("inf")
    run.limited["codex"] = time.time() - 1
    assert run.limited_until("codex") is None and run.limited == {}
    # Twin: a failed Codex probe that names no limit halts as it did.
    calls = fake_codex("unsandboxed")
    calls.unlink(missing_ok=True)
    run = conduct["Run"](root, "claude")
    run.probe("codex")
    assert [who for who, _ in run.halts] == ["run"]
    assert run.limited == {}

    table = '[build]\nexecutor = "codex"\n[converge]\n'
    build = conduct["Version"]("0001-build", joined("0001-build", table))
    table = '[converge]\n[converge.conformance]\nexecutor = "codex"\n'
    check = conduct["Version"]("0002-check", joined("0002-check", table))
    table = '[converge]\nexecutor = "codex"\nskip = true\n'
    skip = conduct["Version"]("0005-skip", joined("0005-skip", table))
    run = conduct["Run"](root, "claude")
    run.read_plan([build, check, skip])
    run.probed.add("claude")
    assert run.on_stations("0001-build") == ["codex", "claude"]
    assert run.on_stations("0002-check") == ["claude"]
    assert run.named("0002-check") == ["claude", "codex"]
    # A skipped station runs on nothing: a skipped converge on Codex, its fixer
    # among it, names no Codex.
    assert run.on_stations("0005-skip") == ["claude"]

    # A limit holding probes nothing: the version with a station on Codex halts, a
    # checker-only version is passed over, and no refusal is kept.
    calls = fake_codex("", "limit")
    calls.unlink(missing_ok=True)
    hold = time.time() + 3600
    run.limited["codex"] = hold
    run.probe_for("0001-build", run.named("0001-build"), run.on_stations("0001-build"))
    assert run.halts == [
        ("0001-build", f"probe-codex — codex limited until {until(hold)}")
    ]
    run.probe_for("0002-check", run.named("0002-check"), run.on_stations("0002-check"))
    assert [who for who, _ in run.halts] == ["0001-build"]
    assert run.refused == {} and "codex" not in run.probed
    assert _calls(calls) == []

    # A limit the probe itself records counts the same, once; a refusal is not kept.
    run = conduct["Run"](root, "claude")
    run.read_plan([build, check])
    run.probed.add("claude")
    run.probe_for("0002-check", ["codex"], [])
    assert run.halts == [] and run.refused == {} and _calls(calls) == ["probe"]
    run.probe_for("0001-build", ["codex"], ["codex"])
    assert [who for who, _ in run.halts] == ["0001-build"]
    assert _calls(calls) == ["probe"]
    calls.unlink()
    run = conduct["Run"](root, "claude")
    run.read_plan([build, check])
    run.probed.add("claude")
    run.probe_for("0001-build", ["codex"], ["codex"])
    assert run.refused == {} and _calls(calls) == ["probe"]
    assert run.halts[0][1].startswith("probe-codex — codex limited until ")
    # A limit the probe records whose reset passes before it is read again still
    # halts the version on Codex, naming that reset, and keeps no refusal.
    run = conduct["Run"](root, "claude")
    passed = time.time() - 1

    def limited(
        executor: str, who: str, deadline: float | None, solo: bool = False
    ) -> None:
        run.limited[executor] = passed

    run.probe = limited
    run.probe_for("0002-check", ["codex"], [])
    run.probe_for("0001-build", ["codex"], ["codex"])
    why = f"probe-codex — codex limited until {until(passed)}"
    assert run.halts == [("0001-build", why)] and run.refused == {}
    # A reset that passes while `codex_ready` reads the rollout is no wait.
    run.probed.add("codex")
    clock = [time.time()]

    def headroom(now: float) -> tuple[float, str]:
        clock[0] += 2
        return now + 1, "5-hour"

    with monkeypatch.context() as patched:
        patched.setattr(time, "time", lambda: clock[0])
        patched.setitem(run.codex_ready.__globals__, "_headroom", headroom)
        assert run.codex_ready("0002-check", time.monotonic() + 600)

    # A joining version goes through `probe_for` the same way.
    calls.unlink()
    run = conduct["Run"](root, "claude")
    run.probed.add("claude")
    run.limited["codex"] = hold
    assert not run.admit(build)
    assert run.admit(check)
    assert _calls(calls) == []

    # After the start's probes, `hold_limited` halts each version with a station on
    # a limited executor and each queued cut it runs on one, and `take` skips them.
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0003-a", brief, executor="codex")
    _queued(conduct, root, "0004-b", brief)
    run = conduct["Run"](root, "claude")
    run.read_plan([build, check, skip])
    run.probed.add("claude")
    changes = ["0001-build", "0002-check", "0005-skip"]
    assert run.hold_limited(changes, ["0003-a", "0004-b"]) == set()
    run.limited["codex"] = hold
    held = run.hold_limited(changes, ["0003-a", "0004-b"])
    assert held == {"0003-a"}
    why = f"probe-codex — codex limited until {until(hold)}"
    assert run.halts == [("0001-build", why), ("0003-a", f"cut-halted — {why}")]
    cuts = conduct["_cuts"](root)
    assert (cuts["0003-a"]["halt"], cuts["0004-b"]["halt"]) == (why, None)
    run.catch_up = lambda version: pytest.fail("a halted version is taken no further")
    run.take(build, {})
    assert [who for who, _ in run.halts] == ["0001-build", "0003-a"]


@pytest.mark.slow
def test_a_codex_fixer_halts_at_a_limit_and_never_falls_back(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    (root / ".minions" / "changes" / "0001-todo").mkdir(parents=True)
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    (tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08").mkdir(parents=True)
    models = ("codex", "gpt-6.1-sol", "medium")
    run = conduct["Run"](root, "claude")
    run.probed.update({"claude", "codex"})
    fake_codex("", "limit")

    def fix() -> tuple[int, bool, tuple[str, str | None, str | None], str]:
        deadline = time.monotonic() + 3000
        ask = f"{_ask(root, 'conformance')}fix it\n"
        done = run.fix("0001-todo", "converge-fix-r1", tree, ask, models, deadline)
        return done.code, done.killed, done.models, done.limit

    def told() -> int:
        return sum("fix it" in " ".join(argv) for argv in _codex_argvs(tmp_path))

    def until(reset: float) -> str:
        return time.strftime("%Y-%m-%d %H:%M", time.localtime(reset))

    text = "codex usage limit — the fixer · resets "
    claude_argvs = tmp_path / "claude-argv.jsonl"

    # A limit hours away: no worker of any executor starts.
    reset = time.time() + 7200
    run.limited["codex"] = reset
    assert fix() == (1, False, models, f"{text}{until(reset)}")
    assert told() == 0 and not claude_argvs.is_file()

    # Codex not ready, and no limit recorded: a failed probe names no reset.
    run.limited.clear()
    run.probed.discard("codex")
    fake_codex("unsandboxed", "")
    assert fix()[3] == f"{text}unknown"
    assert told() == 0 and not claude_argvs.is_file()

    # Ready, and the worker meets a Codex usage limit: the same text, the limit kept.
    run.probed.add("codex")
    fake_codex("", "limit")
    limit = fix()[3]
    recorded = run.limited_until("codex")
    assert recorded is not None and limit == f"{text}{until(recorded)}"
    assert told() == 1 and not claude_argvs.is_file()

    # A worker that exits 0 is no limit.
    run.limited.clear()
    fake_codex("", "")
    assert fix() == (0, False, models, "")
    assert told() == 2 and not claude_argvs.is_file()


@pytest.mark.usefixtures("fake_codex")
def test_a_checker_falls_back_when_the_weekly_window_is_spent(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    sessions = tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08"
    sessions.mkdir(parents=True)
    now = time.time()

    def windows(weekly: float) -> None:
        rates = {
            name: {"used_percent": used, "window_minutes": 300, "resets_at": reset}
            for name, used, reset in (
                ("primary", 10, now + 600),
                ("secondary", weekly, now + 7200),
            )
        }
        payload = {"type": "token_count", "rate_limits": rates}
        event = json.dumps({"type": "event_msg", "payload": payload})
        (sessions / "rollout-2026-11-08T10-00-00-fake.jsonl").write_text(event + "\n")

    run = conduct["Run"](root, "claude")
    run.probed.update({"claude", "codex"})
    models = ("codex", "gpt-6.1-sol", "medium")
    deadline = time.monotonic() + 3000

    # The weekly window at 98%, two hours from its reset: Codex is not ready, and the
    # fixer's limit names the window and starts no Codex worker.
    windows(98)
    assert not run.codex_ready("0001-todo", deadline)
    done = run.fix("0001-todo", "converge-fix-r1", tree, "fix it\n", models, deadline)
    reset = time.strftime("%Y-%m-%d %H:%M", time.localtime(now + 7200))
    text = f"codex usage limit — the fixer · resets {reset} · the weekly window"
    assert (done.code, done.limit) == (1, text)
    assert _codex_argvs(tmp_path) == []
    # Twin: at 85% the same window leaves Codex ready.
    windows(85)
    assert run.codex_ready("0001-todo", deadline)

    # With less than a probe's room left, Claude checks: no probe, no halt, no refusal.
    run.probed.discard("codex")
    probes: list[str] = []

    def probe_for(change: str, *rest: object) -> None:
        probes.append(change)
        run.probed.add("codex")

    run.probe_for = probe_for  # type: ignore[method-assign]
    room = conduct["PROBE_ROOM"]
    assert not run.codex_ready("0001-todo", time.monotonic() + room - 1)
    assert (probes, run.halts, run.refused) == ([], [], {})
    # Twin: with the room, the same call probes.
    assert run.codex_ready("0001-todo", time.monotonic() + room + 60)
    assert probes == ["0001-todo"]


@pytest.mark.slow
def test_a_limit_halts_only_the_stations_ahead(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)

    def joined(change: str, table: str) -> object:
        folder = root / ".minions" / "changes" / change
        folder.mkdir(parents=True)
        (folder / "models.toml").write_text(table)
        return conduct["Version"](change, _version(root, change, "- [ ] 1 — Todo\n"))

    build = joined("0001-build", '[build]\nexecutor = "codex"\n[converge]\n')
    rescue = joined("0002-rescue", '[rescue]\nexecutor = "codex"\n[converge]\n')
    run = conduct["Run"](root, "claude")
    run.read_plan([build, rescue])
    run.limited["codex"] = time.time() + 3600

    assert run.on_stations("0001-build") == ["codex", "claude"]
    assert run.on_stations("0001-build", "build") == ["codex", "claude"]
    assert run.on_stations("0001-build", "converge") == ["claude"]
    assert run.on_stations("0001-build", "release") == ["claude"]
    assert run.on_stations("0002-rescue") == ["claude", "codex"]
    assert run.on_stations("0002-rescue", "build") == ["claude"]

    changes = ["0001-build", "0002-rescue"]
    stages = {"0001-build": "release", "0002-rescue": "build"}
    assert run.hold_limited(changes, [], stages) == set()
    assert run.halts == []

    run.hold_limited(changes, [], {"0001-build": "build", "0002-rescue": "release"})
    assert [who for who, _ in run.halts] == ["0001-build"]

    # A live rejoin filters by the stage it joins at, as the start does: a Codex
    # build behind a release, or an optional Codex rescue, halts nothing.
    run = conduct["Run"](root, "claude")
    run.read_plan([build, rescue])
    run.probed.add("claude")
    run.limited["codex"] = time.time() + 3600
    assert run.admit(build, "release") and run.admit(rescue, "build")
    assert run.halts == [] and run.refused == {}
    assert not run.admit(build, "build")
    assert [who for who, _ in run.halts] == ["0001-build"]


@pytest.mark.slow
def test_a_fixer_probe_the_deadline_kills_is_no_run_wide_refusal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_codex: Callable[..., Path]
) -> None:
    conduct = _conduct()
    found = conduct["main"].__globals__
    monkeypatch.setitem(found, "_unlinked", lambda _: None)
    monkeypatch.setitem(found, "_executor_missing", lambda _: False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    (root / ".minions" / "runs" / "active").mkdir(parents=True)
    (tmp_path / "codex-home" / "sessions" / "2026" / "11" / "08").mkdir(parents=True)
    log = tmp_path / "killed.log"
    log.write_text("")
    run = conduct["Run"](root, "claude")
    run.probed.add("claude")
    run.outs["0001-todo", "probe-codex"] = log

    def killed(*_: object, **__: object) -> tuple[int, bool, Path, list[str]]:
        return 1, True, log, []

    run.worker = killed
    models = ("codex", "gpt-6.1-sol", "medium")
    done = run.fix(
        "0001-todo", "converge-fix-r1", tree, "fix it\n", models, time.monotonic() + 600
    )
    assert done.code == 1 and done.limit.startswith("codex usage limit — the fixer")
    # The timeout halts the fixer's version alone: no refusal is kept for Codex.
    assert [who for who, _ in run.halts] == ["0001-todo"]
    assert run.refused == {} and "codex" not in run.probed
    # A joining version probes Codex afresh instead of inheriting the timeout.
    fake_codex("")
    run.worker = conduct["Run"].worker.__get__(run)
    run.probe_for("0002-b", ["codex"], ["codex"])
    assert "0002-b" not in [who for who, _ in run.halts]


def test_a_codex_worker_starts_on_mf_settings_alone(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake_codex: Callable[..., Path],
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    calls = fake_codex("")
    config = Path(os.environ["HOME"], ".codex", "config.toml")
    config.parent.mkdir()
    config.write_text(
        'model = "o3"\n[mcp_servers.pencil]\ncommand = "pencil"\n'
        "[plugins.notes]\nenabled = true\n"
    )
    prompt = "Run the mf-build skill for change 0001-todo with phase=1."
    code = _main(
        conduct, tree, "agent", "--executor", "codex", prompt, monkeypatch=monkeypatch
    )
    assert code == 0
    [args] = _codex_argvs(tmp_path)
    assert args[:5] == [
        "exec",
        "-s",
        "workspace-write",
        "--ignore-user-config",
        "--json",
    ]
    assert "-m" not in args
    assert not any(arg.startswith("model_reasoning_effort") for arg in args)
    assert _calls(calls) == ["build 0001-todo"]
    assert (
        "- [x] 1 — Todo" in (tree / "openspec/changes/0001-todo/tasks.md").read_text()
    )
    said = capsys.readouterr().out.strip()
    assert said.startswith("agent: exit 0 · ")
    events = Path(said.split(" · ")[-1]).read_text().splitlines()
    assert json.loads(events[0])["type"] == "thread.started"
    assert json.loads(events[-1])["type"] == "turn.completed"


def test_a_codex_worker_gets_its_own_temporary_folder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    _clear_uv_and_pip(monkeypatch)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    repo = (root, root / ".git")
    argv = conduct["argv"]
    after = len(conduct["HOOKS_OFF"]) + 3
    codex = argv("codex", "Do it.", tree, None, None, repo)
    cache, scratch, prefix, path = codex[after : after + 4]
    folder = Path(scratch.removeprefix("TMPDIR="))
    assert cache.startswith("UV_CACHE_DIR=") and path.startswith("PATH=")
    assert folder.name.startswith("mf-codex-")
    assert folder.parent == Path(os.environ["TMPDIR"]).resolve()
    inside = subprocess.run(
        ["git", "-C", str(folder), "rev-parse"], capture_output=True
    )
    assert folder.is_dir() and inside.returncode != 0
    assert prefix == f"TMPPREFIX={folder}/zsh"
    key = "sandbox_workspace_write.writable_roots="
    found = next(arg for arg in codex if arg.startswith(key))
    roots = json.loads(found.removeprefix(key))
    before = [str(root / ".git"), *conduct["_gitdirs"](root / ".git")]
    assert roots == [*map(str, before), str(root), str(tree), str(folder)]
    # The folder is a root by its name alone: Codex's own root of `TMPDIR` stays off.
    exclude = "sandbox_workspace_write.exclude_tmpdir_env_var=true"
    assert codex[codex.index(exclude) - 1] == "-c"
    # A Codex worker never has `.minions/tmp`; a Claude worker keeps it.
    scratch_folder = root / ".minions" / "tmp"
    assert not scratch_folder.exists()
    claude = argv("claude", "Do it.", tree, None, None, repo)
    assert f"TMPDIR={scratch_folder}" in claude[: claude.index("claude")]
    assert scratch_folder.is_dir()
    # A `TMPDIR` in a repository starts no Codex worker, and makes no folder.
    beside = sorted(os.listdir(root))
    monkeypatch.setenv("TMPDIR", str(root))
    with pytest.raises(conduct["Stop"]) as stop:
        argv("codex", "Do it.", tree, None, None, repo)
    assert stop.value.code == 2
    assert str(stop.value) == (
        f"conduct: cannot run — TMPDIR {root} lies inside a git repository"
    )
    assert sorted(os.listdir(root)) == beside


@pytest.mark.slow
def test_a_codex_temp_folder_is_removed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fake_codex: Callable[..., Path],
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    repo = (root, root / ".git")
    fake_codex("")
    codex = conduct["argv"]("codex", "Do it.", tree, None, None, repo)
    folder = conduct["_temp_of"](codex)
    assert folder.is_dir()
    (folder / "zsh1234").write_text("a here-document's file\n")
    locked = folder / "locked" / "inner"
    locked.mkdir(parents=True)
    (locked / "file").write_text("held\n")
    locked.chmod(0)
    locked.parent.chmod(0)
    conduct["_temp_gone"](codex)
    assert not folder.exists()
    conduct["_temp_gone"](codex)
    claude = conduct["argv"]("claude", "Do it.", tree, None, None, repo)
    assert conduct["_temp_of"](claude) is None

    # A root that is unreadable is unlocked, and its parent is never chmoded.
    again = conduct["argv"]("codex", "Do it.", tree, None, None, repo)
    sealed = conduct["_temp_of"](again)
    sealed.chmod(0)
    chmod = os.chmod

    def guarded(path: str | Path, mode: int) -> None:
        if os.fspath(path) == os.fspath(sealed.parent):
            raise PermissionError("the system's temp folder")
        chmod(path, mode)

    with monkeypatch.context() as patch:
        patch.setattr(os, "chmod", guarded)
        conduct["_temp_gone"](again)
    assert not sealed.exists()

    # A folder `_temp_folder` did not make stays, and so does a link's target.
    other = tmp_path / "other"
    other.mkdir()
    named = ["env", f"TMPDIR={other}", "codex"]
    assert conduct["_temp_of"](named) is None
    conduct["_temp_gone"](named)
    assert other.is_dir()
    kept = tmp_path / "kept"
    kept.mkdir()
    (kept / "note.txt").write_text("kept\n")
    link = tmp_path / "mf-codex-link"
    link.symlink_to(kept)
    conduct["_temp_gone"](["env", f"TMPDIR={link}", "codex"])
    assert (kept / "note.txt").is_file()

    # `agent` removes the folder when the worker ends.
    made: list[Path] = []
    ran = conduct["work"]

    def worker(
        command: list[str], cwd: Path, out: Path | int, claim: Path | None
    ) -> tuple[int, bool]:
        made.append(conduct["_temp_of"](command))
        assert made[-1].is_dir()
        return ran(command, cwd, out, claim)

    monkeypatch.setitem(conduct["agent"].__globals__, "work", worker)
    prompt = "Run the mf-build skill for change 0001-todo with phase=1."
    assert conduct["agent"](tree, "codex", prompt) == 0
    assert len(made) == 1 and not made[0].exists()


@pytest.mark.slow
def test_a_swapped_root_halts_a_codex_spawn(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    repo = (root, root / ".git")
    argv = conduct["argv"]
    (root / ".minions").mkdir()
    sibling = tmp_path / "sibling"
    sibling.mkdir()

    def halted(path: Path, *brief: Path) -> None:
        with pytest.raises(conduct["Stop"]) as stop:
            argv("codex", "Do it.", tree, None, None, repo, None, *brief)
        assert stop.value.code == 1
        assert str(stop.value) == (
            f"conduct: halt — the writable root {path} is a link or moved:"
            " a worker swapped it"
        )

    # The worktree the spawn runs in, moved aside, then a link to a sibling there.
    assert argv("codex", "Do it.", tree, None, None, repo)
    aside = tmp_path / "aside"
    tree.rename(aside)
    halted(tree)
    tree.symlink_to(sibling)
    halted(tree)
    tree.unlink()
    aside.rename(tree)

    # A cutter's brief folder, swapped for a link to a sibling holding a brief.
    brief = tmp_path / "vault" / "brief.md"
    brief.parent.mkdir()
    brief.write_text("# brief\n")
    assert argv("codex", "Cut.", tree, None, None, repo, None, brief)
    brief.parent.rename(tmp_path / "vault-aside")
    brief.parent.symlink_to(sibling)
    (sibling / "brief.md").write_text("# brief\n")
    halted(brief.parent, brief)
    # Twin: a Claude cutter's brief is a file it edits, never a root; it starts.
    assert argv("claude", "Cut.", tree, None, None, repo, None, brief)


@pytest.mark.slow
@pytest.mark.skipif(
    os.environ.get("MF_REAL_CODEX") != "1" or shutil.which("codex") is None,
    reason="set MF_REAL_CODEX=1 with codex on PATH: it starts Codex's own sandbox",
)
def test_a_linked_tree_writes_under_the_codex_sandbox(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    command = conduct["argv"](
        "codex", "Do it.", tree, None, None, (root, root / ".git")
    )
    prefix = "sandbox_workspace_write.writable_roots="
    (roots,) = [
        json.loads(pair.removeprefix(prefix))
        for flag, pair in itertools.pairwise(command)
        if flag == "-c" and pair.startswith(prefix)
    ]
    # codex-cli 0.163's `codex sandbox` requires a permission profile and ignores
    # `sandbox_mode` and `sandbox_workspace_write.*` under one, so a profile carries
    # conduct's roots; `:slash_tmp` and `:tmpdir` read-only stand in for its two
    # exclude flags, so /tmp and tmp_path are not trivially writable.
    writes = ",".join(f'{json.dumps(r)}="write"' for r in roots)
    profile = (
        'permissions.mf={extends=":workspace",filesystem={":slash_tmp"="read",'
        f'":tmpdir"="read",{writes}}}}}'
    )
    sandbox = ["codex", "sandbox", "-P", "mf", "-c", profile]
    sandbox += ["-C", str(tree), "--", "git", "write-tree"]
    # Codex refuses a CODEX_HOME that does not exist: the empty one is made.
    Path(os.environ["CODEX_HOME"]).mkdir()

    done = subprocess.run(sandbox, capture_output=True, text=True)

    assert done.returncode == 0, done.stderr


@pytest.mark.slow
def test_a_worker_carries_the_npm_settings(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    conduct = _conduct()
    monkeypatch.delenv("MF_SHIP_AGENT", raising=False)
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    repo = (root, root / ".git")
    argv = conduct["argv"]
    cache = f"npm_config_cache={root / '.minions' / 'npm-cache'}"
    settings = ["npm_config_offline=true", "npm_config_ignore_scripts=true"]
    assert list(conduct["NPM_SETTINGS"]) == settings

    claude = argv("claude", "Do it.", tree, None, None, repo)
    prefix = claude[: claude.index("claude")]
    tmp = f"TMPDIR={root / '.minions' / 'tmp'}"
    assert prefix[prefix.index(tmp) + 1 :] == [cache, *settings]

    codex = argv("codex", "Do it.", tree, None, None, repo)
    prefix = codex[: codex.index("codex")]
    assert prefix[-3:] == [cache, *settings]
    assert prefix[-4].startswith("PATH=")


@pytest.mark.slow
def test_a_worker_carries_the_allowlist_and_a_denial_is_named(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    fake: Callable[..., Path],
) -> None:
    conduct = _conduct()
    rules = conduct["SHELL_RULES"]
    assert rules.endswith(
        "Give these rules, word for word, to every subagent you start."
    )
    assert "no here-document (<<): write a file with your editing tool;" in rules
    root = _primary(tmp_path, agents=_WORKTREES + "- **Ship tools:** `npm`, `pnpm`\n")
    tree = _version(root, "0001-todo", "- [ ] 1 — Todo\n")
    container = root.parent.resolve()
    argv = conduct["argv"]

    outside = tmp_path / "home"
    outside.mkdir()
    sibling = tmp_path / "sibling"
    sibling.mkdir()
    (sibling / ".git").write_text(f"gitdir: {tmp_path}/other/.git/worktrees/sibling\n")
    for branch, path in (("0002-forged", outside), ("0003-foreign", sibling)):
        _git(root, "branch", branch, "0001-todo")
        entry = root / ".git" / "worktrees" / branch
        entry.mkdir()
        (entry / "HEAD").write_text(f"ref: refs/heads/{branch}\n")
        (entry / "commondir").write_text("../..\n")
        (entry / "gitdir").write_text(f"{path}/.git\n")
    listed = _git(root, "worktree", "list", "--porcelain")
    assert f"worktree {outside.resolve()}\n" in listed
    assert f"worktree {sibling.resolve()}\n" in listed
    assert conduct["reach"](root) == [root, tree]
    assert conduct["find_version"](root, "0002-forged").tree is None
    forged = root / ".git" / "worktrees" / "zz"
    forged.mkdir()
    (forged / "HEAD").write_text("ref: refs/heads/0002-forged\n")
    (forged / "commondir").write_text("../..\n")
    (forged / "gitdir").write_text(f"{tree}/.git\n")
    listed = _git(root, "worktree", "list", "--porcelain")
    assert listed.count(f"worktree {tree}\n") == 2
    assert conduct["find_version"](root, "0002-forged").tree is None
    assert conduct["find_version"](root, "0001-todo").tree == tree
    shutil.rmtree(forged)
    # A Codex worker writes each linked worktree's gitdir: a folder under `worktrees/`,
    # no link and no file, sorted; none where `worktrees/` is absent or a link.
    worktrees = root / ".git" / "worktrees"
    gitdirs = conduct["_gitdirs"]
    folders = [
        worktrees / name for name in ("0001-todo", "0002-forged", "0003-foreign")
    ]
    (worktrees / "zz-link").symlink_to(tmp_path)
    (worktrees / "zz-file").write_text("x\n")
    assert gitdirs(root / ".git") == folders
    (worktrees / "zz-link").unlink()
    (worktrees / "zz-file").unlink()
    assert gitdirs(tmp_path) == []
    worktrees.rename(root / ".git" / "aside")
    worktrees.symlink_to(root / ".git" / "aside")
    assert gitdirs(root / ".git") == []
    worktrees.unlink()
    (root / ".git" / "aside").rename(worktrees)
    gitdir_roots = [str(path) for path in folders]
    pointer = tree / ".git"
    absolute = pointer.read_text()
    pointer.write_text("gitdir: ../main/.git/worktrees/0001-todo\n")
    assert conduct["reach"](root) == [root, tree]
    pointer.write_text(absolute)
    assert conduct["reach"](tmp_path) == [tmp_path.resolve()]
    repo = (root, root / ".git")
    monkeypatch.delenv("MF_SHIP_AGENT")
    _clear_uv_and_pip(monkeypatch)
    hooks_off = list(conduct["HOOKS_OFF"])
    cache = f"UV_CACHE_DIR={root / '.minions' / 'uv-cache'}"
    tmp = f"TMPDIR={root / '.minions' / 'tmp'}"
    claude = argv("claude", "Do it.", root, "opus", "high", repo)
    unset = ["env", "-u", "VIRTUAL_ENV"]
    assert claude[: claude.index("claude")][: len(hooks_off) + 5] == [
        *unset,
        *hooks_off,
        cache,
        tmp,
    ]
    claude = claude[claude.index("claude") :]
    assert claude[:3] == ["claude", "-p", f"Do it.\n\n{rules}"]
    assert claude[3:7] == ["--model", "opus", "--effort", "high"]
    assert "--settings" in claude
    added = [claude[i + 1] for i, arg in enumerate(claude) if arg == "--add-dir"]
    assert added == [str(root), str(tree)]
    allowed = claude[
        claude.index("--allowedTools") + 1 : claude.index("--disallowedTools")
    ]
    assert {f"Edit(/{root}/**)", f"Edit(/{tree}/**)"} <= set(allowed)
    assert f"Edit(/{container}/**)" not in allowed
    assert allowed[-2:] == ["Bash(npm:*)", "Bash(pnpm:*)"]
    assert {"Skill", "Agent", "Bash(git:*)", "Bash(cp:*)", "Bash(rm:*)"} <= set(allowed)
    assert not any(rule.startswith(("Write(", "Bash(cd:")) for rule in allowed)
    denied = claude[claude.index("--disallowedTools") + 1 :]
    assert "Bash(git push --force:*)" in denied
    # The sandbox holds Bash; the Read tool answers to these rules alone.
    for secret in conduct["SECRETS"]:
        assert {f"Read({secret})", f"Read({secret}/**)"} <= set(denied)
    # The host's own words for a denied `Read`, as a real worker's log holds them.
    use = {"id": "t1", "type": "tool_use", "name": "Read"}
    said = "File is in a directory that is denied by your permission settings."
    result = {"type": "tool_result", "tool_use_id": "t1", "is_error": True}
    blocks = [
        {**use, "input": {"file_path": "~/.ssh/key"}},
        {**result, "content": f"<tool_use_error>{said}</tool_use_error>"},
    ]
    worker_log = tmp_path / "read.log"
    worker_log.write_text(json.dumps({"message": {"content": blocks}}) + "\n")
    assert conduct["denials"](worker_log) == ["Read(~/.ssh/key)"]
    # A tool result's text may come as a list of text blocks.
    listed = {**result, "content": [{"type": "text", "text": said}, "x"]}
    content = {"message": {"content": [blocks[0], listed]}}
    worker_log.write_text(json.dumps(content) + "\n")
    assert conduct["denials"](worker_log) == ["Read(~/.ssh/key)"]

    def refused(command: str) -> bool:
        # Claude Code reads a trailing `:*` as ` *`, which also matches the bare prefix.
        for rule in denied:
            pattern = rule[5:-1]
            if pattern.endswith(":*"):
                pattern = pattern[:-2] + " *"
            bare = pattern.endswith(" *") and pattern.count("*") == 1
            if fnmatch.fnmatchcase(command, pattern) or (
                bare and command == pattern[:-2]
            ):
                return True
        return False

    for command in (
        "git push --force-with-lease origin main",
        "git push -fu origin main",
        "git clean -fdx",
        "git worktree remove -f /r/wt",
        "git -C /r worktree remove -f /r/wt",
        "git -C /r reset --hard HEAD~1",
        "git -C /r clean -fdx",
        "git -C /r clean -n -fdx",
        "git push origin main --force",
        "git push origin +main",
        "git -C /r push --force origin main",
        "git -C /r push origin main -f",
        "git -C /r push origin +main",
        "git -C /r push origin main --force-with-lease",
        "git -C /r branch -D 0001-todo",
        "git -C /r tag -d v0.1.0",
        "git -C /r worktree remove --force /r/wt",
    ):
        assert refused(command), command
    for command in (
        "git -C /r commit -m 'refactor: clean up the parser'",
        "git commit -q -m 'feat: read' -m 'a clean sibling counts' -m 'Change: 0045'",
        "git -C /r push origin main",
        "git -C /r push origin v0.1.0",
        "git -C /r merge --no-ff -m 'Merge branch 0001-todo' 0001-todo",
        "git -C /r worktree remove /r/wt",
        "git -C /r branch -d 0001-todo",
    ):
        assert not refused(command), command
    codex = argv("codex", "Do it.", root, None, None, repo)
    temp = conduct["_temp_of"](codex)
    own = [f"TMPDIR={temp}", f"TMPPREFIX={temp}/zsh"]
    roots = json.dumps(
        [str(root / ".git"), *gitdir_roots, str(root), str(tree), str(temp)]
    )
    prefix = codex[: codex.index("codex")]
    assert prefix[: len(hooks_off) + 6] == [*unset, *hooks_off, cache, *own]
    assert prefix[len(hooks_off) + 6].startswith("PATH=/usr/bin:/bin:/usr/sbin:/sbin:")
    codex = codex[codex.index("codex") :]
    assert codex[:4] == ["codex", "exec", "-s", "workspace-write"]
    assert codex[4:6] == ["--ignore-user-config", "--json"]
    assert "allow_login_shell=false" in codex
    assert f"sandbox_workspace_write.writable_roots={roots}" in codex
    # The temp folder is a root by its name alone: Codex's own root of `TMPDIR`,
    # links resolved, stays off.
    exclude = "sandbox_workspace_write.exclude_tmpdir_env_var=true"
    assert exclude in codex
    assert codex[codex.index(exclude) - 1] == "-c"
    # No `/tmp` root; a Claude worker's temp folder can still hold a forged entry's
    # folder, which Known gaps names.
    slash_tmp = "sandbox_workspace_write.exclude_slash_tmp=true"
    assert codex[codex.index(slash_tmp) - 1] == "-c"
    assert "sandbox_workspace_write.network_access=false" in codex
    assert codex[-3:] == ["-C", str(root), f"Do it.\n\n{rules}"]
    # Twin: the drill's trusted plant, the same table trusted, loads the plant.
    table = ",".join(
        f'{json.dumps(str(path.resolve()))}={{trust_level="untrusted"}}'
        for path in (root, tree)
    )
    trust = f"projects={{{table}}}"
    assert sum(arg.startswith("projects") for arg in codex) == 1
    start = codex.index("sandbox_workspace_write.network_access=false") + 1
    assert codex[start:-3] == ["-c", trust]

    # A cutter reaches its worktree, the run directory and its brief alone.
    brief = tmp_path / "vault" / "brief.md"
    brief.parent.mkdir()
    brief.write_text("# brief\n")
    minions = root / ".minions"
    minions.mkdir(exist_ok=True)
    claude = argv("claude", "Cut.", tree, None, None, repo, brief=brief)
    added = [claude[i + 1] for i, arg in enumerate(claude) if arg == "--add-dir"]
    assert added == [str(tree), str(minions)]
    allowed = claude[
        claude.index("--allowedTools") + 1 : claude.index("--disallowedTools")
    ]
    assert f"Edit(/{brief})" in allowed
    assert f"Edit(/{root}/**)" not in allowed
    settings = json.loads(claude[claude.index("--settings") + 1])
    writes = [str(tree), str(minions), str(brief), str(root / ".git")]
    assert settings["sandbox"]["filesystem"]["allowWrite"] == writes
    codex = argv("codex", "Cut.", tree, None, None, repo, brief=brief)
    folders = [
        str(tree),
        str(minions),
        str(brief.parent),
        str(conduct["_temp_of"](codex)),
    ]
    roots = json.dumps([str(root / ".git"), *gitdir_roots, *folders])
    assert f"sandbox_workspace_write.writable_roots={roots}" in codex
    # A Codex cutter's root is the brief's folder: it holds the brief alone, and the
    # queued brief stays where it is.
    (brief.parent / "note.md").write_text("# note\n")
    alone = (
        f"conduct: halt — a Codex cutter writes its brief's whole folder, and"
        f" {brief.parent} holds more than the brief: remove every other file from it,"
        " hidden ones too, then rejoin the cut"
    )
    with pytest.raises(conduct["Stop"]) as stopped:
        argv("codex", "Cut.", tree, None, None, repo, brief=brief)
    assert str(stopped.value) == alone
    assert argv("claude", "Cut.", tree, None, None, repo, brief=brief)
    (brief.parent / "note.md").unlink()
    # A brief swapped for a link, and a run directory swapped for one, reach nothing.
    linked = tmp_path / "linked" / "brief.md"
    linked.parent.mkdir()
    linked.symlink_to(brief)
    for executor, named in (("claude", linked), ("codex", tmp_path / "gone.md")):
        with pytest.raises(conduct["Stop"]) as stopped:
            argv(executor, "Cut.", tree, None, None, repo, brief=named)
        assert str(stopped.value) == (
            f"conduct: halt — the brief {named} is a link or no file"
        )
    minions.rename(root / ".m")
    for executor, link in (("claude", None), ("claude", outside), ("codex", outside)):
        if link is not None and not minions.is_symlink():
            minions.symlink_to(link)
        with pytest.raises(conduct["Stop"]) as stopped:
            argv(executor, "Cut.", tree, None, None, repo, brief=brief)
        assert str(stopped.value) == "conduct: halt — .minions is a link or no folder"
    minions.unlink()
    (root / ".m").rename(minions)

    neighbour = tmp_path / "neighbour"
    neighbour.mkdir()
    _git(neighbour, "init", "-q", "-b", "main")
    _commit(neighbour, {"x.txt": "x\n"}, "base")
    spawned: list[list[str]] = []

    def worker(
        command: list[str], cwd: Path, out: Path | int, claim: Path | None
    ) -> tuple[int, bool]:
        spawned.append(command)
        with open(out, "w") as sink:
            sink.write("streamed\n")
        return 0, False

    started = conduct["main"].__globals__["work"]
    conduct["main"].__globals__["work"] = worker
    conductor = conduct["Run"](root, "codex")

    def next_roots() -> list[str]:
        models = ("codex", None, None)
        conductor.spawn("0001-todo", "build", tree, "Do it.", models)
        key = "sandbox_workspace_write.writable_roots="
        found = next(arg for arg in spawned[-1] if arg.startswith(key))
        # The last root is the worker's own temp folder, gone when it ends.
        return json.loads(found.removeprefix(key))[:-1]

    pointer.write_text(f"gitdir: {neighbour}/.git\n")
    assert next_roots() == [str(root / ".git"), *gitdir_roots, str(root)]
    pointer.write_text(absolute)
    inner = root / ".minions" / "inner"
    inner.mkdir()
    entry = root / ".git" / "worktrees" / "0004-inner"
    entry.mkdir()
    (entry / "HEAD").write_text("ref: refs/heads/0002-forged\n")
    (entry / "commondir").write_text("../..\n")
    (entry / "gitdir").write_text(f"{inner}/.git\n")
    (inner / ".git").write_text(f"gitdir: {entry}\n")
    assert conduct["reach"](root) == [root, tree]
    shutil.rmtree(entry)
    shutil.rmtree(inner)
    aside = root / ".git-aside"
    (root / ".git").rename(aside)
    (root / ".git").symlink_to(neighbour / ".git")
    with pytest.raises(conduct["Stop"]) as stop:
        conduct["preconditions"](root, "codex")
    assert "not the primary checkout" in str(stop.value)
    assert conduct["reach"](root) == [root]
    with pytest.raises(conduct["Stop"]) as stop:
        next_roots()
    assert "the primary's .git moved" in str(stop.value)
    (root / ".git").unlink()
    (root / ".git").write_text(f"gitdir: {neighbour}/.git\n")
    with pytest.raises(conduct["Stop"]):
        conduct["preconditions"](root, "codex")
    with pytest.raises(conduct["Stop"]) as stop:
        next_roots()
    assert "the primary's .git moved" in str(stop.value)
    (root / ".git").write_text("gitdir: nowhere\n")
    with pytest.raises(conduct["Stop"]) as stop:
        next_roots()
    assert "the primary's .git moved" in str(stop.value)
    planted = root / ".minions" / "planted"
    planted.mkdir()
    _git(planted, "init", "-q", "-b", "main")
    _git(planted, "config", "core.worktree", str(planted))
    (root / ".git").write_text(f"gitdir: {planted}/.git\n")
    with pytest.raises(conduct["Stop"]):
        conduct["preconditions"](root, "codex")
    (root / ".git").unlink()
    aside.rename(root / ".git")
    shutil.rmtree(planted)
    commondir = root / ".git" / "worktrees" / "0001-todo" / "commondir"
    kept = commondir.read_text()
    commondir.write_text(f"{neighbour}/.git\n")
    assert next_roots() == [str(root / ".git"), *gitdir_roots, str(root), str(tree)]
    commondir.write_text(kept)
    # A worker that swaps a fresh log for a link before the spawn writes it gains
    # nothing: the conductor writes the file it made, never the link's target.
    target = tmp_path / "operator.rc"
    target.write_text("kept\n")
    made = conduct["_free_log"]

    def swapped(root: Path, parts: tuple[str, ...], name: str) -> object:
        found = made(root, parts, name)
        log = root.joinpath(*parts) / f"{name}.log"
        log.unlink()
        log.symlink_to(target)
        return found

    conduct["main"].__globals__["_free_log"] = swapped
    conductor.spawn("0009-swap", "build", tree, "Do it.", ("codex", None, None))
    conduct["main"].__globals__["_free_log"] = made
    assert target.read_text() == "kept\n"
    conduct["main"].__globals__["work"] = started
    conductor.log.path.unlink()

    models = root / ".minions" / "changes" / "0001-todo"
    models.mkdir(parents=True, exist_ok=True)
    (models / "models.toml").write_text('[converge]\ntier = "high"\n')

    work = conduct["work"]
    claim = tmp_path / "claim"
    claim.mkdir()
    sees_itself = (
        "import os, sys, time\n"
        "for _ in range(500):\n"
        "    held = os.listdir(sys.argv[1])\n"
        "    if held == [str(os.getpid())]:\n"
        "        if open(os.path.join(sys.argv[1], held[0])).read().strip():\n"
        "            sys.exit(0)\n"
        "    time.sleep(0.01)\n"
        "sys.exit(1)\n"
    )
    command = [sys.executable, "-c", sees_itself, str(claim)]
    assert work(command, tmp_path, tmp_path / "held.log", claim) == (0, False)
    assert list(claim.iterdir()) == []
    assert work([sys.executable, "-c", ""], tmp_path, tmp_path / "w.log", None) == (
        0,
        False,
    )

    calls = fake("deny", "heredoc")
    assert argv("claude", "Do it.", root, None, None, repo) == [
        sys.executable,
        "-S",
        str(_WORKER),
        f"Do it.\n\n{rules}",
    ]
    assert (
        _main(conduct, root, "run", "--executor", "claude", monkeypatch=monkeypatch)
        == 0
    )
    assert "converge-conformance-r1 0001-todo" in _calls(calls)
    lines = _log(root)
    assert any(
        line.endswith(" · 0001-todo · denied — build · Bash(rm -rf build)")
        for line in lines
    )
    log = conduct["last_log"](root / ".minions" / "runs")
    assert (
        _main(conduct, root, "log", "--verify", str(log), monkeypatch=monkeypatch) == 0
    )
    capsys.readouterr()
    _main(conduct, root, "report", monkeypatch=monkeypatch)
    assert (
        ' · denied Bash(rm -rf build), Bash(git commit -m "$(cat <<EOF build EOF )") · '
    ) in capsys.readouterr().out


@pytest.mark.slow
def test_approve_gate_records_the_hash(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    home = tmp_path / "operator-home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    root = _primary(tmp_path)
    _commit(root, {"Makefile": "gate:\n\techo a\n"}, "gate")
    change = "0002-gate"
    tree = _version(root, change, "- [ ] 1 — One\n")
    _commit(tree, {f"openspec/changes/{change}/design.md": "# X\n"}, "design")
    # make runs `$(shell)` as it reads: the worker's makefile is code it wrote.
    ran = tmp_path / "ran.log"
    gate = f"$(shell echo ran >> {ran})\n.IGNORE:\ngate:\n\techo a\n"
    _commit(tree, {"Makefile": gate}, "build")
    conduct = _conduct()
    base = _git(tree, "merge-base", "main", "HEAD")
    script = _REPO / "skills" / "mf-converge" / "scripts" / "gate_check.py"
    gate_check = [sys.executable, str(script), "--change", change]

    def check(*args: str) -> subprocess.CompletedProcess[str]:
        argv = [*gate_check, "--base", base, *args]
        return subprocess.run(argv, cwd=tree, capture_output=True, text=True)

    def approve(*args: str) -> tuple[int, str]:
        capsys.readouterr()
        code = _main(
            conduct, root, "approve-gate", change, *args, monkeypatch=monkeypatch
        )
        return code, capsys.readouterr().out

    # The check, run in the worker's sandbox, prints the hash in the halt it shows.
    hashed = check("--digest").stdout.strip()
    halt = check()
    assert halt.returncode == 1, halt.stdout
    assert "\n  added: Makefile: .IGNORE:\n" in halt.stdout
    assert halt.stdout.endswith(f"/mf-ship approve-gate {change} {hashed}.\n")

    assert approve("--yes", "not-a-hash")[0] == 1
    folder = home / ".mf-ship-origin" / f"{layout.digest(root)}.gate"
    assert not folder.exists()
    ran.unlink()
    lapses = []
    code, out = approve("--yes", hashed)
    assert (code, out) == (0, f"approve-gate: approved — {hashed} · {change}\n")
    assert (folder / change).read_text() == f"{hashed}\n"
    assert (
        folder.stat().st_mode & 0o777,
        (folder / change).stat().st_mode & 0o777,
    ) == (
        0o700,
        0o600,
    )
    # Outside the sandbox, approve-gate runs none of the branch's makefiles.
    if ran.exists():
        lapses.append("approve-gate ran the branch's makefile")

    # The digest conduct.py names the folder by is the one gate_check.py reads.
    checked = check()
    assert checked.stdout.startswith(f"gate: approved — {hashed}\n"), checked.stdout

    # A phase's halt on its staged tree is approved by the hash that halt names.
    (tree / "Makefile").write_text(f"{gate}\techo b\n")
    _git(tree, "add", "Makefile")
    staged = _git(tree, "write-tree")
    hashed = check("--digest", "--head", staged).stdout.strip()
    code, out = approve("--yes", hashed)
    if code != 0:
        lapses.append(f"the staged tree's hash: {out.strip()}")
    checked = check("--head", staged)
    if not checked.stdout.startswith(f"gate: approved — {hashed}\n"):
        lapses.append(f"the staged check: {checked.stdout.splitlines()[0]}")
    assert not lapses, lapses


# The pin: the conductor's copy of the findings format, as it stands.
# Why: 0138-findings design D2, its cases e, g, h, i, j and o.


def _pin_card(
    ident: str,
    grade: str,
    status: str = "open",
    fix: str = "a fix · size: a test.",
    category: str = "stability",
) -> str:
    role = "adversarial" if ident.startswith(("S", "A")) else "conformance"
    return (
        f"- **{ident} — a finding**\n"
        f"  - **Priority:** {grade} · {role} · {category} — why.\n"
        f"  - **Fix:** {fix}\n"
        f"  - **Status:** {status}\n"
    )


def _pin_runs(tmp_path: Path, conformance: str = "", adversarial: str = "") -> Path:
    """Return a run directory whose change `0001-a` holds both files, these cards."""
    runs = tmp_path / ".minions"
    folder = runs / "changes" / "0001-a"
    folder.mkdir(parents=True, exist_ok=True)
    for role, body in (("conformance", conformance), ("adversarial", adversarial)):
        front = "---\nverdict: changes-requested\nhead: a\n---\n\n"
        (folder / f"{role}.md").write_text(front + body)
    return runs


def test_pin_g_conduct_reads_the_fix_size(tmp_path: Path) -> None:
    fixes = (
        "a fix · size: one line.",
        "a fix · size: `a test`.",
        "a fix · size: one line and a test",
        "a size: big · size: a test.",
        "a fix · size: a test. note: x",
        "a fix",
    )
    body = "".join(
        _pin_card(f"R{n}", "blocking", fix=fix) for n, fix in enumerate(fixes, 1)
    )

    assert _conduct()["_open_blockers"](_pin_runs(tmp_path, body), "0001-a") == [
        ("R1", "one line"),
        ("R2", "a test"),
        ("R3", "one line and a test"),
        ("R4", "a test"),
        ("R5", "a design change"),
        ("R6", "a design change"),
    ]


def test_pin_g_conduct_counts_an_open_blocker(tmp_path: Path) -> None:
    statuses = ("open", "`open` — x", "open, then fixed", "opened", "fixed — was open")
    body = "".join(
        _pin_card(f"R{n}", "blocking", status) for n, status in enumerate(statuses, 1)
    )

    assert _conduct()["_open_blockers"](_pin_runs(tmp_path, body), "0001-a") == [
        ("R1", "a test"),
        ("R2", "a test"),
        ("R3", "a test"),
    ]


def test_pin_i_conduct_a_security_card_fails_closed() -> None:
    conduct = _conduct()
    security = conduct["_security_card"]

    def card(priority: str) -> str:
        return f"- **S1 — a**\n  - **Priority:** {priority}\n"

    assert security(card("high · adversarial · injection — why."))
    assert security(card("critical · adversarial"))
    for named in mflib.findings.NON_SECURITY:
        assert not security(card(f"high · adversarial · {named} — why.")), named
    assert not security(card("medium · adversarial · security — why."))


def test_pin_i_conduct_security_blocks_and_holds(tmp_path: Path) -> None:
    conduct = _conduct()
    blocks, held = conduct["_security_blocks"], conduct["_security_held"]
    adversarial = _pin_card(
        "S1", "high", "wontfix — x", category="security"
    ) + _pin_card("S2", "high", category="stability")
    runs = _pin_runs(tmp_path, adversarial=adversarial)

    assert blocks(runs, "0001-a", "halt — amend needed — R1, S1 · head a")
    assert not blocks(runs, "0001-a", "halt — amend needed — S2 · head a")
    assert not blocks(runs, "0001-a", "halt — S1 · amend needed — R1")
    assert blocks(runs, "0002-b", "halt — amend needed — R1")
    assert held(runs, "0001-a", "halt — amend needed — S1 · head a")
    assert not held(runs, "0001-a", "halt — cap reached")
    assert held(runs, "0002-b", "halt — cap reached")
    opened = adversarial.replace("wontfix — x", "open — x")
    (runs / "changes" / "0001-a" / "adversarial.md").write_text(opened)
    assert held(runs, "0001-a", "halt — cap reached")


def _pin_judged(tmp_path: Path) -> tuple[Path, Path, str]:
    """Return a primary checkout, its run directory's change folder, and `HEAD`."""
    root = _primary(tmp_path)
    folder = root / ".minions" / "changes" / "0001-a"
    folder.mkdir(parents=True)
    return root, folder, _git(root, "rev-parse", "HEAD")


def test_pin_j_conduct_unjudged_names_why(tmp_path: Path) -> None:
    unjudged = _conduct()["_unjudged"]
    root, folder, head = _pin_judged(tmp_path)
    (folder / "conformance.md").write_text(f"---\nhead: {head}\nverdict: clean\n---\n")

    def why() -> str | None:
        return unjudged(root / ".minions", root, "0001-a", skips=frozenset())

    assert why() == "no adversarial findings file"
    (folder / "adversarial.md").write_text(f"---\nhead: {head}\n---\n")
    assert why() == "adversarial: verdict None"
    (folder / "adversarial.md").write_text("---\nhead: abc1234\nverdict: clean\n---\n")
    assert why() == "adversarial: judged abc1234, not HEAD"
    (folder / "adversarial.md").write_text(f"---\nhead: {head}\nverdict: clean\n---\n")
    assert why() is None


@pytest.mark.slow
def test_a_recorded_card_commit_leaves_a_version_judged(tmp_path: Path) -> None:
    conduct = _conduct()
    root, folder, head = _pin_judged(tmp_path)
    runs = root / ".minions"
    for role in _ROLES:
        (folder / f"{role}.md").write_text(f"---\nhead: {head}\nverdict: clean\n---\n")
    halt = f"halt — amend needed — R1 · head {head}"

    def why() -> str | None:
        return conduct["_unjudged"](runs, root, "0001-a", skips=frozenset())

    _commit(root, {f"{layout.debt_rel()}/0001-R1.md": "card\n"}, "chore: cards")
    assert why() == f"conformance: judged {head}, not HEAD"
    assert conduct["_answered"](runs, root, "0001-a", halt) is True
    parent, tree = (
        _git(root, "rev-parse", "HEAD~1"),
        _git(root, "rev-parse", "HEAD^{tree}"),
    )
    line = marks.record_commit("converge", parent, tree, ["0001·R1"], [])
    marks.append(root, "0001-a", marks.DEBT_RECORD, line)
    assert why() is None
    assert conduct["_answered"](runs, root, "0001-a", halt) is False
    _commit(root, {"x.txt": "x\n"}, "x")
    assert why() == f"conformance: judged {head}, not HEAD"
    assert conduct["_answered"](runs, root, "0001-a", halt) is True


def test_pin_j_conduct_amendable_needs_both_files_clean(tmp_path: Path) -> None:
    amendable = _conduct()["_amendable"]
    runs = _pin_runs(tmp_path)
    folder = runs / "changes" / "0001-a"
    (folder / "status_log.md").write_text(
        "# t\n\n## Run 2 — d · catch-up\n10:00:00 · round 1 · halt — cap reached\n"
    )
    halt = "halt — cap reached"

    assert amendable(runs, "0001-a", "halt — amend needed — R1")
    assert not amendable(runs, "0001-a", halt)
    (folder / "conformance.md").write_text("---\nverdict: clean\n---\n")
    assert not amendable(runs, "0001-a", halt)
    (folder / "adversarial.md").write_text("---\nverdict: clean\n---\n")
    assert amendable(runs, "0001-a", halt)
    (folder / "adversarial.md").unlink()
    assert not amendable(runs, "0001-a", halt)


@pytest.mark.slow
def test_pin_j_conduct_answered_needs_each_head(tmp_path: Path) -> None:
    answered = _conduct()["_answered"]
    root, folder, halted = _pin_judged(tmp_path)
    _commit(root, {"x.txt": "x\n"}, "x")
    (folder / "status_log.md").write_text(
        "# t\n\n## Run 1 — d\n"
        f"10:00:01 · round 1 · halt — amend needed — R1 · head {halted}\n"
        "10:00:00 · round 1 · start — base a · head b\n"
    )
    halt = f"halt — amend needed — R1 · head {halted}"
    runs = root / ".minions"
    (folder / "conformance.md").write_text(f"---\nhead: {halted}\n---\n")

    assert not answered(runs, root, "0001-a", halt)
    (folder / "adversarial.md").write_text("---\nverdict: clean\n---\n")
    assert not answered(runs, root, "0001-a", halt)
    (folder / "adversarial.md").write_text(f"---\nhead: {halted}\n---\n")
    assert answered(runs, root, "0001-a", halt)


def test_pin_o_conduct_stamped_sets_the_model_in_place() -> None:
    stamped = mflib.findings.stamped
    assert stamped(
        "---\ntype: c\nmodel: x\nround: 1\ntokens: 3\n---\nmodel: y\n", "m", 5
    ) == ("---\ntype: c\nmodel: m\ntokens: 5\nround: 1\n---\nmodel: y\n")
    assert stamped("\n---\nmodel: x\n---\n", "m", 5) is None
    assert stamped("---\ntype: c\n---\nbody\n---\nmodel: x\n---\n", "m", None) == (
        "---\ntype: c\nmodel: m\n---\nbody\n---\nmodel: x\n---\n"
    )


def test_pin_o_conduct_stamp_keeps_mode_0600(tmp_path: Path) -> None:
    stamp = _conduct()["_stamp"]
    folder = tmp_path / "folder"
    folder.mkdir()
    findings = folder / "conformance.md"
    findings.write_bytes(b"---\nmodel: x\n---\n\xff\n")
    findings.chmod(0o644)

    stamp(folder, "conformance.md", "m", 5)

    assert (
        findings.read_text()
        == "---\nmodel: m\ntokens: 5\n---\n\N{REPLACEMENT CHARACTER}\n"
    )
    assert findings.stat().st_mode & 0o777 == 0o600
    target = tmp_path / "target.md"
    target.write_text("---\nmodel: x\n---\n")
    findings.unlink()
    findings.symlink_to(target)
    stamp(folder, "conformance.md", "m", 5)
    assert target.read_text() == "---\nmodel: x\n---\n"
    linked = tmp_path / "linked"
    linked.symlink_to(folder)
    stamp(linked, "conformance.md", "m", 5)
    assert target.read_text() == "---\nmodel: x\n---\n"


def test_fix_stamp_conduct_keeps_the_file_when_its_write_fails(tmp_path: Path) -> None:
    stamp = _conduct()["_stamp"]
    folder = tmp_path / "folder"
    folder.mkdir()
    findings = folder / "conformance.md"
    findings.write_text("---\nmodel: x\n---\n")
    # Neither staged name can be made, so the write fails before its rename.
    (folder / "conformance.md.tmp").mkdir()
    (folder / ".conformance.md").mkdir()

    stamp(folder, "conformance.md", "m", 5)

    assert findings.read_text() == "---\nmodel: x\n---\n"


def test_pin_malformed_conduct_unjudged_reads_the_files_own_verdict(
    tmp_path: Path,
) -> None:
    unjudged = _conduct()["_unjudged"]
    root, folder, head = _pin_judged(tmp_path)
    clean = f"---\nhead: {head}\nverdict: clean\n---\n\n"
    (folder / "conformance.md").write_text(clean)
    (folder / "adversarial.md").write_text(clean + _pin_card("S-1", "high"))

    assert unjudged(root / ".minions", root, "0001-a", skips=frozenset()) is None


# The fix: the conductor's readers on the module's one form.
# Why: 0138-findings design D4 to D9.


def test_fix_extent_conduct_a_card_ends_at_a_heading(tmp_path: Path) -> None:
    grade = "  - **Priority:** blocking · conformance · stability — why.\n"
    body = (
        f"- **R1 — a finding**\n{grade}  - **Status:** open\n\n"
        "  - **Fix:** a fix · size: one line.\n"
        f"- **R2 — a finding**\n{grade}  - **Status:** open\n"
        "## Refuted\n\n  - **Fix:** a fix · size: a test.\n"
    )

    assert _conduct()["_open_blockers"](_pin_runs(tmp_path, body), "0001-a") == [
        ("R1", "one line"),
        ("R2", "a design change"),
    ]


def test_fix_field_conduct_reads_a_colon_outside(tmp_path: Path) -> None:
    body = (
        "- **R1 — a finding**\n"
        "  - **Priority**: blocking · conformance · stability — why.\n"
        "  - **Fix**: a fix · size: a test.\n"
        "  - **Status**: open\n"
    )

    assert _conduct()["_open_blockers"](_pin_runs(tmp_path, body), "0001-a") == [
        ("R1", "a test")
    ]


def test_fix_word_conduct_counts_a_blocker_in_capitals(tmp_path: Path) -> None:
    body = (
        _pin_card("R1", "blocking", "Open")
        + _pin_card("R2", "blocking", "**open**")
        + _pin_card("R3", "**blocking**")
    )
    adversarial = _pin_card("S1", "**high**")
    runs = _pin_runs(tmp_path, body, adversarial)

    assert _conduct()["_open_blockers"](runs, "0001-a") == [
        ("R1", "a test"),
        ("R2", "a test"),
        ("R3", "a test"),
        ("S1", "a test"),
    ]


def test_fix_word_conduct_holds_a_security_card_on_a_status_it_does_not_know(
    tmp_path: Path,
) -> None:
    held = _conduct()["_security_held"]
    for status, holds in (
        ("reopened", True),
        ("", True),
        ("**Open**", True),
        ("`Wontfix` — x", False),
        ("fixed", False),
    ):
        card = _pin_card("S1", "high", status, category="`Security`")
        runs = _pin_runs(tmp_path, adversarial=card)
        assert held(runs, "0001-a", "halt — cap reached") is holds, status


def test_fix_security_conduct_reads_a_card_as_converge_does() -> None:
    security = _conduct()["_security_card"]
    for priority in (
        "high · adversarial · `Security` — why.",
        "**critical** · adversarial · injection — why.",
        "high · adversarial · `Stability` — why.",
        "high · adversarial",
        "medium · adversarial · security — why.",
    ):
        card = mflib.findings.Card("S1", "adversarial", {"Priority": priority})
        text = f"- **S1 — a**\n  - **Priority:** {priority}\n"
        assert security(text) is card.security, priority


def test_fix_ids_conduct_reads_a_card_off_the_ids_as_malformed(tmp_path: Path) -> None:
    conduct = _conduct()
    halt = "halt — amend needed — A1 · head a"
    for ident in ("A1", "S-1"):
        card = _pin_card(ident, "high", "wontfix — x", category="stability")
        runs = _pin_runs(tmp_path, adversarial=card)
        assert conduct["_security_blocks"](runs, "0001-a", halt), ident
        assert conduct["_security_held"](runs, "0001-a", "halt — cap reached"), ident
        assert conduct["_open_blockers"](runs, "0001-a") is None, ident
    runs = _pin_runs(tmp_path, adversarial="## Findings\n\n  - **Status:** open\n")
    assert conduct["_security_held"](runs, "0001-a", "halt — cap reached")
    # Twin: the same card on the contract's ids bars nothing.
    card = _pin_card("S1", "high", "wontfix — x", category="stability")
    runs = _pin_runs(tmp_path, adversarial=card)
    assert not conduct["_security_held"](runs, "0001-a", "halt — cap reached")
    assert conduct["_open_blockers"](runs, "0001-a") == []


def test_fix_frontmatter_conduct_reads_the_whole_value() -> None:
    frontmatter = _conduct()["_frontmatter"]
    for text, value in (
        ("---\nverdict:\nclean\n---\n", ""),
        ("---\nverdict: clean # note\n---\n", "clean # note"),
        ("---\nverdict: clean\n", None),
        ("---\nhead: a\n---\nverdict: clean\n", None),
        ("verdict: clean\n", None),
    ):
        assert frontmatter(text, "verdict") == value, text


def test_fix_read_conduct_replaces_a_bad_byte(tmp_path: Path) -> None:
    conduct = _conduct()
    root, folder, head = _pin_judged(tmp_path)
    runs = root / ".minions"
    for role in ("conformance", "adversarial"):
        (folder / f"{role}.md").write_bytes(
            f"---\nhead: {head}\nverdict: clean\n---\n".encode() + b"\xff\n"
        )

    assert conduct["_unjudged"](runs, root, "0001-a", skips=frozenset()) is None
    blocker = f"---\nverdict: x\n---\n\n{_pin_card('R1', 'blocking')}"
    (folder / "conformance.md").write_bytes(blocker.encode() + b"\xff\n")
    assert conduct["_open_blockers"](runs, "0001-a") == [("R1", "a test")]
    # A file of a bad byte alone holds no frontmatter: it is malformed, a security card.
    (folder / "adversarial.md").write_bytes(b"\xff")
    halt = "halt — amend needed — S1 · head a"
    assert conduct["_security_blocks"](runs, "0001-a", halt)
    assert conduct["_security_held"](runs, "0001-a", "halt — cap reached")
    assert conduct["_open_blockers"](runs, "0001-a") is None


def test_fix_read_conduct_refuses_a_link(tmp_path: Path) -> None:
    conduct = _conduct()
    root, folder, head = _pin_judged(tmp_path)
    runs = root / ".minions"
    clean = f"---\nhead: {head}\nverdict: clean\n---\n"
    (folder / "conformance.md").write_text(clean)
    (folder / "status_log.md").write_text(
        "# t\n\n## Run 2 — d · catch-up\n10:00:00 · round 1 · halt — cap reached\n"
    )
    target = tmp_path / "target.md"
    target.write_text(clean)
    (folder / "adversarial.md").symlink_to(target)

    assert conduct["_unjudged"](runs, root, "0001-a", skips=frozenset()) == (
        "adversarial.md cannot be read: Too many levels of symbolic links"
    )
    assert not conduct["_amendable"](runs, "0001-a", "halt — cap reached")
    assert conduct["_open_blockers"](runs, "0001-a") is None
    assert conduct["_security_blocks"](runs, "0001-a", "halt — amend needed — S1")
    # Twin: the same text in a regular file is read.
    (folder / "adversarial.md").unlink()
    (folder / "adversarial.md").write_text(clean)
    assert conduct["_unjudged"](runs, root, "0001-a", skips=frozenset()) is None
    assert conduct["_amendable"](runs, "0001-a", "halt — cap reached")
    assert conduct["_open_blockers"](runs, "0001-a") == []


# The pin: the conductor's copy of the debt file's rules, as it stands.
# Why: 0139-debt design D1.


def test_debt_pin_cards(tmp_path: Path) -> None:
    conduct = _conduct()
    part = conduct["_cards_part"]
    primary, tree = tmp_path / "main", tmp_path / "0001-a"
    debt = primary / ".minions" / "debt.md"
    debt.parent.mkdir(parents=True)
    tree.mkdir()
    assert part(tree, primary, "0001-a") == "cards none"
    # A debt it may not read is named in the change's line, and the report goes on.
    debt.mkdir()
    assert part(tree, primary, "0001-a") in {
        "debt unreadable: .minions/debt.md: it is not a file",
        "debt unreadable: .minions/debt.md: Is a directory",
    }
    debt.rmdir()
    text = (
        "# Debt\n\n## 0000-z\n\n- **0000·R1 — z**\n\n## 0001-a  \n\n"
        "- **0001·R1 — a**\n  - **0001·R9 — indented**\n### a note\n"
        "- **R2 — unqualified**\n## 0002-b\n\n- **0002·R1 — b**\n"
    )
    target = tmp_path / "target.md"
    target.write_text(text)
    debt.symlink_to(target)
    assert part(tree, primary, "0001-a") == (
        "debt unreadable: .minions/debt.md: it is a link"
    )
    debt.unlink()
    debt.write_text(text)
    # turns: G24 — the cards are the change's by its number, not by its section.
    assert part(tree, primary, "0001-a") == "cards 0001·R1"
    debt.write_bytes(text.encode() + b"## 0001-a\n\n- **0001\xff - a**\n")
    # turns: G24 — a bad byte makes the old file unreadable, no replacement character.
    assert part(tree, primary, "0001-a") == (
        "debt unreadable: .minions/debt.md: it is not UTF-8"
    )
    debt.write_text(text)
    # The tree's folder joins the old file's: its card wins by id, a bad entry is named.
    folder = tree / ".factory" / "debt"
    folder.mkdir(parents=True)
    (folder / "0001-R1.md").write_text("- **0001·R1 — won**\n")
    (folder / "0001-R2.md").write_text("- **0001·R2 — new**\n")
    (folder / "0001-r3.md").write_text("x\n")
    assert part(tree, primary, "0001-a") == (
        "cards 0001·R1 0001·R2"
        " · bad entry .factory/debt/0001-r3.md: it is not a card's name"
    )
    (tree / ".factory").rename(tmp_path / "gone")
    (tree / ".factory").symlink_to(tmp_path / "gone")
    assert part(tree, primary, "0001-a") == "debt unreadable: .factory: it is a link"


def _linked_minions(root: Path) -> Path:
    """Make `root`'s `.minions` a link to a folder outside it; return that folder."""
    outside = root.parent / "outside"
    outside.mkdir()
    (root / ".minions").symlink_to(outside)
    with (root / ".git" / "info" / "exclude").open("a") as exclude:
        exclude.write(".minions\n")
    return outside


def _swap_minions(root: Path) -> Path:
    """Move `root`'s `.minions` outside it and leave a link there; return the folder."""
    outside = root.parent / "outside"
    (root / ".minions").rename(outside)
    (root / ".minions").symlink_to(outside)
    return outside


def test_a_restamp_is_refused_at_a_link_at_minions(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    restamp = _conduct()["_restamp"]
    root = _primary(tmp_path)
    outside = _linked_minions(root)
    log = outside / "changes" / "0001-todo" / "status_log.md"
    log.parent.mkdir(parents=True)
    buried = "10:00:00 · round 1 · done — ok"
    text = f"# t\n\n## Run 1 — d\n10:01:00 · round 1 · debt — d\n{buried}\n"
    log.write_text(text)

    assert restamp(root / ".minions", "0001-todo", buried) == 2

    assert capsys.readouterr().out.startswith("stamp: cannot stamp — ")
    assert log.read_text() == text


def test_a_free_log_is_refused_at_a_link_at_minions(tmp_path: Path) -> None:
    free_log = _conduct()["_free_log"]
    root = _primary(tmp_path)
    outside = _linked_minions(root)

    with pytest.raises(OSError, match=r"symbolic links|Not a directory"):
        free_log(root, (".minions", "changes", "0001-todo", "logs"), "build")

    assert list(outside.iterdir()) == []


def test_migrate_layout_is_refused_at_a_link_at_minions(
    tmp_path: Path, fake: Callable[..., Path]
) -> None:
    conduct = _conduct()
    fake()
    root = _primary(tmp_path)
    conductor = conduct["Run"](root, "claude")
    outside = _swap_minions(root)
    planted = plant_old(outside, "0001-todo", "build/{}.done")

    assert conductor.migrate_layout() == (
        ".minions is a link: a person settles what it names"
    )

    assert planted.read_text() == "old\n"
    assert not (outside / "changes").exists()


@pytest.mark.slow
def test_a_cut_reservation_is_refused_at_a_link_at_minions(tmp_path: Path) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    brief = tmp_path / "brief.md"
    brief.write_text("# brief\n")
    _queued(conduct, root, "0001-a", brief)
    conductor, _, _ = _landing(conduct, root)
    swapped: list[Path] = []

    # The cut check's own box refuses a linked `.minions`: the link comes after it.
    def checked(change: str, entry: object, tree: Path) -> tuple[None, None]:
        swapped.append(_swap_minions(root))
        return None, None

    conductor.checked_cut = checked

    with pytest.raises(OSError, match=r"symbolic links|Not a directory"):
        conductor.cutting("0001-a")

    assert (swapped[0] / "cuts" / "0001-a").is_file()


@pytest.mark.slow
def test_a_grant_is_refused_at_a_link_at_minions(
    tmp_path: Path,
    fake: Callable[..., Path],
    capsys: pytest.CaptureFixture[str],
) -> None:
    conduct = _conduct()
    fake("grant-halts")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _cards(root, "0001-todo", head, "a design change")
    started: list[tuple[Path, str]] = []
    swapped: list[Path] = []
    real = conduct["grant"].__globals__["preconditions"]

    def spy(primary: Path, executor: str) -> int:
        started.append((primary, executor))
        return 4242

    # The stage's reads refuse a linked `.minions`: the link comes after them.
    def checked(cwd: Path, executor: str) -> object:
        held = real(cwd, executor)
        swapped.append(_swap_minions(root))
        return held

    conduct["grant"].__globals__["_start_run"] = spy
    conduct["grant"].__globals__["preconditions"] = checked

    with pytest.raises(conduct["Stop"]) as stop:
        conduct["grant"](root, "0001-todo", "claude")

    assert stop.value.code == 2
    assert str(stop.value).startswith("grant: cannot run — .minions/grants: ")
    assert not (swapped[0] / "grants").exists()
    assert started == []
    assert capsys.readouterr().out == ""


@pytest.mark.parametrize("planted", ["link", "pipe", "folder"])
@pytest.mark.slow
def test_a_grant_is_refused_at_what_stands_at_its_name(
    tmp_path: Path, fake: Callable[..., Path], planted: str
) -> None:
    conduct = _conduct()
    fake("grant-halts")
    root = _primary(tmp_path)
    tree = _version(root, "0001-todo", "- [x] 1 — Todo\n")
    head = _git(tree, "rev-parse", "HEAD")
    _done(root, "0001-todo", head)
    _cards(root, "0001-todo", head, "a design change")
    started: list[Path] = []
    conduct["grant"].__globals__["_start_run"] = lambda primary, executor: (
        started.append(primary) or 4242
    )
    name = root / ".minions" / "grants" / "0001-todo"
    name.parent.mkdir(parents=True)
    target = tmp_path / "target.txt"
    target.write_text("kept\n")
    if planted == "link":
        name.symlink_to(target)
    elif planted == "pipe":
        os.mkfifo(name)
    else:
        name.mkdir()

    # A pipe with no reader must refuse, never block the grant under the queue lock.
    def blocked(signum: int, frame: object) -> None:
        raise TimeoutError("the grant blocked on what stands at its name")

    before = signal.signal(signal.SIGALRM, blocked)
    signal.alarm(10)
    try:
        with pytest.raises(conduct["Stop"]) as stop:
            conduct["grant"](root, "0001-todo", "claude")
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, before)

    assert stop.value.code == 2
    assert str(stop.value).startswith("grant: cannot run — .minions/grants/0001-todo: ")
    assert started == []
    assert target.read_text() == "kept\n"


def _moved(root: Path) -> Path:
    """Stand `.factory/.gitignore` in `root`; return the run directory it picks."""
    (root / ".factory").mkdir()
    (root / ".factory" / ".gitignore").write_text("/local/\n")
    return root / ".factory" / "local"


def test_factory_refusal_a_link_at_factory_halts_the_cutters_command(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    aside = tmp_path / "aside"
    (aside / "local").mkdir(parents=True)
    (aside / ".gitignore").write_text("/local/\n")
    (root / ".factory").symlink_to(aside)

    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_run_dir"](root)

    assert (stop.value.code, str(stop.value)) == (
        1,
        "conduct: halt — .factory is a link or no folder",
    )


@pytest.mark.parametrize("planted", ["link", "none"])
def test_factory_refusal_a_link_or_no_folder_at_local_halts_naming_it(
    tmp_path: Path, planted: str
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    local = _moved(root)
    if planted == "link":
        local.symlink_to(tmp_path)

    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_run_dir"](root)

    assert (stop.value.code, str(stop.value)) == (
        1,
        "conduct: halt — .factory/local is a link or no folder",
    )


def test_factory_refusal_a_folder_at_local_is_the_cutters_run_directory(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    _moved(root).mkdir()

    assert conduct["_run_dir"](root) == root / ".factory" / "local"


@pytest.mark.parametrize("moved", [False, True], ids=["minions", "factory"])
def test_factory_refusal_a_file_at_the_runs_folder_is_a_stop(
    tmp_path: Path, moved: bool
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    state = _moved(root) if moved else root / ".minions"
    state.mkdir(parents=True)
    (state / "runs").write_text("x")
    shown = state.relative_to(root) / "runs"

    for make in (
        lambda: conduct["_runs_folder"](root, "run"),
        lambda: conduct["Run"](root, "claude"),
    ):
        with pytest.raises(conduct["Stop"]) as stop:
            make()
        assert stop.value.code == 2
        text = str(stop.value)
        assert text.startswith(f"run: cannot run — {shown}: ")
        assert text.endswith(f": a person settles what {shown} names")
    assert (state / "runs").read_text() == "x"


def test_factory_refusal_a_link_at_a_part_of_the_runs_folder_names_the_part(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    local = _moved(root)
    aside = tmp_path / "aside"
    aside.mkdir()
    local.symlink_to(aside)

    with pytest.raises(conduct["Stop"]) as stop:
        conduct["_runs_folder"](root, "run")

    assert stop.value.code == 2
    assert str(stop.value).startswith("run: cannot run — .factory/local/runs: ")
    assert str(stop.value).endswith(": a person settles what .factory/local names")
    assert list(aside.iterdir()) == []


@pytest.mark.parametrize("moved", [False, True], ids=["minions", "factory"])
def test_factory_refusal_each_layout_makes_its_runs_folder(
    tmp_path: Path, moved: bool
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    if moved:
        _moved(root)

    conduct["_runs_folder"](root, "run")

    where = root / ".factory" / "local" if moved else root / ".minions"
    other = root / ".minions" if moved else root / ".factory" / "local"
    assert (where / "runs").is_dir()
    assert not other.exists()


def test_factory_refusal_findings_and_the_status_log_read_the_moved_folder(
    tmp_path: Path,
) -> None:
    conduct = _conduct()
    root = _primary(tmp_path)
    local = _moved(root)
    folder = local / "changes" / "0001-a"
    folder.mkdir(parents=True)
    (folder / "conformance.md").write_text("---\nverdict: clean\n---\n")
    (folder / "status_log.md").write_text("## Run 1 — x\n")
    (root / ".minions" / "changes" / "0001-a").mkdir(parents=True)
    (root / ".minions" / "changes" / "0001-a" / "conformance.md").write_text("old\n")
    run = layout.run_dir(root)

    assert conduct["_findings"](run, "0001-a", "conformance") == (
        "---\nverdict: clean\n---\n"
    )
    assert conduct["_log_text"](run, "0001-a") == "## Run 1 — x\n"
