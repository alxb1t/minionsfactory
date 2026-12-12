# Git hardened — tasks

Every local git call runs through the home's runner: pin each wrapper, move them by station, record it and hold it with a rule.

## Progress

- [x] 1 — pins · moderate
- [x] 2 — the runner and the cut · moderate
- [x] 3 — converge · hard
- [x] 4 — the rest · moderate
- [x] 5 — the record · moderate
- [x] 6 — debt's missing git · moderate

## 1 — pins

Each pin reaches the code by what it runs, per [D12](design.md#d12), and holds on both sides of the move: its `Verify:` passes now.

- [x] 1.1 Pin the conductor's `_temp_folder` and `_git_input` in `tests/test_git.py`: `_temp_folder`'s result, its `Stop` text for a temp folder inside a repo and for a missing one, and a raw `FileNotFoundError` and `subprocess.TimeoutExpired` out of it; `_git_input`'s `Stop` text on a failed exit, a missing git and a timeout.
  Verify: `uv run pytest tests/test_git.py -q` exits `0`.
- [x] 1.2 Pin `pin.py` in `tests/test_pin.py` by the cases P1–P6 of [D5](design.md#d5), and its local `_git` call holding no timeout and its `_remote` call the line's.
  Verify: `uv run pytest tests/test_pin.py -q` exits `0`.
- [x] 1.3 Pin the release's `Git.result`, `out` and `ok` in `tests/test_release.py` (the text of a failed exit, a timeout and a missing git, and the run options only under `--run`), and `next_tag.py`'s calls in `tests/test_next_tag.py`.
  Verify: `uv run pytest tests/test_release.py tests/test_next_tag.py -q` exits `0`.
- [x] 1.4 Pin converge's `git`, `_runner`, `_shown`, `ancestor`, the show in `added` and `_debt_git` in `tests/test_git.py`: each result, each `Halt` text, and the raw `subprocess.TimeoutExpired` where none is caught.
  Verify: `uv run pytest tests/test_git.py -q` exits `0`.
- [x] 1.5 Pin `plan_check.py`'s `_git` in `tests/test_plan_check.py` and `skip_stub.py`'s `_git` in `tests/test_skip_stub.py`: each `Stop` text and the raw timeout.
  Verify: `uv run pytest tests/test_plan_check.py tests/test_skip_stub.py -q` exits `0`.
- [x] 1.6 Pin `gate_check.py`'s `_run`, `_git` and `export` in `tests/test_gate_check.py` (the `LC_ALL=C` environment among them) and `gate_run.py`'s `_run`, `_git` and `diff --quiet` call in `tests/test_gate_run.py`.
  Verify: `uv run pytest tests/test_gate_check.py tests/test_gate_run.py -q` exits `0`.
- [x] 1.7 Pin `cut_check.py`'s `_git` in `tests/test_cut_check.py`, `cut_context.py`'s `git show` and `git rev-parse` calls in `tests/test_cut_context.py` and `cut_pre.py`'s `_git` in `tests/test_cut_pre.py`: each result and `Stop` text.
  Verify: `uv run pytest tests/test_cut_check.py tests/test_cut_context.py tests/test_cut_pre.py -q` exits `0`.
- [x] 1.8 Pin `facts.py`'s `_git` in `tests/test_facts.py`, `verify_check.py`'s git calls in `tests/test_verify_check.py` and `awake.py`'s `_record` in `tests/test_awake.py`, the English `not a git repository` match among them.
  Verify: `uv run pytest tests/test_facts.py tests/test_verify_check.py tests/test_awake.py -q` exits `0`.
- [x] 1.9 Pin the build's `_git` and `mf_version` in `tests/test_metrics.py`, `roadmap.py`'s `git` in `tests/test_roadmap.py` and `brief_check.py`'s `write` in `tests/test_brief_check.py`: each result and error text.
  Verify: `uv run pytest tests/test_metrics.py tests/test_roadmap.py tests/test_brief_check.py -q` exits `0`.
- [x] 1.10 Pin `mutate.py`'s `git` in `tests/test_mutate.py` (its `CalledProcessError` and bytes), `review_metrics.py`'s `_git_lines` in `tests/test_review_metrics.py` and `scripts/metrics/run.py`'s `_git` in `tests/test_metric_scripts.py`.
  Verify: `uv run pytest tests/test_mutate.py tests/test_review_metrics.py tests/test_metric_scripts.py -q` exits `0`.

## 2 — the runner and the cut

The runner gains its guard and `input` first, then each wrapper of the cut, plan, build and release moves onto it, per [D1](design.md#d1), [D8](design.md#d8) and [D9](design.md#d9).

- [x] 2.1 **HALT CHECK** `skills/mflib/git.py` holds no `input` yet.
  Verify: `git grep -c -F input -- skills/mflib/git.py` exits `1`.
- [x] 2.2 In `skills/mflib/git.py`, give `run` an `input` parameter passed to `subprocess.run`, and set `GIT_NO_REPLACE_OBJECTS=1` beside `GIT_NO_LAZY_FETCH=1` over the environment; say both in its docstring.
  Verify: `git grep -l -F GIT_NO_REPLACE_OBJECTS -- skills/mflib/git.py` prints `skills/mflib/git.py`.
- [x] 2.3 Edit the 8a pins that name the runner's environment and keywords in `tests/test_git.py` and `tests/test_integrate.py`, and add a test of `input` and of the replace guard, naming `GIT_NO_REPLACE_OBJECTS`, in `tests/test_git.py`.
  Verify: `git grep -l -F GIT_NO_REPLACE_OBJECTS -- tests/test_git.py` prints `tests/test_git.py`; `uv run pytest tests/test_git.py tests/test_integrate.py -q` exits `0`.
- [x] 2.4 Move `awake.py`'s `_record`, `cut_pre.py`'s `_git` and `facts.py`'s `_git` onto `mflib.git.run` per [the table](design.md#the-wrappers), `awake.py` with `LC_ALL=C` set over `os.environ` in its `env`; no `["git"` list is left in them; add `git.py` to their rows of `docs/modules.md`.
  Verify: `git grep -c -F '["git"' -- skills/mf-cut-change/scripts/awake.py skills/mf-cut-change/scripts/cut_pre.py skills/mf-cut-change/scripts/facts.py` prints nothing.
- [x] 2.5 Move `cut_check.py`'s `_git` and `cut_context.py`'s `git show` and `git rev-parse` calls onto `mflib.git.run`, so no `_spawn(["git"`, `_run(["git"` or `["git", "rev-parse"` is left; `_spawn` and `_run` stay for the programs that are no git; add `git.py` to their rows.
  Verify: `git grep -c -F -e '_spawn(["git"' -e '_run(["git"' -e '["git", "rev-parse"' -- skills/mf-cut-change/scripts/cut_check.py skills/mf-cut-change/scripts/cut_context.py` prints nothing.
- [x] 2.6 Move `verify_check.py`'s `_git`, `Head.run`, `resolves`, `index` and `export` onto `mflib.git.run`, so no `_spawn(["git"`, `argv = ["git"` or `_spawn(argv, "git grep"` is left; `export` writes the tar with `-o` into the scratch directory per [D10](design.md#d10); `search`'s `git` head stays and `Head.run` passes its tail to `run`; `_spawn` stays for `grep`; add `git.py` to its row.
  Verify: `git grep -c -F -e '_spawn(["git"' -e 'argv = ["git"' -e '_spawn(argv, "git grep"' -- skills/mf-cut-change/scripts/verify_check.py` prints nothing.
- [x] 2.7 Move `roadmap.py`'s `git`, `brief_check.py`'s `write` and the build's `metrics.py` `_git` and `mf_version` onto `mflib.git.run`, so no `["git"` is left; add `git.py` to their rows.
  Verify: `git grep -c -F '["git"' -- skills/mf-plan/scripts/roadmap.py skills/mf-plan/scripts/brief_check.py skills/mf-build/scripts/metrics.py` prints nothing.
- [x] 2.8 Move the release's `Git.result` and `next_tag.py`'s calls onto `mflib.git.run`, so no `["git"` is left, the run options ahead of `args` only under `--run`; `_exec` stays for the programs that are no git; add `git.py` to the row of `next_tag.py`.
  Verify: `git grep -c -F '["git"' -- skills/mf-release/scripts/release.py skills/mf-release/scripts/next_tag.py` prints nothing.
- [x] 2.9 Edit each phase-1 pin whose text and keywords [D3](design.md#d3) and [D9](design.md#d9) change, in the test files of 1.3, 1.7, 1.8 and 1.9, and pin the runner's words for a missing git and a timeout there.
  Verify: `uv run pytest tests/test_release.py tests/test_next_tag.py tests/test_cut_check.py tests/test_cut_context.py tests/test_cut_pre.py tests/test_facts.py tests/test_verify_check.py tests/test_awake.py tests/test_metrics.py tests/test_roadmap.py tests/test_brief_check.py tests/test_structure.py -q` exits `0`.

## 3 — converge

Converge's wrappers run at the conductor's rights, per [D2](design.md#d2) and [D9](design.md#d9).

- [x] 3.1 Move converge's `git`, `_runner`, `_shown`, `ancestor`, the show in `added` and `_debt_git` onto `mflib.git.run`, each with `timeout=TIMEOUT_SECONDS`, so none of `["git", *args]`, `["git", "show"`, `["git", "merge-base"` or `["git", *mflib` is left; one helper turns `Unavailable` into `Halt`; `_debt_git` keeps the run options and its lead; `_evidence`'s sandboxed `git grep` stays.
  Verify: `git grep -c -F -e '["git", *args]' -e '["git", "show"' -e '["git", "merge-base"' -e '["git", *mflib' -- skills/mf-converge/scripts/converge.py` prints nothing.
- [x] 3.2 Move `plan_check.py`'s `_git` and `skip_stub.py`'s `_git` onto `mflib.git.run`, so no `["git", *argv]` or `["git", *args]` is left; add `git.py` to their rows of `docs/modules.md`.
  Verify: `git grep -c -F -e '["git", *argv]' -e '["git", *args]' -- skills/mf-converge/scripts/plan_check.py skills/mf-converge/scripts/skip_stub.py` prints nothing.
- [x] 3.3 Move `gate_check.py`'s `_git` and `export` and `gate_run.py`'s `_git` and `diff --quiet` call onto `mflib.git.run`, so none of `["git", *args]`, `["git", "archive"` or `["git", "diff"` is left, `gate_check.py` with `LC_ALL=C` set over `os.environ` in its `env`; `_run` stays for `make`; add `git.py` to their rows.
  Verify: `git grep -c -F -e '["git", *args]' -e '["git", "archive"' -e '["git", "diff"' -- skills/mf-converge/scripts/gate_check.py skills/mf-converge/scripts/gate_run.py` prints nothing.
- [x] 3.4 Edit each phase-1 pin whose text and keywords [D3](design.md#d3) and [D9](design.md#d9) change, in `tests/test_git.py`, `tests/test_debt_pins_converge.py`, `tests/test_plan_check.py`, `tests/test_skip_stub.py`, `tests/test_gate_check.py` and `tests/test_gate_run.py`.
  Verify: `uv run pytest tests/test_git.py tests/test_debt_pins_converge.py tests/test_plan_check.py tests/test_skip_stub.py tests/test_gate_check.py tests/test_gate_run.py tests/test_converge.py tests/test_structure.py -q` exits `0`.

## 4 — the rest

The conductor's raw two, the pin, the mutation tool and the readers, per [D2](design.md#d2) and [D9](design.md#d9).

- [x] 4.1 Move `conduct.py`'s `_temp_folder` and `_git_input` onto `mflib.git.run`, so no `["git"` is left; `_temp_folder` keeps `-C <dir>` in its argv and runs from the current directory, per C2 of [the brief](brief.md), and `_git_input` passes `input`; each turns `Unavailable` into `Stop(2, …)`.
  Verify: `git grep -c -F '["git"' -- skills/mf-ship/scripts/conduct.py` prints nothing.
- [x] 4.2 Move `pin.py`'s `_git` onto `mflib.git.run`, so no `["git"` is left, with the runner's timeout for a local call and `Unavailable` turned into `Refused`; `_why`, `_out`, `_remote` and the callers' failure tuple stay.
  Verify: `git grep -c -F '["git"' -- skills/mf-ship/scripts/pin.py` prints nothing.
- [x] 4.3 Move `mutate.py`'s `git` onto `mflib.git.run`, so no `["git"` is left, with `timeout=CALL_SECONDS` and `check_returncode()`, and drop the `decode` and `b"\0"` of its callers; add `git.py` to its row of `docs/modules.md`.
  Verify: `git grep -c -F '["git"' -- skills/mf-mutate/scripts/mutate.py` prints nothing.
- [x] 4.4 Move `review_metrics.py`'s `_git_lines` and `scripts/metrics/run.py`'s `_git` and `merge-base` call onto `mflib.git.run`, so no `["git"` is left; add `git.py` to their rows.
  Verify: `git grep -c -F '["git"' -- skills/mf-review-metrics/scripts/review_metrics.py scripts/metrics/run.py` prints nothing.
- [x] 4.5 Edit each phase-1 pin whose text and keywords [D3](design.md#d3) and [D9](design.md#d9) change, in `tests/test_git.py`, `tests/test_upgrade.py`, `tests/test_conduct.py`, `tests/test_pin.py`, `tests/test_mutate.py`, `tests/test_review_metrics.py` and `tests/test_metric_scripts.py`.
  Verify: `uv run pytest tests/test_git.py tests/test_upgrade.py tests/test_pin.py tests/test_mutate.py tests/test_review_metrics.py tests/test_metric_scripts.py tests/test_structure.py -q` exits `0`.

## 5 — the record

A rule holds it, and the record says it, per [D4](design.md#d4), [D11](design.md#d11) and [D6](design.md#d6).

- [x] 5.1 In `tests/test_structure.py`, add the rule of [D11](design.md#d11) with `GIT_SITES` holding the `(file, function)` pairs of `scripts/corpus.py`, `scripts/release_tags.py`, `scripts/cloud_setup.py`, `scripts/docstrings.py`, `scripts/metrics/conformance.py` and `scripts/metrics/debt.py`, and `_evidence` of `converge.py` and `search` of `verify_check.py`, the stale-pair check, and its twin on a source holding a raw call.
  Verify: `git grep -l -F GIT_SITES -- tests/test_structure.py` prints `tests/test_structure.py`; `uv run pytest tests/test_structure.py -q` exits `0`.
- [x] 5.2 In `docs/decisions.md`, add the section `### D111` after D110, and give D110 a Fix note: its wrappers, `GIT_NO_REPLACE_OBJECTS` and `input` moved here.
  Verify: `git grep -l -F '### D111' -- docs/decisions.md` prints `docs/decisions.md`.
- [x] 5.3 In `THREAT_MODEL.md`, say in the trust boundaries (`:52-62`, `:227-228`, `:294-296`) that every local git call runs through the runner with no hook, no lazy fetch and no replace object, and bring the shared-home surface line (`:183`) to the same.
  Verify: `git grep -l -F 'replace object' -- THREAT_MODEL.md` prints `THREAT_MODEL.md`.

## 6 — debt's missing git

Round 1's S1 moved `scripts/metrics/conformance.py` and `scripts/metrics/debt.py` onto the runner and out of `GIT_SITES`; `debt.cards`' arm that turns `Unavailable` into `OSError` is reached by no test, and the gate's changed-line coverage fails on it. The test's pass shows the arm reached, as `Unavailable` is no `OSError` and only that arm raises one with this text; `make check` holds the rest of the test file, and `make gate`, longer than the plan check's limit, runs at the close.

- [x] 6.1 In `tests/test_metric_scripts.py`, beside `test_pin_conformance_a_missing_git_is_an_os_error`, add `test_pin_debt_a_missing_git_is_an_os_error`: with `subprocess.run` raising `FileNotFoundError`, `debt.cards` raises `OSError` matching `^git is missing$`.
  Verify: `uv run pytest tests/test_metric_scripts.py -q -k debt_a_missing_git` exits `0` with `1 passed`; `make check` exits `0`.
