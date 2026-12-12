# Line fixes — design

Halts of the unattended line, each closed where its rule lives, with no station, parameter or decision added. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The line met these halts on its own text. Each is a patch under `AGENTS.md`: it corrects what the line does, and modifies a
requirement to say so.

```
brief.md ──▶ plan_check.py   a removed name in the brief's copy halts for a person   (phase 1)
after: none ─▶ conduct.py cut   "none" read as an id, the cut refuses                 (phase 2)
Verify: make gate ─▶ plan_check.py   688–816 s against a 600 s limit                  (phase 3)
## Phases, one space ─▶ scaffold   "holds no phase"                                   (phase 4)
```

## Goals / Non-Goals

- Goals: each halt ends at its cause, by a rule a script holds where a script can.
- Non-Goals: a `**Verify timeout:**` line in `AGENTS.md`; a check that requires a phase in a hard brief; the refactoring
  line's row 9.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The removed-name rule passes over the change's `brief.md`, as it passes over `tasks.md`; the requirement names it beside `tasks.md` | Mine, recommended: the brief is the planner's record of what the version takes out, at the base, so it names what the diff removes by design; no station may amend it, so a hit there halts for the person, as night halt H-3 did for 7 h | — |
| [D2](#d2) | `cut` reads `after=none` and `beside=none` as no link; `none` beside an id is still refused | Mine, recommended: the planner passes each field as the brief holds it, and the brief's own reader and the cut's context already read `none` so | — |
| [D3](#d3) | No Verify runs `make gate`: the cut's rules say so, `cut_check.py` refuses a Verify command that runs `make gate`, and the rescue's and the supervisor's amend rules say so; no `**Verify timeout:**` line is added to `AGENTS.md`; the V9 scenarios show `make check` | The person, 2026-12-12: "Rule, no timeout line"; the build's close runs the gate, and 0143's limit stays | — |
| [D4](#d4) | H-1 is closed in the planner's template: `## Phases` holds one line a phase, `<n>`, two spaces, its title, ` · ` and its rating, with an example; `brief_check.py` keeps its reading | Mine, recommended: the halt came from a form no skill states; a check that requires a phase would overturn D108's rejection and the living rule, which a patch may not do | — |
| [D5](#d5) | Phases: 1 the plan check skips the brief · moderate; 2 `after=none` · moderate; 3 no Verify runs the gate · moderate; 4 the phase line's form · moderate. Each phase carries its spec delta, its test and its CHANGELOG line | Mine, recommended: four fixes, each judged alone | — |
| [D6](#d6) | A patch, `after: none`, `debt: none`, `decide: recommended`; models: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; the line's shape | — |

### D1

`check_names` in `skills/mf-converge/scripts/plan_check.py` ends a name's hit when its path is the change's `brief.md`, as
it does for `tasks.md`. Only `brief.md` joins: `proposal.md` and the rest of `design.md` still halt. The supervisor may not
edit `brief.md` and the rescue edits none, so a hit there could be cleared by no station.

### D2

`cut` in `skills/mf-ship/scripts/conduct.py` reads the word `none` after `after=` or `beside=` as an empty list, before the
id checks. `none,<id>` splits into `none` and `<id>`, and `none` fails as an unknown id, so the refusal stands.

### D3

The refusal lives in `verify_check.py`, which `cut_check.py` runs as its `I19` row, so the cut's check prints the failed row.
It sits in `check_command`, beside the checks of `breaks`: `brief_check.py` reads `breaks` and keeps its reading, and a brief's
`**Acceptance:**` line may still name `make gate`. A command runs the gate when its first word is `make` and the word `gate`
stands among its words before the next operator; `uv run make gate` is not read, and a `**HALT CHECK**` is no exception.

### D4

`skills/mf-plan/SKILL.md` shows the form in its template, with one example line. `brief_check.py` and `mflib.brief` stay as
they are, and a brief with no phase line still halts nothing at the check.

### D5

Each phase holds its fix, its test and its spec delta, and each ends on a green `make check`.

### D6

The cut's switch is `decide: recommended`; the cutter adds no `C` row.

## Tests

The change adds unit tests and no end-to-end test. Each runs under `make check`, save the cut-queue test, marked `slow` as
its sibling is (`T1`): that one runs under its own `Verify:` and the gate.

| test | file | layer | command |
|---|---|---|---|
| `test_a_plan_check_finds_what_the_plan_left`, extended with `brief.md` and `proposal.md` cases | `tests/test_plan_check.py` | unit | `uv run pytest tests/test_plan_check.py -k a_plan_check_finds -q` |
| `test_cut_reads_none_as_no_link`, added | `tests/test_queue_pins.py` | unit | `uv run pytest tests/test_queue_pins.py -k reads_none -q` |
| `test_a_check_that_runs_the_gate_breaks_at_the_cut`, added | `tests/test_verify_check.py` | unit | `uv run pytest tests/test_verify_check.py -k runs_the_gate -q` |
| `test_the_planners_template_shows_a_phase_the_reader_reads`, added | `tests/test_brief_check.py` | unit | `uv run pytest tests/test_brief_check.py -k planners_template -q` |

The end-to-end runs added: none. The change removes and merges no test, so there is no table of removed tests.

## Dependencies

None.

## Risks / Trade-offs

- A `Verify:` that names `make gate` in a past change is never re-read by the cut; only a new cut meets the refusal.
- A `Verify:` that the fixer, the rescue or the supervisor adds after the cut is held by prose alone (tasks 3.5 and 3.6); a
  script backstop in `plan_check.py` is outside this change.
- A brief's `**Acceptance:**` may still name `make gate`, which the build's close runs and no `Verify:` does.
- `none,<id>` stays refused, so a hand-written `after=none,<id>` halts as before.

## Verdict

Ready to build in the phases of [tasks](tasks.md): each fix is local, tested at the lowest layer and held by one
modified requirement.
