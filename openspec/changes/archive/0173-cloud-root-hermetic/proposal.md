---
bump: patch
version: v0.138.3
---

# Cloud root hermetic

`test_the_script_runs_as_a_program` passes whatever the uv cache holds, and a failed uv child is named by its `error:` line.

Reading map: [design](design.md) the decisions, the stub and the naming rule, [tasks](tasks.md) the stub phase and the naming phase.

## Why

A gate under `conduct.py sandboxed` on a cache filled by `uv sync --locked` alone failed this test (probe 8c). The test runs the real `uv run --script`, so `brief_check.py` resolves `markdown-it-py` offline from a cache that holds the wheel but no index data, while every other test swaps `RUNNER` for the interpreter. The failure then named uv's `hint:` line, not its `error:` line.

## What Changes

- `test_the_script_runs_as_a_program` puts a stub `uv` first on its search path. The stub runs the script by the interpreter and drops `run --script`, so the test needs no cache and no network ([D2](design.md#d2)).
- The module docstring of `tests/test_cut_context.py` says so ([D2](design.md#d2)).
- `_named` of `cut_context.py` and `facts.py` gives stdout's first line, else stderr's first `error:` line, else stderr's last line that starts neither `warning:` nor `hint:` ([D3](design.md#d3)).
- A test of uv's `error:`, `cause:`, `hint:` output in each of `tests/test_cut_context.py` and `tests/test_facts.py` holds the rule ([D3](design.md#d3)).
- No requirement changes: no requirement of `openspec/specs/` states which line names a failed child, so the change has no delta.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. The change carries `skip_specs: true`.

## Impact

- `tests/test_cut_context.py`: the program test, its module docstring, and a new test of uv's output.
- `tests/test_facts.py`: a new test of uv's output.
- `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/facts.py`: `_named`.

## Not in this change

- Card 0000·U1, which stays open ([D4](design.md#d4)).
- Any change to how a run fills its uv cache.
- A `<script>.lock` file.
- The other namers of a uv failure, `_sync_scripts` of `conduct.py` and `_ok` of `scripts/cloud_setup.py`.
- A new dependency.
