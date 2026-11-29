---
bump: minor
version: v0.134
---

# Review metrics through the home modules

`review_metrics.py` reads the recorded repositories, the findings files, the status log and the run logs through the home modules, and the home gains what it lacked.

Reading map: [design](design.md) holds the decisions, the home's new functions and the test cost, [tasks](tasks.md) holds its phases: the pins, the home, the findings, the status log, the run logs, the record.

## Why

The script holds its own parser for each state format the home already owns. The two readers of a file disagree on inputs a file may hold, and a format change would have to be made twice. This is the third and last move of the series that gives each metric script one reader per format ([D1](design.md#d1) to [D14](design.md#d14)).

## What Changes

- The script reads the record of repositories through `kept.repos`. A record the home refuses is one line on standard error, and the config's and the flags' repositories are still read.
- The script reads a findings file through `findings.read`, `front`, `cards` and `refuted`, and each frontmatter value it reads through the new `findings.unquoted`. A finding is a card that carries a priority.
- The script reads a status log through `statuslog.read`, `runs` and `verdicts`, and a run's seconds and each round's window from the new clock and day function of `statuslog`. The status log keeps its twelve-hour day rule.
- The script reads the run logs through `runlog.logs`, `events` and `timed`. A log whose name is no stamp is passed by, and a step back of the clock in a log's marks is a day on.
- The old forms the metrics still need stand in `eras`: the old `verdicts` forms, the old `severity` bullets, the bracket category and the old names of a change's files. No station loads it.
- A file the home refuses is a gap and never a traceback. The pins that stood before keep their names, and each value that turns is listed in the build notes.
- The structure test's lists and the map's row for the script shrink in the phase that moves the sites.

Requirements the delta touches, one line each:

- ADDED `The review-metrics station reads each state file through its module`: the readers, the gaps, the stderr line and the day rules.
- ADDED `The status log gives each run's date and each event's clock and day`: the new function of the home.
- ADDED `A value's quotes come off through one function`: `findings.unquoted`.
- MODIFIED `One module reads the formats an old run left`: the readers `eras` gains.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements above.

## Impact

- `skills/mf-review-metrics/scripts/review_metrics.py`: the sites that move.
- `skills/mflib/statuslog.py`, `skills/mflib/eras.py` and `skills/mflib/findings.py`: the functions the home gains.
- `tests/test_review_metric_pins_findings.py`, `tests/test_review_metric_pins_status.py` and `tests/test_review_metric_pins_runs.py`: the staged pins, copied in.
- `tests/test_statuslog.py`, `tests/test_eras.py` and `tests/test_findings.py`: unit cases of the new functions.
- `tests/test_review_metrics.py`, `tests/test_kept_pins.py`, `tests/test_metric_pins.py` and `tests/test_structure.py`: values that turn, calls re-pointed, lists that shrink.
- `docs/modules.md`, `docs/recipes.md`, `docs/decisions.md` and `THREAT_MODEL.md`: the record of what the script loads.

## Not in this change

- The sites that stay in the script: the config file, the resolution log, the worker-log names, and the `packet` and `workers` header fields.
- A worker log's JSON lines, the transcripts, the Codex sessions and the price arithmetic: no module owns them.
- Whether a station takes a quoted frontmatter value: a later ship-fixes item.
- The form feed that cuts a card short in `findings.cards`: debt card 0162·S3, in no file on disk.
- `prices.Unreadable` in the script's `main`: as the earlier version left it.
- The proof over the recorded projects, the page's data before and after: the planner's, after the release.
