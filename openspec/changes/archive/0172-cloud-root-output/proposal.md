---
bump: patch
version: v0.138.2
---

# Cloud root output

The "runs as a program" tests show why the program failed, and a failed `uv run --script` child is named by its error rather than by a warning that leads its stderr.

Reading map: [design](design.md) holds the decisions and the test cost, [tasks](tasks.md) the phases `stop` and `shown`.

## Why

In the cloud VM `uv` prints its `UV_NATIVE_TLS` deprecation warning first on stderr. The scripts that name a failed child by the first line of its stderr then name the warning, and the real error is hidden.

`test_the_script_runs_as_a_program` of `tests/test_cut_context.py` failed when gates ran at once: exit 2 in half a second, a failure that showed only `(2, False)`, nothing in the junit record. Its stderr and stdout were lost, so the cause is unread.

## What Changes

- `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py` name a failed `uv run --script` child by the first line of its stdout, else by the last non-blank line of its stderr that does not start `warning:`. Their docstrings follow.
- The "runs as a program" tests that run the script as a child process carry `(done.returncode, done.stdout, done.stderr)` as the message of their asserts on `done`: those of `tests/test_cut_context.py`, `tests/test_facts.py`, `tests/test_cut_check.py`, `tests/test_cut_pre.py`, `tests/test_release.py` and `tests/test_metric_scripts.py`.
- A test of each script where a child prints a `warning:` line, then its error.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. No requirement states how a failed child is named, so the change has no spec delta (`skip_specs`).

## Impact

- Code: `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py`, an error path only; no output of a run that succeeds changes.
- Tests: a test added in `tests/test_cut_context.py` and one in `tests/test_facts.py`; the existing tests of `tests/test_cut_check.py`, `tests/test_cut_pre.py`, `tests/test_release.py` and `tests/test_metric_scripts.py` gain an assert message, as do the existing tests of the first two.
- The changelog gets an entry per phase, written by the build.

## Not in this change

- The cause of the exit 2: read on the next two-gate cloud run, then fixed in its own version.
- The other bare `returncode` asserts of `tests/`: a paydown's.
- The other places that name a failed `uv run --script` child by its first line, `skills/mf-ship/scripts/conduct.py` and `skills/mf-build/scripts/metrics.py`: a paydown's, once this stop reads well in the cloud.
- `test_the_script_as_a_program_refuses_off_linux` of `tests/test_cloud_setup.py`: it runs in-process by `runpy` and has no child output to show ([D2](design.md#d2)).
