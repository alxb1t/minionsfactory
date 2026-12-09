---
bump: minor
version: v0.144
---

# Shared main

Any number of lines ship into one `main` at once: a change number is reserved on origin, a release reads origin before its merge, and a release that loses the race goes back through integrate on its own.

Reading map: [design](design.md) holds the decisions, the tests and the risks, [tasks](tasks.md) its phases: reserve, check, reads, recover, race.

## Why

A local line and a cloud line took 0176 on 2026-12-08 and both released v0.140.0. The local push was refused, the run halted all night, and a person recovered it by hand. [D86](../../../docs/decisions.md#d86--one-line-of-mf-a-repository-at-a-time) says one line per repository and nothing enforces it. The person now runs a cloud line and a local line in parallel, with more to come.

## What Changes

- `cut` in `skills/mf-ship/scripts/conduct.py` reserves each number as a create-only branch `mf/changes/<NNNN>` on origin, under the queue lock; `_next_id` also reads origin's `mf/changes/*`.
- `.github/workflows/ci.yml` ignores pushes to `mf/changes/**`.
- `check_id` of `skills/mf-cut-change/scripts/cut_pre.py` asks the number be unique, not strictly above every other.
- A release reads origin under the merge lock before `release.py pre`, and again after `finish`'s gate, before `merge`. A moved origin sends the version back to integrate.
- `_origin_holds` holds by commit: origin's tag or tip on this release commit, not the tag's name.
- A push refused because another line moved origin recovers with no person in the one case the run can prove its own; repeated lost races halt the version, not the run.
- `release.py` drops a tip whose tag names another line's release on the default branch.
- `skills/mflib/halts.py` spells the two new halt texts.
- `tests/test_shared_main.py` races a cut and a release across a bare origin and a clone for each line.
- `docs/decisions.md` gains D101 and amends D86, D20, D47 and D100; the spec, `README.md` and `THREAT_MODEL.md` say it.

Requirements, in [the delta](specs/sdd/spec.md):

- MODIFIED `A cut reserves its id against every open version branch`: the number is unique, not above.
- ADDED `A cut reserves its number on origin`.
- ADDED `A release reads origin before its merge`.
- MODIFIED `One module spells the halt kinds' words`: the list gains `lost the race`.
- ADDED `A release that loses the race to origin recovers`, which names its exceptions to `A re-run recovers what a dead station left`: a rejected push halts the run, and a tag the default branch holds halts the drop.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the cut's number, the release's reads of origin, and the recovery of a lost race.

## Impact

- Code: `skills/mf-ship/scripts/conduct.py`, `skills/mf-release/scripts/release.py`, `skills/mf-cut-change/scripts/cut_pre.py`, `skills/mflib/halts.py`.
- Tests: `tests/test_shared_main.py` (new), `tests/test_cut_pre.py`, `tests/test_structure.py`, `tests/test_halt_pins.py`, and the cases the new reads turn red in `tests/test_queue_pins.py`, `tests/test_conduct.py`, `tests/test_local_pins_run.py`, `tests/test_local_pins_push.py`, `tests/test_mark_pins.py` and `tests/test_release.py`.
- Docs: `skills/mf-cut-change/SKILL.md`, `docs/decisions.md`, `docs/recipes.md`, `README.md`, `THREAT_MODEL.md`. The living spec takes the delta at the release.
- CI: `.github/workflows/ci.yml`.
- New halt texts only; no new station, parameter or dependency.

## Not in this change

- Card `0000·U1`: its fix is a design change.
- A local main holding more than this run's one release past origin: halts as now.
- Old `0176-R1` and `0176-R2` cards: different files, no clash left to fix.
- Any change to integrate: it renumbers a branch's new decision ids and their citations already, and card ids follow the reserved number.
- The operator's own steps: the cloud cut after the local queue is empty, and the run kit.
- A `release.py` run by hand: its `Origin.holds` still reads origin by tag name.
