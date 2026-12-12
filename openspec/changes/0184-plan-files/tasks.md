# Plan files — tasks

`tasks.md`'s `## Progress` and the proposal's frontmatter, each read and written by one module

## Progress

- [x] 1 — pins · moderate
- [x] 2 — agree · hard
- [x] 3 — the progress module · moderate
- [x] 4 — the proposal module · moderate
- [ ] 5 — the record · moderate

## 1 — pins

- [x] 1.1 Create `tests/test_progress.py` with one `tasks.md` text: ticked, unticked, indented, empty-title, no-rating and `[X]` lines in `## Progress`, a fenced phase-shaped line after it.
  Pin the cut check's `PROGRESS`, `PHASE`, `PERSON_PHASE`, `row_i4`, `row_i14` and `row_a1` on it by literal in `test_the_cut_check_pins_the_progress_list`, per [D8](design.md#d8).
  Verify: `uv run pytest tests/test_progress.py -k the_cut_check_pins_the_progress_list -q` exits `0`.
- [x] 1.2 Pin on the same text, in `test_the_plan_check_converge_and_integrate_pin_the_list`, the `PHASE` and `phases` of `skills/mf-converge/scripts/plan_check.py`,
  the `PROGRESS` of `skills/mf-converge/scripts/converge.py` and the `PROGRESS` of `skills/mf-integrate/scripts/integrate.py`.
  Verify: `uv run pytest tests/test_progress.py -k plan_check_converge_and_integrate_pin_the_list -q` exits `0`.
- [x] 1.3 Pin on the same text, in `test_the_conductor_and_viewer_pin_the_list`, the `PROGRESS`, `_progress`, `_unticked` and `_rating` of `skills/mf-ship/scripts/conduct.py`,
  and the `SUFFIX`, `SUBTASK` and `_count` of `skills/mf-ui/scripts/viewer.py`.
  Verify: `uv run pytest tests/test_progress.py -k conductor_and_viewer_pin_the_list -q` exits `0`.
- [x] 1.4 Pin the phases value of `_derived` in `skills/mf-build/scripts/metrics.py` on the same text, in `test_the_collector_pins_the_phase_count`,
  through a temporary repository as `tests/test_metrics.py` builds one.
  Verify: `uv run pytest tests/test_progress.py -k collector_pins_the_phase_count -q` exits `0`.
- [x] 1.5 Create `tests/test_proposal.py` with proposal texts: bracketed list, bare value, quoted item, `[]`, `debt` with `backlog`, no opening `---`, no closing `---`, indented key.
  Pin the cut check's `frontmatter`, `row_i13` and `row_i17` on them by literal in `test_the_cut_check_pins_the_frontmatter`.
  Verify: `uv run pytest tests/test_proposal.py -k the_cut_check_pins_the_frontmatter -q` exits `0`.
- [x] 1.6 Pin on the same texts, in `test_integrate_conductor_and_release_pin_the_frontmatter`, `_after` and `_dependencies` of `skills/mf-integrate/scripts/integrate.py` and `skills/mf-ship/scripts/conduct.py`,
  and `_proposal` of `skills/mf-release/scripts/release.py` with `findings.listed` as the release calls it.
  Verify: `uv run pytest tests/test_proposal.py -k integrate_conductor_and_release_pin_the_frontmatter -q` exits `0`.
- [x] 1.7 Pin on the same texts, in `test_the_collector_pins_the_version`, `change_version` of `skills/mf-build/scripts/metrics.py`; `_PAID` in `tests/test_metric_pins.py` pins `paid` of `scripts/metrics/run.py`.
  Verify: `uv run pytest tests/test_proposal.py -k collector_pins_the_version -q` exits `0`.
- [x] 1.8 **HALT CHECK** Hold the writers' bytes: `proposal_text` and `tasks_text` of `skills/mf-cut-change/scripts/cut_context.py` are pinned in `tests/test_cut_context.py`, the release's rewrite of `bump:` in `tests/test_release.py`; add no test.
  Verify: `uv run pytest tests/test_cut_context.py tests/test_release.py -k "scaffold or archives_the_change" -q` exits `0`.

## 2 — agree

- [x] 2.1 In `skills/mf-cut-change/scripts/cut_check.py` make `row_i14` read the `## Progress` section alone at column 0, as `row_i4` does, and `row_i4` take no indented line, per [D2](design.md#d2).
  Change the asserts of its pins in `tests/test_progress.py` and the cases of `tests/test_cut_check.py` that turn.
  Verify: `uv run pytest tests/test_progress.py tests/test_cut_check.py -q` exits `0`.
- [x] 2.2 In `skills/mf-converge/scripts/plan_check.py`, `skills/mf-converge/scripts/converge.py` and `skills/mf-integrate/scripts/integrate.py` make each pattern read the section alone, at column 0, with a non-empty title, per [D2](design.md#d2).
  Change the asserts of their pins and the cases of `tests/test_plan_check.py`, `tests/test_converge.py` and `tests/test_integrate.py` that turn.
  Verify: `uv run pytest tests/test_progress.py tests/test_plan_check.py tests/test_integrate.py -q` exits `0`.
- [x] 2.3 In `skills/mf-ship/scripts/conduct.py` and `_derived` of `skills/mf-build/scripts/metrics.py` make the pattern read the section alone, at column 0, with a non-empty title.
  Change the asserts of their pins and the cases of `tests/test_conduct.py` and `tests/test_metrics.py` that turn.
  Verify: `uv run pytest tests/test_progress.py tests/test_metrics.py -q` exits `0`.
- [x] 2.4 In `skills/mf-cut-change/scripts/cut_check.py` make `frontmatter` and `row_i17` strip the backquotes and quotes of an item and read a bare value, per [D3](design.md#d3).
  Change the asserts of the pins of `tests/test_proposal.py` and the cases of `tests/test_cut_check.py` that turn.
  Verify: `uv run pytest tests/test_proposal.py tests/test_cut_check.py -q` exits `0`.
- [x] 2.5 In `skills/mf-integrate/scripts/integrate.py` and `skills/mf-ship/scripts/conduct.py` make `_after` open on `---` at line 1, end at the first stripped `---` line, and read a bare value and quoted items, per [D3](design.md#d3).
  Change the asserts of the pins of `tests/test_proposal.py` and the cases of `tests/test_integrate.py` and `tests/test_conduct.py` that turn.
  Verify: `uv run pytest tests/test_proposal.py tests/test_integrate.py -q` exits `0`.
- [x] 2.6 In `skills/mf-release/scripts/release.py` make `_proposal` read the block as [D3](design.md#d3) says, and `_shipped` and `_cards` read their lists through a helper of the file that keeps a bare value whole.
  Change the asserts of the pins of `tests/test_proposal.py` and the cases of `tests/test_release.py` that turn.
  Verify: `uv run pytest tests/test_proposal.py tests/test_release.py -q` exits `0`.
- [x] 2.7 In `skills/mf-build/scripts/metrics.py` make `change_version` read a block closed by a stripped `---` line and a key stripped; in `scripts/metrics/run.py` make `paid` read the block alone, `[]` and an empty item as empty, `debt` before `backlog` by the key's presence.
  Change the cases of `_PAID` in `tests/test_metric_pins.py` that turn, and the asserts of `tests/test_proposal.py` and `tests/test_metrics.py`.
  Verify: `uv run pytest tests/test_proposal.py tests/test_metric_pins.py tests/test_metrics.py -q` exits `0`.

## 3 — the progress module

- [x] 3.1 Create `skills/mflib/progress.py` with the surface of [D1](design.md#d1), importing the standard library and `line.py` alone.
  Add its own cases to `tests/test_progress.py`: each reading of [D2](design.md#d2), `counts` and `render`.
  Verify: `uv run pytest tests/test_progress.py -q` exits `0`.
- [x] 3.2 Bind `skills/mf-cut-change/scripts/cut_check.py` to `progress.py`: `row_i4`, `row_i14` and `row_a1` read the list, the heading and the person's mark through it.
  Remove the patterns `PROGRESS`, `PHASE` and `PERSON_PHASE`.
  Verify: `git grep -n -E '^(PROGRESS|PHASE|PERSON_PHASE) =' -- skills/mf-cut-change/scripts/cut_check.py` prints nothing.
- [x] 3.3 Bind `skills/mf-converge/scripts/plan_check.py`, `skills/mf-converge/scripts/converge.py` and `skills/mf-integrate/scripts/integrate.py` to `skills/mflib/progress.py`: `phases` of the plan check, `preconditions` of converge and `unready` of integrate read the list through it.
  Remove the pattern `PROGRESS` of converge and of integrate, and `PHASE` of the plan check.
  Verify: `git grep -n -E '^(PROGRESS|PHASE) =' -- skills/mf-converge/scripts/plan_check.py skills/mf-converge/scripts/converge.py skills/mf-integrate/scripts/integrate.py` prints nothing.
- [x] 3.4 Bind `skills/mf-ship/scripts/conduct.py` to `progress.py`: `_progress` returns the phases of the home, `_unticked` the first one unticked; `_built_head`, `stage_of`, `_check_phase` and the build spawn read a phase by field, and the asserts of the pins of `_progress` and `_unticked` take its shape, no other.
  Remove `def _rating` and the pattern `PROGRESS`; the spawn takes the rating with `progress.rating`.
  Verify: `git grep -n -E 'def _rating|^PROGRESS =' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.5 Bind `skills/mf-ui/scripts/viewer.py` to `progress.py` per [D5](design.md#d5): `Reader.phases` reads `tasks.md` at `HEAD` through `_maybe` and `progress.phases`, `_count` calls `progress.counts`; remove `SUFFIX` and `SUBTASK`.
  In `tests/test_structure.py` drop the rows `("viewer.py", "_progress")` and `("viewer.py", "_rating")`; the private-reach list grows by none.
  Verify: `git grep -n -F '("viewer.py", "_progress")' -- tests/test_structure.py` prints nothing.
- [x] 3.6 Bind `_derived` of `skills/mf-build/scripts/metrics.py` and `tasks_text` of `skills/mf-cut-change/scripts/cut_context.py` to `progress.py`:
  `_derived` counts `progress.phases`, and `tasks_text` writes each line with `progress.render`.
  Verify: `uv run pytest tests/test_progress.py tests/test_metrics.py tests/test_cut_context.py -q` exits `0`.
- [x] 3.7 Add `skills/mflib/progress.py` to `docs/modules.md` as a `home` row naming `line.py`, and `progress.py` to the `names` cell of each script bound in 3.2 to 3.6, in order.
  Move each pin of `tests/test_progress.py` that read a removed name to the call the script keeps.
  Verify: `uv run pytest tests/test_structure.py tests/test_progress.py -q` exits `0`.

## 4 — the proposal module

- [x] 4.1 Create `skills/mflib/proposal.py` with the surface of [D1](design.md#d1), importing the standard library alone.
  Add its own cases to `tests/test_proposal.py`: each reading of [D3](design.md#d3), `paid`, `lines` and `versioned`.
  Verify: `uv run pytest tests/test_proposal.py -q` exits `0`.
- [x] 4.2 Bind `skills/mf-cut-change/scripts/cut_check.py` to `proposal.py`: `row_i13` and `row_i17` read through `proposal.front` and `proposal.named`.
  Remove `def frontmatter`.
  Verify: `git grep -n -F 'def frontmatter' -- skills/mf-cut-change/scripts/cut_check.py` prints nothing.
- [x] 4.3 Bind `skills/mf-integrate/scripts/integrate.py` and `skills/mf-ship/scripts/conduct.py` to `proposal.py`: `unready` and `_dependencies` read the ids with `proposal.named`.
  Remove each `def _after(`.
  Verify: `git grep -n -F 'def _after(' -- skills/` prints nothing.
- [x] 4.4 Bind `skills/mf-release/scripts/release.py` to `proposal.py`: `_proposal` and the call in `finish` read through `proposal.front`, `_shipped` through `proposal.items` of the `after` key, `_cards` through `proposal.paid`, and `_archive` writes with `proposal.versioned`.
  Remove the helper that 2.6 added.
  Verify: `uv run pytest tests/test_proposal.py tests/test_release.py -q` exits `0`.
- [x] 4.5 Bind `change_version` of `skills/mf-build/scripts/metrics.py`, `paid` of `scripts/metrics/run.py` and `proposal_text` of `skills/mf-cut-change/scripts/cut_context.py` to `proposal.py`.
  Replace the constant `FRONT_KEYS` with `proposal.KEYS`.
  Verify: `git grep -n -F 'FRONT_KEYS' -- skills/` prints nothing.
- [x] 4.6 Add `skills/mflib/proposal.py` to `docs/modules.md` as a `home` row with `—`, and `proposal.py` to the `names` cell of each script bound in 4.2 to 4.5, in order.
  Move each pin of `tests/test_proposal.py` that read a removed name to the call the script keeps.
  Verify: `uv run pytest tests/test_structure.py tests/test_proposal.py -q` exits `0`.

## 5 — the record

- [ ] 5.1 Add the entry `### D109 ·` to `docs/decisions.md` after D108, in D108's form: the plan files' formats live once, in `skills/mflib/progress.py` and `skills/mflib/proposal.py`, with a Fix note on D83, per [D9](design.md#d9).
  Verify: `git grep -n -F '### D109 ·' -- docs/decisions.md` prints the heading.
- [ ] 5.2 Edit the `home` line of `docs/modules.md` to name both modules.
  Verify: `git grep -n -E 'and .proposal.py.' -- docs/modules.md` prints that line.
- [ ] 5.3 Take the words that read a person's phase line "under `## Progress` or not" out of the `I14` row of `skills/mf-cut-change/SKILL.md` and of `skills/mf-build/SKILL.md`.
  Each row then says a `**HUMAN` line of `## Progress` fails the cut.
  Verify: `git grep -n -E 'Progress. or not' -- skills/mf-cut-change/SKILL.md skills/mf-build/SKILL.md` prints nothing.
- [ ] 5.4 Name each replaced identifier in a `git grep` of `openspec/specs/` and `docs/`; a living requirement that still names one is a MODIFIED block of `specs/sdd/spec.md` of this change, written whole.
  Verify: `openspec validate 0184-plan-files --strict` exits `0`.
- [ ] 5.5 Run the acceptance of the brief: the tests of the files it names pass.
  Verify: `uv run pytest tests/test_progress.py tests/test_proposal.py tests/test_cut_check.py tests/test_plan_check.py tests/test_integrate.py tests/test_metrics.py tests/test_metric_pins.py tests/test_cut_context.py -n auto -q` exits `0`.
- [ ] 5.6 Check that neither new module imports `markdown_it`, nor `yaml`.
  Verify: `git grep -n -E '^(import|from) (markdown_it|yaml)' -- skills/mflib/progress.py skills/mflib/proposal.py` prints nothing.
