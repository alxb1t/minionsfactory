# Plan files — design

`progress.py` and `proposal.py` of the home read and write the plan files' formats once, and every script binds to them. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`tasks.md`'s `## Progress` list and `proposal.md`'s frontmatter each have a writer, the scaffold of `cut_context.py`, and many readers. Each reader holds a pattern of its own, and the patterns disagree:

```
## Progress                        today                      after
a phase line in a fence            converge counts it         no reader counts it
an indented line                   cut check takes it         no reader takes it
an empty title                     cut check refuses it       no reader takes it
after: 0047-x (a bare value)       [0047-x] · [] · 047-       [0047-x] everywhere
debt: []                           one card, ''               no card
```

[D1](#d1) puts each format in one module of the home, [D2](#d2) and [D3](#d3) settle the one reading, and [D6](#d6) orders the work so that the copies agree before any code moves.

## Goals / Non-Goals

- Goal: one module per format, each the only place its pattern and its reading stand.
- Goal: phases 3 and 4 change no assert but the shape of what `_progress` and `_unticked` return; phase 2 is the one phase whose asserts change otherwise.
- Non-goal: a tick writer ([D4](#d4)), the findings file's frontmatter, the sub-task patterns of the checks, the build's prose.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Two home modules, each importing no package: `skills/mflib/progress.py`, `## Progress` — the line's pattern, the section's read, each line's mark, number, title and rating, the unticked list, and the scaffold's line writer; `skills/mflib/proposal.py`, the proposal's frontmatter — the block, its keys, the list read, the scaffold's writer and the release's `bump:` → `version:` rewrite. Every reader and writer of the facts binds to them; `findings.py` keeps the findings file's reader | Mine, recommended: the plan's target 3, one module per state format that both writes and parses it | — |
| [D2](#d2) | `## Progress`'s one reading: the lines of the `## Progress` section alone, to the next `## ` heading, fenced code skipped; each at column 0, `- [ ]` or `- [x]`, `<n> — <title>` with a title of one character or more and an optional ` · hard` or ` · moderate`, a missing rating reading `hard`; `[X]` is no line. Named changes, each copy's pattern replaced by the home's: converge, integrate, the conductor, the plan check and `row_i14` stop counting a phase-shaped line outside the section; the plan check needs column 0; `row_i4` stops taking an indented line; the conductor and the plan check stop taking an empty title. The cut check still requires the rating: a check, not a read | Mine, recommended: the cut check and metrics already read the section alone; outside it a fenced example in a task counts as a phase | — |
| [D3](#d3) | The frontmatter's one reading: a block that opens with `---` on line 1 and ends at the first line that is `---` once stripped; a key splits at its first colon, both sides stripped; a list is `[a, b]` or one bare value, each item stripped of spaces, backquotes and quotes; `[]` and an absent key read empty; `debt` first, `backlog` its fallback. Named changes, each copy replaced by the home's read: `_after` (removed) needs the opening `---` and reads a bare value; the release's list read stops cutting a bare value's ends; `paid` reads the block alone and `[]` as empty | Mine, recommended: the cut check's reading, the widest that refuses nothing the scaffold writes; the bare-value reads disagree three ways today | — |
| [D4](#d4) | No tick writer: the build agent ticks by hand, and no script writes a tick | Mine, recommended: a writer no script calls is dead code; the build's prose is version 11's | — |
| [D5](#d5) | `PRIVATE_REACH` loses both `viewer.py` rows; no list grows | Mine, recommended: the viewer reads the home, not the conductor's private names | — |
| [D6](#d6) | Five phases: 1 pins · moderate; 2 agree · hard, the named changes of Q409 and Q410 at each copy in place, the one phase whose asserts change; 3 the progress module · moderate, a move; 4 the proposal module · moderate, a move; 5 the record · moderate | Mine, recommended: the plan's rule 6, copies that disagree are made to agree before the code moves, then rule 1's moves, each judged alone | — |
| [D7](#d7) | The mutation run, at `e241e048` over the cut check's, the plan check's, integrate's, metrics', `run.py`'s and the scaffold's regions against their eight test files, was stopped at 71 of 1,053 mutants: at three a minute its budget would have ended with a third tried. No out folder is given; every region is held by phase 1's literal pins, the conductor's, the release's, converge's and the viewer's among them, whose tests take 30 s to 5 min a pass | Mine, recommended: the plan's rule 3, Q300's terms, as 7a's Q376 | — |
| [D8](#d8) | Phase 1's literal pins: each reader's result today on one `tasks.md` with a phase line in a fence after the section, an indented line, an empty title, a line with no rating and a `[X]` line; each frontmatter reader's result on a bracketed list, a bare value, a quoted item, `[]`, both `debt` and `backlog`, and a block with no opening `---`; the scaffold's two writers' bytes; the release's rewrite. Green at `e241e048` before phase 2 | Mine, recommended: rule 3, each kind's text at its producer, each consumer's route by a literal case | — |
| [D9](#d9) | D109: the plan files' formats live once, in `skills/mflib/progress.py` and `skills/mflib/proposal.py`; `docs/modules.md` gains both rows and each binding; the spec delta adds the modules' requirement and modifies every living requirement that names a reader the version replaces or the file a reading lives in, found by `git grep` of the replaced names in `openspec/specs/`; CHANGELOG | Mine, recommended: the plan's rule 9; 0183's round-1 halt came from a living requirement left naming the old home | — |
| [D10](#d10) | `debt: none`: `0174·R1`, `0176·R1` and `0178·R2` stay, their fix no code, re-pointed to row 14; `0000·U1` stays with row 13 | Mine, recommended: rule 7 pays a card that fires with a fix in the region; these have none | — |
| [D11](#d11) | A minor, `after: none`, no `beside:`, `decide: recommended`; models as 7a's Q407: build Opus 5.5 high (phase 2), build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 7a's shape | — |

### D1

The surfaces. Each module imports the standard library and, for `progress.py`, `line.py` of the home alone.

| `skills/mflib/progress.py` | is |
|---|---|
| `Phase` | a `NamedTuple` of `number: str`, `title: str`, `rating: str \| None` and `ticked: bool`; the title holds no rating |
| `phases(tasks)` | the `Phase` of each line of the `## Progress` section, in order |
| `unticked(found)` | the list of those not ticked |
| `rating(phase)` | `phase.rating`, else `hard` |
| `by_person(phase)` | whether the title holds `**HUMAN` |
| `heading(text)` | the digits that start a heading's text `N — Title`, the text after its `## `, else `None` |
| `counts(tasks, number)` | the ticked and all `- [ ] N.M` lines of phase `number`, as the viewer counts them |
| `render(number, title, rating)` | `- [ ] <number> — <title> · <rating>`, the scaffold's line |

| `skills/mflib/proposal.py` | is |
|---|---|
| `KEYS` | `("after", "beside", "debt")`, the lists the scaffold writes; replaces `FRONT_KEYS` of `cut_context.py`, removed |
| `front(text)` | the block's keys and values, `{}` where the text opens no block |
| `items(value)` | the list read, a tuple of the items |
| `named(text, key)` | `items` of the block's `key` |
| `paid(keys)` | `items` of `debt`, of `backlog` where `debt` is absent |
| `lines(bump, lists)` | the scaffold's block, from `---` to `---`, a key left out when its list is empty |
| `versioned(text, version)` | the text with `version: <version>` below its first `bump:` line, `None` where it has none |

### D2

The one reading of `## Progress`, in steps:

1. Find the first `## Progress` heading outside a fence; its section runs to the next `## ` heading outside a fence.
2. Right-strip each line of the section; skip a fenced block, which opens and closes on a line whose left-stripped text starts with three backquotes, as `prose_lines` of the cut check reads it.
3. A line is a phase when it matches `- [ ]` or `- [x]` at column 0, a space, the digits, ` — `, a title of one character or more, and an optional ` · hard` or ` · moderate` at its end.
4. A line with no rating has `rating` `None`; `rating(phase)` reads it `hard`.

Consequences. Pinned in phase 2: converge, integrate, the conductor, the plan check and the metrics count a phase by the same lines, and none takes an empty title. In phase 3: the conductor's `human` stage names the title without its rating, which no cut `**HUMAN` phase shows, and the viewer takes its title from `Phase.title` and needs no suffix pattern, `SUFFIX` removed.

### D3

The one reading of the frontmatter, in steps:

1. The block opens when line 1 is `---`; it ends at the first line that is `---` once stripped, or at the end of the text where no such line follows, as the cut check reads it today.
2. Split each line of the block at its first colon; strip both sides. A line with no colon is no key.
3. `items`: a value that starts with `[` and ends with `]` is split at its commas, any other value is one item; strip each item of spaces, backquotes and quotes; drop each item left empty.

Consequences, each pinned in phase 2: `debt: [A] a note` reads the one item `[A] a note`, where `paid` read `A`, and the scaffold never writes a note; `debt: none` reads the one item `none`, as any bare value does, and the scaffold never writes it; an indented key counts; `debt: []` and `debt: [ ]` read empty; a key in the body after the closing line is no key; the release rewrite of `versioned` stays as `_archive` has it, the first `bump:` line of the file, no change named.

### D4

No task adds a tick writer; the build's prose is version 11's.

### D5

Phase 3 removes the `viewer.py` rows of `PRIVATE_REACH` that name `_progress` and `_rating`; `Reader.phases` reads `tasks.md` at `HEAD` through `_maybe`, which stays on the list, and parses it with `progress.phases`.

### D6

The phases, in the order the plan's rule 6 sets:

```
1 pins            literal pins, green at the base
2 agree           each copy in place takes D2 and D3; the asserts change here
3 progress.py     a move; each binding of the list; no assert changes
4 proposal.py     a move; each binding of the frontmatter; no assert changes
5 the record      D109, the `I14` rows of the two skills, the grep for the spec delta
```

The module map's rows ride with the phase that adds the module, since `tests/test_structure.py` holds `docs/modules.md` to the tree and each phase ends green.

### D7

No mutation run ran; every region is held by the literal pins of phase 1.

### D8

The pins live in `tests/test_progress.py` and `tests/test_proposal.py`. Each loads a script with `runpy.run_path` and calls the name the script keeps, so a pin of phase 1 reads a reader as it is today and a pin of phase 3 or 4 reads the same reader bound to the home.

### D9

D109 follows D108's form in `docs/decisions.md`, with a Fix note on D83. The delta adds the requirements of the modules and modifies `A plan holds no phase a person does`, whose text says `I14` reads a phase line "under `## Progress` or not". A `git grep` of the replaced names in `openspec/specs/` finds no other living requirement that names one; phase 5 runs it again on the tree built.

### D10

No card is paid. `0174·R1`, `0176·R1` and `0178·R2` are re-pointed by the next version that edits converge's row.

### D11

Models and the switch are the brief's; the cut writes none into the change.

## Tests

Tests this change adds, all at the unit layer (`T1`), each on literal text and `tmp_path`, none over 5 s:

| file | holds |
|---|---|
| `tests/test_progress.py` | the pins of every `## Progress` reader, then the module's own cases |
| `tests/test_proposal.py` | the pins of every frontmatter reader, then the module's own cases |

- The count of each file is the output of `uv run pytest tests/test_progress.py tests/test_proposal.py --collect-only -q`, which the build prints at the close.
- End-to-end runs added: none. No browser runs, and no test starts a conductor run.
- Tests deleted or merged: none; the `I16` table is empty.
- Asserts changed, all in phase 2 and each by a named change of [D2](#d2) or [D3](#d3): the cases of `_PAID` in `tests/test_metric_pins.py`, and each case of `tests/test_cut_check.py`, `tests/test_plan_check.py`, `tests/test_integrate.py`, `tests/test_conduct.py`, `tests/test_converge.py`, `tests/test_metrics.py` and `tests/test_release.py` that holds a line the one reading refuses.
- Edited with no assert changed, in phases 1, 3 and 4: `tests/test_cut_context.py` holds the scaffold's pins, and `tests/test_structure.py` loses the viewer's private-reach rows and holds `docs/modules.md` to the tree.

## Dependencies

None.

## Risks / Trade-offs

- Phase 2 edits copies that phases 3 and 4 remove. The cost is accepted: a move that changes no assert is judged alone, per the plan's rule 6.
- The conductor's `_progress` returns `Phase` fields in place of `(mark, number, title)`, and `_unticked` a `Phase` in place of a `(number, title)` pair; `[0]` stays the number, `[1]` the title without its rating. Phase 3 names each caller that unpacks or indexes them, `_built_head` among them, which reads `tasks.md` at a past head and returns `None` on an empty list.
- An unclosed block reads to the end of the text, as the cut check reads it; a proposal the scaffold wrote always closes it.
- `skills/mf-build/scripts/metrics.py` and `scripts/metrics/run.py` gain imports of the home; both already import it.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). Phase 2 is `hard`: it is the one phase whose asserts change, at each copy.
