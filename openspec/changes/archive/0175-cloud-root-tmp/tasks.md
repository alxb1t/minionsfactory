# Cloud root tmp — tasks

One phase: the layout tests of `beneath` on made-up paths, per [D1](design.md#d1).

## Progress

- [x] 1 — Tests · moderate

## 1 — Tests

- [x] 1.1 In `tests/test_layout.py`, rewrite `test_beneath_gives_a_path_with_no_minions_itself` to take no argument and assert `layout.beneath(Path("/r/runs")) == (Path("/r/runs"), ())`, per [D1](design.md#d1).
  Verify: `uv run pytest -q -p no:cacheprovider tests/test_layout.py -k test_beneath_gives_a_path_with_no_minions_itself` exits `0`.
- [x] 1.2 In `tests/test_layout.py`, rewrite `test_factory_pick_beneath_stops_at_the_local_part` to take no argument and give `layout.beneath` `Path("/r/.factory/local/runs")`, expecting `(Path("/r"), (".factory", "local", "runs"))`, then `Path("/r/.factory/debt")`, expecting itself and `()`, per [D1](design.md#d1).
  Verify: `uv run pytest -q -p no:cacheprovider tests/test_layout.py -k test_factory_pick_beneath_stops_at_the_local_part` exits `0`.
- [x] 1.3 Run `tests/test_layout.py` with `TMPDIR` under the worktree's ignored `.factory/local`, per [D2](design.md#d2). Before the edits of 1.1 and 1.2 this run fails on exactly the tests of 1.1 and 1.2.
  Verify: `mkdir -p .factory/local/tmp` exits `0`, then `env TMPDIR=.factory/local/tmp uv run pytest -q -p no:cacheprovider --noconftest tests/test_layout.py -k beneath` exits `0`.
