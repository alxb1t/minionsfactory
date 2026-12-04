---
bump: patch
version: v0.138.1
---

# CI's root job runs the gate as the cloud VM does

CI's `root` job runs the gate on a root-owned copy, with uv's Python under `/opt` and `TMPDIR` outside `/tmp`, so it goes green; the tests' git config turns off git's automatic upkeep.

Reading map: [design](design.md) holds the job's text, the pin of its shape and the git config, [tasks](tasks.md) holds the phases: the job with its pin and the corrected record, then the git config.

## Why

The `root` job of v0.138.0 was red twice. The runner's `sudo` ignores `-E`, so the gate ran with `HOME=/root`, no `TMPDIR`, and the venv's Python in the folder of the user `runner`. Under bubblewrap as root that folder is unreadable: Python dies `No module named 'encodings'`, and `test_a_free_version_ships_past_a_blocked_chain` goes build, repair, rescue.

A throwaway run with every file root's was green but for the pin on `"sudo -E"`.

In the same root gate the mtime of the folder `test_the_projector_writes_nothing` snapshots moved, though the test passed alone every time. Git may start automatic upkeep in the background after a commit; the tests' git config does not turn it off.

## What Changes

- `.github/workflows/ci.yml`: the `root` job copies the checkout to `/root/mf`, makes it root's, makes `/root/mf-tmp`, and runs `uv sync --locked` then `make gate DIFF_BASE=origin/main` there under `sudo env` with `PATH` kept and no `-E`.
- `tests/test_cloud_setup.py`: `test_the_versions_are_the_repositorys` pins that step's shape in place of `"sudo -E"`, and a new test shows the pin fails on a job that keeps `sudo -E` or runs in the runner's checkout.
- `tests/conftest.py`: the per-test git config holds `gc.auto = 0` and `maintenance.auto = false`; `tests/test_guardrails.py` reads both back.
- `docs/decisions.md`: D95 says the `root` job runs on a root-owned copy with uv's Python under `/opt` and `TMPDIR` outside `/tmp`.
- Requirement `The gate passes as root` (modified): its last sentence and its CI scenario say the same.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: `The gate passes as root` states how the `root` job holds its files, and has a scenario for the pin.

## Impact

Files: `.github/workflows/ci.yml`, `tests/test_cloud_setup.py`, `tests/conftest.py`, `tests/test_guardrails.py` and `docs/decisions.md`.

`.github/workflows/ci.yml` is a gate file; the person approved the edit on 2026-12-04 ([D1](design.md#d1)). The `gate` and `macos` jobs stand. No skill, script, conductor code or decision id changes.

## Not in this change

- The cloud environment, the probe and the run kit.
- `test_a_usage_limit_at_the_probe_is_no_refusal`: probe 8b reads it.
- The conductor, its sandbox and `mflib.platform`: unchanged.
- A new decision: a patch adds none.
- `test_the_projector_writes_nothing` keeps comparing every path under its folder, `.git/objects` included.
