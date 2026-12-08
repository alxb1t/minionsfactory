# Names — tasks

Pin each list and each survivor, make the home and its rule, break the cycle and take the change id, move the readers, write the record.

## Progress

- [x] 1 — Pin the lists and the survivors · moderate
- [x] 2 — Make the home and its rule · moderate
- [x] 3 — Break the cycle and take the change id · hard
- [ ] 4 — Move the readers to the home · moderate
- [ ] 5 — Write the record · moderate

## 1 — Pin the lists and the survivors

- [x] 1.1 Add `tests/test_list_pins.py` with `test_the_conductor_lists_hold`: `STATIONS`, `HALTS`, `ROLES` and `EXECUTORS` of `skills/mf-ship/scripts/conduct.py` equal today's tuples, read by [D11](design.md#d11).
  Verify: `uv run pytest tests/test_list_pins.py -k conductor_lists -q` exits `0`.
- [x] 1.2 Add `test_the_brief_lists_hold` to `tests/test_list_pins.py`: `BUMPS`, `STATIONS`, `CHECKS`, `PARTS`, `HOSTLESS` and `SKIPPABLE` of `skills/mf-plan/scripts/brief_check.py`, and a models line with the host `claude/` and one with `codex/` pass, one with `other/` fails.
  Verify: `uv run pytest tests/test_list_pins.py -k brief_lists -q` exits `0`.
- [x] 1.3 Add `test_the_metric_lists_hold` to `tests/test_list_pins.py`: `STATIONS`, `CHECKERS`, `STAGES`, `SPENT` and `ROLES` of `scripts/metrics/run.py`, and `CHECKERS`, `STATIONS`, `ROLES` and `CHECKED` of `skills/mf-review-metrics/scripts/review_metrics.py`.
  Verify: `uv run pytest tests/test_list_pins.py -k metric_lists -q` exits `0`.
- [x] 1.4 Add `test_the_reader_lists_hold` to `tests/test_list_pins.py`: `ROLES` and `NEEDS_YOU` of `skills/mf-ui/scripts/viewer.py`, `ROLES` of `converge.py`, `skip_stub.py` and `release.py`, and the blocking grades `overlap.py` counts by.
  Verify: `uv run pytest tests/test_list_pins.py -k reader_lists -q` exits `0`.
- [x] 1.5 Add `test_a_bump_outside_the_pair_is_refused` to `tests/test_list_pins.py`: `next_tag.py` and `release.py` refuse `major`, and the bump row of `cut_check.py` names it.
  Verify: `uv run pytest tests/test_list_pins.py -k outside_the_pair -q` exits `0`.
- [x] 1.6 Add `test_each_change_id_pattern_holds` to `tests/test_list_pins.py`: the `CHANGE_ID` that each script holds, save `gate_check.py`, and that of `skills/mflib/queue.py`, takes `0001-a` and `0001-a-b`, and refuses `a`, `0001-`, `0001-A`, `0001--a` and trailing text.
  Verify: `uv run pytest tests/test_list_pins.py -k change_id_pattern -q` exits `0`.
- [x] 1.7 Add to `tests/test_pin.py` the cases `test_a_remote_call_runs_in_the_scratch_repo`, `test_an_operators_ssh_command_wins` and `test_a_remote_call_takes_the_git_timeout`, and read its ssh options as the literal text.
  Verify: `uv run pytest tests/test_pin.py -k "scratch_repo or operators_ssh or git_timeout" -q` exits `0`.
- [x] 1.8 Add to `tests/test_brief_check.py` the cases `test_write_refuses_a_change_id_with_trailing_text` and `test_a_later_part_is_checked_after_a_skips_error`.
  Verify: `uv run pytest tests/test_brief_check.py -k "trailing_text or later_part" -q` exits `0`.
- [x] 1.9 Add to `tests/test_converge.py` the cases `test_a_pick_of_an_r_and_an_s_id_reads_as_adversarial`, `test_a_changes_requested_file_with_closed_cards_has_no_open_blocker` and `test_a_file_of_nits_alone_has_open_blocking_zero`.
  Verify: `uv run pytest tests/test_converge.py -k "r_and_an_s_id or with_closed_cards or file_of_nits_alone" -q` exits `0`.
- [x] 1.10 Add to `tests/test_cut_check.py` the case `test_row_i13_passes_bump_patch`.
  Verify: `uv run pytest tests/test_cut_check.py -k row_i13_passes -q` exits `0`.
- [x] 1.11 Add to `tests/test_awake.py` the case `test_awake_refuses_a_slug_with_no_number`, with the id `-slug`.
  Verify: `uv run pytest tests/test_awake.py -k no_number -q` exits `0`.
- [x] 1.12 Add to `tests/test_metric_scripts.py` the case `test_a_shadow_conformance_spend_counts_as_a_checkers` for `scripts/metrics/run.py`.
  Verify: `uv run pytest tests/test_metric_scripts.py -k shadow_conformance_spend -q` exits `0`.
- [x] 1.13 Add to `tests/test_review_metrics.py` the cases `test_a_shadow_conformance_worker_is_a_checker`, `test_an_old_era_role_names_its_repeats_executor` and `test_an_earlier_s_id_is_adversarial`.
  Verify: `uv run pytest tests/test_review_metrics.py -k "shadow_conformance_worker or old_era_role or earlier_s_id" -q` exits `0`.
- [x] 1.14 Add to `tests/test_conduct.py` the cases `test_a_foreign_executor_is_refused_on_run_cut_grant_and_agent` and `test_a_foreign_bump_is_refused_on_cut`.
  Verify: `uv run pytest tests/test_conduct.py -k "foreign_executor or foreign_bump" -q` exits `0`.
- [x] 1.15 Add to `tests/test_gate_check.py` the case `test_a_probe_change_passes_the_id_check_today`, which [D8](design.md#d8) flips in the third phase, and 3.14 renames to `test_a_probe_change_is_refused`.
  Verify: `uv run pytest tests/test_gate_check.py -k a_probe_change -q` exits `0`.

## 2 — Make the home and its rule

- [x] 2.1 Create `skills/mflib/line.py` with the tables, patterns and settings of [D1](design.md#d1), each frozen tuple or read-only map with a one-line attribute docstring, and `tests/test_line.py` pinning each by literal, each subset inside its parent and `ROLE_OF` as the inverse of `PREFIXES`.
  Verify: `uv run pytest tests/test_line.py -q` exits `0`.
- [x] 2.2 Add the row of `skills/mflib/line.py` to `docs/modules.md`: layer `home`, names `—`.
  Verify: `git grep -q -e 'skills/mflib/line.py' -- docs/modules.md` exits `0`.
- [x] 2.3 Add `check_lists`, `LIST_SITES` and `test_check_lists_holds_on_the_tree` to `tests/test_structure.py` per [D9](design.md#d9); `LIST_SITES` lists each site the rule finds at this phase.
  Verify: `uv run pytest tests/test_structure.py -k check_lists_holds -q` exits `0`.
- [x] 2.4 Add to `tests/test_structure.py` the cases `test_check_lists_fails_on_a_planted_tuple`, `test_check_lists_fails_on_a_planted_set`, `test_check_lists_passes_a_listed_site`, `test_check_lists_fails_on_a_listed_site_that_is_gone` and `test_check_lists_passes_a_mixed_tuple_and_the_home`.
  Verify: `uv run pytest tests/test_structure.py -k "check_lists_fails or check_lists_passes" -q` exits `0`.

## 3 — Break the cycle and take the change id

- [x] 3.1 **HALT CHECK** `skills/mflib/line.py` holds the remote call's settings the phase reads.
  Verify: `git grep -q -F 'GIT_TIMEOUT' -- skills/mflib/line.py` exits `0`.
- [x] 3.2 Add `def scratch() -> tempfile.TemporaryDirectory[str]` to `skills/mflib/layout.py`, the body of the conductor's `_scratch`, which reads `scratch_parent` and `SCRATCH_PREFIX`.
  Verify: `git grep -q -F 'def scratch(' -- skills/mflib/layout.py` exits `0`.
- [x] 3.3 Add `test_scratch_is_a_folder_in_the_home_folder` and `test_scratch_falls_back_to_the_temp_folder` to `tests/test_layout.py`.
  Verify: `uv run pytest tests/test_layout.py -k "scratch_is or scratch_falls" -q` exits `0`.
- [x] 3.4 In `skills/mf-ship/scripts/conduct.py` bind `GIT_TIMEOUT` and `SSH_COMMAND` to `mflib.line`, call `mflib.layout.scratch()` at each call of `_scratch`, and strip `_scratch` ([D4](design.md#d4)).
  Verify: `git grep -n -w -F '_scratch' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.5 In `tests/test_conduct.py` call `mflib.layout.scratch()` where the lines read `conduct["_scratch"]()`, and change no assert.
  Verify: `git grep -n -F 'conduct["_scratch"]' -- tests/test_conduct.py` prints nothing.
- [x] 3.6 In `skills/mf-ship/scripts/pin.py` strip `CONDUCT`, `_conduct` and the imports they alone use; `_scratch` yields from `mflib.layout.scratch()` and `_remote` reads `mflib.line`.
  Verify: `git grep -n -e "_conduct()" -- skills/mf-ship/scripts/pin.py` prints nothing.
- [x] 3.7 In `tests/test_structure.py` list `CYCLE_FILES` as `brief_check.py` and `conduct.py`, and strip `"pin.py"` and its pair from `PRIVATE_REACH`.
  Verify: `git grep -n -F '"pin.py"' -- tests/test_structure.py` prints nothing.
- [x] 3.8 In `skills/mf-plan/scripts/brief_check.py` bind `SLUG` and `CHANGE_ID` at module level and read `GIT_TIMEOUT`, each from `mflib.line`; the dependency table's names stay on the conductor's namespace.
  Verify: `git grep -n -E 'conduct\["(CHANGE_ID|SLUG|GIT_TIMEOUT)"\]' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [x] 3.9 In `skills/mflib/queue.py` bind `CHANGE_ID` to `line.CHANGE_ID`, in place of the `CHANGE_ID = re.compile` line, with `line` among its imports and no import left unused; this pays the card `0156·S1`.
  Verify: `git grep -n -F 'CHANGE_ID = re.compile' -- skills/mflib/queue.py` prints nothing.
- [x] 3.10 In `skills/mf-cut-change/scripts/awake.py`, `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-cut-change/scripts/cut_pre.py` bind `CHANGE_ID` to `mflib.line.CHANGE_ID`, in place of the `CHANGE_ID = re.compile` line, and leave no import unused.
  Verify: `git grep -n -F 'CHANGE_ID = re.compile' -- skills/mf-cut-change/scripts` prints nothing.
- [x] 3.11 In `skills/mf-integrate/scripts/integrate.py` and `skills/mf-release/scripts/release.py` bind `CHANGE_ID` to `mflib.line.CHANGE_ID`, in place of the `CHANGE_ID = re.compile` line, and leave no import unused.
  Verify: `git grep -n -F 'CHANGE_ID = re.compile' -- skills/mf-integrate skills/mf-release` prints nothing.
- [x] 3.12 In `skills/mf-ship/scripts/conduct.py` bind `SLUG` and `CHANGE_ID` to `mflib.line`, in place of the `CHANGE_ID = re.compile` line, and leave no import unused.
  Verify: `git grep -n -F 'CHANGE_ID = re.compile' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.13 In `skills/mf-converge/scripts/gate_check.py` bind `CHANGE_ID` to `mflib.line.CHANGE_ID`, in place of the `CHANGE_ID = re.compile` line, and leave no import unused: the fix of [D8](design.md#d8).
  Verify: `git grep -n -F 'CHANGE_ID = re.compile' -- skills/mf-converge/scripts/gate_check.py` prints nothing.
- [x] 3.14 In `tests/test_gate_check.py` flip the case of 1.15 to `test_a_probe_change_is_refused`: exit 2 and `--change: not a change id: probe`.
  Verify: `uv run pytest tests/test_gate_check.py -k probe_change_is_refused -q` exits `0`.
- [x] 3.15 Add `test_each_change_id_is_the_homes` to `tests/test_list_pins.py`: the `CHANGE_ID` that each script holds and that of `skills/mflib/queue.py` is `mflib.line.CHANGE_ID`, the same object.
  Verify: `uv run pytest tests/test_list_pins.py -k change_id_is_the_homes -q` exits `0`.
- [x] 3.16 In `docs/modules.md` add `line.py` to the names cell of each script this phase binds to the home, and strip `conduct.py` from the cell of `pin.py`.
  Verify: `uv run pytest tests/test_structure.py -k check_map -q` exits `0`.

## 4 — Move the readers to the home

- [ ] 4.1 **HALT CHECK** `skills/mflib/line.py` holds the subsets the phase binds.
  Verify: `git grep -q -F 'CONDUCTOR_STATIONS' -- skills/mflib/line.py` exits `0`.
- [ ] 4.2 Add `def split_host(word)` to `skills/mflib/modelsfile.py` per [D5](design.md#d5), and call it in `text`.
  Verify: `git grep -q -F 'def split_host(' -- skills/mflib/modelsfile.py` exits `0`.
- [ ] 4.3 Add `test_split_host_reads_a_host_and_a_model` and `test_split_host_reads_a_bare_model` to `tests/test_modelsfile.py`.
  Verify: `uv run pytest tests/test_modelsfile.py -k split_host -q` exits `0`.
- [ ] 4.4 Add `CLEAN` and `CHANGES_REQUESTED` to `skills/mflib/findings.py`, bound from `VERDICTS` ([D7](design.md#d7)).
  Verify: `git grep -q -F 'CHANGES_REQUESTED' -- skills/mflib/findings.py` exits `0`.
- [ ] 4.5 In `skills/mf-plan/scripts/brief_check.py` add bindings of `BUMPS`, `STATIONS`, `CHECKS`, `EXECUTORS` and `ROLES` to the home, read `EXECUTORS` for the host check in place of `HOSTS`, split a word by `split_host`, and build `SKIPPABLE` from `ROLES` ([D10](design.md#d10)).
  Verify: `git grep -n -w -e 'HOSTS' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [ ] 4.6 In `skills/mf-ship/scripts/conduct.py` bind `STATIONS`, `HALTS`, `ROLES` and `EXECUTORS` to the home, in place of the `EXECUTORS = ("claude", "codex")` literal and its kin ([D3](design.md#d3)).
  Verify: `git grep -n -F 'EXECUTORS = ("claude"' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.7 In `skills/mf-ship/scripts/conduct.py` read `mflib.line.EXECUTORS` as each `choices=("claude", "codex")`.
  Verify: `git grep -n -F 'choices=("claude", "codex")' -- skills` prints nothing.
- [ ] 4.8 In `skills/mf-ship/scripts/conduct.py` read `mflib.line.BUMPS` as the bump's `choices=("minor", "patch")`.
  Verify: `git grep -n -F 'choices=("minor", "patch")' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.9 In `skills/mf-ship/scripts/conduct.py` read the rating of a phase from `mflib.line.RATINGS`, in place of `endswith(" · moderate")`.
  Verify: `git grep -n -F 'endswith(" · moderate")' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.10 In `skills/mf-converge/scripts/converge.py` and `skills/mf-converge/scripts/skip_stub.py` bind `ROLES` to the home, read `mflib.findings.CHANGES_REQUESTED` for `"changes-requested"`, and name a pick's role by `mflib.line.ROLE_OF` ([D6](design.md#d6)).
  Verify: `git grep -n -F '"changes-requested"' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [ ] 4.11 In `skills/mf-converge/scripts/overlap.py` iterate `mflib.findings.BLOCKS.items()` where its loop reads `ROLES.items()`; its own `ROLES` goes.
  Verify: `git grep -n -w -e 'ROLES' -- skills/mf-converge/scripts/overlap.py` prints nothing.
- [ ] 4.12 In `skills/mf-release/scripts/release.py` and `skills/mf-release/scripts/next_tag.py` read `ROLES` and the `"minor", "patch"` pair from the home; `next_tag.py` adds the seed line of its folder, the `Path` import the seed needs, and `import mflib.line`.
  Verify: `git grep -n -F '"minor", "patch"' -- skills/mf-release` prints nothing.
- [ ] 4.13 In `skills/mf-cut-change/scripts/cut_check.py` and `skills/mf-cut-change/scripts/cut_context.py` read the `"minor", "patch"` pair and the ratings from the home.
  Verify: `git grep -n -F '"minor", "patch"' -- skills/mf-cut-change` prints nothing.
- [ ] 4.14 In `skills/mf-integrate/scripts/integrate.py` read the `"conformance", "adversarial"` roles of its card loop from `mflib.line.ROLES`.
  Verify: `git grep -n -F '"conformance", "adversarial"' -- skills/mf-integrate` prints nothing.
- [ ] 4.15 In `skills/mf-review-metrics/scripts/review_metrics.py` bind `CHECKERS` to `mflib.line.MAILBOX_CHECKERS` and `ROLES` to the home, bind `STATIONS` as `(*mflib.line.STATIONS, *CHECKERS)`, build `CHECKED` from `findings.BLOCKS`, `eras.ROLES` and `PREFIXES`, and add a read of `ROLE_OF` for the `startswith("S")` test.
  Verify: `git grep -n -F 'startswith("S")' -- skills/mf-review-metrics/scripts/review_metrics.py` prints nothing.
- [ ] 4.16 In `skills/mf-review-metrics/scripts/review_metrics.py` read the blocking grades from `mflib.findings.BLOCKS` where the shadow counts read `tools["ROLES"][role]` from the `overlap.py` namespace.
  Verify: `git grep -n -F 'tools["ROLES"]' -- skills/mf-review-metrics/scripts/review_metrics.py` prints nothing.
- [ ] 4.17 In `scripts/metrics/run.py` bind `STATIONS` to `METRIC_STATIONS`, `CHECKERS` to `MAILBOX_CHECKERS` and `ROLES` to the home, and add a read of `CONDUCTOR_STATIONS` for the loop over `"build", "converge", "integrate", "release"`.
  Verify: `git grep -n -F '"build", "converge", "integrate", "release"' -- scripts/metrics/run.py` prints nothing.
- [ ] 4.18 In `skills/mf-ui/scripts/viewer.py` add bindings of `ROLES` and `NEEDS_YOU` to the home, in place of `NEEDS_YOU = (`, and build `SUFFIX` from `RATINGS`.
  Verify: `git grep -n -F 'NEEDS_YOU = (' -- skills/mf-ui/scripts/viewer.py` prints nothing.
- [ ] 4.19 In `tests/test_structure.py` take from `LIST_SITES`, the list of the second phase, each site the readers no longer hold; add no site, and a site that stays keeps its reason.
  Verify: `uv run pytest tests/test_structure.py -k check_lists -q` exits `0`.
- [ ] 4.20 In `docs/modules.md` add `line.py` to the names cell of each script this phase binds to the home, `next_tag.py` among them.
  Verify: `uv run pytest tests/test_structure.py -k check_map -q` exits `0`.
- [ ] 4.21 Hold the role pair once: no script but the home spells `("conformance", "adversarial")`.
  Verify: `git grep -l -F '("conformance", "adversarial")' -- skills scripts` prints `skills/mflib/line.py`.
- [ ] 4.22 In `skills/mf-plan/scripts/brief_check.py` read the pair test of `skipped` from `mflib.line.ROLES`, where the set literal `{"conformance"` stands.
  Verify: `git grep -n -F '{"conformance"' -- skills/mf-plan/scripts/brief_check.py` prints nothing.

## 5 — Write the record

- [ ] 5.1 In `docs/decisions.md` add `### D96` after D83, as [D12](design.md#d12) words it, and add the lists kind to D83's rules and the line to its `Amends`.
  Verify: `git grep -q -F '### D96' -- docs/decisions.md` exits `0`.
- [ ] 5.2 In `docs/recipes.md` add `## A new converge role`: the role in `ROLES`, its prefix in `PREFIXES` and its blocking grades in `findings.BLOCKS`, each of `skills/mflib/line.py`.
  Verify: `git grep -q -F '## A new converge role' -- docs/recipes.md` exits `0`.
- [ ] 5.3 In `docs/recipes.md` make the station recipe edit `skills/mflib/line.py` for the station's name and subset, and the executor recipe edit `EXECUTORS` there; the `HOSTS` row of `brief_check.py` goes.
  Verify: `git grep -n -w -e 'HOSTS' -- docs/recipes.md` prints nothing.
- [ ] 5.4 In `docs/modules.md` say in the `home` layer's line that it holds the line's own words.
  Verify: `git grep -q -F "own words" -- docs/modules.md` exits `0`.
- [ ] 5.5 Run the acceptance tests of the brief over the finished tree.
  Verify: `uv run pytest tests/test_structure.py tests/test_line.py tests/test_queue.py -n auto -q` exits `0`.
