---
bump: patch
version: v0.152.1
---

# Line fixes

Halts of the unattended line closed: the plan check on the brief's copy, `after=none`, a Verify that runs the gate, the phase line's form

Reading map: [design](design.md) holds the fixes as decisions and the test cost, [tasks](tasks.md) holds a phase for each fix.

## Why

Each fix closes a halt the line met on its own text: a night run halted for 7 h on a removed name in the brief's copy,
and a planner's `after: none` stopped the queue. A supervisor's `make gate` Verify timed out at 600 s, and a brief whose
phase line had one space read as no phase. Each halt needed a person for a rule the line could hold itself.

## What Changes

- **A plan check holds the plan to the built tree** — the removed-name rule passes over the change's `brief.md`, as it
  passes over `tasks.md`; the requirement names the file.
- **A settled brief is queued for a cut** — `after=none` and `beside=none` read as no link; `none` beside an id stays
  refused.
- **A Verify: is one plain command and counts honestly** — `I19` refuses a `Verify:` that runs `make gate`; the cut's
  rows, the build's copy of `I19`, the rescue's fix table and the supervisor's retarget rule say so.
- **Row V9 reads the token after exits** — its scenarios show `make check`, which a `Verify:` may run.
- **The plan station writes the brief after every round** — `## Phases` is one line a phase, written with two spaces
  after the number, and the planner's template shows it.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements above.

## Impact

- Code: `skills/mf-converge/scripts/plan_check.py`, `skills/mf-ship/scripts/conduct.py`,
  `skills/mf-cut-change/scripts/verify_check.py`.
- Skill text: `skills/mf-cut-change/SKILL.md`, `skills/mf-build/SKILL.md`, `skills/mf-rescue/SKILL.md`,
  `skills/mf-supervise/SKILL.md`, `skills/mf-plan/SKILL.md`.
- Tests: `tests/test_plan_check.py`, `tests/test_queue_pins.py`, `tests/test_verify_check.py`,
  `tests/test_brief_check.py`.
- Spec: the living `sdd` spec, by the delta in [the spec delta](specs/sdd/spec.md).

## Not in this change

- A `**Verify timeout:**` line in `AGENTS.md` (Q3).
- A check that requires a phase in a hard brief (Q4, D108).
- The refactoring line's row 9: `worker-start` and `executor-adapter`, after the cloud run.
