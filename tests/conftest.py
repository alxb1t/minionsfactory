"""Hold every test's home, global git config and XDG folders under its own `tmp_path`.

Why: the suite runs on every core, so no test may share the operator's home or another
test's state — 0065-gate-hardening design D1.
"""

import functools
import os
import shlex
import tempfile
from pathlib import Path

import pytest
from mflib import platform

HOST = platform.OS

NO_MODE_REFUSAL = (
    "a file of mode 0 is not refused here: the process is root or holds its override"
)

ISOLATED = {
    "XDG_CONFIG_HOME": ".config",
    "XDG_DATA_HOME": ".local/share",
    "XDG_CACHE_HOME": ".cache",
}


@pytest.fixture(autouse=True)
def isolated_home(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path_factory: pytest.TempPathFactory,
) -> Path:
    """Return the home folder this test runs with, under its `tmp_path`."""
    home = tmp_path / "isolated-home"
    home.mkdir()
    # Why: 0111-sandbox-tmp design D1
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path_factory.getbasetemp()))
    monkeypatch.setenv("TMPDIR", str(tmp_path_factory.mktemp("tmp")))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(home / ".gitconfig"))
    # Why: 0123-linux-ci-green design D3 — a missing identity fails here as on Linux.
    # Why: 0171-cloud-root-ci design D3 — a commit starts no background upkeep.
    (home / ".gitconfig").write_text(
        "[user]\n\tuseConfigOnly = true\n"
        "[gc]\n\tauto = 0\n"
        "[maintenance]\n\tauto = false\n"
    )
    for name, folder in ISOLATED.items():
        monkeypatch.setenv(name, str(home / folder))
    # Why: 0100-worker-diet design D2 — `_plugins_off` reads the operator's otherwise.
    monkeypatch.delenv("CLAUDE_CONFIG_DIR", raising=False)
    return home


@pytest.fixture(scope="session")
def host() -> str:
    """Return the host's side, read at import, before any test sets `platform.OS`."""
    return HOST


@pytest.fixture(autouse=True)
def macos_side(monkeypatch: pytest.MonkeyPatch) -> None:
    """Run the test on the port's macOS side; a test of the Linux side sets `linux`.

    Why: 0131-linux-runner design D7.
    """
    monkeypatch.setattr(platform, "OS", "macos")


@pytest.fixture
def fake_sandbox_exec(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `sandbox-exec` first on `PATH`; return the file its profile lands in.

    It refuses a first word but `-p`, then writes the profile and runs the rest
    unconfined (no Seatbelt nests). Why: 0108-converge-script C5, 0128 design D8.
    """
    folder = tmp_path / "fake-bin"
    folder.mkdir()
    profile = tmp_path / "profile.sb"
    fake = folder / "sandbox-exec"
    target = shlex.quote(str(profile))
    fake.write_text(
        "#!/bin/sh\n"
        'if [ "$1" != "-p" ]; then\n'
        '  echo "sandbox-exec: want -p, got $1" >&2\n'
        "  exit 64\n"
        "fi\n"
        f"printf '%s' \"$2\" > {target}\n"
        "shift 2\n"
        'exec "$@"\n'
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    return profile


@pytest.fixture
def fake_bwrap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Put a fake `bwrap` first on `PATH`; return the file its arguments land in.

    One argument a line; each call adds a line to `bwrap-calls.txt`; it drops every
    argument up to the first `--`, then runs the rest. Why: 0131-linux-runner D7.
    """
    folder = tmp_path / "fake-bwrap-bin"
    folder.mkdir()
    argv = tmp_path / "bwrap-argv.txt"
    calls = tmp_path / "bwrap-calls.txt"
    fake = folder / "bwrap"
    fake.write_text(
        "#!/bin/sh\n"
        f"printf '%s\\n' \"$@\" > {shlex.quote(str(argv))}\n"
        f"echo call >> {shlex.quote(str(calls))}\n"
        'while [ "$#" -gt 0 ]; do\n'
        '  if [ "$1" = "--" ]; then shift; break; fi\n'
        "  shift\n"
        "done\n"
        'exec "$@"\n'
    )
    fake.chmod(0o755)
    monkeypatch.setenv("PATH", str(folder), prepend=os.pathsep)
    return argv


@functools.cache
def refused_mode_zero() -> bool:
    """Return whether this process is refused a read of a file of mode 0."""
    with tempfile.TemporaryDirectory() as folder:
        probe = Path(folder) / "probe"
        probe.write_text("x")
        probe.chmod(0)
        try:
            probe.read_text()
        except PermissionError:
            return True
        finally:
            probe.chmod(0o600)
    return False


def skip_unless_refused() -> None:
    """Skip the test where a file of mode 0 is not refused to this process."""
    if not refused_mode_zero():
        pytest.skip(NO_MODE_REFUSAL)
