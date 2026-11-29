# Review metrics fixes — tasks

The day rule of a run log with its floor and the tests that turn, then the category and the seconds of the review metrics. Decisions are in [design](design.md).

## Progress

- [x] 1 — The day rule · moderate
- [x] 2 — The category and the seconds · moderate

## 1 — The day rule

- [x] 1.1 In `skills/mflib/runlog.py`, make `timed` count a day for an event after the first only where its clock is more than `_HALF_DAY` below the one before, and say so in its docstring ([D1](design.md#d1)). In `tests/test_runlog.py`, turn `test_timed_a_step_back_is_a_day_on` and add `test_timed_a_step_back_of_twelve_hours_or_less_is_no_day` beside it ([D5](design.md#d5), [D6](design.md#d6)). **CORPUS** `review-metrics` **CORPUS** `viewer`
  Verify: `uv run pytest tests/test_runlog.py -q` exits `0`.
- [x] 1.2 In `scripts/metrics/run.py`, floor at 0 each difference of two times in `Version.minutes`, `Version.waits` and `Version.after_waits`, before it is summed, and leave `Version.lead` as it is ([D2](design.md#d2)). In `tests/test_metric_pins.py`, turn the tests of [D5](design.md#d5) to the second mark on the first mark's day with `build-minutes` 0, and add `test_a_finish_an_hour_before_its_spawn_reads_no_minutes` and `test_a_finish_a_second_before_its_spawn_prints_zero`, which asserts `str(_read(root, "build-minutes"))` is `0.0`.
  Verify: `uv run pytest tests/test_metric_pins.py tests/test_metrics.py tests/test_metric_scripts.py -q` exits `0`.
- [x] 1.3 In `tests/test_review_metric_pins_runs.py`, turn the tests of [D5](design.md#d5) to the second mark on the first mark's day, and add `test_a_message_between_two_marks_an_hour_apart_backwards_is_booked_by_time`. A `# turns:` mark above a turned test with nothing left to say is taken out ([D5](design.md#d5)).
  Verify: `uv run pytest tests/test_review_metric_pins_runs.py -q` exits `0`.
- [x] 1.4 In `skills/mf-ui/scripts/viewer.py`, say the new rule in the docstring of `_events` and change no code ([D1](design.md#d1)). In `tests/test_viewer_pins.py`, turn `test_l6_between_two_events_a_step_back_is_a_day_on` and `test_l6_days_add_across_steps_back` to steps over twelve hours, and add `test_l6_a_spawn_after_a_short_step_back_is_on_its_own_day` ([D5](design.md#d5), [D6](design.md#d6)).
  Verify: `uv run pytest tests/test_viewer_pins.py -q` exits `0`.
- [x] 1.5 In `tests/test_viewer.py`, rewrite the clocks of `test_workers_are_the_unfinished_spawns` so that each step back it holds is over twelve hours, and keep what it asserts ([D5](design.md#d5)).
  Verify: `uv run pytest tests/test_runlog.py tests/test_metric_pins.py tests/test_metrics.py tests/test_metric_scripts.py tests/test_viewer.py tests/test_viewer_pins.py tests/test_review_metric_pins_runs.py tests/test_review_metrics.py tests/test_structure.py -n auto -q` exits `0`.

## 2 — The category and the seconds

- [x] 2.1 In `skills/mf-review-metrics/scripts/review_metrics.py`, make `_category` read a `Priority:` value with its backticks taken out, for the name and the bracket form ([D3](design.md#d3)). In `tests/test_review_metric_pins_findings.py`, give the category to `_EXPECTED["backticks in the body"]` and to card R7 of `_EXPECTED["priority forms"]`, and reword the `# turns: R7` mark above the case `backticks in the body` to say the verdict line still turns ([D5](design.md#d5)). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metric_pins_findings.py -q` exits `0`.
- [x] 2.2 In `tests/test_review_metric_pins_findings.py`, add the case `priority category in backticks`, a card whose value is `` `nit · review · maintainability` — why ``, its `_EXPECTED` entry, and `test_priority_a_value_in_backticks_gives_its_category` over it ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_review_metric_pins_findings.py -q` exits `0`.
- [x] 2.3 In `skills/mf-review-metrics/scripts/review_metrics.py`, name `DISORDER_SECONDS` as 3600 beside `DAY_SECONDS`, and read a status-log run's seconds with a day added where the sum is below zero by more than `DISORDER_SECONDS`, and 0 where it is below zero by `DISORDER_SECONDS` at most ([D4](design.md#d4)). In `tests/test_review_metrics.py`, add `test_a_run_whose_newest_event_is_the_next_morning_spans_the_midnight` for 46,721 seconds ([D6](design.md#d6)). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py tests/test_review_metric_pins_status.py tests/test_review_metric_pins_runs.py tests/test_structure.py -n auto -q` exits `0`.
