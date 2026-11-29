# Review metrics through the home modules — tasks

The phases: the pins, the home's functions, then the findings, the status log and the run logs of the script, then the record. Each site is named by its number from the brief's facts; the lines of a site are cited once, in the sub-task that moves it.

## Progress

- [x] 1 — The pins · moderate
- [x] 2 — The home's functions · moderate
- [x] 3 — The findings · moderate
- [x] 4 — The status log · hard
- [ ] 5 — The run logs · moderate
- [ ] 6 — The record · moderate

## 1 — The pins

- [x] 1.1 Copy `test_review_metric_pins_findings.py` with `cp` into `tests/` from the folder `mf-5e3-inputs` of the temporary folder at the filesystem root, changing nothing in it but what the format and lint steps of `make check` ask ([D2](design.md#d2)). No line of the script or of a module changes in this phase.
  Verify: `uv run pytest tests/test_review_metric_pins_findings.py -n auto -q` exits `0`.
- [x] 1.2 Copy `test_review_metric_pins_status.py` the same way from the same folder into `tests/`.
  Verify: `uv run pytest tests/test_review_metric_pins_status.py -n auto -q` exits `0`.
- [x] 1.3 Copy `test_review_metric_pins_runs.py` the same way from the same folder into `tests/`.
  Verify: `uv run pytest tests/test_review_metric_pins_runs.py -n auto -q` exits `0`.

## 2 — The home's functions

- [x] 2.1 Add to `skills/mflib/statuslog.py` the function `dated(text)` of [D4](design.md#d4) and the `Dated` and `Moment` tuples it returns, counting days by [D5](design.md#d5)'s rule from the run's oldest event up. Add unit cases to `tests/test_statuslog.py`: under `## Run 1 — 2026-10-07 18:52` an event at `00:03:10` written after one at `23:58:00` is one day on, one at `17:20:07` written after one at `17:20:17` is on the same day, a heading with no date gives `None`, a line above the first heading belongs to no run.
  Verify: `uv run pytest tests/test_statuslog.py -n auto -q` exits `0`.
- [x] 2.2 Add `unquoted(value)` to `skills/mflib/findings.py`: one pair of matching quotes off the two ends, nothing else. Add cases to `tests/test_findings.py` for `"x"`, `'x'`, `"x'`, `""x""`, an empty value and a lone quote.
  Verify: `uv run pytest tests/test_findings.py -n auto -q` exits `0`.
- [x] 2.3 Add `verdicts(event)` to `skills/mflib/eras.py` as [D3](design.md#d3) gives it: the old token forms, each role's figure or `None`, the figure two roles share under `both`, and the line's executor, model and effort. Add cases to `tests/test_eras.py` for each form, `tokens 115k (review 63k, security 52k)` in thousands, a role named with no figure, a line of today's roles, and another event.
  Verify: `uv run pytest tests/test_eras.py -n auto -q` exits `0`.
- [x] 2.4 Add `severities(text)` and `category(value)` to `skills/mflib/eras.py` per [D3](design.md#d3). Add cases to `tests/test_eras.py`: `medium · security (integrity) — why` gives `integrity`, a value with no bracket gives `None`, a text with no `severity` bullet gives an empty list.
  Verify: `uv run pytest tests/test_eras.py -n auto -q` exits `0`.
- [x] 2.5 Add `old_names(change, name)` and `old_change(file)` to `skills/mflib/eras.py`, built from the old names the layout module holds, reading no disk, and say so in the module's docstring. Add cases to `tests/test_eras.py`: the old paths of `conformance.md` and `status_log.md` of a change, the change `0001-x_review.md` belongs to, an empty list for `shadow-conformance.md`, `None` for a file name of no old layout.
  Verify: `uv run pytest tests/test_eras.py -n auto -q` exits `0`.
- [x] 2.6 Change the map's row for `skills/mflib/eras.py` in `docs/modules.md` to the modules it loads now, and run the structure test over it.
  Verify: `uv run pytest tests/test_statuslog.py tests/test_eras.py tests/test_findings.py tests/test_structure.py -n auto -q` exits `0`.

## 3 — The findings

- [x] 3.1 Read site S1 (`skills/mf-review-metrics/scripts/review_metrics.py:152-163`) through `kept.repos` in `settings`, as [D6](design.md#d6) says: a record the module refuses gives one line on standard error and the config's and flags' repositories are read. Add cases to `tests/test_review_metrics.py` for a record that is a link, one with a NUL line and one over its bound; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py -n auto -q` exits `0`.
- [x] 3.2 Re-point the tests of site S1 in `tests/test_kept_pins.py` (`tests/test_kept_pins.py:2279-2312`) at `settings`, keeping their names; the bad-byte test turns as [D6](design.md#d6) says ([D10](design.md#d10)).
  Verify: `uv run pytest tests/test_kept_pins.py -n auto -q` exits `0`.
- [x] 3.3 Read site S5 (`skills/mf-review-metrics/scripts/review_metrics.py:252-261`) through `findings.front`, each value the script reads passed through `findings.unquoted`, and keep the cleaning of control characters. Values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py -n auto -q` exits `0`.
- [x] 3.4 Read site S12 (`skills/mf-review-metrics/scripts/review_metrics.py:366-399`) through `findings.read` and `findings.cards`: a file the module refuses is a gap, a finding is a card with a `Priority` field, and the text outside the counted cards is the lines in no counted card ([D7](design.md#d7), [D8](design.md#d8)). The reader takes the checker's role as a parameter, and hands the readers of sub-task 3.5 each card's lines joined until it lands. Add a case for a findings file that is a folder; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py -n auto -q` exits `0`.
- [x] 3.5 Read the grade, category, verdict, status, refuted lines and blockers of a finding from its card, per [D8](design.md#d8): sites S7 (`skills/mf-review-metrics/scripts/review_metrics.py:274-283`), S8 (`skills/mf-review-metrics/scripts/review_metrics.py:286-301`), S9 (`skills/mf-review-metrics/scripts/review_metrics.py:304-320`) and S11 (`skills/mf-review-metrics/scripts/review_metrics.py:354-363`). The refuted lines are `findings.refuted`'s, else `eras.refuted`'s; the old `severity` bullets and the bracket category come through `eras`; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py tests/test_metric_pins.py -n auto -q` exits `0`.
- [x] 3.6 Read site S25 (`skills/mf-review-metrics/scripts/review_metrics.py:1749-1779`) through `findings.read`: a file the module refuses is a gap and the role has no shadow record, as a missing file gives today. Add a case for a shadow file that is a link; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py -n auto -q` exits `0`.
- [x] 3.7 Take out the patterns of site S3 that read a card (`skills/mf-review-metrics/scripts/review_metrics.py:225-231`, `skills/mf-review-metrics/scripts/review_metrics.py:239`) and the reader of site S1: `_recorded_repos`, `_bullet`, `_PRIORITY`, `_VERDICT`, `_STATUS`, `_SEVERITY`, `_TITLE` and `_split_front` from `skills/mf-review-metrics/scripts/review_metrics.py`, and each helper of sites S4 to S9 and S11 that no caller reads now. Find the readers of each name with `git grep -nw` first, and re-point each one found.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py tests/test_kept_pins.py tests/test_metric_pins.py -n auto -q` exits `0`.
- [x] 3.8 Change the map's row for the script in `docs/modules.md` to the modules it loads at the end of this phase, and take from the lists of `tests/test_structure.py` (`tests/test_structure.py:79-85`) the entries the test's own message says this phase's sites left unspelled ([D11](design.md#d11)). Name each turned value in the build notes.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_findings.py tests/test_review_metric_pins_runs.py tests/test_kept_pins.py tests/test_metric_pins.py tests/test_structure.py -n auto -q` exits `0`.

## 4 — The status log

- [x] 4.1 Read sites S16 (`skills/mf-review-metrics/scripts/review_metrics.py:470-504`), S15 (`skills/mf-review-metrics/scripts/review_metrics.py:441-467`, `skills/mf-review-metrics/scripts/review_metrics.py:75-79`) and S14 (`skills/mf-review-metrics/scripts/review_metrics.py:415-429`, `skills/mf-review-metrics/scripts/review_metrics.py:66-74`) through `statuslog.read`, `statuslog.dated`, `statuslog.verdicts` and `eras.verdicts`: a window comes from the run's date, clocks and days ([D5](design.md#d5)), `default` is no name, a log the module refuses is a gap. `_role_tokens` is still called with a detail by the status log's record; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_status.py -n auto -q` exits `0`.
- [x] 4.2 Read sites S17 (`skills/mf-review-metrics/scripts/review_metrics.py:646-668`) and S13 (`skills/mf-review-metrics/scripts/review_metrics.py:402-412`) through the same reads: the engine, the cap and the cards to debt from the events of every run, a run's seconds from its newest and oldest moments, the tokens from the reader of site S14. Add cases for a status log that is a link and for one with an event of no round; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_status.py -n auto -q` exits `0`.
- [x] 4.3 Read site S23 (`skills/mf-review-metrics/scripts/review_metrics.py:1511-1516`, `skills/mf-review-metrics/scripts/review_metrics.py:1709-1719`) through the same reads: a status log the module refuses gives the round records a missing file gives. Add a case for a status log that is a folder; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_status.py -n auto -q` exits `0`.
- [x] 4.4 Take out `_EVENT`, `_ROUND_EVENT`, `_TWO_ROLES`, `_TAIL`, `_seconds` and `_run_seconds` from `skills/mf-review-metrics/scripts/review_metrics.py`. Find the readers of each name with `git grep -nw` first, and re-point each one found.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_status.py tests/test_statuslog.py tests/test_eras.py -n auto -q` exits `0`.
- [x] 4.5 Change the map's row for the script in `docs/modules.md` to the modules it loads at the end of this phase, and take from the lists of `tests/test_structure.py` the entries the test's own message says this phase's sites left unspelled ([D11](design.md#d11)). Name each turned value in the build notes.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_status.py tests/test_statuslog.py tests/test_eras.py tests/test_structure.py -n auto -q` exits `0`.

## 5 — The run logs

- [ ] 5.1 Read site S19 (`skills/mf-review-metrics/scripts/review_metrics.py:796-824`) through `runlog.logs` and `runlog.events`: a spawn line is an event of the change whose detail is the station's name followed by ` ·` or by nothing, as today, so `converge` counts no checker's spawn; a log whose name is no stamp or that the module refuses is passed by ([D7](design.md#d7)). In `tests/test_review_metrics.py` a fixture run log named by a letter gets a stamp's name where the name is not the test's point ([D10](design.md#d10)); values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py -n auto -q` exits `0`.
- [ ] 5.2 Read site S20 (`skills/mf-review-metrics/scripts/review_metrics.py:827-862`) through `runlog.logs` and `runlog.events`: the log its build log's name stamps is read only when `runlog.logs` lists it, and the phase word stays read by the script. A fixture named by a letter gets a stamp's name as in sub-task 5.1; add a case for a run log that is a folder; values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py -n auto -q` exits `0`.
- [ ] 5.3 Read site S21 (`skills/mf-review-metrics/scripts/review_metrics.py:1408-1434`, `skills/mf-review-metrics/scripts/review_metrics.py:111-112`) through `runlog.logs`, `runlog.events` and `runlog.timed`, with the day rule of [D5](design.md#d5) for the run log; an event's epoch second comes back as a time in UTC by `datetime.fromtimestamp` with `UTC`, so a test that sets `TZ` holds. The direct calls of it in `tests/test_review_metrics.py` are re-pointed at `booked` ([D10](design.md#d10)); values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py -n auto -q` exits `0`.
- [ ] 5.4 Read site S22 (`skills/mf-review-metrics/scripts/review_metrics.py:38-45`, `skills/mf-review-metrics/scripts/review_metrics.py:1661-1706`) through `eras.old_names` and `eras.old_change`; the new file names come from the layout module's path functions, so the script spells no file name of a state file, and the listing of the old findings folder stays the script's. Values that turn follow [D1](design.md#d1). **CORPUS** `review-metrics`
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py tests/test_review_metric_pins_findings.py tests/test_eras.py -n auto -q` exits `0`.
- [ ] 5.5 Take out `_MARK`, `OLD_FILES` and `HALF_DAY` from `skills/mf-review-metrics/scripts/review_metrics.py`. Find the readers of each name with `git grep -nw` first, and re-point each one found.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py -n auto -q` exits `0`.
- [ ] 5.6 Change the map's row for the script in `docs/modules.md` to the modules it loads, and take from the lists of `tests/test_structure.py` the entries the test's own message says this phase's sites left unspelled ([D11](design.md#d11)). Name each turned value in the build notes.
  Verify: `uv run pytest tests/test_review_metrics.py tests/test_review_metric_pins_runs.py tests/test_runlog.py tests/test_eras.py tests/test_structure.py -n auto -q` exits `0`.

## 6 — The record

- [ ] 6.1 Bring `specs/sdd/spec.md` of this change to what the phases built: each sentence the build made untrue is edited, a reading that turned is named.
  Verify: `openspec validate 0165-review-metrics --strict` exits `0`.
- [ ] 6.2 Edit the reader recipe of `docs/recipes.md` to name `statuslog.dated`, `findings.unquoted` and the readers `eras` gains, and the shared-home line of `THREAT_MODEL.md` to say `eras.py` reads `layout.py`'s old names.
  Verify: `uv run pytest tests/test_structure.py tests/test_skills.py -n auto -q` exits `0`.
- [ ] 6.3 Edit the `Accepts` line of `D83` in `docs/decisions.md`: the readers of the script no longer hold entries of the structure test's lists, which now hold only the files it loads.
  Verify: `uv run pytest tests/test_structure.py tests/test_skills.py -n auto -q` exits `0`.
