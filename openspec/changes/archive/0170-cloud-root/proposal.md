---
bump: minor
version: v0.138
---

# Cloud root

MinionsFactory's gate passes as root, as in the claude.ai/code VM: the tests that lean on a file mode or a shared `/tmp` stop leaning on it, and `zizmor` stays offline.

Reading map: [design](design.md) holds the decisions, the test cost and the CI job's text, [tasks](tasks.md) its phases: the mode tests, the sandbox stand-in and `/tmp` tests, the gate and the decision.

## Why

The first probe of MF in the claude.ai/code VM (attempt 8a) ran the gate as root and read each failure as the VM's, none as the code's:

- A test that makes a file or folder unreadable or read-only and expects a refusal gets none: root ignores a file mode.
- The sandbox stand-in of `tests/fake_worker.py` is `mark.chmod(0o400)`, so every stubbed probe halts `runs unsandboxed` as root. Most of the failures of `tests/test_conduct.py` are this one line.
- `test_a_host_socket_is_out_of_reach` and `test_the_private_folders_are_the_commands_own` make the host's listener under `/tmp`, which is read-only when the gate itself runs inside `conduct.py sandboxed`.
- `zizmor` audits online when `GH_TOKEN` or `GITHUB_TOKEN` is set, and got `401 Unauthorized`.

No production code leans on a mode refusing access. Nothing in CI runs the gate as root, so a new test that leans on a mode comes back unseen until the next cloud probe.

## What Changes

- `tests/conftest.py` gains one helper that says whether this process is refused a file of mode 0, and one skip every mode test calls; the inline skips of `test_s_a_config_folder_of_mode_0500_reads_and_a_file_of_mode_0_stops` and `test_a_record_nobody_can_read_names_nothing` move onto it.
- The tests that expect a refusal from a file mode skip on it: `tests/test_kept.py`, `tests/test_kept_pins.py`, `tests/test_pinfiles_pins.py`, `tests/test_review_metric_pins_runs.py`, `tests/test_debt_pins_converge.py`, `tests/test_upgrade.py` and `tests/test_conduct.py`.
- The sandbox stand-in of `tests/fake_worker.py` refuses the gate's write to the probe's mark by a folder at the mark, not a mode.
- `_host_socket` of `tests/test_sandboxed.py` skips where `/tmp` is not writable.
- The gate's `zizmor` line gains `--offline`.
- `.github/workflows/ci.yml` gains a `root` job that runs the gate as root.
- D95 records that the gate passes as root and CI's root job proves it.
- Requirement `The gate passes as root` is added.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `sdd`: the gate passes as root.

## Impact

- Gate files: `Makefile` and `.github/workflows/ci.yml`, approved by the person.
- Tests: `tests/conftest.py`, `tests/fake_worker.py`, `tests/test_guardrails.py`, `tests/test_sandboxed.py`, `tests/test_cloud_setup.py`, `tests/test_kept.py`, `tests/test_kept_pins.py`, `tests/test_pinfiles_pins.py`, `tests/test_review_metric_pins_runs.py`, `tests/test_debt_pins_converge.py`, `tests/test_upgrade.py` and `tests/test_conduct.py`.
- Record: `docs/decisions.md`.
- No product script changes.

## Not in this change

- The probe check, the conductor's sandbox and `mflib.platform`: unchanged.
- A non-root user in the cloud environment, and the run kit.
- `test_a_usage_limit_at_the_probe_is_no_refusal`: its lead is the stub's probe, and the next cloud probe says whether this change cleared it.
- `test_the_script_runs_as_a_program`'s one red under load.
- The `make -i` red-gate tests: the probe's own way of running, not MF's.
- Bumping `mf-cloud-probe` to the tag and running the next probe: the operator's step after the release.
