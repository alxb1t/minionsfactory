---
bump: minor
version: v0.148
debt: [0181·S7]
---

# Brief

The brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken

Reading map: [design](design.md) holds the module's names, the order of the moves and the test cost, [tasks](tasks.md) holds the phases: pins, the module, the readers bound, the gap and the card, the record.

## Why

The brief's format is read in `brief_check.py`, `cut_context.py` and `conduct.py`. `brief_check.py` holds the main parser and loads all of `conduct.py` through `runpy` to read the `## Dependencies` table. `cut_context.py` takes the sections from `brief_check.py` and parses them again with its own item head, table reader and phase reader. `conduct.py` keeps a third table walk. A fix to the format must land in each, and `brief_check.py` reads `## Phases` for `**HUMAN` alone, so a phase with no rating passes the check and stops the scaffold.

## What Changes

- Add `skills/mflib/brief.py`, which holds the brief's schema and imports no package: the format constants and the parsers of `brief_check.py`, the readers of `cut_context.py`, and the table walk and row judge of `conduct.py`.
- `brief_check.py`, `cut_context.py` and `conduct.py` read a brief through it. `brief_check.py` loads `conduct.py` no more: cycle B is gone, and `tests/test_structure.py`'s `CYCLE_FILES` is empty.
- The child runs `--sections`, `--facts` and `--models` stay.
- Pin each output, halt text, scaffold read, table read and list by literal before the move, in `tests/test_brief.py`.
- A phase of `## Phases` with no rating halts the plan check, `## Phases: phase <n> has no rating`.
- The `slow` markers of `test_decided_halts_on_a_dependencies_row` and `test_a_brief_naming_a_place_outside_halts` come off, which pays the debt card `0181·S7`.
- Decision D108 in `docs/decisions.md`, with fix notes on D83 and D96, and a row for `brief.py` in `docs/modules.md`.
- Requirement added: `One module holds the brief's schema`.
- Requirements modified: `A hard brief is checked before it is queued`, for the phase rating, and its `SLUG` named at the home; `One module writes and parses the models file`, for the models line's grammar, now in `skills/mflib/brief.py`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: one requirement added and two modified, in [the delta](specs/sdd/spec.md).

## Impact

- Code: `skills/mflib/brief.py` new; `skills/mf-plan/scripts/brief_check.py`, `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-ship/scripts/conduct.py` bound to it.
- Tests: `tests/test_brief.py` new; `tests/test_brief_check.py`, `tests/test_cut_context.py`, `tests/test_conduct.py`, `tests/test_list_pins.py`, `tests/test_markdown_corpus.py` and `tests/test_structure.py` reach a moved name by its new line.
- Docs: `docs/decisions.md`, `docs/modules.md`.
- Threat model: [the threat model](../../../THREAT_MODEL.md) names the shared home as one surface already; no entry changes.

## Not in this change

- The child runs `--sections`, `--facts` and `--models`: they stay (Q374).
- A phase required in every hard brief (Q375).
- Row 7b, `tasks.md`'s `## Progress` and the proposal's frontmatter.
- `0000·U1`: row 13. The other cards: row 14.
