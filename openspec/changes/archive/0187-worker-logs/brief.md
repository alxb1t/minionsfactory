# worker logs · a minor · hard · 2026-12-12

**The worker logs' readers, out of the conductor, in one home module**

At 6bea6b72, 2026-12-12.

Roadmap row 9, no draft, planned under `decide=recommended`. Numbers go on at Q436, after 8b's Q435. Row 9 is split
in three (Q436); this brief cuts the first, `worker-logs`. Each line below that names a function the version takes
out of the conductor says so: the plan check reads this brief's copy.

## Facts

### The record

- The plan's target: `conduct.py` is the run loop, and the executor and the worker host live outside it (`docs/refactoring/plan.md:19`, `docs/refactoring/plan.md:28` at `6bea6b72`)
- The recipe for an executor names the conductor's `argv`, `_executor_missing`, `_codex_denied`, `_codex_limit` and `usage_limit`, and says the port becomes one home module once the home holds it (`docs/recipes.md:105-123` at `6bea6b72`)
- The module map's home rows hold no worker module; the conductor's row is one line (`docs/modules.md:12`, `docs/modules.md:62` at `6bea6b72`)
- D83 names the executor and the host among the seams; D110 and D111 are the git runner's; the highest decision is D111 (`docs/decisions.md:65`, `docs/decisions.md:212` at `6bea6b72`)
- The executors are one tuple in the home, `EXECUTORS`, which the conductor re-binds (`skills/mflib/line.py:54`, `skills/mf-ship/scripts/conduct.py:227` at `6bea6b72`)

### The readers

- The conductor reads a worker's log in pure functions over a path: `_text`, `_call`, `_item`, `_codex_denied`, `denials`, `_blocks`, `lacked`, `first_turn`, `_count`, `_codex_limit`, `usage_limit`, `Window`, `_thread_id`, `_rollout`, `_number`, `_windows`, `_next_clock`, `_reset_at`, `_headroom`, `tokens_of`, `cost_of` and `mcp_started`, each removed from the conductor by this version (`skills/mf-ship/scripts/conduct.py:4013-4405`, `skills/mf-ship/scripts/conduct.py:4451-4476` at `6bea6b72`)
- Of the conductor's names they use only four constants, `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`, each moved with them (`skills/mf-ship/scripts/conduct.py:94-95`, `skills/mf-ship/scripts/conduct.py:245`, `skills/mf-ship/scripts/conduct.py:264` at `6bea6b72`)
- Each reader tells the two log formats apart inside one body: a Codex `item.completed`, `turn.completed`, `turn.failed` or `thread.started` event against a Claude `assistant`, `tool_result` or `result` event (`skills/mf-ship/scripts/conduct.py:4066-4092`, `skills/mf-ship/scripts/conduct.py:4134-4209`, `skills/mf-ship/scripts/conduct.py:4344-4377` at `6bea6b72`)
- Beside them the conductor writes: `_stamp` sets a findings file's `model:` and `tokens:`, `_quota` appends a Codex log's `mf.quota` line, `_until` formats a reset; they stay (`skills/mf-ship/scripts/conduct.py:4408-4448` at `6bea6b72`)
- The run calls the private readers by name: `Run.limit` the reset, `Run.fix` and `Run.codex_ready` the headroom, `Run.worker` the windows of the rollout, `_quota` the thread, the rollout and its windows (`skills/mf-ship/scripts/conduct.py:4880`, `skills/mf-ship/scripts/conduct.py:5185`, `skills/mf-ship/scripts/conduct.py:5238`, `skills/mf-ship/scripts/conduct.py:5309`, `skills/mf-ship/scripts/conduct.py:4422-4423` at `6bea6b72`)
- No production file imports a reader; the viewer loads the conductor for its stage readers only (`skills/mf-ui/scripts/viewer.py:46` at `6bea6b72`)

### The tests

- Tests reach the readers through the conductor's loaded globals, `conduct["denials"]`, `conduct["_windows"]` and the like, and one patches `_headroom` in the conductor's globals (`tests/test_conduct.py:15952-16106`, `tests/test_conduct.py:16844`, `tests/test_budget.py:38`, `tests/test_halt_pins.py:211-219` at `6bea6b72`)
- About ten cases cover the readers: no case holds `lacked`'s Codex side, `cost_of`'s refusal of a non-finite or negative cost, or `tokens_of`'s order when a log holds both formats (`tests/test_conduct.py:16394-16424`, `tests/test_budget.py:38-69` at `6bea6b72`)
- The mutation run over `conduct.py:3764-4483` against `tests/test_conduct.py` exited 2: the suite did not pass unmutated in a copy inside 300 s, so no mutant was tried (`tests/test_conduct.py:1` at `6bea6b72`)

### Copies that disagree

- The run's budget counts a Codex log at $0, a living requirement; the metrics readers price a Codex log from `prices.toml`, each its own copy (`skills/mf-ship/scripts/conduct.py:4380-4405`, `openspec/specs/sdd/spec.md:8258`, `scripts/metrics/run.py:193-215`, `skills/mf-review-metrics/scripts/review_metrics.py:678-705` at `6bea6b72`)
- On a log holding both formats the conductor's tokens take Codex's first; the metrics readers take the `result` event's (`skills/mf-ship/scripts/conduct.py:4377`, `scripts/metrics/run.py:224`, `skills/mf-review-metrics/scripts/review_metrics.py:717` at `6bea6b72`)

### Why the start side waits

- The start side, `argv`, `worker_settings`, `sandboxed` and `work`, uses the conductor's `Stop`, `_folder_fd`, `_operator_env`, `_common_dir`, `reach`, `ship_lines`, `_refused` and `_unentered`, the last two spelling `.minions/runs/` (`skills/mf-ship/scripts/conduct.py:3577-3654`, `skills/mf-ship/scripts/conduct.py:3773-3884`, `skills/mf-ship/scripts/conduct.py:3961-4010`, `skills/mf-ship/scripts/conduct.py:2882-2900` at `6bea6b72`)
- The structure rules' lists only shrink, and `LAYOUT_SITES` and `OS_NAMES` hold one conductor pair each (`tests/test_structure.py:50-62`, `docs/refactoring/plan.md:42` at `6bea6b72`)

### The threat model

- The trust boundary says the conductor parses a Codex worker's JSON log, and `conduct.py` stamps a findings file's `model:` and `tokens:` and appends a Codex log's `mf.quota` line (`./THREAT_MODEL.md:41-47` at `6bea6b72`)
- The surface `skills/mflib/*` is one glob, the shared home, whatever file it holds (`./THREAT_MODEL.md:186` at `6bea6b72`)

### Checks (Step 3)

- Debt: 35 cards, past the paydown line of ten; the plan's rule 7 says no paydown first. `0000·U1` fires on any version that opens the conductor: row 13. `0178·R3`, `0178·R4` and `0178·R5` fire on any gate: row 14. `0181·S2` and `0186·R3` fire on a change weighed against the threat model: neither is about the readers, and none is paid here (`.factory/debt/0000-U1.md:11`, `.factory/debt/0181-S2.md:11`, `.factory/debt/0186-R3.md:11` at `6bea6b72`)
- Metrics past their watch: `converge-adversarial-reading-set` 10,876 of 10,500, `dependencies` 2 of 0, `broken-references` 4 of 0, `open-backlog-cards` 33 of 10; none is this version's (`metrics/changes/0186-git-hardened.json:19`, `metrics/catalogue.toml:32` at `6bea6b72`)
- The bump: a home module and a decision, a minor (`./AGENTS.md:25-26` at `6bea6b72`)
- No package: the readers are `json`, `math`, `re` and `pathlib` (`skills/mf-ship/scripts/conduct.py:4013-4405` at `6bea6b72`)
- The gate ran 688–797 s in 0186, past the plan check's 600 s for one Verify command; 0186's phase 6.1 halted on it (`skills/mf-converge/scripts/plan_check.py:35` at `6bea6b72`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q436 | Row 9 in three versions. **`worker-logs`** (9a), a pure move: the readers into the home. **`worker-start`** (9b), `after: worker-logs`: the start side, `argv`, its settings, the trust and temp folders, `sandboxed`, `work` and `_executor_missing`, into the home, with what they need of the conductor. **`executor-adapter`** (9c), `after: worker-start`: claude and codex behind one interface, each reader's and the start's two branches as two adapters. The roadmap row is done when 9c archives | Mine, recommended: the readers move alone, on four constants; the start side drags the conductor's `Stop` and helpers and a `.minions/runs/` text whose list may not grow, a version of its own; the interface is a change, judged apart from the moves (rule 1) |
| Q437 | 9a's module is `skills/mflib/workerlog.py`. It takes the readers of the Facts and the four constants, `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS`. The five the run calls are public there: `_thread_id`, `_rollout`, `_windows`, `_reset_at` and `_headroom` each renamed in the home to `thread_id`, `rollout`, `windows`, `reset_at` and `headroom`; the rest keep their names. `_stamp`, `_quota` and `_until` stay in the conductor | Mine, recommended: no private name crosses a file (the structure rule); the conductor keeps its writes, so the threat model's words on who stamps and appends stay true |
| Q438 | The conductor calls `workerlog.<name>` and keeps no moved name bound. A test reaches a moved name through the home module; the one patch of `_headroom` in the conductor's globals patches the home module's `headroom` instead. No assert changes | Mine, recommended: the plan's rule 4; the git runner's precedent |
| Q439 | The copies that disagree are not made to agree here: the budget's $0 for a Codex log is a living requirement, and the metrics readers do not move in 9a; the order of a log holding both formats is a fact for 9c | Mine, recommended: rule 6 asks agreement of copies of one rule before they move; the budget and the metrics price are two rules, and neither metrics copy moves |
| Q440 | No mutation run fed this plan (exit 2), so phase 1 holds the readers by literal pins (rule 3), in `tests/test_workerlog.py`: each reader on a literal log of each format — `denials` on each of the three Claude denial texts and a Codex refusal; `lacked` on Claude's `MISSING` error and on a Codex log; `first_turn` on each; `usage_limit`'s texts with `resets` and with `try again at` and `in`; `windows`, `reset_at` and `headroom` from a literal rollout; `tokens_of` on each format and on a log holding both; `cost_of` on a missing, a non-finite and a negative cost; `mcp_started` on each; the four constants as literals | Mine, recommended: the plan's rule 3, where the run could not try a mutant |
| Q441 | `THREAT_MODEL.md` is not edited: the glob `skills/mflib/*` holds the new module, the conductor still parses the log through the home, and `_stamp` and `_quota` stay. The cards on the threat model's words stand | Mine, recommended: a move with no change to a surface or a boundary; the cards are about merges and hooks, not the readers |
| Q442 | 9a's phases: 1 pins · moderate — the cases of Q440; 2 the readers · moderate — `skills/mflib/workerlog.py`, the conductor's calls and the tests' reach moved to it; 3 the record · moderate — D112, `docs/modules.md`'s row for the module and the conductor's names cell, `docs/recipes.md`'s executor recipe naming the home's readers, the spec delta of every living requirement that names a moved reader's file, CHANGELOG | Mine, recommended: the plan's rule 1 |
| Q443 | No structure list grows: the readers hold no `.minions` text, OS word or git call; each phase's Verify runs `make check` and the structure test, and no task's Verify runs `make gate`, which the close runs | Mine, recommended: rule 8; the gate's 690–800 s is past the plan check's 600 s, as 0186's 6.1 showed |
| Q444 | A minor, `debt: none`, `decide: recommended`; models as 8a's Q428: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 8a's shape |
| C1 | decided by the cutter: the module map's table rows, the module's and the conductor's names cell, go in phase 2 with the file; phase 3 keeps the map's prose line | `check_map` of `tests/test_structure.py` fails a file with no row, and phase 2 must end on a green `make check` |
| C2 | decided by the cutter: no living requirement names a moved reader's file as the one that reads, so the spec delta adds one requirement, as 0185's did for the git runner; it modifies none | the requirements on a usage limit, the quota line and the budget say what `conduct.py` does, and it still does it, through the home |

## Dependencies

None.

## Phases

```
1  pins          · moderate  each reader on literal logs of both formats; the four constants (Q440)
2  the readers   · moderate  skills/mflib/workerlog.py; the conductor's calls and the tests' reach moved to it (Q437, Q438)
3  the record    · moderate  D112, the module map, the executor recipe, the spec delta, CHANGELOG (Q442)
```

## Not in this

- **`worker-start` (9b)** and **`executor-adapter` (9c)**: their own briefs, from this one, each planned after the one
  before ships; Q436 settles their scope, their facts read at that `main`.
- The metrics readers' copies of the cost and token reads (Q439).
- `THREAT_MODEL.md` (Q441).
- `0000·U1`: row 13. The other cards: row 14.

## For the cut

1. **worker-logs** · minor · after: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase;
     `uv run pytest tests/test_workerlog.py tests/test_budget.py tests/test_halt_pins.py tests/test_structure.py -n auto -q` passes;
     `git grep -n -E '^def (denials|lacked|first_turn|usage_limit|tokens_of|cost_of|mcp_started)\(' -- skills/mf-ship/scripts/conduct.py` exits 1, each reader removed from the conductor
