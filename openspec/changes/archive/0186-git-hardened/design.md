# Git hardened — design

Every local git call of the line moves onto the home's runner, which gains the replace-objects guard and a stdin; a structure rule keeps the next wrapper out. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

0185-git-runner put `run` in `skills/mflib/git.py` and moved the conductor's and integrate's `_run` onto it, leaving the wrappers that run git raw to this version per [D110](../../../docs/decisions.md). They differ in timeout, decoding, error type and text, and only the runner stops a worker's hook, fsmonitor and lazy fetch. A worker can write `.git` and these scripts run at the conductor's rights, so each raw call is a way in.

```
before   _temp_folder  _git_input  pin._git  release._exec  converge.git …   (each its own subprocess.run)
after    each wrapper keeps its name ──▶ mflib.git.run ──▶ git (hooks, fsmonitor, lazy fetch, replace objects off)
```

## Goals / Non-Goals

- **Goals:** every wrapper named in [the brief](brief.md) calls `mflib.git.run`; the runner holds `GIT_NO_REPLACE_OBJECTS` and `input`; each wrapper's result and error text is pinned before it moves; a structure rule fails a new raw call.
- **Non-Goals:** the remote door `_outside`, `_remote` and `_scan`; the operator scripts Q421 leaves, which `GIT_SITES` lists; `0000·U1` and the other debt cards; a command a worker runs in the sandbox, such as converge's `_captured` calls and `plan_check.py`'s `Verify:` runs.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | The runner gains `GIT_NO_REPLACE_OBJECTS=1` beside `GIT_NO_LAZY_FETCH`, and an `input` parameter for stdin; bytes callers (`_temp_folder`, `verify_check.py`, `mutate.py`, converge's `ancestor`) read text through it, no caller decoding git's output itself | Mine, recommended: Q419's hardening; D110 left both to 8b | — |
| [D2](#d2) | Each replaced wrapper keeps its caller's error type and text (Q422); a timeout that propagated uncaught becomes the caller's own failure text, `… git <command> timed out`, and a `CalledProcessError` caller checks the exit itself | Mine, recommended: the callers' texts are pinned and read; an uncaught timeout was a traceback, the one change of shape a person sees | — |
| [D3](#d3) | Named changes: hooks and fsmonitor off, lazy fetch off and replace objects off for every replaced wrapper; UTF-8 with replace, so a bad byte no longer raises; `pin.py`'s local calls gain the 60 s; the gate check keeps `LC_ALL=C` through `env`; `awake.py` matches its stderr with `LC_ALL=C` set through `env` | Mine, recommended: Q419, the person's; the English match needs the C locale to hold | — |
| [D4](#d4) | A structure rule in `tests/test_structure.py`: a `git` argv head in a `subprocess` call outside `skills/mflib/git.py` fails, its list `GIT_SITES` holding the operator scripts Q421 leaves (`scripts/corpus.py`, `scripts/release_tags.py`, `scripts/cloud_setup.py`, `scripts/docstrings.py`, `scripts/metrics/conformance.py`, `scripts/metrics/debt.py`) and the remote door's `_outside` and `_scan`, a list that only shrinks | Mine, recommended: a sixteenth wrapper would come back with the next feature | — |
| [D5](#d5) | Phase 1's literal pins: each wrapper's result and error text today on a failed call and a timeout; and the cases of `pin.py`'s real survivors: P1 a failure names the last non-blank stderr line (`:64`, `:65`, `:88`); P2 the environment holds `GIT_NO_REPLACE_OBJECTS` and `GIT_NO_LAZY_FETCH` by those names (`:72`); P3 the argv starts with lowercase `git` (`:74`); P4 a bad byte reads as U+FFFD (`:77`, `:79`); P5 `_out` strips both ends (`:89`); P6 the ssh command read from config is stripped (`:111`). Equivalent, recorded, not pinned: the annotation drop (`:69`) and two `Path`/`str` swaps (`:100`, `:110`). The other wrappers' regions were not mutated: their literal pins hold them | Mine, recommended: the plan's rules 2 and 3, a survivor a case | — |
| [D6](#d6) | Phases: 1 pins · moderate; 2 the runner and the cut, plan, build and release wrappers · moderate; 3 converge's wrappers · hard; 4 the conductor's raw two, `pin.py`, `mutate.py`, `review_metrics.py`, `run.py` · moderate; 5 the record · moderate — D111, the threat model's trust boundaries (`:52-62`, `:227-228`, `:294-296`) say every local call runs through the runner, the structure rule, the spec delta modifying every living requirement that names a replaced wrapper (Q427), CHANGELOG | Mine, recommended: Q426 | — |
| [D7](#d7) | A minor, `after: none` (8a has shipped), no `beside:`, `debt: none`, `decide: recommended`; models as 8a's | Mine, recommended: no version open or queued | — |
| [D8](#d8) | Each wrapper passes its own timeout to `run` as it holds it today; only `pin.py`'s local calls, which hold none, take the runner's default | Cut: D3 names no timeout change but `pin.py`'s, and a longer limit a caller set is its own | one timeout for all, which would shorten converge's and the plan check's 600 s unnamed |
| [D9](#d9) | A wrapper keeps its name, signature and return, bytes aside, and its body calls `run`. `Unavailable` goes where the caller put its own start failure, with the runner's words, `git is missing` or `git <command> timed out`, behind the caller's lead. A caller that caught `OSError` or `subprocess.TimeoutExpired` from the call catches `Unavailable` beside them. The table in [The wrappers](#the-wrappers) names each | Cut: [D2](#d2) says it; one table lets the build and the reviewer read each text | a new error type per wrapper |
| [D10](#d10) | The calls the brief's regions reach and its list omits move too: `cut_context.py`'s `git show` and `git rev-parse`, `verify_check.py`'s `git grep`, `rev-parse`, `read-tree` and `archive`, `gate_check.py`'s `export`, `gate_run.py`'s `git diff --quiet`, and `scripts/metrics/run.py`'s `merge-base`. A tar the runner would read as text goes to a file with `-o` and is read from it | Cut: the title says every other local git call, and [D4](#d4) would fail on each | leaving them to `GIT_SITES`, which only shrinks |
| [D11](#d11) | The rule of [D4](#d4) reads a list literal whose first item is the string `git`, anywhere in a script outside the home and outside a comparison; `GIT_SITES` holds `(file, function)` pairs, and a pair that no longer matches fails. The pairs are the operator scripts', and two that build an argv another runner runs: `_evidence` of `converge.py`, run in the sandbox, and `search` of `verify_check.py`, whose tail `run` takes. `_outside` and `_scan` start git through the conductor's `_run`, so they hold no such list and need no pair (C1 of [the brief](brief.md)) | Cut: a rule on a `subprocess` call misses the helper form most wrappers use, and `_outside` and `_scan` raise no hit | a list of file names, which hides a new call in a listed file; a rule on a `subprocess` call alone |
| [D12](#d12) | A pin reaches the code by what it runs: a stand-in for `subprocess.run` that records `argv`, `env` and the keywords, or a stub `git` first on `PATH` for a byte; no pin names a constant. A test the move turns red changes only the line by which it reaches the name | Cut: 0185-git-runner design D12, kept so a move cannot kill its own pins | pins that read the constants |
| [D13](#d13) | A script that gains `import mflib.git` gains `git.py` in its row of `docs/modules.md` in the phase that edits it | Cut: `tests/test_structure.py` holds each row to the tree | one edit of the map in the last phase, red until then |

### D1

`run(cwd, *args, env=None, timeout=GIT_TIMEOUT, input=None)`: `input` goes to `subprocess.run` whole, so a call with none runs as before. The environment is the given `env` else `os.environ`, with `GIT_NO_LAZY_FETCH=1` and `GIT_NO_REPLACE_OBJECTS=1` set over it. `_outside` and `_scan` already set the second variable; the runner now does for every call.

### D2

The texts are the callers'. Phase 1 pins each; a phase after it edits a pin only at a change D3 or D9 names.

### D3

A bad byte in git's output no longer raises in a caller that read in the locale's encoding, and no caller reads bytes: it is U+FFFD. `-z` output holds a name that is no UTF-8 as U+FFFD too.

Fix note (2026-12-12, S4): `cut_check._git` reads the runner's two streams apart, so its lines are stdout's, then stderr's, and its stop text joins them in that order.

### D4

Q432 holds, as [D11](#d11) reads it.

### D5

P1–P6 live in `tests/test_pin.py`, the literal pins of the other wrappers in the test file of their script.

### D6

`CHANGELOG.md` is written by the build's per-phase entry, not by a task.

### D7

`roadmap.md` holds no row for this version, and no card of the debt names these wrappers, so none is paid here.

### D8

`TIMEOUT_SECONDS` and `CALL_SECONDS` stay in the scripts that hold them. `pin.py`'s `_git` takes the default of `GIT_TIMEOUT`, and its `_remote` passes it as before.

### D9

A wrapper no other code reads leaves nothing behind; a helper such as `_spawn` of `cut_check.py` or `_run` of `gate_check.py`, which also runs a program that is no git, stays for those.

Fix note (2026-12-12, R2): a timeout names the first argument that is no `-c` or `-C` option and its value, so `_temp_folder`'s and mutate's timeouts read `git rev-parse timed out`, not `git -C timed out`; a `cwd` that does not exist reads `git <command>: <the error>`, not `git is missing`; and a release's `Git.result` catches `OSError` beside `Unavailable`.

### D10

`verify_check.py`'s `git archive --format=tar HEAD` printed a tar to stdout, which text cannot hold. It becomes `git archive --format=tar -o <file> HEAD` in the scratch directory, and `tarfile` reads the file. `gate_check.py`'s export already names `--output`.

### D11

A comparison such as `words[:2] == ["git", "grep"]` parses a `Verify:` and is no hit; a tuple such as the conductor's list of tools is no list literal.

### D12

A stub `git` on `PATH` serves a case that reads bytes, as a patched `subprocess.run` never decodes.

### D13

The rows of `docs/modules.md` named in [tasks](tasks.md) are the ones that gain `git.py`.

## The wrappers

Each row: the wrapper today, then what it does after, per [D9](#d9). Every wrapper calls `mflib.git.run` with its own timeout ([D8](#d8)).

| file | wrapper | on a failed exit | on `Unavailable` |
|---|---|---|---|
| `skills/mf-ship/scripts/conduct.py` | `_temp_folder` | a zero exit means a repo: `Stop(2, "conduct: cannot run — TMPDIR <dir> lies inside a git repository")`, as today | `Stop(2, "conduct: cannot run — <runner's words>")`; `-C <dir>` stays in the argv and the call runs from the current directory, so a missing or unreadable `TMPDIR` is a failed exit and reaches `mkdtemp` as it does today, and a timeout reads `git -C timed out` (C2 of [the brief](brief.md)) |
| `skills/mf-ship/scripts/conduct.py` | `_git_input` | `Stop(2, "conduct: cannot run — git <command> failed: <last line>")`, as today | `Stop(2, "conduct: cannot run — <runner's words>")`, as `_run` |
| `skills/mf-ship/scripts/pin.py` | `_git`, `_out`, `_why`, `_remote` | `Refused("git <command> failed: <last non-blank line>")`; `_why` stays | `Refused(<runner's words>)`; the callers' `FAILURES` tuple stays |
| `skills/mf-release/scripts/release.py` | `Git.result`, `out`, `ok` | `cannot("git <command> failed: <last line>")` | `cannot(<runner's words>)`; `RUN_OPTIONS` ahead of `args` only under `--run`; `_exec` stays for the programs that are no git |
| `skills/mf-release/scripts/next_tag.py` | `default_branch`, `main` | `main` prints `next_tag: cannot run — <error>` and exits 2 | the same line with the runner's words |
| `skills/mf-converge/scripts/converge.py` | `git`, `_runner`, `_shown`, `ancestor`, `added`'s show | `git`: `Halt("git <command> failed: <stderr stripped>")`; the others read the exit as they do | `Halt(<runner's words>)` |
| `skills/mf-converge/scripts/converge.py` | `_debt_git` | `Halt("<PLAIN> git <command> failed: <stderr, spaces joined>")` | `Halt("<PLAIN> git <command> could not run: <runner's words>")`; `RUN_OPTIONS` ahead of `args` |
| `skills/mf-converge/scripts/plan_check.py` | `_git` | `Stop("git <command> failed: <first line>")` | `Stop(<runner's words>)` |
| `skills/mf-converge/scripts/skip_stub.py` | `_git` | `Stop("no repository with a commit here")` | `Stop(<runner's words>)` |
| `skills/mf-converge/scripts/gate_check.py` | `_git`, `export` | `Stop(2, "gate: cannot check — <what> failed: <first line>")` | `Stop(2, "gate: cannot check — <runner's words>")`; `env` holds `LC_ALL=C` |
| `skills/mf-converge/scripts/gate_run.py` | `_git`, the `diff --quiet` call | `Stop(2, "gate: cannot run — git <command> failed: <first line>")` | `Stop(2, "gate: cannot run — <runner's words>")` |
| `skills/mf-cut-change/scripts/cut_check.py` | `_git` | `Stop("git <command> failed: <output lines joined>")` above exit 1 | `Stop(<runner's words>)`; `_spawn` stays for `openspec` and the scripts |
| `skills/mf-cut-change/scripts/cut_context.py` | the `git show` and `git rev-parse` calls | `Stop(2, "cut_context: cannot write — <what>: …")` as today | `Stop(2, "cut_context: cannot write — <what>: <runner's words>")`; `_run` stays for the scripts |
| `skills/mf-cut-change/scripts/cut_pre.py` | `_git` | `Stop("git <command> failed: <first line>")` outside `ok` | `Stop("git <command> did not run")`; `_tool` stays for `openspec` and `make` |
| `skills/mf-cut-change/scripts/facts.py` | `_git` | `Stop(2, "facts: cannot place — git <command> failed: <first line>")` above exit 1 | `Stop(2, "facts: cannot place — git: <runner's words>")`; `_run` stays for the brief check |
| `skills/mf-cut-change/scripts/verify_check.py` | `_git`, `Head.run`, `resolves`, `index`, `export` | `Stop(2, "verify: cannot check — <what> failed: <first line>")`; a `git grep` above exit 1 is `Unparsed` | `Stop(2, "verify: cannot check — <runner's words>")`; `_spawn` stays for `grep` |
| `skills/mf-cut-change/scripts/awake.py` | `_record` | `Stop("awake: cannot run — not in a git repository")` on the English line, else `… git rev-parse failed: <first line>; run it as …` | `Stop("awake: cannot run — <runner's words>")`; `env` holds `LC_ALL=C` |
| `skills/mf-build/scripts/metrics.py` | `_git`, `mf_version` | a non-zero exit raises `CalledProcessError`, from `check_returncode()` | `OSError(<runner's words>)`, where `mf_version` catches `OSError` |
| `skills/mf-plan/scripts/roadmap.py` | `git` | `Refused(<stderr stripped>)` | `Refused("cannot run git: <runner's words>")` |
| `skills/mf-plan/scripts/brief_check.py` | `write` | `brief: cannot write — <first stderr line>` | `brief: cannot write — <runner's words>` |
| `skills/mf-mutate/scripts/mutate.py` | `git` and its callers | `CalledProcessError` from `check_returncode()`; `Refused("<patch> does not apply: <stderr>")` reads text | `Refused(<runner's words>)` |
| `skills/mf-review-metrics/scripts/review_metrics.py` | `_git_lines` | `[]` | `[]` |
| `scripts/metrics/run.py` | `_git`, the `merge-base` call | `CalledProcessError` from `check_returncode()`; `Gap` as today | `OSError(<runner's words>)` |

## Tests

Unit tests only: no end-to-end test is added, so no run of one (0 tests × 0 engines), per `T1`. Each pin is a unit test of a wrapper in its script's own test file, or in `tests/test_git.py`.

| measure | before | command |
|---|---|---|
| tests of the runner and the 8a pins | 13 | `git grep -c '^def test_' -- tests/test_git.py` |
| tests of `pin.py` | 16 | `git grep -c '^def test_' -- tests/test_pin.py` |
| tests of the structure rules | 101 | `git grep -c '^def test_' -- tests/test_structure.py` |
| tests of the cut's check | 60 | `git grep -c '^def test_' -- tests/test_cut_check.py` |
| tests of the plan check | 32 | `git grep -c '^def test_' -- tests/test_plan_check.py` |

The test files, by phase: 1 pins them all, 2 to 4 edit them as the wrappers move, 5 adds the rule.

| phase | test files |
|---|---|
| 1 | `tests/test_git.py`, `tests/test_pin.py`, `tests/test_release.py`, `tests/test_next_tag.py`, `tests/test_plan_check.py`, `tests/test_skip_stub.py`, `tests/test_gate_check.py`, `tests/test_gate_run.py`, `tests/test_cut_check.py`, `tests/test_cut_context.py`, `tests/test_cut_pre.py`, `tests/test_facts.py`, `tests/test_verify_check.py`, `tests/test_awake.py`, `tests/test_metrics.py`, `tests/test_roadmap.py`, `tests/test_brief_check.py`, `tests/test_mutate.py`, `tests/test_review_metrics.py`, `tests/test_metric_scripts.py` |
| 2 | `tests/test_git.py`, `tests/test_integrate.py`, and the files of phase 1 for the cut, plan, build and release wrappers |
| 3 | `tests/test_git.py`, `tests/test_debt_pins_converge.py`, `tests/test_converge.py`, `tests/test_plan_check.py`, `tests/test_skip_stub.py`, `tests/test_gate_check.py`, `tests/test_gate_run.py` |
| 4 | `tests/test_git.py`, `tests/test_upgrade.py`, `tests/test_conduct.py`, `tests/test_pin.py`, `tests/test_mutate.py`, `tests/test_review_metrics.py`, `tests/test_metric_scripts.py` |
| 5 | `tests/test_structure.py` |

- **A pin of phase 1** holds before the move: its `Verify:` passes now, and a move that changes a text turns it red until its edit.
- **Added:** the literal pins of phase 1 and the cases P1–P6; a test of `input` and of the replace guard in `tests/test_git.py`; the structure rule and its stale-entry check in `tests/test_structure.py`. A pin that runs over 1 s carries `slow`, per `T1`.
- **Edited, not removed:** the 8a pins of `tests/test_git.py` and `tests/test_integrate.py` that name the runner's environment and keywords; each pin of phase 1 whose text a decision here names.
- **Removed or merged:** none, so `I16` has no table.
- **Twin, `T6`:** the structure rule's twin is a unit test in `tests/test_structure.py` that feeds it a source holding a raw call and expects the failure.

## Dependencies

None.

## Risks / Trade-offs

- **A wrapper's text drifts in the move.** Phase 1 pins each text first, so a drift is a red test and not a silent change.
- **A stand-in `subprocess.run` that a test patches on the shared module** reaches the runner as well as the wrapper. The pins record `argv` and keywords and return a finished process, so they hold on both sides of the move.
- **Replace objects off changes what a call reads** where a repo's `refs/replace` was meant. The line holds none, and the worker could plant one: the guard is the point.
- **`-z` output with a name that is no UTF-8** reads as U+FFFD in `mutate.py`'s `ls-files`. A target whose file names are not UTF-8 is not a case the tool meets.
- **A rule on list literals can miss an argv built by a call.** The rule holds the shape the code uses today; a reader of the diff holds the rest.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins, the runner with the cut, plan, build and release wrappers, converge's, the rest, the record.
