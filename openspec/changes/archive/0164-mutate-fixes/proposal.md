---
bump: patch
version: v0.133.1
---

# Mutate fixes

`mf-mutate` starts every test process with the folder of the tests' interpreter first on `PATH`, and a test pins that a test process starts with SIGINT at its default.

Reading map: [design](design.md) the decisions, the tests and the risks, [tasks](tasks.md) its phases: the path, then the record.

## Why

The proof of 0163-mutate replayed its saved edits on this repository with `--python` alone, and the run was refused: the baseline's `test_the_code_script_runs_as_the_collector_runs_it` starts `ruff`, which sits in the target's `.venv/bin`, and the caller's `PATH` did not name that folder. With the folder put first on `PATH` in the calling shell the replay ran and matched its saved table on every verdict. The tool should do what the target's own `uv run pytest` does.

A probe on a scratch repository found the second edge not in the tool: a test process already starts with SIGINT at its default, because `main` handles SIGINT itself. The version pins that with a test and a sentence of the spec.

## What Changes

- `skills/mf-mutate/scripts/mutate.py`: every test process the runner starts gets the folder of the tests' interpreter first on its `PATH`, the path made absolute and no link followed; the rest of the caller's `PATH` follows in its order. No other key of the environment changes, and the runner's own `git` calls keep the caller's.
- `tests/test_mutate.py`: a test that the tests' `PATH` opens with that folder, a test for an interpreter given through a link, and a test that a test process starts with SIGINT at its default. Existing tests are not edited.
- `skills/mf-mutate/SKILL.md`: the Run paragraph says the folder of the interpreter leads the tests' `PATH`.
- Requirement `Each mutant runs in a scratch copy and no file of the target is written`: gains a sentence on the tests' `PATH` and a sentence on SIGINT, and a scenario for each.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirement `Each mutant runs in a scratch copy and no file of the target is written`.

## Impact

- Files: `skills/mf-mutate/scripts/mutate.py`, `tests/test_mutate.py`, and `skills/mf-mutate/SKILL.md`.
- The tests of a target start the tool beside the interpreter, not the caller's: a newer tool on the caller's `PATH` loses to the environment's. This is what the target's `uv run pytest` and its gate do.
- No command line, verdict, printed line, exit or run file changes.
- No dependency, no new decision: [D91](../../../docs/decisions.md#d91--mf-mutate-is-an-operator-tool-that-makes-mutants-by-fixed-operators) stands.

## Not in this change

- A setting or flag for the tests' environment.
- The runner's own disposition of SIGINT, or how a background shell treats the runner.
- isekai's runner, which the proof showed refusing in the background: it is the person's, in the isekai repository.
- The model steps, `mutate-cases`.
