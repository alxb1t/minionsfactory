---
bump: minor
version: v0.149
---

# Plan files

`tasks.md`'s `## Progress` and the proposal's frontmatter, each read and written by one module

Reading map: [design](design.md) holds the modules' surfaces, the one reading of each format and the test cost, [tasks](tasks.md) holds its phases, the spec delta is [specs/sdd/spec.md](specs/sdd/spec.md).

## Why

The cut check, converge, the plan check, integrate, the conductor, the viewer and the metrics each read the `## Progress` list with a pattern of their own, and the cut check, integrate, the conductor, the release and the metrics read the proposal's frontmatter their own way. The copies disagree: a phase-shaped line in a fence counts to converge and not to the cut check, and a bare `after: 0047-x` reads differently in each reader. One module a format, read and written there, ends the disagreement and lets the next version move the build's prose onto it.

## What Changes

- `skills/mflib/progress.py` reads `## Progress`: the section alone, each line's tick, number, title and rating, the unticked list; and writes the scaffold's line.
- `skills/mflib/proposal.py` reads and writes the proposal's frontmatter: the block, its keys, the list read, the scaffold's block and the release's `bump:` → `version:` rewrite.
- Each reader and writer of the formats is bound to its module, and each copy of a pattern or reader is removed. The phases that agree the copies come first, and the moves after them change no assert.
- The viewer reads the home, so `tests/test_structure.py` drops the `viewer.py` rows of `PRIVATE_REACH` that name the conductor's private readers.
- D109 in `docs/decisions.md` records the homes; `docs/modules.md` gains both rows and each binding.

Requirements:

- ADDED `One module reads and writes the plan's progress list`: the section alone, the line's reading, the scaffold's writer.
- ADDED `One module reads and writes the proposal's frontmatter`: the block, the list read, the scaffold's writer, the rewrite.
- MODIFIED `A plan holds no phase a person does`: `I14` reads the phase lines of `## Progress`, no line outside it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements of the modules added, and the person's-phase requirement modified.

## Impact

- New: `skills/mflib/progress.py`, `skills/mflib/proposal.py`, `tests/test_progress.py`, `tests/test_proposal.py`.
- Edited: `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-cut-change/scripts/cut_context.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/plan_check.py`, `skills/mf-integrate/scripts/integrate.py`, `skills/mf-ship/scripts/conduct.py`, `skills/mf-ui/scripts/viewer.py`, `skills/mf-release/scripts/release.py`, `skills/mf-build/scripts/metrics.py`, `scripts/metrics/run.py`.
- Edited tests: `tests/test_structure.py`, `tests/test_cut_check.py`, `tests/test_plan_check.py`, `tests/test_converge.py`, `tests/test_integrate.py`, `tests/test_conduct.py`, `tests/test_metrics.py`, `tests/test_metric_pins.py`, `tests/test_release.py`, `tests/test_cut_context.py`.
- Edited docs: `docs/modules.md`, `docs/decisions.md`, the `I14` rows of `skills/mf-cut-change/SKILL.md` and `skills/mf-build/SKILL.md`; `openspec/specs/` is read for the replaced names, and `docs/` too.
- Debt: `0174·R1`, `0176·R1` and `0178·R2` stay, re-pointed to row 14; `0000·U1` stays with row 13. No card is paid.

## Not in this change

- A tick writer (Q411).
- The findings file's frontmatter, `findings.py`'s.
- `0000·U1`: row 13. The other cards: row 14.
- The sub-task patterns of `cut_check.py`, `plan_check.py`, `gate_check.py` and `verify_check.py`, and the build's prose: no module holds them, until the build's prose moves.
