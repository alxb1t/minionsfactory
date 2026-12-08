# Cloud root tmp — design

The layout tests of `beneath` stop depending on where the temp folder lies. Verdict: ready to build, in the phase of [tasks](tasks.md).

## Context

`beneath` in `skills/mflib/layout.py` splits a path at its nearest `.minions` or `.factory/local` part and returns the root above it, else the path itself. It reads no disk.

`mflib.layout.run_dir(primary) / "tmp"` is a Claude worker's `TMPDIR` in `skills/mf-ship/scripts/conduct.py`, inside the primary. The suite's `tmp_path` follows `TMPDIR` through pytest's base temp, so on that worker it lies under `.factory/local`.

`test_beneath_gives_a_path_with_no_minions_itself` and `test_factory_pick_beneath_stops_at_the_local_part` in `tests/test_layout.py` assert that a path under `tmp_path` with no run folder of its own is its own root. Under a `.factory/local` temp folder `beneath` stops at that folder and both fail. Their siblings `test_beneath_splits_a_path_below_minions` and `test_beneath_takes_the_nearest_minions` assert that the nearest run folder wins, and pass wherever `tmp_path` lies.

## Goals / Non-Goals

- Goal: both tests pass with `TMPDIR` under the worktree's own ignored `.factory/local`.
- Non-goal: any change to `beneath`, to the worker's `TMPDIR`, or to `conftest.py`'s base temp.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The layout tests of `beneath` named in [tasks](tasks.md) give it made-up absolute paths, not `tmp_path` | `beneath` reads no disk, so a made-up path answers the same on every machine | Move the base temp in `tests/conftest.py`: it touches every test; change the worker's `TMPDIR`: it is the sandbox's |
| [D2](#d2) | Acceptance runs `tests/test_layout.py` with `TMPDIR` under the worktree's `.factory/local` | It is the cloud's case on any machine | Run only `make check`: it passes before the fix, wherever the temp folder lies |
| [D3](#d3) | One phase, `tests` | The edit is a few lines of one file | Split phases: nothing to prove between them |
| [D4](#d4) | A patch, after none, no debt, `decide: recommended`; converge runs both checkers | A ledger row comparable with 0172's and 0173's | None |

### D1

The first test:

```
before:  assert layout.beneath(tmp_path / "runs") == (tmp_path / "runs", ())
after:   assert layout.beneath(Path("/r/runs")) == (Path("/r/runs"), ())
```

The second test gives `beneath` `Path("/r/.factory/local/runs")` and expects `(Path("/r"), (".factory", "local", "runs"))`, then gives it `Path("/r/.factory/debt")` and expects that path with `()`. Neither test takes `tmp_path` any more. The sibling tests stay as they are.

### D2

```
mkdir -p .factory/local/tmp
env TMPDIR=.factory/local/tmp uv run pytest -q -p no:cacheprovider --noconftest tests/test_layout.py -k beneath
```

`--noconftest` and `-k beneath`: the suite's autouse fixture writes `isolated-home/.gitconfig` under each test's temp folder, and a Claude worker's sandbox on the MacBook refuses a file of that name inside the worktree, so the whole file errors at setup there; the four `beneath` tests take no fixture of the conftest's. On `8fb5c87a` this run fails on the two tests of D1 alone, 2 failed, 2 passed.

A full `make gate` under that `TMPDIR` was run on `8fb5c87a`: it failed on `test_beneath_gives_a_path_with_no_minions_itself` and `test_factory_pick_beneath_stops_at_the_local_part` alone.

### D3

The build writes the CHANGELOG entry; no task holds it (`I12`).

### D4

`mf-ship` builds the phase on the models file the queue wrote.

## Tests

The change adds no test and removes none: it rewrites the bodies of the unit tests below in `tests/test_layout.py`, so no end-to-end run is added and no `I16` table is needed. Both stay at the unit layer (`T1`).

| test | change | layer |
|---|---|---|
| `test_beneath_gives_a_path_with_no_minions_itself` | takes no `tmp_path`; made-up path | unit |
| `test_factory_pick_beneath_stops_at_the_local_part` | takes no `tmp_path`; made-up paths | unit |

## Dependencies

None.

## Risks / Trade-offs

- A made-up path shows no disk behaviour. `beneath` has none, so nothing is lost.
- Other tests may assume `tmp_path` lies outside a run folder. The acceptance run covers `tests/test_layout.py` alone; the full gate under the same `TMPDIR` was clean but for these two.

## Verdict

Ready to build.
