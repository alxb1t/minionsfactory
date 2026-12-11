# Cloud line — tasks

The phases, each green on its own: the log on origin, the reader, the budget, the loop. The decisions are in [design](design.md).

## Progress

- [x] 1 — the log on origin · hard
- [x] 2 — the reader · moderate
- [x] 3 — the budget · hard
- [x] 4 — the loop · moderate
- [x] 5 — the run's tests offline · moderate
- [x] 6 — the lines no test reaches · moderate
- [ ] 7 — the first read · moderate

## 1 — the log on origin

- [x] 1.1 In `skills/mflib/kept.py` add `ship_log(data)` beside `ship_tags` ([D24](design.md#d24)): `log` of `[push]`, false when absent, `Broken` naming `` `log` is not true or false `` for a value that is no boolean. Add `test_ship_log_reads_the_push_table` and `test_ship_log_refuses_a_non_boolean` to `tests/test_kept_pinfiles.py`, in its `ship.toml` section.
  Verify: `uv run pytest tests/test_kept_pinfiles.py -k ship_log -q` exits `0`.
- [x] 1.2 In `skills/mflib/runlog.py` add `PUSHED`, the word `log` at the end of `EVENTS`, and `RunLog.after`, called after `event` appends, outside the lock and never for a held event ([D25](design.md#d25)); a held event reaches it when written. Edit `test_case_a_the_event_list_is_exactly_its_names` in `tests/test_runlog.py` to expect `log`, and add `test_the_after_hook_runs_for_pushed_events_only` and `test_a_held_event_reaches_the_hook_when_written`.
  Verify: `uv run pytest tests/test_runlog.py -k hook -q` exits `0`.
- [x] 1.3 In `skills/mf-ship/scripts/conduct.py` add `_pushes_log()` beside `_pushes_tags`, and read it in `run` as `cap` is read, onto `conductor.log_push`. `Run.__init__` holds `log_push` false and `log_lock`; `Run.ship` sets `self.log.after` to `self.push_log` when `log_push` is true.
  Verify: `git grep -n -F '_pushes_log' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.4 In `skills/mf-ship/scripts/conduct.py` add `LOG_REF`, `LOG_TRIES`, `_fetch_log(primary, url)` and `_log_commit(primary, tip, files)` ([D26](design.md#d26)). `_fetch_log` lists the tip of `LOG_REF` and skips the fetch where `cat-file -e` finds the sha, as `_fetch_tip` does; else it fetches with `_remote` and `keep=True`, and writes no tracking ref and no `FETCH_HEAD`. It returns the sha, none for an absent branch, and raises `Unreachable` where the listing fails ([D38](design.md#d38)). `_log_commit` is modelled on `_upgrade_commit`: `files` maps a path to its text, a `tip` of none means an empty index and no `-p`, and the sha it returns is built and not pushed.
  Verify: `git grep -n -F '_fetch_log' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.5 In `skills/mf-ship/scripts/conduct.py` add `_push_branch(primary, url, files, appends, message)` by [D26](design.md#d26) and [D27](design.md#d27): `files` maps a path to its whole text, `appends` a path to one line added to the text the tip holds there, and a tip that holds the line already is no change. It reads the tip with `_fetch_log`, builds the commit, scans `tip..commit` with `_scan`, pushes with the lease, and tries `LOG_TRIES` times, reading the tip again each time. It returns none after a push, else the line's detail: `held · cause secret` when the `Stop` of `_scan` says it holds a secret, `held · cause scan` for any other `Stop` of `_scan`, `failed · <why>` after the last refusal or an `Unreachable`.
  Verify: `git grep -n -F 'cause scan' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.6 In `skills/mf-ship/scripts/conduct.py` add the method `def push_log(self, who, event)` to `Run` by [D25](design.md#d25) and [D28](design.md#d28): it passes over an event not in `mflib.runlog.PUSHED`, and over every event when `Run.offline` is true or `_read_url` gives none. It takes `log_lock` and no other lock, reads the file after the lock is taken, calls `_push_branch` with `runs/<stamp>.md` and the message `log: <stamp> · <event>`, and writes a detail it returns as the run-log event `log` of `run`. It catches `Stop` and `OSError` into a `failed · <why>` detail and raises nothing.
  Verify: `git grep -n -F 'def push_log' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.7 Add `tests/test_origin_log.py` over a bare origin and a clone, built as the shared-main tests build them, with `_with_origin` of `tests/test_conduct.py`: `test_a_station_end_reaches_origin`, `test_the_first_commit_has_no_parent`, `test_a_refused_push_reads_the_tip_and_tries_again`, `test_a_secret_holds_the_push`, `test_three_refusals_write_a_failed_line`, `test_no_opt_in_pushes_nothing`, `test_a_failed_push_halts_nothing` and `test_a_push_runs_outside_the_guard`. The last drives `Run.halt` and a worker's `finish` line on one thread, with a stand-in for `_push_branch` that records `Run.guard.locked()`, and asserts the record after the call.
  Verify: `uv run pytest tests/test_origin_log.py -n auto -q` exits `0`.
- [x] 1.8 Run the files this phase edits, with the structure rules.
  Verify: `uv run pytest tests/test_kept_pinfiles.py tests/test_runlog.py tests/test_origin_log.py tests/test_structure.py -n auto -q` exits `0`.

## 2 — the reader

- [x] 2.1 **HALT CHECK** `skills/mf-plan/scripts/roadmap.py`, which [0181-autonomous-plan](../0181-autonomous-plan/design.md) built, runs: the reader below calls it.
  Verify: `uv run --script skills/mf-plan/scripts/roadmap.py --help` exits `0`.
- [x] 2.2 In `skills/mf-ship/scripts/conduct.py` add `ROADMAP` beside `BRIEF_CHECK`, the function `line_of(cwd)` by [D31](design.md#d31) and [D32](design.md#d32), the subcommand `line` and its branch in `main`. It stops with exit 2 and `line: cannot run — no origin this repo kept` where `_read_url` gives none, and with exit 2 and `line: cannot run — origin cannot be read: <why>` on an `Unreachable` ([D38](design.md#d38)); else it fetches `mf/log` with `_fetch_log` and origin's default branch with `_fetch_tip`, lists `refs/heads/mf/changes/*` as `_origin_numbers` does, and writes nothing to origin.
  Verify: `uv run --script skills/mf-ship/scripts/conduct.py line --help` exits `0`.
- [x] 2.3 Add `tests/test_line.py` over a bare origin and a clone: `test_line_prints_the_reservations_and_the_log`, `test_line_names_the_closing_line_of_a_finished_run`, `test_line_says_the_run_is_live`, `test_line_with_no_log`, `test_line_prints_the_next_row` and `test_line_without_origin_exits_two`.
  Verify: `uv run pytest tests/test_line.py -n auto -q` exits `0`.
- [x] 2.4 In `docs/modules.md` make the names of the conductor's row read `releases.py, roadmap.py, runlog.py` where they read `releases.py, runlog.py`; `tests/test_structure.py` fails without it.
  Verify: `git grep -n -F 'releases.py, roadmap.py, runlog.py' -- docs/modules.md` prints a line.
- [x] 2.5 In `skills/mf-ship/SKILL.md` add a row for `line` to the commands table, after `wait`: the parts it prints, that it reads `mf/log` and `origin` and writes nothing to them.
  Verify: `git grep -n -F 'mf/log' -- skills/mf-ship/SKILL.md` prints a line.
- [x] 2.6 Run the files this phase edits, the structure rules and the skills' text.
  Verify: `uv run pytest tests/test_line.py tests/test_structure.py tests/test_skills.py -n auto -q` exits `0`.

## 3 — the budget

- [x] 3.1 In `skills/mflib/kept.py` add `ship_budget(data)` beside `ship_log` ([D24](design.md#d24)): `run_usd` of `[budget]`, none when absent, `Broken` for a boolean, a string, a number at or under 0, `nan` and `inf`. Add `test_ship_budget_reads_run_usd` and `test_ship_budget_refuses_a_bad_value` to `tests/test_kept_pinfiles.py`.
  Verify: `uv run pytest tests/test_kept_pinfiles.py -k ship_budget -q` exits `0`.
- [x] 3.2 In `skills/mflib/runlog.py` add `budget` to the end of `CAUSES`, and edit `test_the_cause_list_and_its_suffix` in `tests/test_runlog.py` to expect it.
  Verify: `uv run pytest tests/test_runlog.py -k cause_list -q` exits `0`.
- [x] 3.3 In `tests/fake_worker.py` add the environment variable `FAKE_COST`: a worker that finds it ends its output with the line `{"type": "result", "total_cost_usd": <FAKE_COST>}`.
  Verify: `git grep -n -F 'FAKE_COST' -- tests/fake_worker.py` prints a line.
- [x] 3.4 In `skills/mf-ship/scripts/conduct.py` add `_budget()` beside `_cap`, `cost_of(log)`, the class `Over(Stop)` and `Run.budget` and `Run.spent`, and make `Run.worker` raise `Over` before its spawn line when `spent` has reached `budget`, and add the log's cost after the worker ends, by [D29](design.md#d29) and [D30](design.md#d30). It reads `spent`, sets the first-trip flag and adds a cost under `Run.guard`, and calls `Run.halt` after releasing it. `run` reads `_budget()` as it reads `cap`. Add the anchored row `budget`, pattern `(?:\w+ — )?budget — `, as the first row of `_ANCHORED`, which `cause_of` reads, so that `probe — budget — …` is a `budget` halt.
  Verify: `git grep -n -F 'Over(Stop)' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 3.5 Add `tests/test_budget.py`: `test_cost_of_reads_the_last_result_event`, `test_a_codex_log_costs_nothing`, `test_cause_of_names_a_budget_halt`, `test_a_run_past_the_cap_starts_no_worker`, `test_the_budget_halt_ends_cause_budget` and `test_an_over_in_converge_halts_its_version`, the last three over a whole version with `FAKE_COST` set and `run_usd` under one worker's cost, so that `Over` is the first halt.
  Verify: `uv run pytest tests/test_budget.py -n auto -q` exits `0`.
- [x] 3.6 Run the files this phase edits, with the structure rules.
  Verify: `uv run pytest tests/test_kept_pinfiles.py tests/test_runlog.py tests/test_budget.py tests/test_structure.py -n auto -q` exits `0`.

## 4 — the loop

- [x] 4.1 In `skills/mf-ship/scripts/conduct.py` add `STALL`, the flag `--loop` of `line` and `loop_of(cwd)` by [D33](design.md#d33) and [D34](design.md#d34): its last line is one of `loop: next`, `loop: done`, `loop: wait` and `loop: stalled`, its exit 0 for `next` alone, and a stalled reservation writes `loop · stalled — <NNNN>` to `loop.md` of `mf/log` through `_push_branch` as an append, once, whoever races it ([D37](design.md#d37)). A `mf/log` with no commit that touched `runs/` is no clock, and the loop waits. A detail `_push_branch` returns prints as `loop: not recorded — <detail>` before the last line, and changes neither that line nor the exit.
  Verify: `git grep -n -F 'loop: stalled' -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 4.2 Add to `tests/test_line.py`: `test_loop_next_when_nothing_stands`, `test_loop_done_when_the_roadmap_is_done`, `test_loop_waits_on_a_live_reservation`, `test_loop_waits_when_no_log_stands`, `test_loop_waits_when_no_commit_touched_runs`, `test_loop_stalled_writes_one_line` and `test_loop_stalled_twice_writes_no_second_line`. A test makes a commit old by the committer date it gives `commit-tree`.
  Verify: `uv run pytest tests/test_line.py -k loop -n auto -q` exits `0`.
- [x] 4.3 In `scripts/cloud_setup.py` make `SHIP_TOML` hold `tags = false` and `log = true` under `[push]` and `run_usd = 40` under `[budget]` ([D35](design.md#d35)). Edit the text `tests/test_cloud_setup.py` expects of the file written, and keep `test_a_ship_toml_that_stands_is_kept` as it is.
  Verify: `git grep -n -F 'run_usd = 40' -- scripts/cloud_setup.py` prints a line.
- [x] 4.4 In `README.md`, in *The cloud*: say the `ship.toml` the script writes holds `log` and `run_usd`; add the line's session prompt of [D36](design.md#d36), which runs `conduct.py line --loop`, beside the existing one; say how a person ends a stalled reservation, with `git push origin :refs/heads/mf/changes/<NNNN>`.
  Verify: `git grep -n -F 'line --loop' -- README.md` prints a line.
- [x] 4.5 In `skills/mf-ship/SKILL.md` say in the `run` row that `run` reads `log` under `[push]` and `run_usd` under `[budget]` of `ship.toml` with `tags`, and in the `line` row what `--loop` prints and when it exits 0.
  Verify: `git grep -n -F -e '--loop' -- skills/mf-ship/SKILL.md` prints a line.
- [x] 4.6 In `docs/decisions.md` edit D85 where it lives, the `ship.toml` it writes holding `log` and `run_usd`, and D90, the halt causes holding `budget` and the log reaching origin by D105.
  Verify: `git grep -n -F 'run_usd' -- docs/decisions.md` prints a line.
- [x] 4.7 In `docs/decisions.md` add `### D105`, the run log reaches origin; `### D106`, a run stops at its budget; and `### D107`, the line runs itself, one session a version, after D101, each with *Why*, *Accepts*, *Rejected* and *Amends* (D85 and D90 for D105, D90 for D106, D101 and D97 for D107), and add those ids after D101 to the index line of the page's head.
  Verify: `git grep -n -F '### D107' -- docs/decisions.md` prints a line.
- [x] 4.8 Run the acceptance tests of the run log and the setup script.
  Verify: `uv run pytest tests/test_runlog.py tests/test_cloud_setup.py -n auto -q` exits `0`.
- [x] 4.9 Run the record's tests over the docs and the new tests.
  Verify: `uv run pytest tests/test_skills.py tests/test_structure.py tests/test_guardrails.py tests/test_line.py -n auto -q` exits `0`.

## 5 — the run's tests offline

`test_the_first_commit_has_no_parent` and `test_no_opt_in_pushes_nothing` call `Run.ship`, whose `_sync_scripts` runs the real `uv sync --script` into the test's empty `uv-cache`, with the `UV_` names dropped: it reaches the network, which the gate's sandbox refuses, so the run halts there and passes outside it. `tests/test_budget.py`, `tests/test_halt_pins.py` and the other whole-run files import the fake `uv` of `tests/test_conduct.py` for this.

- [x] 5.1 In `tests/test_origin_log.py` import the fixture `_uv_sync` from `test_conduct`, beside `_sandbox`, with `# noqa: F401  (a fixture)` as `tests/test_budget.py` does; change no test.
  Verify: `git grep -n -F '_uv_sync,' -- tests/test_origin_log.py` prints a line.
- [x] 5.2 Run the file.
  Verify: `uv run pytest tests/test_origin_log.py -n auto -q` exits `0`.

## 6 — the lines no test reaches

The gate's diff coverage of the lines this change adds to `skills/mf-ship/scripts/conduct.py` is 98.6%, and the tests are green: two lines of `_budget` (its `except mflib.kept.Broken` branch and the `Stop` it raises) and the `raise Unreachable` that follows a failed `fetch` in `_fetch_log` are run by no test. `test_s_a_tags_that_is_no_bool_stops` in `tests/test_pinfiles_pins.py` and `test_no_opt_in_pushes_nothing` in `tests/test_origin_log.py` hold the same branch of `_pushes_tags` and `_pushes_log`.

- [x] 6.1 In `tests/test_pinfiles_pins.py`, after `test_s_a_tags_that_is_no_bool_stops`, add `test_s_a_run_usd_that_is_no_positive_number_stops`, parametrized over `"0"`, `"-1"`, `'"2"'` and `"true"` as the value of `run_usd` under `[budget]`, and asserting with `_stopped(conduct, "_budget", f"{path}: `run_usd` is not a number above 0")` as that test does for `_pushes_tags`.
  Verify: `uv run pytest tests/test_pinfiles_pins.py -k run_usd -n auto -q` exits `0`.
- [x] 6.2 In `tests/test_origin_log.py` add `test_a_failed_fetch_of_the_log_is_unreachable` ([D26](design.md#d26), [D38](design.md#d38)): origin's `mf/log` is advanced from a second clone, so the primary does not hold the tip; a stand-in for `_remote` beside `_watch` answers `fetch` with exit 1 and passes every other call on; `_fetch_log` raises `Unreachable`, and the primary's refs and `FETCH_HEAD` are as they were.
  Verify: `uv run pytest tests/test_origin_log.py -k failed_fetch -n auto -q` exits `0`.
- [x] 6.3 Run the two files.
  Verify: `uv run pytest tests/test_pinfiles_pins.py tests/test_origin_log.py -n auto -q` exits `0`.

## 7 — the first read

- [ ] 7.1 Pin first: in `tests/test_line.py` change `test_line_without_origin_exits_two` so a repo with an `origin` no run kept is read: `line` keeps its URLs and prints `reservations:` with no exit 2, and `conduct["_keep_origin"]` is no longer called before it ([D31](design.md#d31)). Add `test_line_with_a_kept_origin_that_differs_exits_two`: after a keep, `origin` repointed to a second bare repo stops `line` with exit 2 and nothing fetched from the second.
  Verify: `uv run pytest tests/test_line.py -n auto -q -k origin` exits `0`.
- [ ] 7.2 In `_read_origin` of `skills/mf-ship/scripts/conduct.py`, where the home folder keeps no `origin` file for the repo, call `_keep_origin(primary)` before `_read_url`; a reason it returns stops with exit 2, `line: cannot run — <why>`. A kept file the URLs differ from keeps its stop. A repo with no `origin` stops as before ([D31](design.md#d31)).
  Verify: `git grep -n -F '_keep_origin(primary)' -- skills/mf-ship/scripts/conduct.py` prints at least two lines.
- [ ] 7.3 In `THREAT_MODEL.md` *Trust boundaries*, where "a first read is a run's alone": a first read is a run's, or `conduct.py line`'s, which keeps `origin`'s URLs as a run's start does before its read; `status`, `check` and `report` still make no remote call for a repo no run kept.
  Verify: `git grep -n -F 'conduct.py line' -- THREAT_MODEL.md` prints a line.
- [ ] 7.4 In `skills/mf-ship/SKILL.md`, the `line` row says a first `line` keeps `origin`'s URLs as a run does.
  Verify: `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [ ] 7.5 Run the tests this phase reaches: the line, the structure rules and the guardrails.
  Verify: `uv run pytest tests/test_line.py tests/test_structure.py tests/test_guardrails.py -n auto -q` exits `0`.
