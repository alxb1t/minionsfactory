"""The cut's search script: each search run at HEAD as argv, and `I19`'s shape.

Real git and grep in a scratch repository. Why: 0066-plan-halts design D1.
"""

import importlib.util
import io
import os
import subprocess
import sys
import tarfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

_REPO = Path(__file__).resolve().parent.parent
_SCRIPT = _REPO / "skills" / "mf-cut-change" / "scripts" / "verify_check.py"


def _load(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location("verify_check", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


verify_check = _load(_SCRIPT)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=mf", "-c", "user.email=mf@example.invalid"]
        + ["-c", "commit.gpgsign=false", *args],
        cwd=root,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _repo(root: Path, files: dict[str, str]) -> Path:
    """Commit `files` in a new repository at `root`; return it."""
    root.mkdir(exist_ok=True)
    _git(root, "init", "-q")
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "base")
    return root


def _tasks(*subtasks: str) -> str:
    body = "".join(f"- [ ] {task}\n" for task in subtasks)
    return f"## Progress\n\n- [ ] 1 — One\n\n## 1 — One\n\n{body}"


def _run(
    root: Path,
    tasks: str,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[int, str]:
    """Write `tasks` beside the repository, untracked; return the exit and stdout."""
    path = root / "openspec" / "changes" / "0002-x" / "tasks.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(tasks)
    monkeypatch.chdir(root)
    code = verify_check.main([str(path.relative_to(root))])
    return code, capsys.readouterr().out


def test_a_search_prints_the_lines_it_matches_at_head(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(
        tmp_path / "repo",
        {
            "app/drawer.css": ".drawer {\n  width: 720px;\n}\n",
            "app/page.css": ".page { max-width: 720px; }\n",
            "app/twice.css": ".a { width: 720px; }\n.b { width: 720px; }\n",
            "app/states.py": 'STATES = ["ready", "stock_wait"]\n',
            "app/schema.json": '{"$schema": "a|b"}\n',
            "docs/decisions.md": "## D24\n\nSee (D25).\n\n## D25\n",
        },
    )
    # The working tree's edit is not HEAD's, and an untracked file is not in HEAD.
    (root / "app" / "page.css").write_text(".page { max-width: 640px; }\n")
    (root / "notes.md").write_text("720px\n")
    tasks = _tasks(
        "1.1 Set the drawer to `480px`.\n"
        "  Verify: `grep -c '720px' app/twice.css` prints `1`.",
        "1.2 Drop the state.\n"
        "  Verify: `git grep -n '\"stock_wait\"' -- app/` prints nothing.",
        "1.3 Cite D25.\n  Verify: `grep -rn '(D25)' docs` prints a line.",
    )
    code, out = _run(root, tasks, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: app/twice.css:1: .a { width: 720px; }",
        "1.1: app/twice.css:2: .b { width: 720px; }",
        "1.1: I19 — an exact count `1` beside 2 matches: "
        "`grep -c '720px' app/twice.css`",
        '1.2: app/states.py:1: STATES = ["ready", "stock_wait"]',
        "1.3: docs/decisions.md:3: See (D25).",
        "verify: halt — I19: 1.1",
    ]

    # The count is the point when it holds: no break, the matches still printed.
    fits = _tasks(
        "1.1 x\n  Verify: `grep --count '720px' app/drawer.css` reports `1`.",
        "1.2 A sub-task with no check is not the script's to read.",
        "1.3 Run it before the first `Verify:` in `a.md`.\n"
        "  Verify: `grep -n 'first' app/states.py` prints nothing.",
        # A revision before `--` is searched there, its name before each path.
        "1.4 x\n  Verify: `git grep -n 'stock_wait' HEAD -- app/` prints a line.",
        # A quoted `$` or operator is the pattern's, not the shell's.
        "1.5 x\n  Verify: `grep -nF '$schema' app/schema.json` prints a line.",
        "1.6 x\n  Verify: `grep -n '|' app/schema.json` prints a line.",
        # A revision with no `--` after it is searched there too.
        "1.7 x\n  Verify: `git grep -n 'stock_wait' HEAD` prints a line.",
        # An escaped `$` is the pattern's too.
        "1.8 x\n  Verify: `grep -nF \\$schema app/schema.json` prints a line.",
        # `cd` as a pattern is no command.
        "1.9 x\n  Verify: `grep -n cd app/states.py` prints nothing.",
    )
    code, out = _run(root, fits, capsys, monkeypatch)
    assert code == 0, out
    assert out.splitlines() == [
        "1.1: app/drawer.css:2:   width: 720px;",
        '1.4: HEAD:app/states.py:1: STATES = ["ready", "stock_wait"]',
        '1.5: app/schema.json:1: {"$schema": "a|b"}',
        '1.6: app/schema.json:1: {"$schema": "a|b"}',
        '1.7: HEAD:app/states.py:1: STATES = ["ready", "stock_wait"]',
        '1.8: app/schema.json:1: {"$schema": "a|b"}',
        "verify: every check is one plain command",
    ]


def test_a_span_after_an_output_verb_is_no_command(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    tasks = _tasks(
        "1.1 x\n  Verify: `grep -n zzz a.md` exits `1` with the text `$(date)`.",
        "1.2 x\n  Verify: `grep -n one a.md` prints a line, then `grep -n $HOME a.md` "
        "prints nothing.",
    )
    code, out = _run(root, tasks, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.2: a.md:1: one",
        "1.2: I19 — a shell variable: `grep -n $HOME a.md`",
        "verify: halt — I19: 1.2",
    ]


def test_a_command_after_an_output_verb_is_refused_at_the_cut(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    refused = _tasks(
        "1.1 x\n  Verify: `grep -n one a.md` prints one integer, a space and `a.md`.",
        "1.2 x\n  Verify: `grep -n one a.md` prints a line of `$(date)`.",
    )
    code, out = _run(root, refused, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — a command after an output verb: `a.md`",
        "1.2: I19 — a command after an output verb: `$(date)`",
        "verify: halt — I19: 1.1, 1.2",
    ]

    # Each conjunct alone lets the form pass: no verb between the commands, a `then`
    # or a sentence end between them, a `, and` clause, and no command before the verb.
    holds = _tasks(
        "1.1 x\n  Verify: `grep -n one a.md` and `grep -c one a.md` exit 0.",
        "1.2 x\n  Verify: `grep -n one a.md` prints a line, then `grep -c one a.md` "
        "exits `0`.",
        "1.3 x\n  Verify: `grep -n one a.md` prints a line. Then `grep -c one a.md` "
        "exits `0`.",
        "1.4 x\n  Verify: `grep -n one a.md` exits `0`, and `grep -c one a.md` prints "
        "`1`.",
        "1.5 x\n  Verify: `grep -n one a.md` prints a line, and also "
        "`grep -c one a.md` exits `0`.",
        "1.6 x\n  Verify: the line holds a thing `grep -n one a.md`.",
    )
    code, out = _run(root, holds, capsys, monkeypatch)
    assert code == 0, out
    assert out.splitlines() == [
        *[f"1.{n}: a.md:1: one" for n in (1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6)],
        "verify: every check is one plain command",
    ]

    # A `**HUMAN` phase's `Verify:` is read like any other.
    human = (
        "## Progress\n\n- [ ] 1 — One **HUMAN**\n\n## 1 — One\n\n"
        "- [ ] 1.1 x\n  Verify: `grep -n one a.md` prints a line of `a.md`.\n"
    )
    code, out = _run(root, human, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — a command after an output verb: `a.md`",
        "verify: halt — I19: 1.1",
    ]


def test_oxford_comma_and_e_g_are_refused(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    refused = _tasks(
        "1.1 x\n  Verify: `grep -n one a.md` prints one integer, a space, and `a.md`.",
        "1.2 x\n  Verify: `grep -n one a.md` prints a line, e.g. `grep -c one a.md`.",
        "1.3 x\n  Verify: `grep -n one a.md` prints a line, i.e. `grep -c one a.md`.",
    )
    code, out = _run(root, refused, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — a command after an output verb: `a.md`",
        "1.2: I19 — a command after an output verb: `grep -c one a.md`",
        "1.3: I19 — a command after an output verb: `grep -c one a.md`",
        "verify: halt — I19: 1.1, 1.2, 1.3",
    ]

    # A clause stands when a verb follows its span, `, and` or `, or`; a sentence
    # end stands when `e.g.` is no part of the gap.
    holds = _tasks(
        "1.1 x\n  Verify: `grep -n one a.md` exits `0`, or `grep -c one a.md` prints "
        "`1`.",
        "1.2 x\n  Verify: `grep -n one a.md` prints a line, e.g. one. Then "
        "`grep -c one a.md` exits `0`.",
    )
    code, out = _run(root, holds, capsys, monkeypatch)
    assert code == 0, out
    assert out.splitlines() == [
        *[f"1.{n}: a.md:1: one" for n in (1, 1, 2, 2)],
        "verify: every check is one plain command",
    ]


def test_searched_range_is_no_range(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "see origin/main... here\nmain..HEAD\n"})
    tasks = _tasks(
        "1.1 x\n  Verify: `git grep -n origin/main... -- a.md` prints a line.",
        "1.2 x\n  Verify: `grep -n -e main..HEAD a.md` prints a line.",
        "1.3 x\n  Verify: `git diff main..HEAD -- a.md` prints a line.",
    )
    code, out = _run(root, tasks, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: a.md:1: see origin/main... here",
        "1.2: a.md:2: main..HEAD",
        "1.3: I19 — a range: main..HEAD: `git diff main..HEAD -- a.md`",
        "verify: halt — I19: 1.3",
    ]


def test_a_check_out_of_shape_breaks_and_is_not_run(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "x\n"})
    # A file outside the repository, named whole or climbed to from the tree.
    secret = tmp_path / "secret.md"
    secret.write_text("x\n")
    climb = "../" * 40 + str(secret).lstrip("/")
    tasks = _tasks(
        "1.1 x\n  Verify: `for i in $(seq 20); do make check; done` exits 0.",
        "1.2 x\n  Verify: `while true; do grep -n x a.md; done` prints `x`.",
        "1.3 x\n  Verify: `cd docs && grep -n x a.md` prints a line.",
        "1.4 x\n  Verify: `LIMIT=3 make check` exits 0, and `grep -n $HOME a.md` "
        "prints nothing.",
        "1.5 x\n  Verify: `` grep -n `x` a.md `` prints a line.",
        '1.6 x\n  Verify: `grep -n "$(touch pwned)" a.md` prints nothing.',
        # An option outside the search's list may run a program: a pager, here.
        "1.7 x\n  Verify: `git grep --no-cached '--open-files-in-pager=touch pwned' "
        "-e x -- a.md` prints a line.",
        f"1.8 x\n  Verify: `grep -n x {secret}` prints a line.",
        f"1.9 x\n  Verify: `grep -rn x {climb}` prints a line.",
        # A short option off the list, `e` not last in its word, and `f`, which reads
        # a file of patterns.
        f"1.10 x\n  Verify: `grep -eo x {secret}` prints a line.",
        f"1.11 x\n  Verify: `grep -n -f {secret} a.md` prints a line.",
        # The first file operand is a file when the pattern came with `-e`.
        f"1.12 x\n  Verify: `grep -n -e x {secret} a.md` prints a line.",
        # A command after an operator, or after `then`, is a command.
        "1.13 x\n  Verify: `grep -n x a.md; cd /` prints a line.",
        "1.14 x\n  Verify: `if grep -n x a.md; then cd /; fi` prints a line.",
        # `-L` prints the files that do not match, and exits 1 or 0 by the grep.
        "1.15 x\n  Verify: `grep -L x a.md` prints nothing.",
    )
    code, out = _run(root, tasks, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — `$(…)` · a loop: `for i in $(seq 20); do make check; done`",
        "1.2: I19 — a loop: `while true; do grep -n x a.md; done`",
        "1.3: I19 — `cd`: `cd docs && grep -n x a.md`",
        "1.4: I19 — a shell variable: `LIMIT=3 make check`",
        "1.4: I19 — a shell variable: `grep -n $HOME a.md`",
        "1.5: I19 — a backtick: `grep -n `x` a.md`",
        '1.6: I19 — `$(…)`: `grep -n "$(touch pwned)" a.md`',
        "1.7: I19 — an option the search does not run: --no-cached · "
        "--open-files-in-pager=touch pwned: `git grep --no-cached "
        "'--open-files-in-pager=touch pwned' -e x -- a.md`",
        f"1.8: I19 — a path outside the repository: {secret}: `grep -n x {secret}`",
        f"1.9: I19 — a path outside the repository: {climb}: `grep -rn x {climb}`",
        f"1.10: I19 — an option the search does not run: -eo: `grep -eo x {secret}`",
        "1.11: I19 — an option the search does not run: -f: "
        f"`grep -n -f {secret} a.md`",
        f"1.12: I19 — a path outside the repository: {secret}: "
        f"`grep -n -e x {secret} a.md`",
        "1.13: I19 — `cd`: `grep -n x a.md; cd /`",
        "1.14: I19 — `cd`: `if grep -n x a.md; then cd /; fi`",
        "1.15: I19 — an option the search does not run: -L: `grep -L x a.md`",
        "verify: halt — I19: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, "
        "1.11, 1.12, 1.13, 1.14, 1.15",
    ]
    assert not (root / "pwned").exists()


def test_a_form_the_close_refuses_breaks_at_the_cut(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(
        tmp_path / "repo",
        {
            "app/drawer.css": ".drawer {\n  width: 720px;\n}\n",
            "app/page.css": ".page { max-width: 720px; }\n",
            "a.md": "one two three\n",
        },
    )
    refused = _tasks(
        "1.1 x\n  Verify: `git grep -c drawer HEAD -- app/` prints `1`.",
        "1.2 x\n  Verify: `grep -c 720px app/drawer.css app/page.css` prints `1`.",
        "1.3 x\n  Verify: `grep -rc 720px app` prints `1`.",
        "1.4 x\n  Verify: `grep -n 720px app/drawer.css` prints `1`.",
        "1.5 x\n  Verify: `grep -L 720px app/drawer.css` prints nothing.",
        "1.6 x\n  Verify: `git grep --files-without-match drawer` prints nothing.",
        "1.7 x\n  Verify: `grep --count -R 720px app` prints `1`.",
        "1.8 x\n  Verify: `git diff main..HEAD -- a.md` prints a line.",
        "1.9 x\n  Verify: `git diff origin/main...HEAD -- a.md` prints a line.",
        "1.10 x\n  Verify: `head -n 3 a.md:12-20` prints a line.",
        "1.11 x\n  Verify: `grep -n 'one two three' a.md` prints a line.",
        "1.12 x\n  Verify: `grep -n -e '^one two three$' a.md` prints a line.",
        # A HALT CHECK checks the state before the edits: counts and `-L` stay refused.
        "1.13 **HALT CHECK** x\n  Verify: `git grep -c drawer -- app/` prints `1`, and "
        "`grep -L x a.md` prints nothing.",
        # `HEAD` left out is still `HEAD`.
        "1.14 x\n  Verify: `git log main.. -- a.md` prints a line.",
        "1.15 x\n  Verify: `git log origin/main... -- a.md` prints a line.",
    )
    code, out = _run(root, refused, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — a count on git grep: `git grep -c drawer HEAD -- app/`",
        "1.2: I19 — a count on grep -c over more than one file: "
        "`grep -c 720px app/drawer.css app/page.css`",
        "1.3: I19 — a count on grep -c with -r or -R: `grep -rc 720px app`",
        "1.4: I19 — a count on grep with no -c or --count: "
        "`grep -n 720px app/drawer.css`",
        "1.5: I19 — an option the search does not run: -L: "
        "`grep -L 720px app/drawer.css`",
        "1.6: I19 — an option the search does not run: --files-without-match: "
        "`git grep --files-without-match drawer`",
        "1.7: I19 — a count on grep -c with -r or -R: `grep --count -R 720px app`",
        "1.8: I19 — a range: main..HEAD: `git diff main..HEAD -- a.md`",
        "1.9: I19 — a range: origin/main...HEAD: `git diff origin/main...HEAD -- a.md`",
        "1.10: I19 — a line number: a.md:12-20: `head -n 3 a.md:12-20`",
        "1.11: I19 — a prose phrase: one two three: `grep -n 'one two three' a.md`",
        "1.12: I19 — a prose phrase: ^one two three$: "
        "`grep -n -e '^one two three$' a.md`",
        "1.13: I19 — a count on git grep: `git grep -c drawer -- app/`",
        "1.13: I19 — an option the search does not run: -L: `grep -L x a.md`",
        "1.14: I19 — a range: main..: `git log main.. -- a.md`",
        "1.15: I19 — a range: origin/main...: `git log origin/main... -- a.md`",
        "verify: halt — I19: 1.1, 1.2, 1.3, 1.4, 1.5, 1.6, 1.7, 1.8, 1.9, 1.10, "
        "1.11, 1.12, 1.13, 1.14, 1.15",
    ]

    # The forms that stand: a range to another branch, two words, a word with a
    # symbol in it, `grep -c` over one file, and each stale form in a HALT CHECK.
    holds = _tasks(
        "1.1 x\n  Verify: `git diff other..HEAD -- a.md` prints a line.",
        "1.2 x\n  Verify: `grep -n 'one two' a.md` prints a line.",
        "1.3 x\n  Verify: `grep -n 'one-two three four' a.md` prints nothing.",
        "1.4 x\n  Verify: `grep -c 720px app/drawer.css` prints `1`.",
        "1.5 **HALT CHECK** x\n  Verify: `git diff main..HEAD -- a.md` prints a line.",
        "1.6 **HALT CHECK** x\n  Verify: `head -n 3 a.md:12-20` prints a line.",
        "1.7 **HALT CHECK** x\n  Verify: `grep -n 'one two three' a.md` prints a line.",
        # A search pattern is no line number, though it reads `<word>:<digits>`.
        "1.8 x\n  Verify: `grep -n localhost:8080 a.md` prints nothing.",
    )
    code, out = _run(root, holds, capsys, monkeypatch)
    assert code == 0, out
    assert out.splitlines() == [
        "1.2: a.md:1: one two three",
        "1.4: app/drawer.css:2:   width: 720px;",
        "1.7: a.md:1: one two three",
        "verify: every check is one plain command",
    ]

    # A default branch that cannot be read stops the check: git did not run.
    def missing(*_: object, **__: object) -> None:
        raise FileNotFoundError

    monkeypatch.setattr(verify_check.subprocess, "run", missing)
    ranged = _tasks("1.1 x\n  Verify: `git diff main..HEAD` prints a line.")
    code, out = _run(root, ranged, capsys, monkeypatch)
    assert (code, out) == (2, "verify: cannot check — git symbolic-ref did not run\n")


def test_a_check_that_runs_the_gate_breaks_at_the_cut(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one two three\n"})
    refused = _tasks(
        "1.1 x\n  Verify: `make gate` exits `0`.",
        "1.2 x\n  Verify: `make -j4 gate` exits `0`.",
        "1.3 x\n  Verify: `grep -n x a.md; make gate` exits `0`.",
        '1.4 x\n  Verify: `make "gate"` exits `0`.',
    )
    code, out = _run(root, refused, capsys, monkeypatch)
    assert code == 1, out
    assert out.splitlines() == [
        "1.1: I19 — `make gate`: `make gate`",
        "1.2: I19 — `make gate`: `make -j4 gate`",
        "1.3: I19 — `make gate`: `grep -n x a.md; make gate`",
        '1.4: I19 — `make gate`: `make "gate"`',
        "verify: halt — I19: 1.1, 1.2, 1.3, 1.4",
    ]

    # Each conjunct alone holds: `make` starts no command; `gate` past an operator.
    holds = _tasks(
        "1.1 x\n  Verify: `make check` exits `0`.",
        "1.2 x\n  Verify: `grep -n gate a.md` prints nothing.",
        "1.3 x\n  Verify: `grep -n 'make gate' a.md` prints nothing.",
        "1.4 x\n  Verify: `uv run make gate` exits `0`.",
        "1.5 x\n  Verify: `make check; echo gate` exits `0`.",
        "1.6 x\n  Verify: `make -n gate` prints `pytest`.",
        "1.7 x\n  Verify: `make --dry-run gate` prints `pytest`.",
    )
    code, out = _run(root, holds, capsys, monkeypatch)
    assert (code, out) == (0, "verify: every check is one plain command\n")


def test_a_search_runs_with_no_shell(tmp_path: Path) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    tasks = root / "tasks.md"
    tasks.write_text(
        _tasks(
            "1.1 x\n  Verify: `grep -n one a.md > out.txt; touch pwned` prints x.",
            "1.2 x\n  Verify: `grep -n one missing.md` prints a line, and `uv run "
            "pytest -q` reports `3 passed`; `a.md` holds `$HOME` and `$PATH`.",
        )
    )
    result = subprocess.run(
        [sys.executable, str(_SCRIPT), "tasks.md"],
        cwd=root,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout
    assert result.stdout.splitlines() == [
        "1.1: a.md:1: one",
        "1.2: grep: missing.md: No such file or directory",
        "verify: every check is one plain command",
    ]
    assert not (root / "out.txt").exists() and not (root / "pwned").exists()


@pytest.mark.parametrize(
    "verify",
    [
        "`grep -n 'one a.md` prints a line.",
        "`grep -n one a.md prints a line.",
    ],
)
def test_an_unparsable_check_exits_2(
    verify: str,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    code, out = _run(root, _tasks(f"1.1 x\n  Verify: {verify}"), capsys, monkeypatch)
    assert code == 2, out
    assert out.startswith("verify: cannot check — 1.1: "), out


def test_what_cannot_run_exits_2(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.chdir(tmp_path)
    assert verify_check.main(["missing.md"]) == 2
    assert capsys.readouterr().out.startswith("verify: cannot check — missing.md: ")

    # No repository: HEAD's export fails.
    bare = tmp_path / "bare"
    bare.mkdir()
    search = _tasks("1.1 x\n  Verify: `grep -n one a.md` prints a line.")
    code, out = _run(bare, search, capsys, monkeypatch)
    assert code == 2, out
    assert out.startswith("verify: cannot check — git archive failed: "), out

    root = _repo(tmp_path / "repo", {"a.md": "one\n"})
    # A `git grep` git refuses ran nothing: a revision it cannot read.
    tree = _tasks("1.1 x\n  Verify: `git grep -n one nosuch -- a.md` prints a line.")
    code, out = _run(root, tree, capsys, monkeypatch)
    assert code == 2, out
    assert out.startswith("verify: cannot check — 1.1: git grep failed: fatal: "), out

    # A tree tracking a link out of it: a `git grep` judges its paths with no export,
    # and a `grep`, whose paths need one, cannot be judged.
    linked = _repo(tmp_path / "linked", {"a.md": "one\n"})
    (linked / "link").symlink_to("/usr/share")
    _git(linked, "add", "link")
    _git(linked, "commit", "-q", "-m", "link")
    tracked = _tasks("1.1 x\n  Verify: `git grep -n one -- a.md` prints a line.")
    code, out = _run(linked, tracked, capsys, monkeypatch)
    assert (code, out.splitlines()) == (
        0,
        ["1.1: a.md:1: one", "verify: every check is one plain command"],
    )
    code, out = _run(linked, search, capsys, monkeypatch)
    assert code == 2, out
    assert out.startswith(
        "verify: cannot check — 1.1: HEAD's tree holds a link out of it: "
    ), out
    assert "'link'" in out, out

    def missing(*_: object, **__: object) -> None:
        raise FileNotFoundError

    monkeypatch.setattr(verify_check.subprocess, "run", missing)
    code, out = _run(root, search, capsys, monkeypatch)
    assert (code, out) == (2, "verify: cannot check — git is missing\n")

    def slow(*_: object, **__: object) -> None:
        raise subprocess.TimeoutExpired("git", 1)

    monkeypatch.setattr(verify_check.subprocess, "run", slow)
    code, out = _run(root, search, capsys, monkeypatch)
    assert (code, out) == (2, "verify: cannot check — git archive timed out\n")


_GIT = ["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null"]
_GUARDED = {"GIT_NO_LAZY_FETCH": "1", "GIT_NO_REPLACE_OBJECTS": "1"}


def _kwargs(env: dict[str, str] | None = None) -> dict[str, object]:
    """Return the keywords the runner gives `subprocess.run` for a call run here."""
    return {
        "cwd": Path.cwd(),
        "capture_output": True,
        "encoding": "utf-8",
        "env": {**(os.environ if env is None else env), **_GUARDED},
        "errors": "replace",
        "input": None,
        "timeout": 60,
    }


def _answering(
    monkeypatch: pytest.MonkeyPatch,
    answer: Callable[[list[str]], subprocess.CompletedProcess[str]],
) -> list[tuple[list[str], dict[str, object]]]:
    seen: list[tuple[list[str], dict[str, object]]] = []

    def run(argv: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs))
        return answer(argv)

    monkeypatch.setattr(subprocess, "run", run)
    return seen


def _done(
    code: int = 0, out: str = "", err: str = ""
) -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, out, err)


def _tar(**members: bytes) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        for name, data in members.items():
            info = tarfile.TarInfo(name)
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def test_pin_git_returns_stdout_and_runs_here_with_the_given_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen = _answering(monkeypatch, lambda argv: _done(0, "out\n"))
    assert verify_check._git(["log", "-1"], "git log") == "out\n"
    assert verify_check._git(["log"], "git log", {"ONLY": "this"}) == "out\n"
    assert seen == [
        (_GIT + ["log", "-1"], _kwargs()),
        (_GIT + ["log"], _kwargs({"ONLY": "this"})),
    ]


def test_pin_git_stops_with_2_naming_what_failed_a_missing_git_and_a_timeout(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    boom = "�\n fatal: boom\nmore\n"
    _answering(monkeypatch, lambda argv: _done(128, "", boom))
    with pytest.raises(verify_check.Stop) as failed:
        verify_check._git(["archive"], "git archive")
    assert (failed.value.code, str(failed.value)) == (
        2,
        "verify: cannot check — git archive failed: �",
    )
    _answering(monkeypatch, lambda argv: _done(1, "", "\n fatal: boom\n"))
    with pytest.raises(verify_check.Stop) as plain:
        verify_check._git(["archive"], "git archive")
    assert str(plain.value) == "verify: cannot check — git archive failed: fatal: boom"

    def missing(*args: object, **kwargs: object) -> None:
        raise FileNotFoundError(2, "No such file or directory")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(verify_check.Stop) as absent:
        verify_check._git(["archive"], "git archive")
    assert (absent.value.code, str(absent.value)) == (
        2,
        "verify: cannot check — git is missing",
    )

    def slow(*args: object, **kwargs: object) -> None:
        raise subprocess.TimeoutExpired(["git"], 60)

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(verify_check.Stop) as late:
        verify_check._git(["read-tree", "HEAD"], "git read-tree")
    assert str(late.value) == "verify: cannot check — git read-tree timed out"


def test_pin_head_resolves_a_word_by_rev_parse(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _answering(monkeypatch, lambda argv: _done(0))
    head = verify_check.Head(tmp_path)
    assert head.resolves("main") is True
    assert seen[0] == (_GIT + ["rev-parse", "--verify", "--quiet", "main"], _kwargs())
    _answering(monkeypatch, lambda argv: _done(1))
    assert head.resolves("nope") is False


def _writes_the_tar(
    data: bytes,
) -> Callable[[list[str]], subprocess.CompletedProcess[str]]:
    """Return an answer that writes `data` where `git archive -o` is told to."""

    def answer(argv: list[str]) -> subprocess.CompletedProcess[str]:
        Path(argv[argv.index("-o") + 1]).write_bytes(data)
        return _done(0)

    return answer


def test_pin_head_exports_the_tar_git_archive_writes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen = _answering(monkeypatch, _writes_the_tar(_tar(**{"a.txt": b"a\n"})))
    head = verify_check.Head(tmp_path)
    tree = head.export()
    assert tree == tmp_path / "tree"
    assert (tree / "a.txt").read_text() == "a\n"
    assert head.export() == tree
    assert [argv for argv, _ in seen] == [
        _GIT + ["archive", "--format=tar", "-o", str(tmp_path / "tree.tar"), "HEAD"]
    ]


def test_pin_head_a_link_out_of_the_tree_is_unparsed(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w") as tar:
        link = tarfile.TarInfo("out")
        link.type = tarfile.SYMTYPE
        link.linkname = "/etc/passwd"
        tar.addfile(link)
    _answering(monkeypatch, _writes_the_tar(buffer.getvalue()))
    with pytest.raises(verify_check.Unparsed) as unparsed:
        verify_check.Head(tmp_path).export()
    assert str(unparsed.value).startswith("HEAD's tree holds a link out of it: ")


def test_pin_head_indexes_head_in_a_scratch_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("MF_PIN_KEPT", "yes")
    seen = _answering(monkeypatch, lambda argv: _done(0))
    head = verify_check.Head(tmp_path)
    env = head.index()
    assert env["GIT_INDEX_FILE"] == str(tmp_path / "index")
    assert env["MF_PIN_KEPT"] == "yes"
    assert head.index() is env
    assert [argv for argv, _ in seen] == [_GIT + ["read-tree", "HEAD"]]
    assert seen[0][1]["env"] == {**env, **_GUARDED}


def test_pin_head_runs_a_git_grep_of_a_revision_or_of_the_index(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    argv = ["git", "grep", "--no-color", "-n", "x"]
    names = verify_check.Search(argv, [], [], "main", ["x"], "git grep")

    def answer(called: list[str]) -> subprocess.CompletedProcess[str]:
        if "rev-parse" in called:
            return _done(0)
        return _done(0, "a.py:1:x\n", "warn\n")

    seen = _answering(monkeypatch, answer)
    assert verify_check.Head(tmp_path).run(names) == ["a.py:1:x", "warn"]
    assert [call for call, _ in seen] == [
        _GIT + ["rev-parse", "--verify", "--quiet", "main"],
        _GIT + argv[1:],
    ]
    assert seen[1][1] == _kwargs()

    # a revision git cannot read is searched in the index of HEAD, `--cached`
    def unread(called: list[str]) -> subprocess.CompletedProcess[str]:
        if "rev-parse" in called:
            return _done(1)
        return _done(0, "a.py:1:x\n")

    seen = _answering(monkeypatch, unread)
    assert verify_check.Head(tmp_path).run(names) == ["a.py:1:x"]
    assert [call for call, _ in seen][1:] == [
        _GIT + ["read-tree", "HEAD"],
        _GIT + ["grep", "--cached", "--no-color", "-n", "x"],
    ]
    assert seen[2][1]["env"] == {
        **os.environ,
        "GIT_INDEX_FILE": str(tmp_path / "index"),
        **_GUARDED,
    }


def test_pin_head_a_git_grep_above_exit_1_is_unparsed_with_its_first_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    names = verify_check.Search(["git", "grep", "-n", "x"], [], [], None, ["x"], "")

    def grep_exits(
        code: int, err: str
    ) -> Callable[[list[str]], subprocess.CompletedProcess[str]]:
        def answer(called: list[str]) -> subprocess.CompletedProcess[str]:
            return _done(0) if "read-tree" in called else _done(code, "", err)

        return answer

    _answering(monkeypatch, grep_exits(128, "fatal: bad\nmore\n"))
    with pytest.raises(verify_check.Unparsed) as bad:
        verify_check.Head(tmp_path).run(names)
    assert str(bad.value) == "git grep failed: fatal: bad"
    _answering(monkeypatch, grep_exits(2, ""))
    with pytest.raises(verify_check.Unparsed) as silent:
        verify_check.Head(tmp_path).run(names)
    assert str(silent.value) == "git grep failed: no message"
    _answering(monkeypatch, grep_exits(1, "nothing\n"))
    assert verify_check.Head(tmp_path).run(names) == ["nothing"]
