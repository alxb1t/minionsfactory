# Subjects — tasks

Pin the subjects, build the home and its kind, move each reader, hold the prose, record the decision.

## Progress

- [x] 1 — Pins · moderate
- [x] 2 — The home · moderate
- [x] 3 — The readers · hard
- [ ] 4 — The prose · moderate
- [ ] 5 — The record · moderate

## 1 — Pins

Each pin passes on today's code and spells the subject or trailer as a literal, per [D8](design.md#d8). A test name carries a stem, as its task spells it, so each `Verify:` selects its own tests with `-k`.

- [x] 1.1 Create `tests/test_subject_pins.py` with a docstring and a git fixture. Pin `converge.amended` in `test_s1_amended_takes_the_amend_subject`
  (`docs(0001-todo): amend the change directory`) and `test_s1_amended_refuses_a_second_parent`, `test_s1_amended_refuses_another_subject_and_an_outside_path`.
  Verify: `uv run pytest tests/test_subject_pins.py -k s1 -q` exits `0`.
- [x] 1.2 In the same file pin the conductor's amend readers: `test_conductor_amend_s8_none_off_head` (`_amends` gives none for a halted head that is no ancestor of `HEAD`),
  `test_conductor_amend_s6_refuses_a_second_commit` (`_amend` returns `(None, "", False)` for no commit), `test_conductor_amend_s7_refuses_another_subject` (`_supervised`).
  Verify: `uv run pytest tests/test_subject_pins.py -k conductor_amend -q` exits `0`.
- [x] 1.3 Pin in `test_amend_trailer_readers_hold_the_literals`: `_amended_since_simplify`, `_replanned` with its `Plan-text:` trailer, `gate_check.check_verify`, the plan-edit check of `converge.py` that reads `Plan-text`,
  the text `marks.diagnosis_text` writes, and the trailers `_amend`, `_resettable`, `_supervised` and `_amended_alone` read: `Rescue:`, `Supervisor:` and `Decided-by: supervisor`.
  Verify: `uv run pytest tests/test_subject_pins.py -k amend_trailer -q` exits `0`.
- [x] 1.4 Pin the land subject in `test_land_subject_is_read_by_each_reader`: `_cut_commit`, `_check_cut` at the branch tip, and `Version.lead` of `scripts/metrics/run.py`, each against `docs(0001-todo): land the change directory`.
  Verify: `uv run pytest tests/test_subject_pins.py -k land -q` exits `0`.
- [x] 1.5 Pin in `test_release_subject_is_written_and_read` that `release.py` writes `chore(release): v0.2.0` under `Change: 0001-todo`, `_released` reads it, and `release.py` refuses `chore(release): next`.
  The conductor's `_tag_of`, `_release_merge` and `_release_commits`, and `integrate.py`'s `_holds`, read `chore(release): v0.2.0`.
  Verify: `uv run pytest tests/test_subject_pins.py -k release -q` exits `0`.
- [x] 1.6 Pin in `test_merge_subjects_are_written_and_read` the integrate and stack subjects as `Run.merge_in` writes them, each under `Change: 0001-todo`; in `test_merge_s4_names_head_subject` the check that names HEAD's subject after `: ` and reads HEAD's own when HEAD is no merge;
  in `test_merge_settle_kept_parses_test_fixed` `_settle_kept`'s parse of a merge body's `<path>: test fixed — …` line.
  Verify: `uv run pytest tests/test_subject_pins.py -k merge -q` exits `0`.
- [x] 1.7 Pin in `test_s2_debt_commit_message_and_trailer` the debt commit: its message is exactly `chore(0001-todo): file the debt cards` and its trailer `Change: 0001-todo`.
  Verify: `uv run pytest tests/test_subject_pins.py -k s2 -q` exits `0`.
- [x] 1.8 Pin in `test_s3_note_joins_designs_once` the conductor's `_note`: it joins the designs with `, `, names a design once that several commits carry, and splits the heading on `: `.
  Verify: `uv run pytest tests/test_subject_pins.py -k s3 -q` exits `0`.
- [x] 1.9 Pin `refactor(0001-todo): simplify` in `test_simplify_subject_reset_and_commit` through `_close_gate`'s reset and `_simplify_commit`, and the move subject in `test_simplify_and_move_subjects_are_written` through `_upgrade_commit`.
  Verify: `uv run pytest tests/test_subject_pins.py -k simplify -q` exits `0`.

## 2 — The home

- [x] 2.1 Create `skills/mflib/commits.py`: `def amend(` and the other names of [D1](design.md#d1) and [D3](design.md#d3), each typed and documented; it loads `layout.py` alone.
  Verify: `grep -n -F 'def amend(' skills/mflib/commits.py` prints the definition.
- [x] 2.2 Create `tests/test_commits.py`: each builder's literal at `0001-todo`, `RELEASE` taking `chore(release): v0.2.0` and refusing `chore(release): next` and `chore(release): v0.2.0 and more`, the trailer builders, `DECIDED_BY` and `MOVE`.
  Verify: `uv run pytest tests/test_commits.py -q` exits `0`.
- [x] 2.3 In `skills/mflib/marks.py` build `diagnosis_text`'s amend subject with `commits.amend`, and add `note_text` per [D5](design.md#d5); test it in `tests/test_marks.py`.
  Verify: `uv run pytest tests/test_marks.py -q` exits `0`.
- [x] 2.4 In `skills/mf-ship/scripts/conduct.py` make `_note` build each section with `marks.note_text`, so the `- **The branch:**` bullets leave it; keep its git reads, `NOTE_BOUND` and pointer line.
  Verify: `git grep -c -F -e '- **The branch:**' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 2.5 Create `skills/mf-ship/assets/probe-spec.md` holding the probe's seeded spec byte for byte, its `- **WHEN**` lines included, and make `checker_fixture` read it; add a test to `tests/test_conduct.py` that the fixture's spec equals the file.
  Verify: `git grep -c -F -e '- **WHEN**' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 2.6 In `docs/modules.md` add the row of `skills/mflib/commits.py`, layer `home`, naming `layout.py`, and add `commits.py` to the `marks.py` row.
  Verify: `git grep -n -F 'skills/mflib/commits.py' -- docs/modules.md` prints the row.
- [x] 2.7 In `tests/test_structure.py` add `SUBJECT_HEADS`, `SUBJECT_SITES` as the table of [D6](design.md#d6) and `check_subjects` with its tests; drop the conduct pair from the format kind's listed sites.
  Verify: `uv run pytest tests/test_structure.py -q` exits `0`.

## 3 — The readers

Each task moves one script's sites to the home and drops its pairs from the `SUBJECT_SITES` table of [D6](design.md#d6). A script that gains `import mflib.commits` gains `commits.py` in its row of `docs/modules.md`.

- [x] 3.1 In `scripts/metrics/conformance.py` add the seed line of its depth and `import mflib.commits`; read the amend subject with `commits.amend`, in place of `docs({change}): amend the change directory`, and build the format `trailers:key=Change` with `commits.trailers`.
  Verify: `git grep -c -F -e 'trailers:key=' -e '): amend' -- scripts/metrics/conformance.py` prints nothing.
- [x] 3.2 In `scripts/metrics/run.py` read `Version.lead`'s subject with `commits.land`, in place of the f-string `docs({self.change}): land the change directory`.
  Verify: `git grep -c -F 'docs({self.change}' -- scripts/metrics/run.py` prints nothing.
- [x] 3.3 In `skills/mf-converge/scripts/gate_check.py` read `check_verify`'s subject with `commits.amend`, in place of the f-string `docs({change}): amend the change directory`.
  Verify: `git grep -c -F '): amend' -- skills/mf-converge/scripts/gate_check.py` prints nothing.
- [x] 3.4 In `skills/mf-converge/scripts/converge.py` bind `PLAN_TEXT` to `commits.PLAN_TEXT`; build the format `--format=%(trailers:key=…` with `commits.trailers`; read `amended` with `commits.amend`, in place of `docs({context.change}): amend the change directory`; write the debt commit `chore({context.change}): file the debt cards` and its `Change: {…}` trailer with `commits.debt` and `commits.trailer`.
  Verify: `git grep -c -F -e 'trailers:key=' -e 'Change: {' -e '): amend' -e '): file' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [x] 3.5 In `skills/mf-release/scripts/release.py` bind `RELEASE_SUBJECT` to `commits.RELEASE`, and write the subject `chore(release): `, the progress line and both `Change: {…}` trailers with `commits.release` and `commits.trailer`.
  Verify: `git grep -c -F -e 'chore(release): ' -e 'Change: {' -- skills/mf-release/scripts/release.py` prints nothing.
- [x] 3.6 In `skills/mf-integrate/scripts/integrate.py` bind `RELEASE` to `commits.RELEASE`; add S5 to `tests/test_integrate.py`: a tip that says `chore(release): next` is not held.
  Verify: `uv run pytest tests/test_integrate.py -q` exits `0`.
- [x] 3.7 In `skills/mf-ship/scripts/conduct.py` add `import mflib.commits`; read the land subject in `_check_cut` and `_cut_commit` with `commits.land`, in place of `docs({change}): land the change directory`.
  Verify: `git grep -c -F '): land' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.8 In `conduct.py` read the amend subject in `_replanned`, `_amends`, `_amend`, `_supervised` and `_amended_since_simplify` with `commits.amend`, in place of `docs({change}): amend the change directory`.
  Verify: `git grep -c -F '): amend' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.9 In `conduct.py` bind `RELEASE_SUBJECT` to `commits.RELEASE`; read `_release_merge` against `commits.release(tag)` and `_release_commits` with `RELEASE_SUBJECT`; reword the docstring that quotes `chore(release): <tag>`.
  Add the case to `tests/test_conduct.py` that `_tag_of` reads no tag from `chore(release): next`.
  Verify: `git grep -c -F 'chore(release): ' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.10 In `conduct.py` write the merge subject in `Run.merge_in` with `commits.integrate` and `commits.stack`, its `Change: {…}` trailer with `commits.trailer`, and read the integrate check's subject with `commits.integrate`, in place of `chore(integrate): merge` and `chore(stack): merge`.
  Verify: `git grep -c -F -e 'chore(integrate): merge' -e 'chore(stack): merge' -e 'Change: {' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.11 In `conduct.py` read the simplify subject in `_close_gate` and `_simplify_commit` with `commits.simplify`, in place of `refactor({change}): simplify`; reword the docstring that quotes it.
  Verify: `git grep -c -F '): simplify' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.12 In `conduct.py` build every format `trailers:key=` with `commits.trailers` and its keys: in `_replanned`, `_note`, `_amend`, `_resettable`, `_supervised` and `_amended_alone`; read `Decided-by` against `commits.BY_SUPERVISOR`.
  Verify: `git grep -c -F 'trailers:key=' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.13 In `conduct.py` parse `_settle_kept`'s `: test fixed` line with `commits.TEST_FIXED`.
  Verify: `git grep -c -F ': test fixed' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.14 In `conduct.py` write `_upgrade_commit`'s subject with `commits.MOVE`. Delete `MOVE_SUBJECT` from `skills/mflib/layout.py` and change its import in `tests/test_layout.py`, `tests/test_conduct.py` and `tests/test_upgrade.py`, never the value asserted; the table of `SUBJECT_SITES` is then empty.
  Verify: `git grep -c -F 'MOVE_SUBJECT' -- skills tests` prints nothing.

## 4 — The prose

- [ ] 4.1 In `skills/mf-integrate/SKILL.md` write `Change: <change-id>` where its diagram says `Change: <id>`.
  Verify: `git grep -c -F 'Change: <id>' -- skills/mf-integrate/SKILL.md` prints nothing.
- [ ] 4.2 Create `tests/test_contracts.py` with the table of [D7](design.md#d7): each skill file holds each builder text at its placeholders; a planted prose that differs fails naming the file and the text.
  Verify: `uv run pytest tests/test_contracts.py -q` exits `0`.

## 5 — The record

- [ ] 5.1 In `docs/decisions.md` add `### D97` after D96, and D97 to the index line of its group, *The shape*: commit subjects and trailers live once in `skills/mflib/commits.py`, held to the prose by `tests/test_contracts.py`; it amends D21, D42, D53, D60, D61 and D83.
  Verify: `git grep -n -F '### D97' -- docs/decisions.md` prints the heading.
- [ ] 5.2 Close the entries of D21, D53, D60 and D61 with a note `Fix note (D97):` that the module holds the subject and trailers, D42 with one that a contract held by a test is no phrase scan, and D83 with one for the subjects kind.
  Verify: `git grep -n -F 'Fix note (D97):' -- docs/decisions.md` prints each note.
- [ ] 5.3 In `docs/recipes.md` add the section *A commit subject or trailer*: the files an extension edits, the `commits.py` name, the row of `tests/test_contracts.py`, the kind of `tests/test_structure.py`.
  Verify: `git grep -n -F 'commit subject' -- docs/recipes.md` prints the heading.
