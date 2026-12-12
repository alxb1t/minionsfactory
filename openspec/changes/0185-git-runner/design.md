# Git runner — design

The one hardened git body moves into the shared home as `skills/mflib/git.py`, and every copy of its constants goes. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

Many wrappers run git. Two of them, the conductor's `_run` in `skills/mf-ship/scripts/conduct.py` and integrate's `_run` in `skills/mf-integrate/scripts/integrate.py`, are one body: `["git", *NO_HOOKS, *args]`, UTF-8 with replace, `GIT_NO_LAZY_FETCH=1`, 60 s, and a missing git or a timeout as `Stop(2)`. `NO_HOOKS` stands in `conduct.py`, `pin.py` and `integrate.py`, and `RUN_OPTIONS` in `converge.py` and `release.py`, each copy the same. The home's one replaces them all.

The roadmap's row 8 splits into 8a and 8b ([D5](#d5)). This one, 8a, is a move judged as a move: the home takes the one body and the constants, and no behaviour changes. A mutation run over both bodies found survivors, which phase 1 turns into literal cases first ([D6](#d6)).

```
before                                  after
conduct._run ──┐                        conduct._run ──┐  turn Unavailable
integrate._run ┴─ one body, twice       integrate._run ┴─▶ mflib.git.run ─▶ git
3 copies, 2 copies           →          1 copy each, in git.py
```

## Goals / Non-Goals

- Goals: one runner and one copy of each constant, every text, argv and environment of both bodies unchanged, each survivor of the mutation run pinned by a literal case before the move, the record agreeing with the code.
- Non-Goals: the unhardened wrappers, `GIT_NO_REPLACE_OBJECTS`, the structure rule against a raw git argv and the threat model's trust boundaries, all 8b ([D5](#d5), [D8](#d8)); the remote door ([D1](#d1)); the operator scripts that load no home ([D3](#d3)).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `skills/mflib/git.py` holds one runner with the conductor's `_run`'s hardening for every local git call — `NO_HOOKS`, `GIT_NO_LAZY_FETCH`, `GIT_NO_REPLACE_OBJECTS`, UTF-8 with replace, `line.GIT_TIMEOUT` by default and a longer timeout a caller passes; `_outside`'s scratch repo stays the one door for a remote call. Hooks and fsmonitor go off for converge's, the cut's, the gate's and the plan's calls; the home runs git; the threat model's trust boundaries (`:54-62`, `:227-228`, `:293-296`), its `skills/mflib/*` surface and `judged.py`'s rule change with it | The person, 2026-12-12: "proceed … as you suggest" | — |
| [D2](#d2) | Timeouts: 60 s by default; converge's, the gate's and the plan check's 600 s calls, the gate check's and metrics' 300 s, `mutate.py`'s 120 s and `cloud_setup.py`'s 900 s pass their own; `pin.py`'s local calls gain the 60 s | Mine, recommended: each long call keeps the bound its work needs; no call runs unbounded | — |
| [D3](#d3) | Scope: every wrapper under `skills/`; under `scripts/`, only `scripts/metrics/run.py`, which imports the home already; the other operator scripts keep their own | Mine, recommended: a script that does not load the home would gain the seed line for one call | — |
| [D4](#d4) | Errors: the runner returns the finished process and raises `mflib.git.Unavailable` with its reason, `git is missing` or `git <command> timed out`; each caller turns it into its own error type and message, its text unchanged | Mine, recommended: the callers' texts are pinned by their tests and read by the conductor's causes | — |
| [D5](#d5) | Two versions. **`git-runner`** (8a), a pure move: `skills/mflib/git.py` with `run`, `Unavailable`, `NO_HOOKS` and `RUN_OPTIONS`; the conductor's and integrate's `_run` bodies, replaced by the home's, each keeping its `Stop(2)` text; every copy of `NO_HOOKS` and `RUN_OPTIONS` replaced by the home's. **`git-hardened`** (8b), `after: git-runner`, the named change: the runner gains `GIT_NO_REPLACE_OBJECTS`, and every other wrapper of Q421 runs through it, gaining the hooks, lazy-fetch and replace guards and UTF-8 with replace | Mine, recommended: 8a is judged as a move, 8b as a change; the roadmap row is done when 8a archives | — |
| [D6](#d6) | 8a's mutation run, at `a45a08db`, over `integrate.py:61-100` and `pin.py:62-114` against `test_integrate` and `test_pin`: 114 killed, 23 survived. Phase 1 of 8a holds a literal case for each real survivor in integrate's `_run`, `_git` and `_maybe`, whose bodies 8a replaces with the home's: G1 a missing git gives `integrate: cannot run — git is missing` (`:77`); G2 a timeout gives `… git <command> timed out` (`:79`); G3 an `OSError` other than a missing git is not caught (`:76`, `:78`); G4 a byte that is not UTF-8 in git's output reads as U+FFFD (`:71`, `:73`); G5 a failure names the first non-blank stderr line, a blank first line passed by (`:86`, `:87`); G6 the argv starts with lowercase `git`, held as a literal, since the Mac's file system finds `GIT` too (`:68`). The two dropped annotations (`:92`, `:98`) are equivalent and not pinned. `pin.py`'s twelve survivors go to 8b's phase 1. The conductor's and the release's wrappers, whose tests take 1–5 min a pass, are held by literal pins | Mine, recommended: the plan's rules 2 and 3, a survivor a case | — |
| [D7](#d7) | 8a's phases: 1 pins · moderate — the conductor's and integrate's `Stop(2)` texts for a missing git, a timeout and a failure, the argv and environment each passes, the constants as literals; 2 the runner · hard — `skills/mflib/git.py`, both bodies replaced by it, the constants once; 3 the record · moderate — D110, the threat model's `skills/mflib/*` surface line gains the runner, `judged.py`'s "runs no git" line, `docs/modules.md`, the spec delta, CHANGELOG | Mine, recommended: the plan's rule 1 | — |
| [D8](#d8) | 8b's phases: 1 pins · moderate — each wrapper's result and error text today on a failed call and a timeout, as literals; 2 the cut's, plan's, build's and release's wrappers · moderate; 3 converge's wrappers · hard, at the conductor's rights; 4 the conductor's raw two, `pin.py`'s, `mutate.py`'s, `review_metrics.py`'s and `run.py`'s · moderate; 5 the record · moderate — D111, the threat model's trust boundaries, a structure rule that fails a `git` argv outside `skills/mflib/git.py` with an exceptions list of the operator scripts Q421 leaves, the spec delta, CHANGELOG | Mine, recommended: each station's wrappers judged together; the structure rule keeps a sixteenth wrapper from coming back | — |
| [D9](#d9) | The spec delta of each version modifies every living requirement that names a wrapper it replaces or the file a hardening lives in, found by `git grep` of the replaced names in `openspec/specs/` | Mine, recommended: 0183's round-1 halt came from a living requirement left naming the old home | — |
| [D10](#d10) | Both minors, `debt: none`, `decide: recommended`; models as 7b's Q418: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 7b's shape | — |
| [D11](#d11) | The surface of `git.py`: `run(cwd, *args, env=None, timeout=line.GIT_TIMEOUT)` returns the finished `subprocess.CompletedProcess[str]`; `Unavailable` is an `Exception`; `NO_HOOKS` and `RUN_OPTIONS` are the tuples of today. `run` calls `subprocess.run` through the module's attribute, takes `env` whole when given, else `os.environ`, and sets `GIT_NO_LAZY_FETCH=1` over it. It has no `GIT_NO_REPLACE_OBJECTS` and no `input`: both are 8b's | Cut: Q423 makes 8a a pure move of the conductor's body; a test that patches `subprocess.run` then reaches the home as it reached the bodies | `env` merged over `os.environ`, which would change the conductor's `_outside` calls |
| [D12](#d12) | The pins reach the code by what it runs, never by a name inside it: a patch of `subprocess.run` that records `argv`, `env` and the keywords, or a stub `git` first on `PATH`. Integrate's cases are in `tests/test_integrate.py`, the conductor's, `_git_input`'s, `_debt_git`'s and `pin.py`'s in the new `tests/test_git.py`, the release's in `tests/test_release.py` | Cut: a pin that names `NO_HOOKS` or `TIMEOUT_SECONDS` dies when the move removes the name; the move rule lets only the line by which a test reaches a name change | pins that read the constants by name |
| [D13](#d13) | The module map's rows move to phase 2: `skills/mflib/git.py` as a `home` row and `git.py` in the `names` cell of each script that loads it. Phase 3 edits the `home` line's prose | Cut: `tests/test_structure.py` holds the table to the tree, so a phase that adds a module and its loads ends green only with its rows, as each phase must | the rows in phase 3, with a phase 2 red |
| [D14](#d14) | The delta adds `One module holds the git runner` and modifies the requirements that name what the move changes: the conductor's own git, integrate's git, the options of converge's debt commit, the judged-head rule's "runs no git", and the git timeout of the home's table | Cut: [D9](#d9)'s `git grep` of the replaced names and the home's files in `openspec/specs/sdd/spec.md`; `Every worktree resolves one run directory` keeps "each script keeps its own git call", which names each script's own `rev-parse` call for the run directory and stays true | a delta of the added requirement alone, which leaves lines naming the old home |

### D1

The home holds the one runner for a local git call. The remote door of the conductor, `_outside`, `_remote` and `_scan`, stays as it is: a remote call starts from a scratch repo and reads no repo's config. The trust boundaries of the threat model change in 8b; this version adds the runner to the home's surface line.

### D2

`line.GIT_TIMEOUT`, 60 s, is the default. In 8a no caller passes another: the conductor's `_run` passes the `timeout` it was given, 60 s by default, and integrate's passes none.

### D3

Only `scripts/metrics/run.py` of the operator scripts imports the home. 8a moves none of them.

### D4

`run` returns the process whatever its exit. It raises `Unavailable` for a missing git, `git is missing`, and a timeout, `git <command> timed out`; an `OSError` of another kind is not caught.

The conductor's `_run` raises `Stop(2, f"conduct: cannot run — {error}")` and integrate's `Stop(2, f"integrate: cannot run — {error}")`, so each text is as it was.

### D5

8a is this change. 8b is not cut here: its brief follows once 8a ships, and its facts are placed again at that `main`.

### D6

The cases, each a literal in `tests/test_integrate.py`, one for each real survivor in integrate's `_run`, `_git` and `_maybe`:

- G1: a missing git stops with exit 2 and `integrate: cannot run — git is missing` (survivor `:77`).
- G2: a timeout stops with exit 2 and `integrate: cannot run — git <command> timed out` (`:79`).
- G3: an `OSError` other than a missing git is not caught (`:76`, `:78`).
- G4: a byte that is no UTF-8 in git's output reads as U+FFFD (`:71`, `:73`).
- G5: a failure names the first non-blank stderr line, a blank first line passed by; no stderr line gives `exit <code>` (`:86`, `:87`).
- G6: the argv starts with the lowercase literal `git` and holds the hook options before the arguments (`:68`).

`pin.py`'s survivors go to 8b's phase 1. The conductor's and the release's wrappers, whose tests run 1–5 min a pass, are held by literal pins in `tests/test_git.py` and `tests/test_release.py`.

### D7

Phase 1 is the pins, phase 2 the runner, phase 3 the record. The pins pass on the code as it stands and on the code as it will stand.

### D8

8b's phases and structure rule are its own brief's. Nothing of them is built here.

### D9

Step 5 of the record phase names each replaced identifier in a `git grep` of `openspec/specs/` and `docs/`. A requirement that still names one is a MODIFIED block of the delta, written whole.

### D10

The models of the run are the brief's, and `debt` is none.

### D11

`git.py` imports the standard library and `line.py`, which the module map records as `line.py` in its `names` cell. A caller loads it as `mflib.git`, after the seed line of its folder.

### D12

A case that reads git's output bytes, G4 and the home's bad-byte case, uses the stub `git` on `PATH`: a patched `subprocess.run` never decodes. A test that patches `subprocess.run` on the shared module object reaches the home's `run`, the conductor's `_git_input` and `pin.py`'s `_git` alike, as one module object serves each loaded script.

The conductor's cases hold, as literals: a missing git → `Stop` code 2, `conduct: cannot run — git is missing`; a timeout → `conduct: cannot run — git status timed out`; a failure of `_git` → `conduct: cannot run — git status failed: <first non-blank stderr line>`, or `exit <code>` for none; `_maybe` → `None` on a non-zero exit; argv `["git", "-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null", "status"]`; `GIT_NO_LAZY_FETCH` `"1"` in the environment, a given `env` taken whole, `encoding="utf-8"`, `errors="replace"`, `capture_output=True`, and the timeout the caller passed, else 60 s.

### D13

The structure test's other rules are no concern of the move: `git` is no OS word of `_OS_WORDS`, and `git.py` is in the home folder `skills/mflib/`, which matches the threat model's `skills/mflib/*` glob.

### D14

The modified requirements are copied whole into `specs/sdd/spec.md`, each with one sentence changed. The tasks of phase 3 re-check the delta against the built tree with the `git grep` of [D9](#d9).

## Tests

The change adds unit tests and no end-to-end run: no browser, so no engine.

| layer | adds | where | count command |
|---|---|---|---|
| unit | the home's runner: argv, environment, `Unavailable` for a missing git and a timeout, an `OSError` that escapes, a bad byte, a planted hook that does not run on a commit in a temporary repository, the constants as literals | `tests/test_git.py`, new | `git grep -c -E '^def test_' -- tests/test_git.py` prints nothing today |
| unit | pins of the conductor's `_run`, `_git`, `_maybe`, `_git_input`, of converge's `_debt_git` and of `pin.py`'s `_git`; the conductor's script is loaded through `tests/conduct_load.py`, which is not edited | `tests/test_git.py` | the same |
| unit | G1 to G6 and the failure, timeout and argv cases of integrate's `_run`, `_git`, `_maybe` | `tests/test_integrate.py` | `git grep -c -E '^def test_' -- tests/test_integrate.py` prints `25` today |
| unit | the release's `Git.argv` pin reads the options as a literal | `tests/test_release.py`, an edit of one test | `git grep -c -E '^def test_' -- tests/test_release.py` prints `103` today |

[T1](../../../CODING_STANDARDS.md): each case is at the lowest layer that can fail, a unit test on a stub or a patched `subprocess.run`, the planted hook alone on a temporary repository; the pins of `tests/test_integrate.py` need no repository. [T2](../../../CODING_STANDARDS.md): no new end-to-end test, so no reason to give. A new test over 1 s carries the `slow` marker.

No test is deleted or merged, so the table of [T5](../../../CODING_STANDARDS.md) is empty.

## Dependencies

None.

## Risks / Trade-offs

- A pin that passes only on the new code would prove nothing: each pin of phase 1 runs on the code as it stands, before phase 2 edits a script.
- A test elsewhere that patches the `subprocess` of one script reaches the home too, as the module is one object. The pins and the tests of phase 2 catch a patch that no longer reaches git.
- The unhardened wrappers stay as they are until 8b: the debt of the version is a known gap, carried by the roadmap's row 8.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins, the runner, the record.
