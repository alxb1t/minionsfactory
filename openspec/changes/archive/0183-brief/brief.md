# brief module · a minor · hard · 2026-12-11

**The brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken**

At 74122e26, 2026-12-11.

Roadmap row 7a, from the draft `docs/refactoring/drafts/brief.md` (Q370–Q377), planned under `decide=recommended`.
Numbers go on at Q401.

## Facts

### The readers

- `brief_check.py` is the brief's main parser: `depth` reads the title, `parsed`/`headed`/`sections` split it by markdown-it, `items` splits a section, `facts` reads `## Facts`, `ids`/`head` check the slug, bump, one `after:` and at most one `beside:`, `models`/`modelled`/`chosen`/`models_of`/`fields` read the models line, `packages`/`unapproved` the `## Dependencies` table, `grammar` the `## For the cut` lines (`skills/mf-plan/scripts/brief_check.py:92-182`, `skills/mf-plan/scripts/brief_check.py:204-358`, `skills/mf-plan/scripts/brief_check.py:359-436` at `74122e26`)
- `brief_check.py`'s format constants: `AT`, `ITEM`, `HEAD`, `MARKER`, `ACCEPTANCE`, `CUT`, `LABEL`, the Facts grammar `FACT` and `CITE`, the section lists `CHECKED` and `HEADINGS`, and the models line's `PARTS`, `HOSTLESS`, `SKIPPABLE`, `SHADOW`, `MODELS`, `NEITHER` (`skills/mf-plan/scripts/brief_check.py:36-91` at `74122e26`)
- `brief_check.py` serves three callers by flag: `--facts` for `facts.py`, `--sections` for `cut_context.py`, `--models` for `conduct.py` (`skills/mf-plan/scripts/brief_check.py:635-648` at `74122e26`)
- `cut_context.py` takes the sections from `brief_check.py --sections` in a subprocess, then parses them again itself: a second item-head pattern `ITEM_HEAD`, `item_parts`, `item_flags`, `_ids`, its own line table parser `_cells`/`_rows` for `## Decisions` and `## Dependencies`, and `phases` with `PHASE_HEAD` and `RATED` (`skills/mf-cut-change/scripts/cut_context.py:36-48`, `skills/mf-cut-change/scripts/cut_context.py:215-256`, `skills/mf-cut-change/scripts/cut_context.py:403-419`, `skills/mf-cut-change/scripts/cut_context.py:518-540`, `skills/mf-cut-change/scripts/cut_context.py:602-628` at `74122e26`)
- `facts.py` reads a brief's facts only through `brief_check.py --facts` in a subprocess (`skills/mf-cut-change/scripts/facts.py:24-26`, `skills/mf-cut-change/scripts/facts.py:111-126` at `74122e26`)
- `conduct.py cut` takes slug, bump, `after=` and `beside=` from its arguments, not the brief; from the brief it reads the `## Dependencies` rows through its own markdown-it token walk, `_cells`/`_boundary`/`_rows` (each renamed in the home)/`_approved`/`_approval`, judges a row with `_plain_row`, and reads the models line through `brief_check.py --models` (`skills/mf-ship/scripts/conduct.py:8794-8908`, `skills/mf-ship/scripts/conduct.py:9137-9169` at `74122e26`)

### Packages

- `brief_check.py` and `conduct.py` declare `markdown-it-py>=3,<4` in their script headers; `cut_context.py` and `facts.py` declare none; the project's runtime dependencies are `[]`, markdown-it-py a dev dependency (`skills/mf-plan/scripts/brief_check.py:3`, `skills/mf-ship/scripts/conduct.py:3`, `skills/mf-cut-change/scripts/cut_context.py:3`, `skills/mf-cut-change/scripts/facts.py:3`, `./pyproject.toml:5`, `./pyproject.toml:12` at `74122e26`)
- The coding standards name the two scripts that read Markdown as the ones that declare the parser (`./CODING_STANDARDS.md:15-16` at `74122e26`)
- No module of `skills/mflib/` imports a package (`skills/mflib/line.py:1-20`, `skills/mflib/marks.py:1-30` at `74122e26`)

### Cycle B and the lists

- `brief_check.py` runs all of `conduct.py` through `runpy` for every mode but `--facts` and `--sections`, to take `_rows`, `DEPENDENCIES`, `APPROVED`, `NPM_PREFIX` and `_plain_row` (`skills/mf-plan/scripts/brief_check.py:15`, `skills/mf-plan/scripts/brief_check.py:35`, `skills/mf-plan/scripts/brief_check.py:359-403`, `skills/mf-plan/scripts/brief_check.py:688-689` at `74122e26`)
- The structure rules list it three ways: `LOADS_OUTSIDE` holds `("brief_check.py", "conduct.py")`, `CYCLE_FILES` holds `brief_check.py` and `conduct.py` and nothing else, `PRIVATE_REACH` holds `("brief_check.py", "_plain_row")` and `("brief_check.py", "_rows")` (`tests/test_structure.py:21-50` at `74122e26`)
- The line's words a brief uses already live in the home: `BRIEF_STATIONS`, `ROLES`, `EXECUTORS`, `BUMPS`, `RATINGS`, `SLUG`, `CHANGE_ID` (`skills/mflib/line.py:24-75` at `74122e26`)

### The gap

- The scaffold stops with exit 1 on a phase with no ` · hard` or ` · moderate`; `brief_check.py` reads `## Phases` only for `**HUMAN` (`skills/mf-cut-change/scripts/cut_context.py:602-628`, `skills/mf-plan/scripts/brief_check.py:569-578` at `74122e26`)
- `tests/test_brief_check.py` writes a `## Phases` section into its briefs only for the `**HUMAN` cases (`tests/test_brief_check.py:592-602` at `74122e26`)

### Checks (Step 3)

- The threat model's surfaces name `skills/mflib/*` as one glob, the shared home, whatever file it holds (`./THREAT_MODEL.md:183` at `74122e26`)
- Debt: 35 cards, past the paydown line of ten. `0181·S7` fires: its trigger is the next change that opens `brief_check.py`, its fix one line, the `slow` marker off `test_decided_halts_on_a_dependencies_row` and `test_a_brief_naming_a_place_outside_halts`. `0000·U1` names `cut_context.py`; its version is roadmap row 13 (`.factory/debt/0181-S7.md:1-13`, `.factory/debt/0000-U1.md:1-12`, `docs/refactoring/roadmap.md:14` at `74122e26`)
- The plan's rule 7: no paydown first; a version pays the cards that fire on its region in a phase after the move (`docs/refactoring/plan.md:41` at `74122e26`)
- Metrics in `0182-cloud-line.json` past their watch: `converge-adversarial-reading-set` 10743 against 10500, `dependencies` 2 against 0, `broken-references` 4 against 0, `open-backlog-cards` 25 against 10 (`metrics/catalogue.toml:32`, `metrics/catalogue.toml:134`, `metrics/catalogue.toml:216`, `metrics/catalogue.toml:255` at `74122e26`)
- The highest decision is D107; this version's is D108. D96 accepts "the lists of `brief_check.py` … that hold a word of their own"; D83 holds the loads, cycles and private names (`docs/decisions.md:65-103`, `docs/decisions.md:1220` at `74122e26`)
- A patch adds no station, parameter, decision or requirement; a home module and a decision make this a minor (`./AGENTS.md:25-26` at `74122e26`)
- The mutation run (Q406) was stopped before it ended; no out folder is given, and the regions are held by literal pins (`docs/refactoring/plan.md:37` at `74122e26`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q370 | Version 7 is next, not a paydown patch first | Mine, recommended: the roadmap orders 7a next, and the plan's rule 7 says no paydown first; the small cards are row 14 |
| Q371 | Split: 7a the brief, 7b `tasks.md`'s `## Progress` and the proposal's frontmatter | Mine, recommended: the roadmap already holds the split as rows 7a and 7b |
| Q372 | `skills/mflib/brief.py` holds the brief's schema and imports no package: the format constants (headings, `AT`, `HEAD` as the one item-head pattern, `MARKER`, `ACCEPTANCE`, `CUT`, `LABEL`, `FACT`, `CITE`, the models line's lists, `PHASE_HEAD`, `RATED`, `DEPENDENCIES`, `APPROVED`, `NPM_PREFIX` and the row patterns `_plain_row` uses) and the parsers: the section walk over a caller's lines and tokens, `items`, `facts`, `ids`/`head`, the models line, `grammar`, the `## Dependencies` table walk over a caller's lines and tokens with its row judge, `item_parts`/`item_flags`/the id list, the line table reader and `phases`. A caller that declares markdown-it-py makes the tokens: `brief_check.py`'s `parsed` and `conduct.py`'s reader stay where they are. `brief_check.py` keeps its command line, its file reads, `outside`, `headings`, `person_steps`, `carriage` and `write` | Mine, recommended: one home for every part the cut and the check read; a package-free home keeps every importer free of a new header line, and no `mflib` module imports a package today |
| Q373 | Cycle B: `conduct.py`'s `## Dependencies` token walk, `_cells`/`_boundary`/`_rows` (each renamed in the home) and `_approved`'s shape check, and `_plain_row` move into `brief.py`; `conduct.py` and `brief_check.py` both read the table through it, and `brief_check.py` loads `conduct.py` no more. `LOADS_OUTSIDE` loses `("brief_check.py", "conduct.py")`, `CYCLE_FILES` is empty, `PRIVATE_REACH` loses both `brief_check.py` rows | Mine, recommended: the table is the brief's; the one shared reader breaks the cycle with no behaviour moved |
| Q374 | The three subprocesses stay: `--sections` for `cut_context.py`, `--facts` for `facts.py`, `--models` for `conduct.py` | Mine, recommended: the section split needs markdown-it-py, which `cut_context.py` and `facts.py` do not declare; reading it in process would add the package to two script headers, the person's to approve (D6). The draft's "`--sections` goes" is left to a version that settles the package |
| Q375 | F4's gap: `brief_check.py` reads `## Phases` through `brief.phases`, the scaffold's own reader, and halts on each phase with no rating, `## Phases: phase <n> has no rating`; a brief with no phase line stays the scaffold's stop | Mine, recommended: one reader, so the check and the scaffold cannot disagree; requiring a phase in every hard brief would change most of the check's test briefs, which hold no `## Phases` but in the `**HUMAN` cases |
| Q376 | The mutation run's regions: `brief_check.py:92-436`, `cut_context.py:215-256`, `:403-419`, `:518-540`, `:602-628`, `facts.py:111-127`, against `test_brief_check`, `test_cut_context`, `test_facts`, `test_modelsfile` and `test_list_pins`, at `74122e26`, budget 10800 s. It was stopped by the session's time limit at 1,228 of 1,527 mutants, `facts.py` not reached; `conduct.py`'s regions were left out, their tests taking 5 min a pass. No out folder is given: every region is held by phase 1's literal pins | Mine, recommended: the plan's rule 3, Q300's terms, as 6b2's H2 |
| Q377 | `debt: [0181·S7]`, paid in phase 4; `0000·U1` stays with row 13 | Mine, recommended: S7 fires on `brief_check.py`, one line; rule 7 pays it after the move |
| Q401 | Five phases: 1 pins · moderate; 2 the module · hard; 3 the readers bound · moderate; 4 the gap and the card · moderate; 5 the record · moderate | Mine, recommended: the plan's rule 1, pin then move then fix; phase 2 is the one judgment-heavy move |
| Q402 | Phase 1's literal pins: `brief_check.py`'s `--sections`, `--facts` and `--models` outputs for one full brief; each halt text `head`, `models`, `packages`, `unapproved` and `grammar` print, at its producer; `cut_context.py`'s scaffold reads of the item's flags, its debt ids, the `## Decisions` and `## Dependencies` rows and the phases; `conduct.py`'s `_rows` on `None.`, a table, a wide row and a second block, `_approved` and `_plain_row` on a plain and a ranged npm row; each list (`PARTS`, `HOSTLESS`, `SKIPPABLE`, `CHECKED`, `HEADINGS`, `APPROVED`) as a literal. Green at `74122e26` before phase 2 | Mine, recommended: the plan's rule 3, each kind's text at its producer, each consumer's route by a literal case, each list as a literal |
| Q403 | The move phases change no assert, only the line by which a test reaches a name (rule 4); `cut_context.py`'s `ITEM_HEAD` becomes `brief.HEAD`, the two patterns matching the same lines | Mine, recommended: the conformance check holds the move rule on the phase's diff |
| Q404 | D108: the brief's schema lives once, in `skills/mflib/brief.py`, which imports no package; fix notes on D96 (its `brief_check.py` lists accept moves to the home) and D83 (the cycle list empty); `docs/modules.md` gains `brief.py`'s row; the spec delta adds the requirement for the module and modifies the plan check's for the phase rating; CHANGELOG | Mine, recommended: the plan's rule 9, the record moves with the code |
| Q405 | Acceptance: `make check` at every phase and `make gate` at the close; the five test files pass; no `runpy` load of `conduct.py` in `brief_check.py`; no `ITEM_HEAD`, `PHASE_HEAD` or `RATED` assigned in `cut_context.py`; `CYCLE_FILES` empty; `skills/mflib/brief.py` imports no package | Mine, recommended: each a command the build runs |
| Q406 | A minor, `after: none`, no `beside:`, `decide: recommended` | Mine, recommended: no version is open or queued (`conduct.py status`: none) |
| Q407 | Models: build Opus 5.5 high (phase 2), build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: 6b3's Q366, the same shape of version |

## Dependencies

None.

## Phases

```
1  pins               · moderate  literal pins of each output, halt, scaffold read, table read and list (Q402)
2  the module         · hard      skills/mflib/brief.py: the schema and the parsers move in; brief_check binds to it
3  the readers bound  · moderate  cut_context.py and conduct.py read through brief.py; cycle B gone, the lists shrink
4  the gap and card   · moderate  brief_check halts on a phase with no rating; 0181·S7's slow markers off
5  the record         · moderate  D108, fix notes on D96 and D83, the module map, the spec delta, CHANGELOG
```

## Not in this

- The subprocesses `--sections`, `--facts`, `--models`: they stay (Q374).
- A phase required in every hard brief (Q375).
- Row 7b, `tasks.md`'s `## Progress` and the proposal's frontmatter.
- `0000·U1`: row 13. The other cards: row 14.

## For the cut

1. **brief** · minor · after: none · debt: [0181·S7] · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase and `make gate` at the close;
     `uv run pytest tests/test_brief_check.py tests/test_cut_context.py tests/test_facts.py tests/test_modelsfile.py tests/test_brief.py -n auto -q` passes;
     `git grep -n -F 'runpy.run_path(str(CONDUCT))' -- skills/mf-plan/scripts/brief_check.py` prints nothing;
     `git grep -n -E '^(ITEM_HEAD|PHASE_HEAD|RATED) =' -- skills/mf-cut-change/scripts/cut_context.py` prints nothing;
     `git grep -n -F 'CYCLE_FILES: frozenset[str] = frozenset()' -- tests/test_structure.py` prints one line;
     `git grep -n -E '^(import|from) markdown_it' -- skills/mflib/brief.py` prints nothing
