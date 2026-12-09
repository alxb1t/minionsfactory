# Halts — tasks

Pin the halts, build the home and its kind, move each producer and consumer, record the decision.

## Progress

- [x] 1 — Pins · moderate
- [ ] 2 — The home · moderate
- [ ] 3 — The producers · hard
- [ ] 4 — The consumers · hard
- [ ] 5 — The record · moderate

## 1 — Pins

Each pin passes on today's code and spells the halt as a literal, per [D5](design.md#d5). A test name carries a stem, as its task spells it, so each `Verify:` selects its own tests with `-k`. A pin that starts the conductor's `Run` and passes 1 s carries the `slow` marker: its `Verify:` runs it, `make check` skips it and `make gate` runs it.

- [x] 1.1 Create `tests/test_halt_pins.py` with a docstring. Pin the cap texts of `converge.cap` (`cap reached, R1, R2 open · security R2 · pickup R3`) and `converge.fix` (`cap reached — the gate is red, exit 1 after one more fix pass`) in `test_cap_producers_hold_their_text`.
  Verify: `uv run pytest tests/test_halt_pins.py -k cap_producers -q` exits `0`.
- [x] 1.2 Pin in `test_amend_producers_hold_their_text` the texts of `converge.fix` (`amend needed — R1`), `converge.planned` (`amend needed — plan check: 1.1`) and `converge.amends` (`amend needed — R2`).
  Verify: `uv run pytest tests/test_halt_pins.py -k amend_producers -q` exits `0`.
- [x] 1.3 Pin in `test_verify_producers_hold_their_text` the text of `converge.gated` (`verify: halt — 1.1, 1.2`), the text `gate_check.check_verify` stops with, which opens `verify: halt — a`, and the line `verify_check.main` prints (`verify: halt — I19: 1.1`).
  Verify: `uv run pytest tests/test_halt_pins.py -k verify_producers -q` exits `0`.
- [x] 1.4 Pin in `test_release_producers_hold_their_text` the lines `release._again` returns (`release: resume — v0.2.0`, `release: drop — v0.2.0 and its commit`), and in `test_cut_producers_hold_their_text` the lines `cut_check.main` prints (`cut_check: halt — <row> — <why>`, `cut_check: halt — 1 rows failed`).
  Verify: `uv run pytest tests/test_halt_pins.py -k "release_producers or cut_producers" -q` exits `0`.
- [x] 1.5 Pin in `test_limit_producers_hold_their_text` the conductor's limit texts: `usage_limit` on a Codex `turn.failed` and on a 429 `result` (` · stopped by a usage limit · resets <time>`), the shadow checker's stop in `Run.checker` (` · stopped by a usage limit`) and `Run.fix`'s `codex usage limit — the fixer · resets <when>`.
  Verify: `uv run pytest tests/test_halt_pins.py -k limit_producers -q` exits `0`.
- [x] 1.6 Pin in `test_conflict_producers_hold_their_text` the reasons of `stage_of` (`semantic conflict: <note>.md`) and `_check_integrate` (`integrate halted — semantic conflict, see <note>.md`), and in `test_replan_producer_holds_its_text` the line `Run.advance` logs after a refused grant (`re-plan: R1`).
  Verify: `uv run pytest tests/test_halt_pins.py -k "conflict_producers or replan_producer" -q` exits `0`.
- [x] 1.7 Pin in `test_verify_limit_amend_readers_route_by_literal_halts` the routes of `_before_round`, `_amendable` and `_rescue_amends` over `verify: halt — 1.1`, `converge worker exit 1 · stopped by a usage limit` and `amend needed — R1`.
  Verify: `uv run pytest tests/test_halt_pins.py -k route_by_literal_halts -q` exits `0`.
- [x] 1.8 Pin A1 in `test_a1_a_build_hold_over_a_verify_halt_is_not_diagnosed` and A2 in `test_a2_a_build_hold_over_a_usage_limit_is_rescued`, each through `Run.rescue` over a converge halt of those words.
  Verify: `uv run pytest tests/test_halt_pins.py -k "a1_ or a2_" -q` exits `0`.
- [x] 1.9 Pin A3 in `test_a3_design_cap_counts_this_changes_replans`, A4 in `test_a4_a_blocker_r1_does_not_match_r12` and A5 in `test_a5_design_cap_on_an_unread_card_file_is_false`, each through `Run.design_cap`. Pin in `test_cap_readers_route_by_literal_halts` the routes of `stage_of`, `_is_cap` and `grant` over `cap reached, R1 open · head a`.
  Verify: `uv run pytest tests/test_halt_pins.py -k "a3_ or a4_ or a5_ or cap_readers" -q` exits `0`.
- [x] 1.10 Pin A6 in `test_a6_an_integrate_halt_that_is_no_conflict_is_not_supervised` through `Run.supervise`. Pin in `test_release_and_cut_readers_route_by_literal_lines` the routes of `Run.stage`'s settled note, `Run.advance`'s read of the release's last line and `_cut_checked`'s halt line.
  Verify: `uv run pytest tests/test_halt_pins.py -k "a6_ or release_and_cut_readers" -q` exits `0`.
- [x] 1.11 Pin in `test_converge_readers_route_by_literal_halts` the routes of `before_round`, `unanswered`, `answered_amends` and `gated`'s read of a `verify: halt` line, and `findings.halt_ids` over `halt — amend needed — R1, S2 · head a`.
  Verify: `uv run pytest tests/test_halt_pins.py -k converge_readers -q` exits `0`.

## 2 — The home

- [ ] 2.1 Create `skills/mflib/halts.py`: `def cap_blockers(` and the other names of [D1](design.md#d1), each typed and documented; `re` is its only load.
  Verify: `grep -n -F 'def cap_blockers(' skills/mflib/halts.py` prints the definition.
- [ ] 2.2 Create `tests/test_halts.py`: each builder's literal of [D1](design.md#d1), `holds` and `leads` on a text that holds the word at its start, inside it and not at all, and the moved `DEBT_STEP`, `WORKER` and `FINAL`.
  Verify: `uv run pytest tests/test_halts.py -q` exits `0`.
- [ ] 2.3 Delete `DEBT_STEP` and `WORKER` from `skills/mflib/statuslog.py`, which loads `halts` for `names_debt` and `names_worker`.
  Read `halts.DEBT_STEP` in place of `statuslog.DEBT_STEP` in `PLAIN, UNREAD` of `skills/mf-converge/scripts/converge.py`, in `_debt_resumes` of `skills/mf-ship/scripts/conduct.py`, which gain `import mflib.halts`, and in `tests/test_debt_pins_converge.py`, never the value asserted.
  Verify: `git grep -c -F 'statuslog.DEBT_STEP' -- skills tests` prints nothing.
- [ ] 2.4 In `skills/mf-ship/scripts/conduct.py` replace `FINAL = "final — "` with `FINAL = mflib.halts.FINAL`.
  Verify: `git grep -c -F 'FINAL = "final' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 2.5 In `docs/modules.md` add the row of `skills/mflib/halts.py`, layer `home`, naming nothing, add `halts.py` to the rows of `statuslog.py`, `converge.py` and `conduct.py`, and add the halt kinds' words in `halts.py` to the home layer's line.
  Verify: `git grep -n -F 'skills/mflib/halts.py' -- docs/modules.md` prints the row.
- [ ] 2.6 In `tests/test_structure.py` add `HALT_WORDS`, `HALT_SITES: frozenset[tuple[str, str]]` as the table of [D4](design.md#d4), declared as `SUBJECT_SITES` is, and `check_halts` with its tests: holds on the tree, a planted word for each, an f-string part, a stale site, the home, a docstring.
  Verify: `uv run pytest tests/test_structure.py -q` exits `0`.

## 3 — The producers

Each task moves one script's producers to the home. A pair of `HALT_SITES` goes with the task that leaves its file no string of the words: the scripts with no consumer here drop theirs in this phase, the converge script and the conductor in phase 4.

- [ ] 3.1 In `skills/mf-converge/scripts/converge.py` replace the f-strings `f"cap reached` of `cap` and `fix` with `halts.cap_blockers` and `halts.cap_fix`.
  Verify: `git grep -c -F 'f"cap reached' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [ ] 3.2 In `converge.py` replace the f-strings `f"amend needed` of `fix`, `planned` and `amends` with `halts.amend_needed`, and `f"verify: halt` of `gated` with `halts.verify_halt`.
  Verify: `git grep -c -F -e 'f"amend needed' -e 'f"verify: halt' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [ ] 3.3 In `skills/mf-converge/scripts/gate_check.py` build the stop text of `check_verify`, which opens `verify: halt`, with `halts.verify_halt` and add `import mflib.halts`.
  Drop its pair from `HALT_SITES` in `tests/test_structure.py` and add `halts.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F 'verify: halt' -- skills/mf-converge/scripts/gate_check.py` prints nothing.
- [ ] 3.4 In `skills/mf-cut-change/scripts/verify_check.py` add the seed line of its folder and `import mflib.halts` after it, and print the line of `main`, which opens `verify: halt`, with `halts.verify_halt`.
  Drop its pair from `HALT_SITES` in `tests/test_structure.py` and add `halts.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F 'verify: halt' -- skills/mf-cut-change/scripts/verify_check.py` prints nothing.
- [ ] 3.5 In `skills/mf-release/scripts/release.py` write the lines of `_again`, `release: resume` and `release: drop`, with `halts.resume` and `halts.drop`, and add `import mflib.halts`.
  Drop its pairs from `HALT_SITES` in `tests/test_structure.py` and add `halts.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F -e 'release: resume' -e 'release: drop' -- skills/mf-release/scripts/release.py` prints nothing.
- [ ] 3.6 In `skills/mf-cut-change/scripts/cut_check.py` print the lines of `main` that open `cut_check: halt` with `halts.cut_halt`, and add `import mflib.halts`.
  Drop its pair from `HALT_SITES` in `tests/test_structure.py` and add `halts.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F 'cut_check: halt' -- skills/mf-cut-change/scripts/cut_check.py` prints nothing.
- [ ] 3.7 In `conduct.py` write the limit texts ` · stopped by a usage limit` and `codex usage limit — the fixer` with `halts.stopped` and `halts.fixer_limited`, in `usage_limit` and in `Run.fix`, and the cause `"a usage limit"` of the shadow stop in `Run.checker` as `halts.LIMITED`. Reword the docstring of `usage_limit` that quotes the text.
  Verify: `git grep -c -F -e ' · stopped by a usage limit' -e 'codex usage limit — the fixer' -e '"a usage limit"' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 3.8 In `conduct.py` write the halts `f"re-plan: ` of `Run.advance` and `Run.ship` with `halts.replan`, the reason `f"semantic conflict` of `stage_of` with `halts.conflict`, and the reason `semantic conflict, see` of `_check_integrate` with `halts.conflict_held`.
  Verify: `git grep -c -F -e 'f"re-plan: ' -e 'f"semantic conflict' -e 'semantic conflict, see' -- skills/mf-ship/scripts/conduct.py` prints nothing.

## 4 — The consumers

Each task moves one function's tests of a halt to `halts.holds` or `halts.leads` over the home's word, in the predicate [D2](design.md#d2) names for it. The pairs of the converge script go with 4.1, those of the conductor with 4.8.

- [ ] 4.1 In `skills/mf-converge/scripts/converge.py` read `gated`, `before_round`, `unanswered` and `answered_amends` through the home as [D2](design.md#d2) says: the literals `"verify: halt"`, `"usage limit"`, `"cap reached"` and `"amend needed — "` go.
  Drop the pairs of `converge.py` from `HALT_SITES` in `tests/test_structure.py`.
  Verify: `git grep -c -F -e '"verify: halt"' -e '"usage limit"' -e '"cap reached"' -e '"amend needed — "' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [ ] 4.2 In `skills/mflib/findings.py` partition `halt_ids` at `halts.AMEND_LEAD` and load `halts`; add `halts.py` to its row of `docs/modules.md`.
  Verify: `grep -c -F 'halts.AMEND_LEAD' skills/mflib/findings.py` prints `1`.
- [ ] 4.3 In `conduct.py` read `_before_round`, `_amendable` and `_rescue_amends` through the home: the tests `"usage limit" not in halt`, `"verify: halt" not in halt`, `"verify: halt" in halt or` and `"amend needed" in halt:` go.
  Verify: `git grep -c -F -e '"usage limit" not in halt' -e '"verify: halt" not in halt' -e '"verify: halt" in halt or' -e '"amend needed" in halt:' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.4 In `conduct.py` read `Run.rescue` through the home: the tests `halt and "verify: halt" in halt` and `halt and "usage limit" in halt` go.
  Verify: `git grep -c -F -e 'halt and "verify: halt" in halt' -e 'halt and "usage limit" in halt' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.5 In `conduct.py` read the cap through the home in `stage_of`, `_is_cap`, `grant` and `Run.design_cap`, and the lead of `Run.design_cap`: the tests `"cap reached" in halt`, `"cap reached" not in` and `"re-plan: "` go.
  Verify: `git grep -c -F -e '"cap reached" in halt' -e '"cap reached" not in' -e '"re-plan: "' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.6 In `skills/mf-ship/scripts/conduct.py` read `Run.supervise`, `Run.stage` and `Run.advance` through the home: the tests `"usage limit" in halt or`, `startswith("semantic conflict")` and `startswith("release: ` go.
  Bind `CUT_HALT` to `mflib.halts.CUT`; its line `CUT_HALT = "cut_check` goes.
  Verify: `git grep -c -F -e '"usage limit" in halt or' -e 'startswith("semantic conflict")' -e 'startswith("release: ' -e 'CUT_HALT = "cut_check' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.7 In `conduct.py` read the Codex message in `_codex_limit` and `usage_limit` through `halts.holds` over `halts.LIMIT`, on the lowercased text: the tests `"usage limit" in message.lower()` and `"usage limit" not in line.lower()` go.
  Verify: `git grep -c -F -e '"usage limit" in message.lower()' -e '"usage limit" not in line.lower()' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.8 In `conduct.py` build the `_HELD` rows of `limit`, `amend`, `cap` and `plan-text` from the home's words as [D3](design.md#d3) says: the patterns `r"usage limit|`, `r"amend needed"`, `r"cap reached|` and `r"verify: halt"` go.
  Drop the pairs of `conduct.py` from `HALT_SITES` in `tests/test_structure.py`.
  Verify: `git grep -c -F -e 'r"usage limit|' -e 'r"amend needed"' -e 'r"cap reached|' -e 'r"verify: halt"' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [ ] 4.9 In `skills/mf-ui/scripts/viewer.py` take the kind of the limit row, `"usage limit"`, from `halts.LIMIT` and load `halts`.
  Drop its pair from `HALT_SITES` in `tests/test_structure.py` and add `halts.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F '"usage limit"' -- skills/mf-ui/scripts/viewer.py` prints nothing.
- [ ] 4.10 In `tests/test_structure.py` write the declaration of the sites list as the empty set: `HALT_SITES: frozenset[tuple[str, str]] = frozenset()`.
  Verify: `grep -n -F 'HALT_SITES: frozenset[tuple[str, str]] = frozenset()' tests/test_structure.py` prints the declaration.

## 5 — The record

- [ ] 5.1 In `docs/decisions.md` add `### D100` after D98, and D100 to the index line of *The shape*: the halt kinds' words live once in `skills/mflib/halts.py`, each consumer keeping its match; it amends D83, D88 and D90.
  Verify: `git grep -n -F '### D100' -- docs/decisions.md` prints the heading.
- [ ] 5.2 Close the entries of D83, D88 and D90 with a note `Fix note (D100):`: D83 the halts kind and its empty list of sites, D88 that the words of the halts it closes live in the home, D90 that the cause table reads the kinds' words from the home.
  Verify: `git grep -n -F 'Fix note (D100):' -- docs/decisions.md` prints each note.
- [ ] 5.3 In `docs/recipes.md` add the section `## A halt kind`: the files an extension edits, the home's name and builder, the predicate a consumer takes, the cause row, the kind of `tests/test_structure.py`.
  Verify: `git grep -n -F '## A halt kind' -- docs/recipes.md` prints the heading.
