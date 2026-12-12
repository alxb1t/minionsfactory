# git runner · a minor · hard · 2026-12-12

**One hardened runner for git in place of fifteen**

At a45a08db, 2026-12-12.

Roadmap row 8, no draft, planned under `decide=recommended`. Q419, a change to the threat model's trust boundaries
and the shared home's surface, was the person's (2026-12-12). Numbers go on at Q419. Each line below that names a
wrapper the versions take out says so: the plan check reads this brief's copy.

## Facts

### The record

- The plan's target puts the git runner in the shared home, among the helpers; no list of the sites is written (`docs/refactoring/plan.md:17`, `docs/refactoring/plan.md:53` at `a45a08db`)
- The home runs no git: `judged.py` takes each site's own runner as a `Git` callable and raises `GitFailed` (`skills/mflib/judged.py:1-35` at `a45a08db`)
- `GIT_TIMEOUT = 60` and `SSH_COMMAND` stand in `line.py`, "the seconds a remote git call may run"; the conductor also times two `uv run` calls with it (`skills/mflib/line.py:75-79` at `a45a08db`)
- The structure test's OS words are `sandbox-exec`, `bwrap`, `caffeinate`, `sysctl`, `ps`: git is no OS command to it (`tests/test_structure.py:105` at `a45a08db`)
- The highest decision is D109; these versions' are D110 and D111 (`docs/decisions.md:160` at `a45a08db`)

### The wrappers already hardened

- The conductor's `_run` and integrate's `_run` are one body, each to be replaced by the home's runner: `["git", *NO_HOOKS, *args]`, UTF-8 with replace, `GIT_NO_LAZY_FETCH=1`, 60 s, a missing git and a timeout each a `Stop(2)` naming the script; the conductor's `_git` and `_maybe` read over it (`skills/mf-ship/scripts/conduct.py:454-490`, `skills/mf-integrate/scripts/integrate.py:61-89` at `a45a08db`)
- `NO_HOOKS` is defined three times and `RUN_OPTIONS` twice, each copy byte for byte the same, each to be replaced by the home's one (`skills/mf-ship/scripts/conduct.py:347`, `skills/mf-ship/scripts/pin.py:27`, `skills/mf-integrate/scripts/integrate.py:42`, `skills/mf-converge/scripts/converge.py:95-98`, `skills/mf-release/scripts/release.py:57-60` at `a45a08db`)
- The conductor's remote door: `_outside` and `_remote` from a scratch repo for `origin`, `_scan` with `GIT_CONFIG_NOSYSTEM`; they stay (`skills/mf-ship/scripts/conduct.py:2070-2166` at `a45a08db`)

### The other wrappers

- The conductor's `_temp_folder` runs git raw with no hook flags and `_git_input` with no lazy-fetch guard, each to be replaced by the runner (`skills/mf-ship/scripts/conduct.py:3481-3500`, `skills/mf-ship/scripts/conduct.py:7894-7910` at `a45a08db`)
- `pin.py`'s `_git` has no timeout for a local call and always sets `GIT_NO_REPLACE_OBJECTS`, to be replaced by the runner (`skills/mf-ship/scripts/pin.py:67-114` at `a45a08db`)
- The release's `_exec` and `Git` apply `RUN_OPTIONS` only under `--run`, to be replaced by the runner (`skills/mf-release/scripts/release.py:91-145` at `a45a08db`)
- Converge's `git`, `_runner`, `_shown`, `ancestor` and `added` run with no hook or lazy-fetch guard at 600 s; only `_debt_git` applies `RUN_OPTIONS`; the plan check, `skip_stub.py`, the gate check and the gate run each wrap git their own way, the gate check alone pinning `LC_ALL=C`; each to be replaced by the runner (`skills/mf-converge/scripts/converge.py:283-294`, `skills/mf-converge/scripts/converge.py:1421-1438`, `skills/mf-converge/scripts/plan_check.py:126-144`, `skills/mf-converge/scripts/skip_stub.py:35-46`, `skills/mf-converge/scripts/gate_check.py:65-89`, `skills/mf-converge/scripts/gate_run.py:41-70` at `a45a08db`)
- The cut's scripts, the build's metrics, the plan's roadmap, the release's tag script, `mutate.py` and `review_metrics.py` each wrap git again, at 60, 120, 300 or 600 s, with no hook guard, each to be replaced by the runner (`skills/mf-cut-change/scripts/cut_check.py:268-283`, `skills/mf-cut-change/scripts/cut_context.py:149-161`, `skills/mf-cut-change/scripts/cut_pre.py:36-61`, `skills/mf-cut-change/scripts/facts.py:66-90`, `skills/mf-cut-change/scripts/verify_check.py:105-125`, `skills/mf-cut-change/scripts/awake.py:32-56`, `skills/mf-build/scripts/metrics.py:198-207`, `skills/mf-plan/scripts/roadmap.py:44-58`, `skills/mf-release/scripts/next_tag.py:40-75`, `skills/mf-mutate/scripts/mutate.py:211-215`, `skills/mf-review-metrics/scripts/review_metrics.py:518-527` at `a45a08db`)
- The operator's scripts under `scripts/` wrap git too; `scripts/metrics/run.py` imports the home, the rest do not (`scripts/corpus.py:36-52`, `scripts/metrics/run.py:120-129`, `scripts/release_tags.py:34-58`, `scripts/cloud_setup.py:76-83` at `a45a08db`)

### The mutation run (exit 1: 114 killed, 23 survived, 127 skipped)

- mutation survivor: str_edit at skills/mf-integrate/scripts/integrate.py:68 (`skills/mf-integrate/scripts/integrate.py:68` at `a45a08db`)
- mutation survivor: call_args at skills/mf-integrate/scripts/integrate.py:71 (`skills/mf-integrate/scripts/integrate.py:71` at `a45a08db`)
- mutation survivor: call_args at skills/mf-integrate/scripts/integrate.py:73 (`skills/mf-integrate/scripts/integrate.py:73` at `a45a08db`)
- mutation survivor: except at skills/mf-integrate/scripts/integrate.py:76 (`skills/mf-integrate/scripts/integrate.py:76` at `a45a08db`)
- mutation survivor: raise at skills/mf-integrate/scripts/integrate.py:77 (`skills/mf-integrate/scripts/integrate.py:77` at `a45a08db`)
- mutation survivor: except at skills/mf-integrate/scripts/integrate.py:78 (`skills/mf-integrate/scripts/integrate.py:78` at `a45a08db`)
- mutation survivor: raise at skills/mf-integrate/scripts/integrate.py:79 (`skills/mf-integrate/scripts/integrate.py:79` at `a45a08db`)
- mutation survivor: operand_drop at skills/mf-integrate/scripts/integrate.py:86 (`skills/mf-integrate/scripts/integrate.py:86` at `a45a08db`)
- mutation survivor: number at skills/mf-integrate/scripts/integrate.py:87 (`skills/mf-integrate/scripts/integrate.py:87` at `a45a08db`)
- mutation survivor: operand_drop at skills/mf-integrate/scripts/integrate.py:92 (`skills/mf-integrate/scripts/integrate.py:92` at `a45a08db`)
- mutation survivor: operand_drop at skills/mf-integrate/scripts/integrate.py:98 (`skills/mf-integrate/scripts/integrate.py:98` at `a45a08db`)
- mutation survivor: unwrap at skills/mf-ship/scripts/pin.py:64 (`skills/mf-ship/scripts/pin.py:64` at `a45a08db`)
- mutation survivor: ret at skills/mf-ship/scripts/pin.py:65 (`skills/mf-ship/scripts/pin.py:65` at `a45a08db`)
- mutation survivor: operand_drop at skills/mf-ship/scripts/pin.py:69 (`skills/mf-ship/scripts/pin.py:69` at `a45a08db`)
- mutation survivor: str_edit at skills/mf-ship/scripts/pin.py:72 (`skills/mf-ship/scripts/pin.py:72` at `a45a08db`)
- mutation survivor: str_edit at skills/mf-ship/scripts/pin.py:74 (`skills/mf-ship/scripts/pin.py:74` at `a45a08db`)
- mutation survivor: call_args at skills/mf-ship/scripts/pin.py:77 (`skills/mf-ship/scripts/pin.py:77` at `a45a08db`)
- mutation survivor: call_args at skills/mf-ship/scripts/pin.py:79 (`skills/mf-ship/scripts/pin.py:79` at `a45a08db`)
- mutation survivor: str_edit at skills/mf-ship/scripts/pin.py:88 (`skills/mf-ship/scripts/pin.py:88` at `a45a08db`)
- mutation survivor: sibling at skills/mf-ship/scripts/pin.py:89 (`skills/mf-ship/scripts/pin.py:89` at `a45a08db`)
- mutation survivor: unwrap at skills/mf-ship/scripts/pin.py:100 (`skills/mf-ship/scripts/pin.py:100` at `a45a08db`)
- mutation survivor: unwrap at skills/mf-ship/scripts/pin.py:110 (`skills/mf-ship/scripts/pin.py:110` at `a45a08db`)
- mutation survivor: unwrap at skills/mf-ship/scripts/pin.py:111 (`skills/mf-ship/scripts/pin.py:111` at `a45a08db`)

### Where the hardening disagrees

- Timeouts of none, 60, 120, 300, 600 and 900 s; hooks and fsmonitor off in five wrappers only; `GIT_NO_LAZY_FETCH` in three; UTF-8 with replace in four, the locale's encoding with no `errors` in seven, which can raise on a bad byte; errors as `Stop`, `Halt`, `Refused`, `cannot()`, `CalledProcessError`, exit 127, `None`, `""` or `[]`; a timeout caught in some and raised in seven (`skills/mf-ship/scripts/pin.py:67-79`, `skills/mf-converge/scripts/converge.py:283-294`, `skills/mf-cut-change/scripts/awake.py:32-56` at `a45a08db`)

### The threat model

- The conductor runs outside the sandbox and a worker can write `.git`: remote calls start from a scratch repo and read no repo's config; local git fetches no missing object (`./THREAT_MODEL.md:54-62` at `a45a08db`)
- A worker can steer the conductor through git config and worktree entries; integrate's calls run with no hook and no lazy fetch, a filter or merge driver still able to run (`./THREAT_MODEL.md:227-228`, `./THREAT_MODEL.md:293-296` at `a45a08db`)
- The surfaces line for `skills/mflib/*` names the home's parts, and running git is none of them (`./THREAT_MODEL.md:183` at `a45a08db`)
- Converge runs at the conductor's rights (D51), and most of its git calls carry no hook or lazy-fetch guard (`skills/mf-converge/scripts/converge.py:283-294` at `a45a08db`)

### Checks (Step 3)

- Debt: 32 cards, past the paydown line of ten; the plan's rule 7 says no paydown first. `0182·R7` triggers on a change that weighs a remote call against D51: the remote door stays as it is, so none fires; `0000·U1` is row 13 (`.factory/debt/0182-R7.md:1`, `docs/refactoring/plan.md:41` at `a45a08db`)
- The bump: each version adds a home module or a decision, a minor (`./AGENTS.md:25-26` at `a45a08db`)
- No package: the runner is `subprocess` (`skills/mf-ship/scripts/conduct.py:454-474` at `a45a08db`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q419 | `skills/mflib/git.py` holds one runner with the conductor's `_run`'s hardening for every local git call — `NO_HOOKS`, `GIT_NO_LAZY_FETCH`, `GIT_NO_REPLACE_OBJECTS`, UTF-8 with replace, `line.GIT_TIMEOUT` by default and a longer timeout a caller passes; `_outside`'s scratch repo stays the one door for a remote call. Hooks and fsmonitor go off for converge's, the cut's, the gate's and the plan's calls; the home runs git; the threat model's trust boundaries (`:54-62`, `:227-228`, `:293-296`), its `skills/mflib/*` surface and `judged.py`'s rule change with it | The person, 2026-12-12: "proceed … as you suggest" |
| Q420 | Timeouts: 60 s by default; converge's, the gate's and the plan check's 600 s calls, the gate check's and metrics' 300 s, `mutate.py`'s 120 s and `cloud_setup.py`'s 900 s pass their own; `pin.py`'s local calls gain the 60 s | Mine, recommended: each long call keeps the bound its work needs; no call runs unbounded |
| Q421 | Scope: every wrapper under `skills/`; under `scripts/`, only `scripts/metrics/run.py`, which imports the home already; the other operator scripts keep their own | Mine, recommended: a script that does not load the home would gain the seed line for one call |
| Q422 | Errors: the runner returns the finished process and raises `mflib.git.Unavailable` with its reason, `git is missing` or `git <command> timed out`; each caller turns it into its own error type and message, its text unchanged | Mine, recommended: the callers' texts are pinned by their tests and read by the conductor's causes |
| Q423 | Two versions. **`git-runner`** (8a), a pure move: `skills/mflib/git.py` with `run`, `Unavailable`, `NO_HOOKS` and `RUN_OPTIONS`; the conductor's and integrate's `_run` bodies, replaced by the home's, each keeping its `Stop(2)` text; every copy of `NO_HOOKS` and `RUN_OPTIONS` replaced by the home's. **`git-hardened`** (8b), `after: git-runner`, the named change: the runner gains `GIT_NO_REPLACE_OBJECTS`, and every other wrapper of Q421 runs through it, gaining the hooks, lazy-fetch and replace guards and UTF-8 with replace | Mine, recommended: 8a is judged as a move, 8b as a change; the roadmap row is done when 8a archives |
| Q424 | 8a's mutation run, at `a45a08db`, over `integrate.py:61-100` and `pin.py:62-114` against `test_integrate` and `test_pin`: 114 killed, 23 survived. Phase 1 of 8a holds a literal case for each real survivor in integrate's `_run`, `_git` and `_maybe`, whose bodies 8a replaces with the home's: G1 a missing git gives `integrate: cannot run — git is missing` (`:77`); G2 a timeout gives `… git <command> timed out` (`:79`); G3 an `OSError` other than a missing git is not caught (`:76`, `:78`); G4 a byte that is not UTF-8 in git's output reads as U+FFFD (`:71`, `:73`); G5 a failure names the first non-blank stderr line, a blank first line passed by (`:86`, `:87`); G6 the argv starts with lowercase `git`, held as a literal, since the Mac's file system finds `GIT` too (`:68`). The two dropped annotations (`:92`, `:98`) are equivalent and not pinned. `pin.py`'s twelve survivors go to 8b's phase 1. The conductor's and the release's wrappers, whose tests take 1–5 min a pass, are held by literal pins | Mine, recommended: the plan's rules 2 and 3, a survivor a case |
| Q425 | 8a's phases: 1 pins · moderate — the conductor's and integrate's `Stop(2)` texts for a missing git, a timeout and a failure, the argv and environment each passes, the constants as literals; 2 the runner · hard — `skills/mflib/git.py`, both bodies replaced by it, the constants once; 3 the record · moderate — D110, the threat model's `skills/mflib/*` surface line gains the runner, `judged.py`'s "runs no git" line, `docs/modules.md`, the spec delta, CHANGELOG | Mine, recommended: the plan's rule 1 |
| Q426 | 8b's phases: 1 pins · moderate — each wrapper's result and error text today on a failed call and a timeout, as literals; 2 the cut's, plan's, build's and release's wrappers · moderate; 3 converge's wrappers · hard, at the conductor's rights; 4 the conductor's raw two, `pin.py`'s, `mutate.py`'s, `review_metrics.py`'s and `run.py`'s · moderate; 5 the record · moderate — D111, the threat model's trust boundaries, a structure rule that fails a `git` argv outside `skills/mflib/git.py` with an exceptions list of the operator scripts Q421 leaves, the spec delta, CHANGELOG | Mine, recommended: each station's wrappers judged together; the structure rule keeps a sixteenth wrapper from coming back |
| Q427 | The spec delta of each version modifies every living requirement that names a wrapper it replaces or the file a hardening lives in, found by `git grep` of the replaced names in `openspec/specs/` | Mine, recommended: 0183's round-1 halt came from a living requirement left naming the old home |
| Q428 | Both minors, `debt: none`, `decide: recommended`; models as 7b's Q418: build Opus 5.5 high, build-moderate Sonnet 5.5 high, both checkers Sonnet 5.5 high, fix Sonnet 5.5 medium, rescue Sonnet 5.5 high, supervise Opus 5.5 high; cut, release and build-close Sonnet 5.5 high | Mine, recommended: no version open or queued; 7b's shape |

## Dependencies

None.

## Phases

```
1  pins          · moderate  the Stop texts, argv, environment and constants today, and cases G1–G6 (Q424, Q425)
2  the runner    · hard      skills/mflib/git.py; the conductor's and integrate's bodies replaced by it; constants once
3  the record    · moderate  D110, the threat model's home surface, judged.py's line, the module map, the spec delta
```

## Not in this

- **`git-hardened` (8b)**: its own brief, from this one, planned after 8a ships and before row 9; Q423, Q426 and Q427 settle it, its facts re-placed at that `main`.
- The remote door, `_outside`, `_remote` and `_scan`: it stays (Q419).
- The operator scripts that do not import the home (Q421).
- `0000·U1`: row 13. The other cards: row 14.

## For the cut

1. **git-runner** · minor · after: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase and `make gate` at the close;
     `uv run pytest tests/test_git.py tests/test_integrate.py tests/test_pin.py -n auto -q` passes;
     `git grep -n -E '^(NO_HOOKS|RUN_OPTIONS) = ' -- skills/` prints only `skills/mflib/git.py` lines, every other copy removed
