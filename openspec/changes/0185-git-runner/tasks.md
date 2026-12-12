# Git runner — tasks

Pin the conductor's and integrate's bodies, move them into `skills/mflib/git.py`, then bring the record into line.

## Progress

- [x] 1 — pins · moderate
- [x] 2 — the runner · hard
- [x] 3 — the record · moderate

## 1 — pins

- [x] 1.1 **HALT CHECK** Hold the premise: each copy of `NO_HOOKS` and `RUN_OPTIONS` stands once in its script, and the home holds none; add no test.
  Verify: `git grep -n -E '^(NO_HOOKS|RUN_OPTIONS) = ' -- skills/` exits `0`, printing a line of each of `conduct.py`, `pin.py`, `integrate.py`, `converge.py` and `release.py`.
- [x] 1.2 Create `tests/test_git.py` with the pins of the conductor's `_run`, `_git` and `_maybe`, loaded through `tests/conduct_load.py`, per [D12](design.md#d12): texts, argv, environment and timeout as literals.
  Name them `test_conductor_git_pin_a_missing_git_and_a_timeout`, `test_conductor_git_pin_a_failure_names_its_first_line` and `test_conductor_git_pin_the_argv_and_environment`.
  Verify: `uv run pytest tests/test_git.py -k conductor_git_pin -q` exits `0`.
- [x] 1.3 Add to `tests/test_git.py` the argv pins of `_git_input` in `skills/mf-ship/scripts/conduct.py`, `_debt_git` in `skills/mf-converge/scripts/converge.py` and `_git` in `skills/mf-ship/scripts/pin.py`, each as a literal list, per [D12](design.md#d12).
  Name them `test_other_git_pin_the_conductors_input_call`, `test_other_git_pin_converges_debt_call` and `test_other_git_pin_the_pins_call`.
  Verify: `uv run pytest tests/test_git.py -k other_git_pin -q` exits `0`.
- [x] 1.4 Add to `tests/test_integrate.py` the cases G1 to G6 of [D6](design.md#d6) for `_run`, `_git` and `_maybe` of `skills/mf-integrate/scripts/integrate.py`, reached through `runpy`, a patched `subprocess.run` and, for G4, a stub `git` first on `PATH`, as [D12](design.md#d12) says.
  Name each `test_integrate_git_pin_<case>`; one more holds the failure of `_git` and the `None` of `_maybe` on a non-zero exit.
  Verify: `uv run pytest tests/test_integrate.py -k integrate_git_pin -q` exits `0`.
- [x] 1.5 In `test_the_git_helper_adds_the_run_options` of `tests/test_release.py` change the line `options = repo.ns.RUN_OPTIONS` to the literal tuple of the release's options, so the test no longer reads the name from the script.
  Verify: `uv run pytest tests/test_release.py -k git_helper_adds -q` exits `0`.

## 2 — the runner

- [x] 2.1 Create `skills/mflib/git.py` with the surface of [D11](design.md#d11) and the errors of [D4](design.md#d4): `NO_HOOKS` and `RUN_OPTIONS` as the tuples they are today, `Unavailable`, and `run`.
  Add to `tests/test_git.py` the cases `test_git_run_*`: argv, environment, a given `env`, the timeout, a missing git, a timeout, an `OSError` that escapes, a bad byte through a stub `git` on `PATH`, a planted `post-commit` hook that does not run, `NO_HOOKS` and `RUN_OPTIONS` as literals.
  Verify: `uv run pytest tests/test_git.py -k git_run -q` exits `0`.
- [x] 2.2 In `skills/mf-integrate/scripts/integrate.py` make `_run` call `mflib.git.run` and raise `Stop(2, f"integrate: cannot run — {error}")` on `Unavailable`; add `import mflib.git` after `import mflib.findings`.
  Remove `NO_HOOKS`, `TIMEOUT_SECONDS` and the imports they leave unused.
  Verify: `git grep -n -F 'mflib.git.run' -- skills/mf-integrate/scripts/integrate.py` prints the call.
- [x] 2.3 In `skills/mf-ship/scripts/conduct.py` make `_run` call `mflib.git.run` with its `env` and `timeout` and raise `Stop(2, f"conduct: cannot run — {error}")` on `Unavailable`; add `import mflib.git` after `import mflib.findings`.
  Keep `_run`'s name and keywords, which `tests/test_conduct.py` and `tests/test_upgrade.py` patch.
  Verify: `git grep -n -F 'mflib.git.run' -- skills/mf-ship/scripts/conduct.py` prints the call.
- [x] 2.4 Make `_git_input` of `skills/mf-ship/scripts/conduct.py` and `_git` of `skills/mf-ship/scripts/pin.py` read `mflib.git.NO_HOOKS`, and `_debt_git` of `skills/mf-converge/scripts/converge.py` and `Git.argv` of `skills/mf-release/scripts/release.py` read `mflib.git.RUN_OPTIONS`; add `import mflib.git` to the last three, in order.
  Remove the copies of `NO_HOOKS` and `RUN_OPTIONS` in `conduct.py`, `pin.py`, `converge.py` and `release.py`; the comment in `conduct.py` that says `under NO_HOOKS` then names the home's.
  Verify: `git grep -l -E '^(NO_HOOKS|RUN_OPTIONS) = ' -- skills/` prints `skills/mflib/git.py`.
- [x] 2.5 Add `skills/mflib/git.py` to `docs/modules.md` as a `home` row naming `line.py`, and `git.py` to the `names` cell of `conduct.py`, `pin.py`, `integrate.py`, `converge.py` and `release.py`, in order.
  Verify: `uv run pytest tests/test_structure.py -q` exits `0`.
- [x] 2.6 Edit the docstring of `GIT_TIMEOUT` in `skills/mflib/line.py` to `The seconds a git call may run unless its caller passes more.`
  Verify: `git grep -n -F 'caller passes' -- skills/mflib/line.py` prints that line.
- [x] 2.7 Run the tests that load the edited scripts and the home.
  Verify: `uv run pytest tests/test_git.py tests/test_integrate.py tests/test_pin.py tests/test_release.py tests/test_structure.py tests/test_line.py -n auto -q` exits `0`.

## 3 — the record

- [x] 3.1 Add the entry `### D110 ·` to `docs/decisions.md` after D109, in D109's form: git runs through one runner in the home, `skills/mflib/git.py`, which the conductor's and integrate's `_run` call, with the one copy of `NO_HOOKS` and `RUN_OPTIONS`; it amends D83 and notes that 8b moves the rest.
  Verify: `git grep -n -F '### D110 ·' -- docs/decisions.md` prints the heading.
- [x] 3.2 Close D83's entry in `docs/decisions.md` with a `Fix note (D110)` after the `Fix note (D109)` line: the home holds the runner, `git.py`, and the scripts run git through it where 8a moved them.
  Verify: `git grep -n -F 'Fix note (D110)' -- docs/decisions.md` prints the line.
- [x] 3.3 In the `skills/mflib/*` line of `## Surfaces` in `THREAT_MODEL.md` add the runner: the git runner, `git.py`, which runs the conductor's and integrate's local git with no hook and no lazy fetch.
  Verify: `git grep -n -F 'git runner' -- THREAT_MODEL.md` prints that line.
- [x] 3.4 In the docstring of `skills/mflib/judged.py` replace `The home runs no git: each site passes` by `This module runs no git itself: each site passes`, and `its own runner` by `its runner, the home's or its own`; re-wrap the docstring to the gate's line length.
  Verify: `git grep -n -F 'home runs' -- skills/mflib/judged.py` prints nothing.
- [x] 3.5 Edit the `home` line of `docs/modules.md` to name the runner, after the halt kinds' words: the git runner, in `git.py`.
  Verify: `git grep -n -F 'git runner' -- docs/modules.md` prints that line.
- [x] 3.6 Search `openspec/specs/` and `docs/` with `git grep` for `NO_HOOKS`, `RUN_OPTIONS`, `TIMEOUT_SECONDS` and the `_run` of the conductor and of integrate, per [D9](design.md#d9).
  A living requirement that still names one is a MODIFIED block of `specs/sdd/spec.md` of this change, written whole.
  Verify: `openspec validate 0185-git-runner --strict` exits `0`.
- [x] 3.7 Run the acceptance of the brief: the tests of the files it names pass.
  Verify: `uv run pytest tests/test_git.py tests/test_integrate.py tests/test_pin.py -n auto -q` exits `0`.
- [x] 3.8 Check the acceptance search of the brief: a line that sets the runner's constants stands in the home alone.
  Verify: `git grep -l -E '^(NO_HOOKS|RUN_OPTIONS) = ' -- skills/` prints `skills/mflib/git.py`.
