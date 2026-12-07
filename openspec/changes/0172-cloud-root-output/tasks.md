# Cloud root output — tasks

The stop of a failed `uv run --script` child names its error, then the "runs as a program" tests show why they failed. Decisions: [design](design.md).

## Progress

- [x] 1 — stop · moderate
- [ ] 2 — shown · moderate

## 1 — stop

- [x] 1.1 In `skills/mf-cut-change/scripts/facts.py` add `_named(done)` after `_run`, per [D1](design.md#d1) and [D5](design.md#d5). Call it in `brief_facts` in place of `first = (done.stdout or done.stderr)…`. In that docstring, "naming its first line" becomes "naming the child's error".
  Verify: `git grep -c -F "done.stdout or done.stderr" -- skills/mf-cut-change/scripts/facts.py` prints nothing.

- [x] 1.2 In `skills/mf-cut-change/scripts/cut_context.py` add `_named(done)` after `_run`, the same function as in `facts.py`. Call it in `brief_sections` and in `decisions_section` in place of `first = (done.stdout or done.stderr)…`. In both docstrings, "naming its first line" becomes "naming the child's error".
  Verify: `git grep -c -F "done.stdout or done.stderr" -- skills/mf-cut-change/scripts/cut_context.py` prints nothing.

- [x] 1.3 In `tests/test_facts.py` add `test_a_failed_brief_check_is_named_by_its_error` after `test_what_cannot_be_read_exits_2`. It points `BRIEF_CHECK` at a stub script of `tmp_path` and `RUNNER` at the interpreter with `_runner`. A stub that prints `warning: tls` then `error: no brief` to stderr and exits `2` makes `facts.brief_facts` raise `facts.Stop` with `facts: cannot place — error: no brief`. A stub with a stdout line and a stderr line is named by its stdout line. A stub whose stdout is a blank line is named by its stderr error. A stub with only a `warning:` line on stderr gives `facts: cannot place — `.
  Verify: `uv run pytest -q tests/test_facts.py -k a_failed_brief_check_is_named_by_its_error` exits `0`.

- [x] 1.4 In `tests/test_cut_context.py` add `test_a_failed_child_is_named_by_its_error` after `test_the_brief_sections_come_from_brief_check`. It does the same with `BRIEF_CHECK` through `cut_context.brief_sections` and with `BUNDLE` through `cut_context.decisions_section`, both raising `cut_context.Stop` with code `2` and `cut_context: cannot write — error: no brief`; the stdout-wins and warning-only stubs go through `brief_sections`.
  Verify: `uv run pytest -q tests/test_cut_context.py -k a_failed_child_is_named_by_its_error` exits `0`.

## 2 — shown

- [ ] 2.1 In `tests/test_cut_context.py`, `test_the_script_runs_as_a_program`: the first assert, on the tuple of return code and stdout, ends `, (done.returncode, done.stdout, done.stderr)`.
  Verify: `grep -c -F "done.stderr" tests/test_cut_context.py` prints `1`.

- [ ] 2.2 In `tests/test_facts.py`, `test_the_script_runs_as_a_program`: each assert on `done` ends `, (done.returncode, done.stdout, done.stderr)`.
  Verify: `grep -c -F "done.stderr" tests/test_facts.py` prints `2`.

- [ ] 2.3 In `tests/test_cut_check.py`, `test_the_script_runs_as_a_program`: each assert on `done` ends `, (done.returncode, done.stdout, done.stderr)`.
  Verify: `grep -c -F "done.stderr" tests/test_cut_check.py` prints `2`.

- [ ] 2.4 In `tests/test_cut_pre.py`, `test_the_script_runs_as_a_program`: each assert on `done` ends `, (done.returncode, done.stdout, done.stderr)`.
  Verify: `grep -c -F "done.stderr" tests/test_cut_pre.py` prints `2`.

- [ ] 2.5 In `tests/test_release.py`, `test_the_script_runs_as_a_command`: each assert on `done` ends `, (done.returncode, done.stdout, done.stderr)`.
  Verify: `grep -c -F "done.stderr" tests/test_release.py` prints `2`.

- [ ] 2.6 In `tests/test_metric_scripts.py`, `test_the_code_script_runs_as_the_collector_runs_it`: bind each `run(...)` result to `done`, the `broken` name going (`broken.returncode`, `broken.stdout`, `broken.stderr` become `done`'s), and end each assert on it `, (done.returncode, done.stdout, done.stderr)`; the formatter may put the message on lines of its own.
  Verify: `git grep -c -F "broken.stderr" -- tests/test_metric_scripts.py` prints nothing.
