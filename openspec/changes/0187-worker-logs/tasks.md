# Worker logs — tasks

The phases pin the readers on literal logs, move them into `skills/mflib/workerlog.py`, then write the record. Decisions: [design](design.md).

## Progress

- [ ] 1 — pins · moderate
- [ ] 2 — the readers · moderate
- [ ] 3 — the record · moderate

## 1 — pins

- [ ] 1.1 **HALT CHECK** The readers stand in the conductor: each of `denials`, `lacked`, `first_turn`, `usage_limit`, `tokens_of`, `cost_of` and `mcp_started` is defined there.
  Verify: `git grep -n -E '^def (denials|lacked|first_turn|usage_limit|tokens_of|cost_of|mcp_started)\(' -- skills/mf-ship/scripts/conduct.py` exits `0`.
- [ ] 1.2 Create `tests/test_workerlog.py` per [D5](design.md#d5): a docstring, `from conduct_load import conduct as _conduct`, a helper that writes events as JSON lines, and `test_constants` holding `HEADROOM` `90`, `WINDOWS` `{"primary": "5-hour", "secondary": "weekly"}`, `MISSING` `No such tool available` and `DENIALS` as literals.
  Verify: `uv run pytest tests/test_workerlog.py -k constants -q` exits `0`.
- [ ] 1.3 Pin `denials` in `tests/test_workerlog.py`, in cases named `test_denials_*`: a Claude `Read` use whose error holds each denial text the conductor lists, a Codex refused command as `Bash(<command>)`, a twin of each that is no denial, and a line that is no JSON.
  Verify: `uv run pytest tests/test_workerlog.py -k denials -q` exits `0`.
- [ ] 1.4 Pin `lacked` in cases named `test_lacked_*`: a Claude `tool_result` error that opens with `MISSING`, named by its use, one that prints the text later, a Codex log, which gives `[]`, and a line that is no JSON.
  Verify: `uv run pytest tests/test_workerlog.py -k lacked -q` exits `0`.
- [ ] 1.5 Pin `first_turn` and `usage_limit` in cases named `test_turn_and_limit_*`: `first_turn` on a Claude `assistant` event, a Codex `turn.completed` and a log with neither; `usage_limit` on a Claude `result` with `resets`, a Codex `turn.failed` with `try again at`, one with `try again in`, one with no time, a stop that is no limit, and a line that is no JSON in each log.
  Verify: `uv run pytest tests/test_workerlog.py -k turn_and_limit -q` exits `0`.
- [ ] 1.6 Pin `_windows`, `_reset_at` and `_headroom` in cases named `test_rollout_*`, from a literal rollout under a `CODEX_HOME` that is a `tmp_path` folder, with `_thread_id` and `_rollout` finding it.
  Verify: `uv run pytest tests/test_workerlog.py -k rollout -q` exits `0`.
- [ ] 1.7 Pin `tokens_of`, `cost_of` and `mcp_started` in cases named `test_spend_*`: `tokens_of` on a Codex log, a Claude log and a log holding both, which gives the Codex sum; `cost_of` on a log with no cost, a non-finite cost, a negative cost and a Codex log; `mcp_started` on a Claude `init` and a Codex `mcp_tool_call`; each with a line that is no JSON.
  Verify: `uv run pytest tests/test_workerlog.py -k spend -q` exits `0`.
- [ ] 1.8 Close the phase on the fast gate.
  Verify: `make check` exits `0`.

## 2 — the readers

- [ ] 2.1 Create `skills/mflib/workerlog.py` per [D2](design.md#d2): `HEADROOM`, `WINDOWS`, `MISSING`, `DENIALS`, `Window` and each reader of the conductor, bodies as they stand. The names the run calls lose their underscore: `thread_id`, `rollout`, `windows`, `reset_at` and `headroom`, and each call to them inside the module; the local `windows` of `reset_at` is named `held`, so it shadows nothing. `from . import halts, layout, platform`, and each `mflib.halts.`, `mflib.layout.` and `mflib.platform.` call reads `halts.`, `layout.` and `platform.`; a module docstring ending `Why: 0187-worker-logs design D2.`
  Verify: `grep -n -E '^def (thread_id|rollout|windows|reset_at|headroom)\(' skills/mflib/workerlog.py` prints a definition for each of them.
- [ ] 2.2 In `skills/mf-ship/scripts/conduct.py` add `import mflib.workerlog` after `import mflib.statuslog`, and take `HEADROOM`, `WINDOWS`, `MISSING` and `DENIALS` out. The comment above `LIMIT_WAIT` loses its clause on a window's share.
  Verify: `git grep -n -E '^(HEADROOM|WINDOWS|MISSING|DENIALS) = ' -- skills/mf-ship/scripts/conduct.py` exits `1`.
- [ ] 2.3 In `skills/mf-ship/scripts/conduct.py` take `Window` and each moved function out, `_text` to `mcp_started`, leaving `_stamp`, `_quota` and `_until`, which stand among them, as they are. `_quota` takes `before: dict[str, mflib.workerlog.Window]`. Take out each import the move leaves unused.
  Verify: `git grep -n -E '^def (denials|lacked|first_turn|usage_limit|tokens_of|cost_of|mcp_started)\(' -- skills/mf-ship/scripts/conduct.py` exits `1`.
- [ ] 2.4 In `skills/mf-ship/scripts/conduct.py` call each moved name as `mflib.workerlog.<name>`: `Run.limit`, `Run.fix` and `Run.codex_ready`, `Run.worker`, the probe and the checker probe, `_quota`, and each other call `ruff check` names as undefined.
  Verify: `uv run ruff check skills/mf-ship/scripts/conduct.py` exits `0`.
- [ ] 2.5 In `tests/test_conduct.py` reach each moved name as `workerlog.<name>`, importing `workerlog` with the file's `from mflib import` line. `_next_clock`, which keeps its name, is reached as `workerlog._next_clock`. The patch of `_headroom` in `run.codex_ready.__globals__` becomes `patched.setattr(workerlog, "headroom", headroom)`. No assert changes ([D3](design.md#d3)).
  Verify: `git grep -n -E 'conduct\["(denials|lacked|first_turn|usage_limit|tokens_of|cost_of|mcp_started|Window|_thread_id|_rollout|_windows|_next_clock|_reset_at|_headroom)"\]|__globals__, "_headroom"' -- tests/test_conduct.py` exits `1`.
- [ ] 2.6 In `tests/test_budget.py` and `tests/test_halt_pins.py` reach `cost_of` and `usage_limit` as `workerlog.<name>`, adding `from mflib import workerlog` where a file has none, and in `tests/test_workerlog.py` reach each reader and constant the same way, `_windows` as `windows`, `_reset_at` as `reset_at`, `_headroom` as `headroom`, `_thread_id` as `thread_id` and `_rollout` as `rollout`.
  Verify: `git grep -n -E '\["(cost_of|usage_limit)"\]' -- tests/test_budget.py tests/test_halt_pins.py` exits `1`.
- [ ] 2.7 In `docs/modules.md` add the row `| skills/mflib/workerlog.py | home | halts.py, layout.py, platform.py |` after the `statuslog.py` row, and `workerlog.py` last in the names cell of the `conduct.py` row ([D10](design.md#d10)).
  Verify: `uv run pytest tests/test_structure.py -q` exits `0`.
- [ ] 2.8 Run the readers' cases through the home.
  Verify: `uv run pytest tests/test_workerlog.py tests/test_budget.py tests/test_halt_pins.py tests/test_structure.py -n auto -q` exits `0`.
- [ ] 2.9 Close the phase on the fast gate.
  Verify: `make check` exits `0`.

## 3 — the record

- [ ] 3.1 In `docs/decisions.md` add the decision D112 after D111, titled *The worker logs' readers live once, in `skills/mflib/workerlog.py`*, with the Why of [D2](design.md#d2), its Accepts, its Rejected and `Amends: D83, closed with a Fix note.` Add the Fix note under D83 and D112 to the shape list of the index line.
  Verify: `grep -n -F 'D112' docs/decisions.md` prints the entry's heading and the index line.
- [ ] 3.2 In `docs/modules.md` add `the worker logs' readers, in workerlog.py` to the prose line of the home layer, after the plan files' formats.
  Verify: `grep -n -F 'in workerlog.py' docs/modules.md` prints the line.
- [ ] 3.3 In `docs/recipes.md` take the log readers out of the conductor's row of `## An executor`, and add the row `skills/mflib/workerlog.py` naming `denials`, `lacked`, `first_turn`, `usage_limit`, `tokens_of`, `cost_of`, `mcp_started` and the rollout readers, each a branch for the host.
  Verify: `grep -n 'skills/mflib/workerlog.py' docs/recipes.md` prints the new row.
- [ ] 3.4 Close the phase on the fast gate.
  Verify: `make check` exits `0`.
