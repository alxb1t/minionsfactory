# Worker logs — design

The readers of a worker's log move from `conduct.py` into `skills/mflib/workerlog.py`, behind literal pins, with no change of behaviour. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`conduct.py` holds, among the run's own code, the functions that read a worker's log: denials, a missing tool, the first turn, a usage limit and its reset, a Codex rollout's windows, tokens, cost and a started MCP server. Each is pure over a path and tells a Claude log from a Codex log inside its own body. They use `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS` of the conductor and nothing else of it, and no file but the conductor and the tests names one.

```
conduct.py                              skills/mflib/workerlog.py
  Run.worker ── denials, cost_of ─────▶   readers + Window + 4 constants
  Run.limit ── reset_at ──────────────▶        │ imports halts, layout, platform
  Run.codex_ready ── headroom ────────▶
  _quota (stays) ── thread_id, rollout, windows
```

## Goals / Non-Goals

- **Goal:** the readers stand once in the home, pinned by literal cases before they move, and the conductor calls them through it.
- **Non-goal:** the start side (9b) and one interface for both executors (9c), the metrics readers' copies, the order of a log holding both formats, the threat model, and any paydown of a debt card.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Row 9 in three versions. **`worker-logs`** (9a), a pure move: the readers into the home. **`worker-start`** (9b), `after: worker-logs`: the start side, `argv`, its settings, the trust and temp folders, `sandboxed`, `work` and `_executor_missing`, into the home, with what they need of the conductor. **`executor-adapter`** (9c), `after: worker-start`: claude and codex behind one interface, each reader's and the start's two branches as two adapters. The roadmap row is done when 9c archives | Mine, recommended: the readers move alone, on four constants; the start side drags the conductor's `Stop` and helpers and a `.minions/runs/` text whose list may not grow, a version of its own; the interface is a change, judged apart from the moves (rule 1) | — |
| [D2](#d2) | 9a's module is `skills/mflib/workerlog.py`. It takes the readers of the Facts and the four constants, `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`. The five the run calls are public there: `_thread_id`, `_rollout`, `_windows`, `_reset_at` and `_headroom` each renamed in the home to `thread_id`, `rollout`, `windows`, `reset_at` and `headroom`; the rest keep their names. `_stamp`, `_quota` and `_until` stay in the conductor | Mine, recommended: no private name crosses a file (the structure rule); the conductor keeps its writes, so the threat model's words on who stamps and appends stay true | — |
| [D3](#d3) | The conductor calls `workerlog.<name>` and keeps no moved name bound. A test reaches a moved name through the home module; the one patch of `_headroom` in the conductor's globals patches the home module's `headroom` instead. No assert changes | Mine, recommended: the plan's rule 4; the git runner's precedent | — |
| [D4](#d4) | The copies that disagree are not made to agree here: the budget's $0 for a Codex log is a living requirement, and the metrics readers do not move in 9a; the order of a log holding both formats is a fact for 9c | Mine, recommended: rule 6 asks agreement of copies of one rule before they move; the budget and the metrics price are two rules, and neither metrics copy moves | — |
| [D5](#d5) | No mutation run fed this plan (exit 2), so phase 1 holds the readers by literal pins (rule 3), in `tests/test_workerlog.py`: each reader on a literal log of each format — `denials` on each of the three Claude denial texts and a Codex refusal; `lacked` on Claude's `MISSING` error and on a Codex log; `first_turn` on each; `usage_limit`'s texts with `resets` and with `try again at` and `in`; `windows`, `reset_at` and `headroom` from a literal rollout; `tokens_of` on each format and on a log holding both; `cost_of` on a missing, a non-finite and a negative cost; `mcp_started` on each; the four constants as literals | Mine, recommended: the plan's rule 3, where the run could not try a mutant | — |
| [D6](#d6) | `THREAT_MODEL.md` is not edited: the glob `skills/mflib/*` holds the new module, the conductor still parses the log through the home, and `_stamp` and `_quota` stay. The cards on the threat model's words stand | Mine, recommended: a move with no change to a surface or a boundary; the cards are about merges and hooks, not the readers | — |
| [D7](#d7) | 9a's phases: 1 pins · moderate — the cases of Q440; 2 the readers · moderate — `skills/mflib/workerlog.py`, the conductor's calls and the tests' reach moved to it; 3 the record · moderate — D112, `docs/modules.md`'s row for the module and the conductor's names cell, `docs/recipes.md`'s executor recipe naming the home's readers, the spec delta of every living requirement that names a moved reader's file, CHANGELOG | Mine, recommended: the plan's rule 1 | — |
| [D8](#d8) | No structure list grows: the readers hold no `.minions` text, OS word or git call; each phase's Verify runs `make check` and the structure test, and no task's Verify runs `make gate`, which the close runs | Mine, recommended: rule 8; the gate's 690–800 s is past the plan check's 600 s, as 0186's 6.1 showed | — |
| [D9](#d9) | A minor, `debt: none`, `decide: recommended`; models as 8a's Q428: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 8a's shape | — |
| [D10](#d10) | The module map's table rows go in phase 2 with the file, and phase 3 keeps the map's prose line, D112 and the recipe | `check_map` fails a file with no row and a names cell that differs from the file; phase 2 ends on a green `make check` | the rows in phase 3, red between the phases |
| [D11](#d11) | The spec delta adds one requirement, [One module holds the conductor's readers of a worker's log](specs/sdd/spec.md), and modifies none | no living requirement names a moved reader's file as the one that reads: each says what `conduct.py` does, and it still does it, through the home | a MODIFIED copy of each requirement on a usage limit, the quota line and the budget, whose words stay true |

The table holds each decision; the notes below say what each fixes in the build.

### D1

The version is the first of row 9. This change leaves `argv`, `worker_settings`, `sandboxed`, `work` and `_executor_missing` in the conductor.

### D2

The module holds `HEADROOM`, `WINDOWS`, `MISSING`, `DENIALS`, `Window` and, in the conductor's order, `_text`, `_call`, `_item`, `_codex_denied`, `denials`, `_blocks`, `lacked`, `first_turn`, `_count`, `_codex_limit`, `usage_limit`, `_thread_id`, `_rollout`, `_number`, `_windows`, `_next_clock`, `_reset_at`, `_headroom`, `tokens_of`, `cost_of` and `mcp_started`. A body moves as it is: only the names the run calls are renamed, each losing its underscore, and the calls to them inside the module. The module imports `from . import halts, layout, platform`, as the home does, and its `mflib.halts.holds` reads `halts.holds`.

### D3

A test reaches a moved name as `workerlog.<name>`. The patch of `_headroom` in `Run.codex_ready`'s globals becomes a patch of `workerlog.headroom`, which the conductor reads by attribute at each call.

### D4

`cost_of` keeps counting a Codex log at `0.0`, and `tokens_of` keeps taking a Codex log's turns before a Claude `result`. The pins hold both as they stand.

### D5

The pins are unit cases of `tests/test_workerlog.py`, written while the readers stand in the conductor. They reach the conductor's loaded globals, as the cases of `tests/test_conduct.py` do, and phase 2 moves their reach with the others.

### D6

`THREAT_MODEL.md` stays: `skills/mflib/*` is one glob, and `_stamp` and `_quota` stay in the conductor.

### D7

The phases are those of [tasks](tasks.md). The CHANGELOG entry of each phase is the build's, not a task. The living requirement is folded by the release, not by a task.

### D8

A phase ends on `make check`. `make gate`, 690–800 s, is the close's.

### D9

The models are the brief's, `models.toml` the conductor's.

### D10

Phase 2 adds to `docs/modules.md` the row `skills/mflib/workerlog.py | home | halts.py, layout.py, platform.py`, and `workerlog.py` last in the conductor's names cell, after `statuslog.py`. Phase 3 adds the module to the prose line of the `home` layer. This moves the row [D7](#d7) puts in phase 3 into phase 2.

### D11

The requirement says what the module holds, what it imports, that each reader reads both formats, and that the conductor keeps no copy and keeps its writers. Its scenarios are the pins that carry a behaviour a person can name.

## Tests

The change adds unit tests and removes none. It adds no end-to-end test, so no engine runs it twice (`T1`). Phase 2 moves the line by which `tests/test_conduct.py`, `tests/test_budget.py`, `tests/test_halt_pins.py` and `tests/test_workerlog.py` reach a moved name, and no assert changes (`T5`); `tests/test_structure.py` runs unedited.

| layer | added | removed | the command that counts it |
|---|---|---|---|
| unit | the cases of `tests/test_workerlog.py` | none | `uv run pytest tests/test_workerlog.py --collect-only -q` |
| end-to-end | none | none | `uv run pytest tests/test_conduct.py --collect-only -q -m slow` |

No test is deleted or merged, so the `I16` table is empty: **None.**

A reader no case held at the base is pinned in phase 1: `lacked`'s Codex side, `cost_of`'s refusal of a non-finite or a negative cost, and `tokens_of`'s order on a log holding both formats.

## Dependencies

None.

## Risks / Trade-offs

- A call the move misses is a name the conductor no longer binds; `ruff check` fails it as an undefined name, and a test reaches the call.
- An import the move leaves unused in the conductor fails `ruff check`; the build takes out each, if any.
- The reach lines of `tests/test_workerlog.py` change in phase 2. A pin that reached `conduct["_windows"]` reaches `workerlog.windows`, so a rename slip fails the case that pins it.
- The module is the shared home, so a surface of the threat model matches by its glob, and no edit of the model is due ([D6](#d6)).

## Verdict

Ready to build, in the phases of [tasks](tasks.md): the pins, the readers, the record.
