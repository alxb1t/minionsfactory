# Mutate — tasks

The phases that build `mf-mutate`: the operators, the port of the runner, the runner's own features, the settings with the turns, and the record.

## Progress

- [x] 1 — The operators · hard
- [ ] 2 — The port · hard
- [ ] 3 — The runner · hard
- [ ] 4 — The settings and the turns · moderate
- [ ] 5 — The record · moderate

## 1 — The operators

- [x] 1.1 **HALT CHECK** The skill folder is new: `skills/mf-mutate/scripts/operators.py` is no tracked file.
  Verify: `git ls-files --error-unmatch skills/mf-mutate/scripts/operators.py` exits `1`.
- [x] 1.2 Copy the staged prototype to `skills/mf-mutate/scripts/operators.py` and the staged corpus to `tests/data/mutate/corpus.json` with `cp`, per [D2](design.md#d2). No later task touches the corpus.
  Verify: `shasum -a 256 tests/data/mutate/corpus.json` prints `a78cb82432e06d3d8e600bd69f7e24c869eebf9ef9280382311b66e4a84cdefc` and the path.
- [x] 1.3 In `skills/mf-mutate/scripts/operators.py` write the module docstring afresh and bring the file to the gate: annotations, docstrings that pass the docstring check, `ruff` format, strict types. No operator makes another edit ([D4](design.md#d4)).
  Verify: `uv run ruff check skills/mf-mutate/scripts/operators.py` exits `0`; `uv run ruff format --check skills/mf-mutate/scripts/operators.py` exits `0`; `uv run ty check` exits `0`; `uv run --script scripts/docstrings.py` exits `0`.
- [x] 1.4 In `skills/mf-mutate/scripts/operators.py` add the field `line` to `Mut`, `OFF_BY_DEFAULT` and `DEFAULT_OPERATORS`. Make `generate` keep the first mutant of one span and one new text, sort the list, pass over a mutant whose span overlaps a docstring, and raise `ValueError` for a text that `ast.parse` or `tokenize` rejects ([D4](design.md#d4)).
  Verify: `grep -n -e 'DEFAULT_OPERATORS' -e 'OFF_BY_DEFAULT' skills/mf-mutate/scripts/operators.py` prints a line of each.
- [x] 1.5 Create `tests/test_mutate_operators.py`, which loads `operators.py` by `runpy.run_path`, with `test_each_operator_makes_its_edits` (one small text of its own for each name of `operators.OPERATORS`), `test_the_list_is_sorted_and_one_span_holds_one_text`, `test_two_calls_give_the_same_list` and `test_a_text_that_does_not_tokenize_is_refused`, whose text is an unclosed bracket.
  Verify: `uv run pytest tests/test_mutate_operators.py -k "each_operator_makes or list_is_sorted or two_calls or does_not_tokenize" -n auto -q` exits `0`.
- [x] 1.6 Add to `tests/test_mutate_operators.py` `test_module_class_and_multiline_nodes_are_mutated`, `test_a_docstring_is_never_mutated`, which calls `generate` with every operator on a text with a docstring and finds no span that overlaps it, and `test_the_default_set_leaves_the_off_operators_out` ([D4](design.md#d4)).
  Verify: `uv run pytest tests/test_mutate_operators.py -k "module_class_and_multiline or docstring_is_never or default_set_leaves" -n auto -q` exits `0`.
- [x] 1.7 Add `test_the_corpus_reach_holds_its_floors` to `tests/test_mutate_operators.py`, as [D16](design.md#d16) says: read the corpus once, count the pairs and the survivors some operator reaches with every operator and with `operators.DEFAULT_OPERATORS`, and hold them with the floors `FLOOR_PAIRS = 320`, `FLOOR_SURVIVORS = 70`, `FLOOR_DEFAULT_PAIRS = 285` and `FLOOR_DEFAULT_SURVIVORS = 65`, one comment line above them. Where an operator reaches fewer, put the operator right, never the floor.
  Verify: `uv run pytest tests/test_mutate_operators.py -k "corpus_reach" -n auto -q` exits `0`.
- [x] 1.8 Add to `tests/test_mutate_operators.py` `test_the_corpus_file_is_unchanged`, which holds the SHA-256 of [D16](design.md#d16), and `test_operators_takes_no_process_or_file_module`, which parses `operators.py` for the imports and the call `open` that [D16](design.md#d16) names.
  Verify: `uv run pytest tests/test_mutate_operators.py -k "corpus_file_is_unchanged or takes_no_process" -n auto -q` exits `0`.
- [x] 1.9 Add the row for `skills/mf-mutate/scripts/operators.py` to `docs/modules.md`, layer `reader`, its names cell a dash, in path order.
  Verify: `uv run pytest tests/test_mutate_operators.py tests/test_structure.py -n auto -q` exits `0`.

## 2 — The port

- [ ] 2.1 Copy the staged runner to `skills/mf-mutate/scripts/mutate.py` and the staged tests to `tests/test_mutate.py` with `cp`, per [D2](design.md#d2).
  Verify: `grep -n '^def main' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 2.2 In `tests/test_mutate.py` load `mutate.py` and `operators.py` by `runpy.run_path` in place of the import of the origin's module path, make `run` pass `--repo` and `--python` as `sys.executable` in place of `root=`, commit with the helpers of `tests/fake_worker.py`, write the module docstring afresh, and take the origin's marker off every test. Take out `test_each_operator_makes_its_one_edit`, `test_a_line_range_limits_the_sites`, `test_only_a_function_body_is_mutated` and `test_a_statement_over_several_lines_is_left_alone`, which [the table](design.md#tests) maps to the tests that carry them.
  Verify: `uv run pytest tests/test_mutate.py --collect-only -q` exits `0`.
- [ ] 2.3 In `skills/mf-mutate/scripts/mutate.py` set the script header the viewer's script has, the PEP 723 block with `requires-python`, write a module docstring that fits the docstring check, give the parser the program name `mutate.py`, and write the example of `parse_target`'s docstring with a path of the tests' own ([D1](design.md#d1), [D3](design.md#d3)).
  Verify: `grep -n 'requires-python' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 2.4 In `skills/mf-mutate/scripts/mutate.py` load `operators.py` by `runpy.run_path` on its sibling's path, make `Mutant` hold a span, its new text, the operator, its variant and its line, and have `collect` take the list from `generate` with the operators the command line names. A printed line names the operator and its variant ([D4](design.md#d4)).
  Verify: `grep -n 'run_path' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 2.5 Take out of `skills/mf-mutate/scripts/mutate.py` `edit_cmp`, `edit_bool`, `edit_not`, `edit_const`, `edit_arith`, `edit_raise`, `edit_ret` and `edit_call`, `mutate.OPERATORS`, `mutate.py`'s own `is_text`, the walk of the sites and the helpers only they use. Add `test_the_runner_holds_no_operator_of_its_own` to `tests/test_mutate.py`, which parses `mutate.py` alone for the names it defines.
  Verify: `uv run pytest tests/test_mutate.py -k the_runner_holds_no_operator -n auto -q` exits `0`.
- [ ] 2.6 In `skills/mf-mutate/scripts/mutate.py` take out `REPO_ROOT` and the `root` argument of `main`. Add `--repo`, by default the top of the repository the working directory is in, with a refusal outside one, and `--python`, with the refusal that names `--python`, the settings key and the `.venv` path ([D3](design.md#d3), [D6](design.md#d6)).
  Verify: `grep -n -e '--repo' -e '--python' skills/mf-mutate/scripts/mutate.py` prints a line of each.
- [ ] 2.7 In `skills/mf-mutate/scripts/mutate.py` build the test command as [D6](design.md#d6) says and add `CALL_SECONDS`, the one constant every `subprocess.run` takes as its `timeout=`. Add the defaults of [D13](design.md#d13) as constants: no linked folder, `all` of `tests`, `vitest` in `ui`. Make `copy_tree` take the folders to link and `pytest_args` take the interpreter and the settings' `all`, and leave out the origin's `LINKED` and its `--ignore` of a folder.
  Verify: `grep -n 'CALL_SECONDS' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 2.8 In `skills/mf-mutate/scripts/mutate.py` make a target that is a path alone mean the whole file, choose the mutants whose span starts in a target's lines, add `--operators` (a set or `all`, an unknown name refused), apply a span to the decoded bytes with no newline translated, and give `invalid` to a `.py` file that does not parse after the edit ([D4](design.md#d4), [D5](design.md#d5)).
  Verify: `grep -n -e '--operators' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 2.9 In `tests/test_mutate.py` change each test the port turns red: add `test_the_copy_holds_the_tracked_files_and_links_the_named_folders` and `test_all_gives_the_settings_all_by_default_tests` in place of the tests [the table](design.md#tests) names for them, make each other call of `copy_tree`, `pytest_args`, `run_tests` and `runner_args` take the arguments the port gave it, and bring each assert that names a mutant, its operator and variant or the tally's words to what the operators of `operators.py` make on that text.
  Verify: `uv run pytest tests/test_mutate.py -k "links_the_named_folders or all_gives_the_settings_all" -n auto -q` exits `0`.
- [ ] 2.10 Add to `tests/test_mutate.py` `test_a_target_range_picks_the_mutants_its_spans_start_in`, `test_a_path_alone_means_the_whole_file`, `test_operators_names_a_set_or_all`, `test_a_span_is_applied_to_decoded_bytes_and_no_newline_changes`, `test_a_mutant_that_does_not_parse_is_invalid` and `test_a_target_that_does_not_parse_is_refused`, each on a small repository the test builds.
  Verify: `uv run pytest tests/test_mutate.py -k "range_picks or path_alone or operators_names or decoded_bytes or does_not_parse_is_invalid or target_that_does_not_parse" -n auto -q` exits `0`.
- [ ] 2.11 Add to `tests/test_mutate.py` `test_a_missing_interpreter_is_refused_naming_python`, `test_a_run_from_another_folder_takes_repo`, `test_a_child_run_of_the_script_exits_as_a_run_does`, which starts the script with `--repo` and covers its last line, and `test_no_script_names_the_origins_module_path`, which reads both scripts and `tests/test_mutate.py` for the spellings `tools.mutate` and `tools/mutate` and for the prefix `isekai/`.
  Verify: `uv run pytest tests/test_mutate.py -k "missing_interpreter or another_folder or child_run or origins_module_path" -n auto -q` exits `0`.
- [ ] 2.12 Bring `skills/mf-mutate/scripts/mutate.py` and `tests/test_mutate.py` to the gate: annotations, docstrings of three lines at most that open with one sentence, `ruff` format and lint, strict types and the `ast-grep` rules.
  Verify: `uv run ruff check skills/mf-mutate tests/test_mutate.py` exits `0`; `uv run ruff format --check skills/mf-mutate tests/test_mutate.py` exits `0`; `uv run ty check` exits `0`; `uv run --script scripts/docstrings.py` exits `0`; `uv run ast-grep scan` exits `0`.
- [ ] 2.13 Mark each test of `tests/test_mutate.py` that takes over a second, run alone with one process and no coverage, with `slow`.
  Verify: `grep -n 'mark.slow' tests/test_mutate.py` prints a line.
- [ ] 2.14 Add the row for `skills/mf-mutate/scripts/mutate.py` to `docs/modules.md`, layer `reader`, its names cell `operators.py`.
  Verify: `uv run pytest tests/test_mutate.py tests/test_mutate_operators.py tests/test_structure.py -n auto -q -m "not slow"` exits `0`.

## 3 — The runner

- [ ] 3.1 **HALT CHECK** `skills/mflib/layout.py` holds no `mutate_dir` yet.
  Verify: `git grep -c mutate_dir -- skills/mflib/layout.py` exits `1`.
- [ ] 3.2 In `skills/mflib/layout.py` add `mutate_dir()`, which returns `mutate` under `state_dir()`, and make the docstring of `state_dir()` stop calling the folder the viewer's ([D14](design.md#d14)). In `tests/test_layout.py` add the row of `mutate_dir`, and its id, to `test_a_root_follows_its_variable`.
  Verify: `git grep -n -F 'mutate_dir' -- tests/test_layout.py` prints a line; `uv run pytest tests/test_layout.py -n auto -q` exits `0`.
- [ ] 3.3 In `skills/mf-mutate/scripts/mutate.py` add `--commit`: a ref is resolved to a commit in the target, and one that names none refuses; a clone made with no checkout is set to that commit by its full id, detached. With no `--commit` the copy is the tracked files as they stand, and the settings' `linked` folders are linked in ([D8](design.md#d8)).
  Verify: `grep -n -e '--commit' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.4 In `skills/mf-mutate/scripts/mutate.py` add `--workers`, a copy for each worker, and have a signal end every test's process group and clear the copies ([D8](design.md#d8), [D12](design.md#d12)).
  Verify: `grep -n -e '--workers' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.5 In `skills/mf-mutate/scripts/mutate.py` add the seed line `sys.path.insert(0, str(Path(__file__).resolve().parents[2]))` before `import mflib.layout`, and add `--out`, by default a new folder by the moment under `layout.mutate_dir()` and the target's folder name. Write `run.json`, `mutants.jsonl` and `results.tsv`, each line of the last appended whole and synced by one writer under a lock, and print `run.json`'s words first ([D9](design.md#d9)).
  Verify: `grep -n -F 'parents[2]' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.6 In `skills/mf-mutate/scripts/mutate.py` resume from a folder that holds `run.json`, `mutants.jsonl` and `results.tsv`: run only the ids with no line, take the newest line of an id, pass a torn last line, and refuse and name the folder where the list or a value of `run.json` differs, the flags [D9](design.md#d9) allows to differ excepted. The tally and the exit count every line the folder holds.
  Verify: `grep -n 'mutants.jsonl' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.7 In `skills/mf-mutate/scripts/mutate.py` add the verdict `skipped` and `--full`: a line stops at its first survivor, a group goes whole and in order to one worker, and the tally counts `skipped` and says that a line shows one survivor ([D10](design.md#d10), [D12](design.md#d12)). Bring each assert of `tests/test_mutate.py` that names the tally or a survivor's line to those words.
  Verify: `grep -n -e '--full' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.8 In `skills/mf-mutate/scripts/mutate.py` add `--cap` and `DEFAULT_CAP`: the run waits for the tests in flight, starts no more, prints the count left out and the first file and line not reached, and exits `1` with a survivor, else `3` ([D11](design.md#d11)).
  Verify: `grep -n 'DEFAULT_CAP' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.9 In `skills/mf-mutate/scripts/mutate.py` add the canary and `--no-canary` as [D7](design.md#d7) says, and end an `OSError`, a git or npm call past `CALL_SECONDS` and a signal as `mutate: refused: <reason>` with exit `2`, in each form. The replay refuses `--workers`, `--cap` and `--full` and writes `results.tsv` only where `--out` is given ([D3](design.md#d3), [D9](design.md#d9)).
  Verify: `grep -n -e '--no-canary' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 3.10 Add to `tests/test_mutate.py` `test_a_commit_runs_in_a_clone_and_a_ref_that_names_none_refuses`, `test_workers_run_in_a_copy_each`, `test_a_signal_clears_the_copies`, and `test_a_run_with_a_survivor_leaves_the_target_status_empty`.
  Verify: `uv run pytest tests/test_mutate.py -k "runs_in_a_clone or workers_run_in or signal_clears or leaves_the_target_status" -n auto -q` exits `0`.
- [ ] 3.11 Add to `tests/test_mutate.py` an autouse fixture that sets `XDG_STATE_HOME` under the test's temporary folder, so that no test writes the operator's state folder ([D14](design.md#d14)), and `test_the_out_folder_holds_run_json_mutants_and_results`, `test_the_first_line_printed_says_what_run_json_says`, `test_a_resume_runs_only_the_ids_with_no_line`, `test_a_resumed_tally_counts_the_lines_of_earlier_runs`, `test_a_changed_list_or_value_refuses_and_names_the_folder`, `test_a_torn_last_line_is_passed_by` and `test_a_default_out_folder_is_under_the_state_folder`.
  Verify: `uv run pytest tests/test_mutate.py -k "out_folder_holds or first_line_printed or resume_runs_only or resumed_tally or changed_list or torn_last_line or default_out_folder" -n auto -q` exits `0`.
- [ ] 3.12 Add to `tests/test_mutate.py` `test_a_line_stops_at_its_first_survivor`, `test_full_runs_the_skipped`, `test_the_cap_stops_a_run_and_exits_three`, `test_the_canary_refuses_tests_that_do_not_load_the_target`, `test_no_canary_leaves_the_check_out`, `test_a_full_disk_ends_as_a_refusal`, `test_a_git_call_past_its_timeout_ends_as_a_refusal`, `test_the_replay_refuses_the_flags_of_the_lines_form` and `test_the_replay_writes_no_results_without_out`.
  Verify: `uv run pytest tests/test_mutate.py -k "stops_at_its_first_survivor or full_runs_the_skipped or cap_stops_a_run or canary_refuses or no_canary_leaves or full_disk or git_call_past or replay_refuses or replay_writes_no_results" -n auto -q` exits `0`.
- [ ] 3.13 Make the names cell of the row for `skills/mf-mutate/scripts/mutate.py` in `docs/modules.md` hold `layout.py, operators.py`.
  Verify: `uv run pytest tests/test_mutate.py tests/test_mutate_operators.py tests/test_layout.py tests/test_structure.py -n auto -q -m "not slow"` exits `0`.

## 4 — The settings and the turns

- [ ] 4.1 **HALT CHECK** `skills/mflib/layout.py` holds no `mutate_file` yet.
  Verify: `git grep -c mutate_file -- skills/mflib/layout.py` exits `1`.
- [ ] 4.2 In `skills/mflib/layout.py` add `mutate_file()`, which returns `mutate.toml` under `config_dir()` ([D14](design.md#d14)). In `tests/test_layout.py` add its row, and its id, to `test_a_root_follows_its_variable`.
  Verify: `git grep -n -F 'mutate_file' -- tests/test_layout.py` prints a line; `uv run pytest tests/test_layout.py -n auto -q` exits `0`.
- [ ] 4.3 In `skills/mf-mutate/scripts/mutate.py` add `import mflib.statefile` and `BOUND`, and read `mutate.toml` once through `statefile.read_bytes` with `limit=BOUND + 1`, as [D13](design.md#d13) says: the defaults for `FileNotFoundError` alone, a refusal that names the file and the key for each other fault, the rows `[[repo]]` matched by path, and a flag over the row over the default.
  Verify: `grep -n -F 'BOUND + 1' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 4.4 In `skills/mf-mutate/scripts/mutate.py` add `apply_settings`, which gives each flag left unset its value from the row, and take the folder of `vitest` from the settings in place of the constant of phase 2, and `pytest`'s extra arguments, `python`, `linked`, `all`, `workers`, `timeout` and `cap` from the row ([D6](design.md#d6), [D13](design.md#d13)).
  Verify: `grep -n 'apply_settings' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 4.5 In `skills/mf-mutate/scripts/mutate.py` add `--turns <patch>` with `--tests`, as [D15](design.md#d15) says: the copy, a green run, `git apply`, a second run with `--tb=line -rf`, one sorted line for each failing test, and `turns.tsv` under `--out`. It refuses `--workers`, `--cap` and `--full`.
  Verify: `grep -n -e '--turns' skills/mf-mutate/scripts/mutate.py` prints a line.
- [ ] 4.6 Add to `tests/test_mutate.py` a test for each refusal of [D13](design.md#d13), named by its fault and key: `test_a_settings_link_refuses`, `test_a_settings_folder_refuses`, `test_a_settings_file_over_the_bound_refuses`, `test_settings_bytes_that_are_not_utf8_refuse`, `test_settings_that_are_not_toml_refuse`, `test_an_unknown_settings_key_refuses` and `test_a_settings_value_of_the_wrong_kind_refuses`, which sets `workers = "two"` and a boolean.
  Verify: `uv run pytest tests/test_mutate.py -k "settings_link or settings_folder or over_the_bound or not_utf8 or not_toml or unknown_settings_key or wrong_kind" -n auto -q` exits `0`.
- [ ] 4.7 Add to `tests/test_mutate.py` `test_a_missing_settings_file_is_the_defaults`, `test_a_row_for_another_path_is_passed_by`, `test_a_flag_wins_over_the_row_over_the_default` and `test_the_vitest_folder_comes_from_the_settings`.
  Verify: `uv run pytest tests/test_mutate.py -k "missing_settings_file or row_for_another_path or flag_wins or vitest_folder_comes" -n auto -q` exits `0`.
- [ ] 4.8 Add to `tests/test_mutate.py` `test_turns_lists_the_one_test_a_patch_turns`, `test_turns_refuses_a_red_baseline`, `test_turns_refuses_a_patch_that_does_not_apply`, `test_turns_writes_turns_tsv_under_out` and `test_turns_writes_no_file_without_out`.
  Verify: `uv run pytest tests/test_mutate.py -k "turns_lists or turns_refuses or turns_writes" -n auto -q` exits `0`.
- [ ] 4.9 Make the names cell of the row for `skills/mf-mutate/scripts/mutate.py` in `docs/modules.md` hold `layout.py, operators.py, statefile.py`.
  Verify: `uv run pytest tests/test_mutate.py tests/test_mutate_operators.py tests/test_layout.py tests/test_structure.py -n auto -q -m "not slow"` exits `0`.

## 5 — The record

- [ ] 5.1 Create `skills/mf-mutate/SKILL.md` in the shape of `skills/mf-ui/SKILL.md`, as [D18](design.md#d18) says: a `name`, a one-line `description` ending `an operator tool, never part of a run`, the role line, `## Parameters`, `## Run` with the exits, the edits file and `mutants.jsonl` by [D20](design.md#d20)'s words, and `## Report`, which says which operators were off, that a thinned run shows one survivor a line, and that the origin is isekai's runner, naming no path of isekai's.
  Verify: `grep -n 'an operator tool, never part of a run' skills/mf-mutate/SKILL.md` prints a line; `uv run pytest tests/test_skills.py -n auto -q` exits `0`.
- [ ] 5.2 Add a row for `mf-mutate` to the skills table of `README.md`, ending `an operator tool`, and name `mf-mutate` beside the viewer in the `skills/` entry of `AGENTS.md` and in the `skills/` row of `docs/README.md`.
  Verify: `git grep -n -F 'mf-mutate' -- README.md AGENTS.md docs/README.md` prints a line of each file.
- [ ] 5.3 Add to `THREAT_MODEL.md`, after the viewer's paragraph, the paragraph of [D18](design.md#d18) on `mf-mutate`: the tool runs outside the sandbox, writes each mutant only in a scratch copy and its results only in its out folder, no worker starts it, and no station and no gate calls it ([D19](design.md#d19)).
  Verify: `git grep -n -F 'mf-mutate' -- THREAT_MODEL.md` prints a line.
- [ ] 5.4 Add to `docs/decisions.md` the decision after D90, `D91 · mf-mutate is an operator tool that makes mutants by fixed operators`, with its Why, Rejected and Accepts lines as the decisions above it have, and the words that no station and no gate calls it.
  Verify: `git grep -n -F 'D91' -- docs/decisions.md` prints a line; `uv run pytest tests/test_skills.py tests/test_structure.py -n auto -q` exits `0`.
