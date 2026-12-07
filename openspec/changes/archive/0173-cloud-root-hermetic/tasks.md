# Cloud root hermetic — tasks

The program test runs without a uv cache, then a failed uv child is named by its `error:` line.

## Progress

- [x] 1 — Stub uv in the program test · moderate
- [x] 2 — Name a failed uv child by its error · moderate

## 1 — Stub uv in the program test

- [x] 1.1 **HALT CHECK** `RUNNER` of `skills/mf-cut-change/scripts/cut_context.py` starts with `uv`, so a stub `uv` on the search path is what the script runs.
  Verify: `git grep -q -F 'RUNNER = ("uv"' -- skills/mf-cut-change/scripts/cut_context.py` exits `0`.
- [x] 1.2 Run `uv sync --locked`, which builds `.venv`, the interpreter the offline runs below start from; a fresh worktree lacks it.
  Verify: `ls .venv/bin/python` prints `.venv/bin/python`.
- [x] 1.3 In `tests/test_cut_context.py`, `test_the_script_runs_as_a_program` writes the stub `uv` of [D2](design.md#d2) into a folder of its `tmp_path` and starts the script with `env["PATH"]` led by that folder; the file gains `import os` and `import shlex`.
  Verify: `env UV_OFFLINE=1 UV_NO_CACHE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_cut_context.py -k the_script_runs_as_a_program` exits `0`.
- [x] 1.4 In `tests/test_cut_context.py`, the module docstring gains the line and the `Why:` text of [D2](design.md#d2).
  Verify: `git grep -l -F 0173-cloud-root-hermetic -- tests/test_cut_context.py` prints `tests/test_cut_context.py`.

## 2 — Name a failed uv child by its error

- [x] 2.1 In `skills/mf-cut-change/scripts/cut_context.py`, `_named` and its docstring follow [D3](design.md#d3).
  Verify: `git grep -l -F 'hint:' -- skills/mf-cut-change/scripts/cut_context.py` prints `skills/mf-cut-change/scripts/cut_context.py`.
- [x] 2.2 In `skills/mf-cut-change/scripts/facts.py`, `_named` and its docstring follow [D3](design.md#d3).
  Verify: `git grep -l -F 'hint:' -- skills/mf-cut-change/scripts/facts.py` prints `skills/mf-cut-change/scripts/facts.py`.
- [x] 2.3 In `tests/test_cut_context.py`, add `test_a_uv_failure_is_named_by_its_error_line`, a stub child as in `test_a_failed_child_is_named_by_its_error`: stderr of `warning:`, `error:`, `cause:`, `hint:` lines names the `error:` line; of `cause:` and `hint:` lines names the `cause:` line; of an `error:` line and a later one names the first.
  Verify: `env UV_OFFLINE=1 UV_NO_CACHE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_cut_context.py -k a_uv_failure_is_named_by_its_error_line` exits `0`.
- [x] 2.4 In `tests/test_facts.py`, add `test_a_uv_brief_check_failure_is_named_by_its_error_line` with the same cases, as in `test_a_failed_brief_check_is_named_by_its_error`.
  Verify: `env UV_OFFLINE=1 UV_NO_CACHE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_facts.py -k a_uv_brief_check_failure_is_named_by_its_error_line` exits `0`.
- [x] 2.5 The acceptance run of [D5](design.md#d5): both test files pass offline, with no uv cache, by a pytest started without uv.
  Verify: `env UV_OFFLINE=1 UV_NO_CACHE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_cut_context.py tests/test_facts.py` exits `0`.
