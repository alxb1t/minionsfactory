# Cloud root — tasks

A phase each for the tests that lean on a file mode, the sandbox stand-in with the `/tmp` listener, and the gate files with the decision. Decisions are in [design](design.md).

## Progress

- [x] 1 — The mode tests · moderate
- [x] 2 — The stand-in and the listener · moderate
- [x] 3 — The gate and the decision · moderate

## 1 — The mode tests

- [x] 1.1 In `tests/conftest.py`, add `NO_MODE_REFUSAL`, the cached `refused_mode_zero()` and `skip_unless_refused()` of [D2](design.md#d2), after the fixtures.
  Verify: `git grep -n "def skip_unless_refused" -- tests/conftest.py` prints the definition.
- [x] 1.2 In `tests/test_guardrails.py`, add `test_the_mode_helper_agrees_with_the_user`. As root (`os.geteuid() == 0`) it asserts `skip_unless_refused()` raises `pytest.skip.Exception` with `NO_MODE_REFUSAL`; as a user it asserts `refused_mode_zero()` is true and the skip returns `None`.
  Verify: `uv run pytest -q tests/test_guardrails.py -k test_the_mode_helper_agrees_with_the_user` exits `0`.
- [x] 1.3 In `tests/test_kept.py`, import `skip_unless_refused` from `conftest` and call it first in `_readonly`, and in `_plant` before the `unreadable` shape writes its file ([D2](design.md#d2)).
  Verify: `grep -c "skip_unless_refused" tests/test_kept.py` prints `3`.
- [x] 1.4 In `tests/test_kept_pins.py`, import `skip_unless_refused` and call it first in `_readonly`, and first in `test_repos_leaves_a_list_it_cannot_read`, `test_approval_reads_none_for_an_entry_it_cannot_open`, `test_write_the_readers_of_repos_read_a_list_of_mode_0_as_none` and `test_write_the_viewer_raises_broken_for_a_list_of_mode_0`.
  Verify: `grep -c "skip_unless_refused" tests/test_kept_pins.py` prints `6`.
- [x] 1.5 In `tests/test_pinfiles_pins.py`, import `skip_unless_refused` and call it first in `_hold_k` and in `test_wm_a_skills_folder_of_mode_0500_is_named_and_pending_stays`. In `test_s_a_config_folder_of_mode_0500_reads_and_a_file_of_mode_0_stops`, the call takes the place of the euid skip.
  Verify: `grep -c "skip_unless_refused" tests/test_pinfiles_pins.py` prints `4`.
- [x] 1.6 In `tests/test_review_metric_pins_runs.py`, import `skip_unless_refused` and call it first in `test_a_record_nobody_can_read_names_nothing`, in place of its `os.access` skip. Its `import os` has no other use and goes with the skip.
  Verify: `git grep -c -e "os.access" -e "^import os" -- tests/test_review_metric_pins_runs.py` prints nothing.
- [x] 1.7 In `tests/test_debt_pins_converge.py`, import `skip_unless_refused` and call it before `card.parent.chmod(0o555)`, so the steps before it still run.
  Verify: `grep -c "skip_unless_refused" tests/test_debt_pins_converge.py` prints `2`.
- [x] 1.8 In `tests/test_upgrade.py`, import `skip_unless_refused` and call it first in `test_upgrade_skips_an_unreadable_local_folder_is_in_the_way` and `test_upgrade_moves_a_report_that_cannot_be_taken_out_skips`.
  Verify: `grep -c "skip_unless_refused" tests/test_upgrade.py` prints `3`.
- [x] 1.9 In `tests/test_conduct.py`, import `skip_unless_refused` and call it before `mark.chmod(0o400)` in `test_each_check_passes_only_on_disk_evidence`.
  Verify: `grep -c "skip_unless_refused" tests/test_conduct.py` prints `2`.

## 2 — The stand-in and the listener

- [x] 2.1 In `tests/fake_worker.py`, delete the `chmod` stand-in and its comment from the probe branch. Add `_refusing(marks)` of [D1](design.md#d1) and run `make gate` inside `with _refusing(marks):`, `marks` the `probe-*` files of `HOME/.mf-ship-origin` when `sandboxed`, else none.
  Verify: `git grep -c "mark.chmod" -- tests/fake_worker.py` prints nothing.
- [x] 2.2 In `tests/test_sandboxed.py`, open `_host_socket` with `if not os.access("/tmp", os.W_OK):` and a `pytest.skip` saying `/tmp` is read-only here, the gate inside the conductor's sandbox ([D3](design.md#d3)).
  Verify: `git grep -n -F 'os.access("/tmp"' -- tests/test_sandboxed.py` prints the guard.
- [x] 2.3 In `tests/test_sandboxed.py`, add `test_the_host_socket_skips_where_tmp_is_read_only`: it patches `os.access` to return false and asserts entering `_host_socket()` raises `pytest.skip.Exception`.
  Verify: `uv run pytest -q tests/test_sandboxed.py -k test_the_host_socket_skips_where_tmp_is_read_only` exits `0`.

## 3 — The gate and the decision

- [x] 3.1 In `Makefile`, add `--offline` to the `zizmor` line of the `gate` recipe ([D4](design.md#d4)).
  ```diff
  - uv run zizmor .github/workflows/ci.yml
  + uv run zizmor --offline .github/workflows/ci.yml
  ```
  Verify: `git grep -n "zizmor --offline" -- Makefile` prints one line.
- [x] 3.2 In `.github/workflows/ci.yml`, add the job `root` of [D5](design.md#d5) after job `gate` and before job `macos`: the `gate` job's steps through `Allow user namespaces for bwrap`, then the step `Gate as root`.
  Verify: `grep -c "sudo -E" .github/workflows/ci.yml` prints `1`.
- [x] 3.3 In `test_the_versions_are_the_repositorys` of `tests/test_cloud_setup.py`, compare `set(re.findall(r'echo "([0-9a-f]{64})  ', ci))` to `{setup.BETTERLEAKS_SHA256}`, and assert `"sudo -E"` is in `ci` ([D5](design.md#d5)).
  Verify: `uv run pytest -q tests/test_cloud_setup.py -k test_the_versions_are_the_repositorys` exits `0`.
- [x] 3.4 In `docs/decisions.md`, add D95 of [D6](design.md#d6) between D85 and D86, and `D95` after `D85` in the Repo conventions index line.
  Verify: `git grep -n "^### D95 " -- docs/decisions.md` prints the heading.
- [x] 3.5 Check the test files the change edits pass as a user.
  Verify: `uv run pytest -q -n auto tests/test_conduct.py tests/test_kept.py tests/test_kept_pins.py tests/test_sandboxed.py tests/test_upgrade.py tests/test_pinfiles_pins.py tests/test_debt_pins_converge.py tests/test_review_metric_pins_runs.py tests/test_guardrails.py tests/test_cloud_setup.py` exits `0`.
