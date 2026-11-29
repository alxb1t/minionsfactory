# Mutate fixes — design

The runner starts each test process with the folder of the tests' interpreter first on `PATH`, and tests pin it and SIGINT. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`Live.start` holds the one `subprocess.Popen` of a test run, with the caller's environment and one key added, `PYTHONDONTWRITEBYTECODE`. `run_tests` is its one caller, for `pytest` and for vitest's `npm run test --`; the baseline, the canary, each mutant, the edits' replay and both runs of the turns go through it. The interpreter is one path: `dispatch` resolves it once with `interpreter`, which follows no link, and passes it to `run_lines`, `run_edits` and `run_turns`.

`main` installs `on_signal` for SIGINT, SIGTERM and SIGHUP before it dispatches. A signal a process handles is at its default in a program that process starts, so a test process starts with SIGINT at its default whatever the runner's caller had set. The probe on a scratch repository showed it: the same test passes under the runner started from a shell that ignores SIGINT, and fails under `pytest` started directly from that shell.

The proof of 0163-mutate was refused for want of the target's `.venv/bin` on the caller's `PATH`. The brief's decisions T29–T32 and F1–F4 are the source of the rows below.

## Goals / Non-Goals

- Goal: a target's test that starts a tool from its own environment passes the baseline, as under the target's `uv run pytest`.
- Goal: a test pins that a test process starts with SIGINT at its default, and the spec says so.
- Non-goal: a setting or flag for the environment, a change of the runner's own SIGINT handling, any other change of a verdict, a printed line, an exit or a run file.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The tests' `PATH` opens with the folder of the interpreter, as `uv run pytest` does; no setting, no flag (T29) | a tool installed in an environment sits beside its interpreter | a flag naming the folder: the caller already names the interpreter |
| [D2](#d2) | The folder is the interpreter's path made absolute with no link followed (F1) | `.venv/bin/python` is a link and the tool sits beside the link | resolving the link: the folder is then the base interpreter's |
| [D3](#d3) | Every test process gets it, from the one start point; `git` calls keep the caller's environment (F2) | one start point, one rule | an argument through each caller of `run_tests` |
| [D4](#d4) | SIGINT is pinned by a test and a sentence of the spec, with no code (T30) | the runner already handles SIGINT, so a test process starts at the default | a `preexec_fn` or a wrapper: nothing to fix |
| [D5](#d5) | Tests in `tests/test_mutate.py`, one for each edge, each starting the runner as the proof had to work around (T31, F3) | the first edge is in the tool and the second is already held | one test for both: a failure would not say which edge |
| [D6](#d6) | The record: the delta of the requirement, one sentence of `SKILL.md`, no new decision (F4) | [D91](../../../docs/decisions.md#d91--mf-mutate-is-an-operator-tool-that-makes-mutants-by-fixed-operators) stands | a new decision: the line adds no choice |
| [D7](#d7) | A patch in phases, the path then the record (T32) | the code and its tests land green before the prose | one phase: the record needs the behaviour built |

### D1

`mutate.py` gains `tools_folder(python: str) -> str`, which returns `os.path.dirname(os.path.abspath(python))`. `abspath` removes `..` and joins the working folder, and follows no link.

### D2

Case: `.venv/bin/python` is a link to an interpreter elsewhere; the folder is `.venv/bin`, never the folder the link points into. A relative `--python` is made absolute against the working folder of the runner, where `interpreter` already checks it; how the command itself resolves it from the copy is as before and not changed here.

### D3

- `Live` gains the attribute `lead`, the folder text, empty at first.
- `Live.start` builds its environment from the caller's, with `PYTHONDONTWRITEBYTECODE` as now. When `lead` is not empty it sets `PATH` to `lead` and the caller's `PATH` after it, joined by `os.pathsep`: a folder already on the caller's `PATH` stays where it is. No other key changes.
- `dispatch` sets `LIVE.lead` to `tools_folder(python)` once it has the interpreter; `main` clears it in its `finally`, so a later direct call of `run_tests` in the same process keeps the caller's environment.
- The signatures of `run_tests` and its callers do not change, so a direct call of `run_tests` in a test keeps the caller's environment. The `git` calls of the runner do not go through `Live` and keep the caller's.

### D4

The SIGINT test passes on the code as it stands, because `main` replaces the ignored SIGINT with its handler before any test process starts. It pins that order and not SIGTERM or SIGHUP. It is a **HALT CHECK** of [tasks](tasks.md): if it fails, the build stops and says so, and adds no `preexec_fn` and no wrapper.

### D5

Each test builds its own repository and starts the runner. [tasks](tasks.md) names them: the SIGINT test, the `PATH` test and its link case.

- **The repository.** A helper `env_repo(path, test_text)` builds `build_repo(path)`, then writes `tests/test_env.py` holding `test_text` and commits it. The run is `calc.py:2 --tests tests/test_calc.py tests/test_env.py`, so the baseline runs the env test, and its refusal on a red baseline is the red of the old code.
- **The `PATH` test.** It links `git` into a folder of its own, `bin_dir`, as the vitest refusal test does, and sets `PATH` in the caller to `bin_dir` alone, so the runner's `git` calls work and the caller's `PATH` does not name the interpreter's folder. It sets `MUTATE_EXPECTED_PATH` to the interpreter's folder, `os.pathsep` and `bin_dir`. It runs through `run`, which gives `--python` the value `PY`. The env test asserts `os.environ["PATH"] == os.environ["MUTATE_EXPECTED_PATH"]`. The run exits 0 with every mutant killed; on v0.133.0 it is refused, exit 2.
- **The link case.** The test makes a folder of its own, links `python` there to `sys.executable`, and gives that link as `--python`. It calls `main` itself, never `run`: `run` appends `--python PY`, and the last value wins. The expected `PATH` opens with the link's folder, then `bin_dir`. The link's interpreter lies outside any environment, so the test sets `PYTHONPATH` to the folder that holds `pytest` (`Path(pytest.__file__).parent.parent`), and the child loads `pytest` from it.
- **The SIGINT test.** The test starts the script as a child under `sh -c 'trap "" INT; exec "$@"'`, so SIGINT is ignored before the script starts. The env test asserts `signal.getsignal(signal.SIGINT) is not signal.SIG_IGN`. The run gives verdicts, exit 0.
- **The cost.** Each test runs a real `pytest` in a copy. A test over 1 s carries `slow`, per the marker of `pyproject.toml`; the build times each.

### D6

The delta's requirement is the whole `Each mutant runs in a scratch copy and no file of the target is written`, with a sentence on `PATH`, a sentence on SIGINT and a scenario for each added. `SKILL.md`'s Run paragraph gains a sentence on `PATH`. The CHANGELOG entry is the build's, written with each phase's commit; no task here holds it.

### D7

```
phase 1  the path       mutate.py, tests/test_mutate.py      (moderate)
phase 2  the record     SKILL.md                             (moderate)
```

## Tests

The change adds tests to `tests/test_mutate.py`, at the integration layer, as every test of that file runs a real `pytest` in a copy (`T1`): nothing lower can see the environment of a child process. No end-to-end browser run is added, and no test is deleted or merged, so there is no `I16` table. Existing tests are not edited.

| layer | tests added | tests removed | command |
|---|---|---|---|
| integration | `test_a_test_process_starts_with_sigint_at_its_default`, `test_the_tests_path_opens_with_the_folder_of_the_interpreter`, `test_the_folder_of_an_interpreter_given_as_a_link_is_the_links` | none | `uv run pytest tests/test_mutate.py --collect-only -q -k "sigint_at_its_default or path_opens_with or folder_of_an_interpreter"` |
| end-to-end | none | none | none |

Why no existing test is extended (`T2`): each needs its own repository, with a test that asserts a fact of the child's environment.

## Dependencies

None.

## Risks / Trade-offs

- **A tool beside the interpreter now wins over the caller's.** Where the caller's `PATH` named a newer `ruff` than the target's environment holds, the tests start the environment's. Accepted: it is what the target's own `uv run pytest` and its gate do.
- **An interpreter outside an environment.** With `--python /usr/bin/python3` the folder `/usr/bin` leads the tests' `PATH` and may come before a folder the caller put first. Accepted: the operator named that interpreter.
- **`npm` for a vitest entry is looked up on the new `PATH`.** An `npm` beside the interpreter would win. Accepted, for the same reason.
- **A fake `npm` of an existing test now comes second.** The vitest tests of `tests/test_mutate.py` put a fake `npm` first on the caller's `PATH`, and the interpreter's folder now leads it. They pass while that folder, the `.venv/bin` of this repository, holds no `npm`.
- **A relative `--python` is as before.** The runner checks it against its own working folder and the test process, started in the copy, resolves it from there. The leading folder is made from the runner's folder; the change does not make the command absolute.
- **The link case needs `pytest` outside an environment.** `PYTHONPATH` lends it. If the build finds the link's interpreter cannot load `pytest` from there, it stops and says so.

## Verdict

Ready to build in the phases of [tasks](tasks.md). The proof of phase 1: the `PATH` tests are red on the code as it stands and green after the change, and the SIGINT test is green before and after.
