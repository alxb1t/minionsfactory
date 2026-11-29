# Review metrics fixes — design

A run log's day rule becomes the status log's, and the category and the seconds of the review metrics read as v0.133.1 read them. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The proof of v0.134.0 over the projects' records found fields that differ from v0.133.1. Those of the `## Refused` sections now counted are intended; the rest sit under no row. Both role rows of isekai `0066-the-quick-patch` read a duration of 0 where they read 46,721 seconds, and isekai `0099-the-eighth-walkthrough` loses the category of cards.

- The status log of `0066` holds its last event at `08:10:24` above events of `19:11:43` to `19:14:30`. Eleven hours back on the clock is no day under the twelve-hour rule, so the sum is negative and the floor makes it 0. v0.133.1 took the difference modulo a day.
- The cards of `0099` hold `` `nit · review · maintainability` `` with backticks around each field. v0.133.1 read a body with every backtick taken out.
- `runlog.timed` counts any step back as a day on, so a clock set back an hour dates every later mark a day late. Debt card `0165·S1` names it.

The person settled these in the planning brief as Q288 and Q289: the patch restores the category and the seconds, and the run log's day rule becomes the status log's, amending Q279 and the second sentence of Q287. Every step back of the clock between two marks in the run logs of the projects is over twelve hours, so the new rule dates every mark on disk as today's does.

## Goals / Non-Goals

- Goal: one day rule for a run log's marks and the status log's, held in `runlog.timed` for its callers: the metrics script, the review metrics' marks and the viewer.
- Goal: no stage's, wait's or after-wait's minutes below zero or printed as `-0.0`.
- Goal: the category of a `Priority:` value in backticks, and a run's seconds across a midnight, read as v0.133.1 read them.
- Non-goal: the other reads of a body in backticks, a round's window, the status log's day rule, a mark that carries its date, and code in the viewer. See [proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `runlog.timed` counts a day between two events only where the later clock is more than twelve hours below the earlier one | Q289; the rule `statuslog.dated` holds, to the same boundary | a guard in each caller; any step back, which dates a clock set back an hour a day late |
| [D2](#d2) | In the metrics script each difference of two marks' times reads 0 where it is below zero, before it is summed | the one caller that would print a wrong number, `-60` or `-0.0` | a floor in `timed`, which the review metrics' sort needs true |
| [D3](#d3) | `_category` reads a `Priority:` value with its backticks taken out | Q288; v0.133.1 read a body without backticks | stripping every read of the body, which the home keeps |
| [D4](#d4) | A run's seconds add a day where the sum is negative by more than an hour, 3600 seconds, and read 0 where by an hour or less | Q288; out-of-order lines on disk are 10 to 18 seconds apart | adding a day for any negative sum, which turns a disordered run into a day |
| [D5](#d5) | The tests that turn are those of D5's table, each in its file under its name | a test turns only if the rule changed it | renaming a turned test, or turning a twelfth |
| [D6](#d6) | Each case of D1 to D4 has one new test, at its caller | a new test is the proof of a rule, never a search | a search over `runlog.py` |
| [D7](#d7) | The delta holds the requirements that state the rule, whole; no phase edits the living spec | the release folds the delta in | editing `openspec/specs/sdd/spec.md` in a phase |
| [D8](#d8) | A patch of phases, the day rule first, the category and the seconds second | each phase ends on a green `make check`; the second does not read the first | one phase of both, which hides a red between them |

### D1

`timed` counts `before - moment > _HALF_DAY` after the first event, where it counted `moment < before`; exactly twelve hours is no day. The first event keeps `start - moment >= _HALF_DAY`. Cases: `10:00:00` then `09:00:00` is the same day; `12:00:00` then `00:00:00` is the same day; `23:50:00` then `00:10:00` is a day on.

`timed` yields the times the rule gives, backwards ones too. The review metrics' marks sort by time and the viewer orders by line and floors an elapsed time at zero, so neither gains code. The text of `timed` and of the viewer's `_events` says the new rule.

### D2

`Version.minutes`, `Version.waits` and `Version.after_waits` of `scripts/metrics/run.py` sum differences of two times. Each term reads 0 where it is below zero, so a spawn at `10:00:00` and its finish at `09:00:00` give `build-minutes` 0, and one second back gives 0 printed as `0.0`. The test reads the printed figure, `str` of what `_read` returns, which `main` prints, since `0 == -0.0` holds. `Version.lead`, a mark's time less a commit's, keeps its reading.

### D3

`_category` takes the backticks out of the value once, then reads the name and the bracket form through `eras.category` from that text. Cases: `` `nit · review · maintainability` — why `` is `maintainability`; ``low · security (a1) · `maintainability` `` is `maintainability`. The other reads of a body in backticks stay as the home reads them and are in no record.

### D4

A run's seconds are the days and clock of its newest event less the clock of its oldest. Where the sum is below zero by more than `DISORDER_SECONDS`, a named constant of 3600, the run crossed a midnight the day rule could not see and `DAY_SECONDS` is added; by that or less its ends are out of order, a clock set back an hour among them, and it is 0, as v0.134.0 reads.

Cases: the oldest event at `19:11:43` and the newest at `08:10:24` give 46,721; the newest ten seconds before the oldest gives 0; a round's window keeps its reading.

### D5

The tests that turn, by file:

| file | test | turns to |
|---|---|---|
| `tests/test_metric_pins.py` | `test_clock_stepping_back_under_12h_is_no_midnight` | the second mark on the first's day, `build-minutes` 0 |
| `tests/test_metric_pins.py` | `test_clock_stepping_back_11h_and_a_second_is_no_midnight` | the same |
| `tests/test_metric_pins.py` | `test_clock_stepping_back_exactly_12h_is_no_midnight` | the same |
| `tests/test_review_metric_pins_runs.py` | `test_a_clock_stepping_back_by_exactly_half_a_day_stays_on_its_day` | the second mark on the first's day, the bookings by time |
| `tests/test_review_metric_pins_runs.py` | `test_a_clock_stepping_back_by_under_half_a_day_stays_on_its_day` | the same |
| `tests/test_runlog.py` | `test_timed_a_step_back_is_a_day_on` | each step back it holds over twelve hours |
| `tests/test_viewer_pins.py` | `test_l6_between_two_events_a_step_back_is_a_day_on` | the same |
| `tests/test_viewer_pins.py` | `test_l6_days_add_across_steps_back` | the same |
| `tests/test_viewer.py` | `test_workers_are_the_unfinished_spawns` | the same |
| `tests/test_review_metric_pins_findings.py` | `test_backticks_backticks_in_the_body_are_stripped_before_reading` | the category in `_EXPECTED` |
| `tests/test_review_metric_pins_findings.py` | `test_priority_a_priority_line_gives_the_grade_and_the_category_as_today` | the category of card R7 of the case `priority forms` |

A turned test keeps its file and its name. Of those named for any step back, the clocks and expected values are rewritten so that each step back it holds is over twelve hours, and what it asserts stays; the short step it held goes to a new test beside it that says no day is counted.

A `# turns:` mark above a turned case says what still turns, above `backticks in the body` the verdict line, and a mark with nothing left to say is taken out. A test outside the table that goes red stops the builder, who says so in the build notes and changes neither that test nor the code to suit it. `test_a_clock_stepping_back_over_12h_is_a_midnight` passes untouched, since a step over twelve hours is a day under both rules.

### D6

New tests, each at the lowest layer that can fail for it:

| test | file | case |
|---|---|---|
| `test_timed_a_step_back_of_twelve_hours_or_less_is_no_day` | `tests/test_runlog.py` | an hour, a second and exactly twelve hours back; the short step the turned test held |
| `test_a_finish_an_hour_before_its_spawn_reads_no_minutes` | `tests/test_metric_pins.py` | `build-minutes` 0, never −60 |
| `test_a_finish_a_second_before_its_spawn_prints_zero` | `tests/test_metric_pins.py` | the printed figure `0.0`, never `-0.0` |
| `test_a_message_between_two_marks_an_hour_apart_backwards_is_booked_by_time` | `tests/test_review_metric_pins_runs.py` | the marks sort by time |
| `test_l6_a_spawn_after_a_short_step_back_is_on_its_own_day` | `tests/test_viewer_pins.py` | no day counted for a short step |
| `test_priority_a_value_in_backticks_gives_its_category` | `tests/test_review_metric_pins_findings.py` | the form of the real record; the second case of D3 is the turned pin |
| `test_a_run_whose_newest_event_is_the_next_morning_spans_the_midnight` | `tests/test_review_metrics.py` | 46,721; the second case of D4 is the test that exists |

Where D5 already makes a new test for a short step, that test serves: one test, not two.

### D7

The delta holds the requirements that state the rule, each whole with its scenarios: `Each release records its run`, `One module writes and parses the run log` and `The review-metrics station reads each state file through its module`. The twelve-hour rule is in all of them, the floor of [D2](#d2) in the first, and the rules of [D3](#d3) and [D4](#d4) in the last.

No phase edits the living spec; the release folds the delta in. The release's CHANGELOG entry says which readings change, and debt card `0165·S1` is paid by `debt:` in the proposal.

### D8

A patch of phases: the day rule, its floor and the tests that turn, then the category and the seconds, which do not read the first. Each phase ends on a green `make check`, and the gate is the conductor's at the close.

## Tests

The change adds unit and pin tests at the lowest layer that reads each rule; no end-to-end test, and none runs on more than one engine (`T1`, `T2`, `T4`). It deletes or merges no test, so there is no table for `I16`. The new tests are those of [D6](#d6), counted by the command `uv run pytest tests --collect-only -q` before and after the build; no new test runs over one second (`slow`).

| file | turned | added |
|---|---|---|
| `tests/test_runlog.py` | `test_timed_a_step_back_is_a_day_on` | `test_timed_a_step_back_of_twelve_hours_or_less_is_no_day` |
| `tests/test_metric_pins.py` | the `_is_no_midnight` tests | `test_a_finish_an_hour_before_its_spawn_reads_no_minutes`, `test_a_finish_a_second_before_its_spawn_prints_zero` |
| `tests/test_review_metric_pins_runs.py` | the `_stays_on_its_day` tests | `test_a_message_between_two_marks_an_hour_apart_backwards_is_booked_by_time` |
| `tests/test_viewer_pins.py` | the `test_l6_` pins of D5 | `test_l6_a_spawn_after_a_short_step_back_is_on_its_own_day` |
| `tests/test_viewer.py` | `test_workers_are_the_unfinished_spawns` | none |
| `tests/test_review_metric_pins_findings.py` | the pins of D5 | `test_priority_a_value_in_backticks_gives_its_category` |
| `tests/test_review_metrics.py` | none | `test_a_run_whose_newest_event_is_the_next_morning_spans_the_midnight` |

No `Verify:` is a search, and none is the gate. That `timed` holds the new rule is proved by the tests of D6, never by a `git grep` over `runlog.py`. No case of `scripts/corpus.toml` reads `scripts/metrics/run.py`, and the patch adds none; the case `review-metrics` reads the run logs of the other callers.

## Dependencies

None.

## Risks / Trade-offs

- **Two marks of one run log over twelve hours apart across a midnight read as one day.** The later mark is dated before the earlier one, and the marks after it a day early. Accepted by Q289: a run with no mark for twelve hours is one waiting on a person with nothing else building, and no run log on disk holds such a gap. Today's rule reads that case right and the summer-time hour wrong.
- **A zero where the clock went back.** A stage that spans a clock set back reads 0 minutes in the metrics, where the true figure is not knowable from the marks. Accepted: today it reads a day.
- **A run's seconds and its rounds' windows can disagree.** [D4](#d4) adds the day to the run's seconds only; a round's window in such a log keeps the reading it has today. Accepted: one record on disk, whose late event is in no window.
- **The 3600 seconds of D4 is a judgment.** A run whose ends are out of order by more than an hour reads a day less its disorder, and one whose clock was set back an hour inside it reads 0. Accepted: v0.133.1 read a day for any disorder, and none over an hour is on disk.
- **The metrics script has no corpus case.** Its change is held by the tests of D6 alone.

## Migration Plan

None. The change edits readers; no file on disk moves. The release's CHANGELOG entry says which readings change: none on disk for the day rule, and the changes of isekai for the rest.

## Verdict

Ready to build, in the phases of [tasks](tasks.md): the day rule of `runlog.timed` with its floor and the tests that turn, then the category and the seconds of the review metrics.
