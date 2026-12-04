# CI's root job runs the gate as the cloud VM does — design

The `root` job gets a root-owned copy, uv's Python under `/opt` and a `TMPDIR` outside `/tmp`; a pin holds its shape; the tests' git config turns off git's automatic upkeep. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

D95 of `docs/decisions.md` has CI's `root` job run `make gate` as root. At `e1844e31` the job runs `sudo -E env "PATH=$PATH" make gate DIFF_BASE=origin/main` in the runner's checkout. The runner's `sudo` answers `preserving the entire environment is not supported, '-E' is ignored`, so the gate runs with `HOME=/root`, no `TMPDIR`, and tests under `/tmp`.

The venv's Python is then uv's under a folder of the user `runner`. Bubblewrap as root cannot read that folder: `No module named 'encodings'`, and the conductor's gate is red in 0 s. `test_a_free_version_ships_past_a_blocked_chain` (`tests/test_conduct.py`) runs real bubblewrap and goes build, repair, rescue.

Runs of a throwaway branch showed the way out: the checkout copied to `/root/mf` and owned by root, uv's Python at `/opt/uv-python`, `TMPDIR=/root/mf-tmp`. The gate was green but for the pin `assert "sudo -E" in ci`, and the real-sandbox tests ran instead of skipping.

`test_the_projector_writes_nothing` snapshots every path under its folder, `.git/objects` included. In the root gate the folder's mtime moved; the test passed alone every time. The tests' git config holds only `useConfigOnly`, so a commit in a test may start `git gc --auto` in the background.

## Goals / Non-Goals

Goals:

- The `root` job goes green on a runner, with the files a cloud machine has.
- A test fails on a `root` job that goes back to `sudo -E` or the runner's checkout.
- A commit in a test leaves no background upkeep.

Non-Goals: see `## Not in this change` of [the proposal](proposal.md).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The `root` job copies the checkout to `/root/mf`, makes it root's, makes `/root/mf-tmp`, and runs the sync and the gate there under `sudo env` | the throwaway run of `ed137a9f` passed the gate this way; it is how the cloud VM holds its files | `sudo -E`, which the runner's sudo ignores; the runner's checkout, whose Python folder root cannot read under bubblewrap |
| [D2](#d2) | `test_the_versions_are_the_repositorys` pins the step's shape in place of `"sudo -E"`; a new test shows the pin fails | the old pin held the text that failed | a pin on `"sudo -E"`; no test of the pin |
| [D3](#d3) | The tests' git config holds `gc.auto = 0` and `maintenance.auto = false`; `test_the_projector_writes_nothing` stays whole | the race is not proven, but the change costs nothing | dropping `.git/objects` from the snapshot, which weakens the test |
| [D4](#d4) | D95's text and the requirement `The gate passes as root` are corrected; no decision is added | a patch may modify a requirement to correct it, and adds no decision | a new decision id |

### D1

Settled at the plan as Q12. The person approved the `ci.yml` edit on 2026-12-04 (Q15). Covers the `root` job; the `gate` and `macos` jobs stand.

The `root` job keeps its steps through `Allow user namespaces for bwrap`. Its last step, `Gate as root`, becomes these steps:

```yaml
      - name: Copy the checkout to root
        run: |
          sudo cp -a "$GITHUB_WORKSPACE" /root/mf
          sudo chown -R root:root /root/mf
          sudo mkdir /root/mf-tmp

      - name: Gate as root
        run: |
          sudo env "PATH=$PATH" MF_REQUIRE_SANDBOX=1 TMPDIR=/root/mf-tmp \
            UV_PYTHON_INSTALL_DIR=/opt/uv-python UV_PYTHON_PREFERENCE=only-managed \
            UV_PYTHON=3.12 UV_CACHE_DIR=/root/uv-cache \
            UV_PROJECT_ENVIRONMENT=/root/mf/.venv \
            sh -ec 'cd /root/mf && uv sync --locked && make gate DIFF_BASE=origin/main'
```

`env "PATH=$PATH"` keeps the path `sudo` resets; the other settings reach root through `env`, not `-E`. `cp -a` keeps `.git`, so `origin/main` resolves for `DIFF_BASE`. The runner's own checkout is never run as root.

### D2

Settled at the plan as Q12. The pin reads the `root` job, from its `  root:` line to the next job's line, with each backslash-newline and the indent after it joined into one space. It holds, in that text, each of these, and no `sudo -E`:

| fragment |
|---|
| `sudo cp -a "$GITHUB_WORKSPACE" /root/mf` |
| `sudo chown -R root:root /root/mf` |
| `sudo mkdir /root/mf-tmp` |
| `sudo env "PATH=$PATH"` |
| `MF_REQUIRE_SANDBOX=1` |
| `TMPDIR=/root/mf-tmp` |
| `UV_PYTHON_INSTALL_DIR=/opt/uv-python` |
| `UV_PYTHON_PREFERENCE=only-managed` |
| `UV_PYTHON=3.12` |
| `UV_CACHE_DIR=/root/uv-cache UV_PROJECT_ENVIRONMENT=/root/mf/.venv` |
| `cd /root/mf && uv sync --locked && make gate DIFF_BASE=origin/main` |

The row of `UV_CACHE_DIR` crosses a line break in [D1](#d1)'s text, so the joining is held by it. The job holds `make gate` once, in the last row; a second use of it is a run in the runner's checkout, and the helper returns `make gate` for it.

The pin is a helper in `tests/test_cloud_setup.py`. It takes the text of `ci.yml`, slices the job itself, and returns the fragments the job lacks, with `sudo -E` when the job holds it and `make gate` when the job holds that text more than once. `test_the_versions_are_the_repositorys` asserts it returns an empty list for the real file.

The case test applies it to the real text, changed as each case says:

| case | change | the helper returns |
|---|---|---|
| keeps `sudo -E` | `sudo env "PATH=$PATH"` becomes `sudo -E env "PATH=$PATH"` | a list holding `sudo -E` |
| runs in the runner's checkout | `cd /root/mf && ` is taken out | a list of the last row alone |

### D3

Settled at the plan as Q13. `isolated_home` in `tests/conftest.py` writes `[gc]` with `auto = 0` and `[maintenance]` with `auto = false` after `[user]`, into the test's global git config. Covers that file alone; the conductor's own git calls are exempt, and the conductor's config guard reads the repo's own config, not the global one. The readback is a step of `test_the_isolation_fixture_holds_home_under_tmp_path` in `tests/test_guardrails.py`, which already reads `user.useConfigOnly` there.

### D4

Settled at the plan as Q14.

D95 is edited in `docs/decisions.md`, where it lives: its bold paragraph says the `root` job runs the gate as root on a root-owned copy of the checkout, with uv's Python under `/opt` and `TMPDIR` outside `/tmp`, as the cloud VM holds its files. Its Why, Accepts and Rejected stand. The delta of [the spec](specs/sdd/spec.md) states the same in the requirement and adds one scenario.

## Tests

Layer: unit. No test is added at a higher layer, and no end-to-end run is added.

| command | now | after |
|---|---|---|
| `grep -c "^def test_" tests/test_cloud_setup.py` | `15` | `16` |

- **Added:** `test_the_root_job_pin_fails_on_sudo_e_or_the_runners_checkout` in `tests/test_cloud_setup.py`, the pin's case, a unit test of the guard (T6).
- **Changed:** `test_the_versions_are_the_repositorys` in `tests/test_cloud_setup.py` pins the job's shape; `test_the_isolation_fixture_holds_home_under_tmp_path` in `tests/test_guardrails.py` reads back the keys `tests/conftest.py` writes.
- **Removed:** no test is deleted or merged, so there is no table for T5.
- **Kept whole:** `test_the_projector_writes_nothing` and its `_snapshot`, which still compare every path under the test's folder.

## Dependencies

None.

## Risks / Trade-offs

- The gate runs as root on `/root/mf` only in CI, so the job's first green run is the proof; the throwaway run of `ed137a9f` is the evidence it will pass.
- The race is not proven: the projector test passed alone every time. If the folder's mtime moves again, the cause is elsewhere, and a later change finds it.
- If the projector test still fails in the root gate after the first green `ci.yml` run, D95's text is still true of the job, and the cause is for a later change.
- The job adds a copy of the checkout, a few seconds.

## Verdict

Ready to build, each phase ending on a green `make check`.
