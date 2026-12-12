# Brief — design

The brief's schema moves into `skills/mflib/brief.py` in the order pins, the check's own parts, the other readers, the gap, the record. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

A brief's format is read by `brief_check.py` (the main parser, with `runpy` loading all of `conduct.py` for the `## Dependencies` table), `cut_context.py` (a second item head, a line table reader, the phase reader) and `conduct.py` (a token walk of the table and its row judge). The first rows below are the brief's decisions in order; the rows from D16 are the cut's reading of them. In this file `D108` means the decision of that number in [docs/decisions.md](../../../docs/decisions.md), which the record phase writes.

```
before                                  after
brief_check.py ──runpy──▶ conduct.py    brief_check.py ─┐
cut_context.py  (own item head,         cut_context.py ─┼──▶ mflib/brief.py   (no package)
                 table, phases)         conduct.py ─────┘
conduct.py      (own table walk)        tokens: made by brief_check.py and conduct.py, as now
```

## Goals / Non-Goals

- Goal: each part of the format is spelt once, in `skills/mflib/brief.py`, and each caller reads it from there.
- Goal: `brief_check.py` halts on a phase with no rating, so the check and the scaffold read `## Phases` the same way.
- Goal: cycle B and its list entries go.
- Non-goal: any behaviour change but that halt. A moved part prints the text it printed.
- Non-goal: `--sections`, `--facts`, `--models` read in process, which would add `markdown-it-py` to the headers of `cut_context.py` and `facts.py` ([D5](#d5)).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Version 7 is next, not a paydown patch first | Mine, recommended: the roadmap orders 7a next, and the plan's rule 7 says no paydown first; the small cards are row 14 | — |
| [D2](#d2) | Split: 7a the brief, 7b `tasks.md`'s `## Progress` and the proposal's frontmatter | Mine, recommended: the roadmap already holds the split as rows 7a and 7b | — |
| [D3](#d3) | `skills/mflib/brief.py` holds the brief's schema and imports no package: the format constants (headings, `AT`, `HEAD` as the one item-head pattern, `MARKER`, `ACCEPTANCE`, `CUT`, `LABEL`, `FACT`, `CITE`, the models line's lists, `PHASE_HEAD`, `RATED`, `DEPENDENCIES`, `APPROVED`, `NPM_PREFIX` and the row patterns `_plain_row` uses) and the parsers: the section walk over a caller's lines and tokens, `items`, `facts`, `ids`/`head`, the models line, `grammar`, the `## Dependencies` table walk over a caller's lines and tokens with its row judge, `item_parts`/`item_flags`/the id list, the line table reader and `phases`. A caller that declares markdown-it-py makes the tokens: `brief_check.py`'s `parsed` and `conduct.py`'s reader stay where they are. `brief_check.py` keeps its command line, its file reads, `outside`, `headings`, `person_steps`, `carriage` and `write` | Mine, recommended: one home for every part the cut and the check read; a package-free home keeps every importer free of a new header line, and no `mflib` module imports a package today | — |
| [D4](#d4) | Cycle B: `conduct.py`'s `## Dependencies` token walk, `_cells`/`_boundary`/`_rows` (each renamed in the home) and `_approved`'s shape check, and `_plain_row` move into `brief.py`; `conduct.py` and `brief_check.py` both read the table through it, and `brief_check.py` loads `conduct.py` no more. `LOADS_OUTSIDE` loses `("brief_check.py", "conduct.py")`, `CYCLE_FILES` is empty, `PRIVATE_REACH` loses both `brief_check.py` rows | Mine, recommended: the table is the brief's; the one shared reader breaks the cycle with no behaviour moved | — |
| [D5](#d5) | The three subprocesses stay: `--sections` for `cut_context.py`, `--facts` for `facts.py`, `--models` for `conduct.py` | Mine, recommended: the section split needs markdown-it-py, which `cut_context.py` and `facts.py` do not declare; reading it in process would add the package to two script headers, the person's to approve (D6). The draft's "`--sections` goes" is left to a version that settles the package | — |
| [D6](#d6) | F4's gap: `brief_check.py` reads `## Phases` through `brief.phases`, the scaffold's own reader, and halts on each phase with no rating, `## Phases: phase <n> has no rating`; a brief with no phase line stays the scaffold's stop | Mine, recommended: one reader, so the check and the scaffold cannot disagree; requiring a phase in every hard brief would change most of the check's test briefs, which hold no `## Phases` but in the `**HUMAN` cases | — |
| [D7](#d7) | The mutation run's regions: `brief_check.py:92-436`, `cut_context.py:215-256`, `:403-419`, `:518-540`, `:602-628`, `facts.py:111-127`, against `test_brief_check`, `test_cut_context`, `test_facts`, `test_modelsfile` and `test_list_pins`, at `74122e26`, budget 10800 s. It was stopped by the session's time limit at 1,228 of 1,527 mutants, `facts.py` not reached; `conduct.py`'s regions were left out, their tests taking 5 min a pass. No out folder is given: every region is held by phase 1's literal pins | Mine, recommended: the plan's rule 3, Q300's terms, as 6b2's H2 | — |
| [D8](#d8) | `debt: [0181·S7]`, paid in phase 4; `0000·U1` stays with row 13 | Mine, recommended: S7 fires on `brief_check.py`, one line; rule 7 pays it after the move | — |
| [D9](#d9) | Five phases: 1 pins · moderate; 2 the module · hard; 3 the readers bound · moderate; 4 the gap and the card · moderate; 5 the record · moderate | Mine, recommended: the plan's rule 1, pin then move then fix; phase 2 is the one judgment-heavy move | — |
| [D10](#d10) | Phase 1's literal pins: `brief_check.py`'s `--sections`, `--facts` and `--models` outputs for one full brief; each halt text `head`, `models`, `packages`, `unapproved` and `grammar` print, at its producer; `cut_context.py`'s scaffold reads of the item's flags, its debt ids, the `## Decisions` and `## Dependencies` rows and the phases; `conduct.py`'s `_rows` on `None.`, a table, a wide row and a second block, `_approved` and `_plain_row` on a plain and a ranged npm row; each list (`PARTS`, `HOSTLESS`, `SKIPPABLE`, `CHECKED`, `HEADINGS`, `APPROVED`) as a literal. Green at `74122e26` before phase 2 | Mine, recommended: the plan's rule 3, each kind's text at its producer, each consumer's route by a literal case, each list as a literal | — |
| [D11](#d11) | The move phases change no assert, only the line by which a test reaches a name (rule 4); `cut_context.py`'s `ITEM_HEAD` becomes `brief.HEAD`, the two patterns matching the same lines | Mine, recommended: the conformance check holds the move rule on the phase's diff | — |
| [D12](#d12) | D108: the brief's schema lives once, in `skills/mflib/brief.py`, which imports no package; fix notes on D96 (its `brief_check.py` lists accept moves to the home) and D83 (the cycle list empty); `docs/modules.md` gains `brief.py`'s row; the spec delta adds the requirement for the module and modifies the plan check's for the phase rating; CHANGELOG | Mine, recommended: the plan's rule 9, the record moves with the code | — |
| [D13](#d13) | Acceptance: `make check` at every phase and `make gate` at the close; the five test files pass; no `runpy` load of `conduct.py` in `brief_check.py`; no `ITEM_HEAD`, `PHASE_HEAD` or `RATED` assigned in `cut_context.py`; `CYCLE_FILES` empty; `skills/mflib/brief.py` imports no package | Mine, recommended: each a command the build runs | — |
| [D14](#d14) | A minor, `after: none`, no `beside:`, `decide: recommended` | Mine, recommended: no version is open or queued (`conduct.py status`: none) | — |
| [D15](#d15) | Models: build Opus 5.5 high (phase 2), build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: 6b3's Q366, the same shape of version | — |
| [D16](#d16) | The module's names are public and the table below is the list; a part that moves keeps its name, save `cut_context.py`'s `_ids`, `_cells` and `_rows`, renamed `id_list`, `cells` and `line_rows`, and `conduct.py`'s `_plain_row`, `_cells`, `_boundary` and the walk of `_rows`, renamed `plain_row`, `cell_count`, `boundary` and `table` | The cut's reading of [D3](#d3): a private name taken from a file a script names breaches `PRIVATE_REACH`, and two `_cells` cannot share a module | A `_` name in the home |
| [D17](#d17) | `brief.phases(lines)` returns `(number, title, rating)` with `None` for a phase with no rating. `cut_context.py` keeps `phases(sections)` as a wrapper that raises its exit-1 stop on a `None`; `brief_check.py` gains `unrated(brief)`, the halt of [D6](#d6) | The cut's reading of [D6](#d6): the home raises no script's `Stop`, and the scaffold's text and its tests stand | A `Stop` in the home · a flag |
| [D18](#d18) | The moves run in phases by owner. The module phase moves what `brief_check.py` owns and binds it, and keeps its `runpy` load of `conduct.py`. The bind phase moves the table walk and the row judge of `conduct.py` and the readers of `cut_context.py`, binds each script, takes the load out, and empties the lists | The cut's reading of [D9](#d9): the brief's titles for the module and the readers bound, and each phase ends green because a list entry stays until its breach is gone | One phase for all moves |
| [D19](#d19) | `conduct.py` keeps `_read`, `_span`, `_headed` and `_rows(text, heading)`, which makes tokens and calls `brief.table`; `_approved` keeps its slug filter and asks `brief.shaped` for the shape; `packages` and `unapproved` stay in `brief_check.py` and read the table through `brief.table`, `brief.shaped` and `brief.plain_row` | The cut's reading of [D4](#d4): the tokens stay with the callers that declare the package, and `tests/test_markdown_corpus.py` reaches `conduct["_rows"]` as before | Moving the halt producers |
| [D20](#d20) | `FORMAT_SITES` drops `("brief_check.py", "- **")` in phase 2, and the list entries of [D4](#d4) are dropped in phase 3; `docs/modules.md` gains the row for `brief.py` in phase 2, since `check_map` fails a file with no row, and each script's `names` cell changes in the phase that changes its imports | The cut's reading of [D4](#d4) and [D12](#d12): `ACCEPTANCE` moves to the home, where the format rule exempts it | Leaving a list entry that names nothing |
| [D21](#d21) | The record phase writes `docs/decisions.md` and `docs/modules.md`'s home line. The CHANGELOG entry is the build's, written at each phase, and no task holds it; the spec delta stands in this change already | The cut's reading of [D12](#d12) and rule `I12` | A CHANGELOG task |
| [D22](#d22) | The one assertion the change drops is the step of `test_what_cannot_be_checked_exits_2` that sets `CONDUCT` to a missing file: the check loads `conduct.py` no more, so no such exit exists. No test is deleted | The cut's reading of [D11](#d11): the move changes no assert but this one, which [D4](#d4) retires | Keeping `CONDUCT` for the test |

### D1

Version 7a is the brief. The paydown cards other than `0181·S7` wait for their rows.

### D2

Row 7b, `tasks.md`'s `## Progress` and the proposal's frontmatter, is a later version.

### D3

`skills/mflib/brief.py` imports `re`, `typing` and the home's `line.py` and `modelsfile.py`, and no package. Its names, by what they hold:

| group | names | from |
|---|---|---|
| headings | `FACTS`, `DECISIONS`, `DEPENDENCIES`, `PHASES`, `NOT_IN_THIS`, `FOR_THE_CUT`, `CHECKED`, `HEADINGS` | `brief_check.py`, `cut_context.py`, `conduct.py` |
| patterns | `AT`, `ITEM`, `HEAD`, `MARKER`, `ACCEPTANCE`, `CUT`, `LABEL`, `BLOCK_HEADING`, `COMPONENT`, `PATH`, `LINES`, `FACT`, `CITE`, `PHASE_HEAD`, `RATED`, `FENCE_OPENERS` | `brief_check.py`, `cut_context.py` |
| line words | `BUMPS`, `STATIONS`, `EXECUTORS`, `ROLES`, `CHECKS`, bound to `line.py`'s tables | `brief_check.py` |
| models line | `PARTS`, `HOSTLESS`, `SKIPPABLE`, `SHADOW`, `MODELS`, and `models`, `modelled`, `chosen`, `models_of`, `fields` | `brief_check.py` |
| item | `items`, `ids`, `head`, `grammar`, `item_parts`, `item_flags`, `id_list` | `brief_check.py`, `cut_context.py` |
| sections | `headed(lines, tokens)`, `sections(lines, tokens)` | `brief_check.py` |
| facts | `facts` | `brief_check.py` |
| line tables | `cells`, `line_rows` | `cut_context.py` |
| phases | `phases` | `cut_context.py` |
| dependency table | `APPROVED`, `NPM_PREFIX`, `PACKAGE`, `SPECIFIER`, `NPM_NAME`, `NPM_VERSION`, `plain_row`, `cell_count`, `boundary`, `span`, `table`, `shaped` | `conduct.py` |

A token is typed `Any` in the module. `brief_check.py` keeps `parsed`, `headed(brief)` and `sections(brief)`, which make the tokens and call the home.

### D4

`LOADS_OUTSIDE` loses `("brief_check.py", "conduct.py")`, `CYCLE_FILES` becomes `frozenset()` and `PRIVATE_REACH` loses `("brief_check.py", "_plain_row")` and `("brief_check.py", "_rows")`, all in phase 3, with the line that deletes `CONDUCT` and its `runpy` load.

### D5

`brief_check.py`, `cut_context.py` and `facts.py` keep the child runs. A version that settles `markdown-it-py` for `cut_context.py` and `facts.py` may read in process.

### D6

`unrated(brief)` reads `sections(brief).get(mflib.brief.PHASES, [])` through `brief.phases` and halts each phase whose rating is `None`, `## Phases: phase <n> has no rating`. A brief with no phase line halts nothing here; `cut_context.py`'s scaffold stops on it, as now. No test runs `brief_check.main` on an unrated phase: `_with_phases` of `tests/test_brief_check.py` writes lines that open `- `, which `brief.phases` reads as no phase, and the unrated briefs of `tests/test_cut_context.py` reach the scaffold alone.

### D7

The mutation run stopped before it ended, `facts.py` not reached. Phase 1's pins hold each region.

### D8

The fix phase takes `@pytest.mark.slow` off `test_decided_halts_on_a_dependencies_row` and `test_a_brief_naming_a_place_outside_halts` in `tests/test_brief_check.py`. The release pays the card `0181·S7`.

### D9

The pins come first, then the moves, then the fix, then the record.

### D10

The pins phase writes `tests/test_brief.py`. Its tests read each moved part by the name it has at `74122e26`, and the move phases change the line by which a test reaches a name, nothing else.

### D11

`cut_context.py` matches an item head with `brief.HEAD`; the pattern it held before matched the same lines.

### D12

The decision `D108` reads: the brief's schema lives once, in `skills/mflib/brief.py`, which imports no package. Its Fix notes: `D83` gains the empty cycle list, `D96` its `brief_check.py` lists' new home.

### D13

The acceptance commands are the brief's, copied in [brief.md](brief.md); the build runs them.

### D14

No version is open or queued, so this version builds on the default branch.

### D15

The models are the brief's `## For the cut` line, in [brief.md](brief.md).

### D16

A name that is public is a name `check_names` of `tests/test_structure.py` never counts as a private reach.

### D17

```
brief.phases(lines)  ──▶  [("1", "pins", "moderate"), ("2", "the module", None)]
cut_context.phases   ──▶  raises Stop(1, "cut_context: scaffold — phase 2 has no rating")
brief_check.unrated  ──▶  "## Phases: phase 2 has no rating"
```

### D18

```
phase 1  tests/test_brief.py            pins, at the names of 74122e26
phase 2  brief_check.py ──▶ brief.py    FORMAT_SITES entry out, brief.py row in
phase 3  conduct.py, cut_context.py ──▶ brief.py ; CONDUCT out ; list entries out
```

### D19

`brief.table(lines, tokens, heading)` is the body of `conduct.py`'s `_rows` after its `_read`: the same returns, `[]`, `None` or the rows with the header first.

### D20

The `names` cell of a row lists the base names of the files a script imports or spells, in order.

### D21

`I12` bars a task for a CHANGELOG entry, a tick or a commit.

### D22

The assertion is the `monkeypatch.setattr(brief_check, "CONDUCT", …)` step and the lines after it that name `conduct.py`, in `tests/test_brief_check.py`. The step for `VERIFY_CHECK` stands.

## Tests

The change adds tests at the unit layer and no end-to-end test; no test runs on an engine. The counts come from `uv run pytest <file> --collect-only -q`, which ends `<n> tests collected` for the file.

| file | added | by phase | count |
|---|---|---|---|
| `tests/test_brief.py` (new) | `test_the_outputs_of_each_mode_hold`, `test_each_head_halt_holds_its_text`, `test_each_models_halt_holds_its_text`, `test_each_dependencies_halt_holds_its_text`, `test_each_grammar_halt_holds_its_text`, `test_the_scaffold_reads_hold`, `test_the_table_reader_holds_its_cases`, `test_an_approved_row_and_a_plain_row_hold`, `test_the_lists_hold_as_literals`, and in phase 2 `test_the_module_imports_no_package` | 1, 2 | `uv run pytest tests/test_brief.py --collect-only -q` ends `10 tests collected` |
| `tests/test_brief_check.py` | `test_a_phase_with_no_rating_halts`, `test_a_rated_phase_is_ready` | 4 | two more than before the phase |

Why unit (`T1`): each part is a function of lines or a brief's text. The pins call each producer directly and read `--sections` and `--facts` through `brief_check.main`, which loads no `conduct.py`; `test_brief.py` loads the namespace of `conduct.py` once at its top, as `tests/test_markdown_corpus.py` does, so no pin pays that load per call and none carries `slow`. A pin that still runs past this repository's slow line carries `slow` (`T1`). `test_the_module_imports_no_package` holds the rule of [D3](#d3) in `make check`, not in the build's acceptance alone.

These test files change only the line by which they reach a moved name, and add no test:

| file | phase | what changes |
|---|---|---|
| `tests/test_brief_check.py` | 2, 3 | `schema.MODELS` and `schema.PARTS`, `schema` being `mflib.brief` since the file's `brief` is a local name; the `CONDUCT` step ([D22](#d22)) |
| `tests/test_brief.py` | 2, 3 | each name it pinned, read from `mflib.brief`; `packages` and `unapproved` called with no namespace |
| `tests/test_markdown_corpus.py` | 2 | `schema.HEADINGS` |
| `tests/test_list_pins.py` | 2 | the lists read from `mflib.brief` |
| `tests/test_cut_context.py` | 3 | `schema.item_parts` |
| `tests/test_conduct.py` | 3 | `schema.plain_row` |
| `tests/test_structure.py` | 2, 3 | the list entries of [D4](#d4) and [D20](#d20) |

Nothing is deleted or merged, so no row of the `I16` table stands. One assertion is dropped ([D22](#d22)): the `CONDUCT` step of `test_what_cannot_be_checked_exits_2`.

## Dependencies

None.

## Risks / Trade-offs

- A moved line is a changed line for `make gate`'s 100% rule. Each is read by a test that read it before; phase 1's pins cover the rest.
- The home types a token as `Any`, so a wrong token attribute is found by the tests alone.
- `conduct.py` keeps its own `_span` beside the home's `span`: `_headed` reads it, and `_headed` is not the brief's.
- The home gains a file the threat model's glob `skills/mflib/*` already names; no entry changes.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins first, the module second, and each phase ends on a green `make check`.
