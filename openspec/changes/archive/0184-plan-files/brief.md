# plan files · a minor · hard · 2026-12-12

**`tasks.md`'s `## Progress` and the proposal's frontmatter, each read and written by one module**

At e241e048, 2026-12-12.

Roadmap row 7b, no draft, planned under `decide=recommended`. Numbers go on at Q408. Each line below that names a
reader the version takes out says so: the plan check reads this brief's copy.

## Facts

### `## Progress`

- No module of `skills/mflib/` reads `## Progress`; the line's words `BUMPS` and `RATINGS` stand in the home, and `brief.phases` reads the brief's `## Phases`, not `tasks.md` (`skills/mflib/line.py:57-60`, `skills/mflib/brief.py:367` at `e241e048`)
- The writers: the scaffold's `tasks_text` writes `- [ ] <n> — <title> · <rating>`, its skeleton the same; the conductor's checker fixture writes `- [x] 1 — Round` with no rating, its writer replaced by the home's; no script ticks a box, the build agent ticks by hand (`skills/mf-cut-change/scripts/cut_context.py:558-575`, `skills/mf-cut-change/scripts/cut_context.py:100-110`, `skills/mf-ship/scripts/conduct.py:2812-2831`, `skills/mf-build/SKILL.md:28` at `e241e048`)
- The readers, each its own pattern, to be replaced by the home's: the cut check's `PROGRESS`/`PHASE`/`PERSON_PHASE`, `row_i4` (the section alone, fenced code skipped, lines stripped, the rating required), `row_i14` and `row_a1`; converge's `PROGRESS` and `preconditions`; the plan check's `PHASE` and `phases`, with no `^`; integrate's `PROGRESS` and `unready`; the conductor's `PROGRESS`, `_progress`, `_unticked`, `_rating` (no rating reads `hard`), `_built_head`, `_check_phase`; the viewer's `SUFFIX`, `SUBTASK`, `_count` and `Reader.phases` through the conductor's private names; metrics' `_derived`, the section alone (`skills/mf-cut-change/scripts/cut_check.py:37-39`, `skills/mf-cut-change/scripts/cut_check.py:394-447`, `skills/mf-cut-change/scripts/cut_check.py:483-524`, `skills/mf-converge/scripts/converge.py:56`, `skills/mf-converge/scripts/converge.py:376-393`, `skills/mf-converge/scripts/plan_check.py:52`, `skills/mf-converge/scripts/plan_check.py:414-423`, `skills/mf-integrate/scripts/integrate.py:28`, `skills/mf-integrate/scripts/integrate.py:163-177`, `skills/mf-ship/scripts/conduct.py:157`, `skills/mf-ship/scripts/conduct.py:739-763`, `skills/mf-ship/scripts/conduct.py:1000-1018`, `skills/mf-ship/scripts/conduct.py:1764-1779`, `skills/mf-ui/scripts/viewer.py:77-78`, `skills/mf-ui/scripts/viewer.py:164-174`, `skills/mf-ui/scripts/viewer.py:299-316`, `skills/mf-build/scripts/metrics.py:238-252` at `e241e048`)
- They disagree, each copy replaced by one reading: converge, integrate, the conductor, the plan check and `row_i14` scan the whole file, a fenced or later phase-shaped line counting, while `row_i4` and metrics read the section alone; the plan check matches mid-line; the cut check needs a title of one character, the conductor and the plan check take an empty one; `[X]` is no line to any (`skills/mf-converge/scripts/converge.py:376-393`, `skills/mf-converge/scripts/plan_check.py:52`, `skills/mf-cut-change/scripts/cut_check.py:37-39`, `skills/mf-ship/scripts/conduct.py:157` at `e241e048`)

### The proposal's frontmatter

- The writer: the scaffold's `proposal_text` writes `bump:`, then `after`, `beside` and `debt` as `[a, b]` lists from `FRONT_KEYS`, a key left out when empty; the release's `_archive` rewrites `^bump:` to `version:` anywhere in the file (`skills/mf-cut-change/scripts/cut_context.py:39`, `skills/mf-cut-change/scripts/cut_context.py:481-505`, `skills/mf-release/scripts/release.py:721-737` at `e241e048`)
- The readers, to be replaced by the home's: the cut check's `frontmatter`, `row_i13` and `row_i17`; integrate's and the conductor's identical `_after`, and `_dependencies`, which read all before the first `\n---` with no opening check; the release's `_proposal`, `_tag`, `_shipped` and `_cards` through `findings.front` and `findings.listed`; metrics' `change_version`; `scripts/metrics/run.py`'s `paid`, over the whole text (`skills/mf-cut-change/scripts/cut_check.py:328-340`, `skills/mf-cut-change/scripts/cut_check.py:473-507`, `skills/mf-integrate/scripts/integrate.py:108-114`, `skills/mf-ship/scripts/conduct.py:609-615`, `skills/mf-ship/scripts/conduct.py:700-703`, `skills/mf-release/scripts/release.py:469-529`, `skills/mf-release/scripts/release.py:968-975`, `skills/mf-release/scripts/release.py:1089-1092`, `skills/mf-build/scripts/metrics.py:230-235`, `scripts/metrics/run.py:616-628` at `e241e048`)
- They disagree, each copy replaced by one reading: a bare `after: 0047-x` reads `[0047-x]` to the cut check, `[]` to `_after` and `047-` to `findings.listed`; quotes stay for `_after` and go for `listed`; `paid` reads `debt: []` as `['']` and takes `debt` or `backlog`, whichever comes first, where the release prefers `debt`; no script reads `beside` from a proposal (`skills/mflib/findings.py:266-272`, `skills/mf-integrate/scripts/integrate.py:108-114`, `scripts/metrics/run.py:616-628`, `skills/mf-release/scripts/release.py:1089-1092` at `e241e048`)
- `skills/mflib/findings.py` holds the findings file's frontmatter reader, `FRONT`, `front`, `frontmatter` and `listed`; the release borrows it for the proposal (`skills/mflib/findings.py:35`, `skills/mflib/findings.py:204-227`, `skills/mf-release/scripts/release.py:469-475` at `e241e048`)

### The lists and the record

- `PRIVATE_REACH` holds `("viewer.py", "_progress")` and `("viewer.py", "_rating")`, both to be removed; no format list names `## Progress` or `---` (`tests/test_structure.py:42-51`, `tests/test_structure.py:65-70` at `e241e048`)
- The highest decision is D108; this version's is D109 (`docs/decisions.md:160` at `e241e048`)
- 0183's converge halted on a living requirement that still named where a moved reading lived, which the delta had not modified (`openspec/changes/archive/0183-brief/specs/sdd/spec.md:1` at `e241e048`)

### Checks (Step 3)

- Debt: 31 cards, past the paydown line of ten; the plan's rule 7 says no paydown first. `0174·R1`, `0176·R1` and `0178·R2` trigger on converge's row of the module map, which this version edits, and their fix is none beyond an `Unplanned:` line; `0000·U1` is row 13 (`.factory/debt/0174-R1.md:1`, `.factory/debt/0000-U1.md:1`, `docs/refactoring/plan.md:41` at `e241e048`)
- The bump: a home module and a decision make this a minor (`./AGENTS.md:25-26` at `e241e048`)
- No package: `proposal.py` and `progress.py` read text with the standard library (`skills/mflib/findings.py:1-30` at `e241e048`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q408 | Two home modules, each importing no package: `skills/mflib/progress.py`, `## Progress` — the line's pattern, the section's read, each line's mark, number, title and rating, the unticked list, and the scaffold's line writer; `skills/mflib/proposal.py`, the proposal's frontmatter — the block, its keys, the list read, the scaffold's writer and the release's `bump:` → `version:` rewrite. Every reader and writer of the facts binds to them; `findings.py` keeps the findings file's reader | Mine, recommended: the plan's target 3, one module per state format that both writes and parses it |
| Q409 | `## Progress`'s one reading: the lines of the `## Progress` section alone, to the next `## ` heading, fenced code skipped; each at column 0, `- [ ]` or `- [x]`, `<n> — <title>` with a title of one character or more and an optional ` · hard` or ` · moderate`, a missing rating reading `hard`; `[X]` is no line. Named changes, each copy's pattern replaced by the home's: converge, integrate, the conductor, the plan check and `row_i14` stop counting a phase-shaped line outside the section; the plan check needs column 0; `row_i4` stops taking an indented line; the conductor and the plan check stop taking an empty title. The cut check still requires the rating: a check, not a read | Mine, recommended: the cut check and metrics already read the section alone; outside it a fenced example in a task counts as a phase |
| Q410 | The frontmatter's one reading: a block that opens with `---` on line 1 and ends at the first line that is `---` once stripped; a key splits at its first colon, both sides stripped; a list is `[a, b]` or one bare value, each item stripped of spaces, backquotes and quotes; `[]` and an absent key read empty; `debt` first, `backlog` its fallback. Named changes, each copy replaced by the home's read: `_after` (removed) needs the opening `---` and reads a bare value; the release's list read stops cutting a bare value's ends; `paid` reads the block alone and `[]` as empty | Mine, recommended: the cut check's reading, the widest that refuses nothing the scaffold writes; the bare-value reads disagree three ways today |
| Q411 | No tick writer: the build agent ticks by hand, and no script writes a tick | Mine, recommended: a writer no script calls is dead code; the build's prose is version 11's |
| Q412 | `PRIVATE_REACH` loses both `viewer.py` rows; no list grows | Mine, recommended: the viewer reads the home, not the conductor's private names |
| Q413 | Five phases: 1 pins · moderate; 2 agree · hard, the named changes of Q409 and Q410 at each copy in place, the one phase whose asserts change; 3 the progress module · moderate, a move; 4 the proposal module · moderate, a move; 5 the record · moderate | Mine, recommended: the plan's rule 6, copies that disagree are made to agree before the code moves, then rule 1's moves, each judged alone |
| Q414 | The mutation run, at `e241e048` over the cut check's, the plan check's, integrate's, metrics', `run.py`'s and the scaffold's regions against their eight test files, was stopped at 71 of 1,053 mutants: at three a minute its budget would have ended with a third tried. No out folder is given; every region is held by phase 1's literal pins, the conductor's, the release's, converge's and the viewer's among them, whose tests take 30 s to 5 min a pass | Mine, recommended: the plan's rule 3, Q300's terms, as 7a's Q376 |
| Q415 | Phase 1's literal pins: each reader's result today on one `tasks.md` with a phase line in a fence after the section, an indented line, an empty title, a line with no rating and a `[X]` line; each frontmatter reader's result on a bracketed list, a bare value, a quoted item, `[]`, both `debt` and `backlog`, and a block with no opening `---`; the scaffold's two writers' bytes; the release's rewrite. Green at `e241e048` before phase 2 | Mine, recommended: rule 3, each kind's text at its producer, each consumer's route by a literal case |
| Q416 | D109: the plan files' formats live once, in `skills/mflib/progress.py` and `skills/mflib/proposal.py`; `docs/modules.md` gains both rows and each binding; the spec delta adds the modules' requirement and modifies every living requirement that names a reader the version replaces or the file a reading lives in, found by `git grep` of the replaced names in `openspec/specs/`; CHANGELOG | Mine, recommended: the plan's rule 9; 0183's round-1 halt came from a living requirement left naming the old home |
| Q417 | `debt: none`: `0174·R1`, `0176·R1` and `0178·R2` stay, their fix no code, re-pointed to row 14; `0000·U1` stays with row 13 | Mine, recommended: rule 7 pays a card that fires with a fix in the region; these have none |
| Q418 | A minor, `after: none`, no `beside:`, `decide: recommended`; models as 7a's Q407: build Opus 5.5 high (phase 2), build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 7a's shape |

## Dependencies

None.

## Phases

```
1  pins                  · moderate  literal pins of each reader and writer today, and the mutation cases (Q415)
2  agree                 · hard      Q409's and Q410's named changes at each copy, in place
3  the progress module   · moderate  skills/mflib/progress.py; every ## Progress reader and writer binds to it
4  the proposal module   · moderate  skills/mflib/proposal.py; every frontmatter reader and writer binds to it
5  the record            · moderate  D109, the module map, the spec delta, CHANGELOG
```

## Not in this

- A tick writer (Q411).
- The findings file's frontmatter, `findings.py`'s.
- `0000·U1`: row 13. The other cards: row 14.

## For the cut

1. **plan-files** · minor · after: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase and `make gate` at the close;
     `uv run pytest tests/test_progress.py tests/test_proposal.py tests/test_cut_check.py tests/test_plan_check.py tests/test_integrate.py tests/test_metrics.py tests/test_metric_pins.py tests/test_cut_context.py -n auto -q` passes;
     `git grep -n -E 'def _after\b' -- skills/` prints nothing, both copies removed;
     `git grep -n -F '("viewer.py", "_progress")' -- tests/test_structure.py` prints nothing, the row removed;
     `git grep -n -E '^(import|from) (markdown_it|yaml)' -- skills/mflib/progress.py skills/mflib/proposal.py` prints nothing
