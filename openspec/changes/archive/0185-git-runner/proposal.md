---
bump: minor
version: v0.150
---

# Git runner

One hardened runner for git in place of fifteen

Reading map: [design](design.md) holds the runner's surface, the pins and the record's edits, [tasks](tasks.md) holds the phases: pins, the runner, the record.

## Why

Many wrappers run git, each with its own timeout, hook guard, encoding and error type. The conductor's `_run` and integrate's `_run` are one body, hardened against a worker that plants a hook or a missing object; the other wrappers are not.

`NO_HOOKS` and `RUN_OPTIONS` each stand in several scripts, byte for byte the same, and the home's one replaces each copy.

This version, **8a** of the roadmap's row 8, moves the one hardened body into the shared home. The wrappers that are not hardened move in **8b**, a later version.

## What Changes

- `skills/mflib/git.py` replaces the copies of `NO_HOOKS` and `RUN_OPTIONS` and holds `run`, the conductor's `_run` body with a missing git and a timeout raised as `Unavailable`.
- The conductor's and integrate's `_run` call it and turn `Unavailable` into their own `Stop(2)`, each text unchanged.
- `conduct.py`, `pin.py`, `integrate.py`, `converge.py` and `release.py` drop their copies of `NO_HOOKS` and `RUN_OPTIONS` and read the home's.
- Phase 1 pins first: the conductor's and integrate's texts, argv and environment as literals, and cases G1 to G6 for the survivors of the mutation run.
- The record: D110, the threat model's home surface, `judged.py`'s docstring, the module map, the spec delta.
- Requirement lines of the delta:
  - ADDED `One module holds the git runner`.
  - MODIFIED `The ship station takes cut versions to the default branch`: the conductor's git runs through the home.
  - MODIFIED `A catch-up over a merge the fixed rules reproduce is clean by recomputation`: integrate's git runs through the home.
  - MODIFIED `Converge commits the cards once`: the options are the home's `RUN_OPTIONS`, replacing converge's copy.
  - MODIFIED `One rule judges a head`: the home runs git, the rule itself does not.
  - MODIFIED `The line's own words live once in the home`: the git timeout is the runner's default.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirement added and the requirements modified, each named above.

## Impact

- New: `skills/mflib/git.py`, `tests/test_git.py`.
- Edited: `skills/mf-ship/scripts/conduct.py`, `skills/mf-ship/scripts/pin.py`, `skills/mf-integrate/scripts/integrate.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-release/scripts/release.py`, `skills/mflib/line.py`, `skills/mflib/judged.py`.
- Edited tests: `tests/test_integrate.py`, `tests/test_release.py`.
- Record: `docs/decisions.md`, `docs/modules.md`, `THREAT_MODEL.md` (its `skills/mflib/*` surface line), the spec delta, read against `openspec/specs/`.
- Read, not edited: `tests/conduct_load.py`.
- No behaviour changes: each text, argv and environment of both bodies stays as it was.

## Not in this change

- **`git-hardened` (8b)**: its own brief, from this one, planned after 8a ships and before row 9; Q423, Q426 and Q427 settle it, its facts re-placed at that `main`.
- The remote door, `_outside`, `_remote` and `_scan`: it stays (Q419).
- The operator scripts that do not import the home (Q421).
- `0000·U1`: row 13. The other cards: row 14.
