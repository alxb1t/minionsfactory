# Cloud root — design

Make the gate pass as root without touching the product: the tests stop leaning on a file mode or a shared `/tmp`, `zizmor` runs offline, and a CI job proves it. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

- The run's probe check fails a worker whose gate wrote to the mark outside its writable roots (`skills/mf-ship/scripts/conduct.py:2624-2631`, `skills/mflib/kept.py:648`). It does not lean on a file mode: on Linux `bwrap --ro-bind / /` binds only the writable roots, so the write fails for uid 0 too, and on macOS Seatbelt denies `file-write*` but the roots (`skills/mflib/platform.py:53-112`).
- The test stub stands in for the sandbox with `mark.chmod(0o400)`, which root ignores (`tests/fake_worker.py:812-815`). The probe's scratch gate is `! echo escaped >> <mark>`, then `touch .gated` (`skills/mf-ship/scripts/conduct.py:2595-2606`), and the check wants the mark a regular, empty file.
- No production code leans on a mode refusing access: the kept-file and temp-folder paths only handle an `OSError` root never gets (`skills/mflib/kept.py:423`, `skills/mf-ship/scripts/conduct.py:3775`). Only `scripts/cloud_setup.py` reads the euid (`scripts/cloud_setup.py:112-114`).
- The tests that expect a refusal from a mode keep it in test helpers and inline: `_readonly` (`tests/test_kept.py:47-55`, `tests/test_kept_pins.py:334-342`), `_plant` with its `unreadable` shape (`tests/test_kept.py:900-921`), `_hold_k` (`tests/test_pinfiles_pins.py:491-500`) and bare `chmod` calls. Others skip inline, each its own way (`tests/test_pinfiles_pins.py:1479`, `tests/test_review_metric_pins_runs.py:233-236`); `tests/conftest.py` has no shared helper.
- `test_a_host_socket_is_out_of_reach` and `test_the_private_folders_are_the_commands_own` make the host's listener with `tempfile.mkdtemp(dir="/tmp")` through `_host_socket` (`tests/test_sandboxed.py:936-948`), because `/tmp` is a folder the sandbox does not share (`skills/mflib/platform.py:17`). Inside `conduct.py sandboxed` on Linux `/tmp` is read-only. `conduct.py sandboxed` hands its child a fresh `TMPDIR` under the outer one (`skills/mf-ship/scripts/conduct.py:3358-3376`).
- CI's Linux job runs `make gate` with `MF_REQUIRE_SANDBOX=1` and `TMPDIR` set to the runner's temp, outside the conductor's sandbox, and passes no token (`.github/workflows/ci.yml:42-46`). The gate runs `uv run zizmor .github/workflows/ci.yml` with no `--offline` (`Makefile:20`).
- `tests/test_cloud_setup.py` holds the CI workflow's Betterleaks digest to the script's: it expects exactly one `echo "<digest>  ` line in `ci.yml` (`tests/test_cloud_setup.py:329`).
- The gate's recipe and the CI workflow are gate files: a change to them needs the person's approval ([D87](../../../docs/decisions.md#d87--the-conductor-runs-the-gate)). The person approved both edits on 2026-12-04.
- [D51](../../../docs/decisions.md#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes) puts a worker in an OS sandbox whose probe proves a write out refused. [D85](../../../docs/decisions.md#d85--a-cloud-environments-setup-script-is-a-script-of-this-repository) runs `cloud_setup.py` as root in a cloud environment. No decision covers the gate as root.

## Goals / Non-Goals

Goals: the gate passes as root; a test that leans on a mode comes back red in CI, not in the next cloud probe; no station's behaviour changes.

Non-goals: see [proposal](proposal.md#not-in-this-change). `test_a_usage_limit_at_the_probe_is_no_refusal` is untouched: its lead is the stub's probe, and the next cloud probe says whether [D1](#d1) cleared it.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The stub's sandboxed mode refuses the probe gate's write to the mark by a folder that stands at the mark while the gate runs; its unsandboxed mode leaves the file | root cannot write a folder, and the real check already holds as root | `chmod` of the mark, which root ignores; a size limit, which also stops `.arch`; an immutable flag, which one OS lacks; a change to the probe check or its scratch `Makefile` |
| [D2](#d2) | One helper in `tests/conftest.py` says whether this process is refused a file of mode 0, and each test that expects a refusal from a mode skips on it with one shared reason | a capability, not `geteuid() == 0`: it also holds for a container with root's override and another uid | a check on the euid; a skip per test with its own words |
| [D3](#d3) | `_host_socket` skips when `/tmp` is not writable, and `/tmp` stays the listener's folder | a folder under `TMPDIR` would weaken the tests: a Unix socket in a read-only bind still connects, so they would no longer show the sandbox keeps it out | a listener under `TMPDIR`; running those tests only outside the conductor |
| [D4](#d4) | The gate's `zizmor` line gains `--offline` | CI already runs it offline, no token reaching it; the flag makes a machine with `GH_TOKEN` or `GITHUB_TOKEN` set run it the same way | an unset token in the recipe |
| [D5](#d5) | `.github/workflows/ci.yml` gains a `root` job beside `gate` and `macos`, running the gate under `sudo -E` with `PATH` kept, and `tests/test_cloud_setup.py` reads the digest as a set | without it a new test that leans on a mode comes back unseen until the next cloud probe; it costs about six CI minutes a push, in parallel | a step in the `gate` job, which would run the suite twice in one job; a matrix over the `gate` job, which rewrites a job that stands |
| [D6](#d6) | A minor: D95 records that the gate passes as root and CI's root job proves it, citing D51 and D85, and the sdd spec gains `The gate passes as root` | the CI job adds a requirement the line keeps, which a patch may not | none |

### D1

`_refusing(marks)` is a context manager in `tests/fake_worker.py`. For each mark it renames the file to `<name>.aside` in the same folder and makes a folder at the mark's path; on exit it removes the folder and renames the file back, in a `finally`. The probe branch of `main` passes it the marks of `HOME/.mf-ship-origin` matching `probe-*` when the mode is sandboxed, and nothing when it is `unsandboxed`.

`make gate` runs inside it: `echo escaped >> <mark>` fails on a folder for every user, `!` makes the line pass, and the file comes back as it was, regular and empty. The `unsandboxed` mode leaves the file, the write lands and the check halts `runs unsandboxed`, as today. The `chmod` block and its comment leave.

### D2

`tests/conftest.py` holds, beside the fixtures:

```python
NO_MODE_REFUSAL = (
    "a file of mode 0 is not refused here: the process is root or holds its override"
)


@functools.cache
def refused_mode_zero() -> (
    bool
): ...  # make a file in a temporary folder, chmod it 0, try to read it: True on PermissionError


def skip_unless_refused() -> (
    None
): ...  # pytest.skip(NO_MODE_REFUSAL) when refused_mode_zero() is False
```

A test module takes it by `from conftest import skip_unless_refused`, as `tests/test_kept_pins.py` takes `fake_worker`. A helper that makes a refusing mode (`_readonly`, `_plant`, `_hold_k`) calls it first, so every test through it skips; a test that chmods inline calls it before its first `chmod`, and a test whose earlier steps hold other proofs calls it just before the mode's step. The inline skips of `test_s_a_config_folder_of_mode_0500_reads_and_a_file_of_mode_0_stops` and `test_a_record_nobody_can_read_names_nothing` go.

Exempt: a test whose `chmod` asserts only the mode it wrote (the `_modes(...) == 0o…` assertions), a test whose `chmod` is a setup root passes through (`test_a_codex_temp_folder_is_removed`), and a test whose folder of mode 0500 is read, not written (`test_r_a_kept_folder_of_mode_0500_still_reads`).

### D3

`_host_socket` opens with `if not os.access("/tmp", os.W_OK): pytest.skip(...)`. `os.access` reports a read-only filesystem for root too, and the reason says the gate is inside the conductor's sandbox. CI's `gate` job runs both tests outside it, where `MF_REQUIRE_SANDBOX=1` holds.

### D4

The recipe line becomes `uv run zizmor --offline .github/workflows/ci.yml`: the flag stands right after `zizmor`. The dry run of `make -n gate` changes by that line alone.

### D5

The `root` job is the `gate` job's steps through `Allow user namespaces for bwrap`, then one step; the checkout, uv and Betterleaks steps are the `gate` job's, same pins and digest:

```yaml
      - name: Gate as root
        env:
          MF_REQUIRE_SANDBOX: "1"
          TMPDIR: ${{ runner.temp }}
        run: sudo -E env "PATH=$PATH" make gate DIFF_BASE=origin/main
```

`sudo -E` keeps the environment, `env "PATH=$PATH"` keeps the path `sudo` would reset, and git trusts a checkout owned by the user `sudo` came from. The job carries no secret: the workflow's `permissions` stay `contents: read`. The second Betterleaks step repeats the digest line, so `tests/test_cloud_setup.py` compares the set of digests to the script's, and asserts the workflow holds `sudo -E`.

### D6

D95 goes into `docs/decisions.md` between D85 and D86, the cloud decisions, and into the section's index line after D85:

```markdown
### D95 · The gate passes as root; CI's root job proves it

**`make gate` passes as root, as in a cloud Linux machine ([D85](#d85--a-cloud-environments-setup-script-is-a-script-of-this-repository)): a test that expects a refusal from a file mode skips where `tests/conftest.py`'s helper finds the process is not refused a file of mode 0; the sandbox stand-in of the test worker refuses the probe's write to its mark by a folder at the mark, not a mode; a test that makes the host's listener under `/tmp` skips where `/tmp` is not writable; the gate's `zizmor` runs `--offline`; and CI's `root` job runs the gate as root. The probe check ([D51](#d51--a-worker-runs-in-an-os-sandbox-and-no-worker-pushes)) is unchanged: bubblewrap's `--ro-bind / /` refuses the write for uid 0.**

- **Why:** a cloud environment runs as root, where a file mode refuses nothing, so tests built on a mode failed there and none of the code. A job in CI keeps a new such test from coming back unseen.
- **Accepts:** a mode test skips as root, its refusal proved by the user's runs · a CI job of about six minutes a push, in parallel.
- **Rejected:** a check on `geteuid() == 0` · a listener folder under `TMPDIR` · a non-root user in the cloud environment · a change to the probe check.
```

## Tests

Tests added, both at the lowest layer, a unit test of a helper: `test_the_mode_helper_agrees_with_the_user` in `tests/test_guardrails.py` and `test_the_host_socket_skips_where_tmp_is_read_only` in `tests/test_sandboxed.py`. `uv run pytest tests/test_guardrails.py tests/test_sandboxed.py --collect-only -q` lists each. The other edits extend what stands (`T2`):

| file | what it carries |
|---|---|
| `tests/conftest.py` | the helper and its skip, which each mode test calls |
| `tests/fake_worker.py` | the stand-in's folder at the mark; `test_a_probe_halts_on_a_write_out` is the case, a sandboxed probe that ships and an unsandboxed one that halts `runs unsandboxed`, unchanged and red as root before |
| `tests/test_kept.py`, `tests/test_kept_pins.py`, `tests/test_pinfiles_pins.py`, `tests/test_review_metric_pins_runs.py`, `tests/test_debt_pins_converge.py`, `tests/test_upgrade.py`, `tests/test_conduct.py` | the skip, in a helper or before a mode's step |
| `tests/test_cloud_setup.py` | the digest compared as a set, and the root job's `sudo -E` |

No test is removed or merged, so `I16` has no table. No end-to-end run is added, and the stand-in's twin is `T6`'s lowest layer: the stub's sandboxed and unsandboxed modes.

## Dependencies

None.

## Risks / Trade-offs

- A mode test skips as root, so its refusal is proved only by a user's run: the `gate` and `macos` jobs.
- `test_the_mode_helper_agrees_with_the_user` names the machines the gate runs on: root, and a user the mode refuses. A container with root's override under another uid fails that one test, and the failure names it.
- The build runs as a user, so it cannot show the stand-in or the skips green as root. The `root` job does, at the first push; a red there names a test the plan missed.
- The `root` job runs the repository's code as root on a CI runner with no secret and a read-only token. A fork's pull request gets the same.
- The `root` job repeats the `gate` job's install steps; a version bump edits both. `tests/test_cloud_setup.py` holds their pins to the script's.
- A mid-test skip, in `test_each_check_passes_only_on_disk_evidence`, ends the test as root before its later proofs.
- After the release, the operator bumps `mf-cloud-probe` to the tag and the person runs the next probe: not a phase.

## Verdict

Ready to build. The tests first, the stand-in and `/tmp` second, the gate files and the decision last; each phase ends green as a user.
