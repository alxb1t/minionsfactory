---
bump: patch
version: v0.134.1
debt: [0165·S1]
---

# Review metrics fixes

A run log's marks take the status log's day rule, and the review metrics read the category of a backticked `Priority:` value and the seconds of a run across a midnight as they did before v0.134.0.

Reading map: [design](design.md) holds the rule, its cost and the tests that turn, [tasks](tasks.md) holds the phases.

## Why

The proof of v0.134.0 found readings no row of the change allowed. Both role rows of isekai `0066-the-quick-patch` read a duration of 0 where v0.133.1 read 46,721 seconds, and the cards of isekai `0099-the-eighth-walkthrough` with a backticked `Priority:` value lost their category.

Debt card `0165·S1` names a third: `runlog.timed` counts any step back of the clock as a day on, so a clock set back an hour dates every later mark a day late.

## What Changes

- `runlog.timed` counts a day between two events only where the later clock is more than twelve hours below the earlier one, the rule `statuslog.dated` holds.
- `scripts/metrics/run.py` reads a stage's, a wait's and the after-wait's minutes as 0 where a difference of two marks' times is below zero.
- `review_metrics.py` reads a `Priority:` value with its backticks taken out, for the name and the bracket form.
- `review_metrics.py` reads a status-log run's seconds across a midnight the day rule cannot see, and 0 for ends an hour or less out of order, a clock set back an hour among them.
- Requirement `Each release records its run`: the twelve-hour day rule and the floor of the minutes.
- Requirement `One module writes and parses the run log`: the twelve-hour day rule of an event's moment.
- Requirement `The review-metrics station reads each state file through its module`: the twelve-hour day rule of a mark, the category and a run's seconds.
- The tests that held the other rule and the findings pins that held the other category are turned, each under its name; new tests hold each case.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the requirements named under What Changes.

## Impact

- Code: `skills/mflib/runlog.py`, `scripts/metrics/run.py`, `skills/mf-review-metrics/scripts/review_metrics.py` and the text of `_events` in `skills/mf-ui/scripts/viewer.py`.
- Tests: `tests/test_runlog.py`, `tests/test_metric_pins.py`, `tests/test_review_metric_pins_runs.py`, `tests/test_viewer_pins.py`, `tests/test_viewer.py`, `tests/test_review_metric_pins_findings.py` and `tests/test_review_metrics.py`.
- Readings: none on disk changes for the day rule; the cards of isekai `0099-the-eighth-walkthrough` regain a category and the role rows of isekai `0066-the-quick-patch` regain a duration.
- Paid: debt card `0165·S1`, which the release deletes.

## Not in this change

- The other reads of a body in backticks: a `## Refuted` heading, a `repeat of` line, a mixed `Repeat of` line and an old `- severity:` bullet.
- A round's window, and the status log's day rule.
- A mark that carries its date.
- Code in the viewer.
