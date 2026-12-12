# Line fixes — tasks

Each phase closes one halt of the unattended line, with its test and its spec delta, per [D5](design.md#d5).

## Progress

- [x] 1 — the plan check skips the brief · moderate
- [x] 2 — after=none · moderate
- [x] 3 — no Verify runs the gate · moderate
- [x] 4 — the phase line's form · moderate

## 1 — the plan check skips the brief

- [x] 1.1 In `check_names` of `skills/mf-converge/scripts/plan_check.py`, add `or path == f"{folder}/brief.md"` to the `out` test, beside its `tasks.md` case, per [D1](design.md#d1); add no other mention of the file.
  Verify: `grep -c -F 'brief.md' skills/mf-converge/scripts/plan_check.py` prints `1`.
- [x] 1.2 In `tests/test_plan_check.py`, extend `test_a_plan_check_finds_what_the_plan_left`: a `brief.md` naming `_gone` with no word of removal gives `(0, ["plan: clean"])`; a `proposal.md` naming it the same way gives exit 1 naming that line.
  Verify: `uv run pytest tests/test_plan_check.py -n auto -q -k a_plan_check_finds` exits `0`.

## 2 — after=none

- [x] 2.1 In `cut` of `skills/mf-ship/scripts/conduct.py`, set `linked[kind] = [] if named == "none" else named.split(",")` and write the entry's `beside` only when `linked.get("beside")` is non-empty, per [D2](design.md#d2); `none,<id>` stays refused.
  Verify: `grep -c -F 'named == "none"' skills/mf-ship/scripts/conduct.py` prints `1`.
- [x] 2.2 In `tests/test_queue_pins.py`, add `test_cut_reads_none_as_no_link`, marked `slow` and set up as `test_cut_reserves_the_id_then_writes_its_entry_under_the_lock` is: `after=none` and `beside=none` queue an entry with `after` `[]` and no `beside` key; `after=none,<id>` and `beside=none,<id>` raise `Stop` with code 2 and reserve nothing.
  Verify: `uv run pytest tests/test_queue_pins.py -n auto -q -k reads_none` exits `0`.

## 3 — no Verify runs the gate

- [x] 3.1 In `skills/mf-cut-change/scripts/verify_check.py`, add `def runs_gate(shell: list[str]) -> bool`, true when a `make` that starts a command is followed, before the next operator word, by the word `gate`; in `check_command`, add the form `` `make gate` `` to what `breaks` gives, per [D3](design.md#d3). `breaks` stays as it is.
  Verify: `grep -c -F 'def runs_gate' skills/mf-cut-change/scripts/verify_check.py` prints `1`.
- [x] 3.2 In `tests/test_verify_check.py`, add `test_a_check_that_runs_the_gate_breaks_at_the_cut` after `test_a_form_the_close_refuses_breaks_at_the_cut`: `make gate`, `make -j4 gate` and `grep -n x a.md; make gate` break `I19` naming `make gate`; `make check`, `grep -n gate a.md` and `grep -n 'make gate' a.md` do not.
  Verify: `uv run pytest tests/test_verify_check.py -n auto -q -k runs_the_gate` exits `0`.
- [x] 3.3 In the `I19` row of `skills/mf-cut-change/SKILL.md`, after `loop or `cd`,` add `no `make gate`,`, so the row reads `…shell variable, loop or `cd`, no `make gate`, and a search with…`.
  Verify: `grep -c -E 'no .make gate.' skills/mf-cut-change/SKILL.md` prints `1`.
- [x] 3.4 In the `I19` row of `skills/mf-build/SKILL.md`, make the same edit as 3.3: the build's copy stays equal to the cut's.
  Verify: `grep -c -E 'no .make gate.' skills/mf-build/SKILL.md` prints `1`.
- [x] 3.5 In `skills/mf-rescue/SKILL.md`, add to Step 3a item 3 that an edited `Verify:` never runs `make gate`, as the build's close runs the gate; a `Verify:` that did is retargeted at `make check`. Edit no fix-table row.
  Verify: `grep -c -E 'never runs .make gate.' skills/mf-rescue/SKILL.md` prints `1`.
- [x] 3.6 In `skills/mf-supervise/SKILL.md`, after the paragraph that retargets a `Verify:` that cannot pass, add a sentence: a `Verify:` never runs `make gate`; retarget it at `make check`, as the build's close runs the gate.
  Verify: `grep -c -E 'never runs .make gate.' skills/mf-supervise/SKILL.md` prints `1`.

## 4 — the phase line's form

- [x] 4.1 In the `## Phases` block of the brief template in `skills/mf-plan/SKILL.md`, replace `<a small diagram, one line a phase — hard only>` with a line stating the form — a line a phase, `<n>`, two spaces, its title, ` · ` and its rating — and an example line `1  pin the reader · moderate`, per [D4](design.md#d4).
  Verify: `grep -c -E 'n.., two spaces, its title' skills/mf-plan/SKILL.md` prints `1`.
- [x] 4.2 In `tests/test_brief_check.py`, add `test_the_planners_template_shows_a_phase_the_reader_reads` after `test_a_rated_phase_is_ready`: read the lines of `skills/mf-plan/SKILL.md` between `  ## Phases` and `  ## Not in this`; `schema.phases` gives `[("1", "pin the reader", "moderate")]`.
  Verify: `uv run pytest tests/test_brief_check.py -n auto -q -k planners_template` exits `0`.
