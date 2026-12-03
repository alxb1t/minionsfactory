"""Pinning cases for group D: the evidence bundle's reads, `codebase.py`, `corpus.py`.

Written for the `factory-local` mutation run at 80c1ce1a.
Today's behaviour, right or wrong.
"""

import importlib.util
import json
import subprocess
import sys
import tomllib
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest
from test_converge import (  # noqa: F401  (`host` is the fixture)
    _CHANGE,
    Host,
    _commit,
    _converge,
    host,
)

_REPO = Path(__file__).resolve().parent.parent
_SCRIPTS = _REPO / "scripts"


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


codebase = _load(_SCRIPTS / "metrics" / "codebase.py", "codebase_d")
corpus = _load(_SCRIPTS / "corpus.py", "corpus_d")


def _write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text)


# ---------------------------------------------------------------- converge `_evidence`


def _frozen(
    host: Host,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Any, list[Path]]:
    """Freeze one fix commit that removes `A`; return the text getter and the reads."""
    converge = _converge()
    reads: list[Path] = []
    scope = converge["_evidence"].__globals__
    real = scope["_read"]

    def spy(path: Path) -> str:
        reads.append(path)
        return real(path)

    monkeypatch.setitem(scope, "_read", spy)
    host.printed["plan_check.py"] = "plan: clean\n"
    host.printed["git"] = "docs/guide.md:41:call A to start\nsrc/a.py:1:A = 1\n"
    base = _commit(host.tree, {"src/b.py": "X = 1\n"}, "feat(0001-a): b")
    fixed = _commit(
        host.tree,
        {"src/a.py": "B = 1  # see docs/guide.md\n"},
        "fix(0001-a): it",
    )
    context = converge["Context"](host, _CHANGE, host.tree, {}, 1e12)
    converge["open_run"](context)
    context.base = base
    converge["freeze"](context, base, fixed)
    return converge, reads


def test_ev_the_evidence_reads_the_report_and_the_design_and_writes_evidence_md(
    host: Host,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _, reads = _frozen(host, monkeypatch)

    # turns: D10  # noqa: ERA001
    assert reads == [
        host.tree / ".factory" / "local" / "test-report.xml",
        host.tree / "openspec" / "changes" / _CHANGE / "design.md",
    ]
    # The file is made under exactly this name (a case-blind disk would hide a capital).
    names = {p.name for p in host.folder().iterdir()}
    assert "evidence.md" in names and "EVIDENCE.MD" not in names


def test_ev_a_mention_in_a_file_the_patch_does_not_touch_is_stale(
    host: Host,  # noqa: F811
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _frozen(host, monkeypatch)

    text = (host.folder() / "evidence.md").read_text()
    # `docs/guide.md` is named inside the patch's text but is no file it changes: it
    # is listed. `src/a.py` is a changed file: its mention is not.
    assert "## Stale-claim candidates\nA · docs/guide.md:41: call A to start\n" in text
    assert "src/a.py:1" not in text


# ---------------------------------------------------------------- codebase.py


def test_cb_the_roots_the_timeout_and_the_collect_line(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[tuple[list[str], Any]] = []
    answer = {"out": "[]", "code": 0}

    def fake(
        argv: list[str],
        **kwargs: Any,  # noqa: ANN401
    ) -> subprocess.CompletedProcess[str]:
        seen.append((argv, kwargs.get("timeout")))
        return subprocess.CompletedProcess(  # ty: ignore[invalid-return-type]
            argv,
            answer["code"],  # ty: ignore[invalid-argument-type]
            answer["out"],
            "",
        )

    monkeypatch.setattr(codebase.subprocess, "run", fake)
    for name in ("skills", "scripts", "tests"):
        (tmp_path / name).mkdir()

    # Ruff is run over the roots by name, with the timeout.
    assert codebase.count(tmp_path, "complex-functions") == 0
    argv, timeout = seen[-1]
    assert argv[-3:] == ["skills", "scripts", "tests"]
    assert timeout == 600

    # pytest's collect line: "<n> test(s) collected", read with the same timeout.
    answer["out"] = "3 tests collected in 0.1s\n"
    assert codebase._collected(tmp_path) == 3
    assert seen[-1][1] == 600
    answer["out"] = "1 test collected in 0.1s\n"
    assert codebase._collected(tmp_path) == 1
    # The line must read whole: no number (pytest's own `no tests collected`), a cut
    # word, a doubled `s` or a capital is no count.
    for odd in (
        "no tests collected in",
        "3 tests collecte in",
        "3 testss collected in",
        "3 TESTS COLLECTED in",
    ):
        answer["out"] = f"{odd} 0.1s\n"
        with pytest.raises(SystemExit, match=r"pytest collection failed \(exit 0\)"):
            codebase._collected(tmp_path)


def test_cb_the_code_roots_are_skills_and_scripts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _write(tmp_path, {"skills/a.py": "x = 1\n", "tests/t.py": "x = 1\n"})
    asked: list[tuple[str, ...]] = []
    real = codebase._modules

    def spy(root: Path, names: tuple[str, ...]) -> list[Path]:
        asked.append(names)
        return real(root, names)

    monkeypatch.setattr(codebase, "_modules", spy)

    assert codebase.count(tmp_path, "test-to-code-lines") == 1.0
    assert asked == [("skills", "scripts"), ("tests",)]
    assert codebase.ROOTS == ("skills", "scripts", "tests")


def test_cb_a_module_of_exactly_1000_lines_is_not_big(tmp_path: Path) -> None:
    _write(
        tmp_path,
        {"skills/a.py": "x = 1\n" * 1000, "skills/b.py": "x = 1\n" * 1001},
    )

    assert codebase.count(tmp_path, "modules-over-1000-lines") == 1
    assert codebase.count(tmp_path, "largest-module-lines") == 1001


def test_cb_a_test_over_5_seconds_is_slow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(codebase, "_collected", lambda root: 3)
    cases = "".join(
        f'<testcase classname="t" name="n{i}" time="{seconds}"/>'
        for i, seconds in enumerate(["5.0", "5.5", "4.0"])
    )
    report = f'<testsuite name="pytest" tests="3" time="14.5">{cases}</testsuite>'
    # kept by D10
    _write(tmp_path, {".minions/test-report.xml": f"<testsuites>{report}</testsuites>"})

    assert codebase.count(tmp_path, "slow-tests") == 1


def test_cb_a_suppression_comment_is_read_whole(tmp_path: Path) -> None:
    counted = (
        "a = 1  # noqa\nb = 2  # type: ignore\nc = 3  # type:ignore\n"
        "d = 4  # type:   ignore\ne = 5  # pragma: no cover\nf = 6  # pragma:no cover\n"
    )
    # A cut word, a capital and a doubled gap in `pragma` are no suppression.
    not_counted = (
        "g = 1  # oqa\nh = 2  # NOQA\ni = 3  # TYPE: IGNORE\nj = 4  # pragma: no cove\n"
    )
    _write(tmp_path, {"skills/a.py": counted + not_counted})

    assert codebase.count(tmp_path, "suppressions") == 6


def test_cb_a_script_header_must_start_its_line(tmp_path: Path) -> None:
    mid = 'x = 1  # /// script\n# dependencies = ["a", "b"]\n# ///\n'
    top = '# /// script\n# dependencies = ["a", "b", "c"]\n# ///\n'
    _write(tmp_path, {"skills/mid.py": mid, "scripts/top.py": top})

    assert codebase.count(tmp_path, "dependencies") == 3


def test_cb_a_header_ends_on_a_bare_closing_line_and_keeps_bare_body_lines(
    tmp_path: Path,
) -> None:
    # `# /// end` is no closing line: no header, no dependency.
    _write(
        tmp_path, {"skills/a.py": '# /// script\n# dependencies = ["a"]\n# /// end\n'}
    )
    assert codebase.count(tmp_path, "dependencies") == 0
    # A bare `#` and a `# ` (a space, nothing after) are body lines.
    body = '# /// script\n# dependencies = [\n#\n# \n#   "a",\n#   "b",\n# ]\n# ///\n'
    _write(tmp_path, {"skills/a.py": body})
    assert codebase.count(tmp_path, "dependencies") == 2


def test_cb_the_body_of_a_header_swallows_a_closing_line_before_the_last(
    tmp_path: Path,
) -> None:
    # An empty block then a second `# ///`: the body takes the first as its own line.
    _write(tmp_path, {"skills/a.py": "# /// script\n# ///\n# x = 1\n# ///\n"})

    with pytest.raises(tomllib.TOMLDecodeError):
        codebase.count(tmp_path, "dependencies")


def test_cb_a_missing_coverage_report_is_named(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(codebase, "_collected", lambda root: 1)
    report = (
        '<testsuite tests="1" time="1.0">'
        '<testcase classname="t" name="n" time="1.0"/></testsuite>'
    )
    # kept by D10
    _write(tmp_path, {".minions/test-report.xml": f"<testsuites>{report}</testsuites>"})

    with pytest.raises(SystemExit, match=r"^no readable coverage\.xml$"):
        codebase.count(tmp_path, "total-coverage")


# ---------------------------------------------------------------- corpus.py

_ARGV = (
    "import sys, json, pathlib;"
    " pathlib.Path(sys.argv[1], 'argv.json').write_text(json.dumps(sys.argv[1:]))"
)
_MIN = "import sys, pathlib; pathlib.Path(sys.argv[2]).write_text(sys.argv[1])"


def _repo(root: Path) -> Path:
    root.mkdir()
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return root


def _cases(path: Path, *cases: dict[str, object]) -> Path:
    text = ""
    for case in cases:
        text += "[[case]]\n" + "".join(
            f"{k} = {json.dumps(v)}\n" for k, v in case.items()
        )
    path.write_text(text)
    return path


def _case(name: str, argv: list[str], **more: object) -> dict[str, object]:
    return {"name": name, "reads": "a reader, in prose", "argv": argv, **more}


def test_co_a_run_hands_the_reader_its_values(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    minions = tmp_path / "run"
    (minions / "changes" / "a").mkdir(parents=True)
    (minions / "changes" / "a" / "x.md").write_text("A")
    py = sys.executable
    found = _cases(
        tmp_path / "cases.toml",
        _case("once", [py, "-c", _ARGV, "{out}", "{input}", "{minions}"]),
        _case("each", [py, "-c", _ARGV, "{out}", "{input}"], each=["changes/*/x.md"]),
    )
    watched: list[str] = []
    real = Path.is_symlink

    def spy(self: Path) -> bool:
        watched.append(str(self))
        return real(self)

    monkeypatch.setattr(Path, "is_symlink", spy)

    assert corpus.main(["--cases", str(found), "--minions", str(minions)]) == 0

    monkeypatch.undo()
    capsys.readouterr()
    # `{out}` is `<run>/corpus/<name>/<n>`, made in lower case.
    out = minions / "corpus" / "once" / "1"
    assert json.loads((out / "argv.json").read_text()) == [str(out), "", str(minions)]
    each = minions / "corpus" / "each" / "1"
    assert json.loads((each / "argv.json").read_text()) == [
        str(each),
        str(minions / "changes" / "a" / "x.md"),
    ]
    names = {p.name for p in minions.iterdir()}
    assert "corpus" in names and "CORPUS" not in names
    # The run asks of the run directory and of its `corpus/` whether each is a link.
    assert str(minions) in watched and str(minions / "corpus") in watched


def test_co_a_relative_run_directory_is_made_absolute(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    found = _cases(
        tmp_path / "cases.toml",
        _case("once", [sys.executable, "-c", _MIN, "{minions}", "{out}/m.txt"]),
    )

    assert corpus.main(["--cases", str(found), "--minions", "run"]) == 0

    written = (root / "run" / "corpus" / "once" / "1" / "m.txt").read_text()
    assert written == str(Path.cwd() / "run")


def test_co_the_default_run_directory_is_the_primarys_from_a_subfolder(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    (root / "sub").mkdir()
    monkeypatch.chdir(root / "sub")
    found = _cases(
        tmp_path / "cases.toml",
        _case("once", [sys.executable, "-c", _MIN, "{minions}", "{out}/m.txt"]),
    )

    assert corpus.main(["--cases", str(found)]) == 0

    # kept by D2
    written = root / ".minions" / "corpus" / "once" / "1" / "m.txt"
    assert Path(written.read_text()) == (root / ".minions").resolve()
    assert not (root / "sub" / ".minions").exists()


def test_co_a_run_directory_under_missing_folders_is_made(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    found = _cases(tmp_path / "cases.toml", _case("once", ["true"]))
    minions = tmp_path / "a" / "b" / "run"

    assert corpus.main(["--cases", str(found), "--minions", str(minions)]) == 0

    assert capsys.readouterr().out == "corpus: once · 1 runs · pass\n"
    assert (minions / "corpus.lock").is_file()


def test_co_a_linked_run_directory_is_refused_in_these_words(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    found = _cases(tmp_path / "cases.toml", _case("once", ["true"]))
    real = tmp_path / "real"
    real.mkdir()
    (tmp_path / "link").symlink_to(real)

    code = corpus.main(["--cases", str(found), "--minions", str(tmp_path / "link")])

    assert code == 2
    assert capsys.readouterr().out == (
        "corpus: cannot run — the run directory or its corpus/ is a link\n"
    )


def test_co_the_help_describes_the_script_and_each_option(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as stopped:
        corpus.main(["--help"])

    assert stopped.value.code == 0
    text = " ".join(capsys.readouterr().out.split())
    assert "Run this repo's readers of run data over the run directory." in text
    assert "--cases CASES the cases file, scripts/corpus.toml" in text
    assert "--minions MINIONS the run directory" in text


def test_co_a_run_directory_that_is_a_file_crashes_with_its_own_error(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    found = _cases(tmp_path / "cases.toml", _case("once", ["true"]))
    plain = tmp_path / "plain"
    plain.write_text("x")

    # Only a `Stop` is turned into exit 2: any other error is the caller's.
    with pytest.raises(FileExistsError):
        corpus.main(["--cases", str(found), "--minions", str(plain)])


def test_co_main_reads_sys_argv_when_given_none(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    found = _cases(tmp_path / "cases.toml", _case("once", ["true"]))
    minions = tmp_path / "run"
    monkeypatch.setattr(
        sys, "argv", ["corpus.py", "--cases", str(found), "--minions", str(minions)]
    )

    assert corpus.main() == 0


def test_co_an_unreadable_cases_file_is_named_as_given_or_by_default(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = _repo(tmp_path / "repo")
    monkeypatch.chdir(root)
    minions = str(tmp_path / "run")
    given = tmp_path / "given.toml"
    given.write_text("x = 1\n")

    assert corpus.main(["--cases", str(given), "--minions", minions]) == 2
    assert capsys.readouterr().out == f"corpus: cannot run — {given}: no [[case]]\n"

    (root / "scripts").mkdir()
    (root / "scripts" / "corpus.toml").write_text("x = 1\n")
    assert corpus.main(["--minions", minions]) == 2
    assert capsys.readouterr().out == (
        "corpus: cannot run — scripts/corpus.toml: no [[case]]\n"
    )
