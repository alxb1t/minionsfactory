---
bump: minor
version: v0.142
beside: [0176-subjects]
---

# Checks — a new check is one row

A checker holds its checks as one table in its script, and a test holds the prose's and the spec's id lists equal to that table. Behaviour is unchanged: each line a script prints stays as it is.

Reading map: [design](design.md) holds the tables, their kinds and the tests that hold the lists, [tasks](tasks.md) the phases: pins, tables, tests, record.

## Why

The audit finding H3 says a new check is one row in some places and several in others. A cut row is edited in `ROWS`, in the local list `check` runs, in the lines of the cut skill that list the ids, in the living spec and in a pinned test list. An evidence section is a dict literal in `converge.py`, its producers in `evidence.py`, its name in the converge references and its count in the spec.

Nothing holds the lists equal, so a row can go missing from one place unseen. The fix is one table a checker, and a test that reads the prose and the spec against it.

## What Changes

- `cut_check.py` holds `ROWS` as one ordered list of `Row(id, kind, call)`; the run, the failure order and both counts of the summary line derive from it. `JUDGED` and the local list `check` ran are deleted, the judged texts becoming rows of kind `judged`.
- `cut_pre.py` holds `after` in `CHECKS`, beside the other checks; `main` no longer appends it by hand.
- `evidence.py` holds `SECTIONS`, an ordered table of section name to producer; `converge.py` builds `evidence.md` from it, with no dict literal of names.
- Tests pin each table's contents and the cases a mutation run found, then hold the cut skill's id lines, the living spec's id lists, the cut skill's precondition names, the converge references' section names and the spec's section count equal to the tables.
- `docs/decisions.md` gains D99 and a fix note on D77, D79 and D89; `docs/recipes.md` gains *A cut check* and *An evidence section*.
- MODIFIED requirement `A cut's mechanical steps are scripts`: its rows are one table of `cut_check.py`, and a test holds its id lists to it.
- MODIFIED requirement `Converge writes the evidence of each freeze`: its sections are one table of `evidence.py`, and a test holds their names and count to it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements above.

## Impact

Edited:

- `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-cut-change/scripts/cut_pre.py`
- `skills/mf-converge/scripts/evidence.py`, `skills/mf-converge/scripts/converge.py`
- `tests/test_cut_check.py`, `tests/test_cut_pre.py`, `tests/test_evidence.py`
- `docs/decisions.md`, `docs/recipes.md`

Read by the new tests, never edited:

- `skills/mf-cut-change/SKILL.md`, `openspec/specs/sdd/spec.md`
- `skills/mf-converge/references/`

## Not in this change

- The commit subjects and trailers, and the halt kinds: each has its own version of the refactoring series.
- Debt card `0000·U1`: it waits for a version of its own, which opens every file it lists.
- `plan_check.py`, the code kinds of `gate_integrity.py` and `verify_check.py`'s I19: each is one row a check already, or of another shape.
- The copies of `CLEARED`: a reading for the refactoring pool, when a change next edits one of them.
