---
bump: minor
version: v0.152
---

# Worker logs

The worker logs' readers, out of the conductor, in one home module

Reading map: [design](design.md) holds the module, its names, the pins and the test cost; [tasks](tasks.md) holds its phases: the pins, the move of the readers, the record.

## Why

The plan's target is a conductor that is the run loop, with the executor and the worker host outside it ([plan](../../../docs/refactoring/plan.md)). The conductor reads a worker's log in pure functions over a path, among the run's own code. They are the first region of row 9 that can move alone: they use `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS` of the conductor and nothing else of it.

## What Changes

- **Pins first.** `tests/test_workerlog.py` holds each reader on a literal log of each format, and the constants as literals, while the readers still stand in the conductor.
- **The move.** `skills/mflib/workerlog.py` holds the readers of the conductor's `_text` … `mcp_started` run and `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`. `_thread_id`, `_rollout`, `_windows`, `_reset_at` and `_headroom` are renamed `thread_id`, `rollout`, `windows`, `reset_at` and `headroom`.
- **The conductor** calls `mflib.workerlog.<name>` and keeps no moved name. `_stamp`, `_quota` and `_until` stay.
- **The tests** reach a moved name through the home module; the one patch of `_headroom` patches `headroom` there. No assert changes.
- **The record.** A decision, D112; the module map's rows and prose; the executor recipe.
- **Requirement added:** One module holds the conductor's readers of a worker's log.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: one requirement added, the module that holds the readers and the conductor that calls it.

## Impact

- New: `skills/mflib/workerlog.py`, `tests/test_workerlog.py`.
- Edited: `skills/mf-ship/scripts/conduct.py`, `tests/test_conduct.py`, `tests/test_budget.py`, `tests/test_halt_pins.py`, `docs/modules.md`, `docs/recipes.md`, `docs/decisions.md`.
- No dependency, no structure list grows, no behaviour changes.

## Not in this change

- **`worker-start` (9b)** and **`executor-adapter` (9c)**: their own briefs, from this one, each planned after the one
  before ships; Q436 settles their scope, their facts read at that `main`.
- The metrics readers' copies of the cost and token reads (Q439).
- `THREAT_MODEL.md` (Q441).
- `0000·U1`: row 13. The other cards: row 14.
