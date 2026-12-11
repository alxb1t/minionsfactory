# Cloud line — design

How a cloud run shows its log on origin, how this machine reads it, what stops a run's spend and how one session a version starts itself. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

[0181-autonomous-plan](../0181-autonomous-plan/design.md) built the left half of the loop: `roadmap.py next` names the next version and `mf-plan decide=recommended` plans it unattended. This version builds the right half.

```
 routine ──▶ session ──▶ conduct.py line --loop ──▶ next row ──▶ mf-plan decide=recommended
                              │ reads                                     │ queues the cut
                              ▼                                           ▼
                    origin: mf/changes/*  ◀── reservation          conduct.py run ── worker ── worker …
                            mf/log        ◀── run log, pushed          │  sum of total_cost_usd ≥ run_usd
                            main + tag    ◀── release                  ▼  halt, cause budget
```

Today only the default branch, a release tag and the reservations reach origin. The run log, claim and queue stay on the machine, a halt shows nowhere, and nothing caps a run's cost.

## Goals / Non-Goals

- Goals: the run log on origin where the machine opts in; one command that reads the line from origin; a spend cap a run; a session that takes one version and stops on a stalled reservation.
- Non-Goals: a notifier, feature versions on the switch, the routine itself, a Codex worker's cost.

## Decisions

D1 to D23 are the brief's rows in order, each as its `Q` row of the brief numbered from Q378; D24 to D36 are the cut's own readings of them, and D37 and D38 the rows the cutter decided under the switch, `C1` and `C2` of the brief.

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Two versions: `autonomous-plan`, then `cloud-line`; the brief module's Round 1 (Q370–Q377) parks and becomes the first row the cloud line takes | The person, 2026-12-10: "Agree, let us have those versions" | — |
| [D2](#d2) | The line's plan lives tracked under `.factory/refactoring/` | The person, 2026-12-10 | — |
| [D3](#d3) | No notifier: a halt is a message in the cloud session; "how is it going in the cloud" is answered from this machine by reading the line's state from origin | The person, 2026-12-10 | — |
| [D4](#d4) | Two homes. The line's plan is tracked on main under `.factory/refactoring/`: `plan.md`, the series and its rules, and `roadmap.md`, its versions in order, a row each of slug, bump and what. The planner writes a brief outside the tree, in the session's `mf-tmp`; the cut copies it into the change as `openspec/changes/<id>/brief.md`, which the cutter edits and which ships and archives with the change. Nothing reaches main outside a release; "never the brief's path" stays for briefs outside the repository | The person, 2026-12-10: "Yes to all questions" — the premise conflict: a tracked brief the cutter edits leaves the primary dirty, and `run` refuses it | — |
| [D5](#d5) | A row's state is derived from origin, never written: done when `openspec/changes/archive/*-<slug>` stands on main; the next row is the first not done | The person, 2026-12-10 | — |
| [D6](#d6) | `mf-plan decide=recommended`: the planner answers each frontier question by its recommendation, the row reading "Mine, recommended", confirms its own settled table, and implies `then=ship`. It stops — the question left open, nothing queued — on a package, a premise conflict, a `**HUMAN` phase, a question with no clear recommendation, and a change to the threat model's surfaces | The person, 2026-12-10: the stops match what the cut and the rescue already refuse | — |
| [D7](#d7) | Mutation testing in the autonomous plan: the session runs `mf-mutate` as operator — D91 holds, no station or worker calls it — on a 3-hour wall budget a plan; a group refused or out of time is held by literal pins, on Q300's terms; the series' rules (pin, then move, then fix; Q300; Q306) are written into `.factory/refactoring/plan.md` | The person, 2026-12-10 | — |
| [D8](#d8) | `autonomous-plan`'s diff carries `plan.md`, the series' rules and its versions table with every outside reference taken out, and `roadmap.md`'s rows in order: 7a `brief` (from the parked Q370–Q377), 7b `plan-files`, 8 git runner, 9 executor adapter, 10 station table, 11 release scripts, 12 shared tools, the `0000·U1` version, the small-cards paydown | The person, 2026-12-10 | — |
| [D9](#d9) | In `cloud-line`: the conductor pushes its run log to its own origin branch, `mf/log`, at each stage's end, each halt and the run's end, a lease-guarded commit each; "how is it going" fetches that branch and reads it | The person, 2026-12-10: halts are the one thing origin does not show today | — |
| [D10](#d10) | In `cloud-line`: `ship.toml` gains `[budget] run_usd`, summed from each spawn's `total_cost_usd`; past it the run spawns no new worker and halts | The person, 2026-12-10: no cap exists today | — |
| [D11](#d11) | In `cloud-line`, after `autonomous-plan`: a scheduled routine starts one cloud session a version; it exits while any `mf/changes/*` reservation stands on origin, else takes the next roadmap row, runs `mf-plan decide=recommended`, then `wait`, then `make install-skills TAG=<new tag>` | The person, 2026-12-10: sessions stay stateless, so one that dies loses nothing | — |
| [D12](#d12) | `brief_check` fails a link or path in a brief that does not resolve inside the repository, an `http(s)` URL apart: a brief copied into the change names nothing outside it | The person, 2026-12-10: "Yes to all, looks good" | — |
| [D13](#d13) | `roadmap.md` is a table `# · slug · bump · what · draft`; `skills/mf-plan/scripts/roadmap.py next` prints the first row not archived, or `done`; parked drafts live in `.factory/refactoring/drafts/<slug>.md`, read by `from=`; `layout.py` gains `REFACTORING` (rule 6) | The person, 2026-12-10: a mechanical step is a script (D77) | — |
| [D14](#d14) | `mf-mutate --budget <seconds>`: at the budget it lists the survivors so far and exits 3, its line saying `budget`; the plan's survivors go into the brief's `## Facts` with their lines, raw data stays in `mf-tmp` | The person, 2026-12-10 | — |
| [D15](#d15) | `mf/log` is opt-in by `ship.toml` `[push] log = true`, which `cloud_setup.py` writes; one file a run, `runs/<stamp>.md`; each push commits onto the fetched tip, three tries; a failed push writes a local line and never halts the run | The person, 2026-12-10: a local run pushes nothing unless asked | — |
| [D16](#d16) | `betterleaks` scans the log file before each push; a finding means no push and a local line `log held · cause secret` | The person, 2026-12-10: the log carries workers' error text, and origin is outward-facing | — |
| [D17](#d17) | `conduct.py line` prints, from origin, the reservations standing, the newest run's last 20 lines and its final line, and the next roadmap row | The person, 2026-12-10 | — |
| [D18](#d18) | `cloud_setup.py` writes `run_usd = 40`; unset is no cap; at the cap running workers finish, none spawns, and the run halts `cause budget` | The person, 2026-12-10: a version costs $14–20 today | — |
| [D19](#d19) | A reservation with no `mf/log` line for 6 h is stalled: the loop writes `stalled <id>` to `mf/log` and exits; the person drops it and the row is planned again | The person, 2026-12-10: dropping it unattended could hit a live session | — |
| [D20](#d20) | The README gains the line's session prompt; the person creates an hourly routine with `/schedule` after the release — not a phase | The person, 2026-12-10 | — |
| [D21](#d21) | `autonomous-plan`: D103 the planner decides by its recommendations, the mutation budget with it; D104 the line's plan is tracked and the brief ships with its change. `cloud-line`: D105 the run log reaches origin; D106 a run stops at its budget; D107 the line runs itself, one session a version. Each has its requirement in `sdd/spec.md` | The person, 2026-12-10 | — |
| [D22](#d22) | The phases, as `## Phases` holds them | The person, 2026-12-10 | — |
| [D23](#d23) | Debt none for both: `0000·U1` is its own roadmap row, `0179·S6` is not reached. The models are mark-writer's line. `cloud-line` runs after `autonomous-plan`. Acceptance is `make gate` and one command a phase | The person, 2026-12-10 | — |
| [D24](#d24) | `ship.toml` is read for the keys `log` and `run_usd` beside `tags`: `[push] log`, a boolean, false when absent, and `[budget] run_usd`, a finite number over 0, no cap when absent. `kept.py` reads both as it reads `tags`, `conduct.py run` once at its start as it reads the cap, and a bad value exits 2 naming the file | D15, D18; every other `ship.toml` key follows this path | a read on each event, which re-reads a file the run holds |
| [D25](#d25) | The log is pushed after each `finish`, `halt` and `done` event: `runlog.PUSHED` names them, and `RunLog` calls a hook after the append, outside its lock and never while events are held | D9: a station's end is a `finish` line, the run's end a `done` or a closing `halt`; one list serves the hook and the tests | a timer, which pushes nothing at a halt that ends the run; a push at every line |
| [D26](#d26) | A push builds its commit as `_upgrade_commit` builds the step's: a scratch index read from the tip `_fetch_log` fetched, the file's blob written at `runs/<stamp>.md`, `write-tree`, `commit-tree -p <tip>` with `STEP_OPTIONS`, and `push --force-with-lease=refs/heads/mf/log:<tip>`; an absent branch takes an empty lease and no parent. One function, `_push_branch`, serves the run's log and the loop's line; it reads the tip again after a refusal, three tries | D9, D15: a lease-guarded commit onto the fetched tip is what a second line's push cannot overwrite | `--force`; a worktree on the branch, which would touch the primary |
| [D27](#d27) | `_scan(primary, tip, commit)` runs before each push. A finding writes the run-log event `log` of `run` with the detail `held · cause secret`, any other stop of the scan the detail `held · cause scan`, three failed tries `failed · <why>`; each pushes nothing and halts nothing | D16: the scan the conductor already runs over every push range reads the added lines of the new file | a second scan routine; a halt, which D15 refuses |
| [D28](#d28) | One lock serialises the pushes of a run, and each push sends the whole file, so a later push carries every line an earlier one lacked | a version's thread and the run's thread log at once; a skipped push would lose the closing line | a skip while another push runs |
| [D29](#d29) | `Run.worker` adds each Claude worker's `total_cost_usd` — the last `result` event of its log, cumulative in that log — to `Run.spent` under `Run.guard`, and a Codex log, which holds no cost, adds none | D10: the one funnel every station's worker passes, converge's checkers among them | a price table over tokens, which no run prices today for a limit |
| [D30](#d30) | `Run.worker` raises `Over`, a `Stop` of code 1 reading `budget — spent $<n> of run_usd $<m>`, before it starts a worker when `spent` has reached the cap. The first trip halts the run once, and each version's handler of a `Stop` halts its version with the same text; `cause_of` gives it `budget` | D18: workers that run finish, none starts; a halt rides the handlers that already halt a version | a flag each station checks, which each new station would forget |
| [D31](#d31) | `conduct.py line` is read-only: it fetches `mf/log` with `_fetch_log`, origin's default branch with `_fetch_tip`, and lists `mf/changes/*`, and prints `reservations:`, `log:` and the newest run's last 20 lines, `final:` and `next:`. Where the home folder keeps no `origin` for the repo, `line` keeps its URLs first, as a run's start does; a kept `origin` that differs, or one it cannot keep, exits 2 | D17; reads through `_read_url` and `_remote`, as the cut's number read does | a `git fetch` into the repository's own refs, which a person would see in `git branch -r` |
| [D32](#d32) | The newest run is the greatest stamp of `runs/` on the fetched `mf/log` tip. `final:` is its last line when that line is the run's closing `done` or `halt`, else `none — the run is live`. `next:` is `roadmap.py next --ref refs/remotes/origin/<default>` after the default branch is fetched | D17, D5, [0181 D25](../0181-autonomous-plan/design.md#d25): the state is derived, never written | the newest file by commit time, which a later push of an older run would reorder |
| [D33](#d33) | `line --loop` prints `loop: …` as its last line and exits 0 only for `loop: next`: `done` (no reservation, roadmap done), `wait — <NNNN> stands`, `stalled <NNNN>`, or `next <slug> <bump>`. It pushes in one case, a stalled reservation, and only a line `loop · stalled — <NNNN>` of the file `loop.md`, once | D11, D19, D77: the prompt's branch is a script's exit, not a model's reading | the session judging staleness from the log's text |
| [D34](#d34) | A reservation is stalled when the newest commit of `mf/log` that touched `runs/` is older than 6 h, `STALL = 21600`. A standing reservation with no `mf/log`, or none whose commits touched `runs/`, is `wait`: its age is unknowable, and `line` shows it | D19: the log lines carry a time of day and no date, a commit carries both; `loop.md`'s own commit must not renew the clock | a clock on the reservation, which a branch does not hold |
| [D35](#d35) | `cloud_setup.py` writes `[push]` with `tags = false` and `log = true`, and `[budget]` with `run_usd = 40`, where no `ship.toml` stands; a file that stands is left as it is | D15, D18; D85 already leaves a standing file | rewriting a standing file, which holds a person's keys |
| [D36](#d36) | The README holds the line's session prompt: it runs `conduct.py line --loop`, stops on any exit but 0, else runs `mf-plan decide=recommended`, waits on the run, and installs the release's tag once origin lists it. It tells the person how to drop a stalled reservation | D11, D20: the person creates the routine after the release, which is no phase | a prompt in a tracked skill, which a station would read as its own |
| [D37](#d37) | Decided by the cutter: the loop's `stalled` line is an append of `_push_branch`, built on the tip each try reads, and a tip that holds the line already is no change. A push that is held or fails prints `loop: not recorded — <detail>` before the last line and changes neither the last line nor the exit | the second plan review: a line built on the first tip would overwrite a second session's line and break "once"; a stalled reservation is a fact of origin whether or not it was written | the loop halting on a failed push, which a dead origin would repeat every hour |
| [D38](#d38) | Decided by the cutter: `_fetch_log` raises `Unreachable` where the listing of `mf/log` fails, and an absent branch is none. A push counts it a failed try; `line` and `line --loop` stop with exit 2, `line: cannot run — origin cannot be read: <why>` | the second plan review: an outage must not read as "no log", which would make `--loop` print `next` and plan a row while a version runs; `_origin_numbers` stops the cut with exit 2 on the same read | reading an outage as an absent branch |

### D1

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md) first; this version is the second.

### D2

[0181-autonomous-plan](../0181-autonomous-plan/design.md) tracks the plan; this version reads its roadmap.

### D3

No notifier is built. `conduct.py line` is the read ([D31](#d31)); a halt is a message in the cloud session.

### D4

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md); no task of this version touches the brief's copy.

### D5

Read through `roadmap.py next`, which [D32](#d32) calls at origin's default branch.

### D6

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md); the loop's prompt ([D36](#d36)) runs the planner under it.

### D7

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md).

### D8

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md); the roadmap it writes is read here.

### D9

The log push: phase 1, by [D25](#d25) to [D28](#d28).

### D10

The budget: phase 3, by [D29](#d29) and [D30](#d30).

### D11

The loop: phase 4, by [D33](#d33), [D34](#d34) and [D36](#d36).

### D12

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md).

### D13

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md).

### D14

Built by [0181-autonomous-plan](../0181-autonomous-plan/design.md).

### D15

The opt-in key and the one file a run: [D24](#d24) and [D26](#d26).

### D16

The scan: [D27](#d27).

### D17

The reader: phase 2, by [D31](#d31) and [D32](#d32).

### D18

The setup script's cap: [D35](#d35); the stop: [D30](#d30).

### D19

The stalled reservation: [D33](#d33) and [D34](#d34).

### D20

The README's prompt: [D36](#d36). The routine is no task.

### D21

D103 and D104 are [0181-autonomous-plan](../0181-autonomous-plan/design.md)'s; D105 to D107 are phase 4, each with its requirement in [the delta](specs/sdd/spec.md).

### D22

The phases of [tasks](tasks.md): the log on origin, the reader, the budget, the loop.

### D23

No card is paid. `0179·S6` is not reached: no task opens `_reserve` or the loop of `cut`.

### D24

```
[push]
tags = false
log  = true

[budget]
run_usd = 40
```

`kept.ship_log(data)` and `kept.ship_budget(data)` stand beside `ship_tags`. A `log` that is no boolean and a `run_usd` that is a boolean, a string, zero, negative, `nan` or `inf` raise `Broken`, which `_ship_file`'s callers turn into exit 2.

### D25

`PUSHED = ("finish", "halt", "done")` in `skills/mflib/runlog.py`, and `RunLog.after`, a callable of `(who, event)` or `None`. The hook runs after `event` appends and releases its lock, so a push that waits holds no append. An event held in `held` reaches the hook when it is written.

### D26

```
ls-remote mf/log ─▶ tip? ─▶ fetch tip (keep) ─▶ scratch index ◀─ read-tree tip
      │                                              │ update-index runs/<stamp>.md ◀─ hash-object file
      └ absent: no parent, empty lease               ▼
                          write-tree ─▶ commit-tree ─▶ _scan ─▶ push --force-with-lease ─▶ ok
                                                          │ held                │ refused: read again, ≤ 3 tries
                                                          ▼                     ▼
                                                   `log · held`            `log · failed`
```

The commit message is `log: <stamp> · <event>`. The branch holds only `runs/<stamp>.md` and `loop.md`.

### D27

`_scan` reads `base..sha` for a commit it is given, and its `Stop` says `holds a secret` for a finding; any other `Stop` is a scan that did not run or failed. A held push leaves the local file whole, so the next push, built on the same tip, holds the secret again and is held again until the person acts. The lines are local, `run · log — held · cause secret` and `run · log — failed · <why>`; a failure names no cause.

### D28

`Run.log_lock` is a `threading.Lock`, held across the read of the tip, the commit and the push. The file is read after the lock is taken, so the push that follows an event holds every line written before it.

### D29

`cost_of(log)` returns the last `total_cost_usd` of a `result` event in a worker's log, 0 when there is none. A log holds one `result` for a worker; `converge.py`'s checkers run through `Run.worker`, so they are summed too.

### D30

```
worker() ──▶ spent ≥ run_usd? ──yes──▶ raise Over ──▶ the handler halts its version ──▶ cause budget
                 │ no                                   the first trip halts the run once
                 ▼
            spawn ─▶ add cost_of(log)
```

`Over` is raised before the spawn line is logged, so a refused worker leaves no `spawn` event. `Run.worker` reads `spent`, sets the first-trip flag and adds a cost under `Run.guard`, and calls `Run.halt` after it releases `guard`, which `halt` takes itself. The first trip logs a halt of the run that ends ` · cause budget`, and a version's halt after it ends so too; the closing line carries no cause, as before. A halt of another cause that came earlier stays what it was.

`Over` raised in a converge checker passes `converge()`, which handles only its own exceptions, to the version's handler of `Stop`, so the version halts. The `spawn — converge · script` line it leaves has no `finish`; the halt line names the budget.

### D31

```
$ conduct.py line
reservations: 0182
log: 20261210-101500
<the run's last 20 lines>
final: none — the run is live
next: <slug> <bump> · <what>
```

The fetches name `refs/heads/mf/log` and the default branch, keep their objects in the primary's store and move no local branch. `line --help` exits 0.

A first `line` is a first read. Where the home folder keeps no `origin` file for the repo, `line` runs `_keep_origin` before it reads, as a run's start does, so `line --loop` works on a fresh cloud machine, which no run has used, at the session prompt's first command. A kept `origin` the repo's URLs differ from still stops it with exit 2, and so does a keep that fails, printing `line: cannot run — <why>`. Amended by the person, 2026-12-10, after converge round 1's S1: without it the loop of D107 never starts on a fresh machine. The trust is the run's own: the session's first `cut` would keep the same URLs a minute later.

### D32

The greatest stamp is the last name of `git ls-tree --name-only <tip> runs/` in sort order; the stamp format sorts by time. A run closes with `run · done` or `run · halt — halted …`; `final:` prints that line whole.

### D33

```
no reservation, row left     ▶ loop: next <slug> <bump>          exit 0
no reservation, roadmap done ▶ loop: done                        exit 1
reservation, log fresh       ▶ loop: wait — <NNNN> stands        exit 1
reservation, log 6 h old     ▶ loop: stalled <NNNN>              exit 1, loop.md line pushed once
```

### D34

`git log -1 --format=%ct <tip> -- runs` on the fetched tip gives the clock. `loop.md` is no path of `runs`, so the loop's own line leaves the clock alone, and a second loop finds `loop · stalled — <NNNN>` in `loop.md` and writes none.

### D35

The text written is `[push]\ntags = false\nlog = true\n\n[budget]\nrun_usd = 40\n`. The existing test of a standing file stays: it holds that a file that stands is kept.

### D36

```
conduct.py line --loop ── exit ≠ 0 ──▶ stop, say the last line
        │ exit 0
        ▼
mf-plan decide=recommended ─▶ (the plan queues the cut, the run starts)
        ▼
conduct.py wait, in the background ─▶ when origin lists the release's tag: make install-skills TAG=<tag>
```

The README holds the prompt as it holds the existing one. A stalled reservation is ended by `git push origin :refs/heads/mf/changes/<NNNN>`, and the row is planned again by the next loop.

### D37

```
loop.md at the tip: …
                    ─ already holds `loop · stalled — <NNNN>` ─▶ no commit, nothing to record
                    ─ else + the line ─▶ commit ─▶ push ─▶ refused: read the tip again, test again
```

`_push_branch(primary, url, files, appends, message)` takes the run's whole file in `files` and the loop's line in `appends`.

### D38

```
ls-remote mf/log ─▶ fails          ▶ Unreachable ─▶ push: a failed try · line, --loop: exit 2
                 ─▶ lists nothing  ▶ none ─▶ push: no parent · line: `log: none` · --loop: wait or next
                 ─▶ lists a sha    ▶ the tip
```

## Tests

The tests the change adds, by layer, with the command that counts them once built. No end-to-end test is added: the run drives a fake worker and a bare origin in `tmp_path`, as the shared-main tests do. No test is deleted or merged, so the [I16](../../../skills/mf-build/SKILL.md) table is empty.

| file | tests | layer | why ([T1](../../../CODING_STANDARDS.md)) |
|---|---|---|---|
| `tests/test_kept_pinfiles.py` | `ship_log` and `ship_budget` reads | unit | a key's rule is a function's |
| `tests/test_runlog.py` | `PUSHED`, the `after` hook, the `log` event, the `budget` cause | unit | the module's own words |
| `tests/test_origin_log.py` | the push, three tries, the lease, the scan hold, the opt-in, never a halt | integration | needs a bare origin and a clone |
| `tests/test_line.py` | `line` over an origin, the loop's outcomes, the stalled line once | integration | the same origin, one command |
| `tests/test_budget.py` | a run past `run_usd` halts `cause budget`, a running worker finishes, none starts | integration | needs a fake worker that costs |
| `tests/test_cloud_setup.py` | the written `ship.toml` | unit | one function's text |
| `tests/test_conduct.py` | none; its `_with_origin` helper, which the new files import | — | no second origin builder |

Existing tests the change turns red, each named in a task: `tests/test_cloud_setup.py` (the text it expects of `ship.toml`), `tests/test_runlog.py` (the lists of events and causes), `tests/test_structure.py` (the conductor's row of the module map), and `tests/fake_worker.py` (a worker that can cost). One of them is renamed with its count: `test_sc_run_reads_the_file_twice_and_a_deep_file_starts_nothing` in `tests/test_pinfiles_pins.py` becomes `test_sc_run_reads_the_file_for_each_key_and_a_deep_file_starts_nothing`, because the run now reads `ship.toml` four times, for the cap, the budget, the tags and the log push, and no longer twice.

Count, after the build: `git grep -c -E '^def test_' -- tests/test_origin_log.py tests/test_line.py tests/test_budget.py`.

## Dependencies

None.

## Risks / Trade-offs

- A push is a network call under a lock in the run's threads. Each remote call has `GIT_TIMEOUT`, three tries bound it, and a stuck origin delays a thread by their sum, never halts it.
- The log carries a worker's error text and goes outward. Betterleaks scans each push ([D27](#d27)); a secret its rules miss reaches origin, which `THREAT_MODEL.md` already says of a worker's commit.
- A push runs in the thread that logs the event, so no caller may log a `finish`, `halt` or `done` while it holds `Run.guard`; `tests/test_origin_log.py` holds that.
- A Codex worker adds no cost ([D29](#d29)), so a run on Codex is uncapped; the cloud line runs on Claude.
- A scan hit holds the log's push for the rest of the run ([D27](#d27)): each push sends the whole file, so every later push of that run holds the same line, origin's file stops before it, and `line` reads a run that halted as `final: none — the run is live` until the six hours of [D34](#d34) name its reservation stalled. The local log keeps `run · log — held · cause secret` for the person. Pushing a redacted file or a marker would change what origin holds, which D27 rejects; `THREAT_MODEL.md`'s *Known gaps* records the freeze (`0182·S2`). Accepted after converge round 3, 2026-12-11.
- A Claude worker killed at its timeout, or one whose process dies before its `result` event, adds 0 ([D29](#d29)), so a run whose workers end that way spends past `run_usd` uncounted, each such worker bounded only by its 3 h timeout. A floor per such worker would be a price no decision gives; [D106](../../../docs/decisions.md#d106--a-run-stops-at-its-budget) sums the `result` events alone (`0182·S3`). Accepted after converge round 3, 2026-12-11.
- `Over` rides the handlers of `Stop`. A handler that swallows a `Stop` would let a version go on; `tests/test_budget.py` runs a whole version to its halt to hold that.
- A machine whose `ship.toml` stands keeps it ([D35](#d35)): the person adds `log` and `run_usd` by hand.
- A session that dies before its first push leaves a reservation with no `mf/log`: `line` shows it and the loop waits ([D34](#d34)); the person drops it.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the log on origin, the reader, the budget, the loop. The CHANGELOG entry and the release belong to the build and release stations, so `tasks.md` holds none.
