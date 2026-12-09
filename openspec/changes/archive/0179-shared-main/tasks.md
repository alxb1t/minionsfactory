# Shared main — tasks

The phases: the reservation, its check, the reads of origin, the recovery, the race test with the record, and the tests of the recovery's two uncovered branches. Each phase ends on a green `make check`; the gate runs at the close.

## Progress

- [x] 1 — Reserve · moderate
- [x] 2 — Check · moderate
- [x] 3 — Reads · moderate
- [x] 4 — Recover · moderate
- [x] 5 — Race · moderate
- [x] 6 — Cover · moderate

## 1 — Reserve

- [x] 1.1 In `skills/mf-ship/scripts/conduct.py` add `RESERVE`, `RESERVE_TRIES` and `_origin_numbers`, and make `_next_id` count origin's reservations and the trees of `refs/remotes/origin/<default>` ([D2](design.md#d2)). `_origin_numbers` calls nothing for a repository with no `origin` and none for one no run kept, and stops with `Stop(2, …)` when a kept origin cannot be read.
  Verify: `git grep -n -F "_origin_numbers" -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.2 In `cut` of the same file take the number with `_next_id` and push it with the new `_reserve`, under the queue lock and before the models file, the reservation file and the queue entry are written; a refused reservation takes the next number, at most `RESERVE_TRIES` times ([D2](design.md#d2)). `_reserve` pushes `<sha>:<ref>` with `--porcelain` and `--force-with-lease=<ref>:` through `_remote`, `<sha>` what `refs/remotes/origin/<default>` names, and takes the number only when the porcelain line for `<ref>` flags `*`; a `=` line, the branch already at `<sha>`, is a refusal.
  Verify: `git grep -n -F "force-with-lease=" -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.3 In the same file add `_unreserve`, which lists the branch and, when it stands, ends it with `git push -- <url> :<ref>`. Call it from `Run.push`, after a push of the default branch lands, for each reservation origin lists whose number the pushed tip's `openspec/changes/archive/` holds ([D2](design.md#d2)). A failed push of it is logged as a `sync` event and halts nothing.
  Verify: `git grep -n -F "_unreserve" -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 1.4 In `.github/workflows/ci.yml` change the bare `push:` into `branches-ignore: ['mf/changes/**']` with `tags: ['**']` ([D8](design.md#d8)).
  Verify: `git grep -n "mf/changes/" .github/workflows/ci.yml` prints a line.
- [x] 1.5 Create `tests/test_shared_main.py` with the cases `test_reserve_next_id_counts_origins_branches`, `test_reserve_cut_pushes_a_branch_to_origin`, `test_reserve_refused_takes_the_next_number` (another line's branch at another commit), `test_reserve_same_commit_takes_the_next_number` (another line's branch at the commit this line pushes), `test_reserve_unreadable_origin_stops_cut_with_exit_2`, `test_reserve_no_origin_pushes_nothing` and `test_reserve_unkept_origin_pushes_nothing`, over a bare origin and a clone built as `Start` of `tests/test_local_pins_push.py` builds them.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_reserve` exits `0`.
- [x] 1.6 Add `test_unreserve_release_push_ends_the_branch`, `test_unreserve_start_push_ends_the_branch`, `test_unreserve_unreserved_change_logs_nothing` and `test_unreserve_failed_push_halts_nothing` to `tests/test_shared_main.py`, each driving `Run.push`. Fix each case of `tests/test_queue_pins.py`, `tests/test_conduct.py` and `tests/test_local_pins_run.py` that the new reads of origin turn red, in the file that holds it.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_unreserve` exits `0`.

## 2 — Check

- [x] 2.1 In `skills/mf-cut-change/scripts/cut_pre.py` make `_held` return the names it finds, none equal to the change id it is given, and make `check_id` fail only when another change holds the same number, with the text `the number is held by <name>`, `<name>` the first holder in name order ([D3](design.md#d3)). Say it in the docstrings of `check_id` and `_held`.
  Verify: `git grep -n -F "held by" -- skills/mf-cut-change/scripts/cut_pre.py` prints a line.
- [x] 2.2 In `tests/test_cut_pre.py` edit `test_a_linked_other_reservation_is_listed_by_its_name` to link `0003-queued` and expect `the number is held by 0003-queued`. Rename `_lower_than_a_reservation` to `_same_as_a_reservation`, writing `.minions/cuts/0003-queued`, and add `test_a_lower_number_than_a_reservation_is_free`.
  Verify: `uv run pytest -q tests/test_cut_pre.py` exits `0`.
- [x] 2.3 In `skills/mf-cut-change/SKILL.md` Step 1 change `a number above every open version's` into `a number no other change holds`.
  Verify: `git grep -c "above every" -- skills/mf-cut-change/SKILL.md` prints nothing.

## 3 — Reads

- [x] 3.1 In `skills/mf-ship/scripts/conduct.py` make `_origin_holds` hold by commit: a listed tag line holds only when its sha is this release commit, the default-branch test staying as it is ([D6](design.md#d6)). Add `test_reads_origin_holds_by_commit` to `tests/test_shared_main.py`: another line's tag of the same name does not hold, this commit under a tag holds, this commit on origin's tip holds, an unreadable origin gives None.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_reads_origin_holds` exits `0`.
- [x] 3.2 In the same file factor `_fetch_tip` out of `_fetch_default`, and add `Run.read_origin(change, tree=None)` ([D4](design.md#d4)): it fetches the tip with `_fetch_tip`, then clears the tag `_tag_of(primary, change)` names, when `tree` is given, the tip is no ancestor of its `HEAD` and that tag is on it, and calls `_unpushed` with `first_read=True` and `start=True`, logs the notes as `sync` events, and returns True when local main moved, False when not and None when origin cannot be read, which sets `self.offline`. Add `test_reads_read_origin_moved`, `test_reads_read_origin_unmoved`, `test_reads_read_origin_unreadable` and `test_reads_read_origin_no_origin`.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_reads_read_origin` exits `0`.
- [x] 3.3 In `Run.advance` call `Run.read_origin` at `stage == "release"`, before `released_by(…, "pre", …)`, and go back to `self.stage` when it returns True ([D4](design.md#d4)). Add `test_reads_one_sends_a_moved_main_to_integrate`, and fix each case of `tests/test_mark_pins.py`, `tests/test_local_pins_run.py` and `tests/test_conduct.py` this turns red.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_reads_one` exits `0`.
- [x] 3.4 In `Run.finish_release` run `finish`, then `Run.read_origin(change, tree)`, then `merge` ([D4](design.md#d4)). When that read moved local main, skip `merge` and return None; `Run.advance` reads False as a failed step and None as a lost race, counts it in `Run.races`, and goes back to `self.stage`. Add `test_reads_two_clears_the_tag_first` and `test_reads_two_skips_merge_when_origin_moved`.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_reads_two` exits `0`.

## 4 — Recover

- [x] 4.1 In `skills/mflib/halts.py` add `RACE`, `raced` and `race_limit` ([D7](design.md#d7)), following the recipe *A halt kind* of `docs/recipes.md`. Add `lost the race` to `HALT_WORDS` of `tests/test_structure.py`, and `test_lost_the_race_text_is_held` to `tests/test_halt_pins.py`.
  Verify: `uv run pytest -q tests/test_halt_pins.py -k test_lost_the_race_text` exits `0`.
- [x] 4.2 In `skills/mf-release/scripts/release.py` make `_again` drop a tip whose tag names a commit the default branch holds, and leave that tag ([D6](design.md#d6)). In `_release_tip` of `conduct.py` read that tip as stage `release`. Add `test_anothers_tag_pre_leaves_it` and `test_anothers_tag_tip_reads_release` to `tests/test_shared_main.py`, and fix each case of `tests/test_release.py` and `tests/test_mark_pins.py` this turns red.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_anothers_tag` exits `0`.
- [x] 4.3 In `conduct.py` add `Raced`, `RACES`, `Run.races`, `Run.racing` and `Run.recover` ([D5](design.md#d5)), and call `Run.recover` from `Run.push` only while `Run.racing` names a change, when a push of `refs/heads/<default>` is refused and origin reads. `Run.recover` fetches with `_fetch_tip` and needs origin's tip to be no ancestor of local main. `Run.push_left` fetches with `_fetch_tip` before `_unpushed` while `Run.racing` names a change, and the count of 3.4 halts the version at `RACES` with `halts.race_limit`. `Run.advance` sets `Run.racing` around `push_left`, catches `Raced` and goes back to `self.stage`, and clears `Run.races` for the change at its release.
  Verify: `git grep -n -F "Raced" -- skills/mf-ship/scripts/conduct.py` prints a line.
- [x] 4.4 Add `test_lost_race_resets_one_release`, `test_lost_race_leaves_a_longer_divergence_to_halt`, `test_lost_race_halts_the_version_at_the_limit` and `test_lost_race_at_the_second_read_counts` to `tests/test_shared_main.py`, and fix each case of `tests/test_local_pins_run.py`, `tests/test_local_pins_push.py` and `tests/test_conduct.py` that a refused push turns red, `push_left` stand-ins included.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_lost_race` exits `0`.

## 5 — Race

- [x] 5.1 Add `test_race_two_lines_cut_and_release` to `tests/test_shared_main.py`, marked `slow` ([T1](../../../CODING_STANDARDS.md)): a bare origin and a clone for each line, each line cuts and takes its own number, one line pushes its release first, and the other recovers and releases under the next version.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_race_two_lines` exits `0`.
- [x] 5.2 In `docs/decisions.md` add `### D101 · Any number of lines ship into one main` after D86, and add D101 to the index line at the top ([D1](design.md#d1)). Amend D86, D20, D47 and D100 where they live, each with an *Amends* line in D101.
  Verify: `git grep -n "### D101" -- docs/decisions.md` prints a line.
- [x] 5.3 In `README.md` change the bullet *One line a repository at a time* to the rule of D101. In `THREAT_MODEL.md` add to the paragraph on what the conductor pushes the branches `mf/changes/<NNNN>`, their end, and the reset of the primary's default branch in a lost race.
  Verify: `git grep -n "mf/changes/" -- README.md THREAT_MODEL.md` prints a line.

## 6 — Cover

- [x] 6.1 Add `test_lost_race_refused_release_push_halts_the_run` to `tests/test_shared_main.py`, driving `Run.advance` at `stage == "release"`: origin refuses the push of the default branch and `Run.recover` returns False (origin's tip an ancestor of local main), so `push_left` returns False and `Run.advance` returns None at its check of `pushed` after the release, the run halted and local main unmoved ([D5](design.md#d5)). Touch no code.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_lost_race_refused_release_push` exits `0`.
- [x] 6.2 Add `test_lost_race_recover_with_no_worktree_returns_false` and `test_lost_race_recover_with_unreadable_origin_returns_false` to `tests/test_shared_main.py`, each calling `Run.recover` directly — a change `_worktrees` does not list, and an origin url whose tip `_origin_tip` cannot read — and asserting False, with local main, its tags and `Run.races` unmoved ([D5](design.md#d5)). Touch no code.
  Verify: `uv run pytest -q tests/test_shared_main.py -k test_lost_race_recover_with` exits `0`.
