---
bump: minor
version: v0.147
after: [0181-autonomous-plan]
---

# Cloud line

The second of two versions that run the refactoring line unattended: the run log pushed to origin's `mf/log`, a reader of the line's state from origin, a spend cap a run, and a loop of one cloud session a version that stops on a stalled reservation

Reading map: [design](design.md) holds the decisions, the tests and the readings, [tasks](tasks.md) the phases: the log on origin, the reader, the budget, the loop.

## Why

A cloud run keeps its log, claim and queue on the machine. A halt there is the one thing origin does not show, so the person learns of it only by opening the session. No cost cap exists, so a run that loops spends until a usage limit stops it. [0181-autonomous-plan](../0181-autonomous-plan/proposal.md) made the planner and the roadmap run without a person; nothing yet starts a session a version, or says from this machine how the line goes.

## What Changes

- The conductor pushes its run log to origin's branch `mf/log` at each station's end, each halt and the run's end, when `ship.toml` says `[push] log = true`; Betterleaks scans the file before each push, and a failed or held push never halts the run.
- `conduct.py line` prints from origin the reservations standing, the newest run's tail and its final line, and the next roadmap row.
- `ship.toml` gains `[budget] run_usd`; the run sums each worker's `total_cost_usd`, and past the cap spawns no worker and halts with `cause budget`.
- `conduct.py line --loop` decides one session's act: wait, stalled, next row or done. A reservation with no `mf/log` push for 6 h is stalled, and the loop writes `stalled <id>` to `mf/log`.
- `scripts/cloud_setup.py` writes `log = true` and `run_usd = 40`; the README holds the line's session prompt.
- Requirement `A run's log reaches origin when the machine opts in`: added.
- Requirement `A run stops at its budget`: added.
- Requirement `The line reads its own state from origin`: added.
- Requirement `A session takes one version of the line`: added.
- Requirement `A cloud environment's setup script makes a Linux machine ready`: modified, `ship.toml` also holds `log` and `run_usd`.
- Requirement `The run log's lines carry a build's phase, the load and a halt's cause`: modified, `budget` joins the causes.
- Requirement `A ship.toml that cannot be read stops the command`: modified, no file also means no log push and no budget.
- Decisions D105 to D107 are added to `docs/decisions.md`, and D85 and D90 are edited where they live.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements added and modified above.

## Impact

- `skills/mf-ship/scripts/conduct.py`: the log push, the `line` command, the budget.
- `skills/mflib/runlog.py`, `skills/mflib/kept.py`: the hook, the event and cause words, the reads of `log` and `run_usd`.
- `scripts/cloud_setup.py`, `README.md`, `skills/mf-ship/SKILL.md`, `docs/decisions.md`, `docs/modules.md`: the setup, the prompt and the record.
- Tests added: `tests/test_origin_log.py`, `tests/test_line.py`, `tests/test_budget.py`.
- Tests edited: `tests/test_kept_pinfiles.py`, `tests/test_runlog.py`, `tests/test_cloud_setup.py`, `tests/fake_worker.py`.
- Tests read: `tests/test_conduct.py`, for the origin helper the new files import.
- Tests run for the record: `tests/test_structure.py`, `tests/test_skills.py`, `tests/test_guardrails.py`.
- Builds on [0181-autonomous-plan](../0181-autonomous-plan/design.md): `roadmap.py next` and the tracked roadmap.

## Not in this change

- Feature versions on the line: the switch is for the refactoring line, whose versions move behaviour-preservingly.
- The routine itself: the person creates it with `/schedule` after the release.
- A notifier: a halt is a message in the cloud session, and "how is it going" is read from this machine.
- A log of a local run on origin: `log` is off unless `ship.toml` sets it.
