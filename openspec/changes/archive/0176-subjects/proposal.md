---
bump: minor
version: v0.141
---

# Subjects

The commit subjects and trailers the skills' prose writes and the scripts read are spelt once, in `skills/mflib/commits.py`, and a test holds each prose example equal to it.

Reading map: [design](design.md) holds the home's names, the move of each reader and the test cost, [tasks](tasks.md) its phases.

## Why

Each subject is spelt where it is written and again where it is read, in the prose and in the scripts, and no test holds a prose example equal to a script's (audit finding C2). The release regexes of `release.py`, the conductor and `integrate.py` differ, and some take a tag the release never writes. This is version 6b1 of the architecture refactoring, after 6a `names`; the halt kinds are 6b2 `halts`.

## What Changes

- New `skills/mflib/commits.py`: a builder per subject, one compiled pattern of the release subject, `MOVE`, the trailer keys and builders, `DECIDED_BY`, `TEST_FIXED`.
- The conductor, converge, `gate_check.py`, `release.py`, `integrate.py`, `marks.py` and the metric scripts read the home; no script outside `skills/mflib/` spells a subject head or `trailers:key=`.
- The release subject has one strict pattern, `chore(release): vX.Y.Z`, for `release.py`, the conductor and `integrate.py`. This is the one change of behaviour: `chore(release): next` is no release commit to the conductor or `integrate.py`.
- `layout.MOVE_SUBJECT` becomes `commits.MOVE`; the conductor's note text becomes `marks.note_text`; the probe's seeded spec moves to `skills/mf-ship/assets/probe-spec.md`.
- `tests/test_structure.py` gains a subjects kind, the format kind drops its conductor site, and the new `tests/test_contracts.py` holds the skills' prose equal to the home.
- `docs/decisions.md` gains D98 and fix notes on D21, D42, D53, D60, D61 and D83; `docs/recipes.md` gains a recipe; `docs/modules.md` gains the `commits.py` row.
- Spec delta, one line per requirement:
  - ADDED *One module spells the commit subjects and trailers*.
  - MODIFIED *The gate holds the structure rules*: the subjects rule and its scenario.
  - MODIFIED *The release assigns the version*: the tag read from the strict subject.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements of the delta above.

## Impact

- Code: `skills/mflib/commits.py`, `skills/mflib/marks.py`, `skills/mflib/layout.py`, `skills/mf-ship/scripts/conduct.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/gate_check.py`, `skills/mf-release/scripts/release.py`, `skills/mf-integrate/scripts/integrate.py`, `scripts/metrics/conformance.py`, `scripts/metrics/run.py`.
- Tests: new `tests/test_subject_pins.py`, `tests/test_commits.py` and `tests/test_contracts.py`; `tests/test_structure.py`, `tests/test_layout.py`, `tests/test_conduct.py`, `tests/test_upgrade.py`, `tests/test_marks.py` and `tests/test_integrate.py` edited.
- Docs: `docs/decisions.md`, `docs/recipes.md`, `docs/modules.md`, `skills/mf-integrate/SKILL.md`.

## Not in this change

- The line's lists, cycle A and the change id: 6a `names`, shipped.
- Halt kinds, the cause table and the marks' writer command: 6b2 `halts`.
- `0000·U1`, the tracked files naming `.minions`: a version of its own. It fires here and is not paid.
- `integrate.py`'s reading of a change folder with no `proposal.md` as held, and `release.py`'s record before its commit, which no test tells apart.
- The build's tick and repair subjects, which no script reads.
- The `<id>` spelling in the living spec's other requirements, which is no contract: each is reworded when its requirement is next edited.
