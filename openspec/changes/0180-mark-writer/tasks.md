# mark-writer — tasks

Pin today's bytes, build them, write them through one command, point the prose at it, record it.

## Progress

- [ ] 1 — Pins · moderate
- [ ] 2 — Builders · moderate
- [ ] 3 — The command · hard
- [ ] 4 — The prose · moderate
- [ ] 5 — The record · moderate

## 1 — Pins

- [ ] 1.1 **HALT CHECK** The command is not there yet: the plan adds it in phase 3.
  Verify: `uv run --script skills/mf-ship/scripts/conduct.py mark --help` exits `2`.
- [ ] 1.2 Add to `tests/test_marks.py` the cases W1–W3 of [D6](design.md#d6): `test_head_of_reads_the_one_head_line_beside_a_header_line`, `test_stacked_head_refuses_a_word_of_41_hex_digits` and `test_note_lines_counts_a_note_by_bytes`, the last over a byte that is not UTF-8 and `\x0c`.
  Verify: `uv run pytest tests/test_marks.py -k "header_line or 41_hex or counts_a_note_by_bytes" -q` exits `0`.
- [ ] 1.3 Add to `tests/test_marks.py` the cases W4–W6: `test_record_keeps_a_record_without_a_last_newline_apart_from_the_next`, `test_a_record_line_with_trailing_text_is_passed_by` over a commit, a sha and a `cleared` line, and `test_two_commits_each_followed_by_a_sha_line_keep_both_shas`.
  Verify: `uv run pytest tests/test_marks.py -k "without_a_last_newline or trailing_text or keep_both_shas" -q` exits `0`.
- [ ] 1.4 Add to `tests/test_marks.py` the cases W7–W8: `test_append_makes_a_mark_of_mode_0644` and `test_open_notes_append_and_remove_leave_no_descriptor_open`, which counts the open descriptors of the process before and after.
  Verify: `uv run pytest tests/test_marks.py -k "mode_0644 or no_descriptor_open" -q` exits `0`.
- [ ] 1.5 Add to `tests/test_mark_pins.py` the literal pins of `build.halt` and `integrate.red` per [D6](design.md#d6): `test_build_halt_literal_is_read_by_its_reader` over its keys with an evidence of more than 2000 characters, and `test_integrate_red_literal_is_read_by_its_head_reader` over `gate red`, a date line and `head: <sha>`.
  Verify: `uv run pytest tests/test_mark_pins.py -k "build_halt_literal or integrate_red_literal" -q` exits `0`.
- [ ] 1.6 Add to `tests/test_mark_pins.py` `test_cut_halt_literals_are_read_by_the_cutter_halt` over both forms, and `test_the_presence_and_time_marks_are_read_from_a_one_line_literal` over `integrate.settled` and `rescue.md` by `mtime`, `release.held` by `standing` and `release.flag` by `present`.
  Verify: `uv run pytest tests/test_mark_pins.py -k "cut_halt_literals or one_line_literal" -q` exits `0`.

## 2 — Builders

- [ ] 2.1 In `skills/mflib/marks.py` add `_one_line` and the builders `red_text`, `settled_text`, `held_text`, `flag_text`, `cut_doubt_text`, `cut_failed_text`, `rescue_text` and `release_pre_text` as [D3](design.md#d3) tables them, each typed and documented with an `e.g.` line; `halt_text` calls `_one_line` and `diagnosis_text` calls `rescue_text` with `sub-task: none`.
  Verify: `git grep -q -F 'release_pre_text' -- skills/mflib/marks.py` exits `0`.
- [ ] 2.2 Add to `tests/test_marks.py`, beside `test_text_writers_give_each_mark_its_form`, `test_the_agent_mark_builders_give_each_mark_its_literal`: each new builder's bytes at `0001-todo`, and `diagnosis_text` unchanged.
  Verify: `uv run pytest tests/test_marks.py -k "agent_mark_builders" -q` exits `0`.
- [ ] 2.3 In `skills/mf-release/scripts/release.py` write `release.pre` through `mflib.marks.release_pre_text` in `pre`, per [D7](design.md#d7); the f-string `{tag}\nversion` of its write leaves the file; the halts that start `tag: {tag}` stay.
  Verify: `git grep -c -F '{tag}\nversion' -- skills/mf-release/scripts/release.py` prints nothing.
- [ ] 2.4 In `skills/mf-release/scripts/release.py` test `release.flag` through `mflib.marks.present` in `finish` and in `merge`, keeping `flag` for the halt's message; the call `os.path.lexists(flag)` leaves both.
  Verify: `git grep -c -F 'os.path.lexists(flag)' -- skills/mf-release/scripts/release.py` prints nothing.

## 3 — The command

- [ ] 3.1 In `skills/mf-ship/scripts/conduct.py` add `MARK_FORMS`, the table of [D2](design.md#d2) keyed by the `mflib.marks` names, and the subparser `mark` with `change-id`, `name`, `--tree` and the options of the forms, `--keeps` repeatable.
  Verify: `uv run --script skills/mf-ship/scripts/conduct.py mark --help` exits `0`.
- [ ] 3.2 In `conduct.py` add `mark_command`, run from `main`: it refuses per [D5](design.md#d5), reads the head per [D4](design.md#d4), builds the text through the builders of [D3](design.md#d3) and writes it with `mflib.marks.write`, answering `Unwritten` as `mark: fail — <why>`.
  Verify: `uv run --script skills/mf-ship/scripts/conduct.py mark 0001-todo no-such-mark` exits `2`, printing a line that starts `mark: cannot run`.
- [ ] 3.3 Add `tests/test_mark_command.py`, over the helpers `_primary` and `_version` of `tests/test_mark_pins.py`: `test_the_command_writes_each_mark_as_its_builder_builds_it`, parametrized over each name and form of the table and an evidence that starts with `-`, and `test_the_head_comes_from_the_tree_given_or_the_cwd`.
  Verify: `uv run pytest tests/test_mark_command.py -k "writes_each_mark or head_comes_from" -q` exits `0`.
- [ ] 3.4 Add to `tests/test_mark_command.py` `test_the_command_refuses_what_the_table_does_not_name`, parametrized over an unknown name, `build-notes.md`, `integrate.md`, options that are no form, an empty value and a change id that is no `<digits>-<slug>`; each exits 2 and writes nothing.
  Verify: `uv run pytest tests/test_mark_command.py -k "refuses_what_the_table" -q` exits `0`.
- [ ] 3.5 Add to `tests/test_mark_command.py` `test_the_command_fails_a_write_at_a_link` (exit 1), `test_the_command_refuses_the_old_layout` and `test_the_command_cannot_read_a_tree_that_is_no_repository` (exit 2).
  Verify: `uv run pytest tests/test_mark_command.py -k "fails_a_write_at_a_link or the_old_layout or is_no_repository" -q` exits `0`.

## 4 — The prose

- [ ] 4.1 In `skills/mf-build/SKILL.md` replace the write of `build.closing` (Step 3) and the halt block and its lead-in (Stop-conditions) with `conduct.py mark <change-id> build.closing` and `conduct.py mark <change-id> build.halt` and their options, each as `--name=<value>`, resolved as Step 3's `close` is.
  Verify: `git grep -q -F 'conduct.py mark <change-id> build.halt' -- skills/mf-build/SKILL.md` exits `0`.
- [ ] 4.2 In `skills/mf-cut-change/SKILL.md` write the unattended halt through `conduct.py mark <change-id> cut.halt`, in the form `--doubt=<the doubt> --at=<path:line>` or `--failed=<the check>`.
  Verify: `git grep -q -F 'conduct.py mark <change-id> cut.halt' -- skills/mf-cut-change/SKILL.md` exits `0`.
- [ ] 4.3 In `skills/mf-integrate/SKILL.md` write the red gate's mark through `conduct.py mark <change-id> integrate.red --tree=<worktree>`: this station runs in the primary, and the head is the worktree's.
  Verify: `git grep -q -F 'integrate.red --tree=<worktree>' -- skills/mf-integrate/SKILL.md` exits `0`.
- [ ] 4.4 In `skills/mf-release/SKILL.md` write the flag through `conduct.py mark <change-id> release.flag --prose=<the prose>` and the hold through `conduct.py mark <change-id> release.held --reason=<the reason>`.
  Verify: `git grep -q -F 'conduct.py mark <change-id> release.held' -- skills/mf-release/SKILL.md` exits `0`.
- [ ] 4.5 In `skills/mf-rescue/SKILL.md` write the diagnosis through `conduct.py mark <change-id> rescue.md`, its fields as `--name=<value>` options.
  Verify: `git grep -q -F 'conduct.py mark <change-id> rescue.md' -- skills/mf-rescue/SKILL.md` exits `0`.
- [ ] 4.6 In `skills/mf-supervise/SKILL.md` write the settle through `conduct.py mark <change-id> integrate.settled`, one `--keeps=<line>` a note heading.
  Verify: `git grep -q -F 'conduct.py mark <change-id> integrate.settled' -- skills/mf-supervise/SKILL.md` exits `0`.
- [ ] 4.7 In `tests/fake_worker.py` build the text of `build.halt` at both its writes, `cut.halt`, `rescue.md` and `integrate.settled` through `mflib.marks`: the fake runs as a subprocess, so put `skills/` on `sys.path` with `sys.path.insert` at the top and import `mflib.marks` below it. The string `waits on` leaves the file.
  Verify: `git grep -c -F 'waits on' -- tests/fake_worker.py` prints nothing.
- [ ] 4.8 In `tests/test_contracts.py` add `MARKED`, the rows of a skill file and the marks it commands per [D8](design.md#d8), and `check_marked(root, rows)`, which names a file that lacks `conduct.py mark <change-id> <name>` or holds the whole word `write`, in any case, then whitespace, then the mark's path in backticks; add `test_each_skill_file_calls_the_command_for_its_marks`, a planted failing prose and a planted passing one.
  Verify: `uv run pytest tests/test_contracts.py -k "calls_the_command" -q` exits `0`.

## 5 — The record

- [ ] 5.1 In `docs/decisions.md` add the entry `### D102 · ` at the end of the group *The shape*, after D100, and its id to that group's list in the map at the top: the agent-written marks are written by `conduct.py mark` through the builders of `skills/mflib/marks.py`, the readers unchanged; with Why, Accepts, Rejected and Amends as the entry of D100 has them.
  Verify: `git grep -q -F '### D102 · ' -- docs/decisions.md` exits `0`.
- [ ] 5.2 In `docs/decisions.md` close D57 with a `Fix note (D102)` naming the command and the builders.
  Verify: `git grep -q -F 'Fix note (D102)' -- docs/decisions.md` exits `0`.
- [ ] 5.3 In `docs/recipes.md` add the section `## A mark an agent writes`, after *A halt kind*, in the table form of its neighbours: the builder, the `MARK_FORMS` row, the `SKILL.md` call, the `MARKED` row, the pin and the fake.
  Verify: `git grep -q -F '## A mark an agent writes' -- docs/recipes.md` exits `0`.
