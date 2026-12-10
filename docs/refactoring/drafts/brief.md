# brief module · a minor · hard · 2026-12-09

**The brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken**

At ef2214d3, 2026-12-09.

## Facts

### The readers

- `brief_check.py` is the brief's main parser: `depth` reads the title, `parsed`/`headed`/`sections` split it by markdown-it, `items` splits a section, `facts` reads `## Facts`, `head` checks the slug, bump, one `after:` and at most one `beside:`, `models`/`models_of`/`fields` read the models line, `packages` the `## Dependencies` table, `grammar` the `## For the cut` lines (`skills/mf-plan/scripts/brief_check.py:85-149`, `skills/mf-plan/scripts/brief_check.py:152-173`, `skills/mf-plan/scripts/brief_check.py:212-231`, `skills/mf-plan/scripts/brief_check.py:234-349`, `skills/mf-plan/scripts/brief_check.py:352-414` at `ef2214d3`)
- `brief_check.py` serves its callers by flag: `--facts` for `facts.py`, `--sections` for `cut_context.py`, `--models <slug> [--write]` for `conduct.py` (`skills/mf-plan/scripts/brief_check.py:580-611` at `ef2214d3`)
- `cut_context.py` takes the sections from `brief_check.py --sections` in a subprocess, then parses them again itself: a second item-head pattern `ITEM_HEAD`, `item_parts`, `item_flags`, `_ids`, its own table parser `_cells`/`_rows`, and `phases` with `PHASE_HEAD` and `RATED` (`skills/mf-cut-change/scripts/cut_context.py:35-47`, `skills/mf-cut-change/scripts/cut_context.py:211-238`, `skills/mf-cut-change/scripts/cut_context.py:387-401`, `skills/mf-cut-change/scripts/cut_context.py:502-522`, `skills/mf-cut-change/scripts/cut_context.py:586-612` at `ef2214d3`)
- `facts.py` reads a brief's facts only through `brief_check.py --facts` in a subprocess (`skills/mf-cut-change/scripts/facts.py:24-26`, `skills/mf-cut-change/scripts/facts.py:111-126` at `ef2214d3`)
- `conduct.py cut` takes slug, bump, `after=` and `beside=` from its arguments, not the brief; from the brief it reads the `## Dependencies` rows through its own markdown-it table parser and the models line through `brief_check.py --models` (`skills/mf-ship/scripts/conduct.py:8504-8681`, `skills/mf-ship/scripts/conduct.py:8913-8945`, `skills/mf-ship/scripts/conduct.py:9114-9235` at `ef2214d3`)

### Cycle B and the lists

- `brief_check.py` still runs all of `conduct.py` through `runpy` for every mode but `--facts` and `--sections`, to take `_rows`, `DEPENDENCIES`, `APPROVED`, `NPM_PREFIX` and `_plain_row` (`skills/mf-plan/scripts/brief_check.py:15`, `skills/mf-plan/scripts/brief_check.py:34`, `skills/mf-plan/scripts/brief_check.py:352-381`, `skills/mf-plan/scripts/brief_check.py:591-595` at `ef2214d3`)
- The line's words a brief uses already live in the home: `BRIEF_STATIONS`, `ROLES`, `EXECUTORS`, `BUMPS`, `RATINGS`, `SLUG`, `CHANGE_ID` (`skills/mflib/line.py:24-75` at `ef2214d3`)

### The gap

- The scaffold stops with exit 1 on a phase with no ` · hard` or ` · moderate`; `brief_check.py` reads `## Phases` only for `**HUMAN` (`skills/mf-cut-change/scripts/cut_context.py:586-612`, `skills/mf-plan/scripts/brief_check.py:489-498` at `ef2214d3`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|

## Dependencies

None.

## Not in this

## Open

- Q370 — version 7 next, or the paydown patch first.
- Q371 — split: 7a the brief, 7b `tasks.md`'s `## Progress` and the proposal's frontmatter.
- Q372 — `skills/mflib/brief.py`: what it parses, what stays in `brief_check.py`.
- Q373 — cycle B: the conductor's table parser into the module.
- Q374 — the subprocesses: `--sections` goes; `--facts`, `--models` stay.
- Q375 — F4's gap: the plan check reads each phase's rating.
- Q376 — the mutation run's regions.
- Q377 — debt.
