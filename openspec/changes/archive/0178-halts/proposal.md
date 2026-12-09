---
bump: minor
version: v0.143
beside: [0176-subjects]
---

# Halts

The words of the halt kinds the conductor routes on are spelt once, in `skills/mflib/halts.py`: a script builds each text through it, a consumer tests it through it and keeps its own match.

Reading map: [design](design.md) holds the home's names, each consumer's match, the structure kind and the test cost, [tasks](tasks.md) its phases.

## Why

A halt's reason is free text that a producer spells and a consumer matches by its own spelling: `cap reached` is spelt at each producer, at each consumer and again in `cause_of` (audit finding C2). Only the debt step and the worker test come from one constant. This is version 6b2 of the architecture refactoring, beside 6b1 `subjects`; the marks' writer command is 6b3.

## What Changes

- New `skills/mflib/halts.py`: the words of each halt kind, a builder for each text a script writes, the predicates `holds` and `leads`, and the constants `FINAL`, `DEBT_STEP` and `WORKER`, which replace those of `conduct.py` and `statuslog.py`.
- Converge, `gate_check.py`, `verify_check.py`, `release.py`, `cut_check.py` and the conductor build each halt text through the home; the conductor, converge, `findings.halt_ids` and the viewer read each kind through it, each in the match it made.
- The conductor's cause table builds its rows for `usage limit`, `amend needed`, `cap reached`, `re-plan` and `verify: halt` from the home's words; `runlog.CAUSES` keeps the cause words. Routing does not change.
- `tests/test_structure.py` gains a halts kind, the new `tests/test_halt_pins.py` pins each producer's text and each consumer's route, and `tests/test_halts.py` holds the home.
- `docs/decisions.md` gains D100 and fix notes on D83, D88 and D90; `docs/recipes.md` gains a recipe; `docs/modules.md` gains the `halts.py` row.
- Spec delta, one line per requirement:
  - ADDED *One module spells the halt kinds' words*.
  - MODIFIED *The gate holds the structure rules*: the halts rule and its scenario.
  - MODIFIED *The run log's lines carry a build's phase, the load and a halt's cause*: the words the classing reads are the home's.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements of the delta above.

## Impact

- Code: `skills/mflib/halts.py`, `skills/mflib/statuslog.py`, `skills/mflib/findings.py`, `skills/mf-ship/scripts/conduct.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/gate_check.py`, `skills/mf-cut-change/scripts/verify_check.py`, `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-release/scripts/release.py`, `skills/mf-ui/scripts/viewer.py`.
- Tests: new `tests/test_halt_pins.py` and `tests/test_halts.py`; `tests/test_structure.py` and `tests/test_debt_pins_converge.py` edited.
- Docs: `docs/decisions.md`, `docs/recipes.md`, `docs/modules.md`.

## Not in this change

- The commit subjects and trailers: 6b1 `subjects`, shipped. The marks' writer command: 6b3 `mark-writer`.
- `0000·U1`, the tracked files naming `.minions`: a version of its own. It fires here and is not paid.
- Drift between readings, each of which would change a halt's route or cause: the cause table's worker row against the worker pattern; `HALT_HEAD` against `HALTED`; the punctuation after `cap reached`; `amend needed` with and without its dash; `verify failed` and `plan edit refused`, routed nowhere and caused `other`.
- The build's, rescue's and supervisor's prompts and the skills' prose: no halt word of a skill's prose is held to the home.
