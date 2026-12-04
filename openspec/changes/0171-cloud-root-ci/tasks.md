# CI's root job runs the gate as the cloud VM does — tasks

The `root` job with its pin and the corrected record, then the tests' git config.

## Progress

- [x] 1 — The root job on a root-owned copy · moderate
- [ ] 2 — The git config without automatic upkeep · moderate

## 1 — The root job on a root-owned copy

- [x] 1.1 **HALT CHECK** The step `Gate as root` of job `root` in `.github/workflows/ci.yml` stands; the plan starts from that text.
  Verify: `grep -c "Gate as root" .github/workflows/ci.yml` prints `1` and exits `0`.
- [x] 1.2 In job `root` of `.github/workflows/ci.yml`, add the step `Copy the checkout to root` of [D1](design.md#d1) before the step `Gate as root`.
  Verify: `grep -c "sudo chown -R root:root /root/mf" .github/workflows/ci.yml` prints `1`.
- [x] 1.3 In job `root` of `.github/workflows/ci.yml`, the step `Gate as root` runs `sudo -E`: give it the `run:` of the step `Gate as root` in [D1](design.md#d1), and no `env:` block.
  Verify: `git grep -c "sudo -E" -- .github/workflows/ci.yml` prints nothing.
- [x] 1.4 In `tests/test_cloud_setup.py`, add the pin helper of [D2](design.md#d2), which takes the text of `ci.yml`. In `test_the_versions_are_the_repositorys`, assert that it returns nothing for the real file, where `assert "sudo -E" in ci` stood.
  Verify: `uv run pytest -q tests/test_cloud_setup.py -k versions_are_the_repositorys` exits `0`.
- [x] 1.5 In `tests/test_cloud_setup.py`, add `test_the_root_job_pin_fails_on_sudo_e_or_the_runners_checkout`, with the cases of [D2](design.md#d2).
  Verify: `uv run pytest -q tests/test_cloud_setup.py -k the_root_job_pin` exits `0`.
- [x] 1.6 In `docs/decisions.md`, correct the bold paragraph of D95 as [D4](design.md#d4) says: the `root` job runs the gate on a root-owned copy of the checkout, with uv's Python under `/opt` and `TMPDIR` outside `/tmp`.
  Verify: `grep -q "root-owned" docs/decisions.md` exits `0`.

## 2 — The git config without automatic upkeep

- [ ] 2.1 In `isolated_home` of `tests/conftest.py`, write `[gc]` with `auto = 0` and `[maintenance]` with `auto = false` after the `[user]` section of the test's global git config ([D3](design.md#d3)).
  Verify: `grep -q "maintenance" tests/conftest.py` exits `0`.
- [ ] 2.2 In `test_the_isolation_fixture_holds_home_under_tmp_path` of `tests/test_guardrails.py`, read `gc.auto` and `maintenance.auto` back with `git config --global --get` beside `user.useConfigOnly`, and assert `0` and `false`.
  Verify: `grep -q "maintenance.auto" tests/test_guardrails.py` exits `0`.
