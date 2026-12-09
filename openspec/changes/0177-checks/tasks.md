# Checks — tasks

Pin today's tables and the cases of a mutation run, move each checker to one table, hold the prose and the spec to the tables, then record the rule.

## Progress

- [x] 1 — Pin the tables and the cases of the mutation run · moderate
- [x] 2 — Move each checker to one table · hard
- [x] 3 — Hold the prose and the spec to the tables · moderate
- [x] 4 — Record the rule · moderate

## 1 — Pin the tables and the cases of the mutation run

- [x] 1.1 Add `test_the_rows_are_these_ids` and `test_the_judged_rows_are_these_texts` to `tests/test_cut_check.py`: the ids of `cut_check.ROWS`, and the ids and texts of `cut_check.JUDGED`, each as a literal ([D8](design.md#d8)).
  Verify: `uv run pytest tests/test_cut_check.py -k "test_the_rows_are_these_ids or test_the_judged_rows_are_these_texts" -q` exits `0`.
- [x] 1.2 Add `test_the_checks_are_these_names_and_flags` to `tests/test_cut_pre.py`: `(name, unattended_too)` of each entry of `cut_pre.CHECKS`, `agents` to `id`, as a literal list ([D8](design.md#d8)).
  Verify: `uv run pytest tests/test_cut_pre.py -k test_the_checks_are_these_names_and_flags -q` exits `0`.
- [x] 1.3 Add `test_a_v3_failure_is_the_whole_output` to `tests/test_cut_check.py`: a `Verify:` that greps a file its own phase adds halts `V3`, and the output is that halt line with its reason, then the closing halt line, with no detail line, no match line and no judge line (pin T1 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k test_a_v3_failure_is_the_whole_output -q` exits `0`.
- [x] 1.4 Add `test_failures_print_in_the_order_of_the_rows` to `tests/test_cut_check.py`: a change that fails `I2`, `I3` (a fake `openspec` that exits 1) and `A1` prints their halt lines in that order, though `I3` runs first (pin T3 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k test_failures_print_in_the_order_of_the_rows -q` exits `0`.
- [x] 1.5 Add `test_a_halt_line_comes_before_its_stripped_detail_lines` to `tests/test_cut_check.py`: a fake `openspec` that prints `  boom  ` and fails gives the `I3` halt line, then `  boom` right after it (pin T5 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k test_a_halt_line_comes_before_its_stripped_detail_lines -q` exits `0`.
- [x] 1.6 Add `test_matches_print_before_judge_lines_and_p12_before_p13` to `tests/test_cut_check.py`: a change with a search match, a counted line and a paragraph past the sentence limit prints the match, each judge text, the `P12` candidate, then the `P13` candidate (pin T6 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k test_matches_print_before_judge_lines_and_p12_before_p13 -q` exits `0`.
- [x] 1.7 Add `test_the_ready_line_counts_rows_and_judged_ids` to `tests/test_cut_check.py`: a clean change ends on `cut_check: ready — 31 rows met, 10 to judge` (pin T7 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k test_the_ready_line_counts_rows_and_judged_ids -q` exits `0`.
- [x] 1.8 Add `test_an_error_that_is_no_stop_propagates_from_cut_check` and `test_a_change_id_with_trailing_text_is_refused_by_cut_check` to `tests/test_cut_check.py`: a row function set to raise `RuntimeError` reaches the caller of `main`, and `main` given the id with `!` after it prints `cannot check` and returns `2` (pins T2 and T4 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_check.py -k "test_an_error_that_is_no_stop_propagates_from_cut_check or test_a_change_id_with_trailing_text_is_refused_by_cut_check" -q` exits `0`.
- [x] 1.9 Add `test_an_error_that_is_no_stop_propagates_from_cut_pre` and `test_a_change_id_with_trailing_text_is_refused_by_cut_pre` to `tests/test_cut_pre.py`: `default_branch` set to raise `RuntimeError` reaches the caller of `main`, and `main` given the id with `!` after it prints `cannot check` and returns `2` (pins T2 and T4 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_cut_pre.py -k "test_an_error_that_is_no_stop_propagates_from_cut_pre or test_a_change_id_with_trailing_text_is_refused_by_cut_pre" -q` exits `0`.
- [x] 1.10 Add `test_the_plan_checks_lines_are_right_stripped_in_the_evidence` to `tests/test_evidence.py`: `_evidence` over a plan-check output with trailing blanks and an empty line writes a Plan check section with no trailing blank and no empty line (pin T8 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_evidence.py -k test_the_plan_checks_lines_are_right_stripped_in_the_evidence -q` exits `0`.
- [x] 1.11 Add `test_a_stale_claim_mention_inside_the_patch_is_left_out` to `tests/test_evidence.py`: `_evidence` over a patch that touches `docs/guide.md`, with `git grep` printing one line in that file and one in `src/a.py`, writes the `src/a.py` line alone under Stale-claim candidates (pin T9 of [the pins](design.md#the-pins)).
  Verify: `uv run pytest tests/test_evidence.py -k test_a_stale_claim_mention_inside_the_patch_is_left_out -q` exits `0`.

## 2 — Move each checker to one table

- [x] 2.1 Make `ROWS` of `skills/mf-cut-change/scripts/cut_check.py` a list of `Row` below `Row` and `Inputs`, which stand after `Change`, and run `check` and `main` from it ([D1](design.md#d1), [D2](design.md#d2), [D3](design.md#d3)); in `tests/test_cut_check.py` read the ids and the texts its pins hold through the new rows.
  Delete the local list of pairs in `check`, and `JUDGED = {`: the judged texts are rows.
  Verify: `git grep -c -F 'JUDGED = {' -- skills/mf-cut-change/scripts/cut_check.py` prints nothing.
- [x] 2.2 Cite the new design in the module docstring of `skills/mf-cut-change/scripts/cut_check.py`, beside 0106's: `Why: 0106-cut-scripts design D6; 0177-checks design D1.`
  Verify: `grep -c -F '0177-checks design D1' skills/mf-cut-change/scripts/cut_check.py` prints `1`.
- [x] 2.3 Add `test_a_row_added_to_the_table_is_run_sorted_and_counted` to `tests/test_cut_check.py`: with `cut_check.ROWS` set to hold a failing `mechanical` row before `A1`, and `A1` failing, its halt line prints before that of `A1`; with a passing row added to the clean change of `test_a_clean_change_prints_its_judgment_rows`, the ready line reads `32 rows met, 10 to judge`.
  Verify: `uv run pytest tests/test_cut_check.py -k test_a_row_added_to_the_table_is_run_sorted_and_counted -q` exits `0`.
- [x] 2.4 Make `CHECKS` of `skills/mf-cut-change/scripts/cut_pre.py` hold `after` as its last entry, each `call` over one `Run` record, and let `main` read the table alone ([D4](design.md#d4)); in `tests/test_cut_pre.py` add `after` to the literal list its pin holds, and add `test_a_check_added_to_the_table_is_run_and_printed`:
  with `cut_pre.CHECKS` set to hold one more entry that returns a why, `main` prints `cut_pre: halt — extra: boom` after the line of `after` and returns `1`.
  Verify: `uv run pytest tests/test_cut_pre.py -k test_a_check_added_to_the_table_is_run_and_printed -q` exits `0`.
- [x] 2.5 Add `Facts`, `SECTIONS` and `sections` to `skills/mf-converge/scripts/evidence.py`: the producers of [D5](design.md#d5), each calling the function it names there today, `render` as it is; add `test_a_section_added_to_the_table_is_written` to `tests/test_evidence.py`:
  with `evidence.SECTIONS` set to hold one more producer, `evidence.sections` returns its lines under its name, last, and `render` prints the name as a heading.
  Verify: `uv run pytest tests/test_evidence.py -k test_a_section_added_to_the_table_is_written -q` exits `0`.
- [x] 2.6 Build the sections in `_evidence` of `skills/mf-converge/scripts/converge.py` from one `Facts` and `EVIDENCE["sections"]`, with `gate` the lines of `GATE_INTEGRITY["lines"]`, so no `"Gate integrity":` key stands there ([D5](design.md#d5)).
  Verify: `git grep -c -F '"Gate integrity":' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [x] 2.7 Cite the new design in the docstring of `_evidence` in `skills/mf-converge/scripts/converge.py`, beside 0110's: `Why: 0110-gate-hardening design D6; 0177-checks design D5.`
  Verify: `grep -c -F '0177-checks design D5' skills/mf-converge/scripts/converge.py` prints `1`.

## 3 — Hold the prose and the spec to the tables

- [x] 3.1 Add `test_the_skills_row_lists_hold_the_tables_ids` and `test_the_row_list_scan_reports_a_differing_id_and_a_gap` to `tests/test_cut_check.py`: the ids of the mechanical, judged and `V`-row spans of Step 8 of `skills/mf-cut-change/SKILL.md`, read between the anchors of [D6](design.md#d6), equal the table's ids by kind, and a planted text with an id too many and one too few names both ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_cut_check.py -k "test_the_skills_row_lists_hold_the_tables_ids or test_the_row_list_scan_reports_a_differing_id_and_a_gap" -q` exits `0`.
- [x] 3.2 Add `test_the_specs_row_lists_hold_the_tables_ids` and `test_the_spec_scan_reports_a_differing_id_and_a_gap` to `tests/test_cut_check.py`: the ids `openspec/specs/sdd/spec.md` names in its mechanical-steps requirement before `to judgment` and in the titles `Row V<n>` (each title's `V` id alone), and those between `to judgment` and `and a summary line`, equal the table's ids by kind ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_cut_check.py -k "test_the_specs_row_lists_hold_the_tables_ids or test_the_spec_scan_reports_a_differing_id_and_a_gap" -q` exits `0`.
- [x] 3.3 Add `test_the_skills_check_names_hold_the_checks_table` and `test_the_check_name_scan_reports_a_differing_name_and_a_gap` to `tests/test_cut_pre.py`: the names that the first step of `skills/mf-cut-change/SKILL.md` gives after `for each check:` equal the names of `cut_pre.CHECKS`, in order ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_cut_pre.py -k "test_the_skills_check_names_hold_the_checks_table or test_the_check_name_scan_reports_a_differing_name_and_a_gap" -q` exits `0`.
- [x] 3.4 Add `test_the_references_and_the_spec_name_the_evidence_sections` and `test_the_section_scan_reports_a_missing_name_and_a_wrong_count` to `tests/test_evidence.py`: each name of `evidence.SECTIONS` stands in a file of `skills/mf-converge/references/`, case and line breaks folded, and the bold names and the count word that `openspec/specs/sdd/spec.md` gives before the first scenario of its evidence requirement equal the table ([D6](design.md#d6)).
  Verify: `uv run pytest tests/test_evidence.py -k "test_the_references_and_the_spec_name_the_evidence_sections or test_the_section_scan_reports_a_missing_name_and_a_wrong_count" -q` exits `0`.

## 4 — Record the rule

- [x] 4.1 **HALT CHECK** `docs/decisions.md` holds no D98 before this phase adds it: no other version has taken the number.
  Verify: `grep -c -F '### D98 ' docs/decisions.md` prints `0` and exits `1`.
- [x] 4.2 Add `### D98 · A checker's checks are one table in its script` to `docs/decisions.md` after D97, with the text of [D7](design.md#d7).
  Verify: `grep -c -F '### D98 · A checker' docs/decisions.md` prints `1`.
- [x] 4.3 Add a closing line `Fix note (<YYYY-MM-DD>, 0177-checks): <line>` to each of D77, D79 and D89 in `docs/decisions.md`, saying which table now holds the checks that decision names ([D7](design.md#d7)).
  Verify: `grep -c -F ', 0177-checks): ' docs/decisions.md` prints `3`.
- [x] 4.4 Add *A cut check* to `docs/recipes.md`: a table of the files a new cut row or precondition edits, with its row and rules, in the form of the recipes there ([D7](design.md#d7)).
  Verify: `git grep -n -e 'cut check' -- docs/recipes.md` exits `0`.
- [x] 4.5 Add *An evidence section* to `docs/recipes.md` in the same form, and name both recipes in its opening line ([D7](design.md#d7)).
  Verify: `git grep -n -e 'evidence section' -- docs/recipes.md` exits `0`.
