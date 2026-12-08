---
bump: patch
version: v0.139.1
---

# Cloud root tmp

The layout tests of `beneath` pass wherever the temp folder lies, so a worker whose `TMPDIR` is under the primary's `.factory/local` builds green.

Reading map: [design](design.md) holds the decisions and the test cost, [tasks](tasks.md) holds the one phase.

## Why

A Claude worker on a cloud machine runs with `TMPDIR` set to the run directory's `tmp` folder, inside the primary's `.factory/local`. The suite's temp folders follow `TMPDIR`, so `tmp_path` then lies under a run folder.

`beneath` walks a path's parts up to the nearest `.minions` or `.factory/local`. `test_beneath_gives_a_path_with_no_minions_itself` and `test_factory_pick_beneath_stops_at_the_local_part` give it a path under `tmp_path` and expect the path itself back. With `tmp_path` under `.factory/local`, `beneath` finds that run folder first and both fail.

Probe 8 halted `0175-cloud-tag` at build phase 1 on them. `beneath` reads no disk, so the fix is in the tests.

## What Changes

- `test_beneath_gives_a_path_with_no_minions_itself` gives `beneath` `Path("/r/runs")` in place of `tmp_path / "runs"`.
- `test_factory_pick_beneath_stops_at_the_local_part` gives `beneath` `Path("/r/.factory/local/runs")` and `Path("/r/.factory/debt")` in place of paths under `tmp_path`.
- No requirement of a spec changes; the change holds no delta and says so with `skip_specs: true`.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None.

## Impact

`tests/test_layout.py` alone, and the changelog entry the build writes. No skill, script or `beneath` line changes.

## Not in this change

- `beneath` itself: it is right for a path under a run folder.
- Where a worker's `TMPDIR` lies.
- The `.minions/runs/` words of `conduct.py`'s messages, `detached.log`'s halt line among them: card `0000·U1`'s.
