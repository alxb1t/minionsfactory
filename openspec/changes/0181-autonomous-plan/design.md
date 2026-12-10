# Autonomous plan — design

How the planner answers its own rounds, where the line's plan lives and how the brief reaches the change. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

The refactoring line is the series that moves MF to its target architecture, behaviour unchanged, one region a version. Today a person plans each version: every round waits on them, and nothing tracked says which version is next. The cut already runs unattended under `decide: recommended` in `## For the cut`; the plan does not.

```
 roadmap.md ──▶ roadmap.py next ──▶ mf-plan decide=recommended ──▶ brief (mf-tmp)
                                         ▲                              │
                      mutate=<out folder>┘                              ▼
                                                 conduct.py cut ──▶ cut: brief.md copied into the change
```

The brief stays outside the tree while it is planned, so the primary's tree stays clean and `run` accepts it. The cut copies it into the change, where the cutter edits the copy and it ships with the change. This version builds the left half; the loop that starts a session a version is `cloud-line`.

## Goals / Non-Goals

- Goals: a planner that decides by its recommendations and stops where the cut and the rescue already stop; the plan and roadmap tracked; the brief shipped; a wall budget for `mf-mutate`.
- Non-Goals: the run log on origin, the cost budget, the reader and the loop (`cloud-line`); feature versions on the switch.

## Decisions

D1 to D23 are the brief's rows in order, each as its `Q` row of the brief numbered from Q378; D24 to D30 are the cut's own readings of them, and D31 to D33 the rows the cutter decided under the switch, `C1` to `C3` of the brief. A row marked `cloud-line` is settled with this brief and built there.

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | Two versions: `autonomous-plan`, then `cloud-line`; the brief module's Round 1 (Q370–Q377) parks and becomes the first row the cloud line takes | The person, 2026-12-10: "Agree, let us have those versions" | — |
| [D2](#d2) | The line's plan lives tracked under `docs/refactoring/` | The person, 2026-12-10, moved from `.factory/refactoring/` after the foreign-commit guard halted converge | — |
| [D3](#d3) | No notifier: a halt is a message in the cloud session; "how is it going in the cloud" is answered from this machine by reading the line's state from origin (`cloud-line`) | The person, 2026-12-10 | — |
| [D4](#d4) | Two homes. The line's plan is tracked on main under `docs/refactoring/`: `plan.md`, the series and its rules, and `roadmap.md`, its versions in order, a row each of slug, bump and what. The planner writes a brief outside the tree, in the session's `mf-tmp`; the cut copies it into the change as `openspec/changes/<id>/brief.md`, which the cutter edits and which ships and archives with the change. Nothing reaches main outside a release; "never the brief's path" stays for briefs outside the repository | The person, 2026-12-10: "Yes to all questions" — the premise conflict: a tracked brief the cutter edits leaves the primary dirty, and `run` refuses it | — |
| [D5](#d5) | A row's state is derived from origin, never written: done when `openspec/changes/archive/*-<slug>` stands on main; the next row is the first not done | The person, 2026-12-10 | — |
| [D6](#d6) | `mf-plan decide=recommended`: the planner answers each frontier question by its recommendation, the row reading "Mine, recommended", confirms its own settled table, and implies `then=ship`. It stops — the question left open, nothing queued — on a package, a premise conflict, a `**HUMAN` phase, a question with no clear recommendation, and a change to the threat model's surfaces; the package stop is held by `brief_check.py --decided` | The person, 2026-12-10: the stops match what the cut and the rescue already refuse; the package stop made a script after converge round 1's S1 | — |
| [D7](#d7) | Mutation testing in the autonomous plan: the session runs `mf-mutate` as operator — D91 holds, no station or worker calls it — on a 3-hour wall budget a plan; a group refused or out of time is held by literal pins, on Q300's terms; the series' rules (pin, then move, then fix; Q300; Q306) are written into `docs/refactoring/plan.md` | The person, 2026-12-10 | — |
| [D8](#d8) | `autonomous-plan`'s diff carries `plan.md`, the series' rules and its versions table with every outside reference taken out, and `roadmap.md`'s rows in order: 7a `brief` (from the parked Q370–Q377), 7b `plan-files`, 8 git runner, 9 executor adapter, 10 station table, 11 release scripts, 12 shared tools, the `0000·U1` version, the small-cards paydown | The person, 2026-12-10 | — |
| [D9](#d9) | `cloud-line`: the conductor pushes its run log to its own origin branch, `mf/log`, at each stage's end, each halt and the run's end, a lease-guarded commit each; "how is it going" fetches that branch and reads it | The person, 2026-12-10: halts are the one thing origin does not show today | — |
| [D10](#d10) | `cloud-line`: `ship.toml` gains `[budget] run_usd`, summed from each spawn's `total_cost_usd`; past it the run spawns no new worker and halts | The person, 2026-12-10: no cap exists today | — |
| [D11](#d11) | `cloud-line`, after `autonomous-plan`: a scheduled routine starts one cloud session a version; it exits while any `mf/changes/*` reservation stands on origin, else takes the next roadmap row, runs `mf-plan decide=recommended`, then `wait`, then `make install-skills TAG=<new tag>` | The person, 2026-12-10: sessions stay stateless, so one that dies loses nothing | — |
| [D12](#d12) | `brief_check` fails a link or path in a brief that does not resolve inside the repository, an `http(s)` URL apart: a brief copied into the change names nothing outside it | The person, 2026-12-10: "Yes to all, looks good" | — |
| [D13](#d13) | `roadmap.md` is a table `# · slug · bump · what · draft`; `skills/mf-plan/scripts/roadmap.py next` prints the first row not archived, or `done`; parked drafts live in `docs/refactoring/drafts/<slug>.md`, read by `from=`; `layout.py` gains `REFACTORING` (rule 6) | The person, 2026-12-10: a mechanical step is a script (D77) | — |
| [D14](#d14) | `mf-mutate --budget <seconds>`: at the budget it lists the survivors so far and exits 3, its line saying `budget`; the plan's survivors go into the brief's `## Facts` with their lines, raw data stays in `mf-tmp` | The person, 2026-12-10 | — |
| [D15](#d15) | `cloud-line`: `mf/log` is opt-in by `ship.toml` `[push] log = true`, which `cloud_setup.py` writes; one file a run, `runs/<stamp>.md`; each push commits onto the fetched tip, three tries; a failed push writes a local line and never halts the run | The person, 2026-12-10: a local run pushes nothing unless asked | — |
| [D16](#d16) | `cloud-line`: `betterleaks` scans the log file before each push; a finding means no push and a local line `log held · cause secret` | The person, 2026-12-10: the log carries workers' error text, and origin is outward-facing | — |
| [D17](#d17) | `cloud-line`: `conduct.py line` prints, from origin, the reservations standing, the newest run's last 20 lines and its final line, and the next roadmap row | The person, 2026-12-10 | — |
| [D18](#d18) | `cloud-line`: `cloud_setup.py` writes `run_usd = 40`; unset is no cap; at the cap running workers finish, none spawns, and the run halts `cause budget` | The person, 2026-12-10: a version costs $14–20 today | — |
| [D19](#d19) | `cloud-line`: a reservation with no `mf/log` line for 6 h is stalled: the loop writes `stalled <id>` to `mf/log` and exits; the person drops it and the row is planned again | The person, 2026-12-10: dropping it unattended could hit a live session | — |
| [D20](#d20) | `cloud-line`: the README gains the line's session prompt; the person creates an hourly routine with `/schedule` after the release — not a phase | The person, 2026-12-10 | — |
| [D21](#d21) | `autonomous-plan`: D103 the planner decides by its recommendations, the mutation budget with it; D104 the line's plan is tracked and the brief ships with its change. `cloud-line`: D105 the run log reaches origin; D106 a run stops at its budget; D107 the line runs itself, one session a version. Each has its requirement in `sdd/spec.md` | The person, 2026-12-10 | — |
| [D22](#d22) | The phases, as `## Phases` holds them | The person, 2026-12-10 | — |
| [D23](#d23) | Debt none for both: `0000·U1` is its own roadmap row, `0179·S6` is not reached. The models are mark-writer's line. `cloud-line` runs after `autonomous-plan`. Acceptance is `make gate` and one command a phase | The person, 2026-12-10 | — |
| [D24](#d24) | The scaffold copies the brief's bytes to `brief.md`; the unattended cut adds its `C<n>` rows to that copy before its commit, and its `Cut` line stays in the brief it was given | D4 says the cutter edits the copy and it ships; a `Cut` line names the commit it is written after, which no file of that commit can hold | the `Cut` line in the copy, which needs a second commit or a dirty tree |
| [D25](#d25) | `roadmap.py next` reads `roadmap.md` and the archive at one revision, `HEAD` unless `--ref <rev>` names another, and prints `<slug> <bump> · <what>`, then ` · draft <path>` when the row has one, else `done` | D5 derives the state from the archive; `HEAD` is main in a clone at the line's start and the acceptance line holds once phase 3 is committed; a caller on origin passes `--ref origin/main` | origin as the default, which cannot hold the acceptance before the release |
| [D26](#d26) | A slug is done when the archive holds a folder `<digits>-<slug>`, the slug whole | a suffix match would take `0083-plan-queues` for a slug `queues` | `*-<slug>` as a glob |
| [D27](#d27) | The outside rule of D12 reads link and image targets, reference definitions and inline code spans, not fenced blocks; a target is outside when it starts `~`, holds a `..` component, is an absolute path of two or more components, starts `file:`, or starts `<word>://` with a word but `http` or `https`, schemes compared without case; a `#` anchor, a relative path and a scheme such as `mailto:`, which names no place on disk, stay in. `brief_check.py --outside <brief>` prints those lines alone, and the scaffold runs it | a brief's `/schedule`, `/mf-plan` and a gitignore line `/local/` are no paths; a relative target is inside whether or not the file exists, and the facts check holds existence | testing that a path exists, which a path the change adds fails |
| [D28](#d28) | `--budget <seconds>`, a number over 0, is a wall clock from the start of `run_lines`, before the copies and the baseline; at it no mutant's test starts, tests in flight end by their own limit, the run prints `mutate: the budget of <n> s is reached: <k> left out, first <path>:<line> not reached` and exits 3 with or without a survivor; `--edits` and `--turns` refuse it | D14 says it lists the survivors so far and exits 3; the exit says the run was cut short, the report says what survived | exit 1 first, as the cap does, which hides that the run did not finish |
| [D29](#d29) | The plan never runs `mf-mutate`: the operator's session does, before the plan, and the plan reads the out folder it is given as `mutate=<folder>`, the ids whose newest `results.tsv` line says `survived`, each at its `path` and `line` of `mutants.jsonl`, as facts | D7 keeps D91: no station calls the tool | the plan station running the tool |
| [D30](#d30) | Under `decide=recommended` the planner takes `what`, `from=` and the slug and bump from `roadmap.py next` when `what` is absent, and halts on `done` | D11 starts a session with no words from a person | a `what` always required |
| [D31](#d31) | Decided by the cutter: the baseline and the canary run before the first mutant and to their own limits, outside the budget; only a mutant's start is bounded by it. A budget is finite: `nan` and `inf` are refused | the second plan review found `claim` the only gate; a canary stopped at the deadline would leave a target unchecked, and the baseline bounds the run by 1800 s | the budget bounding the canary, which skips the check that the tests load the target |
| [D32](#d32) | Decided by the cutter: a reference definition is read from the lines of the brief that start at the left margin, up to three spaces, outside fences; an indented block is no definition; a scheme is compared without case, and `mailto:`, `data:` and `javascript:` stay in | the second plan review: a line scan outside fences would read an indented code block, and `HTTPS://` is a URL | markdown-it's `env`, which holds no line |
| [D33](#d33) | Decided by the cutter: the outside check reads `## Facts` spans as it reads any span, so a fact citing `../x/y.py:1` fails twice, as a fact out of grammar and as a place outside | the second plan review: `test_a_fact_out_of_grammar_halts` holds both cases; a cite out of the tree is outside whatever its grammar | exempting `## Facts`, which lets a brief name a path outside by a cite |

### D1

Settled with the brief. `cloud-line` is the second version.

### D2

`docs/refactoring/` is tracked. `layout.REFACTORING` names it ([D13](#d13)). The person moved it from `.factory/refactoring/` on 2026-12-10, after converge round 1 halted: the foreign-commit guard (`skills/mflib/judged.py`, `foreign`) stops a run on any commit under `.factory/` no script made, so `.factory/` holds only what the scripts write.

### D3

Built by `cloud-line`.

### D4

The cut writes `brief.md` in the change ([D24](#d24)); `mf-plan`'s *Never* line on the brief's path stays for a brief outside the repository.

### D5

The archive on main is the only state of a roadmap row ([D26](#d26)).

### D6

The planner's stops are the cut's and the rescue's: a package, a premise conflict, a `**HUMAN` phase, no clear recommendation, a surface of `THREAT_MODEL.md`. On a stop the brief holds the question under `## Open`, nothing is queued, and the close-out says which stop it was.

The package stop is held by a script, not prose: under the switch the close runs `brief_check.py --decided`, which exits 1 on any `## Dependencies` row, so a package the planner writes is never queued as approved (converge round 1, S1: a `high` security card; the person, 2026-12-10, amended D6 and folded S2's threat-model lines into phase 6). The planner's own confirm is the yes for its queue and the run's merges and pushes, never for a package (D62, D81).

A row already open is a stop of the close, not a read of `roadmap.py`: `roadmap.py next` reads the archive alone ([D5](#d5)), and under the switch Step 6 runs `conduct.py status` and queues nothing when it names a version or a queued cut of the same slug (converge round 2, R5, taking S3's second fix; rescue, under `decide=recommended`, 2026-12-10). A queued cut with no branch is caught there, where a branch name was not.

### D7

The series' rules are in `plan.md` ([the tracked files](#the-tracked-files)). A 3-hour budget is `--budget 10800`.

### D8

The rows are in [the tracked files](#the-tracked-files), in the order the brief gives.

### D9

Built by `cloud-line`.

### D10

Built by `cloud-line`.

### D11

Built by `cloud-line`.

### D12

See [D27](#d27) for what *outside* means.

### D13

`REFACTORING` and `DOCS` join `FACTORY`, `LOCAL` and `DEBT` in `skills/mflib/layout.py`, and `layout.refactoring_dir(tree)` and `layout.refactoring_rel()` give the folder as `debt_dir` and `debt_rel` give theirs.

### D14

See [D28](#d28) and [D29](#d29).

### D15

Built by `cloud-line`.

### D16

Built by `cloud-line`.

### D17

Built by `cloud-line`.

### D18

Built by `cloud-line`.

### D19

Built by `cloud-line`.

### D20

Built by `cloud-line`.

### D21

`docs/decisions.md` takes D103 and D104 in its *Planning* group, and the delta its requirements. D104 amends [D6](../../../docs/decisions.md#d6--a-changes-artifacts-are-its-record) with D58: `brief.md`, copied into the change by the cut, is part of its record, the one planning document D6 lets stand beside the four.

### D22

The phases: the pins and the check, the brief ships, the roadmap, the mutation budget, the planner.

### D23

No card is paid. `0000·U1` fires on the files this change edits and is the roadmap's own row.

### D24

`copy`, not move: the scaffold reads the brief and writes its text as read. It runs the check of [D27](#d27) first and writes none when the brief names a place outside the repository, so a brief that skipped the plan's check does not enter the change. The cutter's `C<n>` rows name nothing outside it either.

### D25

```
$ roadmap.py next
brief minor · the brief's one schema … · draft docs/refactoring/drafts/brief.md
$ roadmap.py next --ref origin/main
done
```

Exit 0 prints the line. Exit 2 prints `roadmap: refused — <why>` for a missing or malformed `roadmap.md`, a row out of shape or a revision git does not know.

### D26

`openspec/changes/archive/` is listed at the revision with `git ls-tree --name-only`.

### D27

```
[a](../x)   outside        [a](docs/x.md)  inside
a home-path span outside   `/local/`        inside
<https://x> inside         [a](file:///x)   outside
`decide: recommended` inside   `facts.py:24` inside
```

`parsed` of `brief_check.py` holds the tokens; markdown-it keeps a reference definition in the parser's `env`, with no line, so a definition is read from the brief's lines by `[id]: target` at the left margin outside fences ([D32](#d32)), and a token's inline children take the `map` of the block that holds them.

### D28

The budget joins the run's cap as a second reason to start no more tests; the cap keeps its exit order, a survivor before 3.

### D29

The out folder is the one `--out` gave. The plan writes each survivor as `mutation survivor: <operator> at <path>:<line> (`<path>:<line>` at `<sha>`)`; raw data stays in `mf-tmp`.

### D30

The row's `what` is the plan's `what`; its draft, when it names one, is the `from=`.

### D31

The cutter's reading: `Run.claim` stays the one gate; `canary` and `baseline_limit` run as today.

### D32

The cutter's reading, with a test case for a definition at the margin and one in an indented block.

### D33

The cutter's reading: the two cases of `test_a_fact_out_of_grammar_halts` that name a path outside print the outside line too.

## Tests

The tests added are unit tests at the lowest layer, each a function of a test file, `tests/test_roadmap.py` the new one; none is end-to-end (T1), and no browser runs. A test over 1 s carries `slow`, as the scaffold's subprocess tests do.

| file | tests added, by name | layer |
|---|---|---|
| `tests/test_layout.py` | `test_the_refactoring_folder_is_named_in_layout` | unit |
| `tests/test_brief_check.py` | `test_a_brief_with_inside_links_stays_ready`, `test_a_brief_naming_a_place_outside_halts`, `test_a_slash_command_and_a_gitignore_line_are_no_path`, `test_the_outside_flag_prints_those_lines_alone`, `test_decided_halts_on_a_dependencies_row` | unit |
| `tests/test_cut_context.py` | `test_the_scaffold_copies_the_brief`, `test_the_scaffold_refuses_a_brief_copy_that_exists`, `test_the_scaffold_refuses_a_brief_naming_a_place_outside` | unit |
| `tests/test_roadmap.py` (new) | `test_next_prints_the_first_row_not_archived`, `test_a_suffix_is_no_archive_of_a_slug`, `test_next_prints_done`, `test_a_draft_is_printed`, `test_a_malformed_roadmap_is_refused`, `test_ref_names_the_revision`, `test_the_tracked_plan_files_name_nothing_outside` | unit |
| `tests/test_mutate.py` | `test_the_budget_stops_a_run_and_exits_three`, `test_a_budget_with_a_survivor_still_exits_three`, `test_the_replay_and_the_turns_refuse_the_budget`, `test_a_budget_of_zero_or_less_is_refused`, `test_the_settings_file_refuses_a_budget_key` | unit |
| `tests/test_structure.py` | none added: its module-map rule fails until the row of `roadmap.py` stands | unit |
| `tests/test_skills.py` | none added: one entry of `_METRICS_SCRIPTS` makes the plan skill name `roadmap.py` | unit |

Count each file's tests by `uv run pytest <file> --collect-only -q`, whose last line holds the number; the new file holds those of its row and the others one more than before for each name above. No end-to-end run is added: T1 and T2 find no flow that needs a browser.

No test is deleted or merged, so there is no `I16` table.

## The tracked files

The text the build writes, as it is to stand on main. These files name nothing outside the repository.

`docs/refactoring/plan.md`:

~~~~markdown
# The refactoring line — the plan

The series that moves MinionsFactory to its target architecture in small versions, behaviour unchanged, one region a version, while feature versions run beside it. This page holds the target, the rules every version follows and the versions. [The roadmap](roadmap.md) holds the versions still to ship, in order.

## The target

```
┌──────────────────────────────────────────────────────────────────────┐
│ PROSE    SKILL.md: judgement only; a mechanical step = one script    │
├──────────────────────────────────────────────────────────────────────┤
│ SCRIPTS  conductor the run loop; it alone may load a station         │
│          stations  plan cut build converge integrate release         │
│          readers   ui viewer · metrics; they load no station         │
├──────────────────────────────────────────────────────────────────────┤
│ SHARED   tables    stations roles executors commit-formats halts     │
│ HOME     state     layout + one module per format: writes, parses    │
│          helpers   the git runner · pure functions                   │
├──────────────────────────────────────────────────────────────────────┤
│ PORTS    platform        executor         host         tooling       │
│          macOS | Linux   claude | codex   git remote   uv make npm   │
└──────────────────────────────────────────────────────────────────────┘
  a call goes down only            the gate fails a build that breaks a line
```

The series is done when these five hold, each as a command at the version that delivers it:

1. Shared code has one home under `skills/` that the pin carries. No script loads another station's script, no private name crosses a file, and there is no cycle.
2. `conduct.py` is the run loop. The platform, the executor, the state readers and the worker host live outside it.
3. Each state format has one module that both writes and parses it. The viewer loads no station.
4. The release and each station's preamble are scripts. Scripts hand results to scripts as JSON, one meaning per exit code.
5. The record agrees: the decisions amended, a module map, a written recipe for each kind of extension.

## The rules every refactoring version follows

1. **Pin, then move, then fix — in separate phases.** A checker can judge a pure move; a move mixed with a fix it cannot.
2. **The pin phase.** Before the plan closes, the operator runs `mf-mutate` over the region's files against the tests that cover them, on a wall budget of 3 hours (`--budget 10800`) for starting mutants, its out folder in the session's `mf-tmp`. Each real survivor in a function that moves becomes one literal case of phase 1: a survivor, a case. The plan reads the out folder with `mutate=<folder>` and lists each survivor in the brief's `## Facts`, with its line.
3. **A group the run could not try** — the tool refused it, or the budget ended the run first — is held by phase 1's literal pins: each kind's text at its producer, each consumer's route by a literal case, each list as a literal.
4. **The move rule.** In a move phase no assert changes — only the line by which a test reaches a name. The conformance check holds it on the phase's diff.
5. **The gate does its part.** It holds 100% coverage of a change's diff, and a moved line is a changed line: every moved line runs under a test.
6. **Nothing changes behaviour** but what is named: copies of one rule that disagree are made to agree in a patch before the code moves; a debt card is paid.
7. **No paydown first.** A version that moves a region pays the cards that fire on it, in a phase of its own after the move, and re-points the rest.
8. **The lists only shrink.** Each version shortens the structure rules' exception lists; the last version leaves them empty.
9. **The record moves with the code.** Each version carries its spec delta and edits the decisions, the module map and the recipes its move changes.
10. **The operator mutates, no station does.** `mf-mutate` is an operator tool (D91 of `docs/decisions.md`): the session runs it; no worker, station or gate calls it.

## The versions

Versions up to 6 have shipped, each in `openspec/changes/archive/`.

| # | version | bump | what it does |
|---|---|---|---|
| 7 | **brief module** | minor | the brief's one schema, with its writer's check and its parser |
| 8 | **git runner** | minor | one hardened runner for git in place of fifteen |
| 9 | **executor adapter** | minor | claude and codex behind one interface; the worker host out of the conductor |
| 10 | **station table, hold gate** | minor | a station is one row; one gate decides a hold |
| 11 | **release and preamble scripts** | minor | the release's fixed rules and each station's preamble as scripts; prose that restates a script goes |
| 12 | **shared tools, CLI contract** | minor | converge's shared checkers move to the home; JSON between scripts, one meaning per exit code; every exceptions list empty |

Feature versions run beside the series. A feature is `beside:` by default, and `after:` the refactoring version when it edits the region in flight. The structure rules stop a feature adding a new breach.
~~~~

`docs/refactoring/roadmap.md`:

~~~~markdown
# The refactoring line — the roadmap

The versions still to ship, in order. A row is done when `openspec/changes/archive/` holds `<number>-<slug>` on the default branch; `skills/mf-plan/scripts/roadmap.py next` prints the first row not done, or `done`. The state is derived and never written here. [The plan](plan.md) holds the rules.

| # | slug | bump | what | draft |
|---|---|---|---|---|
| 7a | brief | minor | the brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken | `docs/refactoring/drafts/brief.md` |
| 7b | plan-files | minor | `tasks.md`'s `## Progress` and the proposal's frontmatter, each read and written by one module | — |
| 8 | git-runner | minor | one hardened runner for git in place of fifteen | — |
| 9 | executor-adapter | minor | claude and codex behind one interface; the worker host out of the conductor | — |
| 10 | station-table | minor | a station is one row; one gate decides a hold | — |
| 11 | release-scripts | minor | the release's fixed rules and each station's preamble as scripts; prose that restates a script goes | — |
| 12 | shared-tools | minor | converge's shared checkers move to the home; JSON between scripts, one meaning per exit code; every exceptions list empty | — |
| 13 | minions-names | patch | the debt card `0000·U1`: each tracked file that still names `.minions` names the run directory's new path, and the `.minions/` line leaves `.gitignore` | — |
| 14 | small-cards | patch | the debt cards of one fix each, paid in one patch | — |
~~~~

`docs/refactoring/drafts/brief.md`, the parked brief of row 7a, its facts cut to the readers, the cycle and the gap:

~~~~markdown
# brief module · a minor · hard · 2026-12-09

**The brief's one schema in one home module: its sections, item head, models line, phases, dependency rows and facts, parsed once; the plan check checks every part the cut reads; cycle B broken**

At ef2214d3, 2026-12-09.

## Facts

### The readers

- `brief_check.py` is the brief's main parser: `depth` reads the title, `parsed`/`headed`/`sections` split it by markdown-it, `items` splits a section, `facts` reads `## Facts`, `head` checks the slug, bump, one `after:` and at most one `beside:`, `models`/`models_of`/`fields` read the models line, `packages` the `## Dependencies` table, `grammar` the `## For the cut` lines (`skills/mf-plan/scripts/brief_check.py:85-149`, `skills/mf-plan/scripts/brief_check.py:152-173`, `skills/mf-plan/scripts/brief_check.py:212-231`, `skills/mf-plan/scripts/brief_check.py:234-349`, `skills/mf-plan/scripts/brief_check.py:352-414` at `ef2214d3`)
- `brief_check.py` serves its callers by flag: `--facts` for `facts.py`, `--sections` for `cut_context.py`, `--models <slug> [--write]` for `conduct.py` (`skills/mf-plan/scripts/brief_check.py:580-611` at `ef2214d3`)
- `cut_context.py` takes the sections from `brief_check.py --sections` in a subprocess, then parses them again itself: a second item-head pattern `ITEM_HEAD`, `item_parts`, `item_flags`, `_ids`, its own table parser `_cells`/`_rows`, and `phases` with `PHASE_HEAD` and `RATED` (`skills/mf-cut-change/scripts/cut_context.py:35-47`, `skills/mf-cut-change/scripts/cut_context.py:211-238`, `skills/mf-cut-change/scripts/cut_context.py:387-401`, `skills/mf-cut-change/scripts/cut_context.py:502-522`, `skills/mf-cut-change/scripts/cut_context.py:586-612` at `ef2214d3`)
- `facts.py` reads a brief's facts only through `brief_check.py --facts` in a subprocess (`skills/mf-cut-change/scripts/facts.py:24-26`, `skills/mf-cut-change/scripts/facts.py:111-126` at `ef2214d3`)
- `conduct.py cut` takes slug, bump, `after=` and `beside=` from its arguments, not the brief; from the brief it reads the `## Dependencies` rows through its own markdown-it table parser and the models line through `brief_check.py --models` (`skills/mf-ship/scripts/conduct.py:8504-8681`, `skills/mf-ship/scripts/conduct.py:8913-8945`, `skills/mf-ship/scripts/conduct.py:9114-9235` at `ef2214d3`)

### Cycle B and the lists

- `brief_check.py` still runs all of `conduct.py` through `runpy` for every mode but `--facts` and `--sections`, to take `_rows`, `DEPENDENCIES`, `APPROVED`, `NPM_PREFIX` and `_plain_row` (`skills/mf-plan/scripts/brief_check.py:15`, `skills/mf-plan/scripts/brief_check.py:34`, `skills/mf-plan/scripts/brief_check.py:352-381`, `skills/mf-plan/scripts/brief_check.py:591-595` at `ef2214d3`)
- The line's words a brief uses already live in the home: `BRIEF_STATIONS`, `ROLES`, `EXECUTORS`, `BUMPS`, `RATINGS`, `SLUG`, `CHANGE_ID` (`skills/mflib/line.py:24-75` at `ef2214d3`)

### The gap

- The scaffold stops with exit 1 on a phase with no ` · hard` or ` · moderate`; `brief_check.py` reads `## Phases` only for `**HUMAN` (`skills/mf-cut-change/scripts/cut_context.py:586-612`, `skills/mf-plan/scripts/brief_check.py:489-498` at `ef2214d3`)

## Decisions

| # | decision | the reason that settled it |
|---|---|---|

## Dependencies

None.

## Not in this

## Open

- Q370 — version 7 next, or the paydown patch first.
- Q371 — split: 7a the brief, 7b `tasks.md`'s `## Progress` and the proposal's frontmatter.
- Q372 — `skills/mflib/brief.py`: what it parses, what stays in `brief_check.py`.
- Q373 — cycle B: the conductor's table parser into the module.
- Q374 — the subprocesses: `--sections` goes; `--facts`, `--models` stay.
- Q375 — F4's gap: the plan check reads each phase's rating.
- Q376 — the mutation run's regions.
- Q377 — debt.
~~~~

## Dependencies

None.

## Risks / Trade-offs

- `brief.md` joins the change directory: converge's workers read the change, and a brief adds its facts to what they read. The brief is a record, and a worker reads the files it cites.
- The scaffold checks the brief before it copies it, and a `C<n>` row the cutter writes later is free text: the cut's rule that it names nothing outside the repository is held by the plan review, not by a script.
- `exit 3` with a survivor under a budget differs from the cap's order. A caller reads the report for survivors, as the plan does, and not the exit alone.
- A planner that decides by its recommendations can settle a wrong decision. Its stops are those of the cut and the rescue, its brief ships with the change, and the cut's plan review reads it.
- The tracked draft is a brief that is not ready; its `## Open` says so, and `from=` continues it.

## Verdict

Ready to build, in the phases of [tasks](tasks.md): pins and the check, the brief ships, the roadmap, the mutation budget, the planner.
