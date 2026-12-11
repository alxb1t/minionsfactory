# Brief — tasks

The phases pin each reader's output, move the schema into `skills/mflib/brief.py`, bind the other readers and break cycle B, close the gap and the card, and write the record. The names are in [design D3](design.md#d3).

## Progress

- [x] 1 — pins · moderate
- [x] 2 — the module · hard
- [x] 3 — the readers bound · moderate
- [x] 4 — the gap and card · moderate
- [x] 5 — the record · moderate

## 1 — pins

- [x] 1.1 **HALT CHECK** The test files of the readers stand green before any edit.
  Verify: `uv run pytest tests/test_brief_check.py tests/test_cut_context.py tests/test_facts.py tests/test_modelsfile.py -q -n auto` exits `0`.
- [x] 1.2 Create `tests/test_brief.py`: a docstring, `brief_check.py`, `cut_context.py` and `conduct.py` loaded by path as `tests/test_markdown_corpus.py` loads them, `conduct.py`'s namespace once at the top, a brief fixture `_FULL` with every section, and `test_the_outputs_of_each_mode_hold`: the literal stdout of `brief_check.main` for `--sections` and `--facts`, and the literal text of `--models` built by `chosen`, `models_of` and `modelsfile.text` as `main` builds it.
  Verify: `uv run pytest tests/test_brief.py -q -k test_the_outputs_of_each_mode_hold` exits `0`.
- [x] 1.3 Add `test_each_head_halt_holds_its_text` to `tests/test_brief.py`: the literal halt line of each failure of `ids` and `head`, from a direct call of each producer.
  Verify: `uv run pytest tests/test_brief.py -q -k test_each_head_halt_holds_its_text` exits `0`.
- [x] 1.4 Add `test_each_models_halt_holds_its_text` to `tests/test_brief.py`: the literal halt line of each failure of `models`, the `MODELS` text, the skip rules, the host rules and the token rule among them, from a direct call.
  Verify: `uv run pytest tests/test_brief.py -q -k test_each_models_halt_holds_its_text` exits `0`.
- [x] 1.5 Add `test_each_dependencies_halt_holds_its_text` to `tests/test_brief.py`: the literal line of `NEITHER`, of a row naming no item, of a row with no package, of an npm row at no exact version, and of `unapproved`, from direct calls of `packages` and `unapproved` with the namespace of `conduct.py`.
  Verify: `uv run pytest tests/test_brief.py -q -k test_each_dependencies_halt_holds_its_text` exits `0`.
- [x] 1.6 Add `test_each_grammar_halt_holds_its_text` to `tests/test_brief.py`: the literal `outside the item grammar` line of `grammar` for a line before any head, a `| ` line under a head and an unindented line under a head.
  Verify: `uv run pytest tests/test_brief.py -q -k test_each_grammar_halt_holds_its_text` exits `0`.
- [x] 1.7 Add `test_the_scaffold_reads_hold` to `tests/test_brief.py`: of `cut_context.py`, the literal returns of `item_parts`, `item_flags`, `_ids`, `_cells`, `_rows` and `phases`, and of `design_text` for a `## Decisions` and a `## Dependencies` table.
  Verify: `uv run pytest tests/test_brief.py -q -k test_the_scaffold_reads_hold` exits `0`.
- [x] 1.8 Add `test_the_table_reader_holds_its_cases` to `tests/test_brief.py`: the literal returns of `conduct.py`'s `_rows` for `None.`, a table, a row wider than its header, a second block under the heading, and no section.
  Verify: `uv run pytest tests/test_brief.py -q -k test_the_table_reader_holds_its_cases` exits `0`.
- [x] 1.9 Add `test_an_approved_row_and_a_plain_row_hold` to `tests/test_brief.py`: `_approved` for a slug that has a row and one that has none, and for a header out of shape; `_plain_row` for a plain npm row and a ranged one.
  Verify: `uv run pytest tests/test_brief.py -q -k test_an_approved_row_and_a_plain_row_hold` exits `0`.
- [x] 1.10 Add `test_the_lists_hold_as_literals` to `tests/test_brief.py`: `CHECKED` and `HEADINGS` of `brief_check.py` and `APPROVED` of `conduct.py` as literals. `PARTS`, `HOSTLESS` and `SKIPPABLE` stand pinned by `tests/test_list_pins.py`.
  Verify: `uv run pytest tests/test_brief.py -q -k test_the_lists_hold_as_literals` exits `0`.

## 2 — the module

- [x] 2.1 Create `skills/mflib/brief.py`: a docstring ending `Why: 0183-brief design D3.`, imports of `re` and `line`, and the rows `headings` (`FACTS`, `DECISIONS`, `DEPENDENCIES`, `PHASES`, `NOT_IN_THIS`, `FOR_THE_CUT`, `CHECKED`, `HEADINGS`), `patterns` of `brief_check.py`, `line words` and the lists of `models line` of [design D3](design.md#d3), values unchanged.
  Verify: `uv run ruff check skills/mflib/brief.py` exits `0`.
- [x] 2.2 Add to `skills/mflib/brief.py` the imports of `Any` and `modelsfile`, and the functions of `brief_check.py` in the rows `models line`, `item`, `sections` and `facts` of [design D3](design.md#d3), each with its body, docstring and halt text, and `headed` and `sections` taking `lines, tokens`.
  Verify: `grep -c -E '^def (headed|sections|items|facts|ids|head|models|modelled|chosen|models_of|fields|grammar)\(' skills/mflib/brief.py` prints `12`.
- [x] 2.3 Bind `skills/mf-plan/scripts/brief_check.py`: take each name moved in 2.1 and 2.2 (the [design D3](design.md#d3) rows) out of it, import `mflib.brief`, read its heading literals `## Facts`, `## For the cut`, `## Dependencies` and `## Phases` as `mflib.brief` names, and let `headed(brief)` and `sections(brief)` call the home with `parsed(brief)`. Leave `CONDUCT`, its `runpy` load, `NEITHER`, `packages` and `unapproved` as they stand.
  Verify: `git grep -n -E '^(AT|ITEM|HEAD|MARKER|ACCEPTANCE|PARTS|HOSTLESS|SKIPPABLE|MODELS|CHECKED|HEADINGS|FACT|CITE|BLOCK_HEADING) =' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [x] 2.4 In `skills/mf-plan/scripts/brief_check.py`, read the heading literals `## Facts`, `## For the cut`, `## Dependencies` and `## Phases` as the heading names of `mflib.brief` (the `headings` row of [design D3](design.md#d3)), in `main`, `packages`, `unapproved` and `person_steps`.
  Verify: `git grep -n -E '"## (Facts|For the cut|Dependencies|Phases)"' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [x] 2.5 In `tests/test_brief_check.py`, reach `MODELS` and `PARTS` as `schema.MODELS` and `schema.PARTS`, with `from mflib import brief as schema`, since the file's `brief` is a local name; no assert changes.
  Verify: `uv run pytest tests/test_brief_check.py -q -n auto` exits `0`.
- [x] 2.6 Re-point the reach lines, no assert changes, each file with `from mflib import brief as schema`: `tests/test_markdown_corpus.py` reads `HEADINGS` from it; `test_the_brief_lists_hold` of `tests/test_list_pins.py` reads `BUMPS`, `STATIONS`, `CHECKS`, `PARTS`, `HOSTLESS`, `SKIPPABLE` and `models` from it, and leaves `review["CHECKED"]` alone; `tests/test_brief.py` reads each name it pinned in `brief_check.py` from it.
  Verify: `uv run pytest tests/test_markdown_corpus.py tests/test_list_pins.py tests/test_brief.py -q -n auto` exits `0`.
- [x] 2.7 In `docs/modules.md`, add the row of `skills/mflib/brief.py` (layer `home`, names `line.py, modelsfile.py`) in path order among the `skills/mflib/` rows, and set the names cell of `skills/mf-plan/scripts/brief_check.py` to `brief.py, conduct.py, layout.py, line.py, modelsfile.py, verify_check.py`.
  Verify: `uv run pytest tests/test_structure.py -q -k test_check_map_holds_on_the_tree` exits `0`.
- [x] 2.8 In `tests/test_structure.py`, take `("brief_check.py", "- **")` and its comment out of `FORMAT_SITES`, per [D20](design.md#d20).
  Verify: `uv run pytest tests/test_structure.py -q -n auto` exits `0`.
- [x] 2.9 Add `test_the_module_imports_no_package` to `tests/test_brief.py`: read `skills/mflib/brief.py` with `ast` and assert its absolute imports are `re` and `typing` alone.
  Verify: `uv run pytest tests/test_brief.py -q -k test_the_module_imports_no_package` exits `0`.

## 3 — the readers bound

- [x] 3.1 Add to `skills/mflib/brief.py` the readers of `cut_context.py`: `PHASE_HEAD`, `RATED`, `FENCE_OPENERS`, `item_parts` (matching `HEAD`, reading `head[2]`), `item_flags`, `id_list`, `cells`, `line_rows` and `phases`, which returns `None` for a phase with no rating ([D17](design.md#d17)).
  Verify: `grep -c -E '^def (item_parts|item_flags|id_list|cells|line_rows|phases)\(' skills/mflib/brief.py` prints `6`.
- [x] 3.2 Add to `skills/mflib/brief.py` the table of `conduct.py`: `APPROVED`, `NPM_PREFIX`, `PACKAGE`, `SPECIFIER`, `NPM_NAME`, `NPM_VERSION`, `plain_row`, `cell_count`, `boundary`, `span`, `table(lines, tokens, heading)` and `shaped(rows)`, bodies as the readers of `conduct.py` have them after its `_read`.
  Verify: `grep -c -E '^def [a-z]' skills/mflib/brief.py` prints `24`.
- [x] 3.3 Bind `skills/mf-cut-change/scripts/cut_context.py`: take out of it `ITEM_HEAD`, `PHASE_HEAD`, `RATED`, `FENCE_OPENERS`, `FOR_THE_CUT`, `PHASES`, `DECISIONS`, `DEPENDENCIES`, `NOT_IN_THIS`, `item_parts`, `item_flags`, `_ids`, `_cells` and `_rows`; read each through `mflib.brief`; keep `phases(sections)` as the wrapper of [D17](design.md#d17).
  Verify: `git grep -n -E '^(ITEM_HEAD|PHASE_HEAD|RATED) =' -- skills/mf-cut-change/scripts/cut_context.py` prints nothing.
- [x] 3.4 In `tests/test_cut_context.py` and `tests/test_brief.py`, reach `item_parts`, `item_flags`, `id_list`, `cells` and `line_rows` as `schema.item_parts` and so on, with `from mflib import brief as schema`; no assert changes.
  Verify: `uv run pytest tests/test_cut_context.py tests/test_brief.py -q -n auto` exits `0`.
- [x] 3.5 Bind `skills/mf-ship/scripts/conduct.py`: import `mflib.brief`; bind `DEPENDENCIES`, `APPROVED` and `NPM_PREFIX` to the home's; take out of it `BLOCK_HEADING`, `PACKAGE`, `SPECIFIER`, `NPM_NAME`, `NPM_VERSION`, `_cells`, `_boundary` and `_plain_row`.
  Verify: `git grep -n -E '^def (_cells|_boundary|_plain_row)' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 3.6 In `skills/mf-ship/scripts/conduct.py`, make `_rows` and `_approved` call `mflib.brief.table` and `mflib.brief.shaped`, and `_prefetch` call `mflib.brief.plain_row`, per [D19](design.md#d19).
  Verify: `uv run pytest tests/test_markdown_corpus.py -q -n auto` exits `0`.
- [x] 3.7 In `tests/test_conduct.py` and `tests/test_brief.py`, reach `_plain_row` as `schema.plain_row`, with `from mflib import brief as schema`; no assert changes.
  Verify: `uv run pytest tests/test_conduct.py -q -k test_an_npm_row_is_plain_only_at_an_exact_version` exits `0`.
- [x] 3.8 In `skills/mf-plan/scripts/brief_check.py`, make `packages` and `unapproved` take no `conduct` argument and read the table through `mflib.brief.table`, `shaped`, `plain_row`, `APPROVED` and `NPM_PREFIX` from `parsed(brief)`, per [D19](design.md#d19); take each `conduct[` read and each caller's argument out of the file. In `tests/test_brief.py`, call them with no namespace.
  Verify: `git grep -n -F 'conduct[' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [x] 3.9 In `skills/mf-plan/scripts/brief_check.py`, take `CONDUCT`, its entry in the loop of scripts that must exist, and the line `runpy.run_path(str(CONDUCT))` out.
  Verify: `git grep -n -F 'runpy.run_path(str(CONDUCT))' -- skills/mf-plan/scripts/brief_check.py` prints nothing.
- [x] 3.10 In `tests/test_brief_check.py`, take the `CONDUCT` step of `test_what_cannot_be_checked_exits_2` and its assert out, per [D22](design.md#d22).
  Verify: `uv run pytest tests/test_brief_check.py tests/test_brief.py -q -n auto` exits `0`.
- [x] 3.11 In `tests/test_structure.py`, take `("brief_check.py", "conduct.py")` out of `LOADS_OUTSIDE`, set `CYCLE_FILES: frozenset[str] = frozenset()`, and take `("brief_check.py", "_plain_row")` and `("brief_check.py", "_rows")` out of `PRIVATE_REACH`.
  Verify: `git grep -n -F 'CYCLE_FILES: frozenset[str] = frozenset()' -- tests/test_structure.py` prints one line.
- [x] 3.12 In `docs/modules.md`, set the names cells: `skills/mf-plan/scripts/brief_check.py` without `conduct.py`; `skills/mf-cut-change/scripts/cut_context.py` and `skills/mf-ship/scripts/conduct.py` each with `brief.py` added, in order.
  Verify: `uv run pytest tests/test_structure.py -q -n auto` exits `0`.

## 4 — the gap and card

- [x] 4.1 In `skills/mf-plan/scripts/brief_check.py`, add `def unrated(brief)` per [D6](design.md#d6), with a docstring example, and call it in `main` after `person_steps`.
  Verify: `grep -c -F 'def unrated' skills/mf-plan/scripts/brief_check.py` prints `1`.
- [x] 4.2 Add `test_a_phase_with_no_rating_halts` to `tests/test_brief_check.py`: a `## Phases` fence holding `1  a · hard` and `2  b` makes `brief_check.main` exit 1 printing `brief: halt — ## Phases: phase 2 has no rating`.
  Verify: `uv run pytest tests/test_brief_check.py -q -k test_a_phase_with_no_rating_halts` exits `0`.
- [x] 4.3 Add `test_a_rated_phase_is_ready` to `tests/test_brief_check.py`: phases that each carry a rating, and a brief with no phase line, exit 0 printing `brief: ready for the cut`.
  Verify: `uv run pytest tests/test_brief_check.py -q -k test_a_rated_phase_is_ready` exits `0`.
- [x] 4.4 In `tests/test_brief_check.py`, take `@pytest.mark.slow` off `test_decided_halts_on_a_dependencies_row`, which pays the card `0181·S7`.
  Verify: `uv run pytest tests/test_brief_check.py -q -m "not slow" -k test_decided_halts_on_a_dependencies_row` exits `0`.
- [x] 4.5 In `tests/test_brief_check.py`, take `@pytest.mark.slow` off `test_a_brief_naming_a_place_outside_halts`, which pays the card `0181·S7`.
  Verify: `uv run pytest tests/test_brief_check.py -q -m "not slow" -k test_a_brief_naming_a_place_outside_halts` exits `0`.

## 5 — the record

- [x] 5.1 In `docs/decisions.md`, add a `### D108` section after D102, headed as the decision of [design D12](design.md#d12): the bold rule of [design D3](design.md#d3), a Why, an Accepts, a Rejected and an Amends naming D83 and D96. The section holds no word of the cycle list, which D83's note carries.
  Verify: `grep -n -F '### D108' docs/decisions.md` prints one line.
- [x] 5.2 In `docs/decisions.md`, add to D83 a Fix note (D108) that says `CYCLE_FILES` is empty and that `brief_check.py` reads the `## Dependencies` table through the home.
  Verify: `grep -n -F 'CYCLE_FILES' docs/decisions.md` prints one line.
- [x] 5.3 In `docs/decisions.md`, add to D96 a Fix note (D108) that says the lists of `brief_check.py` that hold a word of their own stand in the home, with the parts that read them. Write both notes as `**Fix note (D108):**`.
  Verify: `grep -c -F 'D108):' docs/decisions.md` prints `2`.
- [x] 5.4 In `docs/modules.md`, end the `home` line of the layers list with the words: and the brief's schema, in `brief.py`. It names `line.py`, `commits.py` and `halts.py` so.
  Verify: `grep -c -F "the brief's schema" docs/modules.md` prints `1`.
