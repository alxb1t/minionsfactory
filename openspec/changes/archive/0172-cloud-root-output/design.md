# Cloud root output — design

A failed `uv run --script` child is named by its error, and the "runs as a program" tests show stdout and stderr when they fail. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`cut_context.py` and `facts.py` run `brief_check.py` and `bundle.py` as `uv run --script` children. A child that fails is named in the script's stop by the first line of its stdout, else of its stderr. In the cloud VM `UV_NATIVE_TLS` is set, and uv's first stderr line is its deprecation warning, so the stop names the warning.

Every exit 2 of `cut_context.py` is a `Stop`, which `main` prints to stdout. Stderr holds an argparse usage, a traceback or Python's "can't open file". A test that asserts only `done.returncode` and a `startswith` on stdout shows `(2, False)` and nothing of why.

The cause of the exit 2 under concurrent gates is unread. This change makes the next occurrence readable.

## Goals / Non-Goals

- Goal: the stop of a failed `uv run --script` child names the child's error, not a leading warning.
- Goal: the "runs as a program" tests that run a child process show return code, stdout and stderr when an assert fails ([D2](#d2)).
- Non-goal: a fix for the cause of the exit 2 ([D3](#d3)).
- Non-goal: a message on the other bare `returncode` asserts of `tests/`.
- Non-goal: the other sites that name a failed `uv run --script` child by a first line, `skills/mf-ship/scripts/conduct.py` (`brief_check.py --models`) and `skills/mf-build/scripts/metrics.py` (`metric_argv`). The brief settled the sites of `cut_context.py` and `facts.py`.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | A failed child is named by the first line of its stdout, else by the last non-blank line of its stderr that does not start `warning:` | uv's warning leads stderr in the cloud and hides the error; a uv error and a traceback both end on the line that matters | the first line of stderr, as now · skipping one named warning · the whole of stderr in the stop |
| [D2](#d2) | The "runs as a program" tests that run a child process carry `(done.returncode, done.stdout, done.stderr)` as the message of their asserts on `done`; `test_cloud_setup.py` is left out (decided by the cutter, C1 of the brief) | same shape and same exposure under load, at a few lines; `test_the_script_as_a_program_refuses_off_linux` runs in-process by `runpy` and asserts a `SystemExit` code, so it has no stdout or stderr to show | all the bare `returncode` asserts of `tests/` (a paydown's) · a capture fixture added to the `runpy` test |
| [D3](#d3) | No fix for the cause in this patch | the cause is unread; the next two-gate cloud run reads it through D2, and its fix is its own version | a guess at a lock or a cache clash |
| [D4](#d4) | Phases `stop` and `shown`: `stop` is D1 with its tests, `shown` is D2 | the fix and its test first, then the sweep; each phase is one read | one phase |
| [D5](#d5) | Each script holds its own `_named(done)`, used at each of its sites | `cut_context.py` and `facts.py` each hold their own `Stop` and `_run` and import no module of each other; a short helper does not earn a seam | `cut_context.py` calling `facts.py`'s function through `_facts()`, which runs the module again each call · a new `mflib` module |

### D1

`_named(done)` returns the first line of `done.stdout` when stdout holds a non-blank line (a stdout of blank lines counts as none), else the last non-blank line of `done.stderr` that does not start `warning:` after stripping, else `""`. The stop keeps its text: `cut_context: cannot write — <named>` and `facts: cannot place — <named>`.

```
child fails (returncode != 0)
  ├─ stdout has text ─────────────▶ its first line         (a Stop's own line, as now)
  └─ stdout blank ── stderr ──────▶ its last line that does not start `warning:`
                                    (none ──▶ "")
```

The sites: `brief_sections` and `decisions_section` of `cut_context.py`, `brief_facts` of `facts.py`. The docstrings that say "naming its first line" say what [D1](#d1) says. The `git` stops (`facts.py` `_git`, `cut_context.py` `cite_lines`) read git's stderr and stay.

### D2

The message is the tuple, so a failure prints return code, stdout and stderr. A test with several asserts on `done` carries it on each. `test_the_code_script_runs_as_the_collector_runs_it` binds each `run(...)` result to `done` first.

### D3

Nothing in the scripts, the gate or the CI workflow changes for the exit 2 itself.

### D4

`make check` skips the "runs as a program" tests it marks `slow`; the build's acceptance runs them by name at the close.

### D5

The helper's own lines are covered by the tests of [D1](#d1), which the gate's coverage of changed lines asks for.

## Tests

The unit tests below are added, none removed, and no end-to-end run is added; the layer is the lowest the stop can fail at, a script's function with `RUNNER` the interpreter (`T1`).

| layer | added | what it holds |
|---|---|---|
| unit | `test_a_failed_child_is_named_by_its_error` in `tests/test_cut_context.py` | a child whose stderr is `warning:` then `error:` names the `error:` line at `brief_sections` and `decisions_section`; stdout wins when it has a line |
| unit | `test_a_failed_brief_check_is_named_by_its_error` in `tests/test_facts.py` | the same at `brief_facts` |

The "runs as a program" tests of `tests/test_cut_context.py`, `tests/test_facts.py`, `tests/test_cut_check.py`, `tests/test_cut_pre.py`, `tests/test_release.py` and `tests/test_metric_scripts.py` change in their asserts' message only. Each keeps its assertions and its `slow` marker. A test removed or merged: none, so no `I16` table.

The new tests change `BRIEF_CHECK` and `BUNDLE` to a stub script in `tmp_path`, as the existing `garbage.py` tests do, and run in the interpreter: neither is `slow`.

## Dependencies

None.

## Risks / Trade-offs

- A child that prints only a traceback is named by its last line, the exception: the right line, and shorter than before. A child that prints warnings alone is named `""`, as one that printed nothing was.
- A uv error that ends in `Caused by:` or `hint:` lines is named by its last line, not its `error:` headline. The asserts of [D2](#d2) show the whole of stderr when a test fails.
- The helper is written in `cut_context.py` and again in `facts.py` ([D5](#d5)).
- The message tuple prints the child's whole stdout and stderr on a failure, which is the point.

## Verdict

Ready to build. Acceptance: `make check` at each phase, `make gate` at the close, and `uv run pytest -q tests/test_cut_context.py tests/test_facts.py tests/test_cut_check.py tests/test_cut_pre.py tests/test_cloud_setup.py tests/test_release.py tests/test_metric_scripts.py` passes.
