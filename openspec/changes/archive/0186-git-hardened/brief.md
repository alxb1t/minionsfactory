# git hardened · a minor · hard · 2026-12-12

**Every other local git call runs through the home's runner, hooks, fsmonitor, lazy fetch and replace objects off**

At fd804c90, 2026-12-12.

Row 8's second half, 8b, from the first half's brief under `decide=recommended`: Q419 (the person's), Q420–Q422, Q423,
Q426 and Q427 settle it. Numbers go on at Q429. Each line below that names a wrapper this version takes out says so:
the plan check reads this brief's copy.

## Facts

### The runner, shipped in 8a

- `skills/mflib/git.py` holds `NO_HOOKS`, `RUN_OPTIONS`, `Unavailable` and `run`: `["git", *NO_HOOKS, *args]`, UTF-8 with replace, `GIT_NO_LAZY_FETCH=1` over a given `env` taken whole, `line.GIT_TIMEOUT` by default; no `input` parameter and no `GIT_NO_REPLACE_OBJECTS` (`skills/mflib/git.py:1-50`, `skills/mflib/line.py:75` at `fd804c90`)
- D110 accepts the unhardened wrappers until 8b and rejected `GIT_NO_REPLACE_OBJECTS` and `input` in 8a (`docs/decisions.md:194-210` at `fd804c90`)
- `judged.py` runs no git itself: a site passes its runner, the home's or its own (`skills/mflib/judged.py:1-5` at `fd804c90`)
- The highest decision is D110; this version's is D111 (`docs/decisions.md:194` at `fd804c90`)

### The wrappers this version replaces

- The conductor's `_temp_folder` runs git raw, bytes, no hook flags, and `_git_input` feeds stdin with no lazy-fetch guard, each to be replaced by the runner (`skills/mf-ship/scripts/conduct.py:3469-3488`, `skills/mf-ship/scripts/conduct.py:7882-7898` at `fd804c90`)
- `pin.py`'s `_git` has no timeout for a local call and always sets `GIT_NO_REPLACE_OBJECTS`; `_why`, `_out` and `_remote` read over it; to be replaced by the runner (`skills/mf-ship/scripts/pin.py:62-114` at `fd804c90`)
- The release's `_exec` and `Git` apply `RUN_OPTIONS` only under `--run`, to be replaced by the runner (`skills/mf-release/scripts/release.py:86-140` at `fd804c90`)
- Converge's `git`, `_runner`, `_shown`, `ancestor` and `added` run with no hook or lazy-fetch guard at 600 s, `_debt_git` with `RUN_OPTIONS`; each to be replaced by the runner (`skills/mf-converge/scripts/converge.py:279-290`, `skills/mf-converge/scripts/converge.py:443-456`, `skills/mf-converge/scripts/converge.py:1135-1144`, `skills/mf-converge/scripts/converge.py:1417-1434`, `skills/mf-converge/scripts/converge.py:1868-1876`, `skills/mf-converge/scripts/converge.py:1920-1955` at `fd804c90`)
- The plan check's `_git` (600 s), `skip_stub.py`'s `_git`, the gate check's `_run`/`_git` (300 s, `LC_ALL=C`) and the gate run's `_run`/`_git`, each to be replaced by the runner (`skills/mf-converge/scripts/plan_check.py:126-144`, `skills/mf-converge/scripts/skip_stub.py:35-46`, `skills/mf-converge/scripts/gate_check.py:65-89`, `skills/mf-converge/scripts/gate_run.py:41-70` at `fd804c90`)
- The cut's `cut_check.py` `_spawn`/`_git`, `cut_context.py` `_run`, `cut_pre.py` `_tool`/`_git`, `facts.py` `_git`/`_run`, `verify_check.py` `_spawn`/`_git` (bytes) and `awake.py`'s `_record`, which matches English stderr, each to be replaced by the runner (`skills/mf-cut-change/scripts/cut_check.py:268-283`, `skills/mf-cut-change/scripts/cut_check.py:552-557`, `skills/mf-cut-change/scripts/cut_context.py:149-161`, `skills/mf-cut-change/scripts/cut_pre.py:36-62`, `skills/mf-cut-change/scripts/facts.py:66-90`, `skills/mf-cut-change/scripts/verify_check.py:105-125`, `skills/mf-cut-change/scripts/awake.py:32-56` at `fd804c90`)
- The build's metrics `_git` and `mf_version` (300 s, `check=True`), the plan's `roadmap.py` `git`, `brief_check.py`'s inline call, the release's `next_tag.py` two calls, `mutate.py`'s `git` (120 s, bytes), `review_metrics.py`'s `_git_lines` and `scripts/metrics/run.py`'s `_git`, each to be replaced by the runner (`skills/mf-build/scripts/metrics.py:198-207`, `skills/mf-build/scripts/metrics.py:256-280`, `skills/mf-plan/scripts/roadmap.py:44-58`, `skills/mf-plan/scripts/brief_check.py:322-351`, `skills/mf-release/scripts/next_tag.py:40-76`, `skills/mf-mutate/scripts/mutate.py:211-215`, `skills/mf-review-metrics/scripts/review_metrics.py:518-527`, `scripts/metrics/run.py:120-129` at `fd804c90`)
- They disagree: timeouts of none, 60, 120, 300 and 600 s; the locale's encoding with no `errors` in seven, which can raise on a bad byte, bytes in three; errors as `Stop`, `Halt`, `Refused`, `cannot()`, `CalledProcessError`, exit 127, `None`, `""` or `[]`; a timeout raised uncaught in six; each copy to be replaced by one runner (`skills/mf-ship/scripts/pin.py:68-81`, `skills/mf-converge/scripts/converge.py:279-290`, `skills/mf-cut-change/scripts/awake.py:32-56` at `fd804c90`)

### The mutation run (8a's, `pin.py`)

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

### The threat model

- The conductor runs outside the sandbox and a worker can write `.git`: remote calls start from a scratch repo and read no repo's config; local git fetches no missing object (`./THREAT_MODEL.md:52-62` at `fd804c90`)
- A worker can steer the conductor through git config and worktree entries; integrate's calls run with no hook and no lazy fetch, a filter or merge driver still able to run (`./THREAT_MODEL.md:227-228`, `./THREAT_MODEL.md:294-296` at `fd804c90`)
- A git too old to read `GIT_NO_LAZY_FETCH` still fetches for a planted promisor (`./THREAT_MODEL.md:307` at `fd804c90`)

### Checks (Step 3)

- Debt: past the paydown line of ten; rule 7 says no paydown first; no card's trigger names these wrappers; `0000·U1` is row 13 (`docs/refactoring/plan.md:41` at `fd804c90`)
- The bump: a decision and a structure rule, a minor (`./AGENTS.md:25-26` at `fd804c90`)
- No package (`skills/mflib/git.py:6-8` at `fd804c90`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|
| Q429 | The runner gains `GIT_NO_REPLACE_OBJECTS=1` beside `GIT_NO_LAZY_FETCH`, and an `input` parameter for stdin; bytes callers (`_temp_folder`, `verify_check.py`, `mutate.py`, converge's `ancestor`) read text through it, no caller decoding git's output itself | Mine, recommended: Q419's hardening; D110 left both to 8b |
| Q430 | Each replaced wrapper keeps its caller's error type and text (Q422); a timeout that propagated uncaught becomes the caller's own failure text, `… git <command> timed out`, and a `CalledProcessError` caller checks the exit itself | Mine, recommended: the callers' texts are pinned and read; an uncaught timeout was a traceback, the one change of shape a person sees |
| Q431 | Named changes: hooks and fsmonitor off, lazy fetch off and replace objects off for every replaced wrapper; UTF-8 with replace, so a bad byte no longer raises; `pin.py`'s local calls gain the 60 s; the gate check keeps `LC_ALL=C` through `env`; `awake.py` matches its stderr with `LC_ALL=C` set through `env` | Mine, recommended: Q419, the person's; the English match needs the C locale to hold |
| Q432 | A structure rule in `tests/test_structure.py`: a `git` argv head in a `subprocess` call outside `skills/mflib/git.py` fails, its list `GIT_SITES` holding the operator scripts Q421 leaves (`scripts/corpus.py`, `scripts/release_tags.py`, `scripts/cloud_setup.py`, `scripts/docstrings.py`, `scripts/metrics/conformance.py`, `scripts/metrics/debt.py`) and the remote door's `_outside` and `_scan`, a list that only shrinks | Mine, recommended: a sixteenth wrapper would come back with the next feature |
| Q433 | Phase 1's literal pins: each wrapper's result and error text today on a failed call and a timeout; and the cases of `pin.py`'s real survivors: P1 a failure names the last non-blank stderr line (`:64`, `:65`, `:88`); P2 the environment holds `GIT_NO_REPLACE_OBJECTS` and `GIT_NO_LAZY_FETCH` by those names (`:72`); P3 the argv starts with lowercase `git` (`:74`); P4 a bad byte reads as U+FFFD (`:77`, `:79`); P5 `_out` strips both ends (`:89`); P6 the ssh command read from config is stripped (`:111`). Equivalent, recorded, not pinned: the annotation drop (`:69`) and two `Path`/`str` swaps (`:100`, `:110`). The other wrappers' regions were not mutated: their literal pins hold them | Mine, recommended: the plan's rules 2 and 3, a survivor a case |
| Q434 | Phases: 1 pins · moderate; 2 the runner and the cut, plan, build and release wrappers · moderate; 3 converge's wrappers · hard; 4 the conductor's raw two, `pin.py`, `mutate.py`, `review_metrics.py`, `run.py` · moderate; 5 the record · moderate — D111, the threat model's trust boundaries (`:52-62`, `:227-228`, `:294-296`) say every local call runs through the runner, the structure rule, the spec delta modifying every living requirement that names a replaced wrapper (Q427), CHANGELOG | Mine, recommended: Q426 |
| Q435 | A minor, `after: none` (8a has shipped), no `beside:`, `debt: none`, `decide: recommended`; models as 8a's | Mine, recommended: no version open or queued |
| C1 | decided by the cutter: Q432's rule reads a list literal headed `git` anywhere in a script outside the home and outside a comparison, and `GIT_SITES` holds `(file, function)` pairs, the operator scripts' and two that build an argv another runner runs (`_evidence` of `converge.py`, `search` of `verify_check.py`); `_outside` and `_scan` hold no such list and need no pair | the plan review showed a rule on a `subprocess` call misses the helper form most wrappers use and leaves `clone_tag` of `cloud_setup.py` stale |
| C2 | decided by the cutter: `_temp_folder` keeps `-C <dir>` in its argv and runs from the current directory, so a missing or unreadable `TMPDIR` is a failed exit as today, and its timeout words read `git -C timed out` | the folder as `cwd` reads a missing or unreadable folder as a missing git or a raw `PermissionError` |

## Dependencies

None.

## Phases

```
1  pins                    · moderate  each wrapper's result and error text today; cases P1–P6 (Q433)
2  the runner and the cut  · moderate  the runner's replace guard and input; the cut, plan, build and release wrappers
3  converge                · hard      converge's wrappers through the runner, at the conductor's rights
4  the rest                · moderate  the conductor's raw two, pin.py, mutate.py, review_metrics.py, run.py
5  the record              · moderate  D111, the trust boundaries, the structure rule, the spec delta, CHANGELOG
```

## Not in this

- The remote door, `_outside`, `_remote` and `_scan` (Q419).
- The operator scripts that do not import the home (Q421, Q432).
- `0000·U1`: row 13. The other cards: row 14.

## For the cut

1. **git-hardened** · minor · after: none · debt: none · decide: recommended
   - models: build claude-opus-5-5 high · converge claude-sonnet-5-5 high · release claude-sonnet-5-5 high · cut claude-sonnet-5-5 high · build-moderate claude-sonnet-5-5 high · build-close claude-sonnet-5-5 high · conformance claude-sonnet-5-5 high · adversarial claude-sonnet-5-5 high · fix claude-sonnet-5-5 medium · rescue claude-sonnet-5-5 high · supervise claude-opus-5-5 high
   - **Acceptance:** `make check` at every phase and `make gate` at the close;
     `uv run pytest tests/test_git.py tests/test_structure.py tests/test_pin.py tests/test_cut_check.py tests/test_plan_check.py -n auto -q` passes;
     `git grep -n -F 'GIT_SITES' -- tests/test_structure.py` prints the list, the replaced wrappers removed from it
