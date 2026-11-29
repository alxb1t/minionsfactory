# Review metrics through the home modules — design

The script reads each state format through the module that owns it, and the modules gain what the script needs: a status log's clock and day, the old forms in `eras`, and one function that takes quotes off a value. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`skills/mf-review-metrics/scripts/review_metrics.py` is the last metric script that parses the state formats itself. Its sites are numbered S1 to S25 in the brief's facts: the sites that move are S1, S3 to S9, S11 to S17, S19 to S23 and S25. The pins, files staged by the planner, hold the script's answers before the move, each through an entry point that stays: `read_change`, `read_repo`, `round_data`, `settings`, `booked` and `main`. A mark above a pin says how it lives through the move: `# turns: <row>` where the home reads the input differently, `# era: <row>` where it is an old form the metrics keep.

```
phase 1  pins copied in            green on today's code
phase 2  home gains functions      no script calls them yet
phase 3  findings        S1 S3-S9 S11 S12 S25
phase 4  status log      S13-S17 S23
phase 5  run logs        S19-S22
phase 6  the record      docs, threat model, decision D83
```

## Goals / Non-Goals

- Goals: one reader per format; a file the home refuses is a gap; the page's numbers stay as they are except where a row of the facts says they turn.
- Non-Goals: the sites that stay; the worker logs, transcripts, Codex sessions and price arithmetic; any change to what a station reads.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | On a file of today's format the module's answer is the answer; a value turns only where a row explains it. | Q267, J3, J4 | keeping the script's answer in a second reader |
| [D2](#d2) | The pins are copied from the staging folder, never typed, and carry their marks. | J1, J2 | writing the pins in the build |
| [D3](#d3) | The old forms the metrics need stand in `eras`, read-only, and no station loads it. | Q269, Q282, J11 | putting them in `layout` or in the script |
| [D4](#d4) | The home gains its functions in one phase before any script calls them. | Q270, J5, J12 | adding each beside its first caller |
| [D5](#d5) | The status log keeps the twelve-hour day rule; the run log's marks take any step back. | Q287, Q279 | one rule for both |
| [D6](#d6) | The record of repositories is read through `kept.repos`; `Broken` is one stderr line. | Q276, J6 | a traceback, or a halt |
| [D7](#d7) | A file the home refuses is a gap; a run log it refuses or that is no stamp is passed by. | J7 | letting `Refused` escape |
| [D8](#d8) | A finding is a card with a priority; the frontmatter and refuted lines are the module's. | Q284, Q285, Q286, J8 | counting any piece of the text |
| [D9](#d9) | The sites that stay, and the names two phases read, stay until the last phase that reads them. | Q281, J14 | moving the resolution log |
| [D10](#d10) | A test that stood before keeps its name; fixtures and calls are re-pointed. | J3, J9 | renaming a test whose value turns |
| [D11](#d11) | The lists shrink in the phase that shrinks them, the structure test's message the authority. | J10, D83 | one phase at the end for all lists |
| [D12](#d12) | Each error path has a named test in the phase that adds it. | J12 | covering it by the pins |
| [D13](#d13) | Phase 4 is hard; the other phases are moderate. | J13, Q272 | all phases on one model |
| [D14](#d14) | The build's own entry for each phase names the readings that turned. | J3 | a task for it, which the build owns |

### D1

Where the script and the home disagree on a file of today's format, the home's answer is the answer. The script keeps its byte bound and what an unreadable file means to it. An expected value of a pin changes only in a case marked `# turns:`, in a test of [D10](#d10), or in an unmarked case whose row of the facts the build notes name. The new value is what the script returns once its site reads through the home; the notes list the test, the case, the row, and the value before and after. A case marked `# era:` keeps what its old form gives. A case that fails with no row is marked `# turns: new` with its reason on the same line and listed apart; more than ten such cases added by the build halt it for the person, and the ones the staged files already mark are not counted.

### D2

The staged files stand in the folder `mf-5e3-inputs` of the temporary folder at the filesystem root until the release. Phase 1 copies each into `tests/` with `cp` and changes nothing but what the format and lint steps of `make check` ask. A mark stands above a test, or above one case of a test that runs many; a case with neither mark is on an input the planner knows no difference for. No check names the staging folder.

### D3

`skills/mflib/eras.py` gains, each over text or an event and reading no disk: `verdicts(event)`, `severities(text)`, `category(value)`, `old_names(change, name)` and `old_change(file)`. Their forms:

| function | gives |
|---|---|
| `verdicts(event)` | `None`, or a tuple of the tokens per role as `(role, tokens or None)` pairs, the executor, the model and the effort |
| `severities(text)` | the grade, first word lowered, of each old `severity` bullet |
| `category(value)` | the word in the parentheses of the second `·` field of a priority value, lowered, else `None` |
| `old_names(change, name)` | a list of paths relative to the run directory: the old role file of the change's folder first, then the old findings path; an empty list for a name with no old form, a shadow file among them |
| `old_change(file)` | the change an old findings file name belongs to, else `None` |

In `verdicts`, the roles are `review` and `security`; the old token forms give each its own figure, the form in thousands scaled; one figure that two roles share is read under the role `both`; a role named with no figure gives `None`. The names come from `layout`'s `OLD_LAYOUT` and `OLD_ROLES`, so `eras` loads `layout` and `statuslog`. The scripts of the ship line and the viewer load none of it.

### D4

Phase 2 adds `statuslog.dated(text)`, `findings.unquoted(value)` and the functions of [D3](#d3), each with unit cases in `tests/test_statuslog.py`, `tests/test_findings.py` and `tests/test_eras.py`. `dated` gives a list of `Dated(number, date, moments)`, one per run newest first as `runs` gives them: the heading's number or `None`, its date or `None`, and a list of `Moment(event, clock, days)` newest first, the `Event` as `parse_event` reads it, its clock in seconds of the day and the days it is on from the run's oldest event. `Event`, `Run`, `Section` and every function a station calls keep their fields and answers. A line above the first heading belongs to no run. No script calls a new function until phase 3.

### D5

The status log counts a day on where the clock steps back by more than twelve hours from the event before it, reading from the run's oldest event up; the oldest event is on the heading's date whatever the heading's time. Some runs of a recorded project hold lines seconds out of order, and under any step back one of them reads a day more. The run log's marks take `runlog.timed`'s rule: any step back is a day on, and the first event is a day on when its clock is twelve hours or more before the stamp's time. No run log on disk differs by it. The rule is kept knowing its cost: the marks are local clock times, so a clock set back inside one run's life, at the end of daylight saving or by a time correction, dates every later mark of that log a day on, and the operator's spend near them is booked to the nearest wrong mark. The trigger is rare and the page is advisory; `runlog.timed` is the home's rule for its other readers, the viewer among them, and this change gives `runlog` nothing, so the rule stays as it stands and the adversarial card that names the cost goes to the debt.

### D6

Site S1 reads through `kept.repos`. A missing file is no recorded project, as today. On `Broken` the script goes on with the repositories its config and its flags name, writes one line to standard error saying the record could not be read and why, and its exit is unchanged. It keeps only repositories whose run directory is a folder, resolved.

### D7

A findings file or a status log the home refuses — a link, a folder, a file nobody can read — is to the script what a missing one is today. A run log the home refuses, or whose name is no stamp, is passed by. This covers sites S12, S16, S17, S19, S20, S21, S23 and S25. The prices table is exempt: `Unreadable` escapes as the earlier version left it.

### D8

A finding is a card with a priority. Its grade, verdict and status are the card's fields. Its category is read by the script's own rule from the card's priority value, as today: one of its six names, or the bracket form through `eras`, else none. The refuted lines are `findings.refuted`'s, else `eras.refuted`'s. The frontmatter is `findings.front`'s, and every value the script reads from it passes through `findings.unquoted`. The text outside the cards, which the `inconclusive` count reads, is the lines in no counted card. In a `verdicts` line the word `default` for an executor, a model or an effort is no name, as today. The repeat marker, the denied and inconclusive counts, the resolution log and its section reader, the six category names and the table of old role words the Codex lines read stay the script's.

### D9

The config file, the resolution log, the worker-log names and the `packet` and `workers` fields stay. A pattern or helper that a site of a later phase still reads stays until that phase: the status log's event pattern, which stands among the findings' patterns, leaves in phase 4, and the day helpers the marks read leave with the run logs.

### D10

In `tests/test_review_metrics.py` a fixture run log whose name is no stamp gets a stamp's name where the name is not the test's point, and a direct call of a function of a site that goes is re-pointed at the entry point above it. In `tests/test_kept_pins.py` the tests that call site S1's reader are re-pointed at `settings`, and the one of a bad byte turns. A test whose value turns keeps its name: the plan check halts a close on a test that is gone and not in the table below.

### D11

Each of phases 3, 4 and 5 changes the map's row for the script to the modules it loads at the phase's end, and takes from the structure test's lists the entries whose last spelling its own sites held. The test's message gives the cell and the entries it expects and is the authority. The entries for the files the script loads stay.

### D12

Every refusal [D6](#d6) or [D7](#d7) names, and each new function's `None` or empty answer, has a test in the phase that adds it, because the gate holds each changed line under a test.

### D13

Phase 4 holds the clock and day rules and the windows the Codex fill reads; it is hard. The other phases are moderate.

### D14

`mf-build` writes an entry for each phase. The entries of phases 3 to 5 name each reading that turned, from the build notes. The entry of phase 6 says the run log's marks follow the module's day rule and the status log keeps the twelve-hour rule.

## Tests

The change adds no end-to-end test and no browser run. All tests are unit and entry-point tests, at the lowest layer that can fail ([T1](../../../CODING_STANDARDS.md)).

| test file | what it holds |
|---|---|
| `tests/test_review_metric_pins_findings.py`, `tests/test_review_metric_pins_status.py`, `tests/test_review_metric_pins_runs.py` | the staged pins, copied in phase 1 |
| `tests/test_statuslog.py`, `tests/test_findings.py`, `tests/test_eras.py` | unit cases of each function the home gains, with its `None` and empty answers |
| `tests/test_review_metrics.py`, `tests/test_kept_pins.py`, `tests/test_metric_pins.py` | values that turn under [D1](#d1), fixtures and calls of [D10](#d10), cases for the stderr line and the gaps |
| `tests/test_structure.py` | the lists that shrink under [D11](#d11) |

No test is deleted or merged, so the `I16` table holds no row. The tests of site S1 in `tests/test_kept_pins.py` are re-pointed and keep their names.

## Dependencies

None.

## Risks / Trade-offs

- A run log's marks follow the module's day rule: a mark whose clock steps back by any amount reads a day on, where today only a step of over twelve hours does. No run log on disk differs by it. A clock set back inside a run's life shifts that log's later marks a day, and the operator's spend near them goes to the wrong change; accepted under [D5](#d5), and carried as debt.
- A findings file or a status log reached through a link is read today and is a gap after. No such file is on disk.
- A line above a status log's first heading counts for nothing, where today it can give the engine, the cap or the cards to debt. No status log on disk has one.
- A card with no priority is no finding. An old file of a recorded project holds such cards; they stay uncounted, as today.
- A record of repositories that is a link or holds a bad byte stops naming repositories to the page, where today it is read; the script says so in one line. No such file is on disk.
- A run log under a name that is no stamp is passed by, where today its spawn lines count. No such file is on disk.
- The pins' marks bound the surprises; a case that turns with no row is counted under [D1](#d1), and ten of them halt the build.

## Verdict

Ready to build, in the phases of [tasks](tasks.md). The decisions are the person's, 2026-11-28 and 2026-11-29; the planner's rules are D2 and D10 to D12.
