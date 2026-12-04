## MODIFIED Requirements

### Requirement: The gate passes as root

The repository's `make gate` SHALL pass when it runs as root, as in a cloud Linux machine. A test that expects a refusal from a file mode SHALL skip, with the one reason `tests/conftest.py` holds, where that file's helper finds the process is not refused a file of mode 0. The sandbox stand-in of `tests/fake_worker.py` SHALL refuse the probe gate's write to its mark by a means root does not pass, and SHALL let the write through when it stands in for no sandbox. A test that makes the host's listener under `/tmp` SHALL skip where `/tmp` is not writable. The gate's `zizmor` line SHALL pass `--offline`. `.github/workflows/ci.yml` SHALL hold a job that runs `make gate` as root, on a copy of the checkout that root owns, with uv's Python installed under `/opt` and `TMPDIR` outside `/tmp`, as a cloud machine holds its files; `tests/test_cloud_setup.py` SHALL fail on a job that keeps `sudo -E` or runs in the runner's checkout.

#### Scenario: A test that leans on a mode, run as root
- **WHEN** the gate runs as root and a test expects a file of mode 0 to refuse a read
- **THEN** the test skips with the shared reason and the gate passes

#### Scenario: The same test, run as a user
- **WHEN** the gate runs as a user the mode refuses
- **THEN** the test runs, and fails if the refusal does not come

#### Scenario: A stubbed probe, run as root
- **WHEN** the stub's sandboxed mode runs the probe's gate as root
- **THEN** the gate's write to the mark is refused, the mark stays an empty file and the probe passes

#### Scenario: A stubbed probe with no sandbox
- **WHEN** the stub's unsandboxed mode runs the probe's gate
- **THEN** the write to the mark lands and the probe halts `runs unsandboxed`

#### Scenario: A gate inside the conductor's sandbox
- **WHEN** a test that makes the host's listener under `/tmp` runs where `/tmp` is read-only
- **THEN** the test skips, saying `/tmp` is read-only there

#### Scenario: A token in the environment
- **WHEN** the gate runs with `GH_TOKEN` or `GITHUB_TOKEN` set
- **THEN** `zizmor` audits offline and reaches no network

#### Scenario: CI proves the gate as root
- **WHEN** a push runs CI
- **THEN** its `root` job runs `make gate` as root on a root-owned copy of the checkout, beside the `gate` and `macos` jobs, and a test that leans on a mode without the skip turns it red

#### Scenario: A root job that keeps the runner's files
- **WHEN** the `root` job keeps `sudo -E` or runs `make gate` in the runner's checkout
- **THEN** `test_the_versions_are_the_repositorys` fails
