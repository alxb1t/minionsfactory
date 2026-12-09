# Checks — design

Each checker holds its checks as one table in its script; the run, the order and the counts derive from the table, and a test holds the prose's and the spec's id lists equal to it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

Each of these checkers holds its checks in more than one place today.

- **The cut check**, `skills/mf-cut-change/scripts/cut_check.py`: `ROWS` is a list of ids; `check` holds a local list of `(id, row_fn(args))` pairs and a splat over the plan's corpus; `JUDGED`, which [D1](#d1) deletes, maps the judged ids to their text, and `P12` and `P13` add candidate lines beside it. An id reaches its function by the pair alone, and a failure sorts by `ROWS.index`, so a pair whose id is missing from `ROWS` raises.
- **The preconditions**, `skills/mf-cut-change/scripts/cut_pre.py`: `CHECKS` holds triples `(name, fn, unattended_too)`; `main` appends the `after` check by hand beside them.
- **The evidence**, `skills/mf-converge/scripts/converge.py` and `skills/mf-converge/scripts/evidence.py`: `_evidence` builds a dict literal of section names; `render` prints it.

The cut skill lists the row ids and the check names by hand, and the living spec's requirements list the row ids and count the sections. No test holds any of those lists to its code.

## Goals / Non-Goals

- A new cut row, precondition or evidence section is one entry of one table in its script.
- A test fails when the cut skill, the living spec or the converge references name an id, a name or a count the table does not hold.
- Not: any change to what a script prints, which the first phase pins. Not: `plan_check.py`, `gate_integrity.py`'s code kinds or `CLEARED`, which the proposal leaves out.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `cut_check.ROWS` is one ordered list of `Row(id, kind, call)` | the dispatch, the sort and the counts then derive from one place | a dict by id, which cannot hold `P13` as a mechanical row and a judged row |
| [D2](#d2) | `call` takes one `Inputs` record, and the row functions keep their signatures | the tests that call a row function stay as they are | one record in each row function |
| [D3](#d3) | the dispatch runs the kinds in today's order and prints today's lines | behaviour is unchanged | a new order of evaluation |
| [D4](#d4) | `cut_pre.CHECKS` takes `after`, its calls over one `Run` record | `main` then reads the table alone | a fourth field on each triple |
| [D5](#d5) | `evidence.SECTIONS` is an ordered table of name to producer, and `converge.py` builds the file from it | a section is then one entry | the dict literal in `converge.py` |
| [D6](#d6) | tests hold the prose's and the spec's lists to the tables, each with a planted twin | a list that drifts fails the gate | generating the prose, or the skill naming the table in place of the ids |
| [D7](#d7) | D98 records the rule; fix notes, recipes and the spec delta carry it | A7: a decision is edited where it lives | a decision of its own for each checker |
| [D8](#d8) | the first phase pins the tables' contents and the cases of a mutation run before the tables move | the move is then proved against today's output | pins written after the move |

### D1

`ROWS` becomes a list of `Row`, a `NamedTuple` of `id`, `kind` and `call`.

- `kind` is one of `mechanical`, `judged`, `folded`, `first` and `corpus`.
- The rows of today's `ROWS` keep their order, `corpus` last of them; the judged rows follow in the order `JUDGED` held them.
- `JUDGED` is deleted, its texts becoming the judged rows.
- `P13` stands twice, as a mechanical row and as a judged row, as it does today.
- `ROWS` moves below `Row` and `Inputs`, which stand after `Change`; its lambdas name the row functions as globals, so they may stand below it.

| kind | its ids | `call` returns | the dispatch |
|---|---|---|---|
| `first` | `V3` | a why, or `None` | runs before the others; a why ends the check with that failure alone, no match line and no judge line |
| `folded` | `I3`, `I18`, `I19` | a `Failure`, or `None`, read from the one `folded(change)` result | `folded(change)` runs once, after the `first` rows pass; its search matches print as `cut_check: match` lines |
| `corpus` | `corpus` | the lines of the plan's corpus check, each with `plan: ` cut off | each line is a `Failure("corpus", line, [])` |
| `mechanical` | the rest of the ids that are not judged | a why, or `None` | a why is a `Failure(id, why, [])` |
| `judged` | `I5` to `I10`, `I15`, `I16`, `P12`, `P13` | the text, and the candidate lines | see [D3](#d3) |

### D2

`Inputs` is a `NamedTuple` of `change`, `bump`, `plan`, `tree`, `pre` and `folded`, where `folded` is `None` until the `first` rows pass and the dispatch sets it with `_replace`. A `call` is a lambda over one `Inputs`, such as `lambda c: row_v6(c.change, c.plan)`. It names the row function as a module global, so a test that sets that name with `monkeypatch` still reaches the fake.

### D3

The dispatch runs the `first` rows, then the `folded` rows, then the `corpus` rows, then the `mechanical` rows in table order: today's order. A `Stop` of `cut_pre` or `plan_check` raised by a `corpus` or `mechanical` row becomes the check's own `Stop`, as today; the `first` and `folded` rows run outside that conversion, as today, and an error that is no `Stop` propagates. The failures sort by the position of their id among the rows that are not judged, so `ROWS.index` is replaced.

`check` and `main` read `ROWS` as a module global when they run, the count of the summary line included, so a test may set it.

The summary line reads the table: rows met is the count of rows that are not judged, to judge is the count of judged rows. The judge lines are each judged row's text, in table order, then each judged row's candidate lines, in table order, each line led by the row's id; matches print before judge lines.

### D4

`CHECKS` stays a list of triples `(name, call, unattended_too)`; `call` takes one `Run` record of `change`, `unattended` and `after`, and the check functions and `after_problem` keep their signatures. The last entry is `after`, `unattended_too` true, and `main` builds one `Run`, loops over the table and prints a line for each entry. An unattended run still skips `id` and still prints `after` last.

### D5

`evidence.py` adds `Facts`, a `NamedTuple` of `diff`, `gate`, `plan`, `found`, `names`, `report` and `design`, and `SECTIONS`, an ordered dict of section name to a producer over one `Facts`. `sections(facts)` returns each name with the lines its producer gives, and `render` is unchanged. `gate` is the list of lines `gate_integrity.py` gives, which `converge.py` computes, since `evidence.py` loads no other script; `plan` is the plan check's output as text, which its producer splits into lines.

| section | its producer |
|---|---|
| Gate integrity | the lines of `facts.gate` |
| Plan check | each line of `facts.plan` with trailing blanks cut off, blank lines left out |
| Stale-claim candidates | `stale(facts.names, facts.found, touched(facts.diff))` |
| Test cost | `test_cost(facts.diff, facts.report, facts.design)` |

`_evidence` of `converge.py` reads its inputs, builds one `Facts` and calls `sections`; the dict literal of section names is gone from it.

### D6

Each test reads a file at the repository root, holds its ids or names to the table, and has a twin that plants a differing text and expects the problem named, as the scans of `tests/test_skills.py` do.

| test file | what it holds to the table |
|---|---|
| `tests/test_cut_check.py` | the id spans of the cut skill's Step 8 (the mechanical rows, the judged bullet, the `V` rows of the `Verify:` bullet), and the living spec's ids: those of its mechanical-steps requirement before and after `to judgment`, with those of each requirement titled `Row V<n>` |
| `tests/test_cut_pre.py` | the check names the cut skill's first step lists |
| `tests/test_evidence.py` | each section name in some converge reference, and the spec's bold names in order and its count word |

A list is read with its backticks stripped and each line break folded to one space; it takes a range as `X1–X3` or `X1 to X3` and a single id as itself. Each list is read between a start and an end, so a scenario or a bullet beside it adds no id; a title adds its `V` id alone, and the `V` list reads `V` ids alone:

| list | file | from | to | held to |
|---|---|---|---|---|
| mechanical rows | cut skill | `decides the mechanical rows` | `and the corpus check` | the ids of kind `mechanical`, `first` and `folded` |
| judged rows | cut skill | `- **Judge` | the bullet's closing `**` | the ids of kind `judged` |
| `V` rows | cut skill | `- **Read every` | `read what` | the ids of the table that start with `V`, read as the `V` ids of that text alone |
| mechanical rows | spec | the title `A cut's mechanical steps are scripts` | `to judgment` | the ids of kind `mechanical`, `first` and `folded`: the ids of the span and the `V` ids of the titles `Row V<n>` together |
| judged rows | spec | `to judgment` | `and a summary line` | the ids of kind `judged` |
| section names | spec | the title `Converge writes the evidence of each freeze` | the first `#### Scenario` | the bold names, in order, and the count word after the first `SHALL hold` |
| check names | cut skill | `for each check:` | the next `.` | the names of `CHECKS`, in order |

The tests read the living spec, which the release folds the delta into; the delta adds sentences after `and a summary line` and changes no list, so the tests stay green on both sides of the fold. The corpus check has no id in the prose, so no list holds it.

### D7

The record, edited where it lives:

- `docs/decisions.md`: D98, after D97, and a closing line `Fix note (<YYYY-MM-DD>, 0177-checks): <what changed>` on each of D77, D79 and D89, the date that of the build. The form is that of the fixer's note in the converge worker reference, with the change id where a card id stands.
- `docs/recipes.md`: *A cut check* and *An evidence section*, each in the form of the recipes already there, and the opening line naming both.

D98 reads:

```
### D98 · A checker's checks are one table in its script

**A checker holds its checks as one ordered table in its own script — `ROWS` of `cut_check.py`, `CHECKS` of `cut_pre.py`,
`SECTIONS` of `evidence.py` — and derives its run, its order and its counts from the table. The prose that lists the ids
or the names, the cut skill and the living spec, keeps them, and a test holds each list equal to the table.**

- **Why:** a new cut row was edited in the script, the skill, the spec and the tests, and nothing held them equal, so a row
  could go missing from one unseen.
- **Accepts:** the ids stay in prose the cut agent reads, held by a test, not generated · the spec names a row once in a
  requirement of its own, which the test reads by its title.
- **Rejected:** the skill naming the table in place of the ids · generating the prose · one table for every checker:
  `plan_check.py` is one function a check, and the code kinds of `gate_integrity.py` are of another shape.
- **Amends:** D77, D79 and D89, each edited where it lives.
```

### D8

The first phase holds a literal pin of each table's contents and the cases found by a mutation run of the cut check's run, `cut_pre`'s `main` and converge's evidence assembly. The pins are written against today's code, so each passes before the tables move; the second phase edits only the accessors of the pins that read the shape.

## The pins

The cases of the mutation run, each a line no test noticed:

| case | what the test holds |
|---|---|
| T1 | a `V3` failure prints its reason as the halt line's reason, no detail line, no match line and no judge line |
| T2 | an error that is no `Stop` propagates from `cut_check.main` and from `cut_pre.main` |
| T3 | failures print in the order of the rows, whatever order they ran in |
| T4 | a change id with trailing text is refused by both scripts |
| T5 | a halt line comes before its detail lines, each detail line stripped |
| T6 | the `P12` judge lines come before the `P13` ones, and match lines before judge lines |
| T7 | the summary line reads `cut_check: ready — 31 rows met, 10 to judge` |
| T8 | the plan check's lines are right-stripped in the evidence |
| T9 | a stale-claim mention inside a file the patch touches is left out |

The equivalents of that run are recorded with its results, outside this change.

## Tests

The change adds unit tests in the files below and removes none; no test is deleted or merged, so no table maps a removed test. Each new test runs the script's `main` or a function of it on a planted repository or text, the lowest layer that can fail (rule `T1`); none boots a browser or an end-to-end `run`.

| file | layer | tests added |
|---|---|---|
| `tests/test_cut_check.py` | unit | 14 |
| `tests/test_cut_pre.py` | unit | 6 |
| `tests/test_evidence.py` | unit | 5 |

The counts come from `git diff -U0 main...HEAD -- tests/` read for lines that start `+def test_`. This repository marks a test `slow` past the limit `AGENTS.md` sets, which is tighter than rule `T1`'s, so a new test past it carries the marker. The existing pins stay, and `_JUDGED` of `tests/test_cut_check.py` stays a literal pin.

## Dependencies

None.

## Risks / Trade-offs

- A lambda hides which inputs a row reads; the row functions keep their signatures, and [D2](#d2) keeps each lambda to one call.
- The spec tests read the living spec, so a fold that changes a list fails them; the delta adds a sentence only.
- `Plan check` stands in the converge references as ordinary prose, not a heading, so the scan holds that name weakly; the other names stand in italics.
- `0000·U1` fires, since the change opens files it lists, and stays unpaid: it waits for a version of its own.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins, the tables, the tests that hold the prose, the record. The pins come first, so the move to tables is proved against the output of today's code.
