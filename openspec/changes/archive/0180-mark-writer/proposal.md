---
bump: minor
version: v0.145
---

# mark-writer

The marks an agent writes from prose get their bytes from one builder each in `skills/mflib/marks.py` and are written by one command, `conduct.py mark`; `release.pre` gets its builder too, and the readers stay as they are.

Reading map: [design](design.md) holds the command, its forms, the builders and the test cost, [tasks](tasks.md) holds the phases: pins, builders, the command, the prose, the record.

## Why

Instructions in the `SKILL.md` of the build, cut, integrate, release, rescue and supervise stations have an agent type a mark's bytes. Most of those marks have no builder in `marks.py`, and they drift from their readers: `integrate.red` asks for "the date" in no format, `build.halt` has two writers, and `cut.halt` has two prose forms that no code checks. `release.pre` is the one script-written mark with an inline f-string. This is audit finding C2's marks, and it closes version 6 of the architecture refactoring.

## What Changes

- `skills/mflib/marks.py` gains a builder for each fixed-shape mark an agent writes — `integrate.red`, `integrate.settled`, `release.held`, `release.flag`, both forms of `cut.halt`, and `rescue.md` beside the existing `halt_text` and `head_text` — and `release_pre_text` for `release.pre`.
- `skills/mf-release/scripts/release.py` writes `release.pre` through `release_pre_text` and tests `release.flag` through `marks.present`.
- `skills/mf-ship/scripts/conduct.py` gains `mark <change-id> <name> [options]`, which fills `head:` from the tree's `HEAD`, writes through the builders and refuses what the table does not name.
- The `SKILL.md` of the build, cut, integrate, release, rescue and supervise stations call the command in place of "write `.minions/changes/<change-id>/<mark>`".
- `tests/fake_worker.py` writes its marks through the builders; `tests/test_contracts.py` holds each `SKILL.md` to the command.
- `tests/test_marks.py` and `tests/test_mark_pins.py` pin each commanded mark's bytes and the cases W1–W8 of the mutation run before the builders move them.
- `docs/decisions.md` gains D102 and a fix note on D57; `docs/recipes.md` gains *A mark an agent writes*.

Requirements, one line each:

- ADDED *One command writes the marks an agent writes* — the names, the forms, the head from the tree and the refusals.
- MODIFIED *One module writes and parses the marks of a change folder* — the module holds no command line of its own, has a builder for each mark an agent writes and for `release.pre`, and `release.py` tests `release.flag` through `present`.
- MODIFIED *The integrate station merges the default branch into the next version* — `integrate.red` is written through the command and holds `gate red`, the date and the head.
- MODIFIED *A halted version is rescued in its run* — `build.halt` and `rescue.md` are written through the command.
- MODIFIED *A supervisor answers what the rescue leaves* — `integrate.settled` is written through the command.
- MODIFIED *An unattended cut decides by the brief's switch* — `cut.halt` is written through the command.
- MODIFIED *The release's fixed steps are a script's* — `release.pre` is written through its builder, and the worker writes `release.flag` through the command.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd` — the marks of a change folder, and the stations that write them.

## Impact

- Code: `skills/mflib/marks.py`, `skills/mf-ship/scripts/conduct.py`, `skills/mf-release/scripts/release.py`.
- Prose: `skills/mf-build/SKILL.md`, `skills/mf-cut-change/SKILL.md`, `skills/mf-integrate/SKILL.md`, `skills/mf-release/SKILL.md`, `skills/mf-rescue/SKILL.md`, `skills/mf-supervise/SKILL.md`, `docs/decisions.md` and `docs/recipes.md`.
- Tests: `tests/test_marks.py`, `tests/test_mark_pins.py`, `tests/test_mark_command.py`, `tests/test_contracts.py` and `tests/fake_worker.py`.
- Surfaces: the command writes through `marks.write`, which refuses a link, and takes its change id and mark name from fixed shapes.

## Not in this change

- Version 7, `brief module`, and cycle B.
- `0000·U1`: a version of its own. `0154·S2`: its trigger is `integrate.md`, a prose write.
- `build-notes.md`, `integrate.md`, `integrate.resolved` and `build.discarded.patch`: they stay prose writes, free text with no bytes a builder could own.
- A paydown of the small debt cards: a patch of its own.
- Any change to a reader of a mark.
