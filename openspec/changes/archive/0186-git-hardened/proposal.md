---
bump: minor
version: v0.151
---

# Git hardened

Every other local git call runs through the home's runner, hooks, fsmonitor, lazy fetch and replace objects off

Reading map: [design](design.md) holds the decisions, the table of wrappers and the test cost, [tasks](tasks.md) the phases: pins, the runner with the cut, plan, build and release wrappers, converge's, the rest, the record.

## Why

0185-git-runner put one hardened runner in `skills/mflib/git.py` and moved the conductor's and integrate's calls onto it. Every other script still starts git by its own `subprocess.run`, with no hook flag, no lazy-fetch guard and no replace-objects guard, and with its own timeout, decoding and error text. A worker can write `.git` and these scripts run at the conductor's rights, so a planted hook, promisor or replace ref can run or steer them, and a new copy would come back with the next feature.

## What Changes

- The runner `run` sets `GIT_NO_REPLACE_OBJECTS=1` beside `GIT_NO_LAZY_FETCH=1` and takes an `input` for stdin.
- Each wrapper of the cut, plan, build, release, converge, mutate, review-metrics and metrics scripts, and the conductor's `_temp_folder` and `_git_input` and `pin.py`'s `_git`, calls `run`. Each keeps its name, its error type and its text; a timeout that was a traceback is the caller's own failure text.
- A bad byte in git's output reads as U+FFFD in every caller; `pin.py`'s local calls gain the runner's timeout; `awake.py` and the gate check set `LC_ALL=C` through `env`.
- A structure rule in `tests/test_structure.py` fails a new raw git call outside the home, with a list of the operator scripts that stay, which only shrinks.
- D111 records it; D110 gains a Fix note; the threat model's trust boundaries say every local call runs through the runner.
- MODIFIED requirement `One module holds the git runner`: the runner's guard and `input`, every script's call through it, and the structure rule.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: `One module holds the git runner`.

## Impact

- The runner: `skills/mflib/git.py`.
- The wrappers, per [design](design.md#the-wrappers): `skills/mf-ship/scripts/conduct.py`, `skills/mf-ship/scripts/pin.py`, `skills/mf-release/scripts/release.py`, `skills/mf-release/scripts/next_tag.py`, `skills/mf-converge/scripts/converge.py`, `skills/mf-converge/scripts/plan_check.py`, `skills/mf-converge/scripts/skip_stub.py`, `skills/mf-converge/scripts/gate_check.py`, `skills/mf-converge/scripts/gate_run.py`, `skills/mf-cut-change/scripts/cut_check.py`, `skills/mf-cut-change/scripts/cut_context.py`, `skills/mf-cut-change/scripts/cut_pre.py`, `skills/mf-cut-change/scripts/facts.py`, `skills/mf-cut-change/scripts/verify_check.py`, `skills/mf-cut-change/scripts/awake.py`, `skills/mf-build/scripts/metrics.py`, `skills/mf-plan/scripts/roadmap.py`, `skills/mf-plan/scripts/brief_check.py`, `skills/mf-mutate/scripts/mutate.py`, `skills/mf-review-metrics/scripts/review_metrics.py`, `scripts/metrics/run.py`, `scripts/metrics/conformance.py` and `scripts/metrics/debt.py`.
- Read by the structure rule, not edited: `scripts/corpus.py`, `scripts/release_tags.py`, `scripts/cloud_setup.py` and `scripts/docstrings.py`.
- The record: `docs/modules.md`, `docs/decisions.md` and `THREAT_MODEL.md`.
- The tests, per [design](design.md#tests): `tests/test_git.py`, `tests/test_pin.py`, `tests/test_structure.py`, `tests/test_integrate.py`, `tests/test_release.py`, `tests/test_next_tag.py`, `tests/test_converge.py`, `tests/test_debt_pins_converge.py`, `tests/test_plan_check.py`, `tests/test_skip_stub.py`, `tests/test_gate_check.py`, `tests/test_gate_run.py`, `tests/test_cut_check.py`, `tests/test_cut_context.py`, `tests/test_cut_pre.py`, `tests/test_facts.py`, `tests/test_verify_check.py`, `tests/test_awake.py`, `tests/test_metrics.py`, `tests/test_roadmap.py`, `tests/test_brief_check.py`, `tests/test_upgrade.py`, `tests/test_conduct.py`, `tests/test_mutate.py`, `tests/test_review_metrics.py` and `tests/test_metric_scripts.py`.
- No other living requirement names a replaced wrapper: `sdd:1252` and `sdd:7583` name the home's runner and `RUN_OPTIONS`, which hold.
- No dependency, no new station, parameter or file.

## Not in this change

- The remote door, `_outside`, `_remote` and `_scan` (Q419).
- The operator scripts that do not import the home (Q421, Q432).
- `0000·U1`: row 13. The other cards: row 14.
