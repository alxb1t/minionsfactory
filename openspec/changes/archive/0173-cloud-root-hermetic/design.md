# Cloud root hermetic — design

The program test of the cut's context pack stops reading the uv cache, and a failed uv child is named by its `error:` line. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

A run's start fills the run folder's uv cache with `uv sync --script`, and the sandbox runs a command with `UV_OFFLINE=1` over that cache. Only `test_the_script_runs_as_a_program` of `tests/test_cut_context.py` runs the real `uv run --script`: it starts `cut_context.py` by the interpreter, so the script keeps its `RUNNER`, and its `brief_check.py` child resolves `markdown-it-py>=3,<4` from whatever cache the gate holds. Every other test swaps `RUNNER` for the interpreter.

Probe 8c ran the gate under `conduct.py sandboxed` on a cache filled by `uv sync --locked` alone. That cache holds the wheel but no index data, so the offline resolve fails: `error: No solution found when resolving script dependencies`, then `cause: …`, then `hint: Packages were unavailable because the network was disabled …`. `_named` gave the last line, the `hint:`.

```
test ──▶ cut_context.py ──▶ RUNNER ("uv", "run", "--script") ──▶ brief_check.py
                                │
before: real uv ── cache + index data, else red
after:  stub uv ── drops "run --script", runs the interpreter
```

## Goals / Non-Goals

- Goal: the program test passes offline with no uv cache, as the other tests do.
- Goal: a failed uv child is named by its `error:` line.
- Non-goal: a change to how a run fills its cache, a `<script>.lock` file, card 0000·U1.
- Non-goal: the other namers of a uv failure, `_sync_scripts` of `skills/mf-ship/scripts/conduct.py` and `_ok` of `scripts/cloud_setup.py`; they stay as they are.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The defect is the test, not a run: runs stay as they are | A run's start already fills its cache; only this test runs the real `uv run --script`, so it passes or fails by the cache it finds | A change to the run's start |
| [D2](#d2) | The program test puts a stub `uv` first on its search path; the module docstring says so | The test still runs `cut_context.py` as a program, its children run as every other test runs them, and nothing new is tracked | A committed `<script>.lock`, which must match `uv.lock` or fail again; an environment knob for the runner, which no script reads |
| [D3](#d3) | `_named` gives stdout's first line, else stderr's first `error:` line, else stderr's last line that starts neither `warning:` nor `hint:` | uv prints `error:`, `cause:`, then `hint:`; the stop named the `hint:` | Keeping the last line; dropping `cause:` lines too |
| [D4](#d4) | Card 0000·U1 stays open | Its fix is a design change over many files, a paydown's | Taking it here |
| [D5](#d5) | Phases: the stub, then the naming; acceptance is `make check` at each phase, `make gate` at the close, and the offline run of both test files | The test first, then the message; each phase is one read | One phase |

### D1

The brief's evidence: a run's start syncs each pinned script online into `uv-cache`, and the sandbox runs offline over it. No run changes.

### D2

The stub is a `/bin/sh` script named `uv`, mode 0o755, in a folder of the test's `tmp_path`. It drops its leading arguments `run` and `--script`, and runs `sys.executable`, quoted by `shlex.quote`, with the rest. The test starts `cut_context.py` with `env` set to the process environment and `env["PATH"]` led by that folder. `RUNNER` and both scripts stay as they are.

The module docstring of `tests/test_cut_context.py` keeps its first line and gains a line, "The program test runs RUNNER as a stub uv that runs the interpreter", with `RUNNER` and `uv` in backticks. Its `Why:` line reads `Why: 0116-cut-diet design D4; 0173-cloud-root-hermetic design D2.`, on one line. The docstring stays within the docstring check's limit of non-blank lines.

### D3

`_named` of `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py` reads stderr by its stripped lines: the first that starts `error:`, else the last that is not blank and starts neither `warning:` nor `hint:`, else `""`. Stdout's first line still wins. Its docstring, before → after:

```
before:  Return a failed child's error: its first stdout line, else its last stderr line.
after:   Return a failed child's error: its first stdout line, else one stderr line.
         The line is the first that starts `error:`, else the last that starts neither
         `warning:` nor `hint:`; a child with none left gives "".
```

### D4

Card 0000·U1 lists `cut_context.py` and its tests and triggers on the next version that opens one of them. This change opens them and leaves the card open: its fix rewrites every tracked file that names `.minions`.

### D5

The build's per-phase ritual writes the CHANGELOG entry of each phase; no task holds it.

## Tests

The program test stays `slow`, one run of one script. The new tests are unit tests of `_named` through a stub child, as the tests they sit beside.

| path | test | change |
|---|---|---|
| `tests/test_cut_context.py` | `test_the_script_runs_as_a_program` | extended: the stub `uv` |
| `tests/test_cut_context.py` | `test_a_uv_failure_is_named_by_its_error_line` | added, unit |
| `tests/test_facts.py` | `test_a_uv_brief_check_failure_is_named_by_its_error_line` | added, unit |

Counts, from `git diff -U0 <base>..HEAD -- tests/test_cut_context.py tests/test_facts.py`: tests added are the `def test_` lines it adds, in the table; tests deleted or merged are none; end-to-end runs added are none.

## Dependencies

None.

## Risks / Trade-offs

- The stub no longer proves that the real `uv run --script` starts `brief_check.py`; the run's own start proves it, by `uv sync --script`.
- The stub needs `/bin/sh`, which every platform the gate runs on has.
- `_named` now prefers an `error:` line over a later line, so a child that prints `error:` first and a worse line last is named by the first.

## Verdict

Ready to build, in the phases of [tasks](tasks.md).
