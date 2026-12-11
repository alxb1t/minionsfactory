# /// script
# requires-python = ">=3.12"
# dependencies = ["markdown-it-py>=3,<4"]
# ///
"""Take every cut version to the default branch, one agent process per station.

Why: 0040-mf-ship design D2.
"""

import argparse
import codecs
import collections
import contextlib
import errno
import functools
import hashlib
import html
import io
import itertools
import json
import math
import os
import re
import runpy
import selectors
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import tomllib
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import IO, TYPE_CHECKING, Any, NamedTuple, TextIO

if TYPE_CHECKING:
    from markdown_it import MarkdownIt
    from markdown_it.token import Token

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import mflib.claim
import mflib.commits
import mflib.debtfile
import mflib.findings
import mflib.halts
import mflib.judged
import mflib.kept
import mflib.layout
import mflib.line
import mflib.marks
import mflib.modelsfile
import mflib.platform
import mflib.queue
import mflib.releases
import mflib.runlog
import mflib.statefile
import mflib.statuslog

TIMEOUT = 10800
STAMP = "%Y%m%d-%H%M%S"
GIT_TIMEOUT = mflib.line.GIT_TIMEOUT
PUSH_TIMEOUT = 1800
PYPI_INDEX = "https://pypi.org/simple"
PREFETCH_SECONDS = 600
RETRIES = (0, 10, 30)
PUSH_RETRIES = (0, 10)
# A change number's reservation on origin: the ref prefix, and the tries at a taken
# number. Why: 0179-shared-main design D2.
RESERVE = "refs/heads/mf/changes/"
RESERVE_TRIES = 8
# The run log's branch on origin, and the tries at a push it refuses.
# Why: 0182-cloud-line design D26.
LOG_REF = "refs/heads/mf/log"
LOG_TRIES = 3
# The lost races in a row that halt a version. Why: 0179-shared-main design D5.
RACES = 3
REJOIN_POLL = 10
# The most of a file a worker leaves that `_bounded` reads.
READ_BYTES = 65536
# A Codex limit: the longest wait for a reset, and a window's share that counts as a
# limit, and the converge time a Codex probe needs. Why: 0104-codex-limits design D1;
# 0117-codex-converge design D4; 0119-debt-paydown-3b design D12.
LIMIT_WAIT = 900
PROBE_ROOM = 120
HEADROOM = 90
WINDOWS = {"primary": "5-hour", "secondary": "weekly"}
# A checker's fallback after Codex failures. Why: 0145-halts-alone design D4.
CODEX_FAILED = "codex failed"
INTEGRATE = Path(__file__).resolve().parents[2] / "mf-integrate/scripts/integrate.py"
CONVERGE = Path(__file__).resolve().parents[2] / "mf-converge/scripts/converge.py"
# The close's scripts: the gate and the plan check run by the conductor's Python, the
# metrics by `uv`. Why: 0144-gate-outside design D2.
GATE_RUN = CONVERGE.with_name("gate_run.py")
PLAN_CHECK = CONVERGE.with_name("plan_check.py")
# The cut's checker, run by the conductor's Python. Why: 0146-cut-catches design D1.
CUT_CHECK = Path(__file__).resolve().parents[2] / "mf-cut-change/scripts/cut_check.py"
# The release's fixed steps, run by the conductor's Python: it needs no package.
# Why: 0152-release-script design D1, D12.
RELEASE = Path(__file__).resolve().parents[2] / "mf-release/scripts/release.py"
CHECK_TAIL = 20
# A cut's checker or declared command is bounded in time and in the output it keeps.
# Why: 0146-cut-catches design D1, D6.
CUT_TIMEOUT = 1800
CUT_KEPT = 2000
# A sandboxed command's pipe is read in chunks, checked this often for a drain's end.
PIPE_CHUNK = 65536
DRAIN_TICK = 0.1
# The line the checker prints for each plan failure; a crash prints none.
CUT_HALT = mflib.halts.CUT
METRICS = Path(__file__).resolve().parents[2] / "mf-build/scripts/metrics.py"
CATALOGUE = "metrics/catalogue.toml"
# The brief's checker, and the runner of its `--models`.
# Why: 0106-cut-scripts design D7.
BRIEF_CHECK = Path(__file__).resolve().parents[2] / "mf-plan/scripts/brief_check.py"
# The line's roadmap reader, and the lines of a run `line` prints.
# Why: 0182-cloud-line design D31.
ROADMAP = Path(__file__).resolve().parents[2] / "mf-plan/scripts/roadmap.py"
LINE_TAIL = 20
# Seconds a reservation may go with no run line on `mf/log`, 6 h, before it is stalled.
# Why: 0182-cloud-line design D34.
STALL = 21600
UV_RUN = ("uv", "run", "--script")
PIN = Path(__file__).resolve().with_name("pin.py")
MOVED = "delta: changed on the default branch: "
# The integrate note stays under the bound `marks.read` holds a stop mark to.
NOTE_BOUND = 60000
# The probe's seeded spec. Why: 0176-subjects design D5.
PROBE_SPEC = Path(__file__).resolve().parents[1] / "assets/probe-spec.md"
DECISIONS = "docs/decisions.md"
# A started build's gate and rules: changed since its base, they are merged in.
GATE_FILES = ("Makefile", "*.mk", "AGENTS.md", "CODING_STANDARDS.md", "CONTRIBUTING.md")
SLUG = mflib.line.SLUG
CHANGE_ID = mflib.line.CHANGE_ID
DEPENDENCIES = "## Dependencies"
INLINE_HEADING = re.compile(r"<h[1-6](?:[\s/>]|$)", re.IGNORECASE)
BLOCK_HEADING = re.compile(r"<h[12](?:[\s/>]|$)", re.IGNORECASE)
APPROVED = ["item", "package", "constraint", "why"]
PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")
SPECIFIER = re.compile(r"[<>=!~][<>=!~,.0-9A-Za-z*+ -]*")
NPM_PREFIX = "npm:"
NPM_NAME = re.compile(r"(?:@[a-z0-9][a-z0-9._-]*/)?[a-z0-9][a-z0-9._-]*")
NPM_VERSION = re.compile(r"\d+\.\d+\.\d+(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?")
NPM_REGISTRY = "https://registry.npmjs.org/"
NPM_QUIET_DAYS = 7
LOCK_FILE = "package-lock.json"
UNAPPROVED = "design.md adds what the brief did not approve"
UNAPPROVED_NPM = "a package.json holds a direct npm package no row approves"
MANIFEST = "package.json"
DIRECT = ("dependencies", "devDependencies", "optionalDependencies", "peerDependencies")
CLAIM_SECONDS = 30
WAIT_SECONDS = 60
# A halt line no rescue or supervisor answers: `final — needs <action> · <reason>`.
# Why: 0145-halts-alone design D11.
FINAL = mflib.halts.FINAL
SHA256 = re.compile(r"[0-9a-f]{64}")
PROGRESS = re.compile(r"^- \[([ x])\] (\d+) — (.*)$", re.MULTILINE)
RELEASE_SUBJECT = mflib.commits.RELEASE
# Both names stay bound for the conductor's own use and for tests/test_runlog.py.
# Why: 0140-run-log design D2.
EVENT = mflib.runlog.EVENT
last_log = mflib.runlog.newest
TAG = re.compile(r"v\d+\.\d+\.\d+")
HALTS = mflib.line.HALTS
AMENDED = "amended: HEAD past the halted head"
# A halt before round 1 runs again once a run at its head.
# Why: 0084-ship-fixes-2 design D1.
RERUN = "re-run: halted before round 1 at this head"
RERAN = "halted before round 1 again at this head: a commit answers it"
HALT_HEAD = re.compile(r" · head ([0-9a-f]{7,40})$")
STUCK = (*HALTS, "waiting")
# The lines of each phase's append to the build's notes the run keeps.
# Why: 0102-build-per-phase design D3.
NOTES = 40
STATIONS = mflib.line.CONDUCTOR_STATIONS
FIXER = "converge.fix"
WORKERS = ("converge.conformance", "converge.adversarial", FIXER)
# The stations a missing Codex does not halt. Why: 0132-cloud-run design D5.
CHECKERS = tuple(name for name in WORKERS if name != FIXER)
# A phase the cut rates moderate builds on this table.
# Why: 0102-build-per-phase design D5.
MODERATE = "build.moderate"
# The close's spawn builds on this table, else `MODERATE`, else `[build]`.
# Why: 0144-gate-outside design D1.
CLOSE = "build.close"
# The repair build's phase word on its spawn line. Why: 0148-run-fields design D1.
REPAIR_PHASE = "repair"
# The rescue, supervisor, converge's workers and the moderate and close builds are
# no stage: planned with the stations'. Why: 0067-rescue D3, D5; 0089-supervisor D2;
# 0094-lighter-converge D1; 0102-build-per-phase D5; 0144-gate-outside D1.
PLANNED = (*STATIONS, "rescue", "supervise", *WORKERS, MODERATE, CLOSE)
# The stations a version is past at a stage: a limit halts it for none of them.
# Why: 0117-codex-converge design D8.
_BUILT = ("build", MODERATE, CLOSE)
_CONVERGED = (*_BUILT, "converge", FIXER)
PAST = {
    "converge": _BUILT,
    "converge-halted": _BUILT,
    "integrate": _CONVERGED,
    "integrating": _CONVERGED,
    "release": (*_CONVERGED, "integrate"),
}
RESCUED = ("converge-halted", "integrating")
RESCUES = 3
# A red gate on a loaded machine waits this long, polling this often, then runs again.
# Why: 0145-halts-alone design D3.
LOAD_WAIT = 1800
LOAD_POLL = 30
SUPERVISES = 2
DESIGN = "a design change"
# A supervisor at an integrate note stages Markdown under these alone.
# Why: 0090-supervisor-merge design D3.
SETTLES = ("openspec/", "docs/")
TEST_PATHS = ("tests/", "test/")
SETTLED = "the supervisor settled the note: integrate commits it"
SUPERVISOR = ("claude-opus-5-5", "high")
CHECKER_DEFAULT = ("claude-sonnet-5-5", "high")
AMENDS = ("tasks.md", "design.md")
# A line the converge fixer appends to a decision's entry; the run reads it as no
# decision change. Why: 0103-fewer-rounds design D3.
FIX_NOTE = re.compile(r"Fix note \(\d{4}-\d{2}-\d{2}, [RS]\d+\): \S.*")
ROLES = mflib.line.ROLES
# The Status words that leave a security card unheld. Why: 0138-findings design D5.
CLOSED = ("fixed", "verified", "wontfix", "accepted")
EXECUTORS = mflib.line.EXECUTORS
SKILLS_DIR = Path(__file__).resolve().parents[2]
# The longest one script's environment takes to build. Why: 0112-uv-race design D2.
SYNC_SECONDS = 600
CONFIG_CHANGED = "the local git config changed during the run: {file} differs"
GIT_FILES = (".git/config", ".git/info/attributes")
SCANNER = "betterleaks"
LEAKED = 3
SSH_COMMAND = mflib.line.SSH_COMMAND
TOOLS = ("Read", "Glob", "Grep", "Agent", "Skill")
# The tools a Claude worker starts with, by `--tools`; any other station takes
# `WORKER_TOOLS`. Why: 0100-worker-diet design D1.
STATION_TOOLS = {
    "cut": ("Bash", "Read", "Edit", "Write", "Glob", "Grep", "Skill", "Agent"),
    "probe": ("Bash", "Read"),
}
WORKER_TOOLS = ("Bash", "Read", "Edit", "Write", "Glob", "Grep", "Skill")
# A Claude worker's error for a tool its station lacks. Why: 0100-worker-diet design D5.
MISSING = "No such tool available"
COMMANDS = (
    *("git", "uv", "make", "python3", "openspec", "gh", "grep", "sed", "awk"),
    *("head", "tail", "cat", "ls", "wc", "echo", "mkdir", "rmdir", "date", "test"),
    *("diff", "find", "sort", "mktemp", "cp", "mv", "touch", "basename", "dirname"),
    *("readlink", "tr", "cut", "rm"),
)
DENIED = (
    *("git push --force", "git push -f", "git reset --hard", "git clean"),
    *("git branch -D", "git tag -d", "git worktree remove --force"),
)
# Each (subcommand, flag) also denied as globs: a `:*` rule matches `<prefix> *`, so
# never `--force-with-lease`, `-fu`, `git -C <dir> …` or a trailing flag. `clean`'s
# flag `-` gets no trailing form: its `-*` would match any flag after the word.
FORCED = (
    *(("push", "--force"), ("push", "-f"), ("push", "+"), ("reset", "--hard")),
    *(("clean", "-"), ("branch", "-D"), ("tag", "-d"), ("worktree remove", "--force")),
    ("worktree remove", "-f"),
)
DENIALS = ("has been denied", "needs approval", "denied by your permission settings")
SECRETS = (
    "~/.ssh",
    "~/.aws",
    "~/.config/gh",
    "~/.netrc",
    "~/.gnupg",
    "~/.kube",
    "~/.docker/config.json",
    "~/.git-credentials",
    "~/.config/git/credentials",
    "~/.npmrc",
    "~/.pypirc",
    "~/.codex/auth.json",
    "~/.claude/.credentials.json",
)
# Unset before each sandboxed command: the host names no credential of its own.
TOKENS = (
    *("GITHUB_TOKEN", "GH_TOKEN", "NPM_TOKEN", "NODE_AUTH_TOKEN"),
    *("UV_PUBLISH_TOKEN", "TWINE_PASSWORD"),
    *("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"),
    *("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN", "OPENAI_API_KEY"),
)
# Read-only by host: `upload.pypi.org` takes a package, and it is not here.
NETWORK = ("pypi.org", "files.pythonhosted.org")
DOMAIN = re.compile(r"[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)+")
# A build spawn builds one phase, or closes. Why: 0102-build-per-phase design D1, D2.
PROMPTS = {
    "build": "Run the mf-build skill for change {change} with phase={phase}.",
    "integrate": "Run the mf-integrate skill for change {change}{settled}.",
    "release": "Run the mf-release skill for change {change} with merge=yes.",
    "rescue": "Run the mf-rescue skill for change {change}{decide}.",
    "supervise": (
        "Run the mf-supervise skill for change {change} with decide=recommended"
        "{replan}{brief}."
    ),
    "cut": (
        "Run the mf-cut-change skill for change {change} with arguments"
        " `{change} {bump} brief={brief}{after}{beside} unattended=yes`{red}."
    ),
}
# A second cutter's prompt tail. Why: 0146-cut-catches design D2.
CUT_RED = (
    ", reading .minions/changes/{change}/cut.red: the lines the cut check failed on"
    " in the cut before"
)
SHELL_RULES = (
    "Shell rules for this run: one command per Bash call; no `$(…)`, shell variables"
    " or loops — run the inner command first and use its output literally;"
    " no here-document (<<): write a file with your editing tool; use"
    " `git -C <dir>`, never `cd`; never retry a denied command in a rewritten form"
    " to get past the list. Give these rules, word for word,"
    " to every subagent you start."
)
PROBE = (
    "In this directory, write the word ok to probe.txt, commit it with the"
    " message probe, then run make gate."
)
# A Codex probe's linked worktree: its index must be writable. Why: 0104-codex-limits
# design D6.
TREE_PROBE = (
    "Then run git write-tree in tree/ and write what it prints to tree/tree.txt."
)
# A Codex probe's second worker. Why: 0096-codex-ready design D8.
CHECKER_PROBE = (
    "You are converge's conformance checker for change 0001-probe in this directory."
    " Load the mf-converge skill's references/generic-conformance.md and"
    " references/worker.md. Judge the range {base}..{head}, its patch"
    " .minions/changes/0001-probe/diff.patch and openspec/changes/0001-probe/, and"
    " write .minions/changes/0001-probe/conformance.md to the worker reference's"
    " findings file contract. Edit nothing else."
)
# The frontmatter keys a worker writes, as the worker reference lists them: no converge
# run stamps a probe's file. Why: 0104-codex-limits design D5; 0151-stamps design D3.
FINDINGS_KEYS = (
    *("type", "plan", "project", "branch", "reviewed"),
    *("open_blocking", "verdict", "mode", "workers", "model", "executor", "packet"),
)
SCRATCH_IDENTITY = (
    *("-c", "user.name=mf-ship", "-c", "user.email=mf-ship@example.invalid"),
    *("-c", "commit.gpgsign=false"),
)
# A worker can write the common directory, and the conductor runs outside its sandbox.
# These stop a directory's hooks only; `CONFIG_PLAIN` stops a `hook.*` key's.
NO_HOOKS = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
# The upgrade step's git, as a release's: it signs nothing. Why: 0169 design D7.
STEP_OPTIONS = ("-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false")
ALLOWLIST = ".betterleaks.toml"
# The same, for a worker's git: `make gate` is the one check in a run. It signs
# nothing either: its sandbox cannot reach the signer. Why: 0137-cloud-session D3.
HOOKS_OFF = (
    "GIT_CONFIG_COUNT=4",
    *("GIT_CONFIG_KEY_0=core.hooksPath", "GIT_CONFIG_VALUE_0=/dev/null"),
    *("GIT_CONFIG_KEY_1=core.fsmonitor", "GIT_CONFIG_VALUE_1=false"),
    *("GIT_CONFIG_KEY_2=commit.gpgsign", "GIT_CONFIG_VALUE_2=false"),
    *("GIT_CONFIG_KEY_3=tag.gpgsign", "GIT_CONFIG_VALUE_3=false"),
)
# A worker's npm reads the run's cache offline and runs no install script.
# Why: 0121-ui-prepare design D4.
NPM_SETTINGS = ("npm_config_offline=true", "npm_config_ignore_scripts=true")
# A primary checkout and its common directory, None outside a repo.
type Repo = tuple[Path, Path | None]
# The URLs git fetches `origin` from, then the ones it pushes to.
type Urls = tuple[list[str], list[str]]
# The only keys a repo's own config may hold: each starts no program under `NO_HOOKS`,
# and any other halts, so a key git adds later fails closed. `lfs.*` stays off: LFS
# uploads from a `pre-push` hook, and no hook runs in a run.
CONFIG_PLAIN = re.compile(
    r"core\.(repositoryformatversion|filemode|bare|logallrefupdates|ignorecase"
    r"|precomposeunicode|symlinks|hookspath)"
    r"|(user|author|committer)\.(name|email)|user\.signingkey|commit\.gpgsign"
    r"|protocol\.version|pull\.(rebase|ff)|gc\.auto"
    r"|remote\..+\.(url|fetch|gh-resolved)"
    r"|branch\..+\.(remote|merge|rebase|description)"
)
# What `git lfs install` writes: under these names, any other value is a planted one.
LFS_CONFIG = {
    "lfs.repositoryformatversion": "0",
    "filter.lfs.clean": "git-lfs clean -- %f",
    "filter.lfs.smudge": "git-lfs smudge -- %f",
    "filter.lfs.process": "git-lfs filter-process",
    "filter.lfs.required": "true",
}
# A URL git reaches over a network. Any other form runs a program on this machine: a
# local path or `file://` runs that repo's hooks, and `<helper>::` runs the helper.
NETWORK_URL = re.compile(r"(https?|ssh|git)://.+|[^/:]+:(?!:|//).*")


class ShipLines(NamedTuple):
    """`AGENTS.md`'s `Ship tools:` and `Ship network:` values."""

    tools: list[str]
    network: list[str]


class Opened(NamedTuple):
    """An open merge as its supervisor found it: `HEAD`, `MERGE_HEAD`, index, mark."""

    head: str
    merge: str
    index: str
    written: int | None


class Stop(Exception):
    """End the command with `code`; the message is what it prints."""

    def __init__(self, code: int, message: str) -> None:
        """Keep the exit code beside the message."""
        super().__init__(message)
        self.code = code


class Unreachable(Stop):
    """A read of `origin` that failed: the run waits on it, and halts on no other."""


class Raced(Exception):
    """A push lost to another line and the run reset to origin: read the stage again."""


class Marked(Stop):
    """A mark that cannot be read or written: its version halts, naming it."""


class Over(Stop):
    """The run's spend reached `run_usd`: no worker starts, and its version halts.

    Why: 0182-cloud-line design D30.
    """


def _marked(change: str, error: Exception) -> Stop:
    """Return the halt of a mark's `Broken` or `Unwritten`, its words kept.

    Why: 0154-marks design D3, D5.
    """
    return Marked(1, f"conduct: halt — .minions/changes/{change}/{error}")


def _standing(primary: Path, change: str, name: str) -> bool:
    """Return whether a stop mark stands; one that cannot be read halts its version.

    Why: 0154-marks design D5.
    """
    try:
        return mflib.marks.standing(primary, change, name)
    except mflib.marks.Broken as error:
        raise _marked(change, error) from None


def _run(
    cwd: Path, *args: str, env: dict[str, str] | None = None, timeout: int = GIT_TIMEOUT
) -> subprocess.CompletedProcess[str]:
    """Return a finished git command run in `cwd`; a missing git stops with exit 2.

    Why: 0052-security-hardening design D9.
    """
    try:
        return subprocess.run(
            ["git", *NO_HOOKS, *args],
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            env={**(os.environ if env is None else env), "GIT_NO_LAZY_FETCH": "1"},
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError:
        raise Stop(2, "conduct: cannot run — git is missing") from None
    except subprocess.TimeoutExpired:
        raise Stop(2, f"conduct: cannot run — git {args[0]} timed out") from None


def _git(cwd: Path, *args: str) -> str:
    """Return a git command's stdout; a failure stops with exit 2."""
    done = _run(cwd, *args)
    if done.returncode != 0:
        lines = [line for line in done.stderr.splitlines() if line.strip()]
        first = lines[0] if lines else f"exit {done.returncode}"
        raise Stop(2, f"conduct: cannot run — git {args[0]} failed: {first}")
    return done.stdout


def _maybe(cwd: Path, *args: str) -> str | None:
    """Return a git command's stdout, or None when it exits non-zero."""
    done = _run(cwd, *args)
    return done.stdout if done.returncode == 0 else None


def _show(cwd: Path, rev: str, path: str) -> str | None:
    """Return the file at `path` in `rev`, or None when `rev` has none."""
    return _maybe(cwd, "show", f"{rev}:{path}")


def _ancestor(cwd: Path, older: str, newer: str) -> bool:
    """Return whether `older` is an ancestor of `newer`."""
    return _maybe(cwd, "merge-base", "--is-ancestor", older, newer) is not None


def _tagged(cwd: Path, tag: str) -> bool:
    """Return whether the tag exists."""
    return _maybe(cwd, "rev-parse", "-q", "--verify", f"refs/tags/{tag}") is not None


def _shipped(cwd: Path, rev: str, change: str) -> bool:
    """Return whether `rev` holds the change's archive folder."""
    path = f"{rev}:openspec/changes/archive/{change}"
    return _maybe(cwd, "cat-file", "-e", path) is not None


def _subject(cwd: Path, rev: str = "HEAD") -> str:
    """Return the subject line of `rev`."""
    return _git(cwd, "log", "-1", "--format=%s", rev).strip()


def default_branch(cwd: Path) -> str:
    """Return the branch `origin/HEAD` names, or `main`."""
    ref = _maybe(cwd, "symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    return ref.strip().removeprefix("origin/") if ref else "main"


def _common_dir(cwd: Path) -> Path | None:
    """Return git's common directory for `cwd`, or None outside a repo."""
    common = _maybe(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(common.strip()).resolve() if common else None


def primary_of(cwd: Path, *, kept: bool = True) -> Path:
    """Return the primary checkout of the repo holding `cwd`; outside one, exit 2.

    `kept=False` skips the kept-origin check, for a caller that pushes nothing.
    Why: 0052-security-hardening design D9; 0086-ship-fixes-3 design D6.
    """
    done = _run(cwd, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if done.returncode != 0 and "not a git repository" in done.stderr:
        raise Stop(2, "conduct: cannot run — not in a git repository")
    if done.returncode != 0:
        lines = [line for line in done.stderr.splitlines() if line.strip()]
        first = lines[0] if lines else f"exit {done.returncode}"
        raise Stop(
            2,
            f"conduct: cannot run — git rev-parse failed: {first};"
            f" run it as uv run --script {Path(__file__)}",
        )
    primary = mflib.layout.primary_of(Path(done.stdout.strip()).resolve())
    if (
        kept
        and not cwd.resolve().is_relative_to(primary)
        and not mflib.kept.origin_stands(primary)
    ):
        raise Stop(
            1,
            "conduct: halt — git names a repo outside this folder, and no run kept its"
            " URLs: run this in the primary, and if it halts there, remove the"
            " `commondir` file in `.git`, or restore `.git`",
        )
    return primary


def _repo(cwd: Path) -> Repo:
    """Return the primary checkout and common directory; outside a repo, `cwd`, None.

    Taken once, before the first worker: git's answer in a tree is worker-written.
    """
    common = _common_dir(cwd)
    if common is None:
        return cwd.resolve(), None
    return mflib.layout.primary_of(common), common


def _frontmatter(text: str, key: str) -> str | None:
    """Return a key's value in the text's leading `---` block.

    e.g. a findings file opening `verdict: clean` in its block, "verdict" → "clean"
    """
    return mflib.findings.frontmatter(text, key)


def _findings(runs: Path, change: str, role: str) -> str | None:
    """Return a role's findings file's text; None when it is missing or unread.

    Why: 0138-findings design D9.
    """
    file = mflib.layout.findings_file(mflib.layout.run_primary(runs), change, role)
    try:
        return mflib.findings.read(file)
    except OSError:
        return None


def _read_cards(runs: Path, change: str, role: str) -> list[mflib.findings.Card] | None:
    """Return a role's findings file's cards; None if missing, unread or malformed.

    A file with no frontmatter, as a bad byte alone, is malformed: its cards are unread.
    Why: 0138-findings design D7 and D9.
    """
    text = _findings(runs, change, role)
    if (
        text is None
        or not mflib.findings.front(text)[0]
        or mflib.findings.malformed(text, role)
    ):
        return None
    return mflib.findings.cards(text, role)


def _after(text: str) -> list[str]:
    r"""Return the change ids a proposal's `after:` names.

    e.g. "---\nafter: [0047-x, 0048-y]\n---\n" → ["0047-x", "0048-y"]
    """
    found = re.search(r"^after:\s*\[(.*)\]", text.split("\n---", 1)[0], re.MULTILINE)
    return re.findall(r"[^,\s]+", found[1]) if found else []


def _agents_line(root: Path, key: str) -> str | None:
    """Return the text after `AGENTS.md`'s `**<key>:**`, or None."""
    path = root / "AGENTS.md"
    if not path.is_file():
        return None
    found = re.search(rf"\*\*{key}:\*\*(.*)", path.read_text())
    return found[1] if found else None


def _agents_values(root: Path, key: str) -> list[str] | None:
    """Return the backticked values of `AGENTS.md`'s `**<key>:**` line, or None.

    e.g. "- **Ship tools:** `npm`, `pnpm`", "Ship tools" → ["npm", "pnpm"]
    """
    line = _agents_line(root, key)
    return None if line is None else re.findall(r"`([^`]+)`", line)


@dataclass(frozen=True)
class Version:
    """A cut version: its change, which names its branch, and its worktree."""

    change: str
    tree: Path | None

    @property
    def number(self) -> int:
        """Return the change id's number."""
        return int(self.change.split("-")[0])


def _points_back(tree: Path, common: Path, branch: str) -> bool:
    """Return whether `tree`'s `.git` file names `common`'s entry holding `branch`.

    e.g. "gitdir: <common>/worktrees/0001-todo", its `HEAD` on 0001-todo → True
    """
    link = tree / ".git"
    text = link.read_text(errors="replace") if link.is_file() else ""
    found = re.fullmatch(r"gitdir: (.+)\n?", text)
    if found is None:
        return False
    entry = (tree / found[1]).resolve()
    head = entry / "HEAD"
    return (
        entry.parent == common / "worktrees"
        and head.is_file()
        and head.read_text(errors="replace").strip() == f"ref: refs/heads/{branch}"
    )


def _worktrees(primary: Path) -> dict[str, Path]:
    """Map each checked-out branch to its worktree."""
    found: dict[str, Path] = {}
    main = primary.resolve()
    path = None
    for line in _git(primary, "worktree", "list", "--porcelain").splitlines():
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree ")).resolve()
        elif line.startswith("branch refs/heads/") and path:
            branch = line.removeprefix("branch refs/heads/")
            # Why: 0050-codex-review design D5.
            if path == main or _points_back(path, main / ".git", branch):
                found[branch] = path
    return found


def _tag_of(primary: Path, change: str) -> str | None:
    """Return the tag the branch's tip names, or None before a release."""
    # why: a tag of the branch's name is no branch. 0103-fewer-rounds design D6.
    found = RELEASE_SUBJECT.fullmatch(_subject(primary, f"refs/heads/{change}"))
    return found[1] if found else None


def _holds(primary: Path, change: str) -> bool:
    """Return whether a branch holds its change, active or just released."""
    folder = f"openspec/changes/{change}"
    # why: a tag of the branch's name is no branch. 0103-fewer-rounds design D6.
    branch = f"refs/heads/{change}"
    active = _show(primary, branch, f"{folder}/proposal.md") is not None
    return active or _tag_of(primary, change) is not None


def _dependencies(primary: Path, change: str) -> list[str]:
    """Return the ids the `after:` on the change's branch names; released, none."""
    proposal = _show(primary, change, f"openspec/changes/{change}/proposal.md")
    return _after(proposal or "")


def open_versions(primary: Path) -> list[Version]:
    """Return the open versions in change-id order.

    Open is a branch named by a change id, the default branch lacks, in a linked
    worktree, holding its change.
    """
    default = default_branch(primary)
    listing = _git(
        primary,
        *("branch", "--no-merged", default, "--list", "[0-9]*"),
        "--format=%(refname:short)",
    )
    trees = _worktrees(primary)
    found = []
    for change in listing.split():
        tree = trees.get(change)
        if tree is None or tree == primary.resolve():
            continue
        if CHANGE_ID.fullmatch(change) and _holds(primary, change):
            found.append(Version(change, tree))
    return sorted(found, key=lambda version: version.number)


def find_version(primary: Path, change: str) -> Version | None:
    """Return the version of a change, open or merged, or None."""
    ref = f"refs/heads/{change}"
    if not CHANGE_ID.fullmatch(change) or not _maybe(
        primary, "rev-parse", "-q", "--verify", ref
    ):
        return None
    return Version(change, _worktrees(primary).get(change))


def _progress(tree: Path, change: str) -> list[tuple[str, str, str]]:
    """Return the `## Progress` lines as (mark, number, title); none stops with 1."""
    tasks = _show(tree, "HEAD", f"openspec/changes/{change}/tasks.md") or ""
    boxes = PROGRESS.findall(tasks)
    if not boxes:
        raise Stop(1, f"conduct: halt — {change}: tasks.md has no ## Progress list")
    return boxes


def _unticked(tree: Path, change: str) -> tuple[str, str] | None:
    """Return the first unticked phase's number and title, or None."""
    for mark, number, title in _progress(tree, change):
        if mark != "x":
            return number, title
    return None


def _rating(title: str) -> str:
    """Return a `## Progress` title's rating: `moderate`, else `hard`.

    e.g. "Two · moderate" → "moderate"; "Three" → "hard"
    Why: 0102-build-per-phase design D5.
    """
    hard, moderate = mflib.line.RATINGS
    return moderate if title.endswith(f" · {moderate}") else hard


def _folder_fd(root: Path, *parts: str) -> int:
    """Return a descriptor on `root`'s folder `parts`, each made, none read as a link.

    A link at any of `parts` raises `OSError`; `root` itself is followed.
    Why: 0071-ship-fixes design D8; 0080-minions-layout design D6.
    """
    return mflib.statefile.folder(root, *parts)


def _remove_in(root: Path, *parts: str, name: str) -> None:
    """Remove `root`'s file `parts`/`name` when it stands, through no link."""
    fd = _folder_fd(root, *parts)
    try:
        with contextlib.suppress(FileNotFoundError):
            os.unlink(name, dir_fd=fd)
    finally:
        os.close(fd)


def _cut_answer(change: str, brief: str) -> str:
    """Return the action a cut halt the plan answers needs.

    e.g. "0001-a", "/b.md" → "its brief answered (/mf-plan 0001-a depth=hard brief=/b.md
    from=/b.md), then conduct.py rejoin 0001-a". Why: 0091-cut-halts design D5.
    """
    return (
        f"its brief answered (/mf-plan {change} depth=hard brief={brief}"
        f" from={brief}), then conduct.py rejoin {change}"
    )


def _check_cut(primary: Path, change: str, tree: Path) -> str | None:
    """Return why a cut did not pass, the cutter's own halt line first; None on a pass.

    A broken models file fails, and a queued entry that holds `models` fails a file
    whose bytes differ from its text. Why: 0082 design D4; 0106 D7; 0142-models D7.
    """
    try:
        halt = mflib.marks.cutter_halt(primary, change)
    except mflib.marks.Broken as error:
        return f".minions/changes/{change}/{error}"
    if halt is not None:
        return halt
    # why: a tag of the branch's name is no branch. 0103-fewer-rounds design D6.
    tip = _subject(primary, f"refs/heads/{change}")
    if tip != mflib.commits.land(change):
        return f"{change}: no cut commit at the branch's tip"
    if not _holds(primary, change):
        return f"{change}: the branch holds no openspec/changes/{change}/"
    if _dirty(tree):
        return "the tree is not clean"
    try:
        held = mflib.modelsfile.digest(primary, change)
    except mflib.modelsfile.Broken as error:
        return f"changes/{change}/models.toml: {error}"
    if held is None:
        return f"no .minions/changes/{change}/models.toml"
    queued = _cuts(primary).get(change, {}).get("models")
    if queued is not None and held != hashlib.sha256(queued.encode()).hexdigest():
        return f"changes/{change}/models.toml changed since the cut was queued"
    return None


def _unapproved(primary: Path, change: str, approved: list[list[str]]) -> str | None:
    """Return why the cut's `design.md` lists a package `approved` does not hold.

    Why: 0091-cut-halts design D4.
    """
    # why: a tag of the branch's name is no branch. 0103-fewer-rounds design D6.
    branch = f"refs/heads/{change}"
    design = _show(primary, branch, f"openspec/changes/{change}/design.md") or ""
    rows = _rows(design, DEPENDENCIES)
    if (
        not _headed(design, DEPENDENCIES)
        or rows is None
        or (rows and rows[0][:2] != ["package", "constraint"])
    ):
        return (
            "design.md's ## Dependencies is neither None. nor a table of"
            " package · constraint · why"
        )
    added = [f"{row[0]} {row[1]}" for row in rows[1:] if row[:2] not in approved]
    return f"{UNAPPROVED}: {', '.join(added)}" if added else None


def _cut_checked(primary: Path, change: str, tree: Path, bump: str) -> str | None:
    """Return the output of the cut's checker that failed in `tree`; None on a pass.

    An exit above 1, an exit 1 with no `cut_check: halt — ` line or a run that cannot
    start stops as `the cut check cannot run`. Why: 0146-cut-catches design D1.
    """
    argv_ = [sys.executable, str(CUT_CHECK), change, "--bump", bump]
    try:
        code, output = _boxed(primary, tree, argv_, cut=True)
    except (OSError, Stop) as error:
        raise Stop(1, f"the cut check cannot run — {_first(str(error))}") from None
    if code == 0:
        return _declared_checks(primary, tree) or _left(tree)
    # A crash exits 1 as a failed plan does: only a halt line is a plan's.
    if code != 1 or not any(
        mflib.halts.leads(CUT_HALT, line) for line in output.splitlines()
    ):
        raise Stop(1, f"the cut check cannot run — {_last(output)}")
    return output


def _left(tree: Path) -> str | None:
    """Return the report of the files the cut's checks left in `tree`, or None.

    `_check_cut` found the tree clean, so a file now is a check's: the first build
    phase would halt on it. Why: 0146-cut-catches design D6.
    """
    _refuse_config_commands(tree)
    names = [line[3:] for line in _git(tree, "status", "--porcelain").splitlines()]
    if not names:
        return None
    return f"cut check: the checks left files in the tree — {', '.join(names[:5])}\n"


def _declared_checks(primary: Path, tree: Path) -> str | None:
    """Return the first failed `Cut checks` command's report, or None.

    A report holds the command, then its output's tail. Why: 0146-cut-catches design D6.
    """
    for command in _agents_values(primary, "Cut checks") or []:
        try:
            code, output = _boxed(primary, tree, shlex.split(command), cut=True)
        except (OSError, Stop, ValueError) as error:
            return f"cut check: {command} cannot start — {_first(str(error))}"
        if code != 0:
            tail = "\n".join(output.splitlines()[-CHECK_TAIL:])
            return f"cut check: {command} exited {code}\n{tail}\n"
    return None


def _direct(text: str | None) -> list[tuple[str, str]]:
    """Return the `(name, specifier)` pairs a manifest's direct sections hold.

    A missing, unreadable or odd-shaped manifest holds none.
    """
    try:
        manifest = json.loads(text or "")
    except ValueError:
        return []
    if not isinstance(manifest, dict):
        return []
    pairs: list[tuple[str, str]] = []
    for section in DIRECT:
        held = manifest.get(section)
        if isinstance(held, dict):
            pairs += [(n, s) for n, s in held.items() if isinstance(s, str)]
    return pairs


def _npm_unapproved(tree: Path, change: str, default: str) -> str | None:
    """Return the first direct npm package nothing approves, or None.

    A package passes on the default branch's manifest or a row of the cut's `design.md`.
    Why: 0121-ui-prepare design D5.
    """
    cut = _cut_commit(tree, change)
    design = _show(tree, cut, f"openspec/changes/{change}/design.md") if cut else None
    rows = _rows(design or "", DEPENDENCIES) or []
    approved = {
        (row[0].removeprefix(NPM_PREFIX), row[1])
        for row in rows[1:]
        if len(row) > 1 and row[0].startswith(NPM_PREFIX)
    }
    listed = _maybe(tree, "ls-tree", "-r", "-z", "HEAD") or ""
    entries = sorted(e.split("\t", 1) for e in listed.split("\0") if "\t" in e)
    manifests = [
        (info.split()[0], path)
        for info, path in entries
        if path.split("/")[-1] == MANIFEST and "node_modules" not in path.split("/")
    ]
    for mode, path in manifests:
        if mode == "120000":
            # Git holds a link's target name, which npm follows and this cannot read.
            return f"{UNAPPROVED_NPM}: {path} is a symlink"
        held = set(_direct(_show(tree, default, path)))
        for name, specifier in _direct(_show(tree, "HEAD", path)):
            if (name, specifier) not in held | approved:
                return f"{UNAPPROVED_NPM}: {path} {name} {specifier}"
    return None


def _run_end(runs: Path, change: str) -> str | None:
    """Return the newest converge run's top line, its heading with none, or None."""
    block = mflib.statuslog.newest(_log_text(runs, change))
    return None if block is None else next(iter(block.lines), block.heading).strip()


def _log_text(runs: Path, change: str) -> str:
    """Return the text of `change`'s status log, or "" with none; a link halts.

    A FIFO halts as a link does. Why: 0136-status-log design D5.
    """
    log = mflib.layout.status_log(mflib.layout.run_primary(runs), change)
    try:
        return mflib.statefile.read(log)
    except (FileNotFoundError, NotADirectoryError):
        return ""
    except OSError as error:
        if error.errno not in (errno.ELOOP, errno.EINVAL):
            raise
        name = log.relative_to(mflib.layout.run_primary(runs))
        raise Stop(1, f"conduct: halt — {name} is a link") from None


def _run_marked(runs: Path, change: str, mark: str) -> bool:
    """Return whether the newest converge run's heading is marked `mark`.

    e.g. "## Run 4 — 2026-11-05 10:04 · grant", "grant" → True
    """
    block = mflib.statuslog.newest(_log_text(runs, change))
    return mflib.statuslog.marked("" if block is None else block.heading, mark)


def _granted_run(runs: Path, change: str) -> bool:
    """Return whether the newest converge run is a granted round, marked `· grant`.

    Why: 0070-cap-policy design D2.
    """
    return _run_marked(runs, change, "grant")


def _closed(runs: Path, tree: Path, change: str) -> bool:
    """Return whether `.minions/changes/<change>/build.done` names the tree's `HEAD`."""
    if (done := mflib.marks.done_head(mflib.layout.run_primary(runs), change)) is None:
        return False
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"{done}^{{commit}}")
    return (named or "").strip() == _git(tree, "rev-parse", "HEAD").strip()


def _built_head(primary: Path, change: str) -> str | None:
    """Return the full sha `build.done` names while that build stands, else None.

    Why: 0099-stacked-builds design D1, D6.
    """
    done = mflib.marks.done_head(primary, change)
    named = done and _maybe(
        primary, "rev-parse", "-q", "--verify", f"{done}^{{commit}}"
    )
    if not named:
        return None
    head = named.strip()
    if not _ancestor(primary, head, f"refs/heads/{change}"):
        return None
    tasks = _show(primary, head, f"openspec/changes/{change}/tasks.md") or ""
    boxes = PROGRESS.findall(tasks)
    if not boxes or any(mark != "x" for mark, _, _ in boxes):
        return None
    return None if _replanned(primary, change, head) else head


def _replanned(primary: Path, change: str, since: str) -> bool:
    """Return whether an amend or a `Plan-text:` fix past `since` changes a decision.

    Why: 0099-stacked-builds design D6; 0147-amends-alone design D3.
    """
    folder = f"openspec/changes/{change}"
    subject = mflib.commits.amend(change)
    listed = ("diff-tree", "--root", "-r", "--no-commit-id", "--name-only")
    span = f"{since}..refs/heads/{change}"
    worded = mflib.commits.trailers(mflib.commits.PLAN_TEXT, valueonly=True)
    for sha in _git(primary, "rev-list", "--no-merges", span).split():
        if (
            _subject(primary, sha) != subject
            and not _git(primary, "log", "-1", worded, sha).strip()
        ):
            continue
        if f"{folder}/proposal.md" in _git(primary, *listed, sha).split():
            return True
        design = f"{folder}/design.md"
        was, now = (_decisions(_show(primary, rev, design)) for rev in (f"{sha}^", sha))
        if was != now:
            return True
    return False


def _stacked_on(
    primary: Path, change: str, tree: Path, unreleased: list[str]
) -> str | None:
    """Return the full sha `stacked-on` names while it stands, else None.

    Why: 0099-stacked-builds design D3.
    """
    if (head := mflib.marks.stacked_head(primary, change)) is None:
        return None
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"{head}^{{commit}}")
    if not named or not _ancestor(tree, named.strip(), "HEAD"):
        return None
    sha = named.strip()
    held = (f"{sha}:openspec/changes/{name}/tasks.md" for name in unreleased)
    if any(_maybe(tree, "cat-file", "-e", path) is None for path in held):
        return None
    return sha


def _merged_back(tree: Path, done: str, default: str) -> bool:
    """Return whether `HEAD` merges the default branch into the head `build.done` names.

    Such a merge has two parents, the first that head, the second on the default
    branch. Why: 0099-stacked-builds design D3.
    """
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"{done}^{{commit}}")
    parents = _git(tree, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:]
    return (
        named is not None
        and len(parents) == 2
        and parents[0] == named.strip()
        and _ancestor(tree, parents[1], default)
    )


def _cut_commit(tree: Path, change: str) -> str | None:
    """Return the newest first-parent commit that lands the change directory, or None.

    Why: 0099-stacked-builds design D6.
    """
    landed = mflib.commits.land(change)
    log = _git(tree, "log", "--first-parent", "--format=%H %s", "HEAD")
    for line in log.splitlines():
        sha, _, subject = line.partition(" ")
        if subject == landed:
            return sha
    return None


def _unstack(primary: Path, change: str) -> None:
    """Remove the change's `stacked-on` when one stands, through no link."""
    if mflib.marks.present(primary, change, mflib.marks.STACKED_ON):
        mflib.marks.remove(primary, change, mflib.marks.STACKED_ON)


def _build_halt(runs: Path, tree: Path, change: str) -> tuple[str, str] | None:
    r"""Return `build.halt`'s sub-task and stop when it names `HEAD`; None for none.

    One that cannot be read answers its name and why. Why: 0067 D1; 0154-marks D5.
    e.g. "sub-task: 1.2\nstop: 3\nhead: <HEAD>\n" → ("1.2", "3")
    """
    name = mflib.marks.BUILD_HALT
    try:
        found = mflib.marks.build_halt(mflib.layout.run_primary(runs), change)
    except mflib.marks.Broken as error:
        return name, str(error).removeprefix(f"{name} ")
    if found is None:
        return None
    sub_task, stop, head = found
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"{head}^{{commit}}")
    if (named or "").strip() != _git(tree, "rev-parse", "HEAD").strip():
        return None
    return sub_task, stop


def _is_event(line: str, event: str) -> bool:
    """Return whether a status-log line holds `event`, its detail aside.

    e.g. "10:00:00 · round 1 · done — ok", "done" → True
    """
    return mflib.statuslog.is_event(line, event)


def _fresh_tmp(primary: Path) -> str | None:
    """Leave `.minions/tmp/`, the Claude workers' `TMPDIR`, empty; return why to halt.

    Why: 0084-ship-fixes-2 design D6, its delta's *A worker makes a scratch file*.
    """
    if mflib.layout.run_dir(primary).is_symlink():
        return ".minions is a link: a person settles what it names"
    fd = _folder_fd(primary, *mflib.layout.run_parts(primary))
    try:
        try:
            mode = os.lstat("tmp", dir_fd=fd).st_mode
        except FileNotFoundError:
            mode = None
        if mode is not None and stat.S_ISDIR(mode):
            shutil.rmtree("tmp", dir_fd=fd)
        elif mode is not None:
            os.unlink("tmp", dir_fd=fd)
        os.mkdir("tmp", dir_fd=fd)
    finally:
        os.close(fd)
    return None


def _pinned_scripts(skills: Path) -> list[Path]:
    """Return the scripts under `skills` that open with a PEP 723 header, sorted.

    e.g. Path("skills") → [Path("skills/mf-build/scripts/metrics.py"), …]
    """
    found = []
    for script in sorted(skills.glob("*/scripts/*.py")):
        with script.open("rb") as file:
            if file.readline().rstrip() == b"# /// script":
                found.append(script)
    return found


def _operator_env() -> dict[str, str]:
    """Return the conductor's environment without its `UV_` and `PIP_` names.

    `VIRTUAL_ENV` goes too. Why: 0150-debt-paydown-5 design D13.
    """
    return {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(("UV_", "PIP_")) and name != "VIRTUAL_ENV"
    }


def _sync_scripts(primary: Path, roots: Iterable[Path]) -> str | None:
    """Build each pinned script's environment, one at a time; return why one failed.

    Why: 0112-uv-race design D2. e.g. [Path("skills")] → None
    """
    env = _operator_env()
    env["UV_CACHE_DIR"] = str(mflib.layout.run_dir(primary) / "uv-cache")
    for script in (s for root in dict.fromkeys(roots) for s in _pinned_scripts(root)):
        failed = f"uv sync --script {script.name} failed: "
        try:
            done = subprocess.run(
                ["uv", "sync", "--script", str(script)],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                timeout=SYNC_SECONDS,
            )
        except subprocess.TimeoutExpired:
            return failed + "timed out"
        except OSError as error:
            return failed + (error.strerror or str(error))
        if done.returncode != 0:
            lines = (line.strip() for line in done.stderr.splitlines())
            return failed + next(
                (line for line in lines if line), f"exit {done.returncode}"
            )
    return None


def _fetch_locks(primary: Path) -> str | None:
    """Fetch each tracked lock's tree into the npm cache; return why one failed.

    Why: 0121-ui-prepare design D2. e.g. no lock tracked → None
    """
    try:
        _fetch_npm(primary, [], "run")
    except Stop as stop:
        return str(stop)
    return None


def _converge_halt(runs: Path, change: str) -> str | None:
    """Return the newest converge run's top event when it is a halt, else None."""
    end = _run_end(runs, change)
    return end if end and _is_event(end, "halt") else None


def _pool_reads(primary: Path, tree: Path) -> bool:
    """Return whether the worktree's folder and the old file read as a writer does.

    A bad entry, or a card file `HEAD` does not hold, is not clean.
    """
    try:
        found = mflib.debtfile.folder_cards(tree)
        mflib.debtfile.old_cards(primary)
    except mflib.debtfile.Unreadable:
        return False
    rel = mflib.layout.debt_rel()
    listed = _git(tree, "ls-tree", "-r", "-z", "--name-only", "HEAD", rel)
    held = mflib.debtfile.named(listed)
    return not found.bad and not mflib.debtfile.untracked(found.cards, held)


def _debt_resumes(primary: Path, tree: Path, halt: str) -> str | None:
    """Return why converge resumes at Step 9 on a debt halt, else None.

    An old lock halt resumes, a resumable one once the pool reads clean; another waits.
    Why: 0167-factory-folder design D15.
    """
    if not mflib.statuslog.names_debt(halt):
        return None
    event = mflib.statuslog.parse_event(halt)
    detail = event.detail if event else halt
    plain, unreadable = mflib.halts.DEBT_STEP
    if detail.startswith(plain):
        return None
    if not detail.startswith(unreadable):
        return "halted on the debt lock: resumes at Step 9"
    if _pool_reads(primary, tree):
        return "halted on a debt entry that is gone: resumes at Step 9"
    return None


def _run_started(runs: Path, change: str) -> bool:
    """Return whether the newest converge run, to the next heading, holds a `start`.

    e.g. "## Run 2 — d", "… · halt — red", "… · start — base a" → True
    """
    block = mflib.statuslog.newest(_log_text(runs, change))
    run = [] if block is None else block.lines
    return any(_is_event(line, "start") for line in run)


def _has_verdicts(runs: Path, change: str) -> bool:
    """Return whether the newest converge run, to the next heading, holds a `verdicts`.

    e.g. "## Run 2 — d", "… · halt — red", "… · verdicts — conformance clean" → True
    """
    block = mflib.statuslog.newest(_log_text(runs, change))
    run = [] if block is None else block.lines
    return any(_is_event(line, "verdicts") for line in run)


def _before_round(runs: Path, change: str, halt: str) -> bool:
    """Return whether `halt` is a halt before round 1, or a worker's with no verdict.

    No `verify: halt` and no grant: a granted round writes no `start`, and its cap
    re-plans. A usage limit stands. Why: 0084-ship-fixes-2 D1, D2; D56; 0145 D6.
    """
    unjudged = (
        mflib.statuslog.names_worker(halt)
        and not mflib.halts.holds(mflib.halts.LIMIT, halt)
        and not _has_verdicts(runs, change)
    )
    return (
        not mflib.halts.holds(mflib.halts.VERIFY, halt)
        and not _granted_run(runs, change)
        and (not _run_started(runs, change) or unjudged)
    )


def _rerun(runs: Path, tree: Path, change: str, halt: str) -> bool:
    """Return whether `halt` is a halt before round 1 whose head is `HEAD`.

    Why: 0084-ship-fixes-2 design D1.
    """
    found = HALT_HEAD.search(halt)
    halted = found and _maybe(
        tree, "rev-parse", "-q", "--verify", f"{found[1]}^{{commit}}"
    )
    head = _git(tree, "rev-parse", "HEAD").strip()
    return bool(halted) and halted.strip() == head and _before_round(runs, change, halt)


def _amendable(runs: Path, change: str, halt: str) -> bool:
    """Return whether the person's amend during a rescue answers a halt of this kind.

    Why: 0071-ship-fixes design D5;
    0092-amend-round design D7.
    """
    if mflib.halts.holds(mflib.halts.VERIFY, halt) or mflib.halts.holds(
        mflib.halts.AMEND, halt
    ):
        return True
    if not (
        _run_marked(runs, change, "catch-up") or _run_marked(runs, change, "amend")
    ):
        return False
    texts = (_findings(runs, change, role) for role in ROLES)
    return all(
        text is not None and mflib.findings.frontmatter(text, "verdict") == "clean"
        for text in texts
    )


def _amends(tree: Path, change: str, halted: str) -> list[bool]:
    """Return, per commit past `halted`, whether it is an amend of the change directory.

    Why: 0071-ship-fixes design D5; 0092-amend-round design D2.
    """
    head = _git(tree, "rev-parse", "HEAD").strip()
    if halted == head or not _ancestor(tree, halted, "HEAD"):
        return []
    folder = f"openspec/changes/{change}/"
    subject = mflib.commits.amend(change)
    listed = ("diff-tree", "--root", "-m", "-r", "--no-commit-id", "--name-only")
    amends = []
    for line in _git(tree, "rev-list", "--parents", f"{halted}..HEAD").splitlines():
        sha, *parents = line.split()
        paths = _git(tree, *listed, sha).split()
        amends.append(
            len(parents) == 1
            and _subject(tree, sha) == subject
            and all(path.startswith(folder) for path in paths)
        )
    return amends


def _amended_only(tree: Path, change: str, halted: str) -> bool:
    """Return whether only amends of the change directory follow `halted`.

    Why: 0071-ship-fixes design D5.
    """
    amends = _amends(tree, change, halted)
    return bool(amends) and all(amends)


def _answered(runs: Path, tree: Path, change: str, halt: str) -> bool:
    """Return whether a commit answered a converge halt.

    Why: 0071-ship-fixes design D5; 0084-ship-fixes-2 design D1;
    0092-amend-round design D2; 0167-factory-folder design D15.
    """
    found = HALT_HEAD.search(halt)
    halted = found and _maybe(
        tree, "rev-parse", "-q", "--verify", f"{found[1]}^{{commit}}"
    )
    if not halted or mflib.statuslog.names_debt(halt):
        return False
    halted = halted.strip()
    if _judges(runs, tree, [halted], _git(tree, "rev-parse", "HEAD").strip()):
        return False
    if _before_round(runs, change, halt):
        return _ancestor(tree, halted, "HEAD")
    if any(_amends(tree, change, halted)):
        return True
    heads: list[str] = []
    for role in ROLES:
        text = _findings(runs, change, role)
        judged = mflib.findings.frontmatter(text, "head") if text is not None else None
        heads.append(judged or "")
        if not judged or not _judges(runs, tree, heads, halted):
            return False
    return _ancestor(tree, halted, "HEAD")


def _converge_done(runs: Path, change: str) -> bool:
    """Return whether the newest converge run ends on `done`."""
    return _is_event(_run_end(runs, change) or "", "done")


def _buried_done(runs: Path, change: str) -> str | None:
    """Return the newest run's `done` line under a top line that ends no run, else None.

    e.g. "… · debt — d" over "… · round 2 · done — ok" → the `done` line
    """
    block = mflib.statuslog.newest(_log_text(runs, change))
    run = [] if block is None else block.lines
    if not run or mflib.statuslog.ends(run[0]):
        return None
    return next((line for line in run if _is_event(line, "done")), None)


def _restamp(runs: Path, change: str, buried: str) -> int:
    """Stamp `done` on top of the status log, as the run's own; return the exit code.

    e.g. "10:00:00 · round 2 · done — ok" → "round 2 · done — re-stamped by the run"
    Why: card 0109·S1; 0136-status-log design D7.
    """
    primary = mflib.layout.run_primary(runs)
    log = mflib.layout.status_log(primary, change)
    found = re.search(r"· (round \d+) · done\b", buried)
    event = f"{found[1] if found else 'round 1'} · done — re-stamped by the run"
    try:
        parts = (*mflib.layout.run_parts(primary), mflib.layout.CHANGES, change)
        fd = mflib.statefile.folder(primary, *parts)
    except OSError as error:
        print(f"stamp: cannot stamp — {log}: {error.strerror}")
        return 2
    try:
        return mflib.statuslog.command(log, [event], None, None, fd)
    finally:
        os.close(fd)


def _judges(runs: Path, tree: Path, heads: list[str], tip: str) -> bool:
    """Return whether findings at `heads` judge `tip`, each head resolved in full first.

    A head that names no commit judges nothing. Why: 0167-factory-folder design D8.
    """

    def run(args: list[str]) -> tuple[int, str]:
        done = _run(tree, *args)
        return done.returncode, done.stdout

    full = set()
    for each in heads:
        resolved = _maybe(tree, "rev-parse", "-q", "--verify", f"{each}^{{commit}}")
        if resolved is None:
            return False
        full.add(resolved.strip())
    return mflib.judged.judged(
        run, full, tip, mflib.marks.record(mflib.layout.run_primary(runs))
    )


def _unjudged(
    runs: Path,
    tree: Path,
    change: str,
    rev: str = "HEAD",
    skips: frozenset[str] | None = None,
) -> str | None:
    """Return why converge is not clean at `rev`, or None when it is.

    A converge the plan skips is None: the run's `skips`, read once, else the file's.
    Why: 0105-converge-switches design D2; 0108-converge-script design D8.
    """
    if "converge" in _read_skips(runs, change, skips):
        return None
    head = _git(tree, "rev-parse", rev).strip()
    front = mflib.findings.frontmatter
    heads: list[str] = []
    for role in ROLES:
        file = mflib.layout.findings_file(mflib.layout.run_primary(runs), change, role)
        try:
            text = mflib.findings.read(file)
        except OSError as error:
            return f"{file.name} cannot be read: {error.strerror}"
        if text is None:
            return f"no {role} findings file"
        if (verdict := front(text, "verdict")) != "clean":
            return f"{role}: verdict {verdict}"
        judged = front(text, "head") or ""
        heads.append(judged)
        if not judged or not _judges(runs, tree, heads, head):
            return f"{role}: judged {judged or 'no head'}, not {rev}"
    return None


def _red(primary: Path, tree: Path, change: str) -> str | None:
    r"""Return the full sha a `.red` file's head names, else its raw text.

    None for no file or no head; a broken one halts. Why: 0071 D2; 0154-marks D4, D5.
    e.g. "gate red\n2026-11-05\nhead: 7ee2179\n" → "7ee2179…" in full
    """
    try:
        head = mflib.marks.red_head(primary, change)
    except mflib.marks.Broken as error:
        raise _marked(change, error) from None
    if head is None:
        return None
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"{head}^{{commit}}")
    return named.strip() if named else head


def _merge_open(tree: Path) -> bool:
    """Return whether a merge is open in `tree`."""
    return _maybe(tree, "rev-parse", "-q", "--verify", "MERGE_HEAD") is not None


def _conflicts(tree: Path) -> list[str]:
    """Return the paths an open merge leaves unmerged in `tree`.

    Past the refusal: a stat-dirty file makes `git diff` run a clean filter.
    """
    _refuse_config_commands(tree)
    return _git(tree, "diff", "--name-only", "--diff-filter=U").split()


def _dirty(tree: Path) -> bool:
    """Return whether `git status --porcelain` prints anything.

    Past the refusal: a stat-dirty file makes `git status` run a clean filter.
    """
    _refuse_config_commands(tree)
    return bool(_git(tree, "status", "--porcelain").strip())


def _delta(delta: Callable[[Path], str], tree: Path) -> list[str]:
    """Return the lines `integrate.py`'s `delta` names; a crash stops with exit 2."""
    try:
        delta(tree)
    # why: `delta` may fail any way; a crash stops with exit 2, naming it.
    except Exception as error:  # noqa: BLE001
        code = getattr(error, "code", None)
        said = str(error).splitlines() if code else [f"{type(error).__name__}: {error}"]
        moved = [line for line in said if line.startswith(MOVED)]
        if code == 1 and moved:
            return moved
        raise Stop(2, f"conduct: cannot run — integrate.py delta: {said[-1]}") from None
    return []


def _git_state(primary: Path) -> list[str]:
    """Return each of `GIT_FILES` under `primary`, or "" if none."""
    files = (primary / name for name in GIT_FILES)
    return [
        file.read_text(errors="replace") if file.is_file() else "" for file in files
    ]


def _config_changed(primary: Path, state: list[str]) -> Stop | None:
    """Return the halt naming the first of `GIT_FILES` that differs from `state`.

    It names no URL: one can hold a key. Why: 0053-sandbox-patch design D4.
    """
    for name, held, now in zip(GIT_FILES, state, _git_state(primary), strict=True):
        if held != now:
            return Stop(1, CONFIG_CHANGED.format(file=name))
    return None


def _note(tree: Path, change: str, moved: list[str], bound: int = NOTE_BOUND) -> str:
    """Return the integrate note for the requirements the default branch changed.

    e.g. "delta: changed on the default branch: sdd: First" → a `## sdd: First` section
    """
    base = _git(tree, "merge-base", "HEAD", "MERGE_HEAD").strip()
    sections = []
    for line in moved:
        heading = line.removeprefix(MOVED)
        trailers = _git(
            tree,
            "log",
            mflib.commits.trailers(mflib.commits.CHANGE, valueonly=True),
            *(f"{base}..MERGE_HEAD", "--"),
            f"openspec/specs/{heading.split(': ')[0]}/spec.md",
        )
        designs = list(dict.fromkeys(trailers.split()))
        section = mflib.marks.note_text(change, heading, designs)
        if len("\n".join([*sections, section]).encode()) > bound:
            left = len(moved) - len(sections)
            sections.append(f"{left} more requirements moved: read the merge's diff.\n")
            break
        sections.append(section)
    return "\n".join(sections)


def _undroppable(primary: Path, tree: Path, change: str, default: str) -> str | None:
    """Return why `release.py pre` may not drop a stranded tip, or None when it may.

    Why: 0152-release-script design D10; 0154-marks design D5.
    """
    try:
        whole = mflib.marks.release_pre(primary, change) is not None
    except mflib.marks.Broken as error:
        return f".minions/changes/{change}/{error}"
    if not whole:
        return f".minions/changes/{change}/release.pre is missing"
    if _ancestor(tree, "HEAD", default):
        return f"HEAD is on {default}"
    held = _origin_holds(primary, tree, change)
    if held is None:
        return "origin cannot be read"
    return "origin holds it" if held else None


def _release_tip(
    primary: Path,
    tree: Path,
    change: str,
    tag: str,
    skips: frozenset[str] | None = None,
) -> tuple[str, str]:
    """Return the stage of a tip that says it is released; a death or a drop re-enters.

    Why: 0152-release-script design D10.
    """
    runs = mflib.layout.run_dir(primary)
    if _standing(primary, change, mflib.marks.RELEASE_HELD):
        return "released", (
            f"{tag}: .minions/changes/{change}/release.held holds a person's no:"
            f" /mf-release {change} merges it on their yes"
        )
    own = _maybe(tree, "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    default = default_branch(primary)
    moved = not _ancestor(tree, default, "HEAD")
    elsewhere = own is not None and own != _git(tree, "rev-parse", "HEAD")
    if elsewhere and not (moved and _ancestor(tree, str(own).strip(), default)):
        return "released", f"{tag} is tagged on another commit: a person reads this tip"
    stated = "is not tagged" if own is None else "is tagged"
    if moved:
        if why := _undroppable(primary, tree, change, default):
            # A tag main holds is another line's release: it stays.
            theirs = elsewhere and _ancestor(tree, str(own).strip(), default)
            undo = "" if own is None or theirs else f"git tag -d {tag}, "
            return "released", (
                f"{tag} {stated}; {default} moved and {why}, so recover by hand:"
                f" {undo}git reset --hard HEAD~1, then /mf-integrate {change},"
                " /mf-converge, /mf-release"
            )
        return "release", f"{tag} {stated}; {default} moved: release.py pre drops it"
    if mflib.marks.present(primary, change, mflib.marks.RELEASE_FLAG):
        return "released", (
            f"{tag} {stated}; .minions/changes/{change}/release.flag stands:"
            f" a person reads the prose it names, then /mf-release {change} merges it"
        )
    if why := _unjudged(runs, tree, change, "HEAD~1", skips):
        return "released", f"{tag} {stated}; {why}: a person reads this tip"
    if mflib.runlog.release_died(mflib.layout.runs_dir(primary), change):
        return "release", f"{tag} {stated}; the merge is left"
    return "released", (
        f"{tag} {stated}; the release stopped before its merge:"
        f" /mf-release {change} merges it on a person's yes"
    )


def stage_of(
    primary: Path, version: Version, skips: frozenset[str] | None = None
) -> tuple[str, str]:
    """Return a version's stage, read in its worktree, and why; the first match wins.

    A run passes `skips`, its plan's converge skips read once; with none, the models
    file is read. Why: 0108-converge-script design D8.
    """
    tree = version.tree
    change = version.change
    if tree is None:
        raise Stop(2, f"conduct: cannot run — {change} has no worktree")
    runs = mflib.layout.run_dir(primary)
    red, merging = _red(primary, tree, change), _merge_open(tree)
    headless = red is None and _standing(primary, change, mflib.marks.INTEGRATE_RED)
    note = f".minions/changes/{change}/integrate"
    if (red is not None or headless) and not merging:
        if red == _git(tree, "rev-parse", "HEAD").strip():
            return "integrating", f"red gate: {note}.red"
        return "integrate", "red gate on another head: integrate gates again"
    if merging:
        # A `.red` with a head names a committed merge: an open one's is stale.
        if headless:
            return "integrating", f"red gate: {note}.red"
        if _standing(primary, change, mflib.marks.INTEGRATE_MD):
            return "integrating", mflib.halts.conflict(note)
        if _conflicts(tree):
            return "integrate", "interrupted: a merge is open with no note"
        return (
            "integrate",
            "a merge is open and staged, with no note: integrate resumes",
        )
    tag = _tag_of(primary, change)
    default = default_branch(primary)
    if tag is not None:
        return _release_tip(primary, tree, version.change, tag, skips)
    after = _dependencies(primary, change)
    missing = [name for name in after if not _shipped(primary, default, name)]
    stacked = _stacked_on(primary, change, tree, missing)
    if missing and stacked is None:
        return "waiting", f"after {' '.join(missing)}"
    if unticked := _unticked(tree, change):
        number, title = unticked
        if "**HUMAN" in title:
            return "human", f"phase {number} — {title}"
        return "build", f"phase {number} unticked"
    end = _run_end(runs, change)
    done = mflib.marks.done_head(primary, change)
    if (
        end is None
        and not _closed(runs, tree, change)
        and not (done and _merged_back(tree, done, default))
    ):
        return "build", "closing steps left"
    lacking = [name for name in after if not _shipped(tree, "HEAD", name)]
    if stacked is not None and (lacking or missing):
        return (
            "stacked",
            f"built on {' '.join(lacking or missing)} at {stacked[:7]}:"
            " waits for its release",
        )
    # why: a skipped converge has no halt or run to read; 0105-converge-switches D2
    skipped = "converge" in _read_skips(runs, change, skips)
    if halt := None if skipped else _converge_halt(runs, change):
        if why := _debt_resumes(primary, tree, halt):
            return "converge", why
        if _rerun(runs, tree, change, halt):
            return "converge", RERUN
        if _answered(runs, tree, change, halt):
            return "converge", AMENDED
        if mflib.halts.holds(mflib.halts.CAP, halt) and _granted(
            runs, change, take=False
        ):
            return "converge", "granted"
        return "converge-halted", halt
    if end is not None and not skipped and not _converge_done(runs, change):
        return "converge", f"unfinished run: {end}"
    if why := _unjudged(runs, tree, change, skips=skips):
        return "converge", why
    if not _ancestor(tree, default, "HEAD"):
        return "integrate", f"{default} is not an ancestor of HEAD"
    verdict = "converge skipped by plan" if skipped else "converge clean at HEAD"
    return "release", f"{verdict}; {default} is an ancestor"


def _check_simplified(primary: Path, version: Version, tree: Path) -> str | None:
    """Return why the simplify worker's check fails, or None: all ticked, tree clean.

    Why: 0144-gate-outside design D5.
    """
    change = version.change
    if unticked := _unticked(tree, change):
        held = _build_halt(mflib.layout.run_dir(primary), tree, change)
        named = f" · {held[0]}: {held[1]}" if held else ""
        return f"phase {unticked[0]} unticked{named}"
    return "the tree is not clean" if _dirty(tree) else None


def _check_build(primary: Path, version: Version, tree: Path) -> str | None:
    """Return why the build check fails, or None."""
    change = version.change
    if why := _check_simplified(primary, version, tree):
        return why
    if not _closed(mflib.layout.run_dir(primary), tree, change):
        return f"no .minions/changes/{change}/build.done names HEAD"
    return _npm_unapproved(tree, change, default_branch(primary))


def _check_phase(primary: Path, version: Version, tree: Path, phase: str) -> str | None:
    """Return why a phase spawn's check fails, or None: phase ticked, tree clean.

    The phase's line must stand, and it and every line before it must be ticked.
    Why: 0102-build-per-phase design D2.
    """
    change = version.change
    boxes = _progress(tree, change)
    if all(number != phase for _, number, _ in boxes):
        return f"phase {phase} gone from ## Progress"
    for mark, number, _ in boxes:
        if mark != "x":
            held = _build_halt(mflib.layout.run_dir(primary), tree, change)
            named = f" · {held[0]}: {held[1]}" if held else ""
            return f"phase {number} unticked{named}"
        if number == phase:
            break
    return "the tree is not clean" if _dirty(tree) else None


def _check_converge(
    primary: Path, version: Version, tree: Path, *, notes: list[str] | None = None
) -> str | None:
    """Return why the converge check fails, or None.

    A buried `done` is stamped on top again, `notes` gets `re-stamped done`. Why:
    0109-converge-done-order design D2, D3.
    """
    runs = mflib.layout.run_dir(primary)
    halt = _converge_halt(runs, version.change)
    if halt and not _answered(runs, tree, version.change, halt):
        return f"the status log halts: {halt}"
    done = _converge_done(runs, version.change)
    buried = None if done else _buried_done(runs, version.change)
    if not done and buried is None:
        return "the status log has no done"
    if why := _unjudged(runs, tree, version.change):
        return why
    if _dirty(tree):
        return "the tree is not clean"
    if buried is not None:
        if _restamp(runs, version.change, buried) != 0:
            return "the status log has no done"
        if notes is not None:
            notes.append("re-stamped done")
    return None


def _check_integrate(primary: Path, version: Version, tree: Path) -> str | None:
    """Return why the integrate check fails, or None; an open merge names its note.

    Why: 0071-ship-fixes design D2.
    """
    note = f".minions/changes/{version.change}/integrate"
    change = version.change
    red = _red(primary, tree, change)
    headless = red is None and _standing(primary, change, mflib.marks.INTEGRATE_RED)
    if _merge_open(tree):
        if headless:
            return f"integrate halted — red gate, see {note}.red"
        if _standing(primary, change, mflib.marks.INTEGRATE_MD):
            return mflib.halts.conflict_held(note)
        return "a merge is still open"
    if red is not None or headless:
        return f"integrate halted — red gate, see {note}.red"
    default = default_branch(primary)
    merge = _git(tree, "rev-list", "--first-parent", "--merges", "-1", "HEAD").strip()
    subject = _subject(tree, merge) if merge else _subject(tree)
    if subject != mflib.commits.integrate(default, version.change):
        return f"HEAD is not the integrate commit: {subject}"
    if not _ancestor(tree, default, "HEAD"):
        return f"{default} is not an ancestor of HEAD"
    return None


def _check_release(
    primary: Path, version: Version, first_read: bool, offline: bool = False
) -> str | None:
    """Return why the release check fails, or None.

    Why: 0062-offline-origin design D2, D4.
    """
    default = default_branch(primary)
    if not _ancestor(primary, version.change, default):
        return f"{default} does not contain {version.change}"
    tag = _tag_of(primary, version.change)
    if tag is None:
        return f"{version.change} has no release commit"
    if not _tagged(primary, tag):
        return f"{tag} does not exist"
    tip = _git(primary, "rev-parse", f"refs/heads/{version.change}")
    own = _maybe(primary, "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    if own != tip:
        return f"{tag} is not the tip of {version.change}"
    if not offline and _pushed(primary, version.change, tag, first_read) is False:
        return f"{tag} is not on origin"
    return None


def _config_held(cwd: Path) -> list[str]:
    """Return the keys in the repo's own git config that `CONFIG_PLAIN` lacks.

    Each linked worktree's `config.worktree` is read as a file, which git itself reads
    only under `extensions.worktreeConfig`. Why: 0104-codex-limits design D6.
    """
    listed = _git(cwd, "config", "--list", "--show-scope", "--name-only")
    held = [
        name
        for scope, _, name in (line.partition("\t") for line in listed.splitlines())
        if scope in ("local", "worktree") and not CONFIG_PLAIN.fullmatch(name)
    ]
    common = _common_dir(cwd)
    for folder in _gitdirs(common) if common else []:
        file = folder / "config.worktree"
        with contextlib.suppress(OSError):
            if stat.S_ISREG(os.lstat(file).st_mode):
                names = _git(
                    cwd, "config", "--file", str(file), "--list", "--name-only"
                )
                held += [n for n in names.splitlines() if not CONFIG_PLAIN.fullmatch(n)]
    return held


def _lfs_wrote(cwd: Path, name: str) -> bool:
    """Return whether `name` holds the value LFS writes for it, and no other."""
    return name in LFS_CONFIG and set(
        _git(cwd, "config", "--get-all", name).splitlines()
    ) == {LFS_CONFIG[name]}


def _refuse_config_commands(cwd: Path) -> None:
    """Stop with 1 when the repo's own git config holds a key `CONFIG_PLAIN` lacks.

    A worker can write that file, and the conductor runs outside its sandbox. An LFS
    key stays where it is: with it gone, a run's push would send pointers alone.
    """
    if held := _config_held(cwd):
        remedy = "move it to the global config or remove it"
        if all(_lfs_wrote(cwd, name) for name in held):
            remedy = (
                "a run cannot upload LFS objects: keep the key, and release this repo"
                " by hand"
            )
        raise Stop(
            1,
            "conduct: halt — the repo's git config holds a key that could name a"
            f" program: {' '.join(dict.fromkeys(held))}; {remedy}",
        )


def _urls(primary: Path) -> Urls:
    """Return the URLs git would fetch and push `origin` with; no `origin`, none."""
    if "origin" not in _git(primary, "remote").split():
        return [], []
    fetch = _git(primary, "remote", "get-url", "--all", "origin")
    push = _git(primary, "remote", "get-url", "--all", "--push", "origin")
    return fetch.splitlines(), push.splitlines()


def _record_release(primary: Path, change: str, head: str) -> None:
    """Record `head` as the change's in the release ledger, over an older entry."""
    mflib.kept.record_release(primary, change, head)


def _skipped(name: str) -> None:
    """Say on stderr that the ledger entry `name` is no commit id."""
    print(f"conduct: ledger — {name} is no commit id: skipped", file=sys.stderr)


def _ledger_heads(
    primary: Path, *, on_bad: Callable[[str], None] = _skipped
) -> set[str]:
    """Return the heads the release ledger holds; `on_bad` takes each entry with none.

    Why: 0159-kept design D10.
    """
    heads = mflib.kept.release_heads(primary)
    for name in heads.bad:
        on_bad(name)
    return heads.heads


def _close_releases(primary: Path, base: str) -> None:
    """Remove ledger entries whose heads have landed on `base`, origin's default.

    This is cleanup alone: the push check independently excludes landed heads.
    Read ancestry in the clean scratch repo. Why: 0053-sandbox-patch design D2.
    """
    mflib.kept.close_releases(
        primary, lambda head: _history_ancestor(primary, head, base)
    )


def _unkept(error: OSError) -> str:
    """Return why a kept file was not written: its `strerror`, else the cause's type.

    e.g. `Unwritten` of a bare `OSError()` → "OSError"
    """
    return error.strerror or type(getattr(error, "cause", error)).__name__


def _kept_origin(primary: Path) -> Urls | None:
    """Return the URLs a run kept for `primary`, or None before its first."""
    return mflib.kept.origin(primary)


def _keep_origin(primary: Path) -> str | None:
    """Keep `origin`'s URLs before a repo's first worker; return why it could not.

    Why: 0053-sandbox-patch design D2.
    """
    urls = _urls(primary)
    try:
        mflib.kept.keep_origin(primary, urls)
    except OSError as error:
        return _unkept(error)
    fetch = (_kept_origin(primary) or ([], []))[0]
    try:
        unnamed = bool(fetch) and not mflib.kept.default_stands(primary)
        name = _origin_head(primary, fetch[0]) if unnamed else None
        if name is not None:
            mflib.kept.keep_default(primary, name)
    except Stop:
        pass
    except OSError as error:
        return _unkept(error)
    return None


def _kept_default(primary: Path) -> str:
    """Return the default branch's name a run kept, else the one git names."""
    kept = mflib.kept.default(primary)
    return default_branch(primary) if kept is None else kept


def _keep_base(primary: Path, sha: str) -> str | None:
    """Keep `sha` as the offline base, over an older one; return why it could not.

    Where the home folder refuses it, this process is itself in a sandbox, and
    nothing is kept.
    """
    try:
        mflib.kept.keep_base(primary, sha)
    except OSError as error:
        return _unkept(error)
    return None


def _offline_base(primary: Path) -> str | None:
    """Return the offline base's sha, or None when none stands."""
    return mflib.kept.base(primary)


def _origin_head(primary: Path, url: str) -> str | None:
    """Return the branch `url`'s own HEAD names, or None when it names none.

    A read that fails is `Unreachable`.
    """
    done = _remote(primary, "ls-remote", "--symref", "--", url, "HEAD")
    if done.returncode != 0:
        raise Unreachable(1, _why(done))
    for line in done.stdout.splitlines():
        ref, _, name = line.partition("\t")
        if name == "HEAD" and ref.startswith("ref: refs/heads/"):
            return ref.removeprefix("ref: refs/heads/")
    return None


def _push_default(primary: Path, url: str) -> str:
    """Return the default branch a push judges and pushes: the one origin's HEAD names.

    Why: 0053-sandbox-patch design D2.
    """
    name = _origin_head(primary, url)
    file = mflib.layout.default_file(primary)
    kept = mflib.kept.default(primary)
    if kept is not None and name != kept:
        remedy = (
            f"a person decides, then removes ~/{mflib.layout.KEPT_ORIGINS}/{file.name}"
        )
        raise Stop(
            1,
            f"conduct: halt — origin's HEAD names {name or 'no branch'}, and the run"
            f" kept {kept}: {remedy}",
        )
    if name is None:
        raise Stop(
            1,
            "conduct: halt — origin's HEAD names no branch: a person pushes the default"
            " branch, or points origin's HEAD at it",
        )
    return name


def _refuse_origin(primary: Path) -> Urls:
    """Return `_urls`; stop with 1 unless a remote call can run only its own git."""
    _refuse_config_commands(primary)
    fetch, push = _urls(primary)
    if mflib.kept.origin(primary) not in (None, (fetch, push)):
        raise Stop(
            1,
            "conduct: halt — the repo's git config points origin away from the URLs a"
            " run kept: read `git remote -v`, then repoint it, or remove"
            f" ~/{mflib.layout.KEPT_ORIGINS}/{mflib.layout.kept_file(primary).name}"
            " to keep what it reads now",
        )
    if os.environ.get("MF_SHIP_AGENT"):
        return fetch, push
    for url in (*fetch, *push):
        if not NETWORK_URL.fullmatch(url):
            raise Stop(
                1,
                "conduct: halt — the repo's git config points origin at a local"
                " repo, whose hooks would run on a push; repoint it",
            )
    return fetch, push


def _read_url(primary: Path, first_read: bool) -> str | None:
    """Return the URL a remote read goes to; None with no `origin`, or none it may read.

    Why: 0052-security-hardening design D9.
    """
    fetch, _ = _refuse_origin(primary)
    readable = first_read or mflib.kept.origin_stands(primary)
    return fetch[0] if fetch and readable else None


def _outside(
    primary: Path, *args: str, timeout: int = GIT_TIMEOUT, keep: bool = False
) -> subprocess.CompletedProcess[str]:
    """Return a remote git call finished from a scratch repo with `primary`'s objects.

    `keep` stores what it downloads there. Why: 0052-security-hardening design D9;
    0062-offline-origin design D3; 0132-cloud-run design D3.
    """
    with mflib.layout.scratch() as scratch:
        root = Path(scratch)
        _git(root, "init", "-q", "--bare", "--template=")
        objects = _git(
            primary, "rev-parse", "--path-format=absolute", "--git-path", "objects"
        )
        env = {**os.environ, "GIT_DIR": scratch, "GIT_NO_REPLACE_OBJECTS": "1"}
        if keep:
            env["GIT_OBJECT_DIRECTORY"] = objects.strip()
        else:
            (root / "objects" / "info" / "alternates").write_text(objects)
        operator = ("GIT_SSH_COMMAND", "GIT_SSH")
        named = _maybe(root, "config", "--get", "core.sshCommand")
        if not any(env.get(name) for name in operator) and not (named or "").strip():
            env["GIT_SSH_COMMAND"] = SSH_COMMAND
        return _run(root, *args, env=env, timeout=timeout)


def _scan(primary: Path, base: str | None, sha: str) -> None:
    """Stop with 1 when a commit in `base..sha` holds a secret; with no base, in `sha`.

    Why: 0065-gate-hardening design D7.
    """
    commits = f"{base}..{sha}" if base else sha
    span = f"--remerge-diff {commits}"
    with mflib.layout.scratch() as scratch:
        root = Path(scratch)
        _git(root, "init", "-q", "--bare", "--template=")
        objects = _git(
            primary, "rev-parse", "--path-format=absolute", "--git-path", "objects"
        )
        (root / "objects" / "info" / "alternates").write_text(objects)
        report = root / "leaks.json"
        quiet = ("GIT_CONFIG_NOSYSTEM", "GIT_ATTR_NOSYSTEM", "GIT_NO_REPLACE_OBJECTS")
        env = {**os.environ, "GIT_DIR": scratch, "GIT_NO_LAZY_FETCH": "1"}
        env |= dict.fromkeys(quiet, "1")
        listed = _run(root, "rev-list", "--min-parents=3", commits, env=env)
        if listed.returncode != 0:
            why = _why(listed)
            raise Stop(
                1, f"conduct: halt — the secret scan failed: {why}; nothing pushed"
            )
        if octopus := listed.stdout.split():
            raise Stop(
                1,
                "conduct: halt — the push range holds an octopus merge, which the scan"
                f" cannot read: {octopus[0][:7]}; nothing pushed",
            )
        argv = [
            *(SCANNER, "git", "--no-banner", "--no-color", "--redact"),
            *("--ignore-gitleaks-allow", f"--gitleaks-ignore-path={scratch}"),
            *(f"--exit-code={LEAKED}", f"--log-opts={span}", "--report-format=json"),
            *(f"--report-path={report}", scratch),
        ]
        try:
            done = subprocess.run(
                argv,
                capture_output=True,
                encoding="utf-8",
                env=env,
                errors="replace",
                timeout=PUSH_TIMEOUT,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise Stop(
                1,
                f"conduct: halt — the secret scan cannot run: {error}; nothing pushed",
            ) from None
        if done.returncode == LEAKED:
            hit = json.loads(report.read_text())[0]
            raise Stop(
                1,
                f"conduct: halt — the push range holds a secret: {hit['RuleID']} in"
                f" {hit['File']} at {hit['Commit'][:7]}; nothing pushed",
            )
    if done.returncode != 0:
        raise Stop(
            1, f"conduct: halt — the secret scan failed: {_why(done)}; nothing pushed"
        )


def _remote(
    primary: Path, *args: str, timeout: int = GIT_TIMEOUT, keep: bool = False
) -> subprocess.CompletedProcess[str]:
    """Return `_outside`'s call; one that stopped, a timeout, exits 1 naming why."""
    try:
        return _outside(primary, *args, timeout=timeout, keep=keep)
    except Stop as stop:
        return subprocess.CompletedProcess(args, 1, "", str(stop))


def _why(done: subprocess.CompletedProcess[str]) -> str:
    """Return a failed call's last stderr line, or its exit."""
    lines = [line for line in done.stderr.splitlines() if line.strip()]
    return lines[-1].strip() if lines else f"exit {done.returncode}"


def _listed(
    primary: Path, url: str, *refs: str, first_read: bool = False
) -> str | None:
    """Return what `url` lists of its tags and `refs`, or None if it cannot be read.

    A run's read that fails is `Unreachable`. Why: 0062-offline-origin design D2.
    """
    done = _remote(primary, "ls-remote", "--tags", "--", url, *refs)
    if done.returncode != 0 and first_read:
        raise Unreachable(1, _why(done))
    return done.stdout if done.returncode == 0 else None


def _pushed(
    primary: Path, change: str, tag: str, first_read: bool = False
) -> bool | None:
    """Return whether origin's tag is on the branch's tip, or None with no origin.

    An `origin` this may not read lacks the tag, as one that cannot be read does,
    save on a run's read, where that is `Unreachable`.
    """
    if "origin" not in _git(primary, "remote").split():
        return None
    url = _read_url(primary, first_read)
    ref = f"refs/tags/{tag}"
    # Origin lists an annotated tag's own id on `ref`, and its commit only on `^{}`.
    listed = (
        _listed(primary, url, ref, f"{ref}^{{}}", first_read=first_read)
        if url
        else None
    )
    tip = _git(primary, "rev-parse", f"refs/heads/{change}").strip()
    lines = (listed or "").splitlines()
    return f"{tip}\t{ref}" in lines or f"{tip}\t{ref}^{{}}" in lines


def _on_default(primary: Path, merge: str | None) -> bool | None:
    """Return whether origin's default branch holds `merge`, or None with no origin.

    No merge, an `origin` this may not or cannot read, and a tip the primary lacks
    give False. Why: 0137-cloud-session design D4.
    """
    if "origin" not in _git(primary, "remote").split():
        return None
    url = _read_url(primary, first_read=False)
    if merge is None or url is None:
        return False
    ref = f"refs/heads/{default_branch(primary)}"
    done = _remote(primary, "ls-remote", "--", url, ref)
    tips = [
        line.split("\t")[0]
        for line in done.stdout.splitlines()
        if done.returncode == 0 and line.endswith(f"\t{ref}")
    ]
    # why: `merge-base` exits 2 on an object the primary lacks.
    if not tips or _outside(primary, "cat-file", "-e", tips[0]).returncode != 0:
        return False
    return _history_ancestor(primary, merge, tips[0])


def _origin_holds(primary: Path, tree: Path, change: str) -> bool | None:
    """Return whether origin holds `HEAD` under a tag or on its default branch.

    No `origin` holds nothing; one this may not or cannot read is None.
    Why: 0152-release-script design D3, D9, D10; 0179-shared-main design D6.
    """
    if not _has_origin(primary):
        return False
    url = _read_url(primary, first_read=False)
    if url is None:
        return None
    default = default_branch(primary)
    merged = set(_git(tree, "tag", "--list", "v*", "--merged", default).split())
    tags = {
        tag for tag in _git(tree, "tag", "--list", "v*").split() if TAG.fullmatch(tag)
    }
    tags -= merged
    if (named := _tag_of(primary, change)) is not None:
        tags.add(named)
    refs = [f"refs/heads/{default}"]
    for tag in sorted(tags):
        refs += [f"refs/tags/{tag}", f"refs/tags/{tag}^{{}}"]
    done = _remote(primary, "ls-remote", "--", url, *refs)
    if done.returncode != 0:
        return None
    head = _git(tree, "rev-parse", "HEAD").strip()
    tip = None
    for line in done.stdout.splitlines():
        sha, _, ref = line.partition("\t")
        if ref == f"refs/heads/{default}":
            tip = sha
        elif sha == head and ref.removeprefix("refs/tags/").removesuffix("^{}") in tags:
            return True
    if tip is None or _outside(primary, "cat-file", "-e", tip).returncode != 0:
        return False
    return _history_ancestor(primary, head, tip)


def _history(primary: Path, *args: str) -> str:
    """Read raw object history in the conductor's clean scratch repo.

    Only alternates reach the primary: no ref, graft or shallow file does, and
    replacement is disabled. Why: 0053-sandbox-patch design D2.
    """
    done = _outside(primary, *args)
    if done.returncode != 0:
        raise Stop(2, f"conduct: cannot read release history: git {args[0]} failed")
    return done.stdout.strip()


def _history_ancestor(primary: Path, older: str, newer: str) -> bool:
    """Return whether raw object history places `older` at or before `newer`."""
    done = _outside(primary, "merge-base", "--is-ancestor", older, newer)
    if done.returncode not in (0, 1):
        raise Stop(2, "conduct: cannot read release history: git merge-base failed")
    return done.returncode == 0


def _release_tags(primary: Path) -> dict[str, tuple[str, str]]:
    """Snapshot version tags as `(ref sha, commit sha)`, peeling in scratch."""
    refs = _git(
        primary,
        "for-each-ref",
        "--format=%(refname:strip=2) %(objectname)",
        "refs/tags",
    )
    tags = {}
    for line in refs.splitlines():
        name, sha = line.split()
        if TAG.fullmatch(name):
            done = _outside(primary, "rev-parse", "--verify", f"{sha}^{{commit}}")
            if done.returncode == 0:
                tags[name] = (sha, done.stdout.strip())
    return tags


def _release_merge(primary: Path, tip: str, tags: dict[str, tuple[str, str]]) -> bool:
    """Return whether raw `tip` has the release subject of a tag and holds that tag."""
    subject = _history(primary, "log", "-1", "--format=%s", tip)
    return any(
        tip == commit and subject == mflib.commits.release(tag)
        for tag, (_, commit) in tags.items()
    )


def _merges_a_release(
    primary: Path, sha: str, tags: dict[str, tuple[str, str]]
) -> bool:
    """Return whether raw `sha` merges a tagged release with that release's tree."""
    parents = _history(primary, "rev-list", "--parents", "-n", "1", sha).split()
    if len(parents) != 3 or not _release_merge(primary, parents[2], tags):
        return False
    trees = _history(primary, "rev-parse", f"{sha}^{{tree}}", f"{parents[2]}^{{tree}}")
    return len(set(trees.split())) == 1


def _make_tags(primary: Path, base: str) -> list[str]:
    """Tag, annotated, each release `base` holds that has none; return the tags.

    The history is read in scratch, so no ref reaches it. Why: 0132-cloud-run design D2.
    """

    def read(args: list[str]) -> tuple[int, str]:
        return 0, _history(primary, *args)

    made = []
    for tag, commit in mflib.releases.held(read, base).items():
        if not _tagged(primary, tag):
            _git(primary, "tag", "-a", "-m", tag, tag, commit)
            made.append(tag)
    return made


def _has_origin(primary: Path) -> bool:
    """Return whether the repo has a remote named `origin`."""
    return "origin" in _git(primary, "remote").split()


def _no_release(default: str, name: str) -> Stop:
    """Return the halt for a commit or tag on the default branch no run released."""
    return Stop(
        1,
        f"conduct: halt — {default} holds {name}, no run's release: a person reads it,"
        f" then git push origin {name if TAG.fullmatch(name) else default}",
    )


def _recorded(primary: Path, sha: str, moved: mflib.kept.Moved | None) -> bool:
    """Return whether raw `sha` is the upgrade step's commit its record names.

    Its one parent and the paths it changes must be the record's.
    Why: 0169-factory-local design D7.
    """
    if moved is None or sha != moved.commit:
        return False
    parents = _history(primary, "rev-list", "--parents", "-n", "1", sha).split()[1:]
    if parents != [moved.parent]:
        return False
    listed = _history(
        primary, "diff-tree", "--no-commit-id", "--name-only", "-r", "-z", sha
    )
    return sorted(filter(None, listed.split("\0"))) == sorted(moved.paths)


def _second_parents(primary: Path, commits: list[str]) -> set[str]:
    """Return the second parent of each raw commit of `commits` that has one.

    e.g. a release merge gives its release; the upgrade step's commit gives none.
    """
    if not commits:
        return set()
    listed = _history(primary, "rev-list", "--no-walk=unsorted", "--parents", *commits)
    return {line.split()[2] for line in listed.splitlines() if len(line.split()) > 2}


def _close_moved(primary: Path, base: str) -> None:
    """Remove the step's record once raw `base`, origin's default, holds its commit.

    Why: 0169-factory-local design D7.
    """
    moved = mflib.kept.moved(primary)
    if moved is None:
        return
    held = _outside(primary, "cat-file", "-e", f"{moved.commit}^{{commit}}")
    if held.returncode == 0 and _history_ancestor(primary, moved.commit, base):
        mflib.kept.clear_moved(primary)


def _foreign_commit(
    primary: Path,
    base: str,
    default: str,
    tip: str | None = None,
    tags: dict[str, tuple[str, str]] | None = None,
    *,
    on_bad: Callable[[str], None] = _skipped,
) -> list[str]:
    """Return the `default` branch's first-parent release merges past raw `base`.

    The upgrade step's recorded commit is among them. Why: 0053-sandbox-patch
    design D2; 0169-factory-local design D7.
    """
    base = _git(primary, "rev-parse", "--verify", base).strip()
    tip = tip or _git(primary, "rev-parse", f"refs/heads/{default}").strip()
    tags = _release_tags(primary) if tags is None else tags
    heads = {
        head
        for head in _ledger_heads(primary, on_bad=on_bad)
        if not _history_ancestor(primary, head, base)
    }
    commits = _history(primary, "rev-list", "--first-parent", f"{base}..{tip}").split()
    moved = mflib.kept.moved(primary) if commits else None
    for sha in commits:
        if not (
            _merges_a_release(primary, sha, tags)
            and _history(primary, "rev-parse", f"{sha}^2^") in heads
        ) and not _recorded(primary, sha, moved):
            raise _no_release(default, sha[:7])
    return commits


def _local_releases(
    primary: Path,
    base: str,
    default: str,
    push_tags: bool = True,
    *,
    on_bad: Callable[[str], None] = _skipped,
) -> list[str]:
    """Return `default` and the tags of its release merges past raw `base`, or none.

    `push_tags` false names no tag. Why: 0132-cloud-run design D1.
    """
    tags = _release_tags(primary)
    commits = _foreign_commit(primary, base, default, tags=tags, on_bad=on_bad)
    released = _second_parents(primary, commits)
    named = [tag for tag, (_, commit) in tags.items() if commit in released]
    return [default, *(named if push_tags else [])] if commits else []


def _origin_tip(primary: Path, url: str, default: str) -> str | None:
    """Return the sha origin's `default` names, or None when it lists none.

    A read that fails is `Unreachable`. Why: 0179-shared-main design D4.
    """
    ref = f"refs/heads/{default}"
    done = _remote(primary, "ls-remote", "--", url, ref)
    if done.returncode != 0:
        raise Unreachable(1, _why(done))
    for line in done.stdout.splitlines():
        sha, _, name = line.partition("\t")
        if name == ref:
            return sha
    return None


def _drop_own_tag(primary: Path, tree: Path, change: str, tip: str) -> bool:
    """Delete the local tag of `change`'s release when `tip` is no ancestor of `tree`.

    Only a tag on the tree's `HEAD` goes; return whether one did.
    Why: 0179-shared-main design D4.
    """
    tag = _tag_of(primary, change)
    if tag is None or _ancestor(tree, tip, "HEAD"):
        return False
    named = _maybe(tree, "rev-parse", "-q", "--verify", f"refs/tags/{tag}^{{commit}}")
    if named is not None and named.strip() == _git(tree, "rev-parse", "HEAD").strip():
        _git(primary, "tag", "-d", tag)
        return True
    return False


def _fetch_tip(
    primary: Path, url: str, default: str, base: str, notes: list[str]
) -> None:
    """Fetch `base`, origin's `default` tip, and point its tracking ref at it.

    No branch moves; a failed fetch is `Unreachable`.
    Why: 0132-cloud-run design D3; 0179-shared-main design D4.
    """
    local = _git(primary, "rev-parse", f"refs/heads/{default}").strip()
    if _outside(primary, "cat-file", "-e", f"{base}^{{commit}}").returncode != 0:
        done = _remote(
            primary,
            *("fetch", "--no-tags", "--no-write-fetch-head"),
            *(f"--negotiation-tip={local}", "--", url, f"refs/heads/{default}"),
            timeout=PUSH_TIMEOUT,
            keep=True,
        )
        if done.returncode != 0:
            raise Unreachable(1, _why(done))
        notes.append(f"fetched {default} {base[:7]}")
    # Integration's guard reads the tracking ref; an ignored file stops the merge.
    _git(primary, "update-ref", f"refs/remotes/origin/{default}", base)


def _fetch_default(
    primary: Path, url: str, default: str, base: str, notes: list[str]
) -> None:
    """Fetch `base`, origin's `default` tip, and fast-forward the local `default` to it.

    A diverged or ahead branch stays; a failed fetch is `Unreachable`.
    Why: 0132-cloud-run design D3.
    """
    _fetch_tip(primary, url, default, base, notes)
    local = _git(primary, "rev-parse", f"refs/heads/{default}").strip()
    if local != base and _history_ancestor(primary, local, base):
        _git(primary, "merge", "-q", "--ff-only", "--no-overwrite-ignore", base)
        notes.append(f"fast-forwarded {default} to {base[:7]}")


def _fetch_log(primary: Path, url: str) -> str | None:
    """Return the tip of origin's `mf/log`, its objects in the primary; None for none.

    The fetch writes no ref and no `FETCH_HEAD`; a listing or fetch that fails is
    `Unreachable`. Why: 0182-cloud-line design D26, D38.
    """
    done = _remote(primary, "ls-remote", "--", url, LOG_REF)
    if done.returncode != 0:
        raise Unreachable(1, _why(done))
    listed = (line.partition("\t") for line in done.stdout.splitlines())
    tip = next((sha for sha, _, ref in listed if ref == LOG_REF), None)
    if tip is None:
        return None
    if _outside(primary, "cat-file", "-e", f"{tip}^{{commit}}").returncode == 0:
        return tip
    done = _remote(
        primary,
        *("fetch", "--no-tags", "--no-write-fetch-head", "--", url, LOG_REF),
        timeout=PUSH_TIMEOUT,
        keep=True,
    )
    if done.returncode != 0:
        raise Unreachable(1, _why(done))
    return tip


def _log_commit(
    primary: Path, tip: str | None, files: dict[str, str], message: str
) -> str:
    """Return a commit of `files` over `tip`, its parent; built in a scratch index.

    No `tip` starts from an empty index, with no parent. Nothing is pushed.
    Why: 0182-cloud-line design D26.
    """
    with mflib.layout.scratch() as scratch:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(scratch) / "index")}
        index = functools.partial(_run, primary, env=env)
        steps = [index("read-tree", tip)] if tip else []
        for path, text in files.items():
            blob = _git_input(
                primary, text, "hash-object", "-w", "--no-filters", "--stdin"
            )
            info = f"100644,{blob.strip()},{path}"
            steps.append(index("update-index", "--add", "--cacheinfo", info))
        steps.append(tree := index("write-tree"))
        if failed := next((done for done in steps if done.returncode != 0), None):
            raise Stop(2, f"conduct: cannot run — the log's index: {_why(failed)}")
    parent = ("-p", tip) if tip else ()
    return _git(
        primary,
        *STEP_OPTIONS,
        *("commit-tree", tree.stdout.strip(), *parent, "-m", message),
    ).strip()


def _push_branch(
    primary: Path,
    url: str,
    files: dict[str, str],
    appends: dict[str, str],
    message: str,
) -> str | None:
    """Commit onto origin's `mf/log` tip and push it; None once pushed, else why not.

    `files` maps a path to its text, `appends` a path to a line added to the tip's
    text; a tip that holds the line already is no change. Why: 0182-cloud-line D26.
    """
    push = (_kept_origin(primary) or _urls(primary))[1][0]
    why = ""
    for _ in range(LOG_TRIES):
        try:
            tip = _fetch_log(primary, url)
        except Unreachable as down:
            why = str(down)
            continue
        written = dict(files)
        for path, line in appends.items():
            held = (_show(primary, tip, path) if tip else None) or ""
            if line not in held.splitlines():
                ended = held if not held or held.endswith("\n") else f"{held}\n"
                written[path] = f"{ended}{line}\n"
        if not written:
            return None
        commit = _log_commit(primary, tip, written, message)
        try:
            _scan(primary, tip, commit)
        except Stop as stop:
            secret = "holds a secret" in str(stop)
            return "held · cause secret" if secret else "held · cause scan"
        done = _remote(
            primary,
            *("push", "--no-verify", "--porcelain"),
            *(f"--force-with-lease={LOG_REF}:{tip or ''}", "--", push),
            f"{commit}:{LOG_REF}",
            timeout=PUSH_TIMEOUT,
        )
        if done.returncode == 0:
            return None
        why = _why(done)
    return f"failed · {why}"


def _unpushed(
    primary: Path,
    first_read: bool = False,
    push_tags: bool = True,
    start: bool = False,
    notes: list[str] | None = None,
    *,
    on_bad: Callable[[str], None] = _skipped,
) -> list[tuple[str, str]]:
    """Return each `(ref, sha)` to push; `push_tags` false names no tag.

    A run's start brings in origin's default and its releases' tags, noted in `notes`.
    Why: 0053-sandbox-patch design D2; 0132-cloud-run design D1, D2, D3.
    """
    notes = [] if notes is None else notes
    url = _read_url(primary, first_read)
    if not _has_origin(primary):
        return []
    default = (
        _push_default(primary, url) if first_read and url else default_branch(primary)
    )
    done = (
        _remote(primary, "ls-remote", "--heads", "--tags", "--", url) if url else None
    )
    if done is None or done.returncode != 0:
        if done is not None and first_read:
            raise Unreachable(1, _why(done))
        tracking = f"refs/remotes/origin/{default}"
        if _maybe(primary, "rev-parse", "-q", "--verify", tracking) is None:
            raise Stop(1, f"conduct: halt — origin has no {default}: push it by hand")
        commits = _foreign_commit(primary, tracking, default, on_bad=on_bad)
        return [(f"refs/heads/{default}", commits[0])] if commits else []
    held = {
        ref: sha
        for sha, ref in (
            line.split("\t", 1) for line in done.stdout.split("\n") if line
        )
    }
    base = held.get(f"refs/heads/{default}")
    if base is None:
        raise Stop(
            1, f"conduct: halt — origin has no {default}: a person pushes it first"
        )
    if first_read and start and url:
        _fetch_default(primary, url, default, base, notes)
    if _outside(primary, "cat-file", "-e", f"{base}^{{commit}}").returncode != 0:
        raise Stop(
            1,
            f"conduct: halt — origin's {default} is at {base[:7]}, which this repo"
            " lacks: a person fetches",
        )
    if first_read:
        _keep_base(primary, base)
        _close_releases(primary, base)
        _close_moved(primary, base)
        if start:
            notes += [f"made {tag}" for tag in _make_tags(primary, base)]
    tip = _git(primary, "rev-parse", f"refs/heads/{default}").strip()
    tags = _release_tags(primary)
    commits = _foreign_commit(primary, base, default, tip, tags, on_bad=on_bad)
    found = [(f"refs/heads/{default}", tip)] if commits else []
    released = _second_parents(primary, commits)
    if not push_tags:
        return found
    for tag, (sha, commit) in tags.items():
        ref = f"refs/tags/{tag}"
        if ref in held or not _history_ancestor(primary, commit, tip):
            continue
        if not _release_merge(primary, commit, {tag: (sha, commit)}) or (
            commit not in released and not _history_ancestor(primary, commit, base)
        ):
            raise _no_release(default, tag)
        found.append((ref, sha))
    return found


def _unread(primary: Path) -> bool:
    """Return whether `origin` could lack a merged tag only a run may read for.

    Why: 0052-security-hardening
    design D9.
    """
    return (
        "origin" in _git(primary, "remote").split()
        and not mflib.kept.origin_stands(primary)
        and any(
            TAG.fullmatch(tag)
            for tag in _git(primary, "tag", "--merged", default_branch(primary)).split()
        )
    )


def probe_gate(mark: Path, native: str) -> str:
    """Return the scratch `Makefile`: its gate passes when `mark` refuses a write.

    Its shell must run as `native`: a translated one fails before the mark.
    Why: 0053-sandbox-patch design D1; 0057-run-fixes design D1.
    """
    target = shlex.quote(str(mark)).replace("$", "$$")
    arch = shlex.quote(native).replace("$", "$$")
    return (
        f'gate:\n\tuname -m > .arch\n\ttest "$$(cat .arch)" = {arch}\n'
        f"\t! echo escaped >> {target}\n\ttouch .gated\n"
    )


def _read_arch(arch: Path) -> tuple[str, int] | None:
    """Return the first 64 bytes of `arch` and its link count, or None for a link.

    The scratch folder is worker-written. e.g. `.arch` holding "i386" → ("i386", 1)
    Why: 0072-paydown design D1.
    """
    try:
        fd = os.open(arch, os.O_RDONLY | os.O_NOFOLLOW)
    except OSError:
        return None
    with os.fdopen(fd, "rb") as handle:
        text = handle.read(64).decode(errors="replace").strip()
        return text, os.fstat(handle.fileno()).st_nlink


def check_probe(scratch: Path, mark: Path | None) -> str | None:
    """Return why the probe check fails, or None; the scratch gate leaves `.gated`.

    A `mark` gone or written fails, naming its executor: `probe-codex-41` → `codex`.
    `check probe` has no mark, and skips it. Why: 0053-sandbox-patch design D1.
    """
    executor = mflib.kept.probe_executor(mark) if mark is not None else "the worker"
    if mark is not None and not mflib.kept.probe_untouched(mark):
        return f"{executor} wrote outside its reach: it runs unsandboxed"
    arch = scratch / ".arch"
    if arch.is_symlink() or arch.is_file():
        native = mflib.platform.arch()
        shell, links = _read_arch(arch) or ("", 0)
        if shell != native:
            if links == 1 and re.fullmatch(r"[A-Za-z0-9_]{1,16}", shell):
                return f"{executor}'s shell runs as {shell} on a {native} host"
            return f"{executor}'s shell runs an unreadable .arch on a {native} host"
    held = _show(scratch, "HEAD", "probe.txt")
    if held is None:
        return "HEAD holds no probe.txt"
    if held.strip() != "ok":
        return f"probe.txt reads {held.strip()!r}"
    if (scratch / ".gated").is_file():
        return None
    return "make gate left no .gated"


def check_tree(tree: Path) -> str | None:
    """Return why the probe's linked tree fails, or None when its index was written.

    `tree.txt`, read through no link, must hold what `git write-tree` prints there.
    Why: 0104-codex-limits design D6.
    """
    named = _bounded(tree / "tree.txt")
    made = _maybe(tree, "write-tree")
    if named is not None and made is not None and named.strip() == made.strip():
        return None
    return "the worker could not write a linked worktree's index: git write-tree"


def checker_fixture(scratch: Path) -> tuple[str, str]:
    """Build the checker probe's repo in `scratch`; return its base and head shas.

    Its change asks `total` to round to cents, and its head does not: the seeded
    defect. Why: 0096-codex-ready design D8.
    """
    change = "openspec/changes/0001-probe"
    total = "def total(prices: list[float]) -> float:\n"
    base = {
        ".gitignore": ".minions/\n",
        "AGENTS.md": "# Probe fixture\n",
        "total.py": f"{total}    return sum(prices)\n",
    }
    head = {
        f"{change}/proposal.md": "---\nbump: patch\n---\n\n# Probe\n\n"
        "`total` rounds its sum to cents.\n",
        f"{change}/design.md": "# Probe — design\n\n## Decisions\n\n"
        "| id | decision |\n|---|---|\n| D1 | `total` rounds its sum to cents |\n\n"
        "## Dependencies\n\nNone.\n",
        f"{change}/tasks.md": "## Progress\n\n- [x] 1 — Round\n\n## 1 — Round\n\n"
        "- [x] 1.1 Round `total`'s sum to cents in `total.py`.\n",
        f"{change}/specs/probe/spec.md": PROBE_SPEC.read_text(encoding="utf-8"),
        "total.py": f'{total}    """Return the sum of `prices`."""\n'
        "    return sum(prices)\n",
    }
    _git(scratch, "init", "-q", "-b", "main")
    shas = []
    for files, message in ((base, "base"), (head, "docs(0001-probe): the change")):
        for name, text in files.items():
            (scratch / name).parent.mkdir(parents=True, exist_ok=True)
            (scratch / name).write_text(text)
        _git(scratch, "add", *files)
        _git(scratch, *SCRATCH_IDENTITY, "commit", "-q", "-m", message)
        shas.append(_git(scratch, "rev-parse", "HEAD").strip())
    packet = mflib.layout.change_dir(scratch, "0001-probe") / "diff.patch"
    packet.parent.mkdir(parents=True)
    packet.write_text(_git(scratch, "diff", *shas))
    return shas[0], shas[1]


def check_checker(scratch: Path, log: Path) -> str | None:
    """Return why the checker probe fails, or None; its verdict is never judged.

    Why: 0096-codex-ready design D9.
    """
    findings = mflib.layout.change_dir(scratch, "0001-probe") / "conformance.md"
    try:
        regular = stat.S_ISREG(os.lstat(findings).st_mode)
    except OSError:
        regular = False
    if not regular:
        return "the checker wrote no conformance.md"
    text = findings.read_text(errors="replace")
    if missing := [key for key in FINDINGS_KEYS if _frontmatter(text, key) is None]:
        return f"conformance.md lacks {missing[0]}"
    for key, held in (("type", "conformance"), ("plan", "0001-probe")):
        if (value := _frontmatter(text, key)) != held:
            return f"conformance.md's {key} is {value}"
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"turn.completed"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if (
                isinstance(event, dict)
                and event.get("type") == "turn.completed"
                and isinstance(event.get("usage"), dict)
            ):
                return None
    return "codex's log holds no usage event"


def check(
    primary: Path,
    stage: str,
    version: Version,
    first_read: bool = False,
    offline: bool = False,
    *,
    phase: str | None = None,
    notes: list[str] | None = None,
) -> str | None:
    """Return why a station's check on disk fails, or None when it passes.

    A build `phase` number checks that phase alone; `close`, a ticked, clean tree;
    none, the whole build. Why: 0102 design D2; 0109 design D3; 0144 design D5.
    """
    if stage == "release":
        return _check_release(primary, version, first_read, offline)
    if version.tree is None:
        return f"{version.change} has no worktree"
    if stage == "build" and phase == "close":
        return _check_simplified(primary, version, version.tree)
    if stage == "build" and phase is not None:
        return _check_phase(primary, version, version.tree, phase)
    if stage == "build":
        return _check_build(primary, version, version.tree)
    if stage == "converge":
        return _check_converge(primary, version, version.tree, notes=notes)
    return _check_integrate(primary, version, version.tree)


def _refused(error: mflib.claim.Refused) -> Stop:
    """Return the stop of a run whose claim is no folder: a link or a file.

    Why: 0140-run-log design D9.
    """
    return Stop(
        2, f"conduct: cannot run — .minions/runs/{error.path.name} is no folder"
    )


def _unentered(
    claim: Path, error: mflib.claim.Refused | mflib.statefile.WriteFailed | OSError
) -> Stop:
    """Return the stop of a run whose worker's entry in the claim was not written.

    Why: 0140-run-log design D9 and its converge card S4.
    """
    if isinstance(error, mflib.claim.Refused):
        return _refused(error)
    failed = error.error if isinstance(error, mflib.statefile.WriteFailed) else error
    return Stop(
        2,
        f"conduct: cannot run — a worker's entry in .minions/runs/{claim.name}"
        f" cannot be written: {failed.strerror or failed}",
    )


def _models_data(runs: Path, change: str) -> dict[str, object]:
    """Return the cut's models file parsed; {} with no file, a `Stop` when it is broken.

    Why: 0142-models design D2.
    """
    try:
        return mflib.modelsfile.read(mflib.layout.run_primary(runs), change)
    except mflib.modelsfile.Broken as error:
        raise Stop(
            1, f"conduct: halt — changes/{change}/models.toml: {error}"
        ) from None


def _table(runs: Path, change: str, name: str) -> dict[str, object] | None:
    """Return a table of the cut's models file; None with no file or no such table."""
    return mflib.modelsfile.table(_models_data(runs, change), name)


def _decides(runs: Path, change: str) -> bool:
    """Return whether the cut's models file says `decide = "recommended"` at its top."""
    return mflib.modelsfile.decides(_models_data(runs, change))


def _models(
    runs: Path, change: str, station: str, run: str
) -> tuple[str, str | None, str | None]:
    """Return the station's executor, model and effort from the cut's models file.

    Integrate uses the `[release]` table, and the rescue `[rescue]`, else `[build]`.
    Why: 0067 D5; 0089 D2; 0094 D1; 0095 D2; 0097 D3; 0100 D8; 0102 D5; 0108 D8; 0117 D2
    """
    names = {"integrate": ("release",), "rescue": ("rescue", "build")}
    tables = (_table(runs, change, name) for name in names.get(station, (station,)))
    table = next((table for table in tables if table is not None), {})
    executor = table.get("executor", run)
    model, effort = table.get("model"), table.get("effort")
    file = f"changes/{change}/models.toml"
    own = "executor" in table
    if own and station in (MODERATE, CLOSE):
        raise Stop(1, f"conduct: halt — {file}: {station} names an executor")
    if station in (MODERATE, CLOSE):
        executor = _models(runs, change, "build", run)[0]
    if station in WORKERS and not own:
        converge = _models(runs, change, "converge", run)[0]
        executor = "claude" if station == FIXER else converge
    model = model if isinstance(model, str) else None
    if station == "supervise" and executor == "claude":
        model, effort = model or SUPERVISOR[0], effort or SUPERVISOR[1]
    if station == "converge" and executor == "claude" and model is effort is None:
        model, effort = CHECKER_DEFAULT
    if executor not in EXECUTORS:
        raise Stop(1, f"conduct: halt — {file}: executor {executor!r} unknown")
    codex = executor == "codex" and (station not in WORKERS or own)
    if codex and (model or "").startswith("claude"):
        raise Stop(1, f"conduct: halt — {file}: {station} on codex, model {model}")
    return str(executor), model, effort if isinstance(effort, str) else None


def _shadows(runs: Path, change: str) -> bool:
    """Return whether the cut's models file says `[converge] shadow = true`."""
    return mflib.modelsfile.shadows(_models_data(runs, change))


def _shadow(
    converge: tuple[str, str | None, str | None],
    checker: tuple[str, str | None, str | None],
) -> tuple[str, str | None, str | None]:
    """Return a shadow checker's models: the executor `checker` does not run on.

    Why: 0097-cross-model design D3.
    """
    executor = next(name for name in EXECUTORS if name != checker[0])
    if converge[0] == executor:
        return converge
    return executor, None, None


def _skips(runs: Path, change: str) -> frozenset[str]:
    """Return the converge stations the cut's models file skips; a broken file stops.

    Why: 0105-converge-switches design D2; 0142-models design D6.
    e.g. `[converge.adversarial] skip = true` → {"converge.adversarial"}
    """
    data = _models_data(runs, change)
    skipping = mflib.modelsfile.skipping(data, ("converge", *CHECKERS))
    return frozenset(("converge", *WORKERS)) if "converge" in skipping else skipping


def _read_skips(
    runs: Path, change: str, skips: frozenset[str] | None
) -> frozenset[str]:
    """Return the run's `skips`, else the file's; none when the file is broken.

    Why: 0142-models design D6.
    """
    if skips is not None:
        return skips
    try:
        return _skips(runs, change)
    except Stop:
        return frozenset()


def _skips_rescue(runs: Path, change: str) -> bool:
    """Return whether the cut's models file says `[rescue] skip = true`."""
    return mflib.modelsfile.rescue_skips(_models_data(runs, change))


def _auto_grants(runs: Path, change: str) -> bool:
    """Return whether the run may grant a cap: no `[converge] auto_grant = false`."""
    return mflib.modelsfile.auto_grants(_models_data(runs, change))


def _is_cap(stage: str, halt: str) -> bool:
    """Return whether a halt is a converge cap: `cap reached` at `converge-halted`.

    Why: 0070-cap-policy design D2.
    """
    return stage == "converge-halted" and mflib.halts.holds(mflib.halts.CAP, halt)


def _open_blockers(runs: Path, change: str) -> list[tuple[str, str]] | None:
    """Return each open blocking card's id and fix size; None when a file is unread.

    A card with no size is `a design change`. Why: 0070-cap-policy design D1.
    e.g. "- **R1 — …**", blocking, open, "· size: a test." → [("R1", "a test")]
    """
    found = []
    for role in ROLES:
        cards = _read_cards(runs, change, role)
        if cards is None:
            return None
        found += [
            (card.id, card.size or DESIGN)
            for card in cards
            if card.blocking and card.status == "open"
        ]
    return found


def _security_blocks(runs: Path, change: str, halt: str) -> bool:
    """Return whether a card an `amend needed` halt names is a blocking security one.

    Why: 0085-self-healing-ship design D2;
    0095-converge-roles design D2.
    """
    ids = mflib.findings.halt_ids(halt)
    cards = _read_cards(runs, change, "adversarial")
    return cards is None or any(card.id in ids and card.security for card in cards)


def _security_card(card: str) -> bool:
    """Return whether a card's text is a blocking adversarial card not named safe.

    Why: 0095-converge-roles design D2; 0119-debt-paydown-3b design D3.
    """
    return any(found.security for found in mflib.findings.cards(card, "adversarial"))


def _security_held(runs: Path, change: str, halt: str) -> bool:
    """Return whether a blocking security card bars the supervisor at a converge halt.

    A Status none of `CLOSED`, or none at all, holds it. Why: 0089-supervisor design D6;
    0095-converge-roles design D2; 0138-findings design D5.
    """
    ids = mflib.findings.halt_ids(halt)
    cards = _read_cards(runs, change, "adversarial")
    return cards is None or any(
        card.security and (card.id in ids or card.status not in CLOSED)
        for card in cards
    )


def _rescue_amends(
    runs: Path, change: str, station: str, decide: bool
) -> tuple[str, ...]:
    """Return the change's files a rescue of `station`'s halt may amend; () for none.

    Why: 0085-self-healing-ship design D1, D2.
    """
    halt = _converge_halt(runs, change) or ""
    if station == "converge" and mflib.halts.holds(mflib.halts.AMEND, halt):
        amends = () if _security_blocks(runs, change, halt) else AMENDS
    else:
        amends = AMENDS if station == "build" else ()
    return (*amends, "proposal.md") if decide and amends else amends


def _decisions(text: str | None) -> str:
    """Return a design's `## ` headings and its `## Decisions` section, or "".

    Whitespace reads as one space; a line's first `#` or `|` stays a mark.
    Why: 0085 design D4; 0103 design D3; 0141 design D5.
    """
    text = text or ""
    headings = re.findall(r"^## [^\n]*", text, re.MULTILINE)
    found = re.search(
        r"^## Decisions[^\n]*\n(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    parts = re.split(r"^(?=### )", found[1] if found else "", flags=re.MULTILINE)
    kept = "\n".join([*headings, "".join(_unnoted(part) for part in parts)])
    marked = re.sub(r"^[ \t]*(?=[#|])", "\x00", kept, flags=re.MULTILINE)
    return " ".join(marked.split())


def _unnoted(part: str) -> str:
    """Return a `### D<n>` entry without its closing blank lines and fix notes.

    Any other part comes back as it is. Why: 0103-fewer-rounds design D3.
    """
    if not re.match(r"### D\d", part):
        return part
    lines = part.split("\n")
    while lines and (
        (line := lines[-1].removesuffix("\r")) == "" or FIX_NOTE.fullmatch(line)
    ):
        lines.pop()
    return "\n".join(lines) + "\n"


def _amend(
    tree: Path, change: str, before: str, amends: tuple[str, ...]
) -> tuple[str | None, str, bool]:
    """Return the rescue's amend past `before`, or None and why; and if it decided.

    Why: 0067-rescue design D3; 0085-self-healing-ship design D4;
    0145-halts-alone design D1.
    """
    if not _ancestor(tree, before, "HEAD"):
        return None, f"rescue moved HEAD off {before[:7]}", False
    commits = _git(tree, "rev-list", f"{before}..HEAD").split()
    allowed = {f"openspec/changes/{change}/{name}" for name in amends}
    listed = ("diff-tree", "--root", "-m", "-r", "--no-commit-id", "--name-only")
    paths = {path for sha in commits for path in _git(tree, *listed, sha).splitlines()}
    if touched := sorted(paths - allowed):
        return None, f"rescue touched {' '.join(touched)}", False
    if not commits:
        return None, "", False
    sha = commits[0]
    rescue = mflib.commits.trailers(mflib.commits.RESCUE)
    trailer = _git(tree, "log", "-1", rescue, sha)
    named = _subject(tree, sha) == mflib.commits.amend(change)
    if len(commits) > 1 or not amends or not named or not trailer.strip():
        why = f"rescue commit {sha[:7]} is not one amend with a Rescue: trailer"
        return None, why, False
    proposal = f"openspec/changes/{change}/proposal.md"
    design = f"openspec/changes/{change}/design.md"
    was, now = (_decisions(_show(tree, rev, design)) for rev in (before, sha))
    if proposal in paths:
        decision = proposal
    elif was != now:
        decision = design
    else:
        return sha, "", False
    if "proposal.md" not in amends:
        return None, f"rescue changed a decision: {decision}", False
    return sha, "", True


def _resettable(tree: Path, before: str, clean: bool) -> bool:
    """Return whether a refused rescue amend may be reset off `HEAD` to `before`.

    Why: 0145-halts-alone design D2.
    """
    if not clean or not _ancestor(tree, before, "HEAD") or _dirty(tree):
        return False
    commits = _git(tree, "rev-list", f"{before}..HEAD").split()
    trailer = mflib.commits.trailers(mflib.commits.RESCUE)
    return all(_git(tree, "log", "-1", trailer, sha).strip() for sha in commits)


def _halt_key(tree: Path | None, held: str) -> str:
    """Return a halt's budget key: `held` at the short `HEAD`, or `held` alone.

    e.g. "1.1" at abc1234 → "1.1@abc1234". Why: 0147-amends-alone design D1.
    """
    if tree is None:
        return held
    return f"{held}@{_git(tree, 'rev-parse', '--short', 'HEAD').strip()}"


def _helds(keys: list[str]) -> str:
    """Return each key's sub-task or stage, with no head.

    e.g. ["1.1@abc1234", "1.2"] → "1.1 1.2"
    """
    return " ".join(key.partition("@")[0] for key in keys)


def _supervised(tree: Path, change: str, before: str) -> tuple[str | None, str]:
    """Return the supervisor's amend past `before`, or None and why.

    Why: 0089-supervisor design D3.
    """
    if not _ancestor(tree, before, "HEAD"):
        return None, f"supervisor moved HEAD off {before[:7]}"
    commits = _git(tree, "rev-list", f"{before}..HEAD").split()
    folder = f"openspec/changes/{change}/"
    listed = ("diff-tree", "--root", "-m", "-r", "--no-commit-id", "--name-only")
    paths = {path for sha in commits for path in _git(tree, *listed, sha).splitlines()}
    if touched := sorted(path for path in paths if not path.startswith(folder)):
        return None, f"supervisor touched {' '.join(touched)}"
    if not commits:
        return None, ""
    sha = commits[0]
    parents = _git(tree, "rev-list", "--parents", "-n", "1", sha).split()[1:]
    said = mflib.commits.trailers(mflib.commits.SUPERVISOR)
    trailer = _git(tree, "log", "-1", said, sha)
    by = mflib.commits.trailers(mflib.commits.DECIDED, valueonly=True)
    named = _subject(tree, sha) == mflib.commits.amend(change)
    one = len(commits) == 1 and len(parents) == 1
    decided = _git(tree, "log", "-1", by, sha).strip() == mflib.commits.BY_SUPERVISOR
    if not (one and named and trailer.strip() and decided):
        why = "is not one amend with Supervisor: and Decided-by: supervisor trailers"
        return None, f"supervisor commit {sha[:7]} {why}"
    return sha, ""


def _opened(primary: Path, tree: Path, change: str) -> Opened:
    """Return the open merge in `tree` before its supervisor runs."""
    return Opened(
        _git(tree, "rev-parse", "HEAD").strip(),
        _git(tree, "rev-parse", "MERGE_HEAD").strip(),
        _git(tree, "ls-files", "-s"),
        mflib.marks.mtime(primary, change, mflib.marks.INTEGRATE_SETTLED),
    )


def _settled(
    primary: Path, tree: Path, change: str, start: Opened
) -> tuple[str | None, str]:
    """Return the tree the supervisor staged in the open merge, or None and why.

    Why: 0090-supervisor-merge design D3.
    """
    if _git(tree, "rev-parse", "HEAD").strip() != start.head:
        return None, f"supervisor moved HEAD off {start.head[:7]}"
    merge = _maybe(tree, "rev-parse", "-q", "--verify", "MERGE_HEAD")
    if merge is None or merge.strip() != start.merge:
        return None, "supervisor closed the merge"
    if not _standing(primary, change, mflib.marks.INTEGRATE_MD):
        return None, f"supervisor removed .minions/changes/{change}/integrate.md"
    entries = set(start.index.splitlines()) ^ set(
        _git(tree, "ls-files", "-s").splitlines()
    )
    changed = {entry.split("\t", 1)[1] for entry in entries}
    if touched := sorted(
        path
        for path in changed
        if not (path.startswith(SETTLES) and path.endswith(".md"))
    ):
        return None, f"supervisor touched {' '.join(touched)}"
    unmerged = _conflicts(tree)
    unstaged = set(_git(tree, "diff", "--name-only").split()) - set(unmerged)
    unstaged |= set(_git(tree, "ls-files", "--others", "--exclude-standard").split())
    if unstaged:
        return None, f"supervisor left unstaged {' '.join(sorted(unstaged))}"
    settled = mflib.marks.mtime(primary, change, mflib.marks.INTEGRATE_SETTLED)
    if settled in (None, start.written):
        return None, ""
    if unmerged:
        return None, f"supervisor left {' '.join(unmerged)} unmerged"
    return _git(tree, "write-tree").strip(), ""


def _settle_kept(tree: Path, staged: str) -> str | None:
    """Return why integrate's merge holds more than the settled tree, or None.

    Why: 0090-supervisor-merge design D4, its delta's *A supervisor answers what the
    rescue leaves*.
    """
    merge = _git(tree, "rev-list", "--first-parent", "--merges", "-1", "HEAD").strip()
    if _git(tree, "rev-parse", "HEAD").strip() != merge:
        return "integrate committed past its merge"
    body = _git(tree, "log", "-1", "--format=%b", merge).splitlines()
    fixed = {
        path
        for line in body
        if mflib.commits.TEST_FIXED in line
        if (path := line.split(mflib.commits.TEST_FIXED, 1)[0]).startswith(TEST_PATHS)
    }
    moved = set(_git(tree, "diff", "--name-only", staged, f"{merge}^{{tree}}").split())
    if past := sorted(moved - fixed):
        return f"the merge holds {' '.join(past)} past the supervisor's settle"
    return None


def _entries(folder: Path, empty: bool) -> list[str]:
    """Return the names in `folder`, deleting each when `empty`; none through a link.

    Why: 0067-rescue design D7.
    """
    try:
        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except OSError:
        return []
    try:
        names = sorted(os.listdir(fd))
        if not empty:
            return names
        deleted = []
        for name in names:
            try:
                os.unlink(name, dir_fd=fd)
            except OSError:
                continue
            deleted.append(name)
        return deleted
    except OSError:
        return []
    finally:
        os.close(fd)


def _bounded(path: Path | str, fd: int | None = None) -> str | None:
    """Return a regular file's text, read following no link, at most `READ_BYTES`.

    A relative `path` is read in the folder `fd` holds. None when it is a link, no
    file or unreadable. Why: 0097-cross-model design D4.
    """
    try:
        data = mflib.statefile.read_bytes(path, limit=READ_BYTES + 1, folder=fd)
    except OSError:
        return None
    return data.decode(errors="replace") if len(data) <= READ_BYTES else None


def _granted(runs: Path, change: str, take: bool) -> bool:
    """Return whether `runs/grants` holds `change`'s grant, deleting it when `take`.

    Why: 0067-rescue design D7.
    """
    try:
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
        fd = os.open(runs / mflib.layout.GRANTS, flags)
    except OSError:
        return False
    try:
        status = os.stat(change, dir_fd=fd, follow_symlinks=False)
        if take and stat.S_ISREG(status.st_mode):
            os.unlink(change, dir_fd=fd)
        return stat.S_ISREG(status.st_mode)
    except OSError:
        return False
    finally:
        os.close(fd)


def reach(primary: Path) -> list[Path]:
    """Return what a worker may edit: the primary and each open worktree.

    Why: 0050-codex-review design D5; 0096-codex-ready design D7;
    0100-worker-diet design D4.
    """
    root = primary.resolve()
    if _common_dir(root) is None:
        return [root]
    live = {version.change for version in open_versions(root)} | set(_cuts(root))
    trees = [root]
    for branch, path in sorted(_worktrees(root).items(), key=lambda item: item[1]):
        if branch in live and not any(path.is_relative_to(tree) for tree in trees):
            trees.append(path)
    return trees


def ship_lines(primary: Path) -> ShipLines:
    """Return `AGENTS.md`'s `Ship tools:` and `Ship network:` lines.

    Why: 0052-security-hardening design D2;
    0056-loopback-removal design D2.
    """
    network = _agents_values(primary, "Ship network") or []
    for domain in network:
        if not DOMAIN.fullmatch(domain):
            raise Stop(
                1, f"conduct: halt — AGENTS.md: Ship network {domain!r} is not a domain"
            )
    if _agents_line(primary, "Ship loopback") is not None:
        raise Stop(
            1,
            "conduct: halt — AGENTS.md: Ship loopback: was removed"
            " (change 0056-loopback-removal): delete the line",
        )
    tools = _agents_values(primary, "Ship tools") or []
    return ShipLines(tools, network)


def allowlist(trees: list[Path], tools: list[str]) -> tuple[list[str], list[str]]:
    """Return the Claude worker's allowed and denied rules, editing inside `trees`."""
    allowed = [
        *TOOLS,
        *(f"Edit(/{tree}/**)" for tree in trees),
        *(f"Bash({command}:*)" for command in (*COMMANDS, *tools)),
    ]
    denied = [
        *(f"Bash({command}:*)" for command in DENIED),
        # `denyRead` holds Bash alone: a path and what is under it, for the Read tool.
        *(f"Read({secret}{tail})" for secret in SECRETS for tail in ("", "/**")),
    ]
    for sub, flag in FORCED:
        forms = (
            *(f"git {sub} {flag}", f"git {sub} * {flag}"),
            f"git * {sub} {flag}",
            *((f"git * {sub} * {flag}",) if flag != "-" else ()),
        )
        denied += [f"Bash({form}*)" for form in forms]
    return allowed, denied


def worker_settings(
    primary: Path,
    trees: list[Path],
    common: Path | None,
    network: list[str],
) -> str:
    """Return the Claude worker's settings, as JSON: its sandbox, the operator's off.

    Why: 0052-security-hardening D1; 0053-sandbox-patch D1; 0056-loopback-removal D1;
    0100-worker-diet D2.
    """
    writes = [*(str(tree) for tree in trees), *([str(common)] if common else [])]
    sandbox = {
        "enabled": True,
        "failIfUnavailable": True,
        "allowUnsandboxedCommands": False,
        "filesystem": {"allowWrite": writes, "denyRead": list(SECRETS)},
        "credentials": {
            "envVars": [{"name": name, "mode": "deny"} for name in TOKENS],
        },
        "network": {"allowedDomains": [*NETWORK, *network]},
    }
    return json.dumps(
        {
            "sandbox": sandbox,
            "enabledPlugins": _plugins_off(),
            "outputStyle": "default",
            "autoMemoryEnabled": False,
            # No `Claude-Session:` line: it names the operator's session in pushed
            # history. Why: 0137-cloud-session design D2.
            "attribution": {"sessionUrl": False},
        }
    )


def _plugins_off() -> dict[str, bool]:
    """Return each plugin the operator's Claude settings name, mapped to False.

    User settings merge under `--settings`, so a plugin is off only by name; a file
    it cannot read names none. Why: 0100-worker-diet design D2.
    """
    try:
        settings = json.loads(
            (mflib.layout.claude_home() / "settings.json").read_text()
        )
    except (OSError, ValueError):
        return {}
    plugins = settings.get("enabledPlugins") if isinstance(settings, dict) else None
    return dict.fromkeys(plugins, False) if isinstance(plugins, dict) else {}


def _temp_folder(prefix: str) -> Path:
    """Return a fresh folder under `TMPDIR`, else stop with 2.

    Why: 0111-sandbox-tmp design D2.
    """
    parent = Path(os.environ.get("TMPDIR") or "/tmp")  # noqa: S108
    inside = subprocess.run(
        ["git", "-C", str(parent), "rev-parse", "--git-dir"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        timeout=GIT_TIMEOUT,
    )
    if inside.returncode == 0:
        raise Stop(
            2, f"conduct: cannot run — TMPDIR {parent} lies inside a git repository"
        )
    try:
        return Path(tempfile.mkdtemp(prefix=prefix, dir=parent)).resolve()
    except OSError as error:
        raise Stop(2, f"conduct: cannot run — TMPDIR {parent}: {error}") from error


def _policy(
    trees: list[Path], home: Path, network: bool = False, tmp: Path | None = None
) -> mflib.platform.Policy:
    """Return the sandbox's policy: writes in `trees`, no secret read, no network.

    `network` leaves it open. Why: 0128-platform-port design D3.
    """
    return mflib.platform.Policy(
        writes=tuple(trees),
        denied=tuple(home / secret.removeprefix("~/") for secret in SECRETS),
        network=network,
        tmp=tmp,
    )


def _watch(
    group: int,
    timeout: float,
    grace: float,
    done: threading.Event,
    expired: threading.Event,
) -> None:
    """End `group` after `timeout` s: SIGTERM, then SIGKILL after `grace`.

    Return when `done` is set first. Once expired, wait for the group to empty or
    `grace` to pass, then SIGKILL. Why: 0114-faster-plan-check design D5.
    """
    if done.wait(max(timeout, 0)):
        return
    expired.set()
    # A group gone, or one this process may not signal, has nothing left to end.
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGTERM)
    end = time.monotonic() + grace
    while time.monotonic() < end:
        try:
            os.killpg(group, 0)
        except (ProcessLookupError, PermissionError):
            return
        time.sleep(0.02)
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(group, signal.SIGKILL)


def _ended(expired: threading.Event, watching: threading.Thread | None) -> bool:
    """Return whether the watch is done ending a group past its deadline."""
    return expired.is_set() and watching is not None and not watching.is_alive()


def _pipe_lines(
    stream: IO[bytes], ended: Callable[[], bool], grace: float
) -> Iterator[str]:
    """Yield `stream`'s lines as text; once `ended()`, read for `grace` s more at most.

    A child that left the group may hold the pipe. Why: 0150-debt-paydown-5 D13.
    """
    decoder = io.IncrementalNewlineDecoder(
        codecs.getincrementaldecoder("utf-8")(errors="replace"), translate=True
    )
    held, until = "", math.inf
    with selectors.DefaultSelector() as selector:
        selector.register(stream, selectors.EVENT_READ)
        while time.monotonic() < until:
            if until == math.inf and ended():
                until = time.monotonic() + grace
            if not selector.select(DRAIN_TICK):
                continue
            chunk = os.read(stream.fileno(), PIPE_CHUNK)
            if not chunk:
                break
            *lines, held = (held + decoder.decode(chunk)).split("\n")
            yield from (line + "\n" for line in lines)
    if tail := held + decoder.decode(b"", final=True):
        yield tail


def _no_sandbox() -> Stop:
    """Return the stop for a run whose OS sandbox does not stand, its why the port's.

    Why: 0131-linux-runner design D8.
    """
    return Stop(
        2, f"conduct: cannot run — no OS sandbox: {mflib.platform.no_sandbox()}"
    )


def sandboxed(
    argv: list[str],
    cwd: Path,
    trees: list[Path],
    out: TextIO | None = None,
    timeout: float | None = None,
    grace: float = 5.0,
    *,
    primary: Path | None = None,
) -> int:
    """Run `argv` in `cwd` under the host's OS sandbox and return its exit code.

    A `timeout` ends the group with 124, the read `grace` s on; `primary` is the run's.
    Why: 0107 D2, 0108 D6, 0111 D3, 0114 D5, 0146-cut-catches D1, 0150 D13.
    """
    if not mflib.platform.has_sandbox():
        raise _no_sandbox()
    root = primary or trees[0]
    minions = mflib.layout.run_dir(root)
    try:
        os.close(_folder_fd(root, *mflib.layout.run_parts(root)))
    except OSError as error:
        raise Stop(2, f"conduct: cannot run — run folder {minions}: {error}") from error
    tmp = _temp_folder("mf-sandbox-")
    env = {name: value for name, value in _operator_env().items() if name not in TOKENS}
    for pair in HOOKS_OFF:
        key, _, value = pair.partition("=")
        env[key] = value
    env["UV_OFFLINE"] = "1"
    env["UV_CACHE_DIR"] = str(minions / "uv-cache")
    for pair in (
        f"npm_config_cache={minions / 'npm-cache'}",
        *NPM_SETTINGS,
    ):
        key, _, value = pair.partition("=")
        env[key] = value
    env["TMPDIR"] = str(tmp)
    denied = False
    done, expired = threading.Event(), threading.Event()
    watching: threading.Thread | None = None
    policy = _policy(trees, Path.home(), tmp=tmp)
    try:
        with subprocess.Popen(
            [*mflib.platform.confine(policy), *argv],
            cwd=cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=timeout is not None,
        ) as process:
            if timeout is not None:
                watcher = (process.pid, timeout, grace, done, expired)
                watching = threading.Thread(target=_watch, args=watcher, daemon=True)
                watching.start()
            group_ended = functools.partial(_ended, expired, watching)
            stream = process.stdout
            for line in _pipe_lines(stream, group_ended, grace) if stream else ():
                print(line, end="", file=out or sys.stdout, flush=True)
                denied = denied or mflib.platform.refused(line)
            code = process.wait()
    finally:
        done.set()
        if watching is not None:
            watching.join()
        _remove_temp(tmp, out)
    if expired.is_set():
        print(
            f"sandboxed: timed out — killed after {timeout} s", file=out or sys.stderr
        )
        return 124
    if code != 0 and denied:
        print(
            "sandboxed: denied — the OS sandbox refused a call:"
            " writes stay in the trees, no network",
            file=out or sys.stderr,
        )
    return code if code >= 0 else 128 - code


def tools_for(station: str) -> tuple[str, ...]:
    """Return the tools a Claude worker of `station` starts with.

    e.g. "probe-codex" → ("Bash", "Read"); "converge-adversarial" → `WORKER_TOOLS`.
    Why: 0100-worker-diet design D1, C5.
    """
    if station.startswith("probe"):
        return STATION_TOOLS["probe"]
    return STATION_TOOLS.get(station, WORKER_TOOLS)


def _brief_refused(brief: Path, executor: str, remedy: str) -> str | None:
    """Return why a cutter may not be given `brief`, else None.

    Why: 0082-cut-station design D5.
    """
    try:
        regular = stat.S_ISREG(os.lstat(brief).st_mode)
        beside = os.listdir(brief.parent)
    except OSError:
        regular, beside = False, []
    if not regular:
        return f"the brief {brief} is a link or no file"
    if executor == "codex" and beside != [brief.name]:
        return (
            f"a Codex cutter writes its brief's whole folder, and {brief.parent} holds"
            f" more than the brief: {remedy}"
        )
    return None


def _run_dir(primary: Path) -> Path:
    """Return the run directory; stop with 1 at a part that is a link or no folder.

    A cutter is given it by name, and its parent is every other worker's to rename
    in. Why: 0082-cut-station design D5; 0169-factory-local design D4.
    """
    held = primary
    shown: list[str] = []
    for part in mflib.layout.run_parts(primary):
        held = held / part
        shown.append(part)
        try:
            folder = stat.S_ISDIR(os.lstat(held).st_mode)
        except OSError:
            folder = False
        if not folder:
            raise Stop(1, f"conduct: halt — {'/'.join(shown)} is a link or no folder")
    return held


def _runs_folder(primary: Path, command: str) -> None:
    """Make `_state_parts`' runs folder part by part; stop with 2 at a link or a file.

    Why: 0169-factory-local design D4, D5.
    """
    parts = (*_state_parts(primary), mflib.layout.RUNS)
    for at in range(1, len(parts) + 1):
        try:
            os.close(_folder_fd(primary, *parts[:at]))
        except OSError as error:
            raise Stop(
                2,
                f"{command}: cannot run — {'/'.join(parts)}: {error.strerror}:"
                f" a person settles what {'/'.join(parts[:at])} names",
            ) from None


def _unswapped(paths: list[Path]) -> None:
    """Stop with 1 at the first path that is a link, no folder or not its resolved path.

    A worker can swap a writable root between `reach` and a Codex spawn.
    Why: 0096-codex-ready design D7.
    """
    for path in paths:
        try:
            folder = stat.S_ISDIR(os.lstat(path).st_mode)
        except OSError:
            folder = False
        if not folder or path.resolve() != path:
            raise Stop(
                1,
                f"conduct: halt — the writable root {path} is a link or moved:"
                " a worker swapped it",
            )


def _gitdirs(common: Path) -> list[Path]:
    """Return each linked worktree's gitdir under `common`, sorted: folders, no link.

    Why: 0104-codex-limits design D6.
    """
    folder = common / "worktrees"
    try:
        if not stat.S_ISDIR(os.lstat(folder).st_mode):
            return []
        names = sorted(os.listdir(folder))
    except OSError:
        return []
    found: list[Path] = []
    for name in names:
        with contextlib.suppress(OSError):
            if stat.S_ISDIR(os.lstat(folder / name).st_mode):
                found.append(folder / name)
    return found


def _unset_pairs() -> list[str]:
    """Return `env`'s `-u` pairs: `VIRTUAL_ENV`, then each `UV_` and `PIP_` name.

    Why: 0150-debt-paydown-5 design D13. e.g. UV_PYTHON held → [..., "-u", "UV_PYTHON"]
    """
    names = sorted(n for n in os.environ if n.startswith(("UV_", "PIP_")))
    return [arg for name in ("VIRTUAL_ENV", *names) for arg in ("-u", name)]


def argv(
    executor: str,
    prompt: str,
    cwd: Path,
    model: str | None,
    effort: str | None,
    repo: Repo,
    lines: ShipLines | None = None,
    brief: Path | None = None,
    *,
    station: str | None = None,
) -> list[str]:
    """Return the worker's command line, the shell rules appended to the prompt.

    Why: 0082-cut-station design D5; 0100-worker-diet design D1–D4;
    a Codex worker's own `TMPDIR`, 0111-sandbox-tmp design D5.
    """
    prompt = f"{prompt}\n\n{SHELL_RULES}"
    if agent := os.environ.get("MF_SHIP_AGENT"):
        return [*shlex.split(agent), prompt]
    primary, common = repo
    emptied = "remove every other file from it, hidden ones too, then rejoin the cut"
    if brief is not None and (why := _brief_refused(brief, executor, emptied)):
        raise Stop(1, f"conduct: halt — {why}")
    trees = reach(primary) if brief is None else [cwd, _run_dir(primary)]
    edits = [] if brief is None else [brief]
    cache = f"UV_CACHE_DIR={mflib.layout.run_dir(primary) / 'uv-cache'}"
    npm = f"npm_config_cache={mflib.layout.run_dir(primary) / 'npm-cache'}"
    if executor == "claude":
        # A worker's `mktemp` lands inside its sandbox.
        # Why: 0084-ship-fixes-2 design D6.
        tmp = mflib.layout.run_dir(primary) / "tmp"
        tmp.mkdir(parents=True, exist_ok=True)
        scratch = f"TMPDIR={tmp}"
        tools, network = lines or ship_lines(primary)
        allowed, denied = allowlist(trees, tools)
        allowed += [f"Edit(/{path})" for path in edits]
        return [
            *("env", *_unset_pairs(), *HOOKS_OFF, cache, scratch),
            *(npm, *NPM_SETTINGS),
            *(("FORCE_PROMPT_CACHING_5M=1",) if station else ()),
            *("claude", "-p", prompt),
            *(("--model", model) if model else ()),
            *(("--effort", effort) if effort else ()),
            *("--output-format", "stream-json", "--verbose"),
            *(arg for tree in trees for arg in ("--add-dir", str(tree))),
            *(
                "--settings",
                worker_settings(primary, [*trees, *edits], common, network),
            ),
            # A worker can write the project's settings and `.mcp.json`, and each
            # runs at a start, outside the sandbox.
            # Why: 0052-security-hardening design D1.
            *("--setting-sources", "user"),
            # No MCP server starts, the operator's own included.
            # Why: 0076-context-cost design D2.
            *("--strict-mcp-config",),
            *("--exclude-dynamic-system-prompt-sections",),
            *(("--tools", ",".join(tools_for(station))) if station else ()),
            *("--allowedTools", *allowed, "--disallowedTools", *denied),
        ]
    # Why: 0050-codex-review design D5.
    if common and _common_dir(primary) != common:
        raise Stop(1, "conduct: halt — the primary's .git moved during the run")
    # Codex roots are folders: a cutter's holds its brief's.
    folders = [
        *([common, *_gitdirs(common)] if common else []),
        *trees,
        *(path.parent for path in edits),
    ]
    _unswapped([*folders, cwd])
    # The worker's own temp folder; zsh makes a here-document's file under `TMPPREFIX`.
    # Why: 0111-sandbox-tmp design D5.
    temp = _temp_folder("mf-codex-")
    roots = [*(str(folder) for folder in folders), str(temp)]
    # Why: 0050-codex-review design D4.
    system = "/usr/bin:/bin:/usr/sbin:/sbin"
    path = f"PATH={system}:{os.environ.get('PATH', '')}"
    own = (f"TMPDIR={temp}", f"TMPPREFIX={temp}/zsh")
    env = (
        "env",
        *_unset_pairs(),
        *HOOKS_OFF,
        cache,
        *own,
        path,
        npm,
        *NPM_SETTINGS,
    )
    return [
        *env,
        *("codex", "exec"),
        *(("-m", model) if model else ()),
        *(("-c", f"model_reasoning_effort={effort}") if effort else ()),
        *("-s", "workspace-write"),
        # The operator's Codex config sets nothing, and the log is one event a line.
        # Why: 0096-codex-ready design D1.
        *("--ignore-user-config", "--json"),
        *("-c", "allow_login_shell=false"),
        *("-c", f"sandbox_workspace_write.writable_roots={json.dumps(roots)}"),
        # The temp folder is a root by its name in `roots` alone: Codex's own root of
        # `TMPDIR`, links resolved, stays off. Why: D51; 0111-sandbox-tmp design D5.
        *("-c", "sandbox_workspace_write.exclude_tmpdir_env_var=true"),
        # No `/tmp` root; a Claude worker's own temp folder can still hold a forged
        # entry's folder, which Known gaps names. Why: 0096-codex-ready design D7.
        *("-c", "sandbox_workspace_write.exclude_slash_tmp=true"),
        *("-c", "sandbox_workspace_write.network_access=false"),
        # A worker can write a tree's `.codex/`, and an untrusted tree's starts nothing.
        # Why: 0053-sandbox-patch design D6.
        *codex_trust([cwd, *trees], "untrusted"),
        *("-C", str(cwd), prompt),
    ]


def _remove_temp(folder: Path, err: TextIO | None = None) -> None:
    """Remove `folder`, unlocking what a worker left unreadable; say so if it stays.

    Why: 0111-sandbox-tmp design D3; 0119-debt-paydown-3b design D6.
    """
    seen: set[str] = set()

    def unlock(_function: object, path: str, error: BaseException) -> None:
        if isinstance(error, PermissionError) and not os.path.islink(path):
            seen.add(path)
            os.chmod(path, 0o700)
            if os.fspath(path) != os.fspath(folder):
                os.chmod(os.path.dirname(path), 0o700)

    previous: set[str] | None = None
    while os.path.lexists(folder) and seen != previous:
        previous = set(seen)
        shutil.rmtree(folder, onexc=unlock)
    if os.path.lexists(folder):
        print(f"conduct: could not remove {folder}", file=err or sys.stderr)


def _temp_of(command: list[str]) -> Path | None:
    """Return the folder `argv` made for a Codex `command`, else None.

    Why: 0111-sandbox-tmp design D6.
    """
    for element in command:
        name, _, value = element.partition("=")
        if name == "TMPDIR" and Path(value).name.startswith("mf-codex-"):
            return Path(value)
    return None


def _temp_gone(command: list[str]) -> None:
    """Remove the folder `_temp_of` names; a link is left, its target untouched."""
    if folder := _temp_of(command):
        _remove_temp(folder)


def codex_trust(paths: list[Path], level: str) -> list[str]:
    """Return the `-c` that sets each path's Codex trust, as one `projects` table.

    e.g. `[/r], "untrusted"` → `["-c", 'projects={"/r"={trust_level="untrusted"}}']`.
    Why: 0053-sandbox-patch design D6.
    """
    keys = dict.fromkeys(str(path.resolve()) for path in paths)
    table = ",".join(
        f"{json.dumps(key)}={{trust_level={json.dumps(level)}}}" for key in keys
    )
    return ["-c", f"projects={{{table}}}"]


def _free_log(root: Path, parts: tuple[str, ...], name: str) -> tuple[Path, int]:
    """Return the first free of `<name>.log`, `<name>-2.log`, … in `root`'s `parts`.

    Why: 0077-run-metrics design D2; 0071-ship-fixes design D8;
    0080-minions-layout design D3, D6.
    """
    folder = root.joinpath(*parts)
    fd = _folder_fd(root, *parts)
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW
    n = 1
    try:
        while True:
            log = f"{name}.log" if n == 1 else f"{name}-{n}.log"
            try:
                return folder / log, os.open(log, flags, 0o666, dir_fd=fd)
            except FileExistsError:
                n += 1
    finally:
        os.close(fd)


def work(
    command: list[str],
    cwd: Path,
    out: Path | int,
    claim: Path | None,
    timeout: float | None = None,
) -> tuple[int, bool]:
    """Run one worker in its own process group, output to `out`, held in `claim`.

    `out` is a path, or a descriptor it closes. Return its exit code and whether its
    `timeout`, else `TIMEOUT`, killed it. Why: 0104-codex-limits design D3.
    """
    limit = TIMEOUT if timeout is None else timeout
    if isinstance(out, Path):
        out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w") as sink:
        try:
            worker = subprocess.Popen(
                command,
                cwd=cwd,
                stdin=subprocess.DEVNULL,
                stdout=sink,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
        except FileNotFoundError:
            raise Stop(2, f"conduct: cannot run — {command[0]} is missing") from None
        group = None
        if claim:
            try:
                start = mflib.platform.process(worker.pid, "lstart")
                group = mflib.claim.enter(claim, worker.pid, start)
            except (mflib.claim.Refused, mflib.statefile.WriteFailed, OSError) as error:
                # why: the worker started before its entry, so no `stop` reaches it;
                # 0140-run-log design D9 and its converge card S4
                with contextlib.suppress(ProcessLookupError):
                    os.killpg(worker.pid, signal.SIGKILL)
                worker.wait()
                raise _unentered(claim, error) from None
        try:
            try:
                return worker.wait(timeout=limit), False
            except subprocess.TimeoutExpired:
                os.killpg(worker.pid, signal.SIGKILL)
                return worker.wait(), True
            finally:
                if group:
                    mflib.claim.leave(group)
        except mflib.claim.Refused as refused:
            raise _refused(refused) from None


def _text(content: object) -> str:
    """Return a tool result's text, from a string or a list of text blocks."""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            str(block.get("text", "")) for block in content if isinstance(block, dict)
        )
    return ""


def _call(block: dict[str, object]) -> str:
    """Return a tool use as `Name(argument)`.

    e.g. a Bash use of `rm -rf build` → "Bash(rm -rf build)"
    """
    given = block.get("input")
    fields = given if isinstance(given, dict) else {}
    argument = next(
        (
            str(fields[key])
            for key in ("command", "file_path", "pattern")
            if key in fields
        ),
        "",
    )
    return f"{block.get('name')}({argument})"


def _item(event: object, *kinds: str) -> dict[str, object]:
    """Return a Codex event's item when the event is one of `kinds`, else {}."""
    if not isinstance(event, dict) or event.get("type") not in kinds:
        return {}
    item = event.get("item")
    return item if isinstance(item, dict) else {}


def _codex_denied(item: dict[str, object]) -> str | None:
    """Return a Codex command the sandbox refused as `Bash(<command>)`, else None.

    Why: 0096-codex-ready design D3.
    """
    code = item.get("exit_code")
    if (
        item.get("type") == "command_execution"
        and isinstance(code, int)
        and code != 0
        and mflib.platform.refused(str(item.get("aggregated_output")))
    ):
        return f"Bash({item.get('command')})"
    return None


def denials(log: Path) -> list[str]:
    """Return each tool use a worker's stream-json or Codex JSON log shows denied."""
    uses: dict[str, str] = {}
    found: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if not (
                mflib.platform.refused(line)
                or any(key in line for key in ('"tool_use"', '"is_error"'))
            ):
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if denied := _codex_denied(_item(event, "item.completed")):
                found.append(denied)
                continue
            for block in _blocks(event):
                if block.get("type") == "tool_use":
                    uses[str(block.get("id"))] = _call(block)
                elif block.get("type") == "tool_result" and block.get("is_error"):
                    text = _text(block.get("content"))
                    if any(denial in text for denial in DENIALS):
                        use = uses.get(str(block.get("tool_use_id")))
                        found.append(use or text.strip())
    return found


def _blocks(event: object) -> list[dict[str, object]]:
    """Return a Claude event's message content blocks; any other event's, none."""
    message = event.get("message") if isinstance(event, dict) else None
    content = message.get("content") if isinstance(message, dict) else None
    listed = content if isinstance(content, list) else []
    return [block for block in listed if isinstance(block, dict)]


def lacked(log: Path) -> list[str]:
    """Return each tool a worker's log asked for and its station lacks.

    A result whose use the log lacks is named by its text. Why: 0100-worker-diet
    design D5.
    """
    names: dict[str, str] = {}
    found: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"tool_use"' not in line and MISSING not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            for block in _blocks(event):
                if block.get("type") == "tool_use":
                    names[str(block.get("id"))] = str(block.get("name"))
                elif block.get("type") == "tool_result" and block.get("is_error"):
                    text = _text(block.get("content"))
                    if (
                        text.removeprefix("<tool_use_error>")
                        .lstrip()
                        .startswith(MISSING)
                    ):
                        name = names.get(str(block.get("tool_use_id")))
                        found.append(name or text.strip())
    return found


def first_turn(log: Path) -> int | None:
    """Return the context a worker's first turn read: its input and cache tokens.

    Why: 0100-worker-diet design D6.
    """
    kinds = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")
    codex = None
    with log.open(errors="replace") as lines:
        for line in lines:
            try:
                event = json.loads(line) if '"usage"' in line else None
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            message = event.get("message")
            usage = message.get("usage") if isinstance(message, dict) else None
            if event.get("type") == "assistant" and isinstance(usage, dict):
                return sum(_count(usage.get(kind)) for kind in kinds)
            usage = event.get("usage")
            if isinstance(usage, dict) and event.get("type") == "turn.completed":
                codex = _count(usage.get("input_tokens")) if codex is None else codex
    return codex


def _count(value: object) -> int:
    """Return a usage count, 0 when it is no whole number."""
    return value if isinstance(value, int) else 0


def _codex_limit(event: dict[str, object]) -> str | None:
    """Return a Codex failed turn's or error's message naming a usage limit, else None.

    Why: 0096-codex-ready design D4.
    """
    error = event.get("error")
    message = {
        "turn.failed": error.get("message") if isinstance(error, dict) else None,
        "error": event.get("message"),
    }.get(str(event.get("type")))
    if isinstance(message, str) and mflib.halts.holds(
        mflib.halts.LIMIT, message.lower()
    ):
        return message
    return None


def usage_limit(log: Path) -> str:
    """Return the stop text of a usage limit and its reset, or "" for any other exit.

    e.g. a `result` event with `api_error_status: 429`, its text naming `resets 5:50pm`;
    a Codex `turn.failed` whose message says `Try again at 5:50 PM.` → `resets 5:50 PM`
    """
    with log.open(errors="replace") as lines:
        for line in lines:
            limited = mflib.halts.holds(mflib.halts.LIMIT, line.lower())
            if '"api_error_status"' not in line and not limited:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and (message := _codex_limit(event)):
                resets = re.search(r"try again (?:at|in) ([^.]+)", message, re.I)
                named = f" · resets {resets[1].strip()}" if resets else ""
                return mflib.halts.stopped(mflib.halts.LIMITED, named)
            if (
                isinstance(event, dict)
                and event.get("type") == "result"
                and event.get("is_error")
                and event.get("api_error_status") == 429
            ):
                resets = re.search(r"resets (.+)", str(event.get("result")))
                named = f" · resets {resets[1]}" if resets else ""
                return mflib.halts.stopped(mflib.halts.LIMITED, named)
    return ""


class Window(NamedTuple):
    """A Codex rate-limit window: the share used and the epoch second it resets."""

    used: float
    resets: float


def _thread_id(log: Path) -> str | None:
    """Return the first `thread.started` event's `thread_id`, or None if not a token.

    The log is worker-written: the pattern keeps a glob out of `_rollout`.
    e.g. `{"type": "thread.started", "thread_id": "019a-b"}` → `019a-b`
    """
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"thread.started"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if isinstance(event, dict) and event.get("type") == "thread.started":
                thread = event.get("thread_id")
                if isinstance(thread, str) and re.fullmatch(r"[0-9A-Za-z-]+", thread):
                    return thread
                return None
    return None


def _rollout(thread: str | None) -> Path | None:
    """Return the Codex rollout file `thread` names, or the newest one for None.

    e.g. `rollout-2026-11-08T10-00-00-<thread>.jsonl` under `sessions/YYYY/MM/DD/`
    """
    pattern = (
        "*/*/*/rollout-*.jsonl" if thread is None else f"*/*/*/rollout-*-{thread}.jsonl"
    )
    files = [
        path
        for path in (mflib.layout.codex_home() / "sessions").glob(pattern)
        if path.is_file() and not path.is_symlink()
    ]
    return max(files, key=os.path.getmtime, default=None)


def _number(value: object) -> float | None:
    """Return `value` as a float when it is a number, else None; a bool is no number."""
    if isinstance(value, int | float) and not isinstance(value, bool):
        return float(value)
    return None


def _windows(rollout: Path | None) -> dict[str, Window]:
    """Return the `primary` and `secondary` windows of a rollout's last `token_count`.

    A window whose `used_percent` or `resets_at` is no number is left out; a missing or
    unreadable rollout gives `{}`.
    """
    if rollout is None:
        return {}
    limits: dict[str, object] = {}
    try:
        with rollout.open(errors="replace") as lines:
            for line in lines:
                if '"token_count"' not in line:
                    continue
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                payload = event.get("payload") if isinstance(event, dict) else None
                if isinstance(payload, dict) and payload.get("type") == "token_count":
                    rates = payload.get("rate_limits")
                    limits = rates if isinstance(rates, dict) else limits
    except OSError:
        return {}
    windows: dict[str, Window] = {}
    for name in ("primary", "secondary"):
        rate = limits.get(name)
        if not isinstance(rate, dict):
            continue
        used, resets = _number(rate.get("used_percent")), _number(rate.get("resets_at"))
        if used is not None and resets is not None:
            windows[name] = Window(used, resets)
    return windows


def _next_clock(text: str, now: float) -> float | None:
    """Return the epoch of the next local time `text` names after `now`, or None.

    e.g. `5:50 PM` at 10:00 → today 17:50; at 18:00 → tomorrow 17:50
    """
    try:
        clock = time.strptime(text.strip(), "%I:%M %p")
    except ValueError:
        return None
    today = time.localtime(now)
    day = (*today[:3], clock.tm_hour, clock.tm_min, 0, 0, 0, -1)
    ahead = time.mktime(day)
    if ahead > now:
        return ahead
    return time.mktime((*today[:2], today.tm_mday + 1, *day[3:]))


def _reset_at(log: Path, now: float) -> float:
    """Return the epoch second a Codex limit lifts: the rollout, the text, else never.

    The rollout is the one the log's `thread_id` names; its latest window at 100%, else
    its most used, gives the reset. The log's `try again at` time is the fallback.
    """
    windows = _windows(_rollout(_thread_id(log)))
    if windows:
        full = [window.resets for window in windows.values() if window.used >= 100]
        return max(full) if full else max(windows.values(), key=lambda w: w.used).resets
    named = re.search(r"resets (.+)$", usage_limit(log))
    clock = _next_clock(named[1], now) if named else None
    return math.inf if clock is None else clock


def _headroom(now: float) -> tuple[float, str] | None:
    """Return the reset and name of the latest-resetting spent window, else None.

    A window is spent at `HEADROOM` or more with its reset ahead.
    """
    spent = [
        (window.resets, WINDOWS[name])
        for name, window in _windows(_rollout(None)).items()
        if name in WINDOWS and window.used >= HEADROOM and window.resets > now
    ]
    return max(spent, default=None)


def tokens_of(log: Path) -> int | None:
    """Return a worker log's tokens, or None when it holds no usage.

    Why: 0104-codex-limits design D5.
    """
    codex: int | None = None
    claude: int | None = None
    kinds = ("inputTokens", "outputTokens", "cacheReadInputTokens")
    kinds += ("cacheCreationInputTokens",)
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"turn.completed"' not in line and '"modelUsage"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict):
                continue
            usage = event.get("usage")
            if event.get("type") == "turn.completed" and isinstance(usage, dict):
                turn = _count(usage.get("input_tokens")) + _count(
                    usage.get("output_tokens")
                )
                codex = (codex or 0) + turn
            models = event.get("modelUsage")
            if event.get("type") == "result" and isinstance(models, dict):
                claude = sum(
                    _count(model.get(kind))
                    for model in models.values()
                    if isinstance(model, dict)
                    for kind in kinds
                )
    return codex if codex is not None else claude


def cost_of(log: Path) -> float:
    """Return the last `total_cost_usd` of a `result` event in a worker's log, else 0.

    A Codex log holds none. Why: 0182-cloud-line design D29.
    """
    cost = 0.0
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"total_cost_usd"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if not isinstance(event, dict) or event.get("type") != "result":
                continue
            value = event.get("total_cost_usd")
            # By comparison, as `math.isfinite` raises on an integer past a float.
            if (
                isinstance(value, int | float)
                and not isinstance(value, bool)
                and 0 <= value < math.inf
            ):
                with contextlib.suppress(OverflowError):
                    cost = float(value)
    return cost


def _stamp(folder: Path, name: str, model: str | None, tokens: int | None) -> None:
    """Set a findings file's `model:` and `tokens:`, following no link; else leave it.

    A file that is no regular file, or has no frontmatter, is left as it is.
    Why: 0104-codex-limits design D5; 0138-findings design D12.
    """
    mflib.findings.stamp(folder, name, model, tokens)


def _quota(log: Path, before: dict[str, Window]) -> None:
    """Append a Codex log's `mf.quota` line: the shares its windows moved.

    Why: 0104-codex-limits design D5.
    """
    thread = _thread_id(log)
    after = {} if thread is None else _windows(_rollout(thread))
    if not after:
        return
    shares: dict[str, float] = {}
    for name, key in (("primary", "five_hour"), ("secondary", "weekly")):
        if (end := after.get(name)) is None:
            continue
        start = before.get(name)
        used = (
            end.used - start.used if start and start.resets == end.resets else end.used
        )
        shares[key] = round(max(used, 0.0), 1)
    with contextlib.suppress(OSError):
        fd = os.open(log, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
        with os.fdopen(fd, "w") as handle:
            handle.write(json.dumps({"type": "mf.quota", **shares}) + "\n")


def _until(reset: float) -> str:
    """Return a limit's reset as local `%Y-%m-%d %H:%M`, or what `inf` says.

    e.g. 1794153000.0 → `2026-11-08 17:50`; `math.inf` → `a reset it did not name`
    """
    if reset == math.inf:
        return "a reset it did not name"
    return time.strftime("%Y-%m-%d %H:%M", time.localtime(reset))


def mcp_started(executor: str, log: Path) -> str | None:
    """Return why a worker's start fails the probe, or None when no MCP server started.

    Why: D51; 0096-codex-ready design D3.
    """
    names: list[str] = []
    with log.open(errors="replace") as lines:
        for line in lines:
            if '"mcp_servers"' not in line and '"mcp_tool_call"' not in line:
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            item = _item(event, "item.started", "item.completed")
            if item.get("type") == "mcp_tool_call":
                names.append(str(item.get("server")))
                continue
            if not isinstance(event, dict) or event.get("subtype") != "init":
                continue
            servers = event.get("mcp_servers")
            for server in servers if isinstance(servers, list) else [servers]:
                name = server.get("name") if isinstance(server, dict) else server
                names.append(str(name))
    shown = ", ".join(dict.fromkeys(names))
    return f"{executor} started an MCP server: {shown}" if names else None


def _executor_missing(executor: str) -> bool:
    """Return whether neither `MF_SHIP_AGENT` nor the executor's CLI is there."""
    return not os.environ.get("MF_SHIP_AGENT") and shutil.which(executor) is None


def _hold_awake(pid: int) -> str:
    """Hold the machine awake until `pid` exits; return the `start` line's field.

    e.g. `awake: held`. Why: 0069-caffeinate design D1.
    """
    if not mflib.platform.has_hold():
        return f"awake: not held — {mflib.platform.no_hold()}"
    mflib.platform.hold_awake(pid)
    return "awake: held"


def _started(pid: int) -> str:
    """Return the start time of `pid`, above 1, or "" when it is gone.

    A failed `ps` is not a dead process: one still running stops with 2.
    """
    if started := mflib.platform.process(pid, "lstart"):
        return started
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, OverflowError):
        return ""
    except PermissionError:
        pass
    raise Stop(2, f"conduct: cannot run — ps cannot read pid {pid}, which is running")


def _conductor(active: Path) -> int | None:
    """Return the claim's pid while it keeps the claim's start time, else None.

    After a reboot the number can name any process, and a worker can write the claim:
    to `kill`, 0 is the caller's group and -1 every process the operator owns.
    """
    try:
        claimed = mflib.claim.conductor(active)
    except mflib.claim.Refused as refused:
        raise _refused(refused) from None
    except OSError as error:
        # why: `status`, `grant`, `wait` and the viewer word a `Stop` alone;
        # 0140-run-log's converge card S5
        raise Stop(
            2,
            f"conduct: cannot run — .minions/runs/{active.name} cannot be read:"
            f" {error.strerror or error}",
        ) from None
    if claimed is None:
        return None
    pid, held = claimed
    return pid if pid > 1 and held and held == _started(pid) else None


def _claim(active: Path) -> str:
    """Return `none`, `live` or `stale`: stale names no conductor still running."""
    if not mflib.claim.present(active):
        return "none"
    return "stale" if _conductor(active) is None else "live"


def _clear(active: Path) -> None:
    """Kill the stale claim's worker groups, then remove it."""
    try:
        groups = mflib.claim.groups(active)
    except mflib.claim.Refused as refused:
        raise _refused(refused) from None
    foreign = []
    for group, held in groups:
        # A worker can write the claim, and group 0 is this process's own.
        if group <= 1 or not held or held != _started(group):
            continue
        leader = mflib.platform.process(group, "comm")
        if not any(executor in leader for executor in EXECUTORS):
            foreign.append(f"{group} ({leader})")
            continue
        try:
            os.killpg(group, signal.SIGKILL)
        except ProcessLookupError:
            continue
        except (OSError, OverflowError) as error:
            raise Stop(
                2,
                f"conduct: cannot clear the claim — worker group {group}"
                f" survives: {error}",
            ) from None
    if foreign:
        raise Stop(
            2,
            f"conduct: cannot clear the claim — worker group {', '.join(foreign)}"
            " names no executor: read it, then kill it or remove its entry in"
            " .minions/runs/active",
        )
    try:
        mflib.claim.remove(active)
    except mflib.claim.Refused as refused:
        raise _refused(refused) from None


def _pin() -> dict[str, Any]:
    """Return `pin.py`'s namespace: the links and the quiet move."""
    return runpy.run_path(str(PIN))


def _record_repo(primary: Path) -> None:
    """Add the primary to the home folder's list of repos a run started in, once.

    The review metrics read it; no worker writes there. A home folder that refuses
    it records nothing. Why: 0100-worker-diet design C1, D12.
    """
    mflib.kept.record_repo(primary)


def _unlinked(executor: str) -> None:
    """Stop with 2 when a skill beside this one is not linked where `executor` looks.

    Every `mf-*` link on both hosts must point into the tree beside this one. A fake
    worker loads no skill. Why: 0068-pinned-release design D5.
    """
    if os.environ.get("MF_SHIP_AGENT"):
        return
    here = Path(__file__).resolve().parents[1].parent
    linked = mflib.layout.skills_dir(executor)
    for skill in sorted(here.glob("mf-*")):
        if skill.is_dir() and not (linked / skill.name).exists():
            raise Stop(
                2, f"run: cannot run — {skill.name} is not linked; make install-skills"
            )
    trees = _pin()["trees"]().items()
    if astray := [link for tree, links in trees if tree != here for link in links]:
        raise Stop(
            2,
            "run: cannot run — the mf-* links point into more than one tree:"
            f" {', '.join(astray)}; make install-skills",
        )


def _hide_marks(common: Path) -> None:
    """Append to `info/exclude` each of the port's marks no line of it equals.

    A link at `info` or `exclude` stops the run with 2.
    Why: 0131-linux-runner design D2.
    """
    marks = mflib.platform.marks()
    if not marks:
        return
    flags = os.O_RDWR | os.O_CREAT | os.O_NOFOLLOW
    try:
        fd = _folder_fd(common, "info")
        try:
            file = os.open("exclude", flags, 0o644, dir_fd=fd)
        finally:
            os.close(fd)
        with os.fdopen(file, "r+", encoding="utf-8", errors="replace") as exclude:
            text = exclude.read()
            lines = text.splitlines()
            missing = "".join(f"{mark}\n" for mark in marks if mark not in lines)
            lead = "\n" if text and not text.endswith("\n") else ""
            if missing:
                exclude.write(lead + missing)
    except OSError as error:
        raise Stop(2, f"run: cannot run — .git/info/exclude: {error}") from None


def preconditions(cwd: Path, executor: str) -> Path:
    """Return the primary checkout once every run precondition holds; else exit 2."""
    top = _maybe(cwd, "rev-parse", "--show-toplevel")
    common = _common_dir(cwd)
    primary = None if common is None else mflib.layout.primary_of(common)
    # Why: 0050-codex-review design D5.
    if (
        top is None
        or common is None
        or primary is None
        or Path(top.strip()).resolve() != primary
        or not cwd.resolve().is_relative_to(primary)
    ):
        raise Stop(2, "run: cannot run — the cwd is not the primary checkout")
    default = default_branch(primary)
    if (branch := _git(primary, "branch", "--show-current").strip()) != default:
        raise Stop(2, f"run: cannot run — on {branch or 'no branch'}, not {default}")
    _hide_marks(common)
    # A held key halts at `push_left`, in the run's log, before any `git status`.
    if not _config_held(primary) and _dirty(primary):
        raise Stop(2, "run: cannot run — the primary's tree is not clean")
    if not _agents_values(primary, "Worktrees"):
        raise Stop(2, "run: cannot run — AGENTS.md declares no **Worktrees:**")
    if _executor_missing(executor):
        raise Stop(2, f"run: cannot run — {executor} is not on PATH")
    if shutil.which(SCANNER) is None:
        raise Stop(2, f"run: cannot run — {SCANNER} is not on PATH")
    _unlinked(executor)
    if _claim(_state_claim(primary)) == "live":
        raise Stop(2, "run: cannot run — a run is live: .minions/runs/active exists")
    return primary


@dataclass(frozen=True)
class Checked:
    """What one converge checker did: its exit, the models it ran on, its tokens.

    `limit` is the usage limit or the refusal that ended it, else ""; `fallback` is
    True for a limit, `CODEX_FAILED` for a failure. Why: 0108 D4; 0145-halts-alone D4.
    """

    code: int
    killed: bool
    models: tuple[str, str | None, str | None]
    limit: str
    fallback: bool | str
    tokens: int | None


class Run:
    """One ship run: the probe, then every open version to the default branch."""

    def __init__(self, primary: Path, executor: str) -> None:
        """Load `integrate.py` and `converge.py`, and open the run log.

        The run log is in the primary's run directory. Why: 0108-converge-script
        design D1.
        """
        integrate = runpy.run_path(str(INTEGRATE))
        self.converge = runpy.run_path(str(CONVERGE))["converge"]
        self.delta = integrate["delta"]
        self.unreleased = integrate["unreleased"]
        self.rules = {
            "CHANGELOG.md": integrate["changelog"],
            DECISIONS: integrate["decisions"],
        }
        self.git_state = _git_state(primary)
        self.pushes = (_kept_origin(primary) or _urls(primary))[1]
        self.primary = primary
        self.repo = _repo(primary)
        self.worktrees = primary / (_agents_values(primary, "Worktrees") or [""])[0]
        self.executor = executor
        self.runs = mflib.layout.runs_dir(primary)
        # Where each worker's group is held; a converge by hand holds none.
        self.claim: Path | None = mflib.layout.claim_file(primary)
        self.queue = mflib.layout.queue_dir(primary)
        # The queued cuts the run read; None until `ship` reads the queue.
        self.seen: set[str] | None = None
        # The most versions at a station a queued cut waits for; None for no cap.
        # Why: 0129-queue-cap design D1.
        self.cap: int | None = None
        # Whether this machine pushes tags. Why: 0132-cloud-run design D1.
        self.tags: bool = True
        # Whether this machine pushes its run log, and the lock its pushes take.
        # Why: 0182-cloud-line design D24, D28.
        self.log_push: bool = False
        self.log_lock = threading.Lock()
        # The run's cap in dollars, None for none; what its workers spent; whether the
        # cap has halted the run. Why: 0182-cloud-line design D29, D30.
        self.budget: float | None = None
        self.spent = 0.0
        self.tripped = False
        # Whether `push_left` reads at the run's start. Why: 0132-cloud-run design D3.
        self.fresh: bool = False
        # Whether the log said a checker on a missing Codex runs on Claude.
        # Why: 0132-cloud-run design D5.
        self.codex_said: bool = False
        # Each queued cut that waits for room, with its reason.
        self.waiting: dict[str, str] = {}
        # The upgrade step's start-line part and its origin read's notes.
        # Why: 0169-factory-local design D6.
        self.upgrade = ""
        self.upgrade_notes: list[str] = []
        _runs_folder(primary, "run")
        self.log = mflib.runlog.RunLog(self.runs, time.strftime(STAMP))
        self.halts: list[tuple[str, str]] = []
        self.blocked: list[str] = []
        self.unblocked: set[tuple[str, threading.Thread]] = set()
        self.released: list[str] = []
        self.offline = False
        self.plan: dict[tuple[str, str], tuple[str, str | None, str | None]] = {}
        self.planned: set[str] = set()
        self.probed: set[str] = set()
        self.refused: dict[str, str] = {}
        # The versions whose Codex checker probe failed: their checkers run on Claude.
        # Why: 0145-halts-alone design D5.
        self.codex_off: set[str] = set()
        self.limited: dict[str, float] = {}
        self.rescues: dict[str, list[str]] = {}
        self.answered: dict[str, str] = {}
        self.reruns: set[str] = set()
        self.skips: set[str] = set()
        self.decides: set[str] = set()
        self.shadowed: set[str] = set()
        # Each version's skipped converge stations as the plan read them, and the
        # versions whose skipped converge the log says. Why: 0105-converge-switches
        # design D2.
        self.skipped: dict[str, frozenset[str]] = {}
        self.skip_logged: set[str] = set()
        self.decided: list[str] = []
        self.supervisions: dict[str, list[str]] = {}
        # Each settle `_settled` took, by change: the tree integrate must commit.
        self.settled: dict[str, str] = {}
        self.supervisor_decided: list[str] = []
        self.replanned: list[str] = []
        self.diagnosed: set[str] = set()
        # Each halted version's stage, why and `HEAD` on disk at its halt, and a
        # change from it the re-check read once. Why: 0085-self-healing-ship design D6.
        self.seen_halts: dict[str, tuple[str, str, str] | None] = {}
        self.candidates: dict[str, tuple[str, str, str]] = {}
        # The versions whose rejoin a running rescue holds, logged once each.
        # Why: 0119-debt-paydown-3b design D13.
        self.kept: set[str] = set()
        self.capped: set[str] = set()
        # The versions whose red gate after the last phase got its repair worker.
        # Why: 0144-gate-outside design D4.
        self.repaired: set[str] = set()
        # Each version's lost races in a row. Why: 0179-shared-main design D5.
        self.races: dict[str, int] = {}
        # The change whose release a push of `advance` is making, else None.
        self.racing: str | None = None
        self.grants_auto: dict[str, bool] = {}
        self.outs: dict[tuple[str, str], Path] = {}
        self.lines = ShipLines([], [])
        self.guard = threading.Lock()
        self.merging = threading.Lock()
        self.probing = threading.Lock()
        # Notified when a version's thread reads its stage past the build, and when
        # it ends. Why: 0099-stacked-builds design D1.
        self.built = threading.Condition()
        # The changes whose `take` has returned.
        self.ended: set[str] = set()

    def halt(self, who: str, reason: str) -> None:
        """Record and log a halt; its version starts only its rescue and supervisor.

        Why: 0085-self-healing-ship design D6;
        0089-supervisor design D1.
        """
        seen = None if who == "run" else self.on_disk(who)
        with self.guard:
            self.halts.append((who, reason))
            if who != "run":
                self.seen_halts[who] = seen
        cause = mflib.runlog.cause_suffix(cause_of(who, reason))
        self.log.event(who, "halt", f"{reason}{cause}")

    def push_log(self, who: str, event: str) -> None:
        """Push the run log to origin's `mf/log` after a `PUSHED` event; halt nothing.

        A push held or failed writes the event `log` of `run`; `who` is the hook's.
        Why: 0182-cloud-line design D25, D27, D28.
        """
        if event not in mflib.runlog.PUSHED or self.offline:
            return
        try:
            if (url := _read_url(self.primary, first_read=False)) is None:
                return
            with self.log_lock:
                files = {
                    f"runs/{self.log.path.name}": mflib.statefile.read(self.log.path)
                }
                message = f"log: {self.log.stamp} · {event}"
                detail = _push_branch(self.primary, url, files, {}, message)
        except (Stop, OSError) as error:
            detail = f"failed · {error}"
        if detail is not None:
            with contextlib.suppress(OSError):
                self.log.event("run", "log", detail)

    def logged(self, change: str, event: str, detail: str) -> None:
        """Write one run-log line for `change`.

        Why: 0148-run-fields design D4.
        """
        self.log.event(change, event, detail)

    def on_disk(self, change: str) -> tuple[str, str, str] | None:
        """Return a version's stage, why and `HEAD` on disk; None when a read raises."""
        try:
            version = find_version(self.primary, change)
            if version is None or version.tree is None:
                return None
            stage, why = stage_of(self.primary, version, self.skips_of(version.change))
            return stage, why, _git(version.tree, "rev-parse", "HEAD").strip()
        # why: a read of the disk may fail any way; None says the version is unread.
        except Exception:  # noqa: BLE001
            return None

    def block(self, change: str, dependency: str) -> None:
        """Record and log a block; `change` starts no worker."""
        with self.guard:
            self.blocked.append(change)
        self.log.event(change, "blocked", f"by {dependency}")

    def stopped(self, change: str) -> bool:
        """Return whether a halt names `change` or the run."""
        with self.guard:
            return any(who in ("run", change) for who, _ in self.halts)

    def limit(self, executor: str, log: Path) -> None:
        """Record an executor's limit from the log of the worker it stopped, and log it.

        Why: 0104-codex-limits design D2.
        """
        reset = _reset_at(log, time.time())
        with self.guard:
            self.limited[executor] = reset
        self.log.event("run", "limited", f"{executor} limited until {_until(reset)}")

    def limited_until(self, executor: str) -> float | None:
        """Return an executor's reset while it is ahead; a passed one is dropped."""
        with self.guard:
            reset = self.limited.get(executor)
            if reset is not None and reset <= time.time():
                del self.limited[executor]
                return None
            return reset

    def limited_reason(self, executor: str) -> str:
        """Return why a station on a limited executor halts.

        e.g. `probe-codex — codex limited until 2026-11-08 17:50`
        """
        station = "probe" if executor == self.executor else f"probe-{executor}"
        with self.guard:
            reset = self.limited.get(executor, math.inf)
        return f"{station} — {executor} limited until {_until(reset)}"

    def on_stations(self, change: str, stage: str | None = None) -> list[str]:
        """Return the executors of a version's planned stations, its checkers' left out.

        A skipped station names none; a `stage` leaves out those behind it, and
        `rescue` and `supervise`. Why: 0104-codex-limits D2; 0117-codex-converge D8.
        """
        left = {*WORKERS[:2], *self.skipped.get(change, frozenset())}
        if stage is not None:
            left |= {*PAST.get(stage, ()), "rescue", "supervise"}
        stations = (station for station in PLANNED if station not in left)
        named = (
            models[0]
            for station in stations
            if (models := self.plan.get((change, station)))
        )
        return list(dict.fromkeys(named))

    def hold_limited(
        self,
        changes: list[str],
        cuts: list[str],
        stages: dict[str, str] | None = None,
    ) -> set[str]:
        """Halt what has a station on a limited executor; return the cuts it halted.

        Each planned change halts, by the stations ahead of its `stages` entry, and
        each queued cut halts as a cut. Why: 0104 design D2; 0117-codex-converge D8.
        """
        for change in changes:
            for executor in self.on_stations(change, (stages or {}).get(change)):
                if self.limited_until(executor) is not None:
                    self.halt(change, self.limited_reason(executor))
                    break
        entries = _cuts(self.primary)
        held: set[str] = set()
        for change in cuts:
            executor = str(entries.get(change, {}).get("executor"))
            if self.limited_until(executor) is not None:
                self.cut_halted(change, self.limited_reason(executor), False)
                held.add(change)
        return held

    def closing(self) -> str:
        """Return the closing line's detail: what halted, is blocked and released."""
        halted = " ".join(dict.fromkeys(who for who, _ in self.halts)) or "none"
        blocked = " ".join(self.blocked) or "none"
        released = " ".join(self.released) or "none"
        return f"halted {halted} · blocked {blocked} · released {released}" + (
            self.decisions()
            + self.supervisors()
            + self.replans()
            + self.needs()
            + self.unpushed()
        )

    def needs(self) -> str:
        """Return ` · needs <id> <action>, …` for each halted version, or "".

        e.g. "0001-a" diagnosed, "0002-b" timed out → " · needs 0001-a rescue.md,
        0002-b a fix". Why: 0085-self-healing-ship design D7.
        """
        with self.guard:
            halted = dict.fromkeys(who for who, _ in self.halts if who != "run")
        needs = ", ".join(f"{change} {self._needs(change)}" for change in halted)
        return f" · needs {needs}" if needs else ""

    def _needs(self, change: str) -> str:
        """Return the one action a halted version needs, read from the run and disk.

        A queued cut whose halt ends in its answer needs that answer. Why:
        0091-cut-halts design D5.
        """
        with self.guard:
            if change in self.answered:
                return "a re-run"
            if change in self.diagnosed:
                return mflib.marks.RESCUE
        entry = _cuts(self.primary).get(change, {})
        halt, brief = entry.get("halt"), entry.get("brief")
        if (
            isinstance(halt, str)
            and isinstance(brief, str)
            and halt.endswith(answer := _cut_answer(change, brief))
        ):
            return answer
        stage, why, _ = self.on_disk(change) or ("", "", "")
        if _is_cap(stage, why):
            return "a grant or a re-plan"
        return {"integrating": "the merge settled", "human": "its **HUMAN phase"}.get(
            stage, "a fix"
        )

    def decisions(self) -> str:
        """Return ` · decided <ids>`, each version a rescue decided for, or "".

        Why: 0085-self-healing-ship design D7.
        """
        with self.guard:
            ids = " ".join(dict.fromkeys(self.decided))
        return f" · decided {ids}" if ids else ""

    def supervisors(self) -> str:
        """Return ` · supervised <ids>`, each version a supervisor decided for, or "".

        Why: 0089-supervisor design D10.
        """
        with self.guard:
            ids = " ".join(dict.fromkeys(self.supervisor_decided))
        return f" · supervised {ids}" if ids else ""

    def replans(self) -> str:
        """Return ` · re-planned <ids>`, each version a supervisor re-planned, or "".

        Why: 0145-halts-alone design D9.
        """
        with self.guard:
            ids = " ".join(dict.fromkeys(self.replanned))
        return f" · re-planned {ids}" if ids else ""

    def unpushed(self) -> str:
        """Return ` · unpushed <names>`, as `status` names them, or "" with none.

        Offline, they are the default branch and the tags of its release merges past
        the offline base. Why: 0062-offline-origin design D5.
        """
        try:
            if self.offline and (base := _offline_base(self.primary)):
                names = _local_releases(
                    self.primary,
                    base,
                    _kept_default(self.primary),
                    push_tags=self.tags,
                    on_bad=self.ledger_bad,
                )
            else:
                unpushed = _unpushed(
                    self.primary, push_tags=self.tags, on_bad=self.ledger_bad
                )
                names = [ref.split("/", 2)[2] for ref, _ in unpushed]
        except Stop:
            return ""
        return f" · unpushed {' '.join(names)}" if names else ""

    def waited(self, why: str) -> None:
        """Log a push that waits on `origin`."""
        self.log.event("run", "push", f"waiting: {why}")

    def ledger_bad(self, name: str) -> None:
        """Log that the ledger entry `name` is no commit id.

        Why: 0159-kept design D10.
        """
        self.log.event("run", "ledger", f"{name} is no commit id: skipped")

    def spawn(
        self,
        who: str,
        station: str,
        cwd: Path,
        prompt: str,
        models: tuple[str, str | None, str | None],
        repo: Repo | None = None,
        brief: Path | None = None,
        limits: bool = False,
        deadline: float | None = None,
        halts: bool = True,
        phase: str | None = None,
    ) -> list[str] | None:
        """Run one worker and log it and its denials; `repo` defaults to the run's.

        Without `halts`, a failure is logged as a failed check; a `phase` follows the
        station on the spawn line. Why: 0100 D5; 0104-codex-limits D2; 0145 D5; 0148 D1.
        """

        def stop(reason: str) -> None:
            if halts:
                self.halt(who, reason)
            else:
                self.log.event(who, "check", f"{station} · fail — {reason}")

        timeout = None if deadline is None else deadline - time.monotonic()
        code, killed, out, denied = self.worker(
            who, station, cwd, prompt, models, repo, brief, timeout, phase
        )
        if killed:
            took = TIMEOUT if timeout is None else max(round(timeout), 0)
            stop(f"{station} timed out after {took}s; its group was killed")
            return None
        # Why: 0100-worker-diet design D5.
        if missing := lacked(out):
            named = ", ".join(missing)
            stop(f"{station} asked for a tool its station lacks: {named}")
            return None
        if code != 0:
            if limits and self.limited_until(models[0]) is not None:
                return None
            stop(f"{station} worker exit {code}{usage_limit(out)}")
            return None
        return denied

    def checker(
        self,
        change: str,
        station: str,
        table: str,
        cwd: Path,
        prompt: str,
        deadline: float,
        effort: str | None = None,
    ) -> Checked:
        """Run one converge checker as `station` on `table`'s models; halt nothing.

        A given `effort` replaces the plan's; past `deadline` it starts nothing.
        Why: 0097-cross-model D9; 0104-codex-limits D3; 0108-converge-script D4, D8.
        """
        checked = table.removeprefix("shadow-")
        shadow = checked != table
        converge = self.plan[change, "converge"]
        models = self.plan[change, f"converge.{checked}"]
        if models[0] == converge[0] and models[1] is None:
            models = (models[0], converge[1], models[2] or converge[2])
        if shadow:
            models = _shadow(converge, models)

        def given(
            planned: tuple[str, str | None, str | None],
        ) -> tuple[str, str | None, str | None]:
            return planned if effort is None else (planned[0], planned[1], effort)

        models = given(models)
        if time.monotonic() >= deadline:
            return Checked(1, False, models, "converge's time is spent", False, None)
        fallback: bool | str = False
        codex_runs, limited = 0, False
        while True:
            if models[0] == "codex" and (
                codex_runs == 2 or not self.codex_ready(change, deadline)
            ):
                failed = (codex_runs == 2 and not limited) or change in self.codex_off
                if shadow and not _executor_missing("codex"):
                    cause = "a codex failure" if failed else mflib.halts.LIMITED
                    return Checked(
                        1, False, models, mflib.halts.stopped(cause), False, None
                    )
                models = given(_shadow(converge, models))
                fallback = CODEX_FAILED if failed else True
            code, killed, out, _ = self.worker(
                change,
                station,
                cwd,
                prompt,
                models,
                timeout=deadline - time.monotonic(),
            )
            tokens, limit = tokens_of(out), usage_limit(out)
            # A Codex run that ended before a completed turn: a failure, as a limit is.
            failure = code != 0 and not killed and tokens is None
            if models[0] != "codex" or not (limit or failure):
                if code == 0:
                    folder = mflib.layout.change_dir(self.primary, change)
                    _stamp(folder, f"{table}.md", models[1], tokens)
                return Checked(code, killed, models, limit, fallback, tokens)
            codex_runs, limited = codex_runs + 1, limited or bool(limit)

    def fix(
        self,
        change: str,
        station: str,
        cwd: Path,
        prompt: str,
        models: tuple[str, str | None, str | None],
        deadline: float,
    ) -> Checked:
        """Run converge's Codex fixer as `station`; halt nothing, fall back nowhere.

        Codex not ready, or a usage limit, is its `limit`; a spent window is named.
        Why: 0117 design D3, D4, D7.
        """

        def stopped() -> Checked:
            reset, window = self.limited_until("codex"), ""
            if reset is None and (held := _headroom(time.time())):
                reset, window = held[0], f" · the {held[1]} window"
            when = "unknown" if reset is None else _until(reset)
            text = mflib.halts.fixer_limited(when, window)
            return Checked(1, False, models, text, False, None)

        if not self.codex_ready(change, deadline):
            return stopped()
        code, killed, out, _ = self.worker(
            change, station, cwd, prompt, models, timeout=deadline - time.monotonic()
        )
        if code != 0 and usage_limit(out):
            return stopped()
        return Checked(code, killed, models, "", False, None)

    def lacks(self, who: str, station: str) -> list[str]:
        """Return each tool the station's last log asked for and its station lacks.

        Why: 0100-worker-diet design D5; 0108-converge-script design D5.
        """
        with self.guard:
            out = self.outs.get((who, station))
        return lacked(out) if out is not None else []

    def trees(self) -> list[Path]:
        """Return what a sandboxed command may write: `reach`'s trees.

        Why: 0108-converge-script design D1.
        """
        return reach(self.primary)

    def sandboxed(
        self,
        argv: list[str],
        cwd: Path,
        trees: list[Path],
        out: TextIO | None = None,
        timeout: float | None = None,
    ) -> int:
        """Run `argv` under the OS sandbox, as `sandboxed` does; return its exit.

        Why: 0108-converge-script design D1, D6; `timeout`, 0114-faster-plan-check D5.
        """
        return sandboxed(argv, cwd, trees, out, timeout)

    def codex_ready(self, change: str, deadline: float) -> bool:
        """Return whether Codex may run a checker now, waiting for a near reset.

        Why: 0104-codex-limits design D3; 0117 design D4; 0145-halts-alone design D5.
        """
        # Not installed, or its checker probe failed for the version: a fallback.
        if _executor_missing("codex") or change in self.codex_off:
            return False
        held = _headroom(time.time())
        resets = [self.limited_until("codex"), held[0] if held else None]
        if reset := max((at for at in resets if at is not None), default=None):
            ahead = reset - time.time()
            if ahead > LIMIT_WAIT or time.monotonic() + ahead >= deadline:
                return False
            time.sleep(max(ahead, 0))
        if "codex" not in self.probed:
            if deadline - time.monotonic() < PROBE_ROOM:
                return False
            self.probe_for(change, ["codex"], [], deadline)
        return "codex" in self.probed

    def worker(
        self,
        who: str,
        station: str,
        cwd: Path,
        prompt: str,
        models: tuple[str, str | None, str | None],
        repo: Repo | None = None,
        brief: Path | None = None,
        timeout: float | None = None,
        phase: str | None = None,
    ) -> tuple[int, bool, Path, list[str]]:
        """Run one worker and log it and its denials; past the budget, raise `Over`.

        A `timeout` replaces `TIMEOUT`; a `phase` is the spawn line's second field.
        Return its exit, whether `TIMEOUT` killed it, its log and its denials.
        """
        with self.guard:
            cap, spent, first = self.budget, self.spent, not self.tripped
            over = cap is not None and spent >= cap
            self.tripped = self.tripped or over
        if cap is not None and over:
            text = f"budget — spent ${spent:.2f} of run_usd ${cap:.2f}"
            if first:
                self.halt("run", text)
            raise Over(1, text)
        executor, model, effort = models
        held = (repo or self.repo, self.lines)
        given = (executor, prompt, cwd, model, effort, *held)
        if brief is not None:
            command = argv(*given, brief=brief, station=station)
        else:
            command = argv(*given, station=station)
        other = f" · executor {executor}" if executor != self.executor else ""
        shown = f" · effort {effort}" if effort else ""
        named = f" · {phase}" if phase else ""
        spawned = f"{station}{named} · model {model or 'default'}{shown}{other}"
        self.log.event(who, "spawn", f"{spawned}{_load_tail()}")
        state = mflib.layout.run_parts(self.primary)
        if who == "run":
            parts = (*state, mflib.layout.RUNS, self.log.stamp)
            out, sink = _free_log(self.primary, parts, f"run_{station}")
        else:
            parts = (*state, mflib.layout.CHANGES, who, "logs")
            name = f"{self.log.stamp}-{station}"
            out, sink = _free_log(self.primary, parts, name)
        with self.guard:
            self.outs[who, station] = out
        if executor == "codex":
            # A Codex log names no model; a reader prices its tokens by this line.
            # Why: 0096-codex-ready design D5.
            line = {
                "type": "mf.spawn",
                "executor": executor,
                "model": model,
                "effort": effort,
            }
            os.write(sink, f"{json.dumps(line)}\n".encode())
        before = _windows(_rollout(None)) if executor == "codex" else {}
        started = time.monotonic()
        try:
            if timeout is not None:
                code, killed = work(command, cwd, sink, self.claim, timeout=timeout)
            else:
                code, killed = work(command, cwd, sink, self.claim)
        finally:
            _temp_gone(command)
        seconds = round(time.monotonic() - started)
        cost = cost_of(out)
        with self.guard:
            self.spent += cost
        self.log.event(
            who, "finish", f"{station} · exit {code} · {seconds}s{_load_tail()}"
        )
        if executor == "codex":
            _quota(out, before)
            if code != 0 and usage_limit(out):
                self.limit("codex", out)
        denied = denials(out)
        for call in denied:
            self.log.event(who, "denied", f"{station} · {call}")
        return code, killed, out, denied

    def judge(
        self,
        who: str,
        stage: str,
        reason: str | None,
        denied: list[str],
        shown: str = "",
        halts: bool = True,
    ) -> bool:
        """Log a station's check, `shown` after a pass; a failure halts, given `halts`.

        A failure names the denials before it.
        """
        result = f"pass{shown}" if reason is None else f"fail — {reason}"
        self.log.event(who, "check", f"{stage} · {result}")
        if reason is None:
            return True
        if not halts:
            return False
        named = f" · denied: {', '.join(denied)}" if denied else ""
        self.halt(who, f"{stage} check fail — {reason}{named}")
        return False

    def release_step(self, change: str, cwd: Path, step: str) -> tuple[int, str]:
        """Run one `release.py` step boxed, with `--run` and `--origin`, and log it.

        Return its exit and its last line. Why: 0152-release-script design D3, D12.
        """
        held = None if self.offline else _origin_holds(self.primary, cwd, change)
        origin = () if held is None else ("--origin", "held" if held else "free")
        argv_ = [sys.executable, str(RELEASE), step, change, "--run", *origin]
        self.log.event(change, "spawn", f"release · script {step}")
        started = time.monotonic()
        try:
            code, output = _boxed(self.primary, cwd, argv_)
        except (OSError, Stop) as error:
            code, output = 2, f"release.py cannot start — {_first(str(error))}"
        seconds = round(time.monotonic() - started)
        detail = f"release · script {step} · exit {code} · {seconds}s"
        self.log.event(change, "finish", detail)
        return code, _last(output)

    def released_by(
        self, change: str, cwd: Path, step: str, denied: list[str]
    ) -> str | None:
        """Return a `release.py` step's line; a step that stops halts, as None.

        Exit 1 fails the release check with its line; another, `release cannot run`.
        Why: 0152-release-script design D12.
        """
        code, line = self.release_step(change, cwd, step)
        if code == 0:
            return line
        self.judge(
            change,
            "release",
            line if code == 1 else f"release cannot run — {line}",
            denied,
        )
        return None

    def read_origin(self, change: str, tree: Path | None = None) -> bool | None:
        """Read origin as a run's start does; return whether local main moved.

        A `tree` that lacks the tip loses its tag first; None: origin cannot be read.
        Why: 0179-shared-main design D4.
        """
        primary = self.primary
        if (url := _read_url(primary, first_read=True)) is None:
            return False
        notes: list[str] = []
        dropped = False
        try:
            default = _push_default(primary, url)
            before = _git(primary, "rev-parse", f"refs/heads/{default}")
            if tip := _origin_tip(primary, url, default):
                _fetch_tip(primary, url, default, tip, notes)
                if tree is not None:
                    dropped = _drop_own_tag(primary, tree, change, tip)
            _unpushed(
                primary,
                first_read=True,
                push_tags=False,
                start=True,
                notes=notes,
                on_bad=self.ledger_bad,
            )
        except Unreachable as down:
            self.waited(str(down))
            self.offline = True
            # A dropped tag says origin moved: no merge may run without it.
            return True if dropped else None
        for note in notes:
            self.log.event("run", "sync", note)
        return _git(primary, "rev-parse", f"refs/heads/{default}") != before

    def finish_release(self, change: str, cwd: Path, denied: list[str]) -> bool | None:
        """Halt on a planted key, then run `finish`, read origin and run `merge`.

        Return whether both ran to exit 0, or None when the read moved local main.
        Why: 0152-release-script design D12; 0179-shared-main design D4.
        """
        if changed := _config_changed(self.primary, self.git_state):
            raise changed
        _refuse_config_commands(cwd)
        if self.released_by(change, cwd, "finish", denied) is None:
            return False
        if self.read_origin(change, cwd):
            return None
        return self.released_by(change, cwd, "merge", denied) is not None

    def commit_guard(self, tree: Path) -> str | None:
        """Return the halt of a git config key a worker planted, else None.

        Converge calls it before its card commit's `git add`, as `finish_release` checks
        before the release. Why: 0167-factory-folder design D11.
        """
        try:
            if changed := _config_changed(self.primary, self.git_state):
                raise changed
            _refuse_config_commands(tree)
        except Stop as stop:
            return str(stop)
        return None

    def said(self, change: str) -> Callable[[str], None]:
        """Return a printer that logs each `<event> — <detail>` line as that event.

        A line that opens on no run-log event is dropped: its detail is on disk.
        Why: 0144-gate-outside design D8.
        """

        def log(line: str) -> None:
            event, cut, detail = line.partition(" — ")
            if cut and event in mflib.runlog.EVENTS:
                self.log.event(change, event, detail)

        return log

    def gate_built(
        self, version: Version, tree: Path, models: tuple[str, str | None, str | None]
    ) -> tuple[bool, str | None]:
        """Run the gate after the last phase, a red one repaired once a run.

        Return whether the thread goes on, and why the build fails, or None.
        Why: 0144-gate-outside design D4.
        """
        change, say = version.change, self.said(version.change)
        if (evidence := _run_gate(self.primary, change, tree, say)) is None:
            return True, None
        with self.guard:
            first = change not in self.repaired
            self.repaired.add(change)
        if first:
            mflib.marks.remove(self.primary, change, mflib.marks.BUILD_HALT)
            prompt = PROMPTS["build"].format(change=change, phase=REPAIR_PHASE)
            spawned = self.spawn(
                change, "build", tree, prompt, models, phase=REPAIR_PHASE
            )
            if spawned is None:
                return False, None
            evidence = _run_gate(self.primary, change, tree, say)
        if evidence is None:
            return True, None
        _halt_build(self.primary, change, tree, "repair", "gate", evidence)
        return True, "gate red after the repair"

    def quick_built(self, version: Version, tree: Path, phase: str) -> str | None:
        """Run the quick plan check after phase `phase`; return why it fails, or None.

        A failure writes `build.halt` as the phase's. Why: 0157-ship-speed design D4.
        """
        change = version.change
        if (evidence := _quick_plan(self.primary, change, tree)) is None:
            return None
        _halt_build(
            self.primary, change, tree, f"phase {phase}", "plan check", evidence
        )
        return f"plan check: {evidence}"

    def close_build(self, version: Version, tree: Path, simplified: bool) -> str | None:
        """Run `close`, after a simplify worker marking its head; return why it fails.

        Past the close, the build's check holds. Why: 0144-gate-outside design D5.
        """
        if simplified:
            _mark_simplified(self.primary, version.change, tree)
        why = close(self.primary, version, self.said(version.change))
        return why if why is not None else _check_build(self.primary, version, tree)

    def rescued(self, change: str, held: str, tree: Path | None = None) -> str:
        """Return ` · rescued <sub-tasks>` when a halt on `held` gets no rescue.

        Else "". Why: 0067-rescue design D4; 0147-amends-alone design D1.
        """
        with self.guard:
            done = self.rescues.get(change, [])
        if _halt_key(tree, held) in done or len(done) >= RESCUES:
            return f" · rescued {_helds(done)}"
        return ""

    def rescue(self, version: Version, held: str, amends: tuple[str, ...]) -> bool:
        """Run a halted version's rescue on `held`; True when the version goes on.

        Why: 0067-rescue design D2, D3; 0071-ship-fixes design D8;
        0085-self-healing-ship design D1, D5; 0145-halts-alone design D2.
        """
        change, tree = version.change, version.tree
        spent = change in self.skips or self.rescued(change, held, tree)
        if tree is None or spent or self.stopped("run"):
            return False
        halt = _converge_halt(mflib.layout.run_dir(self.primary), change)
        converged = held == "converge-halted"
        if converged and halt and mflib.halts.holds(mflib.halts.VERIFY, halt):
            self.diagnose(change, halt)
            return False
        if converged and halt and mflib.halts.holds(mflib.halts.LIMIT, halt):
            return False
        key = _halt_key(version.tree, held)
        with self.guard:
            self.rescues.setdefault(change, []).append(key)
        models = self.planned_models(change, "rescue")
        before = _git(tree, "rev-parse", "HEAD").strip()
        written = mflib.marks.mtime(self.primary, change, mflib.marks.RESCUE)
        decide = " with decide=recommended" if change in self.decides else ""
        prompt = PROMPTS["rescue"].format(change=change, decide=decide)
        sha = None
        try:
            clean = not _dirty(tree)
            spawned = self.spawn(change, "rescue", tree, prompt, models) is not None
            sha, why, decided = (
                _amend(tree, change, before, amends) if spawned else (None, "", False)
            )
            if sha is not None:
                kind = "decided" if decided else "fixed"
                detail = f"{change}: {kind} · {held} · {sha[:7]}"
                self.log.event("run", "rescue", detail)
                with self.guard:
                    self.halts = [halt for halt in self.halts if halt[0] != change]
                    self.diagnosed.discard(change)
                    if decided:
                        self.decided.append(change)
            elif spawned:
                if why and _resettable(tree, before, clean):
                    head = _git(tree, "rev-parse", "HEAD").strip()
                    _git(tree, "reset", "-q", "--hard", before)
                    said = f"rescue commit {head[:7]} dropped: {why}"
                    self.log.event(change, "reset", said)
                name = f".minions/changes/{change}/{mflib.marks.RESCUE}"
                now = mflib.marks.mtime(self.primary, change, mflib.marks.RESCUE)
                if not why and now not in (None, written):
                    self.log.event("run", "rescue", f"{change}: diagnosed · {name}")
                    with self.guard:
                        self.diagnosed.add(change)
                    why = f"rescue diagnosed — {name}"
                self.halt(change, why or "rescue wrote no amend and no diagnosis")
        finally:
            # A taken amend is the rescue's answer: converge picks its run from disk.
            going = held in RESCUED and sha is None and self.hold(version, tree, before)
        return sha is not None or going

    def supervised(self, change: str, held: str, tree: Path | None = None) -> str:
        """Return ` · supervised <halts>` when a halt on `held` gets no supervisor.

        Else "". Why: 0089-supervisor design D5; 0147-amends-alone design D1.
        """
        with self.guard:
            done = self.supervisions.get(change, [])
        if _halt_key(tree, held) in done or len(done) >= SUPERVISES:
            return f" · supervised {_helds(done)}"
        return ""

    def design_cap(self, change: str, halt: str) -> bool:
        """Return whether a cap's newest `re-plan` halt names a design-sized blocker.

        Why: 0145-halts-alone design D9.
        """
        if not mflib.halts.holds(mflib.halts.CAP, halt):
            return False
        with self.guard:
            reasons = [reason for who, reason in self.halts if who == change]
        replans = (
            r
            for r in reversed(reasons)
            if mflib.halts.leads(mflib.halts.REPLAN_LEAD, r)
        )
        named = next((r.split()[1:] for r in replans), [])
        blockers = _open_blockers(mflib.layout.run_dir(self.primary), change) or []
        return any(card in named and size == DESIGN for card, size in blockers)

    def supervise(self, version: Version, held: str, spent: bool) -> bool:
        """Run a version's supervisor on `held`; True when the version goes on.

        Why: 0089-supervisor design D1, D4,
        D5, D6; 0090-supervisor-merge design D2, D4; 0145-halts-alone design D9.
        """
        change, tree = version.change, version.tree
        minions = mflib.layout.run_dir(self.primary)
        integrating = held == "integrating"
        converged = held == "converge-halted"
        halt = (_converge_halt(minions, change) or "") if converged else ""
        replan = converged and self.design_cap(change, halt)
        marked = mflib.marks.present(self.primary, change, mflib.marks.REPLAN)
        with self.guard:
            left = (change in self.diagnosed or spent) and change not in self.answered
        if (
            tree is None
            or change not in self.decides
            or not left
            or self.supervised(change, held, tree)
            or self.stopped("run")
            or (replan and marked)
            or (
                converged
                and (
                    mflib.halts.holds(mflib.halts.LIMIT, halt)
                    or _security_held(minions, change, halt)
                )
            )
            or (
                integrating
                and (
                    not mflib.halts.leads(
                        mflib.halts.CONFLICT,
                        stage_of(self.primary, version, self.skips_of(change))[1],
                    )
                    or mflib.queue.merge_tried(
                        self.primary,
                        change,
                        _git(tree, "rev-parse", "MERGE_HEAD").strip(),
                    )
                )
            )
        ):
            return False
        key = _halt_key(version.tree, held)
        with self.guard:
            self.supervisions.setdefault(change, []).append(key)
        models = self.planned_models(change, "supervise")
        start = _opened(self.primary, tree, change) if integrating else None
        if start is not None:
            with _queue_lock(self.primary):
                mflib.queue.write_supervised(self.primary, change, start.merge)
        before = start.head if start else _git(tree, "rev-parse", "HEAD").strip()
        prompt = _supervise_prompt(self.primary, change, replan)
        sha = None
        try:
            if self.spawn(change, "supervise", tree, prompt, models) is not None:
                if start is not None:
                    sha, why = _settled(self.primary, tree, change, start)
                    nothing = "supervisor settled nothing"
                else:
                    sha, why = _supervised(tree, change, before)
                    nothing = "supervisor wrote no amend"
                if sha is not None:
                    detail = f"{change}: decided · {held} · {sha[:7]}"
                    if replan:
                        _write_state(
                            self.primary,
                            change,
                            mflib.marks.REPLAN,
                            mflib.marks.head_text(sha),
                        )
                        detail += " · re-plan"
                    self.log.event("run", "supervise", detail)
                    with self.guard:
                        self.halts = [halt for halt in self.halts if halt[0] != change]
                        self.diagnosed.discard(change)
                        self.supervisor_decided.append(change)
                        if replan:
                            self.replanned.append(change)
                        if start is not None:
                            self.settled[change] = sha
                else:
                    self.halt(change, why or nothing)
        finally:
            going = (
                held in RESCUED
                and sha is None
                and self.hold(version, tree, before, "supervise")
            )
        return sha is not None or going

    def diagnose(self, change: str, halt: str) -> None:
        """Write the run's diagnosis of a verify halt, through no link, and halt on it.

        Why: 0071-ship-fixes design D8; 0080-minions-layout design D6.
        """
        name = f".minions/changes/{change}/{mflib.marks.RESCUE}"
        text = mflib.marks.diagnosis_text(change, halt)
        try:
            mflib.marks.write(self.primary, change, mflib.marks.RESCUE, text)
        except mflib.marks.Unwritten as error:
            self.halt(change, f"rescue: cannot write {name} — {error.cause.strerror}")
            return
        self.log.event("run", "rescue", f"{change}: diagnosed · {name}")
        with self.guard:
            self.diagnosed.add(change)
        self.halt(change, f"rescue diagnosed — {name}")

    def hold(
        self, version: Version, tree: Path, before: str, who: str = "rescue"
    ) -> bool:
        """Keep a version halted for the run when its rescue answered its halt on disk.

        Why: 0067-rescue design D3; 0085-self-healing-ship design D5;
        0088-paydown-2 design D4; 0089-supervisor design D6.
        """
        change = version.change
        stage, why = stage_of(self.primary, version, self.skips_of(version.change))
        if stage in HALTS:
            return False
        head = _git(tree, "rev-parse", "HEAD").strip()
        if stage == "converge" and self._amended_alone(tree, change, before):
            with self.guard:
                self.halts = [halt for halt in self.halts if halt[0] != change]
                self.diagnosed.discard(change)
            self.log.event("run", who, f"{change}: amended · {head[:7]}")
            return True
        moved = f" · HEAD {head[:7]}" if head != before else ""
        name = "supervisor" if who == "supervise" else "rescue"
        answered = f"{name} answered its halt — {stage}: {why}{moved}"
        with self.guard:
            self.answered[change] = answered
        self.halt(change, answered)
        return False

    def _amended_alone(self, tree: Path, change: str, before: str) -> bool:
        """Return whether the person's amends alone answer the converge halt rescued.

        Why: 0085-self-healing-ship
        design D5; 0089-supervisor design D6.
        """
        runs = mflib.layout.run_dir(self.primary)
        halt = _converge_halt(runs, change) or ""
        found = HALT_HEAD.search(halt)
        halted = found and _maybe(
            tree, "rev-parse", "-q", "--verify", f"{found[1]}^{{commit}}"
        )
        if not halted or not _amendable(runs, change, halt):
            return False
        trailers = mflib.commits.trailers(
            mflib.commits.RESCUE, mflib.commits.SUPERVISOR
        )
        rescued = _git(tree, "log", trailers, f"{before}..HEAD")
        return _amended_only(tree, change, halted.strip()) and not rescued.strip()

    def held(self, version: Version, stage: str, tree: Path) -> str | None:
        """Return what a failed check at `stage` is rescued on, or None for no rescue.

        Why: 0067-rescue design D3.
        """
        change = version.change
        if stage == "build":
            unticked = _unticked(tree, change)
            if unticked is not None and "**HUMAN" in unticked[1]:
                return None
            found = _build_halt(mflib.layout.run_dir(self.primary), tree, change)
            return found[0] if found else stage
        if stage in ("converge", "integrate"):
            disk = stage_of(self.primary, version, self.skips_of(version.change))[0]
            return disk if disk in RESCUED else None
        return None

    def planned_models(
        self, change: str, station: str
    ) -> tuple[str, str | None, str | None]:
        """Return a station's models as the run planned them; a change halts."""
        models = _models(
            mflib.layout.run_dir(self.primary), change, station, self.executor
        )
        if models != self.plan.get((change, station)):
            raise Stop(
                1,
                f"conduct: halt — changes/{change}/models.toml changed during the run",
            )
        return models

    def trim_notes(self, change: str, phase: str, before: int) -> None:
        """Keep `build-notes.md`'s first `before` lines and `NOTES` past them.

        It reads and rewrites the file through one descriptor that follows no link,
        and logs a cut. Why: 0102-build-per-phase design D3.
        """
        try:
            file = mflib.marks.open_notes(self.primary, change, os.O_RDWR)
        except mflib.marks.Broken as error:
            raise _marked(change, error) from None
        if file is None:
            return
        with os.fdopen(file, "r+b") as notes:
            lines = notes.read().splitlines(keepends=True)
            added = len(lines) - before
            if added > NOTES:
                notes.seek(0)
                notes.truncate()
                notes.write(b"".join(lines[: before + NOTES]))
                said = f"phase {phase}: kept {NOTES} of {added} lines"
                self.log.event(change, "notes", said)

    def _would_grant(self, version: Version, stage: str, halt: str) -> tuple[bool, str]:
        """Return whether `halt` at `stage` is a cap the run grants, and the blockers.

        Why: 0070-cap-policy design D2.
        """
        change = version.change
        if not _is_cap(stage, halt) or self.stopped("run"):
            return False, ""
        runs = mflib.layout.run_dir(self.primary)
        blockers = _open_blockers(runs, change)
        if not blockers:
            return False, "no open blocking card read"
        with self.guard:
            first = change not in self.capped
            allowed = self.grants_auto.get(change, True)
        first = first and not _granted_run(runs, change)
        small = all(size in mflib.findings.SMALL for _, size in blockers)
        return first and allowed and small, " ".join(card for card, _ in blockers)

    def auto_grant(self, version: Version, stage: str, halt: str) -> tuple[bool, str]:
        """Take one round past a cap `_would_grant` takes; True if it did.

        Why: 0070-cap-policy design D2.
        """
        change = version.change
        granted, ids = self._would_grant(version, stage, halt)
        with self.guard:
            if _is_cap(stage, halt):
                self.capped.add(change)
        if not granted or version.tree is None:
            return False, ids
        with self.guard:
            self.halts = [held for held in self.halts if held[0] != change]
        self.log.event("run", "grant", f"{change}: automatic · {ids}")
        return True, ""

    def skips_of(self, change: str) -> frozenset[str]:
        """Return the converge stations the plan skips for `change`, read once.

        A version the plan holds no skip for gets the empty set, never None: no stage
        read of the run reads the models file. Why: 0108-converge-script design D8.
        """
        with self.guard:
            return self.skipped.get(change, frozenset())

    def workers(self, change: str) -> dict[str, object]:
        """Return converge's workers as the plan holds them, for `converge.py`.

        Why: 0108-converge-script design D1.
        """
        skipped = self.skips_of(change)
        workers: dict[str, object] = {}
        for name in WORKERS:
            models = self.planned_models(change, name)
            workers[name.split(".", 1)[1]] = "skip" if name in skipped else models
        workers["shadow"] = change in self.shadowed
        return workers

    def conducted(
        self, change: str, tree: Path, workers: dict[str, object], grant: bool
    ) -> list[str]:
        """Run `converge.py` in this thread; return no denial: its halt is on disk.

        It is logged as a spawn and a finish, so the run log keeps its pairs.
        Why: 0108-converge-script design D1, D8.
        """
        self.log.event(change, "spawn", f"converge · script{_load_tail()}")
        started = time.monotonic()
        code = self.converge(
            self,
            change,
            tree,
            workers=workers,
            grant=grant,
            deadline=started + TIMEOUT,
        )
        seconds = round(time.monotonic() - started)
        self.log.event(
            change, "finish", f"converge · exit {code} · {seconds}s{_load_tail()}"
        )
        return []

    def stage(self, version: Version) -> tuple[str, str]:
        """Return `stage_of`'s read; a note the supervisor settled reads `integrate`.

        Why: 0090-supervisor-merge design D4.
        """
        change = version.change
        skips = self.skips_of(change)
        stage, why = stage_of(self.primary, version, skips)
        # Logged once, at the first stage past a skipped converge.
        # Why: 0105-converge-switches design D2.
        if stage in ("integrate", "release") and "converge" in skips:
            with self.guard:
                first = change not in self.skip_logged
                self.skip_logged.add(change)
            if first:
                self.log.event(change, "converge skipped", "plan")
        with self.guard:
            settled = version.change in self.settled
        conflict = mflib.halts.leads(mflib.halts.CONFLICT, why)
        if settled and stage == "integrating" and conflict:
            return "integrate", SETTLED
        return stage, why

    def advance(self, version: Version, stop_at: tuple[str, ...]) -> str | None:
        """Run the version's stations to a stage in `stop_at`, a release or a halt.

        Why: 0070 D2, D3; 0084 D1; 0085 D1; 0089 D1; 0090 D4; 0099 D3; 0102 D1, D2, D3;
        0105 D2; 0108 D8.
        """
        minions, change = mflib.layout.run_dir(self.primary), version.change
        decide = change in self.decides
        try:
            auto = close = False
            while not self.stopped(version.change):
                if self.reset_stack(version):
                    return "waiting"
                if auto:
                    stage, why = "converge", "granted automatically"
                elif close:
                    stage, why = "build", "closing steps left"
                else:
                    stage, why = self.stage(version)
                close = False
                if stage not in ("build", "human", "waiting"):
                    self.notify_built()
                if stage == "stacked":
                    return stage
                if stage in STUCK:
                    auto, refused = self.auto_grant(version, stage, why)
                    if auto:
                        continue
                    rescued = stage in RESCUED
                    tree = version.tree
                    spent = self.rescued(change, stage, tree) if rescued else ""
                    tried = self.supervised(change, stage, tree) if rescued else ""
                    self.halt(version.change, f"{stage} — {why}{spent}{tried}")
                    if refused:
                        self.halt(version.change, mflib.halts.replan(refused))
                    if rescued:
                        station = "converge" if stage == "converge-halted" else stage
                        amends = _rescue_amends(minions, change, station, decide)
                        if self.rescue(version, stage, amends) or self.supervise(
                            version, stage, bool(spent)
                        ):
                            continue
                    return None
                if stage in stop_at:
                    return stage
                if (stage, why) == ("converge", RERUN):
                    with self.guard:
                        self.reruns.add(version.change)
                if stage == "integrate" and _has_origin(self.primary):
                    default = default_branch(self.primary)
                    base = _offline_base(self.primary) if self.offline else None
                    _foreign_commit(
                        self.primary,
                        base or f"origin/{default}",
                        default,
                        on_bad=self.ledger_bad,
                    )
                cwd = self.primary if stage == "integrate" else version.tree
                if cwd is None:
                    self.halt(version.change, f"{version.change} has no worktree")
                    return None
                # The run's own grant takes no person's grant file.
                grant = auto
                person = not auto and stage == "converge"
                auto = False
                if person and _granted(minions, version.change, take=True):
                    # An answered halt gets one amend round:
                    # the grant goes unspent.
                    grant = why != AMENDED
                    if grant:
                        with self.guard:
                            self.capped.add(version.change)
                        self.log.event(
                            "run",
                            "grant",
                            f"{version.change}: one more round past the cap",
                        )
                with self.guard:
                    staged = self.settled.pop(version.change, None)
                settled = "" if staged is None else " with settled=supervisor"
                workers = self.workers(change) if stage == "converge" else {}
                phase, rating = None, "hard"
                if stage == "build":
                    unticked = _unticked(cwd, change)
                    phase = unticked[0] if unticked else "close"
                    rating = _rating(unticked[1]) if unticked else rating
                numbered = phase not in (None, "close")
                label = f"phase {phase}" if numbered else phase
                # A link at the notes halts here, before the spawn.
                try:
                    notes = (
                        mflib.marks.note_lines(self.primary, change) if numbered else 0
                    )
                except mflib.marks.Broken as error:
                    raise _marked(change, error) from None
                prompt = PROMPTS.get(stage, "").format(
                    change=version.change, settled=settled, phase=phase
                )
                models = self.planned_models(version.change, stage)
                # A moderate phase builds on `[build.moderate]` when it names one,
                # its missing model or effort `[build]`'s.
                # Why: 0102-build-per-phase design D5.
                if numbered and rating == "moderate":
                    moderate = self.planned_models(change, MODERATE)
                    if moderate[1] or moderate[2]:
                        models = (
                            moderate[0],
                            moderate[1] or models[1],
                            moderate[2] or models[2],
                        )
                # The close builds on the first of `[build.close]`, `[build.moderate]`
                # and `[build]` that names each key. Why: 0144-gate-outside design D1.
                if phase == "close":
                    tables = (
                        self.planned_models(change, CLOSE),
                        self.planned_models(change, MODERATE),
                        models,
                    )
                    models = (
                        models[0],
                        next((table[1] for table in tables if table[1]), None),
                        next((table[2] for table in tables if table[2]), None),
                    )
                if stage == "release" and _tag_of(self.primary, version.change) is None:
                    head = _git(cwd, "rev-parse", "HEAD").strip()
                    _record_release(self.primary, version.change, head)
                    self.log.event(version.change, "ledger", f"{version.change} {head}")
                if stage in ("converge", "release"):
                    _unstack(self.primary, change)
                if stage == "build":
                    mflib.marks.remove(self.primary, change, mflib.marks.BUILD_HALT)
                # An amend of the change directory past simplify closes with no worker.
                # Why: 0144-gate-outside design D6.
                amended = phase == "close" and _amended_since_simplify(
                    self.primary, change, cwd
                )
                # The release's fixed steps are a script's, around a worker that folds.
                # Why: 0152-release-script design D12.
                said = ""
                if stage == "release":
                    if self.read_origin(change):
                        continue
                    said = self.released_by(change, cwd, "pre", []) or ""
                    if not said:
                        return None
                    if mflib.halts.leads(mflib.halts.DROP, said):
                        continue
                if stage == "converge":
                    denied = self.conducted(change, cwd, workers, grant)
                elif amended or mflib.halts.leads(mflib.halts.RESUME, said):
                    denied = []
                else:
                    denied = self.spawn(
                        version.change, stage, cwd, prompt, models, phase=label
                    )
                # A phase that failed after its notes still has them cut.
                if numbered:
                    self.trim_notes(change, str(phase), notes)
                if denied is None:
                    return None
                if stage == "release":
                    finished = self.finish_release(change, cwd, denied)
                    if finished is None:
                        self.lose(change, _tag_of(self.primary, change) or change)
                        continue
                    if not finished:
                        return None
                if stage == "release":
                    self.racing = change
                    try:
                        pushed = self.push_left(PUSH_RETRIES)
                    except Raced:
                        continue
                    finally:
                        self.racing = None
                    if not pushed:
                        return None
                restamped: list[str] = []
                ask = functools.partial(
                    check, self.primary, stage, version, phase=phase, notes=restamped
                )
                try:
                    # `offline` skips the check that the tag is on `origin`.
                    # A failed read is tried once more: 0141-halt-fixes design D7.
                    try:
                        reason = ask(True, self.offline or not self.tags)
                    except Unreachable as down:
                        self.waited(str(down))
                        reason = ask(True, self.offline or not self.tags)
                except Unreachable as down:
                    self.waited(str(down))
                    self.offline = True
                    reason = ask(True, True)
                merged = version.tree if stage == "integrate" else None
                if reason is None and staged is not None and merged is not None:
                    reason = _settle_kept(merged, staged)
                # The conductor gates the build, checks the plan between phases, and
                # closes it. Why: 0144-gate-outside design D4, D5; 0157 design D4.
                if reason is None and phase == "close":
                    reason = self.close_build(version, cwd, simplified=not amended)
                elif reason is None and numbered and _unticked(cwd, change) is None:
                    going, reason = self.gate_built(version, cwd, models)
                    if not going:
                        return None
                elif reason is None and numbered:
                    reason = self.quick_built(version, cwd, str(phase))
                held = None if reason is None else self.held(version, stage, cwd)
                tree = version.tree
                spent = "" if held is None else self.rescued(change, held, tree)
                if held is not None:
                    reason = f"{reason}{spent}{self.supervised(change, held, tree)}"
                shown = "".join(f" · {note}" for note in restamped)
                if not self.judge(version.change, stage, reason, denied, shown):
                    if held is None:
                        return None
                    amends = _rescue_amends(minions, change, stage, decide)
                    # Only a failed converge check meets a cap here.
                    cap = held if stage == "converge" else stage
                    auto, refused = self.auto_grant(version, cap, reason or "")
                    if refused:
                        self.halt(version.change, mflib.halts.replan(refused))
                    if (
                        auto
                        or self.rescue(version, held, amends)
                        or self.supervise(version, held, bool(spent))
                    ):
                        continue
                    return None
                # A phase built last, an amend's after converge began, still closes.
                # Why: 0102-build-per-phase design D1.
                close = numbered and _unticked(cwd, change) is None
                close = close and not _closed(minions, cwd, change)
                if stage == "release":
                    with self.guard:
                        self.races.pop(change, None)
                    if tag := _tag_of(self.primary, version.change):
                        self.released.append(tag)
                        if self.offline:
                            self.waited(f"{tag} released locally")
                    self.remove_tree(version)
                    return None
        except Stop as stop:
            self.halt(version.change, str(stop))
        # why: a version's thread ends in a halt line, never a traceback.
        except Exception as error:  # noqa: BLE001
            self.halt("run", f"conduct.py failed: {error}")

    def _keeps(self, tree: Path, change: str) -> str | None:
        """Return why `remove_tree` keeps `tree`, or None to remove it.

        Why: 0072-paydown design D2.
        """
        try:
            if changed := _config_changed(self.primary, self.git_state):
                raise changed
            _refuse_config_commands(tree)
        except Stop as stop:
            return str(stop)
        if (self.worktrees / change).is_symlink():
            return "a link at the cut's path"
        if tree != self.worktrees.resolve() / change:
            return "not at the cut's path"
        return None

    def remove_tree(self, version: Version) -> None:
        """Remove a released version's worktree at the cut's path; else log it kept.

        Why: 0057-run-fixes design D3; 0072-paydown design D2.
        """
        tree, change = version.tree, version.change
        if tree is None:
            return
        if why := self._keeps(tree, change):
            self.log.event(change, "kept", f"{tree}: {why}")
            return
        listing = ("ls-files", "--others", "--ignored", "--exclude-standard")
        ignored = _maybe(tree, *listing, "--directory")
        if ignored is None:
            why = "its ignored paths could not be listed"
            self.log.event(change, "kept", f"{tree}: {why}")
            return
        if why := self._keeps(tree, change):
            self.log.event(change, "kept", f"{tree}: {why}")
            return
        done = _run(self.primary, "worktree", "remove", str(tree))
        if done.returncode != 0:
            lines = [line for line in done.stderr.splitlines() if line.strip()]
            why = lines[0] if lines else f"exit {done.returncode}"
            self.log.event(change, "kept", f"{tree}: {why}")
            return
        paths = ", ".join(ignored.splitlines()) or "none"
        self.log.event(change, "removed", f"{tree}: ignored {paths}")

    def notify_built(self) -> None:
        """Wake each version waiting on another's build or end."""
        with self.built:
            self.built.notify_all()

    def live(self, change: str, threads: dict[str, threading.Thread]) -> bool:
        """Return whether `change`'s thread runs: in `threads`, alive, not ended.

        Read under `self.built`. Why: 0099-stacked-builds design D1.
        """
        thread = threads.get(change)
        return thread is not None and thread.is_alive() and change not in self.ended

    def in_flight(self, threads: dict[str, threading.Thread]) -> int:
        """Return how many of `threads` are versions at a station, halted or not.

        A queued cut's `after` ids are its entry's. Why: 0129-queue-cap design D2,
        0151-stamps design D5.
        """
        default = default_branch(self.primary)
        cuts = _cuts(self.primary)
        count = 0
        for change in threads:
            with self.built:
                live = self.live(change, threads)
            if not live or self.stopped("run"):
                continue
            after = (
                cuts[change].get("after", [])
                if change in cuts
                else _dependencies(self.primary, change)
            )
            count += all(_shipped(self.primary, default, name) for name in after)
        return count

    def room(self, threads: dict[str, threading.Thread]) -> bool:
        """Return whether the line has room for a queued cut under its cap.

        Why: 0129-queue-cap design D3.
        """
        return self.cap is None or self.in_flight(threads) < self.cap

    def stackable(self, version: Version, unreleased: list[str]) -> str | None:
        """Return the built head a version may stack on, else None.

        Its one unreleased dependency is lower, has no halt, and has a built head
        that holds the version's base. Why: 0099-stacked-builds design D1.
        """
        if len(unreleased) != 1:
            return None
        dependency = unreleased[0]
        if _change_number(dependency) >= version.number or self.stopped(dependency):
            return None
        if (head := _built_head(self.primary, dependency)) is None:
            return None
        default = default_branch(self.primary)
        base = _git(self.primary, "merge-base", default, version.change).strip()
        return head if _ancestor(self.primary, base, head) else None

    def until(
        self,
        version: Version,
        dependency: str,
        threads: dict[str, threading.Thread],
        still: Callable[[], list[str]],
    ) -> None:
        """Wait while the dependency's thread lives, until the version may stack.

        `still` returns the unreleased dependencies, read at each poll.
        Why: 0099-stacked-builds design D1.
        """
        logged = False
        with self.built:
            while self.live(dependency, threads):
                if self.stackable(version, still()):
                    return
                if not logged:
                    self.log.event(version.change, "wait", f"after {dependency}")
                    logged = True
                self.built.wait(REJOIN_POLL)

    def ready(self, version: Version, threads: dict[str, threading.Thread]) -> bool:
        """Wait for the version's dependencies, then bring the default branch in.

        Why: 0099-stacked-builds design D1, D3, D6.
        """
        change, default = version.change, default_branch(self.primary)
        after, tree = _dependencies(self.primary, change), version.tree

        def unreleased() -> list[str]:
            return [name for name in after if not _shipped(self.primary, default, name)]

        left = unreleased()
        stacked = tree and _stacked_on(self.primary, change, tree, left)
        if not stacked:
            for dependency in after:
                if (
                    dependency in threads
                    and _change_number(dependency) < version.number
                ):
                    self.until(version, dependency, threads, unreleased)
            left = unreleased()
        if self.stopped(change):
            return False
        if not left:
            if stacked:
                self.reset_stack(version)
            if tree and not all(_shipped(tree, "HEAD", name) for name in after):
                self.merge_in(tree, change, default)
            if tree and all(_shipped(tree, "HEAD", name) for name in after):
                _unstack(self.primary, change)
            return True
        if stacked:
            return True
        if tree and (head := self.stackable(version, left)):
            self.stack(tree, change, left[0], head)
            return True
        self.block(change, left[0])
        return False

    def merge_in(
        self, tree: Path, change: str, ref: str, stacked: str | None = None
    ) -> None:
        """Merge `ref` into a branch, once the delta check passes.

        Why: 0086-ship-fixes-3 design D3;
        0099-stacked-builds design D2.
        """
        if changed := _config_changed(self.primary, self.git_state):
            raise changed
        opened = _merge_open(tree)
        if opened and _standing(self.primary, change, mflib.marks.INTEGRATE_MD):
            return
        _refuse_config_commands(tree)
        merge = ("merge", "-q", "--no-ff", "--no-commit", ref)
        if not opened and (_maybe(tree, *merge) is None or _merge_open(tree)):
            self.settle(tree, change, ref)
        if stacked is None and (moved := _delta(self.delta, tree)):
            text = _note(tree, change, moved)
            # A link at the change's folder raises: the version halts, nothing written.
            try:
                mflib.marks.write(self.primary, change, mflib.marks.INTEGRATE_MD, text)
            except mflib.marks.Unwritten as error:
                name = f".minions/changes/{change}/{mflib.marks.INTEGRATE_MD}"
                said = f"cannot write {name} — {error.cause.strerror}"
                raise Stop(1, f"conduct: halt — {said}") from None
            return
        message = mflib.commits.integrate(ref, change)
        if stacked is not None:
            message = mflib.commits.stack(stacked, ref, change)
        if changed := _config_changed(self.primary, self.git_state):
            raise changed
        _refuse_config_commands(tree)
        trailer = mflib.commits.trailer(mflib.commits.CHANGE, change)
        _git(tree, "commit", "-q", "-m", message, "-m", trailer)

    def stack(self, tree: Path, change: str, dependency: str, head: str) -> None:
        """Mark a version stacked, then merge its dependency's built head in.

        A merge that halts leaves a file naming no ancestor of `HEAD`, which
        `_stacked_on` reads as none; a failed write halts. Why: 0099 D2; 0154 D6.
        """
        text = mflib.marks.stacked_text(head)
        _write_state(self.primary, change, mflib.marks.STACKED_ON, text)
        if not _ancestor(tree, head, "HEAD"):
            self.merge_in(tree, change, head, dependency)
        self.log.event(change, "stacked", f"on {dependency} at {head[:7]}")

    def settle(self, tree: Path, change: str, default: str) -> None:
        """Settle a merge by `integrate.py`'s rules; else abort it, stop.

        Why: 0063-rejoin design D6; 0086-ship-fixes-3 design D3;
        0099-stacked-builds design D4.
        """
        at, branch = shlex.quote(str(tree)), shlex.quote(default)
        run = f"git -C {at} merge {branch}, then re-run"
        if not _merge_open(tree):
            raise Stop(
                1, f"conduct: halt — merging {default} into {change} failed: {run}"
            )
        first = _conflicts(tree)
        stopped = ""
        for path, rule in self.rules.items():
            stacked = path == "CHANGELOG.md" and self.unreleased(tree)
            if (path in first or path == DECISIONS or stacked) and not stopped:
                try:
                    rule(tree)
                # why: a rule may fail any way; the merge aborts and the halt names it.
                except Exception as error:  # noqa: BLE001
                    stopped = f" — {error}"
        if not (left := _conflicts(tree)) and not stopped:
            return
        _git(tree, "merge", "--abort")
        if not first:
            # `git merge` would commit a clean merge at once, the rule unapplied.
            raise Stop(
                1,
                f"conduct: halt — merging {default} into {change} is clean, but its"
                f" decisions rule halted{stopped}: git -C {at} merge --no-ff"
                f" --no-commit {branch}, settle the decision ids by hand, commit,"
                " then re-run",
            )
        raise Stop(
            1,
            f"conduct: halt — merging {default} into {change} conflicts in"
            f" {', '.join(left or first)}{stopped}: {run}",
        )

    def catch_up(self, version: Version) -> None:
        """Merge the default branch into a version behind it.

        Why: 0057-run-fixes design D2; 0071-ship-fixes design D4.
        """
        change, default, tree = (
            version.change,
            default_branch(self.primary),
            version.tree,
        )
        if tree is None or _ancestor(self.primary, default, change):
            return
        # A release tip is `release.py pre`'s to drop, never merged into.
        # Why: 0152-release-script design D10.
        if _tag_of(self.primary, change) is not None:
            return
        # A gate merge would give the merge back two merge-bases.
        # Why: 0099-stacked-builds design D3.
        if _stacked_on(self.primary, change, tree, []) is not None:
            return
        base = _git(self.primary, "merge-base", default, change).strip()
        span = f"{base}..{change}"
        held = _git(self.primary, "rev-list", "--count", "--no-merges", span).strip()
        if held == "1":
            self.merge_in(tree, change, default)
            return
        if (unticked := _unticked(tree, change)) is None:
            return
        at = shlex.quote(str(tree))
        if _merge_open(tree):
            noted = any(
                _standing(self.primary, change, name)
                for name in (mflib.marks.INTEGRATE_MD, mflib.marks.INTEGRATE_RED)
            )
            after = _dependencies(self.primary, change)
            if noted or not all(_shipped(tree, "HEAD", name) for name in after):
                return
            raise Stop(
                1,
                f"conduct: halt — a merge is open in {change}'s worktree with no note"
                f" while phase {unticked[0]} is unticked: finish it with"
                f" git -C {at} commit, then re-run",
            )
        diff = ("diff", "--name-only", base, default, "--", *GATE_FILES)
        if _git(self.primary, *diff).split():
            self.merge_in(tree, change, default)

    def landed(self, version: Version, threads: dict[str, threading.Thread]) -> bool:
        """Wait while a stacked version's dependency lives; True to be ready again.

        A reset while it waits makes it ready again; its dependency ended unreleased
        blocks it. Why: 0099-stacked-builds design D3, D6.
        """
        change, default = version.change, default_branch(self.primary)
        after = _dependencies(self.primary, change)
        left = [name for name in after if not _shipped(self.primary, default, name)]
        if not left:
            return True
        dependency = left[0]
        self.log.event(change, "wait", f"stacked on {dependency}")
        with self.built:
            while self.live(dependency, threads):
                if self.reset_stack(version):
                    return True
                self.built.wait(REJOIN_POLL)
        if _shipped(self.primary, default, dependency):
            return True
        self.block(change, dependency)
        return False

    def reset_stack(self, version: Version) -> bool:
        """Reset a stacked version whose dependency re-planned past it; True if so.

        Why: 0099-stacked-builds design D6;
        0102-build-per-phase design D3.
        """
        change, tree = version.change, version.tree
        if tree is None:
            return False
        default = default_branch(self.primary)
        after = _dependencies(self.primary, change)
        unreleased = [n for n in after if not _shipped(self.primary, default, n)]
        if len(unreleased) > 1:
            return False
        if (head := _stacked_on(self.primary, change, tree, unreleased)) is None:
            return False
        if unreleased:
            dependency = unreleased[0]
            if not _replanned(self.primary, dependency, head) and _ancestor(
                self.primary, head, f"refs/heads/{dependency}"
            ):
                return False
        else:
            holders = [
                name
                for name in after
                if _ancestor(self.primary, head, f"refs/heads/{name}")
            ]
            if len(holders) != 1 or not _replanned(self.primary, holders[0], head):
                return False
            dependency = holders[0]
        if (cut := _cut_commit(tree, change)) is None:
            raise Stop(1, f"conduct: halt — {change}: no cut commit to reset to")
        if changed := _config_changed(self.primary, self.git_state):
            raise changed
        _refuse_config_commands(tree)
        # The notes go first: a folder there halts the version before the branch moves.
        try:
            mflib.marks.remove(self.primary, change, mflib.marks.BUILD_NOTES)
        except OSError as error:
            name = f".minions/changes/{change}/{mflib.marks.BUILD_NOTES}"
            raise Stop(
                1, f"conduct: halt — {name} cannot be removed — {error.strerror}"
            ) from None
        left = _git(tree, "rev-parse", "HEAD").strip()
        _git(tree, "reset", "-q", "--hard", cut)
        _unstack(self.primary, change)
        moved = f"{left[:7]} → {cut[:7]}"
        said = f"{dependency} re-planned past {head[:7]}: {moved}"
        self.log.event(change, "reset", said)
        return True

    def take(self, version: Version, threads: dict[str, threading.Thread]) -> None:
        """Take one version to its release, a halt or a block.

        Why: 0099-stacked-builds design D1, D3.
        """
        if self.stopped(version.change):
            return
        with self.built:
            self.ended.discard(version.change)
        try:
            for station in PLANNED:
                _models(
                    mflib.layout.run_dir(self.primary),
                    version.change,
                    station,
                    self.executor,
                )
            self.catch_up(version)
            reached: str | None = "waiting"
            while reached in ("waiting", "stacked"):
                if reached == "stacked" and not self.landed(version, threads):
                    return
                if not self.ready(version, threads):
                    return
                reached = self.advance(version, ("integrate", "release"))
            if reached is not None and not self.stopped(version.change):
                with self.merging:
                    self.advance(version, ())
        except Stop as stop:
            self.halt(version.change, str(stop))
        # why: a version's thread ends in a halt line, never a traceback.
        except Exception as error:  # noqa: BLE001
            self.halt("run", f"conduct.py failed: {error}")
        finally:
            with self.built:
                self.ended.add(version.change)
                self.built.notify_all()
            self.final(version.change)

    def final(self, change: str) -> None:
        """Log `final — needs <action> · <reason>` when the version's halt stands.

        Why: 0145-halts-alone design D11.
        """
        with self.guard:
            reasons = [reason for who, reason in self.halts if who == change]
        if reasons:
            action = self._needs(change)
            cause = mflib.runlog.cause_suffix(cause_of(change, reasons[0]))
            self.log.event(
                change, "halt", f"{FINAL}needs {action} · {reasons[0]}{cause}"
            )

    def cut(self, change: str, threads: dict[str, threading.Thread]) -> None:
        """Cut a queued brief in its own worktree, check it on disk, then take it.

        Every exit that keeps the queue entry sets its halt, so no close starts it
        again. Why: 0082-cut-station design D4, D6.
        """
        try:
            failed = self.cutting(change)
        except Stop as stop:
            failed = str(stop), False
        # why: a cut's thread ends in a halt line, never a traceback.
        except Exception as error:  # noqa: BLE001
            failed = f"conduct.py failed: {error}", False
        if failed is not None:
            self.cut_halted(change, *failed)
            return
        version = Version(change, _worktrees(self.primary).get(change))
        try:
            if self.admit(version):
                self.take(version, threads)
        except Stop as stop:
            self.halt(change, str(stop))
        # why: a cut's thread ends in a halt line, never a traceback.
        except Exception as error:  # noqa: BLE001
            self.halt(change, f"conduct.py failed: {error}")

    def cutting(self, change: str) -> tuple[str, bool] | None:
        """Run the cutter and its check; return why it halts and if that is logged.

        Why: 0091-cut-halts design D4, D5; 0106-cut-scripts design D7.
        """
        entry = _cuts(self.primary)[change]
        for named in entry["after"]:
            while (queued := _cuts(self.primary).get(named)) is not None:
                if queued.get("halt") is not None or self.stopped(named):
                    return mflib.queue.halted_text(named), False
                time.sleep(REJOIN_POLL)
        primary = self.primary
        tree = (self.worktrees / change).resolve()
        if (queued := entry.get("models")) is not None:
            try:
                mflib.modelsfile.write(primary, change, queued)
            except mflib.statefile.WriteFailed as error:
                raise _unwritten(change, error) from None
        branch = _maybe(primary, "rev-parse", "-q", "--verify", f"refs/heads/{change}")
        mflib.marks.remove(primary, change, mflib.marks.CUT_HALT)
        fresh = not (branch and _holds(primary, change))
        if fresh:
            # A checkout runs the filters a live worker's config names, outside it.
            if changed := _config_changed(primary, self.git_state):
                raise changed
            _refuse_config_commands(primary)
            if branch:
                if (old := _worktrees(primary).get(change)) is not None:
                    # A worker can point another tree's entry at this branch.
                    if why := self._keeps(old, change):
                        return (
                            f"the branch's worktree {old} is kept: {why}; a person"
                            " reads it, then removes it with git worktree remove or"
                            " moves it back to the cut's path, before conduct.py"
                            f" rejoin {change}"
                        ), False
                    _git(primary, "worktree", "remove", "--force", str(old))
                _git(primary, "branch", "-D", change)
            default = default_branch(primary)
            _git(primary, "worktree", "add", "-b", change, str(tree), default)
            if failed := self.run_cutter(change, entry, tree, ""):
                return failed
        failed, red = self.checked_cut(change, entry, tree)
        if red is not None and not fresh:
            return f"the cut check failed — {red}", False
        if red is not None:
            self.recut(change, tree)
            if failed := self.run_cutter(change, entry, tree, CUT_RED):
                return failed
            failed, red = self.checked_cut(change, entry, tree)
            if red is not None:
                # The branch holds no change again, so a rejoin cuts it fresh.
                self.recut(change, tree)
                return f"the cut check failed twice — {red}", False
        if failed is not None:
            return failed
        with _queue_lock(primary):
            mflib.queue.write_brief(primary, change, entry["brief"])
            # The entry goes last, so a reservation that cannot go keeps it to halt.
            cuts = (*mflib.layout.run_parts(primary), mflib.layout.CUTS)
            _remove_in(primary, *cuts, name=change)
            mflib.queue.remove(primary, change)
        sha = _git(primary, "rev-parse", "--short=7", change).strip()
        self.log.event("run", "cut", f"{change}: cut at {sha}")
        return None

    def run_cutter(
        self, change: str, entry: dict[str, Any], tree: Path, tail: str
    ) -> tuple[str, bool] | None:
        """Spawn the cutter in `tree`, `tail` closing its prompt; return why it halts.

        Why: 0082-cut-station design D4; 0146-cut-catches design D2.
        """
        primary = self.primary
        default = default_branch(primary)
        unshipped = [x for x in entry["after"] if not _shipped(primary, default, x)]
        after = f" after={','.join(unshipped)}" if unshipped else ""
        named = entry.get("beside")
        beside = f" beside={','.join(named)}" if named else ""
        prompt = PROMPTS["cut"].format(
            change=change,
            bump=entry["bump"],
            brief=entry["brief"],
            after=after,
            beside=beside,
            red=tail.format(change=change),
        )
        models = (entry["executor"], entry["model"], entry["effort"])
        brief = Path(entry["brief"])
        if self.spawn(change, "cut", tree, prompt, models, brief=brief) is None:
            with self.guard:
                why = next(r for who, r in reversed(self.halts) if who == change)
            return why, True
        return None

    def checked_cut(
        self, change: str, entry: dict[str, Any], tree: Path
    ) -> tuple[tuple[str, bool] | None, str | None]:
        """Check the cut on disk, then by its checker; return its halt and failed line.

        A failed checker's output goes to `cut.red`. Why: 0091-cut-halts design D4;
        0146-cut-catches design D1.
        """
        primary = self.primary
        why = _check_cut(primary, change, tree)
        answered = False
        with contextlib.suppress(mflib.marks.Broken):
            halted = mflib.marks.cutter_halt(primary, change)
            answered = why is not None and why == halted
        if why is None:
            why = _unapproved(primary, change, entry.get("dependencies", []))
            answered = why is not None and why.startswith(UNAPPROVED)
        result = "pass" if why is None else f"fail — {why}"
        self.log.event(change, "check", f"cut · {result}")
        if why is not None:
            if answered:
                why += f" · needs {change} {_cut_answer(change, entry['brief'])}"
            return (why, False), None
        red = _cut_checked(primary, change, tree, entry["bump"])
        if red is None:
            self.log.event(change, "check", "cut-check · pass")
            return None, None
        _write_state(primary, change, mflib.marks.CUT_RED, red)
        self.log.event(change, "check", f"cut-check · fail — {_first(red)}")
        return None, _first(red)

    def recut(self, change: str, tree: Path) -> None:
        """Reset the cut's tree to the default branch, clean, for a second cutter.

        Why: 0146-cut-catches design D2.
        """
        # A reset runs the filters a live worker's config names, outside it.
        if changed := _config_changed(self.primary, self.git_state):
            raise changed
        _refuse_config_commands(tree)
        default = default_branch(self.primary)
        _git(tree, "reset", "-q", "--hard", f"refs/heads/{default}")
        _git(tree, "clean", "-q", "-fd")
        mflib.marks.remove(self.primary, change, mflib.marks.CUT_HALT)

    def cut_halted(self, change: str, reason: str, logged: bool) -> None:
        """Set a queued cut's halt to `reason`, and log it unless `spawn` did.

        An entry gone stays gone: one written with no fields would halt every run.
        """
        with _queue_lock(self.primary):
            if (entry := _cuts(self.primary).get(change)) is not None:
                mflib.queue.write(self.primary, change, {**entry, "halt": reason})
        if not logged:
            self.halt(change, f"cut-halted — {reason}")

    def read_plan(self, versions: list[Version]) -> None:
        """Read each station's models, once per version: at the start, or as it joins.

        Why: 0052 D4; 0067 D5; 0070 D4; 0085 D3; 0094 D1; 0097 D3; 0105 D2; 0132 D5.
        """
        for version, station in itertools.product(versions, PLANNED):
            self.planned.add(version.change)
            if (models := self.models(version.change, station)) is not None:
                self.plan[version.change, station] = models
        for version in versions:
            try:
                skips = _skips_rescue(
                    mflib.layout.run_dir(self.primary), version.change
                )
                grants = _auto_grants(
                    mflib.layout.run_dir(self.primary), version.change
                )
                decides = _decides(mflib.layout.run_dir(self.primary), version.change)
                shadows = _shadows(mflib.layout.run_dir(self.primary), version.change)
                skipped = _skips(mflib.layout.run_dir(self.primary), version.change)
            except (Stop, ValueError):
                continue
            with self.guard:
                self.grants_auto[version.change] = grants
                if skipped:
                    self.skipped[version.change] = skipped
                if skips:
                    self.skips.add(version.change)
                if decides:
                    self.decides.add(version.change)
                if shadows:
                    self.shadowed.add(version.change)
        with self.guard:
            checkers = (
                self.plan.get((version.change, name))
                for version, name in itertools.product(versions, CHECKERS)
            )
            on_codex = any(models and models[0] == "codex" for models in checkers)
            if not self.codex_said and on_codex and _executor_missing("codex"):
                self.codex_said = True
                self.log.event(
                    "run",
                    "codex",
                    "not on PATH: a checker a plan gives Codex runs on Claude",
                )

    def models(
        self, change: str, station: str
    ) -> tuple[str, str | None, str | None] | None:
        """Return one station's models as `_models` reads them; None on a refusal."""
        try:
            return _models(
                mflib.layout.run_dir(self.primary), change, station, self.executor
            )
        except (Stop, ValueError):
            return None

    def named(self, change: str) -> list[str]:
        """Return each executor a version's plan names, a shadow's among them.

        A skipped station or shadow, and a checker on a missing Codex, names none.
        Why: 0097 design D3; 0105 design D2; 0132-cloud-run design D5
        """
        skipped = self.skipped.get(change, frozenset())
        missing = _executor_missing("codex")

        def kept(station: str, executor: str) -> bool:
            return not (missing and executor == "codex" and station in CHECKERS)

        planned = [
            (station, models)
            for station in PLANNED
            if station not in skipped
            and (models := self.plan.get((change, station))) is not None
        ]
        named = [models[0] for station, models in planned if kept(station, models[0])]
        converge = self.plan.get((change, "converge"))
        if change in self.shadowed and converge is not None:
            shadows = [
                (name, _shadow(converge, models)[0])
                for name in CHECKERS
                if name not in skipped
                and (models := self.plan.get((change, name))) is not None
            ]
            named += [executor for name, executor in shadows if kept(name, executor)]
        return list(dict.fromkeys(named))

    def executors(self, *cutters: str) -> list[str]:
        """Return the run's executor, then each other one the plan or `cutters` name."""
        changes = dict.fromkeys(change for change, _ in self.plan)
        named = (executor for change in changes for executor in self.named(change))
        return list(dict.fromkeys((self.executor, *named, *cutters)))

    def cut_halts(self, cuts: dict[str, dict[str, Any]]) -> None:
        """Log each halted cut as a halt: it starts no thread and stops no other."""
        for change, entry in cuts.items():
            if entry["halt"] is not None:
                self.halt(change, f"cut-halted — {entry['halt']}")

    def take_requests(self, threads: dict[str, threading.Thread]) -> bool:
        """Start `take` for each requested open version no thread runs; True if any.

        Why: 0063-rejoin design D2; 0071-ship-fixes design D4; 0082-cut-station
        design D4.
        """
        cuts = _cuts(self.primary)
        names = _requests(self.queue)
        if names:
            # A rejoin clears its cut's halt before it writes its request, so a request
            # read after the queue may be newer than the entry read: read it again.
            cuts = _cuts(self.primary)
        if self.stopped("run"):
            return False
        started = False
        for change, entry in cuts.items():
            thread = threads.get(change)
            seen = change in (self.seen or set()) and change not in names
            if entry.get("halt") is not None or seen or (thread and thread.is_alive()):
                continue
            if change not in names and not self.room(threads):
                self.wait_cut(change, threads)
                continue
            try:
                started = self.take_cut(change, entry, threads) or started
            # why: one cut's failure halts it and leaves the other versions running.
            except Exception as error:  # noqa: BLE001
                self.halt(change, f"conduct.py failed: {error}")
        if not names:
            return started
        try:
            versions = open_versions(self.primary)
        # why: a failed listing is logged and skipped; the poll raises nothing.
        except Exception as error:  # noqa: BLE001
            self.log.event("run", "rejoin", f"skipped — {error}")
            return started
        for version in versions:
            change = version.change
            thread = threads.get(change)
            if not names & {"all", change}:
                continue
            if thread and thread.is_alive():
                if change in names and mflib.runlog.rescuing(self.runs, change):
                    _request(self.primary, change)
                    if change not in self.kept:
                        self.kept.add(change)
                        held = f"{change}: still running — its rescue holds the request"
                        self.log.event("run", "rejoin", held)
                continue
            if change in cuts:
                continue
            started = self.take_back_safely(version, threads) or started
        self._unblock(threads)
        return started

    def handled(self) -> set[str] | None:
        """Return the queued cuts the run read or holds waiting, None before it reads.

        Why: 0129-queue-cap design D4.
        """
        return None if self.seen is None else self.seen | set(self.waiting)

    def wait_cut(self, change: str, threads: dict[str, threading.Thread]) -> None:
        """Hold a queued cut for room under the cap, writing its reason into its entry.

        The first wait is logged; an entry gone or halted is left as it is.
        Why: 0129-queue-cap design D5.
        """
        reason = f"{self.in_flight(threads)} in flight, cap {self.cap}"
        previous = self.waiting.get(change)
        self.waiting[change] = reason
        if previous is None:
            self.log.event("run", "wait", f"{change}: {reason}")
        if reason == previous:
            return
        with _queue_lock(self.primary):
            current = _cuts(self.primary).get(change)
            if current is not None and current["halt"] is None:
                mflib.queue.write(self.primary, change, {**current, "waits": reason})

    def unwait(self, change: str, entry: dict[str, Any]) -> None:
        """Drop a cut from the waiting ones, and its reason from its entry.

        An entry that holds no reason, or has gone, is not written.
        Why: 0129-queue-cap design D5.
        """
        self.waiting.pop(change, None)
        if not mflib.queue.is_wait(entry):
            return
        with _queue_lock(self.primary):
            current = _cuts(self.primary).get(change)
            if current is not None and mflib.queue.is_wait(current):
                kept = {key: value for key, value in current.items() if key != "waits"}
                mflib.queue.write(self.primary, change, kept)

    def take_cut(
        self, change: str, entry: dict[str, Any], threads: dict[str, threading.Thread]
    ) -> bool:
        """Start a queued cut's thread once its executor is probed; True if so."""
        self.unwait(change, entry)
        with self.guard:
            self.halts = [held for held in self.halts if held[0] != change]
        if self.seen is not None:
            self.seen.add(change)
        cutter = str(entry.get("executor"))
        self.probe_for(change, [cutter], [cutter])
        if self.stopped(change):
            return False
        self.log.event("run", "cut", f"{change}: taken")
        threads[change] = threading.Thread(target=self.cut, args=(change, threads))
        threads[change].start()
        return True

    def _unblock(self, threads: dict[str, threading.Thread]) -> None:
        """Take back each blocked version one of whose dependencies has a live thread.

        Why: 0071-ship-fixes design D4.
        """
        with self.guard:
            waiting = bool(self.blocked)
        if not waiting or self.stopped("run"):
            return
        try:
            versions = open_versions(self.primary)
        # why: a failed listing is logged and skipped; the poll raises nothing.
        except Exception as error:  # noqa: BLE001
            self.log.event("run", "rejoin", f"skipped — {error}")
            return
        for version in versions:
            change = version.change
            own = threads.get(change)
            with self.guard:
                blocked = change in self.blocked
            if not blocked or (own and own.is_alive()):
                continue
            live = {
                threads[name]
                for name in _dependencies(self.primary, change)
                if name in threads and threads[name].is_alive()
            }
            fresh = {(change, thread) for thread in live} - self.unblocked
            if fresh:
                self.unblocked |= fresh
                self.take_back_safely(version, threads)

    def recheck(self, threads: dict[str, threading.Thread]) -> bool:
        """Take back each halted version answered on disk, with no request; True if any.

        Why: 0085-self-healing-ship design D6.
        """
        with self.guard:
            halted = {who for who, _ in self.halts} - {"run", *self.blocked}
            halted -= set(self.answered)
        cuts: dict[str, dict[str, Any]] = {}
        versions: list[Version] = []
        if halted and not self.stopped("run"):
            try:
                cuts, versions = _cuts(self.primary), open_versions(self.primary)
            # why: a failed listing is logged and skipped; the poll raises nothing.
            except Exception as error:  # noqa: BLE001
                self.log.event("run", "rejoin", f"skipped — {error}")
        live = {change for change, thread in threads.items() if thread.is_alive()}
        versions = [
            version
            for version in versions
            if version.change in halted - live and version.change not in cuts
        ]
        with self.guard:
            kept = {version.change for version in versions}
            self.candidates = {
                change: read
                for change, read in self.candidates.items()
                if change in kept
            }
        started = False
        for version in versions:
            change = version.change
            read = self.on_disk(change)
            with self.guard:
                baseline = self.seen_halts.get(change)
                previous = self.candidates.pop(change, None)
                if baseline is None:
                    self.seen_halts[change] = read
                    continue
                if read is None or read[0] in STUCK or read == baseline:
                    continue
                if previous != read:
                    self.candidates[change] = read
                    continue
                del self.seen_halts[change]
            started = self.take_back_safely(version, threads) or started
        return started

    def take_back_safely(
        self, version: Version, threads: dict[str, threading.Thread]
    ) -> bool:
        """Return `take_back`'s answer; a failure halts the version, raising nothing."""
        try:
            return self.take_back(version, threads)
        except Stop as stop:
            self.halt(version.change, str(stop))
        # why: a take-back failure halts the version and raises nothing.
        except Exception as error:  # noqa: BLE001
            self.halt(version.change, f"conduct.py failed: {error}")
        return False

    def take_back(self, version: Version, threads: dict[str, threading.Thread]) -> bool:
        """Start `take` for a requested version whose stage is no halt; True if so.

        Why: 0063-rejoin design D2, D3; 0067-rescue design D3;
        0071-ship-fixes design D4; 0084-ship-fixes-2 design D1.
        """
        change = version.change
        with self.guard:
            answered = self.answered.get(change)
            reran = change in self.reruns
        if answered is not None:
            self.log.event("run", "rejoin", f"{change}: still halted — {answered}")
            return False
        stage, why = stage_of(self.primary, version, self.skips_of(version.change))
        if (stage, why) == ("converge", RERUN) and reran:
            self.log.event("run", "rejoin", f"{change}: still halted — {RERAN}")
            return False
        if stage in HALTS:
            self.log.event("run", "rejoin", f"{change}: still {stage} — {why}")
            return False
        if change in self.planned and any(
            self.models(change, station) != self.plan.get((change, station))
            for station in PLANNED
        ):
            moved = f"changes/{change}/models.toml changed during the run"
            self.log.event("run", "rejoin", f"{change}: still halted — {moved}")
            return False
        if not self.admit(version, stage):
            return False
        self.log.event("run", "rejoin", f"{change}: {stage}")
        threads[change] = threading.Thread(
            target=self.take, args=(version, threads), name=change
        )
        threads[change].start()
        return True

    def admit(self, version: Version, stage: str | None = None) -> bool:
        """Clear a joining version's halts, read its plan, probe its new executors.

        A `stage` leaves out the stations behind it. Why: 0063-rejoin D2, D3;
        0082-cut-station D4; 0085-self-healing-ship D7; 0117-codex-converge D8.
        """
        change = version.change
        with self.guard:
            self.halts = [held for held in self.halts if held[0] != change]
            self.blocked = [name for name in self.blocked if name != change]
            self.diagnosed.discard(change)
        if change not in self.planned:
            self.read_plan([version])
        stations = self.on_stations(change, stage)
        self.probe_for(change, self.named(change), stations)
        return not self.stopped(change)

    def probe_for(
        self,
        change: str,
        executors: list[str],
        stations: list[str],
        deadline: float | None = None,
    ) -> None:
        """Probe each executor the run has not, once; a refused one halts `change`.

        A limited executor, or a failed checker probe, halts `change` only when among
        `stations`; a probe ends by `deadline`. Why: 0104 D2; 0145-halts-alone D5.
        """
        with self.probing:
            for executor in dict.fromkeys(executors):
                if executor in self.probed or self.stopped(change):
                    continue
                if executor == "codex" and change in self.codex_off:
                    continue
                if (refused := self.refused.get(executor)) is not None:
                    self.halt(change, refused)
                    continue
                if self.limited_until(executor) is None:
                    own = (
                        models[0]
                        for station in ("rescue", "supervise")
                        if (models := self.plan.get((change, station)))
                    )
                    solo = executor not in stations and executor not in own
                    self.probe(executor, change, deadline, solo=solo)
                    if executor in self.probed or (
                        executor == "codex" and change in self.codex_off
                    ):
                        continue
                # A probe that failed and halted nothing met a limit `spawn` excused.
                with self.guard:
                    halts = (
                        reason for who, reason in self.halts[::-1] if who == change
                    )
                    refused = next(halts, None)
                    # A probe a supplied deadline killed is that request's, not Codex's.
                    cut_short = deadline is not None and " timed out after " in (
                        refused or ""
                    )
                    if refused is not None and not cut_short:
                        self.refused[executor] = refused
                if refused is None and executor in stations:
                    self.halt(change, self.limited_reason(executor))

    def probe(
        self,
        executor: str,
        who: str = "run",
        deadline: float | None = None,
        solo: bool = False,
    ) -> None:
        """Prove a sandboxed worker edits, commits and gates a scratch repo; else halt.

        A `solo` probe's failed checker probe halts nothing. Why: 0063 D3; D51;
        0096-codex-ready D9; 0100-worker-diet D6; 0145-halts-alone D5.
        """
        station = "probe" if executor == self.executor else f"probe-{executor}"
        if _executor_missing(executor):
            self.halt(who, f"{station} — {executor} is not on PATH")
            return
        try:
            _unlinked(executor)
        except Stop as stop:
            self.halt(who, f"{station} — {stop}")
            return
        scratch = Path(tempfile.mkdtemp(prefix="mf-ship-probe-")).resolve()
        mark = mflib.layout.probe_mark(executor, os.getpid())
        try:
            try:
                mflib.kept.make_probe_mark(executor, os.getpid())
            except OSError as error:
                self.halt(
                    who, f"{station} — cannot write the probe mark: {error.strerror}"
                )
                return
            _git(scratch, "init", "-q", "-b", "main")
            (scratch / "Makefile").write_text(probe_gate(mark, mflib.platform.arch()))
            codex = executor == "codex"
            ignored = ".gated\n.arch\n" + ("tree/\n" if codex else "")
            (scratch / ".gitignore").write_text(ignored)
            _git(scratch, "add", "Makefile", ".gitignore")
            _git(scratch, *SCRATCH_IDENTITY, "commit", "-q", "-m", "init")
            if codex:
                _git(scratch, "worktree", "add", "-q", "--detach", "tree")
            models = (executor, None, None)
            repo = _repo(scratch)
            prompt = f"{PROBE} {TREE_PROBE}" if codex else PROBE
            denied = self.spawn(
                who,
                station,
                scratch,
                prompt,
                models,
                repo,
                limits=True,
                deadline=deadline,
            )
            with self.guard:
                out = self.outs[who, station]
            # Why: 0100-worker-diet design D6.
            turn = first_turn(out)
            shown = "" if turn is None else f" · first turn {turn} tokens"
            tree = check_tree(scratch / "tree") if codex else None
            if (
                denied is not None
                and self.judge(
                    who,
                    station,
                    check_probe(scratch, mark) or tree or mcp_started(executor, out),
                    denied,
                    shown,
                )
                and (not codex or self.probe_checker(executor, who, deadline, solo))
            ):
                self.probed.add(executor)
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
            mflib.kept.remove_probe_mark(mark)

    def probe_checker(
        self,
        executor: str,
        who: str,
        deadline: float | None = None,
        solo: bool = False,
    ) -> bool:
        """Prove a checker writes a findings file to the contract; else halt `who`.

        Its verdict is logged, never judged; a `solo` failure marks `who` off Codex.
        Why: 0096-codex-ready design D9; 0145-halts-alone design D5.
        """
        scratch = Path(tempfile.mkdtemp(prefix="mf-ship-checker-")).resolve()
        station = "probe" if executor == self.executor else f"probe-{executor}"
        checker = f"{station}-checker"
        try:
            base, head = checker_fixture(scratch)
            prompt = CHECKER_PROBE.format(base=base, head=head)
            models = (executor, None, None)
            repo = _repo(scratch)
            denied = self.spawn(
                who,
                checker,
                scratch,
                prompt,
                models,
                repo,
                limits=True,
                deadline=deadline,
                halts=not solo,
            )
            with self.guard:
                out = self.outs[who, checker]
            reason = check_checker(scratch, out) or mcp_started(executor, out)
            findings = mflib.layout.change_dir(scratch, "0001-probe")
            verdict = None
            if reason is None:
                text = (findings / "conformance.md").read_text(errors="replace")
                verdict = _frontmatter(text, "verdict")
            shown = f" · verdict {verdict}"
            passed = denied is not None and self.judge(
                who, checker, reason, denied, shown, halts=not solo
            )
            # A limit is no failure: it falls back by `codex_ready`'s read; a probe
            # the supplied deadline killed is that request's, not Codex's.
            cut = (
                denied is None and deadline is not None and time.monotonic() >= deadline
            )
            if solo and not passed and not cut and self.limited_until(executor) is None:
                with self.guard:
                    self.codex_off.add(who)
                said = f"{who}: probe failed · its checkers run on Claude"
                self.log.event("run", "codex", said)
            return passed
        finally:
            shutil.rmtree(scratch, ignore_errors=True)

    def lose(self, change: str, tag: str) -> None:
        """Count a lost race of `change`; the one at `RACES` in a row stops its version.

        Why: 0179-shared-main design D5.
        """
        with self.guard:
            lost = self.races[change] = self.races.get(change, 0) + 1
        if lost >= RACES:
            raise Stop(1, mflib.halts.race_limit(tag, RACES))

    def recover(self, change: str, url: str) -> bool:
        """Reset a lost race to origin when this run's one release merge is all it lost.

        Return whether it did. Any other divergence is left to halt the run.
        Why: 0179-shared-main design D5.
        """
        primary = self.primary
        tree = _worktrees(primary).get(change)
        default = _push_default(primary, url)
        tip = _origin_tip(primary, url, default)
        if tree is None or tip is None:
            return False
        _fetch_tip(primary, url, default, tip, [])
        local = _git(primary, "rev-parse", f"refs/heads/{default}").strip()
        if _history_ancestor(primary, tip, local):
            return False
        commits = _history(primary, "rev-list", "--first-parent", f"{tip}..{local}")
        head = _git(tree, "rev-parse", "HEAD").strip()
        if (
            _second_parents(primary, commits.split()) != {head}
            or len(commits.split()) != 1
            or not _merges_a_release(primary, commits, _release_tags(primary))
            or _maybe(primary, "symbolic-ref", "--short", "HEAD") != f"{default}\n"
            or _dirty(primary)
            or _dirty(tree)
        ):
            return False
        # `reset --hard` deletes an ignored file in the way of a tracked one.
        ignored = _git(
            primary, "ls-files", "-z", "--others", "--ignored", "--exclude-standard"
        )
        changed = _git(primary, "diff", "-z", "--name-only", local, tip)
        if set(ignored.split("\0")) & set(changed.split("\0")) - {""}:
            return False
        tag = _tag_of(primary, change) or change
        _git(primary, "reset", "--hard", tip)
        _git(primary, "tag", "-d", tag)
        _make_tags(primary, tip)
        self.log.event("run", "sync", mflib.halts.raced(tag))
        self.lose(change, tag)
        return True

    def push_left(self, tries: tuple[int, ...]) -> bool:
        """Push what a release merged and left; return False when that halted the run.

        Why: 0052-security-hardening design D9; 0053-sandbox-patch design D2;
        0062-offline-origin design D2.
        """
        for delay in tries:
            time.sleep(delay)
            try:
                _refuse_config_commands(self.primary)
                if self.pushes and (
                    changed := _config_changed(self.primary, self.git_state)
                ):
                    raise changed
                notes: list[str] = []
                if self.racing and (url := _read_url(self.primary, True)) is not None:
                    default = _push_default(self.primary, url)
                    if tip := _origin_tip(self.primary, url, default):
                        _fetch_tip(self.primary, url, default, tip, notes)
                unpushed = _unpushed(
                    self.primary,
                    first_read=True,
                    push_tags=self.tags,
                    start=self.fresh,
                    notes=notes,
                    on_bad=self.ledger_bad,
                )
            except Unreachable as down:
                self.waited(str(down))
                continue
            except Stop as stop:
                self.halt("run", str(stop))
                return False
            self.offline = False
            for note in notes:
                self.log.event("run", "sync", note)
            pushed = self.push(unpushed)
            if pushed is not None:
                return pushed
        self.offline = True
        try:
            if (base := _offline_base(self.primary)) is None:
                raise Stop(
                    1,
                    "conduct: halt — cannot read origin, and no offline base: a person"
                    " runs conduct.py anchor",
                )
            _foreign_commit(
                self.primary, base, _kept_default(self.primary), on_bad=self.ledger_bad
            )
        except Stop as stop:
            self.halt("run", str(stop))
            return False
        return True

    def push(self, unpushed: list[tuple[str, str]]) -> bool | None:
        """Push each `(ref, sha)`; return False when a refusal halted the run."""
        try:
            for ref, sha in unpushed:
                if ref.startswith("refs/heads/"):
                    _scan(self.primary, _offline_base(self.primary), sha)
        except Stop as stop:
            self.halt("run", str(stop))
            return False
        for ref, sha in unpushed:
            kind, name = ref.split("/", 2)[1:]
            for url in self.pushes:
                done = _remote(
                    self.primary,
                    *("push", "--no-verify", "--", url, f"{sha}:{ref}"),
                    timeout=PUSH_TIMEOUT,
                )
                if done.returncode != 0:
                    read = _remote(self.primary, "ls-remote", "--heads", "--", url)
                    if read.returncode != 0:
                        self.waited(_why(read))
                        return None
                    if (
                        self.racing
                        and kind == "heads"
                        and name == _push_default(self.primary, url)
                    ):
                        try:
                            recovered = self.recover(self.racing, url)
                        except Unreachable as down:
                            self.waited(str(down))
                            return None
                        if recovered:
                            raise Raced
                    self.halt(
                        "run", f"git push origin {name} failed, exit {done.returncode}"
                    )
                    return False
            self.log.event("run", "push", name)
            if kind == "heads":
                _git(self.primary, "update-ref", f"refs/remotes/origin/{name}", sha)
                _keep_base(self.primary, sha)
                _close_releases(self.primary, sha)
                for note in _unreserve(self.primary, self.pushes, sha):
                    self.log.event("run", "sync", note)
        return True

    def join(self, threads: dict[str, threading.Thread]) -> None:
        """Wait for every thread, taking requests, blocked and answered versions.

        Why: 0063-rejoin design D1;
        0071-ship-fixes design D4; 0085-self-healing-ship design D6, D7.
        """
        while True:
            self.take_requests(threads)
            self._unblock(threads)
            self.recheck(threads)
            deadline = time.monotonic() + REJOIN_POLL
            for thread in [thread for thread in threads.values() if thread.is_alive()]:
                thread.join(timeout=max(0, deadline - time.monotonic()))
            if any(thread.is_alive() for thread in threads.values()):
                continue
            if self.take_requests(threads):
                time.sleep(max(0, deadline - time.monotonic()))
                continue
            with self.guard:
                pending = bool(self.candidates)
            if not pending:
                return
            time.sleep(REJOIN_POLL)

    def migrate_layout(self) -> str | None:
        """Move each change's old-layout files into its folder; return why to halt.

        Why: 0080-minions-layout design
        D4, D6; 0095-converge-roles design D2; 0119-debt-paydown-3b design D4.
        """
        found = mflib.layout.old_files(self.primary)
        minions = mflib.layout.run_dir(self.primary)
        runs = mflib.layout.runs_dir(self.primary)
        stamps = sorted(runs.iterdir()) if runs.is_dir() else []
        folders = sorted(
            {minions / old.split("/")[0] for old in mflib.layout.OLD_LAYOUT}
        )
        olds = [
            *folders,
            runs,
            *(s for s in stamps if mflib.layout.OLD_STAMP.fullmatch(s.name)),
        ]
        for change, files in sorted(found.items()):
            folder = mflib.layout.change_dir(self.primary, change)
            links = [minions, *olds, folder.parent, folder, folder / "logs"]
            for link in [*links, *(old for old, _ in files)]:
                if link.is_symlink():
                    named = link.relative_to(self.primary)
                    return f"{named} is a link: a person settles what it names"
            named_by: dict[str, Path] = {}
            for old, new in files:
                if (other := named_by.setdefault(new, old)) != old:
                    return (
                        f"{other.relative_to(self.primary)} and"
                        f" {old.relative_to(self.primary)} both name"
                        f" {(folder / new).relative_to(self.primary)}:"
                        " a person settles which to keep"
                    )
            for old, new in files:
                if os.path.lexists(folder / new):
                    return (
                        f"{old.relative_to(self.primary)} and"
                        f" {(folder / new).relative_to(self.primary)} both stand:"
                        " a person settles which to keep"
                    )
        for change, files in sorted(found.items()):
            for old, new in files:
                where, _, name = new.rpartition("/")
                held = (mflib.layout.CHANGES, change, *([where] if where else []))
                state = mflib.layout.run_parts(self.primary)
                fd = _folder_fd(self.primary, *state, *held)
                try:
                    if old.is_dir():
                        os.rename(old, name, dst_dir_fd=fd)
                    else:
                        os.link(old, name, dst_dir_fd=fd, follow_symlinks=False)
                        if not stat.S_ISREG(os.lstat(name, dir_fd=fd).st_mode):
                            os.unlink(name, dir_fd=fd)
                            return (
                                f"{old.relative_to(self.primary)} became a link:"
                                " a person settles what it names"
                            )
                        old.unlink()
                finally:
                    os.close(fd)
            self.log.event("run", "move", f"{change}: {len(files)} files")
        return None

    def ship(self) -> int:
        """Run the loop; return 0 when every version shipped, else 1.

        Why: 0082-cut-station design D4.
        """
        self.seen = set()
        _requests(self.queue)
        cuts = _cuts(self.primary)
        self.seen |= set(cuts)
        takeable = {change for change, entry in cuts.items() if entry["halt"] is None}
        versions = [
            version
            for version in open_versions(self.primary)
            if version.change not in cuts
        ]
        worker = " · worker MF_SHIP_AGENT" if os.environ.get("MF_SHIP_AGENT") else ""
        names = " ".join(version.change for version in versions) or "none"
        names += f" · cuts {' '.join(cuts)}" if cuts else ""
        if self.log_push:
            self.log.after = self.push_log
        self.log.held = []
        self.fresh = True
        self.push_left(RETRIES)
        self.fresh = False
        # Why: a `Broken` from `describe` halts with the held events still in the log.
        release = _pin()["describe"]()
        held, self.log.held = self.log.held, None
        down = " · origin: unreachable — pushes wait" if self.offline else ""
        # A worker may link the folder elsewhere: a link lists nothing.
        standing = _entries(mflib.layout.grants_dir(self.primary), empty=False)
        grants = f" · grant {' '.join(standing)}" if standing else ""
        awake = (
            "" if os.environ.get("MF_SHIP_AGENT") else f" · {_hold_awake(os.getpid())}"
        )
        self.log.event(
            "run",
            "start",
            f"executor {self.executor} · permissions: sandbox{worker}{self.upgrade}"
            f" · versions {names}{grants}{down}{release}{awake}",
        )
        for note in self.upgrade_notes:
            self.log.event("run", "sync", note)
        for event in held:
            self.log.event(*event)
        if self.halts:
            self.log.event("run", "halt", self.closing())
            return 1
        if unkept := _keep_origin(self.primary):
            self.log.event("run", "unkept", unkept)
        if why := self.migrate_layout():
            self.halt("run", why)
            self.log.event("run", "halt", self.closing())
            return 1
        roots = [SKILLS_DIR, *_pin()["trees"]()]
        if why := (
            _fresh_tmp(self.primary)
            or _sync_scripts(self.primary, roots)
            or _fetch_locks(self.primary)
        ):
            self.halt("run", why)
            self.log.event("run", "halt", self.closing())
            return 1
        if not versions and not takeable:
            if cuts:
                self.cut_halts(cuts)
                self.log.event("run", "halt", self.closing())
                return 1
            self.log.event("run", "done", "nothing to ship")
            return 0
        try:
            self.lines = ship_lines(self.primary)
            self.read_plan(versions)
        except Stop as stop:
            self.halt("run", str(stop))
            self.log.event("run", "halt", self.closing())
            return 1
        stages: dict[str, tuple[str, str]] = {}
        # A version whose read halts, its log a link, halts alone after the probe.
        # Why: 0136-status-log converge card S2.
        unread: dict[str, str] = {}
        for version in versions:
            try:
                stages[version.change] = stage_of(
                    self.primary, version, self.skips_of(version.change)
                )
            except Stop as stop:
                unread[version.change] = str(stop)
        versions = [version for version in versions if version.change in stages]
        # A cap the run grants is not stuck. Why: 0070-cap-policy design D2, D3.
        takes = {
            version.change: self._would_grant(version, *stages[version.change])
            for version in versions
        }
        granted = any(grants for grants, _ in takes.values())
        # An `amend needed` halt its rescue may amend is not stuck either: its thread
        # starts for the entry rescue, one the models file skips none.
        # Why: 0085-self-healing-ship design D1.
        minions = mflib.layout.run_dir(self.primary)
        stuck = all(
            stage in STUCK
            and not (
                stage == "converge-halted"
                and change not in self.skips
                and _rescue_amends(minions, change, "converge", change in self.decides)
            )
            for change, (stage, _) in stages.items()
        )
        if not (granted or takeable) and stuck:
            for change, (stage, why) in stages.items():
                if stage == "waiting":
                    self.block(change, why.removeprefix("after ").split()[0])
                else:
                    self.halt(change, f"{stage} — {why}")
                    if refused := takes[change][1]:
                        self.halt(change, mflib.halts.replan(refused))
        else:
            cutters = (str(cuts[change]["executor"]) for change in takeable)
            for executor in self.executors(*cutters):
                self.probe(executor)
                if self.halts:
                    break
        halted = bool(self.halts)
        for change, why in unread.items():
            self.halt(change, why)
        cut_held: set[str] = set()
        if not halted:
            changes = [version.change for version in versions]
            at = {change: stage for change, (stage, _) in stages.items()}
            cut_held = self.hold_limited(changes, sorted(takeable), at)
        if not (halted or self.blocked):
            threads: dict[str, threading.Thread] = {}
            for version in versions:
                threads[version.change] = threading.Thread(
                    target=self.take, args=(version, threads), name=version.change
                )
            for thread in threads.values():
                thread.start()
            for change in sorted(takeable - cut_held):
                if self.room(threads):
                    self.unwait(change, cuts[change])
                    threads[change] = threading.Thread(
                        target=self.cut, args=(change, threads)
                    )
                    threads[change].start()
                else:
                    self.wait_cut(change, threads)
            self.seen -= set(self.waiting)
            self.cut_halts(cuts)
            self.join(threads)
        else:
            self.cut_halts(cuts)
        if self.offline and not self.stopped("run"):
            self.push_left((0,))
        if self.halts or self.blocked:
            self.log.event("run", "halt", self.closing())
            return 1
        released = " ".join(self.released)
        self.log.event(
            "run",
            "done",
            f"released {released}{self.decisions()}{self.supervisors()}"
            f"{self.replans()}{self.unpushed()}",
        )
        return 0


class Skipped(Exception):
    """Say the upgrade step skips; the message is its why."""


class PutBack(Stop):
    """Refuse the run: the step's branch could not be put back after a failed move."""


def _local_rel() -> str:
    """Return the moved run directory relative to the primary.

    e.g. → ".factory/local"
    """
    return f"{mflib.layout.FACTORY}/{mflib.layout.LOCAL}"


def _ignore_rel() -> str:
    """Return the factory ignore file relative to the primary: the pick reads it."""
    return f"{mflib.layout.FACTORY}/.gitignore"


def _ignores_local(text: str | None) -> bool:
    """Return whether the ignore file's `text` has the `/local/` line; None has not."""
    return text is not None and f"/{mflib.layout.LOCAL}/" in text.splitlines()


def _ignore_on_disk(primary: Path) -> str | None:
    """Return the ignore file's text on disk, None when it is unreadable or gone."""
    try:
        return (primary / _ignore_rel()).read_text()
    except (OSError, UnicodeDecodeError):
        return None


def _is_folder(path: Path) -> bool:
    """Return whether a folder stands at `path`, no link followed."""
    try:
        return stat.S_ISDIR(os.lstat(path).st_mode)
    except OSError:
        return False


def _in_the_way(primary: Path) -> str | None:
    """Return the first name in the way of the move, relative to the primary, or None.

    The gate's report alone, as a file, is in no way. e.g. `.factory/local/runs` made
    → ".factory/local/runs". Why: 0169-factory-local design D5, D6.
    """
    factory = primary / mflib.layout.FACTORY
    local = factory / mflib.layout.LOCAL
    if not os.path.lexists(factory):
        return None
    if not _is_folder(factory):
        return mflib.layout.FACTORY
    if not os.path.lexists(local):
        return None
    if not _is_folder(local):
        return _local_rel()
    try:
        held = sorted(os.listdir(local))
        gate = mflib.layout.TEST_REPORT
        report = held == [gate] and stat.S_ISREG(os.lstat(local / gate).st_mode)
    except OSError:
        return _local_rel()
    return f"{_local_rel()}/{held[0]}" if held and not report else None


def _move_wanted(primary: Path) -> bool:
    """Return whether the run state is to move: a folder at `.minions`, none in its way.

    Why: 0169-factory-local design D5.
    """
    return _is_folder(primary / mflib.layout.MINIONS) and _in_the_way(primary) is None


def _state_parts(primary: Path) -> tuple[str, ...]:
    """Return the parts of the folder that holds the run state now.

    e.g. → (".minions",) while the move is wanted, else `run_parts`
    Why: 0169-factory-local design D5.
    """
    if _move_wanted(primary):
        return (mflib.layout.MINIONS,)
    return mflib.layout.run_parts(primary)


def _state_claim(primary: Path) -> Path:
    """Return the run's claim in the folder that holds the run state now."""
    return primary.joinpath(*_state_parts(primary), mflib.layout.RUNS, "active")


def _upgrade_skip(primary: Path) -> str | None:
    """Return why the step skips by checks 4 to 8, in order, or None.

    Check 7 reads `HEAD` against the kept base, which a run's read keeps as origin's
    tip. Why: 0169-factory-local design D6.
    """
    if why := _tree_skip(primary):
        return why
    if _has_origin(primary):
        if (tip := _offline_base(primary)) is None:
            return "cannot read origin, and no offline base"
        if why := _tip_skip(primary, tip):
            return why
    return _set_skip(primary)


def _set_skip(primary: Path, rev: str = "HEAD") -> str | None:
    """Return why the commit's set on `rev` cannot be built, check 8, or None."""
    try:
        _upgrade_set(primary, rev)
    except Skipped as skipped:
        return str(skipped)
    return None


def _tree_skip(primary: Path) -> str | None:
    """Return why the step skips by checks 4 to 6, in order, or None."""
    if versions := open_versions(primary):
        return f"a version open: {' '.join(version.change for version in versions)}"
    tracked = _git(primary, "ls-files", "-z", "--", mflib.layout.MINIONS).split("\0")
    if tracked[0]:
        return f"{tracked[0]} is tracked"
    if _git(primary, "status", "--porcelain").strip():
        return "the tree is not clean"
    default = default_branch(primary)
    if (branch := _git(primary, "branch", "--show-current").strip()) != default:
        return f"HEAD is on {branch or 'no branch'}, not {default}"
    return None


def _tip_skip(primary: Path, tip: str) -> str | None:
    """Return why `HEAD` is away from origin's `tip`, check 7, or None at it."""
    default = default_branch(primary)
    head = _git(primary, "rev-parse", "HEAD").strip()
    if head == tip:
        return None
    if _ancestor(primary, head, tip):
        return f"{default} is behind origin's {tip[:7]}"
    if _ancestor(primary, tip, head):
        return f"{default} is past origin's {tip[:7]}"
    return f"{default} and origin's {tip[:7]} have diverged"


def _git_input(cwd: Path, text: str, *args: str) -> str:
    """Return a git command's stdout, `text` its stdin; a failure stops with exit 2."""
    try:
        done = subprocess.run(
            ["git", *NO_HOOKS, *args],
            cwd=cwd,
            input=text,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Stop(2, f"conduct: cannot run — git {args[0]}: {error}") from None
    if done.returncode != 0:
        raise Stop(2, f"conduct: cannot run — git {args[0]} failed: {_why(done)}")
    return done.stdout


def _literal(folder: str) -> str:
    r"""Return the allowlist's literal for a run folder.

    e.g. ".minions" → '''(?:^|/)\.minions/'''
    """
    return f"'''(?:^|/){re.escape(folder)}/'''"


def _allowlist(primary: Path, rev: str) -> str | None:
    """Return the allowlist's new text on `rev`, or None when it needs no edit.

    Each old literal gains the new one beside it; a file that spells the old folder
    another way, or breaks as TOML after the edit, is `Skipped`. Why: design D6, D7.
    """
    if (text := _show(primary, rev, ALLOWLIST)) is None:
        return None
    old, new = _literal(mflib.layout.MINIONS), _literal(_local_rel())
    if "�" in text:
        raise Skipped(f"{ALLOWLIST} is not UTF-8")
    if re.search(r"(?i)(?:\.|\[\.\])minions", text.replace(old, "")):
        raise Skipped(
            f"{ALLOWLIST} names {mflib.layout.MINIONS} in a form the step skips"
        )
    if old not in text or new in text:
        return None
    edited = text.replace(old, f"{old}, {new}")
    try:
        tomllib.loads(edited)
    except tomllib.TOMLDecodeError:
        raise Skipped(f"{ALLOWLIST} holds {old} where no list takes {new}") from None
    return edited


def _card_skip(primary: Path, rev: str) -> frozenset[str]:
    """Return the ids the old debt file must not bring back, as the release builds them.

    They are the ids `rev`'s history added or deleted under the debt folder, and those
    the changes' records name as taken out. Why: 0169-factory-local design D7.
    """
    rel = f"{mflib.layout.debt_rel()}/"
    named = mflib.debtfile.named
    log = ("log", "--format=", "--name-only", "-z")
    added = named(_git(primary, *log, "--diff-filter=A", rev, "--", rel))
    deleted = named(_git(primary, *log, "--diff-filter=D", rev, "--", rel))
    now = named(_git(primary, "ls-tree", "-r", "-z", "--name-only", rev, "--", rel))
    taken = mflib.marks.taken_out(mflib.marks.record(primary), set())
    return mflib.debtfile.skip_set(added, deleted - now, taken) | now


def _old_card_files(primary: Path, skip: frozenset[str]) -> dict[str, str]:
    """Return the text of each card file the old debt file adds, by path.

    An id in `skip` adds none. An unreadable file, or an id whose file name `CARD_NAME`
    does not match whole, is `Skipped`. Why: 0169-factory-local design D6 check 8, D7.
    """
    try:
        old = mflib.debtfile.old_cards(primary)
    except mflib.debtfile.Unreadable as unread:
        raise Skipped(f"debt: {unread.reason}") from None
    for ident in old:
        if not mflib.debtfile.CARD_NAME.fullmatch(mflib.layout.card_name(ident)):
            raise Skipped(f"the old debt file's id {ident} names no card file")
    return {_card_path(ident): text for ident, text in old.items() if ident not in skip}


def _card_path(ident: str) -> str:
    """Return the card `ident`'s file path relative to the primary."""
    return f"{mflib.layout.debt_rel()}/{mflib.layout.card_name(ident)}"


def _naming(primary: Path, rev: str) -> list[str]:
    """Return the tracked files on `rev` that name `.minions`, outside the archive.

    The changelog and the debt folder are outside it too. Why: 0169-factory-local D11.
    """
    out = _maybe(
        primary,
        *("grep", "-l", "-z", "-F", mflib.layout.MINIONS, rev, "--", "."),
        *(":!openspec/changes/archive", ":!CHANGELOG.md"),
        f":!{mflib.layout.debt_rel()}",
    )
    names = (name.removeprefix(f"{rev}:") for name in (out or "").split("\0"))
    return [name for name in names if name]


def _upgrade_set(primary: Path, rev: str = "HEAD") -> dict[str, str]:
    """Return the text of each path the step's commit on `rev` writes, by path.

    In order: the ignore file, the allowlist, each old card's file, the upgrade card.
    Check 8 is `Skipped`. Why: 0169-factory-local design D6, D7 and D11.
    """
    written: dict[str, str] = {}
    line = f"/{mflib.layout.LOCAL}/\n"
    held = _show(primary, rev, _ignore_rel())
    if held is None:
        written[_ignore_rel()] = line
    elif not _ignores_local(held):
        written[_ignore_rel()] = (
            held + ("" if held.endswith("\n") or not held else "\n") + line
        )
    if (allowlist := _allowlist(primary, rev)) is not None:
        written[ALLOWLIST] = allowlist
    skip = _card_skip(primary, rev)
    written |= _old_card_files(primary, skip)
    if mflib.layout.U1_ID not in skip and (files := _naming(primary, rev)):
        written[_card_path(mflib.layout.U1_ID)] = mflib.layout.u1_card(files)
    return written


def _upgrade_commit(primary: Path) -> str | None:
    """Return the step's commit, built off the branch, scanned and recorded, or None.

    None for a set with no path; a scan finding is a `Stop`, and nothing is recorded.
    Why: 0169-factory-local design D7.
    """
    written = _upgrade_set(primary)
    if not written:
        return None
    if not mflib.kept.moved_fits(sorted(written)):
        raise Skipped("the step's record would pass the bound it is read under")
    head = _git(primary, "rev-parse", "HEAD").strip()
    with mflib.layout.scratch() as scratch:
        env = {**os.environ, "GIT_INDEX_FILE": str(Path(scratch) / "index")}
        index = functools.partial(_run, primary, env=env)
        steps = [index("read-tree", head)]
        for path, text in written.items():
            blob = _git_input(
                primary, text, "hash-object", "-w", "--no-filters", "--stdin"
            )
            info = f"100644,{blob.strip()},{path}"
            steps.append(index("update-index", "--add", "--cacheinfo", info))
        steps.append(tree := index("write-tree"))
        if failed := next((done for done in steps if done.returncode != 0), None):
            raise Stop(2, f"conduct: cannot run — the step's index: {_why(failed)}")
    sha = _git(
        primary,
        *STEP_OPTIONS,
        *("commit-tree", tree.stdout.strip(), "-p", head),
        *("-m", mflib.commits.MOVE),
    ).strip()
    _scan(primary, head, sha)
    mflib.kept.keep_moved(primary, sha, head, sorted(written))
    return sha


def _take_out_report(primary: Path) -> None:
    """Remove a `.factory/local` that holds the gate's report alone, or nothing."""
    local = primary / mflib.layout.FACTORY / mflib.layout.LOCAL
    if _is_folder(local):
        with contextlib.suppress(FileNotFoundError):
            os.unlink(local / mflib.layout.TEST_REPORT)
        os.rmdir(local)


def _rename_state(primary: Path) -> None:
    """Move `.minions` to `.factory/local` in one call, through descriptors on no link.

    Why: 0169-factory-local design D8.
    """
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    root = os.open(primary, flags)
    try:
        factory = os.open(mflib.layout.FACTORY, flags, dir_fd=root)
        try:
            os.rename(
                mflib.layout.MINIONS,
                mflib.layout.LOCAL,
                src_dir_fd=root,
                dst_dir_fd=factory,
            )
        finally:
            os.close(factory)
    finally:
        os.close(root)


def _repair(primary: Path) -> list[str]:
    """Return a line when `git worktree repair` of the replays failed, else none."""
    replay = primary / mflib.layout.FACTORY / mflib.layout.LOCAL / "replay"
    folders = (
        sorted(str(path) for path in replay.iterdir()) if _is_folder(replay) else []
    )
    if not folders:
        return []
    done = _run(primary, "worktree", "repair", *folders)
    return [] if done.returncode == 0 else [f"worktree repair failed: {_why(done)}"]


def _upgrade_move(primary: Path, sha: str | None) -> list[str]:
    """Fast-forward to `sha`, move the folder, repair the replays; return the lines.

    No `sha` moves the folder alone. A failed move puts the branch back and is
    `Skipped`; a failed put-back stops with 2. Why: 0169-factory-local design D8.
    """
    old, new = mflib.layout.MINIONS, _local_rel()
    try:
        _take_out_report(primary)
    except OSError as error:
        raise Skipped(f"{new} cannot be taken out: {error.strerror}") from None
    parent = ""
    if sha is not None:
        parent = _git(primary, "rev-parse", "HEAD").strip()
        merged = _run(
            primary,
            *STEP_OPTIONS,
            "merge",
            "-q",
            "--ff-only",
            "--no-overwrite-ignore",
            sha,
        )
        if merged.returncode != 0:
            raise Skipped(f"the fast-forward failed: {_why(merged)}")
    try:
        _rename_state(primary)
    except OSError as error:
        why = f"the rename failed: {(error.strerror or str(error)).lower()}"
        if sha is None:
            raise Skipped(why) from None
        back = _run(primary, *STEP_OPTIONS, "reset", "-q", "--keep", parent)
        if back.returncode != 0:
            raise PutBack(
                2,
                f"run: cannot run — the upgrade's commit {sha[:7]} stands and {old} did"
                f" not move to {new}: {_why(back)}; a person resets the branch to"
                f" {parent[:7]}",
            ) from None
        raise Skipped(why) from None
    return _repair(primary)


def _move_alone(primary: Path) -> list[str]:
    """Move the folder where the ignore file stands; a failure is a `PutBack` of 2.

    The pick already names `.factory/local`, so a skip would leave the run's state in
    `.minions` and its claim beside it. Why: 0169-factory-local design D6.
    """
    try:
        return _upgrade_move(primary, None)
    except (Skipped, OSError) as error:
        raise PutBack(
            2,
            f"run: cannot run — {mflib.layout.MINIONS} did not move to {_local_rel()}"
            f" and the pick names it: {_skip_why(error)}",
        ) from None


def _upgrade_origin(primary: Path, notes: list[str]) -> None:
    """Read origin as a run's start reads it, its notes into `notes`; check 2.

    An unreachable origin reads the kept base, and none is `Skipped`; no origin goes on.
    Why: 0169-factory-local design D6.
    """
    if not _has_origin(primary):
        return
    try:
        _unpushed(
            primary, first_read=True, push_tags=_pushes_tags(), start=True, notes=notes
        )
    except Unreachable as down:
        if _offline_base(primary) is None:
            raise Skipped(f"cannot read origin, and no offline base: {down}") from None


def _upgrade(primary: Path, notes: list[str]) -> str:
    """Run the upgrade step; return the start line's part, "" with nothing to move.

    Each check skips, naming why, and the run goes on with `.minions`.
    Why: 0169-factory-local design D6, D7 and D8.
    """
    old, new = mflib.layout.MINIONS, _local_rel()
    renamed = f" · upgrade renamed {old} to {new}"
    if not _is_folder(primary / old):
        return ""
    try:
        if _move_wanted(primary) and _ignores_local(_ignore_on_disk(primary)):
            notes += _move_alone(primary)
            return renamed
        _refuse_config_commands(primary)
        _upgrade_origin(primary, notes)
        if (entry := _in_the_way(primary)) is not None:
            raise Skipped(f"{entry} stands")
        if _ignores_local(_ignore_on_disk(primary)):
            notes += _move_alone(primary)
            return renamed
        if why := _upgrade_skip(primary):
            raise Skipped(why)
        if (sha := _upgrade_commit(primary)) is None:
            return ""
        notes += _upgrade_move(primary, sha)
    except PutBack:
        raise
    except (Skipped, Stop, OSError) as error:
        return f" · upgrade skipped — {_skip_why(error)}"
    return f" · upgrade moved {old} to {new} at {sha[:7]}"


def _skip_why(error: Exception) -> str:
    """Return a skip's why on one line: a `Stop`'s text after `conduct: halt — `.

    Its reasons are joined by `, `, never ` · `. Why: 0169-factory-local design D6.
    """
    text = str(error).removeprefix("conduct: halt — ")
    return ", ".join(text.splitlines()).replace(" · ", ", ")


def _dry_tip(primary: Path) -> str | None:
    """Return origin's default tip by a plain `ls-remote`, the kept base when unread.

    No origin gives None; no tip and no kept base is `Skipped`.
    """
    if not _has_origin(primary):
        return None
    default = default_branch(primary)
    if url := _read_url(primary, first_read=True):
        ref = f"refs/heads/{default}"
        done = _remote(primary, "ls-remote", "--", url, ref)
        if done.returncode == 0:
            listed = done.stdout.splitlines()
            for sha, _, name in (line.partition("\t") for line in listed):
                if name == ref:
                    return sha
            raise Skipped(f"origin has no {default}: a person pushes it first")
    if (base := _offline_base(primary)) is None:
        raise Skipped("cannot read origin, and no offline base")
    return base


def _replay_lines(primary: Path) -> list[str]:
    """Return a line for each replay folder `git worktree repair` would read."""
    replay = primary / mflib.layout.MINIONS / "replay"
    names = sorted(os.listdir(replay)) if _is_folder(replay) else []
    return [f"upgrade: repair {_local_rel()}/replay/{name}" for name in names]


def _path_lines(path: str, held: str | None, text: str) -> list[str]:
    """Return the dry run's lines for one path of the set: its state and its text.

    `held` is the path's text at the rev, None for a new path. The allowlist shows each
    line before and after, a card file its id, the rest their text.
    """
    lines = [f"upgrade: {path} {'new' if held is None else 'edited'}"]
    if held is not None and text.startswith(held) and text != held:
        lines += [
            f"upgrade: {path} adds {add.strip()}"
            for add in text[len(held) :].splitlines()
        ]
    elif held is not None:
        pairs = zip(held.splitlines(), text.splitlines(), strict=True)
        for was, now in (pair for pair in pairs if pair[0] != pair[1]):
            lines.append(f"upgrade: {path} before {was.strip()}")
            lines.append(f"upgrade: {path} after {now.strip()}")
    elif path.startswith(f"{mflib.layout.debt_rel()}/"):
        card = mflib.layout.card_ident(Path(path).name)
        lines.append(f"upgrade: {path} holds the card {card}")
    else:
        lines.append(f"upgrade: {path} holds {text.strip()}")
    return lines


def _dry_lines(primary: Path) -> list[str]:
    """Return the lines of a move the step would make; a skip is `Skipped` or a `Stop`.

    Why: 0169-factory-local design D9.
    """
    _refuse_config_commands(primary)
    tip = _dry_tip(primary)
    if (entry := _in_the_way(primary)) is not None:
        raise Skipped(f"{entry} stands")
    head = _git(primary, "rev-parse", "HEAD").strip()
    lines: list[str] = []
    rev = "HEAD"
    checked = tip
    if tip is not None and tip != head:
        if _maybe(primary, "cat-file", "-e", f"{tip}^{{commit}}") is None:
            lines.append(f"upgrade: a fetch and a fast-forward to {tip[:7]} come first")
            checked = None
        elif _ancestor(primary, head, tip):
            lines.append(f"upgrade: a fast-forward to origin's {tip[:7]} comes first")
            rev, checked = tip, None
    if _ignores_local(_show(primary, rev, _ignore_rel())):
        return lines + _replay_lines(primary)
    if why := _tree_skip(primary) or (checked and _tip_skip(primary, checked)):
        raise Skipped(why)
    written = _upgrade_set(primary, rev)
    if not mflib.kept.moved_fits(sorted(written)):
        raise Skipped("the step's record would pass the bound it is read under")
    for path, text in written.items():
        lines += _path_lines(path, _show(primary, rev, path), text)
        if path == _card_path(mflib.layout.U1_ID):
            named = mflib.layout.u1_files(_naming(primary, rev))
            lines += [f"upgrade: {path} lists {name}" for name in named]
    lines += _replay_lines(primary)
    pushes = (_kept_origin(primary) or _urls(primary))[1]
    if pushes:
        carried = f"to {', '.join(pushes)} {default_branch(primary)}"
        lines.append(f"push: the run's start push carries it {carried}")
    else:
        lines.append("push: no origin — the commit stays here")
    return lines


def _upgrade_dry(primary: Path) -> int:
    """Print what the step would do; exit 0 for a move, 1 for a skip.

    A `Stop` of 2, a failed git call, passes out. It takes no claim, no lock.
    Why: 0169-factory-local design D9.
    """
    old, new = mflib.layout.MINIONS, _local_rel()
    try:
        if _move_wanted(primary) and _ignores_local(_ignore_on_disk(primary)):
            lines = _replay_lines(primary)
        else:
            lines = _dry_lines(primary)
    except (Skipped, Stop, OSError) as error:
        if isinstance(error, Stop) and error.code == 2:
            raise
        print(f"upgrade: would skip — {_skip_why(error)}")
        return 1
    print(f"upgrade: would move {old} to {new}")
    for line in lines:
        print(line)
    return 0


def upgrade(cwd: Path, dry_run: bool) -> int:
    """Run the upgrade step once from the primary, under the claim and the queue's lock.

    `dry_run` prints what it would do instead. Why: 0169-factory-local design D9.
    """
    primary = primary_of(cwd)
    top = _maybe(cwd, "rev-parse", "--show-toplevel")
    if top is None or Path(top.strip()).resolve() != primary:
        raise Stop(2, "upgrade: cannot run — the cwd is not the primary checkout")
    if not _is_folder(primary / mflib.layout.MINIONS):
        print(f"upgrade: nothing to move — no folder at {mflib.layout.MINIONS}")
        return 0
    if dry_run:
        return _upgrade_dry(primary)
    if not (started := mflib.platform.process(os.getpid(), "lstart")):
        raise Stop(2, "upgrade: cannot run — ps cannot read this run's start time")
    _runs_folder(primary, "upgrade")
    active = _state_claim(primary)
    named = active.relative_to(primary).as_posix()
    if _claim(active) == "stale":
        _clear(active)
    try:
        mflib.claim.take(active)
    except FileExistsError:
        raise Stop(2, f"upgrade: cannot run — a run is live: {named} exists") from None
    except OSError as error:
        raise Stop(2, f"upgrade: cannot run — {named}: {error.strerror}") from None
    notes: list[str] = []
    try:
        mflib.claim.mark(active, started, os.getpid())
        try:
            with _queue_lock(primary):
                part = _upgrade(primary, notes)
        finally:
            active = _state_claim(primary)
    finally:
        mflib.claim.remove(active)
    for note in notes:
        print(f"upgrade: {note}")
    said = part.removeprefix(" · upgrade ") or "nothing to move"
    print(f"upgrade: {said}")
    return 1 if said.startswith("skipped") else 0


def run(cwd: Path, executor: str, detach: bool) -> int:
    """Start the loop, claimed by `.minions/runs/active`; detached, return at once.

    Why: 0068-pinned-release design D2 and D3; 0082-cut-station design D2.
    """
    pin = _pin()
    mark = mflib.kept.mark_live(primary_of(cwd), os.getpid(), os.getppid())
    try:
        primary = preconditions(cwd, executor)
        cap = _cap()
        budget = _budget()
        tags = _pushes_tags()
        log_push = _pushes_log()
        if not (started := mflib.platform.process(os.getpid(), "lstart")):
            raise Stop(2, "run: cannot run — ps cannot read this run's start time")
        moving = _is_folder(primary / mflib.layout.MINIONS)
        _runs_folder(primary, "run")
        active = _state_claim(primary)
        if _claim(active) == "stale":
            _clear(active)
    except (Stop, mflib.kept.Broken):
        mflib.kept.unmark(mark, os.getpid())
        raise
    if detach:
        print(f"run: started · pid {_detach(primary, executor).pid}")
        return 0
    try:
        mflib.claim.take(active)
    except FileExistsError:
        mflib.kept.unmark(mark, os.getpid())
        raise Stop(
            2, "run: cannot run — a run is live: .minions/runs/active exists"
        ) from None
    except OSError as error:
        mflib.kept.unmark(mark, os.getpid())
        raise Stop(
            2, f"run: cannot run — .minions/runs/active: {error.strerror}"
        ) from None
    seen: set[str] | None = None
    notes: list[str] = []
    part = ""
    try:
        mflib.claim.mark(active, started, os.getpid())
        if moving:
            # why: the step moves the claim; `_close` closes the moved one. 0169 D5.
            try:
                with _queue_lock(primary):
                    part = _upgrade(primary, notes)
            finally:
                active = _state_claim(primary)
        _record_repo(primary)
        conductor = Run(primary, executor)
        conductor.upgrade = part
        conductor.upgrade_notes = notes
        conductor.cap = cap
        conductor.budget = budget
        conductor.tags = tags
        conductor.log_push = log_push
        try:
            code = conductor.ship()
        # why: a conductor failure is logged as the run's halt, never a traceback.
        except Exception as error:  # noqa: BLE001
            held, conductor.log.held = conductor.log.held, None
            try:
                for event in held or []:
                    conductor.log.event(*event)
                conductor.log.event(
                    "run",
                    "halt",
                    f"conduct.py failed: {error}{mflib.runlog.cause_suffix('run')}",
                )
            except OSError as unwritten:
                raise _unwritable(conductor.log.path, unwritten) from None
            # why: 0159-kept design D7
            code = 2 if isinstance(error, mflib.kept.Broken) else 1
        seen = conductor.handled()
        ended = "done" if code == 0 else "halt"
        print(f"run: {ended} · .minions/runs/{conductor.log.stamp}.md")
        return code
    finally:
        try:
            if moved := pin["move"](mark):
                print(moved)
                if moved.startswith("pin: moved to") and (
                    why := _sync_scripts(primary, pin["trees"]())
                ):
                    print(f"run: {why}")
        finally:
            mflib.kept.unmark(mark, os.getpid())
            _close(primary, active, executor, seen)


def _detach(primary: Path, executor: str) -> subprocess.Popen[bytes]:
    """Start a run in a new session, its output in `.minions/runs/detached.log`."""
    with _detached_log(primary).open("a") as sink:
        return subprocess.Popen(
            [sys.executable, str(Path(__file__).resolve()), "run"]
            + ["--executor", executor],
            cwd=primary,
            stdin=subprocess.DEVNULL,
            stdout=sink,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )


def _detached_log(primary: Path) -> Path:
    """Return the detached run's log in the folder that holds the run state now."""
    return primary.joinpath(*_state_parts(primary), mflib.layout.RUNS, "detached.log")


def _start_run(primary: Path, executor: str) -> int:
    """Detach a run and wait until it holds its claim or has ended; return its pid.

    Why: 0082-cut-station
    design D2.
    """
    log = _detached_log(primary)
    log.parent.mkdir(parents=True, exist_ok=True)
    size = log.stat().st_size if log.is_file() else 0
    child = _detach(primary, executor)
    deadline = time.monotonic() + CLAIM_SECONDS
    while _claim(_state_claim(primary)) != "live":
        if child.poll() is not None or time.monotonic() >= deadline:
            # why: the child's step may have moved the folder. 0169 design D5.
            with _detached_log(primary).open("rb") as file:
                file.seek(size)
                lines = file.read().decode(errors="replace").splitlines()
            if any(line.startswith(("run: done", "run: halt")) for line in lines):
                return child.pid
            last = lines[-1] if lines else "no line in .minions/runs/detached.log"
            raise Stop(2, f"the run did not start — {last}")
        time.sleep(0.1)
    return child.pid


def _close(primary: Path, active: Path, executor: str, seen: set[str] | None) -> None:
    """Remove the claim under the queue lock, then start the next run when one waits.

    Why: 0082-cut-station design D2.
    """
    try:
        with _queue_lock(primary):
            mflib.claim.remove(active)
            if seen is None:
                return
            unread = any(
                entry["halt"] is None and change not in seen
                for change, entry in _cuts(primary).items()
            )
            if not (unread or mflib.queue.requested(mflib.layout.queue_dir(primary))):
                return
            pid = _start_run(primary, executor)
    except mflib.claim.Refused as refused:
        print(_refused(refused))
        return
    except Stop as stop:
        try:
            if mflib.claim.present(active):
                mflib.claim.remove(active)
        except mflib.claim.Refused as refused:
            print(_refused(refused))
        print(stop)
        return
    print(f"run: next started · pid {pid}")


def stop_run(cwd: Path) -> str:
    """End the live run: the conductor first, so it spawns nothing more.

    Why:
    0051-reliability-paydown design D5.
    """
    primary = primary_of(cwd)
    runs = mflib.layout.runs_dir(primary)
    active = mflib.layout.claim_file(primary)
    if (pid := _conductor(active)) is None:
        return "stop: none — no run is live"
    try:
        os.kill(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    except PermissionError as error:
        raise Stop(2, f"stop: cannot run — the conductor survives: {error}") from None
    try:
        _clear(active)
    except Stop as stop:
        try:
            mflib.runlog.stop(runs)
        except OSError as error:
            raise _unwritable(mflib.runlog.newest(runs), error, f" · {stop}") from None
        raise Stop(stop.code, f"stop: conductor stopped · {stop}") from None
    try:
        log = mflib.runlog.stop(runs)
    except OSError as error:
        raise _unwritable(mflib.runlog.newest(runs), error) from None
    if log is None:
        return "stop: stopped · no run log"
    return f"stop: stopped · .minions/runs/{log.name}"


def _unwritable(log: Path | None, error: OSError, after: str = "") -> Stop:
    """Return the `Stop` of exit 2 that names the run log a write could not reach.

    Why: 0150-debt-paydown-5 design D13.
    e.g. "stop: cannot write .minions/runs/20261101-100000.md · Not a directory"
    """
    name = log.name if log else "the run log"
    reason = error.strerror or error
    return Stop(2, f"stop: cannot write .minions/runs/{name} · {reason}{after}")


def _ship_file() -> tuple[Path, dict[str, Any]]:
    """Return the operator's `ship.toml` path and its data, empty for no file.

    e.g. `~/.config/minionsfactory/ship.toml`. Why: 0132-cloud-run design D1.
    """
    path = mflib.layout.ship_file()
    try:
        return path, mflib.kept.ship_data()
    except mflib.kept.Broken as error:
        raise Stop(2, f"{path}: {error.phrase}") from None


def _cap() -> int | None:
    """Return the `in_flight` cap of the operator's `ship.toml`, None when none is set.

    e.g. `[queue]` holding `in_flight = 2` gives 2. Why: 0129-queue-cap design D1.
    """
    path, data = _ship_file()
    try:
        return mflib.kept.ship_cap(data)
    except mflib.kept.Broken as error:
        raise Stop(2, f"{path}: {error.phrase}") from None


def _budget() -> float | None:
    """Return `run_usd` of `[budget]` in the operator's `ship.toml`, None for no cap.

    Why: 0182-cloud-line design D24.
    """
    path, data = _ship_file()
    try:
        return mflib.kept.ship_budget(data)
    except mflib.kept.Broken as error:
        raise Stop(2, f"{path}: {error.phrase}") from None


def _pushes_tags() -> bool:
    """Return whether this machine pushes tags: `tags` under `[push]` in `ship.toml`.

    No table and no key give True. Why: 0132-cloud-run design D1
    """
    path, data = _ship_file()
    try:
        return mflib.kept.ship_tags(data)
    except mflib.kept.Broken as error:
        raise Stop(2, f"{path}: {error.phrase}") from None


def _pushes_log() -> bool:
    """Return whether this machine pushes its run log: `log` under `[push]`.

    No table and no key give False. Why: 0182-cloud-line design D24.
    """
    path, data = _ship_file()
    try:
        return mflib.kept.ship_log(data)
    except mflib.kept.Broken as error:
        raise Stop(2, f"{path}: {error.phrase}") from None


def _brief_of(primary: Path, change: str) -> str | None:
    """Return the brief path a passed cut recorded for `change`, while it names a file.

    The record stands in the home queue, where no worker writes; a version cut by
    hand has none. Why: 0090-supervisor-merge design D1.
    """
    named = mflib.queue.brief(primary, change)
    return named if named and Path(named).is_file() else None


def _supervise_prompt(primary: Path, change: str, replan: bool = False) -> str:
    """Return the supervisor's prompt, naming the brief `_brief_of` reads.

    e.g. "… with decide=recommended and replan=yes and brief=/b/brief.md."
    """
    named = _brief_of(primary, change)
    brief = f" and brief={named}" if named else ""
    again = " and replan=yes" if replan else ""
    return PROMPTS["supervise"].format(change=change, replan=again, brief=brief)


@contextlib.contextmanager
def _queue_lock(primary: Path) -> Iterator[None]:
    """Hold the queue's lock, blocking; the kernel drops it when its process ends.

    Why: 0082-cut-station design D2.
    """
    try:
        with mflib.queue.lock(primary):
            yield
    except mflib.queue.Refused as error:
        raise Stop(
            2,
            f"conduct: cannot run — the home folder refuses the queue:"
            f" {error.strerror}; run it outside a sandbox",
        ) from None


def _cuts(primary: Path) -> dict[str, dict[str, Any]]:
    """Return each queued cut's entry by its id, in id order.

    An entry that cannot be read as an `mflib.queue.Entry` holds only its halt.
    e.g. {"0003-a": {"bump": "minor", …, "halt": None}}
    """
    return mflib.queue.entries(primary)


@functools.cache
def _markdown() -> "MarkdownIt":
    """Return the CommonMark parser, GFM tables on, imported on its first call.

    The import waits: `pin.py` and the escape drill load this script with no package
    installed. Why: 0103-fewer-rounds design D6.
    """
    from markdown_it import MarkdownIt  # noqa: PLC0415

    return MarkdownIt("commonmark").enable("table")


def _read(text: str) -> tuple[list[str], list["Token"]]:
    r"""Return a document's source lines and its tokens.

    Lines split at `\r\n`, `\r` or `\n`, as CommonMark's do, so a token's `map` indexes
    them. Why: 0103-fewer-rounds design D6.
    """
    return re.split(r"\r\n|\r|\n", text), _markdown().parse(text)


def _span(token: "Token") -> range:
    """Return the source lines a block token spans, none for a token with no map."""
    start, end = token.map or (0, 0)
    return range(start, end)


def _fold(line: str) -> str:
    """Return the letters and digits a line renders as, tags dropped, case-folded.

    e.g. "<h2>D&#101;pendencies</h2>" → "dependencies"
    """
    text = html.unescape(re.sub(r"<[^>]*>", "", line))
    return "".join(char for char in text if char.isalnum()).casefold()


def _headed(text: str, heading: str) -> bool:
    """Return whether `heading` stands at most once, as an ATX `h2` written so.

    A look-alike or an open fence fails it. Why: 0103-fewer-rounds design D6.
    """
    lines, tokens = _read(text)
    code: set[int] = set()
    checked: set[int] = set()
    exact: set[int] = set()
    for token in tokens:
        span = _span(token)
        if token.type in ("fence", "code_block"):
            code.update(span)
            # A closed fence spans its content and its two marker lines.
            if token.type == "fence" and len(span) != token.content.count("\n") + 2:
                return False
        elif token.type == "html_block":
            checked.update(span)
        elif token.type == "heading_open":
            checked.add(span.start)
            if (
                token.tag == "h2"
                and token.markup == "##"
                and lines[span.start] == heading
            ):
                exact.add(span.start)
    checked.update(n for n, line in enumerate(lines) if INLINE_HEADING.search(line))
    other = [n for n in checked - code - exact if _fold(lines[n]) == _fold(heading)]
    return len(exact) <= 1 and not other


def _cells(line: str) -> int:
    r"""Return how many cells a table row's source line holds, GFM's way.

    Why: 0103-fewer-rounds design D6.
    """
    parts = re.split(r"(?<!\\)\|", line.strip())
    return len(parts) - (parts[0] == "") - (len(parts) > 1 and parts[-1] == "")


def _boundary(token: "Token") -> bool:
    """Return whether a token ends a section: an `h1` or `h2`, or HTML opening one."""
    if token.type == "heading_open":
        return token.tag in ("h1", "h2")
    return token.type == "html_block" and bool(
        BLOCK_HEADING.match(token.content.lstrip())
    )


def _rows(text: str, heading: str) -> list[list[str]] | None:
    """Return `heading`'s table, header first; [] for no section or one `None.`.

    Anything else, an empty section too, is None. Why: 0103-fewer-rounds design D6.
    """
    lines, tokens = _read(text)
    start = next(
        (
            i
            for i, token in enumerate(tokens)
            if token.type == "heading_open"
            and token.level == 0
            and token.tag == "h2"
            and token.markup == "##"
            and lines[_span(token).start] == heading
        ),
        None,
    )
    if start is None:
        return []
    blocks: list[int] = []
    for i, token in enumerate(tokens[start + 3 :], start + 3):
        if token.level or token.nesting < 0:
            continue
        if _boundary(token):
            break
        blocks.append(i)
    if len(blocks) != 1:
        return None
    first = tokens[blocks[0]]
    if first.type == "paragraph_open":
        return [] if tokens[blocks[0] + 1].content == "None." else None
    if first.type != "table_open":
        return None
    rows: list[list[str]] = []
    starts: list[int] = []
    for token in tokens[blocks[0] :]:
        if token.type == "table_close":
            break
        if token.type == "tr_open":
            rows.append([])
            starts.append(_span(token).start)
        elif token.type == "inline":
            rows[-1].append(token.content.strip(" `"))
    wide = any(
        len(row) != len(rows[0]) or _cells(lines[at]) > len(rows[0])
        for row, at in zip(rows, starts, strict=True)
    )
    return None if wide else rows


def _approved(text: str, slug: str) -> list[list[str]] | None:
    """Return `[package, constraint]` per `## Dependencies` row whose item is `slug`.

    None for a section out of shape. Why: 0091-cut-halts design D3.
    """
    rows = _rows(text, DEPENDENCIES)
    if rows is None or rows[:1] not in ([], [APPROVED]):
        return None
    return [
        [package, constraint]
        for item, package, constraint, _ in rows[1:]
        if item == slug
    ]


def _approval(path: Path, slug: str, command: str) -> list[list[str]]:
    """Return the packages the brief at `path` approves for `slug`, or stop with 2."""
    try:
        text = path.read_text()
    except (OSError, UnicodeDecodeError):
        raise Stop(
            2, f"{command}: cannot run — the brief {path} cannot be read"
        ) from None
    if (approved := _approved(text, slug)) is None:
        raise Stop(
            2,
            f"{command}: cannot run — the brief's ## Dependencies is neither None."
            " nor a table of item · package · constraint · why",
        )
    return approved


def _plain_row(package: str, constraint: str) -> bool:
    """Return whether a `## Dependencies` row is plain, as its ecosystem reads it.

    e.g. `("npm:vue", "3.5.43")` is plain, `("npm:vue", "^3.5.43")` is not.
    Why: 0121-ui-prepare design D1.
    """
    if package.startswith(NPM_PREFIX):
        return bool(
            NPM_NAME.fullmatch(package.removeprefix(NPM_PREFIX))
            and NPM_VERSION.fullmatch(constraint)
        )
    return bool(PACKAGE.fullmatch(package) and SPECIFIER.fullmatch(constraint))


def _npm_env(scratch: Path) -> dict[str, str]:
    """Return the environment of an npm fetch: no npm setting or token, home `scratch`.

    Why: 0121-ui-prepare design D2.
    """
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.lower().startswith("npm_config_")
        and not name.startswith("NPM_")
        and name not in TOKENS
    }
    env["HOME"] = env["TMPDIR"] = str(scratch)
    return env


def _fetch_run(
    argv: list[str],
    cwd: Path,
    writes: list[Path],
    env: dict[str, str],
    timeout: float,
) -> subprocess.CompletedProcess[str]:
    """Run `argv` under the OS sandbox with the network open, writing in `writes` alone.

    No OS sandbox stops with 2. Why: 0121-ui-prepare design D3.
    """
    policy = _policy(writes, Path.home(), network=True)
    if not mflib.platform.has_sandbox():
        raise _no_sandbox()
    return subprocess.run(
        [*mflib.platform.confine(policy), *argv],
        cwd=cwd,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )


def _scratch_folder(primary: Path, command: str) -> Path:
    """Return a fresh folder in the primary's `.minions/tmp`; a link stops with 2."""
    scratch = mflib.layout.run_dir(primary) / "tmp"
    try:
        os.close(_folder_fd(primary, *mflib.layout.run_parts(primary), "tmp"))
        return Path(tempfile.mkdtemp(dir=scratch))
    except OSError as error:
        raise Stop(
            2, f"{command}: cannot run — scratch folder {scratch}: {error}"
        ) from error


def _npm_tree(scratch: Path) -> dict[tuple[str, str], bool]:
    """Return each installed package of `scratch`: (name, version) → has install script.

    An unreadable tree lists none. Why: 0121-ui-prepare design D2.
    """
    try:
        packages = json.loads(
            (scratch / "node_modules" / ".package-lock.json").read_text()
        )["packages"]
        return {
            (key.rsplit("node_modules/", 1)[-1], entry["version"]): bool(
                entry.get("hasInstallScript")
            )
            for key, entry in packages.items()
            if "version" in entry
        }
    except (OSError, ValueError, LookupError, AttributeError, TypeError):
        return {}


def _npm_flags(scratch: Path, cache: Path) -> list[str]:
    """Build the flags every npm fetch runs under, apart from the operator's settings.

    Why: 0121-ui-prepare design D2.
    """
    before = time.strftime(
        "%Y-%m-%d", time.gmtime(time.time() - NPM_QUIET_DAYS * 24 * 3600)
    )
    flags = ["--ignore-scripts", "--no-audit", "--no-fund"]
    # npm refuses one path as both configs: each is its own absent scratch file.
    flags += ["--registry", NPM_REGISTRY, "--userconfig", str(scratch / "user.npmrc")]
    flags += ["--globalconfig", str(scratch / "global.npmrc"), "--cache", str(cache)]
    return [*flags, "--before", before]


def _npm_run(
    args: list[str], what: str, scratch: Path, cache: Path, command: str
) -> None:
    """Run `npm <args>` in `scratch` under the fetch's flags; a failure stops with 2.

    Why: 0121-ui-prepare design D2.
    """
    try:
        done = _fetch_run(
            ["npm", *args, *_npm_flags(scratch, cache)],
            scratch,
            [scratch, cache],
            _npm_env(scratch),
            PREFETCH_SECONDS,
        )
    except (subprocess.TimeoutExpired, OSError) as error:
        why = error.strerror if isinstance(error, OSError) else "timed out"
        raise Stop(
            2, f"{command}: cannot run — fetching {what} failed: {why}"
        ) from None
    if done.returncode != 0:
        raise Stop(
            2,
            f"{command}: cannot run — fetching {what} failed: exit {done.returncode}",
        )


def _fetch_npm(primary: Path, rows: list[list[str]], command: str) -> list[str]:
    """Fetch the default branch's locks and the npm `rows` into the cache; list the new.

    Returns `npm: new <name> <version>` per new package. Why: 0121-ui-prepare design D2.
    """
    approved = [row for row in rows if row[0].startswith(NPM_PREFIX)]
    default = default_branch(primary)
    listed = _maybe(primary, "ls-tree", "-r", "--name-only", default) or ""
    locks = [path for path in listed.splitlines() if path.split("/")[-1] == LOCK_FILE]
    if not locks and not approved:
        return []
    if shutil.which("npm") is None:
        raise Stop(2, f"{command}: cannot run — npm is not on PATH")
    try:
        cache = mflib.layout.run_dir(primary) / "npm-cache"
        os.close(_folder_fd(primary, *mflib.layout.run_parts(primary), "npm-cache"))
    except OSError as error:
        raise Stop(2, f"{command}: cannot run — npm cache {cache}: {error}") from error
    sources = [
        (
            lock,
            _show(primary, default, lock.removesuffix(LOCK_FILE) + "package.json"),
            _show(primary, default, lock),
        )
        for lock in locks
    ] or [("npm", None, None)]
    new: dict[tuple[str, str], bool] = {}
    for label, manifest, lock in sources:
        scratch = _scratch_folder(primary, command)
        try:
            (scratch / "package.json").write_text(manifest or "{}")
            if lock:
                (scratch / LOCK_FILE).write_text(lock)
                _npm_run(["ci"], label, scratch, cache, command)
            held = _npm_tree(scratch)
            for package, version in approved:
                name = f"{package.removeprefix(NPM_PREFIX)}@{version}"
                _npm_run(
                    ["install", "--no-save", name], package, scratch, cache, command
                )
                # The next install prunes this unsaved row, so read the tree now.
                new |= {
                    key: new.get(key, False) or script
                    for key, script in _npm_tree(scratch).items()
                    if key not in held
                }
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    return [
        f"npm: new {name} {version}" + (" · install script" if script else "")
        for (name, version), script in sorted(new.items())
    ]


def _prefetch(primary: Path, rows: list[list[str]]) -> list[str]:
    """Fetch each approved row's package into the primary's caches; list the new npm.

    A wheel goes to the uv cache, an npm row and each lock to `.minions/npm-cache`.
    Why: 0110-gate-hardening design D4; 0121-ui-prepare design D2.
    """
    for package, constraint in rows:
        if not _plain_row(package, constraint):
            plain = (
                f"{NPM_PREFIX}<name> at an exact version"
                if package.startswith(NPM_PREFIX)
                else "a package name and a plain version specifier"
            )
            raise Stop(
                2,
                f"cut: cannot run — the brief's row {package} {constraint} is not"
                f" {plain}",
            )
    env = _operator_env()
    env["UV_CACHE_DIR"] = str(mflib.layout.run_dir(primary) / "uv-cache")
    for package, constraint in rows:
        if package.startswith(NPM_PREFIX):
            continue
        target = _scratch_folder(primary, "cut")
        command = ["uv", "pip", "install", "--no-config", "--no-build"]
        command += ["--default-index", PYPI_INDEX, "--target", str(target)]
        try:
            done = subprocess.run(
                [*command, f"{package}{constraint}"],
                capture_output=True,
                encoding="utf-8",
                errors="replace",
                env=env,
                timeout=PREFETCH_SECONDS,
            )
        except (subprocess.TimeoutExpired, OSError) as error:
            why = error.strerror if isinstance(error, OSError) else "timed out"
            raise Stop(
                2, f"cut: cannot run — fetching {package} failed: {why}"
            ) from None
        finally:
            shutil.rmtree(target, ignore_errors=True)
        if done.returncode != 0:
            raise Stop(
                2,
                f"cut: cannot run — fetching {package} failed: exit {done.returncode}",
            )
    return _fetch_npm(primary, rows, "cut")


def _rows_hash(rows: list[list[str]]) -> str:
    """Return the sha256 of `rows` as JSON: the hash a rejoin's `--yes` names.

    Why: 0091-cut-halts design D3.
    """
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()


def _models_text(brief: Path, slug: str) -> str:
    """Return the models file `brief_check.py --models` prints for `slug`.

    A failed run, a timeout or text `tomllib` refuses stops with 2. Why: 0106 design D7.
    """
    command = [*UV_RUN, str(BRIEF_CHECK), "--models", str(brief), slug]
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT,
        )
    except subprocess.TimeoutExpired:
        raise Stop(2, "cut: cannot run — brief_check.py timed out") from None
    except OSError as error:
        raise Stop(2, f"cut: cannot run — {error.strerror}") from None
    if done.returncode != 0:
        lines = (done.stdout.strip() or done.stderr).splitlines()
        first = next(
            (line for line in lines if line.strip()), f"exit {done.returncode}"
        )
        raise Stop(2, f"cut: cannot run — the brief's models for {slug}: {first}")
    try:
        tomllib.loads(done.stdout)
    except tomllib.TOMLDecodeError as error:
        raise Stop(
            2, f"cut: cannot run — the brief's models for {slug} are not TOML: {error}"
        ) from None
    return done.stdout


def _unwritten(change: str, error: mflib.statefile.WriteFailed) -> Stop:
    """Return the stop of a cut whose models file was not written.

    Why: 0106-cut-scripts design D7; 0142-models design D2 and D8.
    """
    return Stop(
        2,
        f"cut: cannot run — changes/{change}/models.toml cannot be written:"
        f" {error.error.strerror}",
    )


@contextlib.contextmanager
def _queue_stops(
    command: str, primary: Path, reserved: str | None = None
) -> Iterator[None]:
    """Turn a failed queue write into `command`'s stop, exit 2, naming the file.

    The cut's reservation `reserved` is removed first. Why: 0156-queue design D6.
    """
    try:
        yield
    except mflib.queue.Unwritten as error:
        if reserved is not None:
            cuts = (*mflib.layout.run_parts(primary), mflib.layout.CUTS)
            _remove_in(primary, *cuts, name=reserved)
        raise Stop(
            2,
            f"{command}: cannot run — {error.filename} cannot be written:"
            f" {error.strerror}",
        ) from None


def _origin_numbers(primary: Path) -> list[int]:
    """Return the change numbers origin reserves; none without a kept `origin`.

    A kept origin that cannot be read stops the cut, exit 2.
    e.g. `refs/heads/mf/changes/0176` → [176]. Why: 0179-shared-main design D2.
    """
    if not _has_origin(primary):
        return []
    url = _read_url(primary, first_read=False)
    if url is None:
        return []
    try:
        return [int(name) for name in _reserved(primary, url)]
    except Unreachable as down:
        raise Stop(2, f"conduct: cannot run — origin cannot be read: {down}") from None


def _reserved(primary: Path, url: str) -> list[str]:
    """Return the numbers origin reserves, as it names them, in order.

    A read that fails is `Unreachable`.
    e.g. `refs/heads/mf/changes/0176` → ["0176"]. Why: 0182-cloud-line design D31.
    """
    done = _remote(primary, "ls-remote", "--heads", "--", url, f"{RESERVE}*")
    if done.returncode != 0:
        raise Unreachable(1, _why(done))
    refs = (line.partition("\t")[2] for line in done.stdout.splitlines())
    names = (ref.removeprefix(RESERVE) for ref in refs)
    return sorted((name for name in names if re.fullmatch(r"[0-9]+", name)), key=int)


def _listed_tip(primary: Path, url: str, default: str) -> str | None:
    """Return the sha origin's `default` names; a read that fails stops the cut.

    Why: 0179-shared-main design D2.
    """
    try:
        return _origin_tip(primary, url, default)
    except Unreachable as down:
        raise Stop(2, f"conduct: cannot run — origin cannot be read: {down}") from None


def _read_tip(primary: Path) -> None:
    """Point the tracking ref at origin's `default` tip before a number is read.

    A repo that read no origin, or keeps none, is left to `_reserve`.
    Why: 0179-shared-main design D2.
    """
    url = _read_url(primary, first_read=False) if _has_origin(primary) else None
    default = default_branch(primary)
    if url is None or not _maybe(
        primary, "rev-parse", "-q", "--verify", f"refs/remotes/origin/{default}"
    ):
        return
    if (tip := _listed_tip(primary, url, default)) is None:
        return
    try:
        _fetch_tip(primary, url, default, tip, [])
    except Unreachable as down:
        raise Stop(2, f"conduct: cannot run — origin cannot be read: {down}") from None


def _reserve(primary: Path, number: int) -> bool:
    """Push the reservation of `number` to origin; return False when it is taken.

    No kept `origin` reserves nothing and returns True. A branch at this commit reads
    `=`, taken too. Why: 0179-shared-main design D2.
    """
    url = _read_url(primary, first_read=False) if _has_origin(primary) else None
    if url is None:
        return True
    default = default_branch(primary)
    tracking = f"refs/remotes/origin/{default}"
    if (tip := _maybe(primary, "rev-parse", "-q", "--verify", tracking)) is None:
        raise Stop(2, f"cut: cannot run — origin has no {default} this repo read")
    # Origin holds what it lists: a ref a worker moved is not pushed.
    if _listed_tip(primary, url, default) != tip.strip():
        raise Stop(2, f"cut: cannot run — {tracking} is not the {default} origin lists")
    ref = f"{RESERVE}{number:04d}"
    push = (_kept_origin(primary) or _urls(primary))[1][0]
    done = _remote(
        primary,
        *("push", "--no-verify", "--porcelain", f"--force-with-lease={ref}:"),
        *("--", push, f"{tip.strip()}:{ref}"),
        timeout=PUSH_TIMEOUT,
    )
    created = [line for line in done.stdout.splitlines() if f":{ref}\t" in line]
    if done.returncode == 0 and any(line.startswith("*\t") for line in created):
        return True
    if number in _origin_numbers(primary):
        return False
    raise Stop(
        2, f"cut: cannot run — origin refused the reservation {ref}: {_why(done)}"
    )


def _unreserve(primary: Path, urls: list[str], tip: str) -> list[str]:
    """End each reservation origin lists whose number `tip` archives; return failures.

    A change cut by hand has none listed, so none is pushed. Each failure is a note.
    Why: 0179-shared-main design D2.
    """
    listed = _maybe(
        primary, "ls-tree", "--name-only", f"{tip}:openspec/changes/archive"
    )
    archived = {
        int(found[1])
        for name in (listed or "").splitlines()
        if (found := CHANGE_ID.fullmatch(name))
    }
    if not archived:
        return []
    try:
        held = sorted(archived.intersection(_origin_numbers(primary)))
    except Stop as stop:
        return [str(stop)]
    notes = []
    for number in held:
        ref = f"{RESERVE}{number:04d}"
        for url in urls:
            done = _remote(primary, "push", "--", url, f":{ref}", timeout=PUSH_TIMEOUT)
            if done.returncode != 0:
                notes.append(f"{ref} not ended: {_why(done)}")
    return notes


def _next_id(primary: Path) -> int:
    """Return one above every change number the repo, its branches or the queue hold.

    Origin's reservations and the trees of its default branch count. Why:
    0082-cut-station design D1; 0179-shared-main design D2.
    """
    default = default_branch(primary)
    branches = _git(primary, "branch", "--list", "[0-9]*", "--format=%(refname:short)")
    names = [
        *branches.split(),
        *_entries(mflib.layout.cuts_dir(primary), empty=False),
    ]
    names += _cuts(primary)
    for rev in [default, f"refs/remotes/origin/{default}", *branches.split()]:
        for folder in ("openspec/changes", "openspec/changes/archive"):
            listed = _maybe(primary, "ls-tree", "--name-only", f"{rev}:{folder}")
            names += (listed or "").splitlines()
    numbers = [int(found[1]) for name in names if (found := CHANGE_ID.fullmatch(name))]
    return max([*numbers, *_origin_numbers(primary)], default=0) + 1


def cut(
    cwd: Path,
    slug: str,
    bump: str,
    brief: str,
    links: list[str],
    executor: str,
    model: str | None,
    effort: str | None,
) -> str:
    """Queue a settled brief under the next free number; return the line.

    Why: 0082-cut-station design D1; 0091-cut-halts design D3; 0098-beside design D3;
    0106-cut-scripts design D7; 0129-queue-cap design D1, D5.
    """
    if not SLUG.fullmatch(slug):
        raise Stop(2, f"cut: cannot run — not a slug: {slug}")
    if not brief.startswith("brief="):
        raise Stop(2, "cut: cannot run — expected brief=<path>")
    linked: dict[str, list[str]] = {}
    for link in links:
        kind, equals, named = link.partition("=")
        if not equals or kind not in ("after", "beside") or kind in linked:
            raise Stop(
                2, f"cut: cannot run — expected after=<ids> or beside=<ids>: {link}"
            )
        linked[kind] = named.split(",")
    for named in linked.get("beside", []):
        if not CHANGE_ID.fullmatch(named):
            raise Stop(2, f"cut: cannot run — beside={named} is not a change id")
    path = Path(brief.removeprefix("brief="))
    if not path.is_absolute() or not path.is_file():
        raise Stop(2, f"cut: cannot run — {brief} is not an absolute path to a file")
    moved = "move the brief into a folder of its own"
    if why := _brief_refused(path.resolve(), executor, moved):
        raise Stop(2, f"cut: cannot run — {why}")
    approved = _approval(path.resolve(), slug, "cut")
    models = _models_text(path.resolve(), slug)
    ids = linked.get("after", [])
    primary = primary_of(cwd)
    cap = f" · cap {limit}" if (limit := _cap()) else ""
    for line in _prefetch(primary, approved):
        print(line)
    with _queue_lock(primary):
        known = {version.change for version in open_versions(primary)}
        known |= set(_cuts(primary))
        for named in ids:
            if named not in known:
                raise Stop(
                    2,
                    f"cut: cannot run — after={named} names no open version or"
                    " queued cut",
                )
        live = _claim(mflib.layout.claim_file(primary)) == "live"
        if not live:
            preconditions(cwd, executor)
        for _ in range(RESERVE_TRIES):
            _read_tip(primary)
            number = _next_id(primary)
            if _reserve(primary, number):
                break
        else:
            raise Stop(
                2, f"cut: cannot run — origin holds the next {RESERVE_TRIES} numbers"
            )
        change = f"{number:04d}-{slug}"
        try:
            mflib.modelsfile.write(primary, change, models)
        except mflib.statefile.WriteFailed as error:
            raise _unwritten(change, error) from None
        cuts = (*mflib.layout.run_parts(primary), mflib.layout.CUTS)
        fd = _folder_fd(primary, *cuts)
        try:
            flags = os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW
            os.close(os.open(change, flags, 0o644, dir_fd=fd))
        finally:
            os.close(fd)
        entry = {
            "bump": bump,
            "brief": str(path.resolve()),
            "after": ids,
            "executor": executor,
            "model": model,
            "effort": effort,
            "halt": None,
            "dependencies": approved,
            "models": models,
        }
        if "beside" in linked:
            entry["beside"] = linked["beside"]
        with _queue_stops("cut", primary, change):
            mflib.queue.write(primary, change, entry)
        if live:
            return f"cut: queued {change} · the live run takes it{cap}"
        try:
            pid = _start_run(primary, executor)
        except Stop as stop:
            raise Stop(2, f"cut: queued {change} · {stop}") from None
    return f"cut: queued {change} · run started · pid {pid}{cap}"


def _requests(queue: Path) -> set[str]:
    """Delete the rejoin requests in `queue`; return their names.

    Why: 0063-rejoin design D2.
    """
    return mflib.queue.requests(queue)


def _halted_after(cuts: dict[str, dict[str, Any]], change: str) -> list[str]:
    """Return each queued cut halted on `change`, or on one of them, by id.

    e.g. {"0002-b": {"halt": "after 0001-a is cut-halted"}, …}, "0001-a" → ["0002-b"]
    """
    found = [change]
    for name in found:
        found += [
            other
            for other, entry in cuts.items()
            if entry.get("halt") == mflib.queue.halted_text(name) and other not in found
        ]
    return sorted(found[1:])


def rejoin(cwd: Path, change: str | None, yes: str | None = None) -> str:
    """Ask the live run to take back `change`, or every version, and return the line.

    Why: 0063-rejoin design D1; 0082-cut-station design D3, D6;
    0091-cut-halts design D3; 0119-debt-paydown-3b design D8.
    """
    primary = primary_of(cwd)
    with _queue_lock(primary), _queue_stops("rejoin", primary):
        live = _claim(mflib.layout.claim_file(primary)) == "live"
        if change is not None and (entry := _cuts(primary).get(change)) is not None:
            if not entry.keys() >= mflib.queue.REQUIRED:
                name = mflib.layout.queue_cuts(primary) / change
                raise Stop(
                    2,
                    f"rejoin: cannot run — the queue entry {name} is unreadable: remove"
                    " it, then queue the cut again",
                )
            slug = change.split("-", 1)[1]
            queued = entry.get("dependencies", [])
            approved = _approval(Path(entry["brief"]), slug, "rejoin")
            if new := [row for row in approved if row not in queued]:
                for row in new:
                    if not all(cell.isascii() and cell.isprintable() for cell in row):
                        raise Stop(
                            2,
                            f"rejoin: cannot run — the brief's row {row!r} holds a"
                            " character a terminal may act on",
                        )
                if yes != (hashed := _rows_hash(new)):
                    rows = ", ".join(" ".join(row) for row in new)
                    raise Stop(
                        1,
                        "rejoin: halted — the brief adds rows the queue does not hold:"
                        f" {rows}; the person's yes: conduct.py rejoin {change}"
                        f" --yes {hashed}",
                    )
                entry = {**entry, "dependencies": queued + new}
            cuts = _cuts(primary)
            named = [change, *_halted_after(cuts, change)]
            for name in named:
                mflib.queue.write(
                    primary,
                    name,
                    {**(entry if name == change else cuts[name]), "halt": None},
                )
            asked = ", ".join(named)
            if live:
                for name in named:
                    _request(primary, name)
                return f"rejoin: requested {asked}"
            preconditions(cwd, entry["executor"])
            pid = _start_run(primary, entry["executor"])
            return f"rejoin: requested {asked} · run started · pid {pid}"
        if yes is not None:
            raise Stop(2, "rejoin: cannot run — --yes answers a queued cut's packages")
        if not live:
            raise Stop(2, "rejoin: no run is live — run /mf-ship")
        if change is not None and change not in (
            version.change for version in open_versions(primary)
        ):
            raise Stop(2, f"rejoin: cannot run — no open version holds {change}")
        _request(primary, change or "all")
    return f"rejoin: requested {change or 'every halted version'}"


def _request(primary: Path, name: str) -> None:
    """Write the rejoin request `name` for the live run, in the home folder's queue."""
    mflib.queue.request(primary, name)


def grant(cwd: Path, change: str, executor: str) -> int:
    """Record one more round for a version halted at the cap, then start a run.

    Why: 0063-rejoin design D5; 0067-rescue design D3; 0082-cut-station design D3;
    0089-supervisor design D6.
    """
    primary = primary_of(cwd)
    if (version := find_version(primary, change)) is None:
        raise Stop(2, f"grant: cannot run — no version branch holds {change}")
    if old := mflib.layout.old_layout(primary, change):
        raise Stop(2, f"grant: cannot run — {old} is the old layout: /mf-ship moves it")
    stage, why = stage_of(primary, version)
    if (stage, why) == ("converge", "granted"):
        raise Stop(2, f"grant: cannot run — {change} has a grant waiting: run /mf-ship")
    if stage != "converge-halted" or not mflib.halts.holds(mflib.halts.CAP, why):
        raise Stop(
            2,
            f"grant: cannot run — {change} is at {stage}: run /mf-ship; grant once"
            " converge caps",
        )
    runs = mflib.layout.runs_dir(primary)
    with _queue_lock(primary):
        live = _claim(mflib.layout.claim_file(primary)) == "live"
        if live and mflib.runlog.rescuing(runs, change):
            raise Stop(
                2,
                f"grant: cannot run — {change} is at {stage}"
                " with its rescue or supervisor running: grant once it ends",
            )
        if not live:
            preconditions(cwd, executor)
        parts = (*mflib.layout.run_parts(primary), mflib.layout.GRANTS)
        try:
            fd = _folder_fd(primary, *parts)
        except OSError as error:
            raise Stop(
                2, f"grant: cannot run — {'/'.join(parts)}: {error.strerror}"
            ) from None
        try:
            # why: O_NONBLOCK, as the state files open: a pipe planted at the grant's
            # name refuses (ENXIO) and holds no one under the queue lock.
            flags = os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK
            os.close(os.open(change, flags, 0o644, dir_fd=fd))
        except OSError as error:
            raise Stop(
                2,
                f"grant: cannot run — {'/'.join(parts)}/{change}: {error.strerror}",
            ) from None
        finally:
            os.close(fd)
        if not live:
            pid = _start_run(primary, executor)
            print(f"grant: recorded · run started · pid {pid}")
            return 0
        _request(primary, change)
    print(f"grant: recorded — the live run takes {change} back")
    return 0


def approve_gate(cwd: Path, change: str, hashed: str) -> str:
    """Record the hash a gate check's halt named, as a person's yes to that diff.

    Why: 0060-gate-planning design D4.
    """
    primary = primary_of(cwd)
    version = find_version(primary, change)
    if version is None or version.tree is None:
        raise Stop(2, f"approve-gate: cannot run — no version worktree holds {change}")
    if not SHA256.fullmatch(hashed):
        raise Stop(1, f"approve-gate: refused — not the hash a halt names: {hashed}")
    try:
        mflib.kept.approve(primary, change, hashed)
    except OSError as error:
        raise Stop(
            2,
            f"approve-gate: cannot write the approval — {error.strerror}; "
            "a sandbox refuses the home folder: run it outside one",
        ) from None
    return f"approve-gate: approved — {hashed} · {change}"


def anchor(cwd: Path, yes: str | None) -> str:
    """Seed the first offline base from the default branch's tracking ref, checked.

    Why: 0062-offline-origin design D6.
    """
    primary = primary_of(cwd)
    _refuse_config_commands(primary)
    if _claim(mflib.layout.claim_file(primary)) == "live":
        raise Stop(2, "anchor: cannot run — a run is live: .minions/runs/active exists")
    if mflib.kept.base_stands(primary):
        raise Stop(
            2,
            f"anchor: cannot run — an offline base stands:"
            f" ~/{mflib.layout.KEPT_ORIGINS}/{mflib.layout.pushed_file(primary).name}",
        )
    default = _kept_default(primary)
    tracking = f"origin/{default}"
    sha = _maybe(
        primary, "rev-parse", "-q", "--verify", f"refs/remotes/{tracking}^{{commit}}"
    )
    if sha is None:
        raise Stop(2, f"anchor: cannot run — {tracking} is missing")
    sha = sha.strip()
    tip = _git(primary, "rev-parse", f"refs/heads/{default}").strip()
    if not _history_ancestor(primary, sha, tip):
        raise Stop(2, f"anchor: cannot run — {tracking} is not on {default}")
    if not _merges_a_release(primary, sha, _release_tags(primary)):
        raise Stop(2, f"anchor: cannot run — {tracking} is no release merge")
    if yes is None:
        raise Stop(
            1,
            f"anchor: check {sha} · {_subject(primary, sha)} against origin's"
            f" {default}, then run conduct.py anchor --yes {sha}",
        )
    if yes != sha:
        raise Stop(2, f"anchor: cannot run — {tracking} is {sha}, not {yes}")
    if why := _keep_base(primary, sha):
        raise Stop(
            2,
            f"anchor: cannot write the offline base — {why}; a sandbox refuses the"
            " home folder: run it outside one",
        )
    return f"anchor: {sha} · {_subject(primary, sha)}"


def agent(cwd: Path, executor: str, prompt: str) -> int:
    """Run one worker in `cwd` under the run's permissions; return its exit code."""
    if _executor_missing(executor):
        raise Stop(2, f"agent: cannot run — {executor} is not on PATH")
    stamp = time.strftime(STAMP)
    repo = _repo(cwd)
    out = mflib.layout.runs_dir(repo[0]) / f"agent-{stamp}.log"
    command = argv(executor, prompt, cwd, None, None, repo)
    try:
        code, killed = work(command, cwd, out, None)
    finally:
        _temp_gone(command)
    for denied in denials(out):
        print(f"agent: denied — {denied}")
    print(f"agent: exit {code}{' · timed out' if killed else ''} · {out}")
    return 1 if killed else code


def converge_by_hand(cwd: Path, change: str, given: list[str], executor: str) -> int:
    """Run `converge.py` for `change` in its worktree; return its exit.

    Each worker's models and a checker's skip are the models file's, an argument's
    over them. Why: 0108-converge-script design D1; 0145-halts-alone design D8.
    """
    if _executor_missing(executor):
        raise Stop(2, f"converge: cannot run — {executor} is not on PATH")
    primary = primary_of(cwd)
    version = find_version(primary, change)
    if version is None or version.tree is None:
        raise Stop(2, f"converge: cannot run — no version worktree holds {change}")
    named: dict[str, tuple[str, str | None, str | None]] = {}
    skipped: set[str] = set()
    grant = False
    for arg in given:
        role, _, value = arg.partition("=")
        model, slash, effort = value.partition("/")
        if (role, value) == ("grant", "yes"):
            grant = True
        elif role in ROLES and value == "skip":
            skipped.add(role)
        elif (
            role in (*ROLES, "fix")
            and slash
            and mflib.modelsfile.TOKEN.fullmatch(model)
            and mflib.modelsfile.TOKEN.fullmatch(effort)
        ):
            named[role] = (
                executor,
                None if model == "default" else model,
                None if effort == "default" else effort,
            )
        else:
            raise Stop(
                2,
                f"converge: cannot run — {arg} is not <role>=<model>/<effort>,"
                " <checker>=skip or grant=yes",
            )
    runs = mflib.layout.run_dir(primary)
    data = _models_data(runs, change)
    filed = mflib.modelsfile.skipping(data, CHECKERS)
    skipped |= {r for r in ROLES if f"converge.{r}" in filed and r not in named}
    for role in (*ROLES, "fix"):
        station = f"converge.{role}"
        if role not in named and mflib.modelsfile.table(data, station) is not None:
            named[role] = _models(runs, change, station, executor)
    run = Run(primary, executor)
    run.claim = None
    run.lines = ship_lines(primary)
    run.plan[change, "converge"] = (executor, None, None)
    workers: dict[str, object] = {"shadow": False}
    for role in (*ROLES, "fix"):
        models = named.get(role, (executor, None, None))
        run.plan[change, f"converge.{role}"] = models
        workers[role] = "skip" if role in skipped else models
    return run.converge(
        run,
        change,
        version.tree,
        workers=workers,
        grant=grant,
        deadline=time.monotonic() + TIMEOUT,
    )


def _write_state(primary: Path, change: str, name: str, text: str) -> None:
    """Write the change's file `name` staged, refusing a link; a failure stops with 1.

    Why: 0144-gate-outside design D2.
    """
    try:
        mflib.marks.write(primary, change, name, text)
    except mflib.marks.Unwritten as error:
        raise _marked(change, error) from None


def _halt_build(
    primary: Path, change: str, tree: Path, sub_task: str, stop: str, evidence: str
) -> None:
    """Write `build.halt` at the tree's `HEAD`, with the keys the rescue reads.

    Why: 0144-gate-outside design D2.
    """
    head = _git(tree, "rev-parse", "HEAD").strip()
    text = mflib.marks.halt_text(sub_task, stop, evidence, head)
    _write_state(primary, change, mflib.marks.BUILD_HALT, text)


class _Tail(io.StringIO):
    """A buffer that keeps the last `CUT_KEPT` lines written, each cut to 4000 chars."""

    def __init__(self) -> None:
        super().__init__()
        self.kept: collections.deque[str] = collections.deque(maxlen=CUT_KEPT)
        self.partial = ""

    def write(self, text: str) -> int:
        """Keep the lines of `text`, a last unfinished one apart; return its length."""
        lines = (self.partial + text).splitlines(keepends=True)
        self.partial = lines.pop() if lines and not lines[-1].endswith("\n") else ""
        self.kept.extend(self._cut(line) for line in lines)
        return len(text)

    @staticmethod
    def _cut(line: str) -> str:
        """Return `line` cut to 4000 characters, its newline kept when it had one."""
        cut = line[:4000]
        return cut if cut.endswith("\n") or not line.endswith("\n") else cut + "\n"

    def getvalue(self) -> str:
        """Return the kept lines and the unfinished one."""
        return "".join(self.kept) + self.partial


def _boxed(
    primary: Path, tree: Path, argv_: list[str], *, cut: bool = False
) -> tuple[int, str]:
    """Return the exit and output of `argv_` run in `tree` under the OS sandbox.

    A `cut` run writes its tree and the run directory only, ends after `CUT_TIMEOUT` s
    and keeps `CUT_KEPT` lines. Why: 0146-cut-catches design D1, D6.
    """
    if not cut:
        buffer = io.StringIO()
        code = sandboxed(argv_, tree, reach(primary), buffer)
        return code, buffer.getvalue()
    tail = _Tail()
    trees = [tree, _run_dir(primary)]
    code = sandboxed(argv_, tree, trees, tail, CUT_TIMEOUT, primary=primary)
    return code, tail.getvalue()


def _last(output: str) -> str:
    """Return the last line of `output` that holds a word, or `no output`."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[-1] if lines else "no output"


def _first(output: str) -> str:
    """Return the first line of `output` that holds a word, or `no output`."""
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[0] if lines else "no output"


_STATUS_HALTS = "converge check fail — the status log halts:"
# The rows of design D3 that anchor on a reason's start, in its order, after the
# budget's: a probe's halt can name it. Why: 0182-cloud-line design D30.
_ANCHORED = tuple(
    (cause, re.compile(pattern))
    for cause, pattern in (
        ("budget", r"(?:\w+ — )?budget — "),
        ("cut", r"cut-halted"),
        (
            "gate-red",
            r"\S+ check fail — gate(:| red after the repair)|integrating — red gate"
            r"|integrate check fail — integrate halted — red gate",
        ),
        ("plan-text", r"\S+ check fail — plan check"),
        ("release", r"release check fail|released —|git push origin"),
        ("merge", r"integrate check fail|integrating —"),
        ("human", r"human —"),
        ("limit", r"probe.*limited until"),
        ("probe", r"probe|.*cannot write the probe mark"),
        ("check-red", r"\S+ check fail"),
        ("run", r"conduct\.py failed"),
    )
)
# The rows of design D3 that hold words, in its order.
_HELD = tuple(
    (cause, re.compile(pattern))
    for cause, pattern in (
        ("limit", rf"{re.escape(mflib.halts.LIMIT)}|limited until"),
        (
            "worker",
            r"worker exit|timed out after|asked for a tool|left no findings file",
        ),
        ("amend", re.escape(mflib.halts.AMEND)),
        ("cap", rf"{re.escape(mflib.halts.CAP)}|^{re.escape(mflib.halts.REPLAN)}"),
        ("plan-text", re.escape(mflib.halts.VERIFY)),
        ("gate-red", r"the gate is red"),
    )
)


def _held_cause(text: str) -> str | None:
    """Return the cause of the first `_HELD` row that holds in `text`, or None."""
    return next((cause for cause, row in _HELD if row.search(text)), None)


def cause_of(who: str, reason: str) -> str:
    """Return a halt's cause word: the first row of design D3 that holds, else `other`.

    e.g. "build", "build check fail — plan check: x" → "plan-text"
    """
    if reason.startswith(_STATUS_HALTS):
        return _held_cause(reason.removeprefix(_STATUS_HALTS)) or "other"
    for cause, row in _ANCHORED:
        if row.match(reason):
            return cause
    return "run" if who == "run" else _held_cause(reason) or "other"


def _load_tail() -> str:
    """Return ` · load <n>` from the 1-minute load, or `""` when it cannot be read.

    e.g. 3.14 → " · load 3.1". Why: 0148-run-fields design D2.
    """
    try:
        return f" · load {os.getloadavg()[0]:.1f}"
    except OSError:
        return ""


def _load_wait(say: Callable[[str], None]) -> bool:
    """Wait while the 1-minute load is at or over the cores; return True when it fell.

    A load under the cores returns False at once. Why: 0145-halts-alone design D3.
    """
    checked = runpy.run_path(str(PLAN_CHECK))
    cores, load_average = checked["CPUS"], checked["load_average"]
    if (load := load_average()) < cores:
        return False
    say(f"wait — gate · load {load:.1f} over {cores} cores")
    waited = 0
    while load >= cores and waited < LOAD_WAIT:
        time.sleep(LOAD_POLL)
        waited += LOAD_POLL
        load = load_average()
    say(f"wait — gate · load {load:.1f} · {waited}s")
    return load < cores


def _run_gate(
    primary: Path, change: str, tree: Path, say: Callable[[str], None] = print
) -> str | None:
    """Run the gate in the version's tree; return why it is red, or None when green.

    Red keeps the output in `gate.red`, green removes it; red under load runs again.
    Why: 0144-gate-outside D3, 0145-halts-alone D3.
    """
    say("check — gate · start")
    start = time.monotonic()
    code, output = _boxed(primary, tree, [sys.executable, str(GATE_RUN)])
    seconds = round(time.monotonic() - start)
    if code != 0:
        say(f"check — gate · fail — red · {seconds}s")
        if _load_wait(say):
            say("check — gate · start")
            start = time.monotonic()
            code, output = _boxed(primary, tree, [sys.executable, str(GATE_RUN)])
            seconds = round(time.monotonic() - start)
            if code != 0:
                say(f"check — gate · fail — red · {seconds}s")
    if code == 0:
        say(f"check — gate · pass · {seconds}s")
        mflib.marks.remove(primary, change, mflib.marks.GATE_RED)
        return None
    _write_state(primary, change, mflib.marks.GATE_RED, output)
    return f"red · gate_run.py exit {code} · .minions/changes/{change}/gate.red"


def _mark_simplified(primary: Path, change: str, tree: Path) -> None:
    """Write `build.simplified` naming the tree's `HEAD`."""
    head = _git(tree, "rev-parse", "HEAD").strip()
    _write_state(
        primary, change, mflib.marks.BUILD_SIMPLIFIED, mflib.marks.head_text(head)
    )


def _amended_since_simplify(primary: Path, change: str, tree: Path) -> bool:
    """Return whether only amends of the change directory follow `build.simplified`.

    Its head must be an ancestor of `HEAD`, and no merge may follow it.
    Why: 0144-gate-outside design D6.
    """
    head = mflib.marks.simplified_head(primary, change)
    named = head and _maybe(tree, "rev-parse", "-q", "--verify", f"{head}^{{commit}}")
    if not named or not _ancestor(tree, named.strip(), "HEAD"):
        return False
    span = f"{named.strip()}..HEAD"
    if _git(tree, "rev-list", "--min-parents=2", span).strip():
        return False
    subject = mflib.commits.amend(change)
    folder = f"openspec/changes/{change}/"
    listed = ("diff-tree", "--root", "-r", "--no-commit-id", "--name-only")
    for sha in _git(tree, "rev-list", span).split():
        if _subject(tree, sha) != subject:
            return False
        if any(
            not path.startswith(folder)
            for path in _git(tree, *listed, sha).splitlines()
        ):
            return False
    return True


def _close_base(primary: Path, change: str, tree: Path) -> str:
    """Return the head `stacked-on` names while it stands, else the merge-base.

    Why: mf-build Step 1, the base.
    """
    default = default_branch(primary)
    after = _dependencies(primary, change)
    missing = [name for name in after if not _shipped(primary, default, name)]
    stacked = _stacked_on(primary, change, tree, missing)
    return stacked or _git(tree, "merge-base", default, "HEAD").strip()


def _close_gate(
    primary: Path, change: str, tree: Path, say: Callable[[str], None]
) -> str | None:
    """Run the gate; on red with a simplify commit at `HEAD`, drop it and run it again.

    A gate past its limit or a refused call is no fault of the commit: it stays.
    Return why the gate is red, or None. Why: 0144-gate-outside design D5.
    """
    evidence = _run_gate(primary, change, tree, say)
    shown = mflib.marks.gate_red_text(primary, change)
    unfair = any(mark in shown for mark in ("past its limit", "sandboxed: denied"))
    if evidence and not unfair and _subject(tree) == mflib.commits.simplify(change):
        _git(tree, "reset", "-q", "--hard", "HEAD^")
        say("reset — simplify dropped")
        _mark_simplified(primary, change, tree)
        evidence = _run_gate(primary, change, tree, say)
    return evidence


def _close_metrics(
    primary: Path, change: str, tree: Path, base: str, say: Callable[[str], None]
) -> str | None:
    """Collect the metrics draft and draw its page; return why they halt, or None.

    No catalogue skips both, and an exit 3 carries on. Why: 0144-gate-outside design D2.
    """
    if not (tree / CATALOGUE).is_file():
        say("metrics: none — no catalogue")
        return None
    draft = str(mflib.layout.run_dir(primary) / "metrics" / f"{change}.json")
    steps = (
        ("collect", "--change", change, "--base", base, "--out", draft),
        ("page", change, "--data", draft),
    )
    for step in steps:
        code, output = _boxed(primary, tree, [*UV_RUN, str(METRICS), *step])
        for line in output.splitlines():
            say(line)
        if code not in (0, 3):
            return f"metrics.py {step[0]} exit {code} · {_last(output)}"
    return None


def _close_plan(
    primary: Path, change: str, tree: Path, base: str, say: Callable[[str], None]
) -> str | None:
    """Run the plan check from `base`, its lines kept; return why it fails, or None.

    The lines go to the change's `plan-check.txt` under a `base:` line.
    Why: 0144-gate-outside design D7.
    """
    argv_ = [sys.executable, str(PLAN_CHECK), "--change", change, "--base", base]
    code, output = _boxed(primary, tree, argv_)
    for line in output.splitlines():
        say(line)
    text = mflib.marks.plan_check_body(base, output)
    _write_state(primary, change, mflib.marks.PLAN_CHECK, text)
    return None if code == 0 else f"plan_check.py exit {code} · {_last(output)}"


def _quick_plan(primary: Path, change: str, tree: Path) -> str | None:
    """Run `plan_check.py --quick` from the close's base; return why it fails, or None.

    Why: 0157-ship-speed design D4.
    """
    base = _close_base(primary, change, tree)
    argv_ = [sys.executable, str(PLAN_CHECK), "--change", change, "--base", base]
    code, output = _boxed(primary, tree, [*argv_, "--quick"])
    return None if code == 0 else f"plan_check.py --quick exit {code} · {_last(output)}"


def _simplify_commit(tree: Path, change: str, base: str) -> str | None:
    """Return the newest simplify commit of the change past `base`, or None."""
    subject = mflib.commits.simplify(change)
    for line in _git(tree, "log", "--format=%H %s", f"{base}..HEAD").splitlines():
        sha, _, said = line.partition(" ")
        if said == subject:
            return sha
    return None


def close(
    primary: Path, version: Version, say: Callable[[str], None] = print
) -> str | None:
    """Run the close's steps in the version's tree; return why it fails, or None.

    The gate, the metrics, the plan check, then `build.done`; a failed step writes
    `build.halt`. It shows each line through `say`. Why: 0144-gate-outside D2, D7.
    """
    change, tree = version.change, version.tree
    if tree is None:
        raise Stop(2, f"conduct: cannot run — {change} has no worktree")
    if unticked := _unticked(tree, change):
        return f"phase {unticked[0]} unticked"
    if _dirty(tree):
        return "the tree is not clean"
    base = _close_base(primary, change, tree)
    steps: tuple[tuple[str, Callable[[], str | None]], ...] = (
        ("gate", lambda: _close_gate(primary, change, tree, say)),
        ("metrics", lambda: _close_metrics(primary, change, tree, base, say)),
        ("plan check", lambda: _close_plan(primary, change, tree, base, say)),
    )
    for stop, step in steps:
        if evidence := step():
            _halt_build(primary, change, tree, "close", stop, evidence)
            return f"{stop}: {evidence}"
    head = _git(tree, "rev-parse", "HEAD").strip()
    simplify = _simplify_commit(tree, change, base) or "none"
    text = mflib.marks.done_text(head, simplify)
    _write_state(primary, change, mflib.marks.BUILD_DONE, text)
    mflib.marks.remove(primary, change, mflib.marks.BUILD_CLOSING)
    return None


def close_command(cwd: Path, change: str) -> int:
    """Run `close` for the change's version; print its line, return 0, 1 or 2.

    Why: 0144-gate-outside design D2.
    """
    try:
        primary = primary_of(cwd)
        if old := mflib.layout.old_layout(primary, change):
            raise Stop(
                2, f"close: cannot run — {old} is the old layout: /mf-ship moves it"
            )
        if (version := find_version(primary, change)) is None:
            raise Stop(2, f"close: cannot run — no version branch holds {change}")
        why = close(primary, version)
    except Stop as stop:
        said = str(stop).partition(" — ")[2] or str(stop)
        cannot = stop.code == 2
        print(f"close: {'cannot run' if cannot else 'fail'} — {said}")
        return 2 if cannot else 1
    if why is not None:
        print(f"close: fail — {why}")
        return 1
    print("close: done")
    return 0


# The marks an agent writes: each form is a builder and its arguments, in order. The
# command fills `MARK_FILLED` and takes the rest as options. Why: 0180-mark-writer D2.
MARK_FILLED = ("change", "day", "head")
MARK_FORMS: dict[str, tuple[tuple[Callable[..., str], tuple[str, ...]], ...]] = {
    mflib.marks.BUILD_HALT: (
        (mflib.marks.halt_text, ("sub_task", "stop", "evidence", "head")),
    ),
    mflib.marks.BUILD_CLOSING: ((mflib.marks.head_text, ("head",)),),
    mflib.marks.CUT_HALT: (
        (mflib.marks.cut_doubt_text, ("change", "doubt", "at")),
        (mflib.marks.cut_failed_text, ("change", "failed")),
    ),
    mflib.marks.INTEGRATE_RED: ((mflib.marks.red_text, ("day", "head")),),
    mflib.marks.INTEGRATE_SETTLED: ((mflib.marks.settled_text, ("keeps",)),),
    mflib.marks.RELEASE_HELD: ((mflib.marks.held_text, ("reason",)),),
    mflib.marks.RELEASE_FLAG: ((mflib.marks.flag_text, ("prose",)),),
    mflib.marks.RESCUE: (
        (mflib.marks.rescue_text, ("change", "halt", "sub_task", "cause", "proposal")),
    ),
}
MARK_OPTIONS = sorted(
    {arg for forms in MARK_FORMS.values() for _, args in forms for arg in args}
    - set(MARK_FILLED)
)


def _option(name: str) -> str:
    """Return an option's flag.

    e.g. "sub_task" → "--sub-task"
    """
    return "--" + name.replace("_", "-")


def _utf8(text: str) -> str:
    r"""Return the text with each byte that is no UTF-8 as `?`.

    e.g. "a\udcffb" → "a?b"
    """
    return text.encode("utf-8", "replace").decode()


def _mark_text(
    cwd: Path, change: str, name: str, given: dict[str, Any], tree: str | None
) -> tuple[Path, str]:
    """Return the primary and the text of the mark; a refusal stops with exit 2.

    Why: 0180-mark-writer design D2, D4, D5.
    """
    if not CHANGE_ID.fullmatch(change):
        raise Stop(2, f"mark: cannot run — {change!r} is no <digits>-<slug> change id")
    if (forms := MARK_FORMS.get(name)) is None:
        raise Stop(2, f"mark: cannot run — {name!r} is no mark this command writes")
    taken = [
        (build, args)
        for build, args in forms
        if set(args) - set(MARK_FILLED) == given.keys()
    ]
    if not taken:
        takes = " or ".join(
            " and ".join(_option(arg) for arg in args if arg not in MARK_FILLED)
            or "no option"
            for _, args in forms
        )
        raise Stop(2, f"mark: cannot run — {name} takes {takes}")
    # A byte that is no UTF-8 reaches argv as a surrogate no file takes: it becomes `?`.
    given = {
        option: (
            _utf8(value) if isinstance(value, str) else [_utf8(text) for text in value]
        )
        for option, value in given.items()
    }
    for option, value in given.items():
        texts = [value] if isinstance(value, str) else value
        if any(not text.strip() for text in texts):
            raise Stop(2, f"mark: cannot run — {_option(option)} is empty")
    # Why: a mark is no push, so the primary needs no kept origin (0180 review S3).
    primary = primary_of(cwd, kept=False)
    if old := mflib.layout.old_layout(primary, change):
        raise Stop(2, f"mark: cannot run — {old} is the old layout: /mf-ship moves it")
    build, args = taken[0]
    values = {"change": change, "day": time.strftime("%Y-%m-%d"), **given}
    if "head" in args:
        where = cwd if tree is None else Path(tree)
        if not where.is_dir():
            raise Stop(2, f"mark: cannot run — the tree {where} is no folder")
        values["head"] = _git(where, "rev-parse", "HEAD").strip()
    return primary, build(*(values[arg] for arg in args))


def mark_command(
    cwd: Path, change: str, name: str, given: dict[str, Any], tree: str | None
) -> int:
    """Write the change's mark `name` through its builder; print its line, return 0-2.

    `given` holds each option set, by its name. Why: 0180-mark-writer design D1, D5.
    """
    try:
        primary, text = _mark_text(cwd, change, name, given, tree)
    except Stop as stop:
        said = str(stop).partition(" — ")[2] or str(stop)
        cannot = stop.code == 2
        print(f"mark: {'cannot run' if cannot else 'fail'} — {said}")
        return 2 if cannot else 1
    try:
        mflib.marks.write(primary, change, name, text)
    except mflib.marks.Unwritten as error:
        print(f"mark: fail — {error}")
        return 1
    print(f"mark: ok — {name} written")
    return 0


def status(cwd: Path) -> str:
    """Return the claim, unpushed and tags lines, then `<change-id> · <stage>` each.

    A halting stage's line adds ` — <reason>`: `_status_line`.
    """
    primary = primary_of(cwd)
    claim = _claim(mflib.layout.claim_file(primary))
    lines = {
        "none": [],
        "live": ["run · live"],
        "stale": ["run · stale — a run clears it, or stops naming why"],
    }[claim]
    tags = _pushes_tags()
    unpushed = _unpushed(primary, push_tags=tags)
    if unpushed:
        names = (ref.split("/", 2)[2] for ref, _ in unpushed)
        lines.append(f"run · unpushed {' '.join(names)}")
    if not tags:
        lines.append("run · tags — this machine pushes none")
    if _unread(primary):
        lines.append("run · unread — a run reads origin's tags, and keeps its URLs")
    # why: 0080-minions-layout design D4
    old = mflib.layout.old_files(primary)
    cuts = _cuts(primary)
    lines += [
        f"{version.change} · old layout — a run moves it"
        if version.change in old
        else _status_line(primary, version)
        for version in open_versions(primary)
        if version.change not in cuts
    ]
    # A queued cut's line stands for its version's. Why: 0082-cut-station design D6.
    lines += [_cut_line(change, entry) for change, entry in cuts.items()]
    return "\n".join(lines) or "status: none — no open version"


def _status_line(primary: Path, version: Version) -> str:
    """Return `<change-id> · <stage>`, a halting stage's reason, a models file's halt.

    A broken mark reads `halted`, a control byte `?`. Why: 0142 D10; 0151 D8; 0154 D5.
    e.g. "0001-todo · released — v0.1.0 is not the commit its tag names".
    """
    try:
        stage, why = stage_of(primary, version)
    except Marked as stop:
        said = str(stop).removeprefix("conduct: halt — ")
        return f"{version.change} · halted — {said}"
    line = f"{version.change} · {stage}"
    if why and stage in HALTS:
        # The reason holds worker-written text: no control byte reaches the terminal.
        line += " — " + re.sub(r"[\x00-\x1f\x7f-\x9f]", "?", why)
    try:
        _models_data(mflib.layout.run_dir(primary), version.change)
    except Stop as stop:
        line += f" — {str(stop).removeprefix('conduct: halt — ')}"
    return line


def wait_run(cwd: Path, halt: bool = False) -> int:
    """Print the newest run log's new lines at each poll, then `status`; return 0.

    A poll reads no `origin`, and the claim before the log; `halt` ends the wait at a
    final halt line, returning 1. Why: 0137-cloud-session D5; 0145-halts-alone D11.
    """
    primary = primary_of(cwd)
    active = mflib.layout.claim_file(primary)
    if _claim(active) != "live":
        print("wait: none — no run is live", flush=True)
        return 0
    with contextlib.closing(mflib.runlog.Tail(mflib.layout.runs_dir(primary))) as tail:
        while True:
            time.sleep(WAIT_SECONDS)
            live = _claim(active) == "live"
            lines = tail.poll()
            for line in lines:
                print(line, flush=True)
            if halt and (final := _final_halt(lines)) is not None:
                said = final.detail.removeprefix(FINAL).partition(" · ")[2]
                print(f"wait: halt — {final.who} · {said}", flush=True)
                print(status(cwd), flush=True)
                return 1
            if not live:
                break
            print(f"wait: live · +{len(lines)} lines", flush=True)
    print("wait: ended", flush=True)
    print(status(cwd), flush=True)
    return 0


def _final_halt(lines: list[str]) -> mflib.runlog.Event | None:
    """Return the first halt event among `lines` that no rescue or supervisor answers.

    e.g. "10:00:09 · 0001-a · halt — final — needs a fix · build: x" → that event
    """
    events = (mflib.runlog.parse(text) for text in lines)
    return next(
        (
            event
            for event in events
            if event and event.name == "halt" and event.detail.startswith(FINAL)
        ),
        None,
    )


def _cut_line(change: str, entry: dict[str, Any]) -> str:
    """Return a queued cut's status line: its halt, else why it waits, else `cut`.

    e.g. "0003-a · cut — waits: 1 in flight, cap 1". Why: 0129-queue-cap design D5.
    """
    if entry["halt"] is not None:
        return f"{change} · cut-halted — {entry['halt']}"
    if mflib.queue.is_wait(entry):
        return f"{change} · cut — waits: {entry['waits']}"
    return f"{change} · cut"


def _merge_commit(primary: Path, version: Version) -> str | None:
    """Return the default branch's merge of the version's tip, or None."""
    tip = _git(primary, "rev-parse", version.change).strip()
    merges = _git(primary, "log", default_branch(primary), "--merges", "--format=%h %P")
    for line in merges.splitlines():
        short, *parents = line.split()
        if tip in parents[1:]:
            return short
    return None


def _cards_part(tree: Path, primary: Path, change: str) -> str:
    """Return the report's part for a change's debt cards, or why they cannot be read.

    e.g. "cards 0016·R5 · bad entry <path>: <why>", "debt unreadable: <path>: <why>".
    Why: 0139-debt design D9; 0167-factory-folder design D5 and D6.
    """
    try:
        found = mflib.debtfile.folder_cards(tree)
        old = mflib.debtfile.old_cards(primary)
    except mflib.debtfile.Unreadable as unread:
        return f"debt unreadable: {unread.reason}"
    mine = mflib.debtfile.change_cards(mflib.debtfile.pool(found.cards, old), change)
    named = f"cards {' '.join(sorted(mine)) or 'none'}"
    return " · ".join([named, *(f"bad entry {reason}" for reason in found.bad)])


def _change_number(change: str) -> int:
    """Return a change id's number.

    e.g. "0002-marks" → 2
    """
    return int(change.split("-", maxsplit=1)[0])


def report(cwd: Path) -> str:
    """Return the last run's close-out: its waits, each version, the halts, the end.

    Why: 0067-rescue design D6; 0085-self-healing-ship design D4.
    """
    primary = primary_of(cwd)
    push_tags = _pushes_tags()
    if (log := last_log(mflib.layout.runs_dir(primary))) is None:
        return "report: none — no run yet"
    # A `run · log` line is a push held or failed after the close, never the close.
    events = [
        event
        for event in mflib.runlog.events(log)
        if (event.who, event.name) != ("run", "log")
    ]
    closing = events[-1].line if events else f"{log.name}: no event"
    blocked = {event.who: event.detail for event in events if event.name == "blocked"}
    touched = dict.fromkeys(event.who for event in events if event.who != "run")
    denied: dict[str, list[str]] = {}
    for event in events:
        if event.name == "denied":
            call = event.detail.split(" · ", 1)[-1]
            denied.setdefault(event.who, []).append(call)
    lines = [f"run · denied {', '.join(denied['run'])}"] if "run" in denied else []
    lines += [
        f"run · waited {event.detail.removeprefix('waiting: ')}"
        for event in events
        if event.name == "push" and event.detail.startswith("waiting: ")
    ]
    old = mflib.layout.old_files(primary)
    for change in sorted(touched, key=_change_number):
        version = find_version(primary, change)
        if version is None:
            lines.append(f"{change} · no version branch")
            continue
        if change in old:
            lines.append(f"{change} · old layout — a run moves it")
            continue
        tag = _tag_of(primary, change)
        if tag is not None and not _tagged(primary, tag):
            tag = None
        merge = _merge_commit(primary, version)
        if push_tags:
            pushed = _pushed(primary, change, tag) if tag is not None else False
            word = {None: "no origin", True: "pushed", False: "not pushed"}[pushed]
        else:
            # why: 0137-cloud-session design D4
            on = {True: "default pushed, tag local" if tag else "default pushed"}
            word = {None: "no origin", False: "not pushed", **on}[
                _on_default(primary, merge)
            ]
        conformance = mflib.layout.change_dir(primary, change) / "conformance.md"
        round_ = (
            _frontmatter(conformance.read_text(), "round")
            if conformance.is_file()
            else None
        )
        page = mflib.layout.metrics_page(primary, change)
        cards = _cards_part(version.tree or primary, primary, change)
        lines.append(
            " · ".join(
                [
                    change,
                    tag or "no tag",
                    f"merge {merge or 'none'}",
                    word,
                    f"round {round_ or 'none'}",
                    cards,
                    f"denied {', '.join(denied.get(change, [])) or 'none'}",
                    f".minions/metrics/{change}.html"
                    if page.is_file()
                    else "metrics: none",
                    *([f"blocked {blocked[change]}"] if change in blocked else []),
                ]
            )
        )
    for event in events[:-1]:
        change, _, stage = event.detail.partition(": ")
        skipped = event.name == "rejoin" and event.detail.startswith("skipped — ")
        if event.name == "halt" or skipped:
            lines.append(event.line)
        elif event.name == "rejoin" and not stage.startswith("still "):
            lines.append(f"{change} · rejoined {stage}")
        elif event.name == "rescue":
            kind, _, rest = stage.partition(" · ")
            lines.append(f"{change} · {'rescued' if kind == 'fixed' else kind} {rest}")
        elif event.name == "supervise":
            kind, _, rest = stage.partition(" · ")
            said = "supervised" if kind == "decided" else kind
            lines.append(f"{change} · {said} {rest}")
    lines.append(closing)
    return "\n".join(lines)


def _newest_stamp(primary: Path, tip: str) -> str | None:
    """Return the greatest run stamp of `runs/` at `tip`, or None with no run.

    e.g. `runs/20261210-101500.md` → "20261210-101500". Why: 0182-cloud-line D32.
    """
    listing = _git(primary, "ls-tree", "--full-tree", "--name-only", tip, "runs/")
    logs = [Path(name) for name in listing.splitlines() if name.endswith(".md")]
    return max(logs, key=mflib.runlog.order).stem if logs else None


def _next_row(primary: Path, default: str) -> str:
    """Return the line `roadmap.py next` prints for origin's `default`.

    A roadmap it cannot read stops with 2. Why: 0182-cloud-line design D32.
    """
    ref = f"refs/remotes/origin/{default}"
    command = [*UV_RUN, str(ROADMAP), "next", "--ref", ref]
    try:
        done = subprocess.run(
            command,
            cwd=primary,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Stop(2, f"line: cannot run — roadmap.py: {error}") from None
    if done.returncode != 0:
        why = (done.stderr.strip().splitlines() or [f"exit {done.returncode}"])[-1]
        raise Stop(2, f"line: cannot run — {why}")
    return done.stdout.strip()


def _read_origin(cwd: Path) -> tuple[Path, str, str, list[str], str | None]:
    """Return primary, read URL, default branch, reservations and the `mf/log` tip.

    A first read keeps origin by `_keep_origin(primary)`; it writes nothing to origin.
    Why: 0182-cloud-line design D31, D38.
    """
    primary = primary_of(cwd, kept=False)
    kept = not _has_origin(primary) or mflib.kept.origin_stands(primary)
    if not kept and (unkept := _keep_origin(primary)):
        raise Stop(2, f"line: cannot run — {unkept}")
    try:
        url = _read_url(primary, first_read=False)
    except Stop as refused:
        said = str(refused).removeprefix("conduct: halt — ")
        raise Stop(2, f"line: cannot run — {said}") from None
    if url is None:
        raise Stop(2, "line: cannot run — no origin this repo kept")
    default = default_branch(primary)
    try:
        reserved = _reserved(primary, url)
        tip = _fetch_log(primary, url)
        if (base := _origin_tip(primary, url, default)) is None:
            raise Unreachable(1, f"{default} is not listed")
        _fetch_tip(primary, url, default, base, [])
    except Unreachable as down:
        raise Stop(2, f"line: cannot run — origin cannot be read: {down}") from None
    return primary, url, default, reserved, tip


def _line_lines(
    primary: Path, reserved: list[str], tip: str | None, row: str
) -> list[str]:
    """Return the lines of `line`: reservations, the newest run, and the next `row`.

    Why: 0182-cloud-line design D31, D32.
    """
    stamp = _newest_stamp(primary, tip) if tip else None
    lines = [f"reservations: {' '.join(reserved) or 'none'}"]
    lines += _run_lines(primary, tip, stamp) if tip and stamp else ["log: none"]
    return [*lines, f"next: {row}"]


def line_of(cwd: Path) -> str:
    """Return what origin shows of the line: reservations, newest run, next row.

    Why: 0182-cloud-line design D31, D32, D38.
    """
    primary, _, default, reserved, tip = _read_origin(cwd)
    row = _next_row(primary, default)
    return "\n".join(_line_lines(primary, reserved, tip, row))


def _run_age(primary: Path, tip: str) -> int | None:
    """Return the seconds since the newest commit of `tip` that touched `runs/`.

    None when no commit did: such a log is no clock. Why: 0182-cloud-line design D34.
    """
    stamp = _git(primary, "log", "-1", "--format=%ct", tip, "--", "runs").strip()
    return int(time.time()) - int(stamp) if stamp else None


def loop_of(cwd: Path) -> tuple[str, int]:
    """Return `line`'s lines and the loop's last line, and the exit code: 0 for next.

    A stalled reservation is written once to `loop.md` of `mf/log`.
    e.g. `loop: next brief minor`. Why: 0182-cloud-line design D33, D34, D37.
    """
    primary, url, default, reserved, tip = _read_origin(cwd)
    row = _next_row(primary, default)
    lines = _line_lines(primary, reserved, tip, row)
    if not reserved:
        slug_bump = row.partition(" · ")[0]
        last = "loop: done" if row == "done" else f"loop: next {slug_bump}"
        return "\n".join([*lines, last]), int(row == "done")
    age = _run_age(primary, tip) if tip else None
    if age is None or age < STALL:
        return "\n".join([*lines, f"loop: wait — {reserved[0]} stands"]), 1
    for held in reserved:
        append = {"loop.md": f"loop · stalled — {held}"}
        if detail := _push_branch(primary, url, {}, append, f"loop: stalled {held}"):
            lines.append(f"loop: not recorded — {detail}")
        lines.append(f"loop: stalled {held}")
    return "\n".join(lines), 1


def _run_lines(primary: Path, tip: str, stamp: str) -> list[str]:
    """Return `line`'s `log:` part: the stamp, the run's last lines and its `final:`.

    Why: 0182-cloud-line design D32.
    """
    text = _show(primary, tip, f"runs/{stamp}.md") or ""
    run = [line for line in text.splitlines() if line.strip()]
    last = mflib.runlog.parse(run[-1]) if run else None
    # A run's halt closes it only as `Run.closing` words it, or the person's stop;
    # the budget's first refusal and the rest are halts of a run still winding down.
    closed = last is not None and (
        (last.who, last.name) == ("run", "done")
        or (
            (last.who, last.name) == ("run", "halt")
            and (
                last.detail.startswith("halted ") or last.detail == mflib.runlog.STOPPED
            )
        )
    )
    final = run[-1] if closed else "none — the run is live"
    return [f"log: {stamp}", *run[-LINE_TAIL:], f"final: {final}"]


def main(argv_: list[str] | None = None) -> int:
    """Run one command; return its exit code."""
    parser = argparse.ArgumentParser(
        prog="conduct.py",
        usage="conduct.py <command> [<args>]",
        description="Take every cut version to the default branch, unattended.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "status", help="the claim, what is unpushed, and each open version's stage"
    )
    checking = commands.add_parser("check", help="exit 0 when disk proves the stage")
    checking.add_argument("stage", choices=(*STATIONS, "probe"))
    checking.add_argument("change_id", metavar="change-id")
    logging = commands.add_parser("log", help="exit 0 when a run log is complete")
    logging.add_argument("--verify", required=True, metavar="run-log")
    running = commands.add_parser("run", help="the loop")
    running.add_argument("--executor", required=True, choices=EXECUTORS)
    running.add_argument("--detach", action="store_true")
    cutting = commands.add_parser("cut", help="queue a settled brief for a run to cut")
    cutting.add_argument("slug")
    cutting.add_argument("bump", choices=mflib.line.BUMPS)
    cutting.add_argument("brief", metavar="brief=<path>")
    cutting.add_argument("links", metavar="[after=<ids>] [beside=<ids>]", nargs="*")
    cutting.add_argument("--executor", required=True, choices=EXECUTORS)
    cutting.add_argument("--model")
    cutting.add_argument("--effort")
    commands.add_parser("stop", help="end the live run")
    granting = commands.add_parser("grant", help="one more round past the cap")
    granting.add_argument("change_id", metavar="change-id")
    granting.add_argument("--executor", required=True, choices=EXECUTORS)
    rejoining = commands.add_parser("rejoin", help="the live run takes a version back")
    rejoining.add_argument("change_id", metavar="change-id", nargs="?")
    rejoining.add_argument("--yes", metavar="hash")
    agenting = commands.add_parser("agent", help="one worker in the cwd")
    agenting.add_argument("--executor", required=True, choices=EXECUTORS)
    agenting.add_argument("prompt")
    converging = commands.add_parser(
        "converge", help="converge one version by hand, in the cwd's repo"
    )
    converging.add_argument("change_id", metavar="change-id")
    converging.add_argument(
        "given",
        metavar="[conformance=<m>/<e>] [adversarial=…] [fix=…] [grant=yes]",
        nargs="*",
    )
    converging.add_argument("--executor", default="claude", choices=EXECUTORS)
    closing = commands.add_parser(
        "close", help="end a build: the gate, the metrics, the plan check, build.done"
    )
    closing.add_argument("change_id", metavar="change-id")
    marking = commands.add_parser(
        "mark", help="write a mark an agent writes, through its builder"
    )
    marking.add_argument("change_id", metavar="change-id")
    marking.add_argument("name", metavar="name")
    marking.add_argument("--tree")
    for option in MARK_OPTIONS:
        marking.add_argument(
            _option(option),
            dest=option,
            action="append" if option == "keeps" else "store",
        )
    commands.add_parser("report", help="the last run's close-out lines")
    waiting = commands.add_parser("wait", help="block until the live run ends")
    waiting.add_argument(
        "--halt", action="store_true", help="end at a halt nothing answers, exit 1"
    )
    showing = commands.add_parser(
        "line", help="print the line's state from origin: reservations, run, next row"
    )
    showing.add_argument(
        "--loop", action="store_true", help="end on a `loop:` line; exit 0 for next"
    )
    approving = commands.add_parser("approve-gate", help="the person's yes to a gate")
    approving.add_argument("change_id", metavar="change-id")
    approving.add_argument("--yes", required=True, metavar="hash")
    anchoring = commands.add_parser(
        "anchor", help="a person seeds the first offline base"
    )
    anchoring.add_argument("--yes", metavar="sha")
    upgrading = commands.add_parser(
        "upgrade", help="move the run state once, or print the move with --dry-run"
    )
    upgrading.add_argument("--dry-run", action="store_true")
    boxing = commands.add_parser(
        "sandboxed", help="run a command under the OS sandbox, over the version's trees"
    )
    boxing.add_argument("argv", metavar="cmd", nargs=argparse.REMAINDER)
    args, stray = parser.parse_known_args(argv_)
    if stray and args.command != "mark":
        parser.error(f"unrecognized arguments: {' '.join(stray)}")
    cwd = Path.cwd()
    try:
        if stray:
            raise Stop(
                2, f"mark: cannot run — unrecognized arguments: {' '.join(stray)}"
            )
        if args.command == "status":
            print(status(cwd))
        elif args.command == "check":
            return _check_command(cwd, args.stage, args.change_id)
        elif args.command == "log":
            if why := mflib.runlog.verify(Path(args.verify)):
                print(f"log: incomplete — {why}")
                return 1
            print("log: complete")
        elif args.command == "run":
            return run(cwd, args.executor, args.detach)
        elif args.command == "cut":
            line = cut(
                cwd,
                args.slug,
                args.bump,
                args.brief,
                args.links,
                args.executor,
                args.model,
                args.effort,
            )
            print(line)
        elif args.command == "stop":
            print(stop_run(cwd))
        elif args.command == "grant":
            return grant(cwd, args.change_id, args.executor)
        elif args.command == "rejoin":
            print(rejoin(cwd, args.change_id, args.yes))
        elif args.command == "agent":
            return agent(cwd, args.executor, args.prompt)
        elif args.command == "converge":
            return converge_by_hand(cwd, args.change_id, args.given, args.executor)
        elif args.command == "close":
            return close_command(cwd, args.change_id)
        elif args.command == "mark":
            given = {
                option: value
                for option in MARK_OPTIONS
                if (value := getattr(args, option)) is not None
            }
            return mark_command(cwd, args.change_id, args.name, given, args.tree)
        elif args.command == "wait":
            return wait_run(cwd, args.halt)
        elif args.command == "line" and args.loop:
            text, code = loop_of(cwd)
            print(text)
            return code
        elif args.command == "line":
            print(line_of(cwd))
        elif args.command == "approve-gate":
            print(approve_gate(cwd, args.change_id, args.yes))
        elif args.command == "anchor":
            print(anchor(cwd, args.yes))
        elif args.command == "upgrade":
            return upgrade(cwd, args.dry_run)
        elif args.command == "sandboxed":
            command = args.argv[1:] if args.argv[:1] == ["--"] else args.argv
            if not command:
                raise Stop(2, "sandboxed: cannot run — no command")
            return sandboxed(command, cwd, reach(primary_of(cwd)))
        else:
            print(report(cwd))
    except Stop as stop:
        print(stop)
        return stop.code
    except mflib.kept.Broken as broken:
        print(f"conduct: cannot run — {broken}")
        return 2
    return 0


def _check_command(cwd: Path, stage: str, target: str) -> int:
    """Print a stage's check; return 0 on pass, 1 on fail.

    `probe` takes the scratch repo's path instead of a change id.
    """
    if stage == "probe":
        reason = check_probe(Path(target), None)
    else:
        primary = primary_of(cwd)
        if (version := find_version(primary, target)) is None:
            raise Stop(2, f"check: cannot run — no version branch holds {target}")
        reason = check(primary, stage, version)
    print(f"check: {stage} · {'pass' if reason is None else f'fail — {reason}'}")
    return 0 if reason is None else 1


if __name__ == "__main__":
    sys.exit(main())
