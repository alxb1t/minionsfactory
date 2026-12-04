# Factory local — design

The run state moves from `.minions/` to `.factory/local/` by a conductor step that skips and never halts, behind one pick in `layout`. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`MINIONS = ".minions"` is a constant of `layout` and `run_dir` is the place it becomes a path, yet sites in the state modules, converge, the cut's precondition and the conductor pass it as a path part, places in the conductor and `scripts/corpus.py` rebuild the primary as `<run directory>.parent`, and `layout.beneath` walks up for a part equal to it. `factory-folder` put the debt under `.factory/debt/` and left the old debt file read "until the version that moves the run state". The conductor makes no commit on the default branch, and its push halts on any first-parent commit that is no recorded release merge.

```
before                              after
<primary>/.minions/                 <primary>/.factory/.gitignore      tracked, holds /local/
<primary>/.factory/debt/            <primary>/.factory/debt/           tracked cards
                                    <primary>/.factory/local/          ignored run state
pick: always .minions               pick: .factory/local where .factory/.gitignore stands, else .minions
```

## Goals / Non-Goals

- **Goals:** one pick in `layout`; one step, run by the conductor once per repository, that moves the folder and commits what must be tracked; the skills' prose and the bootstrap on the new folder; the record amended.
- **Non-Goals:** the move of any repository other than by its own first run; the removal of the step and of the old debt file's fallback; the messages, docstrings, comments, docs lines and test literals that only spell the old name, which a following patch rewrites; the conciera fork's repositories.

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | A minor holds the seam, the step, the prose and the record; a patch after it rewrites the literals | a single diff of the whole is too large to review, and the old literals pass under the fallback | a single diff |
| [D2](#d2) | `layout.run_parts(primary)` picks the folder by `.factory/.gitignore` | a pick by which folder stands turned the tests of the seam and let a hand gate orphan the old folder | a pick by which folder stands |
| [D3](#d3) | Every part site, every rebuild and `beneath` go through `layout`; `run()` makes the picked runs folder | `statefile.folder` makes missing parts, so a choice at each site makes the wrong folder | a choice at each site |
| [D4](#d4) | `_run_dir` and `Run` refuse a link or file at any part, by name | `_run_dir` checks the last part only, so a link at `.factory` passes it | a check of the last part |
| [D5](#d5) | The step runs in `run()`, after the claim, under the queue's lock, in the run that holds the claim | inside `ship()` the step would move its own claim and log; the claim keeps runs apart | a lock file of its own; a move in `ship()` |
| [D6](#d6) | The step's checks run in a fixed order and each skip says why; a skip is never a halt | the line goes on with `.minions` and tries again at the next run | a halt when the step cannot run |
| [D7](#d7) | One commit built off the branch, scanned, recorded in the home folder, passed by `_foreign_commit` | the push halts on a first-parent commit no record names; a record keeps the rule whole | a wider `_foreign_commit` rule; a commit at the cut |
| [D8](#d8) | Fast-forward, then one move of the folder, then a repair of the replays; a pull or a death leaves a move alone | a move on one disk is one step, and the replays are registered worktrees inside the folder | a copy across disks |
| [D9](#d9) | `conduct.py upgrade` runs the step, and `--dry-run` prints it | the planner reads the dry run in each repository before its first run | no command |
| [D10](#d10) | The gate's report is written at the new name and read new first, then old | a branch cut before the move and a target's own Makefile write the old name | one name |
| [D11](#d11) | One card, `0000·U1`, lists the tracked files that still name `.minions` | the archives and the changelog are history; the rest is the next version's to rewrite | a card a file |
| [D12](#d12) | The old debt file's fallback stays whole | a repository with a version open skips the move run after run, and its old cards would go unread | the fallback leaves with the step |
| [D13](#d13) | The step's commit stays out of every version's range: no new rule | the step lands only with no version branch open, so every later cut starts at or past it | a rule in `judged` |
| [D14](#d14) | `mf-bootstrap` starts a new repository on `.factory/` | a new repository should not start on the old path and a step | the old templates |
| [D15](#d15) | The pins come in a checksummed copy; a test turns only where a list names it | the pins prove the seam on today's code; an unlisted red is a defect | a test turned to fit |
| [D16](#d16) | The step is the one hard phase | it holds the commit, the lock and the move; the seam turned no test | every phase hard |
| [D17](#d17) | The record amends D92, D57 and D18 and adds D94 | the decisions page says what holds | a note in the changelog alone |

### D1

The first version holds the seam, the fallback read, the step, the skills' prose, the new tests and the decisions. The patch after it rewrites the test literals and the docs' and specs' lines that spell `.minions` through `layout`, by a script. The conductor's halt and refusal texts that name `.minions` keep their text until that patch, so a test of one does not turn here: the exceptions are the lines this version edits, which are [D4](#d4)'s halts, [D6](#d6)'s start-line part, [D8](#d8)'s and [D9](#d9)'s lines and the step's own.

### D2

`layout.run_parts(primary)` gives `(FACTORY, LOCAL)` when anything stands at `<primary>/.factory/.gitignore`, else `(MINIONS,)`. "Stands" is an `lstat` that follows no link: a link, a file or a folder at the name counts. `run_dir(primary)` is the primary joined with those parts; the module's docstring says it reads the disk for the pick in `run_parts`.

`FACTORY` stays as today, `LOCAL` is new, and `MINIONS` stays as data until the version that takes the step out. Only the step's commit adds `.factory/.gitignore`, so no fixture and no hand gate flips the pick.

- A repository the bootstrap starts holds `.factory/.gitignore` and no run folder: its first run makes `.factory/local/runs`.
- A fixture with neither file makes `.minions/runs`, as today.
- MF's primary after a hand `make gate` holds `.factory/local/test-report.xml` beside `.minions` and no `.factory/.gitignore`: the pick reads `.minions`.

### D3

Each site that passes `layout.MINIONS` as a path part passes `*layout.run_parts(<primary>)` instead; [tasks](tasks.md) lists them by file. A new `layout.run_primary(run)` gives the primary of a run directory `run_dir` gave: its grandparent below `.factory/local`, else its parent. Each `runs.parent` read in `conduct.py` and `minions.parent` in `scripts/corpus.py` takes it.

`layout.beneath` stops at the nearest `.minions` part, or at a `.factory` part followed by `local`. `run()` makes `<run directory>/runs`, save in a run the step is to move ([D5](#d5)), which makes the runs folder of the folder that holds the state. `plan_check.py` builds `plan-check/` beside `gate/` at any depth and reads no primary, so it is out of this decision. `migrate_layout` runs in `ship()` as today, on whichever folder the pick names.

### D4

`_run_dir` checks each part of `run_parts` by `lstat`, no link followed, and halts naming the first part that is a link or no folder. `Run`'s construction opens `<run directory>/runs` part by part before its log: each part made where missing, a file or a link at any part refused as a `Stop` with code 2 naming the part, never the `NotADirectoryError` the run log raises today. Both name the folder `run_parts` gave, joined by `/`.

`THREAT_MODEL.md` says the cutter is given the run directory alone, `.factory/local`, whose parent `.factory` holds tracked files.

### D5

The step runs in `run()` only in the run that takes the claim (`detach` false), and only when, before this run made anything, a folder stood at `.minions` and, at `.factory/local`, nothing or a folder holding `test-report.xml` alone. A `.factory/.gitignore` that holds the `/local/` line does not stop it: a second machine that pulled the step's commit moves its folder too, and a failed move there is a refusal of 2, not a skip. One that lacks the line goes the commit's way, which appends it.

`run()` reads this (`_move_wanted`) before it makes anything. When it holds, the folder that holds the state is `.minions` whatever the pick says, so the run takes its claim there as today: `.minions/runs` made through the parts `(layout.MINIONS,)`, a stale claim cleared, `claim.take` and `claim.mark`. A helper `_state_parts(primary)` gives those parts: `(layout.MINIONS,)` when `_move_wanted` holds, else `run_parts`. `run()`, `run --detach`, `_detach`, `_start_run` and `conduct.py upgrade` open their runs folder through it, so nothing makes `.factory/local` before the step.

Then, with the claim marked and inside the `try` that closes the run, the run takes the queue's lock (`_queue_lock`, the home `flock` the kernel drops when its process ends), blocking, and runs [D6](#d6) to [D8](#d8). It lets the lock go and reads the claim's path again through the pick, rebinding the `active` that `_close` holds before anything after the step can raise, so `Run`, its log and `_close` use the moved claim.

- No lock file of its own and no staleness rule: the claim keeps runs apart, as it does today.
- `run --detach` runs no step; its child does. `_start_run` reads `detached.log` through `_state_parts` each time, since its child may have moved the folder.
- `conduct.py cut` keeps reading the run directory inside the lock, so a cut queued during the step waits and writes into the moved folder.

### D6

The checks run in this order; each skip names its reason and the run goes on with `.minions`. Where `.factory/.gitignore` already stands and `_move_wanted` holds, the step moves the folder alone first, before check 1: a skip there would leave the state in `.minions` while the pick names `.factory/local`, and the move alone runs no git and reads no origin.

| # | check | skips when |
|---|---|---|
| 1 | `_refuse_config_commands` | a repo config key could name a program, naming it |
| 2 | origin, read as a run's start reads it: `_unpushed(first_read=True, start=True)` | `Stop` from the read, naming it; `Unreachable` reads the kept base, and no kept base skips; no origin goes on and pushes nothing |
| 3 | what stands, read again after the fast-forward | with `.factory/.gitignore` standing, the step moves the folder alone (D8) and ends here; with none, a move: `.factory/local` absent or holding the gate's report alone, which is taken out before the fast-forward; a `.factory/local` that holds more skips, naming its first entry |
| 4 | `open_versions` | an open version branch, naming each; a queued cut does not skip, a live claim has already refused the run |
| 5 | `git ls-files -- .minions` | a tracked path, naming it |
| 6 | `git status --porcelain`, `HEAD`'s branch | anything in the tree, or `HEAD` on another branch than the default |
| 7 | `HEAD` against origin's default tip, or the kept base offline | behind, past or diverged |
| 8 | the old debt file, the `.betterleaks.toml` | the file unreadable, an id whose card file name `CARD_NAME` does not match whole, or a `.betterleaks.toml` that names `.minions` in any form but the literal `'''(?:^|/)\.minions/'''`, naming the file or the id |

A skip's `<why>` is the check's own words: for a `Stop`, its text after `conduct: halt — `. The tests call `_upgrade` for check 1, which `run()` reaches only where the config key passes `preconditions`.

The origin read's notes go to `Run`, which logs them as `sync` events after its start line, as `push_left` does. `ship()`'s own read then finds nothing to note.

The start line carries a part after `permissions: sandbox` and its worker part: ` · upgrade moved .minions to .factory/local at <sha7>`, ` · upgrade renamed .minions to .factory/local` or ` · upgrade skipped — <why>`. The reasons are joined by `, `, never by ` · `, and nothing to move gives no part.

Phase 3 builds checks 1 to 7; phase 4 adds check 8 with the commit's wider set.

### D7

The commit's path set is exactly:

| path | holds | when |
|---|---|---|
| `.factory/.gitignore` | `/local/` | `HEAD` holds no such file |
| `.betterleaks.toml` | each old literal followed by `'''(?:^|/)\.factory/local/'''` in its own list | it holds the old literal and not the new one |
| `.factory/debt/<card file>` | the card's text, one file for each card of `debtfile.old_cards` | no file at `HEAD` holds its id, the skip set does not name it, and `layout.card_name(id)` matches `debtfile.CARD_NAME` whole |
| `.factory/debt/0000-U1.md` | [D11](#d11)'s card | `HEAD` holds no `0000-U1.md` and a tracked file names `.minions` |

The skip set is `debtfile.skip_set` over the ids `HEAD`'s history added and deleted under `.factory/debt/` and the ids `marks.taken_out` reads from `marks.record(primary)`. Each card's text goes into the index as a blob by `git hash-object -w --stdin`; the step writes no file into the tree and never calls `debtfile.copy`. `.gitignore` is never in the set.

The step builds the commit off the branch: a scratch index read from `HEAD`, the blobs added, `write-tree`, `commit-tree` with `HEAD` its parent, the repository's identity, and the release's git options (no hooks, no fsmonitor, no signer). It scans the commit with the push's scan (`_scan(primary, HEAD, <sha>)`); a finding skips the step with nothing written.

Then it writes the record, then fast-forwards and moves the folder ([D8](#d8)). The subject is `layout.MOVE_SUBJECT`, `chore(factory): move the run state to .factory/local`. A set with no path makes no commit and no record.

**The record** is `layout.moved_file(primary)`, `~/.mf-ship-origin/<digest>.moved`, written by the kept module's replacing write and read by its bounded strict read: a line `commit <sha>`, a line `parent <sha>`, then a line `path <path>` for each path of the set, LF-ended. `_foreign_commit` passes a first-parent commit of `base..tip` that is no release merge when the record names its sha, its one parent is the record's parent, and the paths `git diff-tree` gives for it are the record's paths; any other halts as today. Each read of a commit's second parent (`_local_releases`, the tags of `_unpushed`) passes over a commit with one parent. The run's first read removes the record once origin's default holds the commit, as it does a ledger entry.

### D8

After the record, the step takes out a `.factory/local` that holds the gate's report alone, fast-forwards the default branch to the commit with `merge --ff-only --no-overwrite-ignore` under the release's options, then moves `.minions` to `.factory/local` in one system call through descriptors on the primary and on `.factory`, each opened with no link followed. The fast-forward writes `.factory/.gitignore`, the file the pick reads, so between the two the pick names a folder not yet there; both run under the claim and the lock.

- A fast-forward that fails skips the step with nothing changed but the record, which the next step writes over.
- A move that fails (`EXDEV`, `EACCES`, `ENOTEMPTY`) puts the branch back to the commit's parent with `reset --keep` and skips; a put-back that fails refuses the run with code 2, naming the commit and both folders, the step's one refusal.
- Then `git worktree repair` runs with each folder under `.factory/local/replay/`; a failed repair is a line, never a halt.
- A death between the record and the fast-forward leaves `.minions` and no `.factory/.gitignore`: the next step writes a new commit and record over the old record.
- A death between the fast-forward and the move leaves a tracked `.factory/.gitignore` and an ignored `.minions`, a clean tree: the next step moves the folder alone.
- A death between the move and the push: the next run finds nothing to move and its start push carries the commit.

The step pushes nothing: the run's own start push carries the commit, with its scan and refusals as for a release; offline it waits.

### D9

`conduct.py upgrade` runs from the primary, takes the claim, in the folder `_state_parts` names, and the queue's lock as a run does ([D5](#d5)), runs the step once, prints each line the start line would carry and what it did, and clears its claim; a live run refuses it as it refuses `run`. `conduct.py upgrade --dry-run` takes no claim and no lock, fetches nothing (origin's tip read by a plain `ls-remote`, the kept base when unreachable) and writes nothing.

The dry run prints `upgrade: would move .minions to .factory/local`, `upgrade: would skip — <why>` or `upgrade: nothing to move — <why>`. For a move it prints next:

1. a line saying a fast-forward to origin's tip comes first, when the branch is behind;
2. one line per path of the set with `new` or `edited`;
3. the `.factory/.gitignore` text and each `.betterleaks.toml` line before and after;
4. each card id and its file name, and the files [D11](#d11)'s card lists;
5. each replay folder `git worktree repair` would read;
6. `push: the run's start push carries it to <url> <default>`.

Exit 0 for a move or nothing to move, 1 for a skip, 2 when it cannot run. The planner runs the dry run by hand; no dry-run item stands in an acceptance list, since it needs a scratch repository.

### D10

`layout.test_reports(tree)` gives the report's names in a checkout: `.factory/local/test-report.xml`, then `.minions/test-report.xml`. Converge's evidence reads the first that stands and reads "" when neither does. `scripts/metrics/codebase.py` reads the first that stands through the layout module and exits `no readable test-report.xml` when neither does.

The `Makefile` gate recipe writes the new name. Its `STACKED_ON` line reads the first `stacked-on` that stands, under `.factory/local/changes/`, else under `.minions/changes/`, with `grep -h` so a file's name never prefixes its line.

MF's root `.gitignore` gains `.factory/local/` beside `.minions/`, and MF's `.betterleaks.toml` the new literal beside the old, in the same commit as the Makefile. An untracked path under `.factory` halts the release, and the gate writes the report in each worktree.

That `.betterleaks.toml` line is the planned gate-integrity finding of kind `allowlist`, which converge's conformance passes as planned. `cut_check.RUN_PATHS` takes the run folders from the layout, and `LAYOUT_SITES` loses the pairs these moves clear.

### D11

The card is `0000·U1` (`0000-U1.md`): `0000` is no change's number, so `change_cards` gives it to none, and `U` reads as no security card. Its text is a card in today's form, built from `layout`'s names: the title says the tracked files still name `.minions`; *What it affects* lists each tracked file outside `openspec/changes/archive/`, `CHANGELOG.md` and `.factory/debt/` that names it, `.gitignore` last; *Fix* says rewrite each through the new path, then take the `.minions/` line out of `.gitignore` once no checkout writes it; *Trigger* is the next version that opens one of them; *Still true?* is `git grep -l -F .minions -- . ':!openspec/changes/archive' ':!CHANGELOG.md' ':!.factory/debt'`; *Status* is open. A repository with no such file gets no card, and a resume or a second machine never writes it again.

### D12

`debtfile.old_cards`, `file_cards`, `copy`, `pool`'s `old`, `skip_set`, `layout.debt_file`, `layout.backlog_file`, `layout.OLD_LOCKS`, `statuslog.names_debt`'s read of the old lock's paths, `debt_match.py`'s old-file argument, the stations' readers and the lines of `mf-plan`, `mf-release` and `mf-cut-change` that name the file keep their code and text; no test of them turns. The old file's names go through `run_dir`, so after a move the fallback reads `.factory/local/debt.md`, where the old file moved with the folder. The step reads `old_cards` once and writes the cards through its own index ([D7](#d7)).

### D13

`judged.card_commit` passes only `.factory/debt/` paths, so a range holding the step's `.factory/.gitignore` commit would be unjudged. The step lands only with no version branch open, so every later cut starts at or past it, a queued cut among them. A version merged by integrate takes it in a merge, which `judged` reads as unjudged as it does any default commit, and `judged.foreign` counts a merge by the paths that differ from every parent.

### D14

`skills/mf-bootstrap/assets/` gains a template `.factory/.gitignore.tmpl` holding `/local/`. The `.betterleaks.toml` template allowlists `'''(?:^|/)\.factory/local/'''` in place of the old literal; the `.gitignore` template, `AGENTS.md.tmpl` and `CONTRIBUTING.md.tmpl` name no `.minions`. `skills/mf-bootstrap/SKILL.md`'s table gives `.factory/.gitignore` the rule "append `/local/` when no line reads it" and `.gitignore` the rule "append the template's lines when it lacks them". D18's tree block in `docs/decisions.md` moves with the templates, since `test_the_bootstrap_templates_cover_the_target_layout` reads the tree against them.

### D15

The pin files are cases written against the moved code and proved on today's code: the acceptance of the seam, the push check, the run and the reports. The cut copies them into `cases/` of this change directory as `test_cases_<X>.py.txt`, each held by its checksum, so neither ruff nor pytest reads them.

| copy | moved in phase 1 to | checksum, `shasum -a 256` of the copy |
|---|---|---|
| `cases/test_cases_AC.py.txt` | `tests/test_local_pins_judged.py` | `a187673b3180c0fc4c95d8ef7e574b732171dea87800a87741ba1cf1e8afbb84` |
| `cases/test_cases_B1.py.txt` | `tests/test_local_pins_push.py` | `a81ce2f4a1d863b7c2f5f3e5451f1dc927994c51cda9c6c965819987396c1439` |
| `cases/test_cases_B2.py.txt` | `tests/test_local_pins_run.py` | `62584393ef69645416704d58c1f74e45c7a6b3cc34183fd79fc3e3766b82e32f` |
| `cases/test_cases_D.py.txt` | `tests/test_local_pins_reports.py` | `06095c12be02f074dec8ae41918a886ed06c5fe004a29910ca8d14bef8cad002` |

Phase 1 changes a pin only by these edits:

- what `ruff format` and `ruff check --fix` change, and line wraps;
- a `# noqa: <rule>` on a line ruff refuses under a rule that names no behaviour: `F401` on a fixture re-import, as `tests/test_mark_pins.py` carries it, `F811` on its redefinition, `ANN401` on a fixture typed `Any`, `PLC0415`, `PT011`;
- an unused name given a leading `_`, and a comment ruff reads as code (`ERA001`) reworded;
- `# ty: ignore[<rule>]` on a line `ty` refuses, and the module docstring;
- in `tests/test_local_pins_run.py` alone, the autouse fixture `ps` and its `_FAKE_PS` text, copied whole from `tests/test_conduct.py`: a worker's sandbox refuses the real `ps`, and every pin that reaches `run` or a live claim reads it (0058-sandboxed-gate D1); it changes no assert, and a test that plants its own `ps` keeps it, since its `PATH` entry comes first;
- each `# turns:` mark: the one test that turns, `test_ev_…`, carries `# turns: D10`; in place of each other mark's comment lines goes the one line `# kept by <decision>` naming the decision of the paragraph at the end of [Tests](#tests).

**A test turns only where [Tests](#tests) names it.** From phase 2 on, an assert changes only in a test its phase's list names, under the decision given there; the new value is what the moved code returns, and the build notes give the test, the decision and the value before and after. A helper a listed test reads (`test_skills`' `_layout_problems` and `_RUN_OUTPUT`) may be re-pointed in the phase that moves its subject; a test whose asserts then stand has not turned, and the build notes say so. A test that fails with no listed reason is marked `# turns: new`, its reason on the line, and listed apart with both values; more than five over the version halt it for the person. A test keeps its name; the tests of what the version adds turn nothing.

### D16

Phase 3, the step, is hard. Phases 1, 2, 4, 5 and 6 are moderate, the seam included: its measured run turns no test.

### D17

- **D92:** the clause "until the version that moves the run state" and the Accepts line's "the fallback to the old file stays until the run state moves" become: until the version that takes the upgrade step out, the step writing the old file's cards as files in its one commit (D94).
- **D57:** its body names the run directory as `.factory/local/` where `.factory/.gitignore` stands, else `.minions/`; "a one-off migration of other repos" leaves its Rejected line, and D94 is linked. The title stays, so its anchor, linked from `CONTRIBUTING.md`, `THREAT_MODEL.md` and `docs/recipes.md`, stands.
- **D18:** its prose says `.factory/local/` is ignored by the committed `.factory/.gitignore`, and the gate's report sits in the checkout that ran it at the new name, read new first, then old.
- **D94 · The run state lives in `.factory/local/`, moved once by the conductor** is new, and joins the map beside D57: the pick; the step in `run()` under the claim and the queue's lock, skipping and never halting; its one commit, scanned, recorded and passed by the push's check; the fast-forward, the move and the start push; `conduct.py upgrade` and its dry run; the card. Accepts: a gate-less commit on the default branch, scanned and recorded · a skipped step tries again each run · a halt's text names `.minions` until the patch of literals · isekai moved by hand. Rejected: a commit at the cut, a move inside `ship()`, a wider `_foreign_commit` rule, a halt when the step cannot run, a lock file of its own, a pick by which folder stands. It names the version that takes the step out.
- **`AGENTS.md`:** the run artefacts are in `.factory/local/`, ignored by `.factory/.gitignore`, or in `.minions/` in a repository not yet moved; the old `debt.md` is read beside the folder until the version that takes the step out; the gate's report is `.factory/local/test-report.xml`. `README.md`'s account of a worktree's gate names the same file.
- **`THREAT_MODEL.md`:** the line on the cutter's reach says it is given the run directory alone, `.factory/local`, and `_run_dir` refuses a link at any part; a line under the accepted classes says the step's commit reaches the default branch without a gate, scanned by the push's scan, its record in `~/.mf-ship-origin` where no worker writes, and the old file, which a worker may write, names a path in that commit only through an id `CARD_NAME` matches whole.
- **The build's CHANGELOG entry** names the step, its dry run and the person's command to see it, `conduct.py upgrade --dry-run`.

## Tests

The change adds unit and integration tests and no end-to-end test: no browser runs. A test goes to the lowest layer that can fail for the behaviour (T1); the step's tests build a scratch repository with a bare origin, as `tests/test_conduct.py` does, and none runs over 1 s without the `slow` marker.

| what | layer | command that counts it | engines |
|---|---|---|---|
| the pins, new: `tests/test_local_pins_judged.py`, `tests/test_local_pins_push.py`, `tests/test_local_pins_run.py` and `tests/test_local_pins_reports.py` | unit and integration | `uv run pytest tests/test_local_pins_judged.py tests/test_local_pins_push.py tests/test_local_pins_run.py tests/test_local_pins_reports.py --collect-only -q` | none |
| the step, its dry run and its skips, new in `tests/test_upgrade.py` | integration | `uv run pytest tests/test_upgrade.py --collect-only -q` | none |
| the pick, `run_primary`, `beneath` and the refusals, added to `tests/test_layout.py` and `tests/test_conduct.py` | unit | `uv run pytest tests/test_layout.py tests/test_conduct.py --collect-only -q` | none |
| end-to-end runs added | none | none | none |

The new tests, by phase. Each stem is the `-k` of its task's `Verify:`, so the run fails before the task adds the tests.

| phase | file | tests | what they hold |
|---|---|---|---|
| 2 | `tests/test_layout.py` | `test_factory_pick_*` | `run_parts` for a file, a folder, a link and no name at `.factory/.gitignore`; `run_primary` of either folder; `beneath` at the `local` part; a claim and a run log under `.factory/local/runs` |
| 2 | `tests/test_conduct.py`, `tests/test_plan_check.py` | `test_factory_refusal_*` | a link at `.factory` halts the cutter's command; a file at `.minions/runs` is a `Stop`; each layout makes its runs folder; findings and the plan check read the moved folder |
| 3 | `tests/test_layout.py` | `test_move_layout_*` | `moved_file` sits beside the release ledger |
| 3 | `tests/test_kept.py` | `test_moved_record_*` | the record round-trips; a stray line is `Broken` |
| 3 | `tests/test_upgrade.py` | `test_upgrade_foreign_*` | a recorded commit passes; a person's commit with no record halts; a one-parent commit is passed over by the release reads; the first read clears the record |
| 3 | `tests/test_upgrade.py` | `test_upgrade_skips_*` | checks 4 to 7 and `_move_wanted` |
| 3 | `tests/test_upgrade.py` | `test_upgrade_commit_*` | the commit's one path and its record; a scan finding skips and writes no record |
| 3 | `tests/test_upgrade.py` | `test_upgrade_moves_*` | the move after the fast-forward; a fast-forward that fails; a move that fails and the branch put back; a put-back that fails and its refusal; each replay repaired |
| 3 | `tests/test_upgrade.py` | `test_upgrade_step_*` | checks 1 and 2 in order; the folder moved alone after a pull and after a death, past checks 1 and 2; a `.factory/local` that holds more than the report skips, naming its entry; the origin notes handed on; no origin goes on |
| 3 | `tests/test_upgrade.py` | `test_upgrade_run_*` | the claim in `.minions`, then the lock, then the step; `run --detach` and `_detach` make their runs folder in `.minions` when the move is wanted and run no step; the moved claim is the one closed, also after a put-back refusal |
| 3 | `tests/test_upgrade.py` | `test_upgrade_log_*` | `_start_run` reads a moved detached log |
| 3 | `tests/test_upgrade.py` | `test_upgrade_command_*` | the command runs the step under the claim; a live run refuses it; the dry run writes nothing and exits by its verdict; its lines for a move |
| 4 | `tests/test_upgrade.py` | `test_upgrade_set_*` | the allowlist line beside the old; a card file for each old card; an id that names a folder skips; a card at `HEAD` or taken out is not written; an odd allowlist or an unreadable old file skips |
| 4 | `tests/test_upgrade.py` | `test_upgrade_card_*` | the card lists the tracked files, `.gitignore` last; none when no file names `.minions`; not made twice |
| 4 | `tests/test_layout.py`, `tests/test_evidence.py`, `tests/test_metric_scripts.py` | `test_report_read_*` | the new name first, then the old, in the layout, converge's evidence and the codebase metric |

**No test is deleted or merged**, so no removal table is needed: each test below keeps its name and file.

The tests that turn, by phase, each with its decision. None turns in phases 1, 2 and 6, and none is deleted.

| phase | file | tests | does | decision |
|---|---|---|---|---|
| 3 | `tests/test_claim.py` | `test_case_l_run_clears_a_stale_claim_and_holds_its_own_start_and_pid` | turns: the step moves the fixture's folder while the test reads the old path | [D5](#d5), [D8](#d8) |
| 3 | `tests/test_conduct.py` | `test_a_run_empties_its_scratch_folder_and_refuses_a_claim_it_cannot_take`, `test_a_started_run_is_seen_by_its_claim_or_its_end` | turn, as above | [D5](#d5), [D8](#d8) |
| 3 | `tests/test_conduct.py` | `test_a_queued_cut_is_cut_then_built`, `test_a_cut_halt_is_shown_and_rejoin_cuts_again`, `test_cap_of_one_runs_the_cuts_one_at_a_time`, `test_three_versions_cut_built_converged_and_closed_at_once`, `test_a_cut_brief_reaches_the_supervisor` | turn: a queued cut no longer holds the step back; the halt of its run before and after goes in the build notes | [D6](#d6) |
| 3 | `tests/test_structure.py` | `test_check_layout_holds_on_the_tree` | keeps its value: the step's texts are `layout`'s | [D2](#d2) |
| 3 | `tests/test_conduct.py` | `test_a_planted_remote_key_refuses_status_and_run`, `test_a_start_makes_a_missing_tag_and_pushes_it_where_tags_go` | keep their values: check 1 holds, and the notes are handed on | [D6](#d6) |
| 3 | `tests/test_claim.py` | `test_case_l_a_live_claim_is_refused_with_2_and_left_whole`, `test_pin_a_dangling_link_stops_the_claims_read_and_run` | keep their values: the claim is taken before the step | [D5](#d5) |
| 3 | `tests/test_conduct.py` | `test_a_run_marks_itself_live`, `test_a_stale_claim_is_cleared`, `test_a_refused_tag_push_halts_the_run` | keep their values: the claim is taken before the step | [D5](#d5) |
| 3 | `tests/test_local_pins_push.py`, `tests/test_local_pins_run.py` | the `_foreign_commit` and `_unpushed` pins, the `push_left`, `preconditions` and `run` pins; each start-line assert of `tests/test_conduct.py` | keep their values: no setup holds a record or a movable `.minions` with a claim taken, and the step's part sits before ` · versions …` | [D6](#d6), [D7](#d7) |
| 4 | `tests/test_local_pins_reports.py` | `test_ev_the_evidence_reads_the_report_and_the_design_and_writes_evidence_md` | turns: the new name is read first | [D10](#d10) |
| 4 | `tests/test_conduct.py` | the tests of phase 3 that turn, again where the step's wider commit reaches an assert | turn: the list of the commits under `.factory/debt/` of `test_a_queued_cut_is_cut_then_built` is one | [D7](#d7) |
| 4 | `tests/test_local_pins_reports.py`, `tests/test_metric_scripts.py` | `test_cb_a_test_over_5_seconds_is_slow`, `test_cb_a_missing_coverage_report_is_named`, the report tests of the metric scripts | keep their values: the old name is read when the new is missing | [D10](#d10) |
| 4 | `tests/test_guardrails.py` | `test_the_gate_scan_skips_what_git_ignores` | keeps its value: MF's `.gitignore` and `.betterleaks.toml` gain their lines together | [D10](#d10) |
| 4 | `tests/test_structure.py` | `test_the_secret_scan_allowlists_no_path_under_the_debt_folder` | keeps its value: the new literal matches no card path | [D10](#d10) |
| 4 | `tests/test_structure.py` | `LAYOUT_SITES` | data: it loses the pairs `("codebase.py", ".minions/")`, `("converge.py", ".minions")` and `("cut_check.py", ".minions/")`; `("converge.py", ".minions/")` stays for the message at converge's gate line | [D10](#d10) |
| 5 | `tests/test_skills.py` | `test_the_layout_scan_reports_every_breach` | turns: its planted tree and templates name `.factory/`, and `_RUN_OUTPUT` is re-pointed | [D14](#d14) |
| 5 | `tests/test_skills.py` | `test_the_bootstrap_templates_cover_the_target_layout` | keeps its value: `_layout_problems` is re-pointed at `.factory/` | [D14](#d14) |
| 5 | `tests/test_guardrails.py`, `tests/test_structure.py` | `test_the_gate_scan_skips_what_git_ignores`, `test_the_secret_scan_allowlists_no_path_under_the_debt_folder` | keep their values: the template's `.gitignore` keeps `.env`, `.venv/` and `node_modules/`, and its new literal matches no card path | [D14](#d14) |

The `# turns:` marks of the pins, as phase 1 writes them:

- `test_ev_the_evidence_reads_the_report_and_the_design_and_writes_evidence_md` carries `# turns: D10` and turns in phase 4;
- `test_cb_a_test_over_5_seconds_is_slow` and `test_cb_a_missing_coverage_report_is_named` carry `# kept by D10`;
- `test_co_the_default_run_directory_is_the_primarys_from_a_subfolder` carries `# kept by D2`;
- `test_a_recorded_commit_of_the_factory_gitignore_is_foreign_free_but_no_card_commit` carries `# kept by D13`.

## Dependencies

None.

## Risks / Trade-offs

| risk | what the plan does |
|---|---|
| a tracked `.Factory/.gitignore` stands as the name on macOS and not on Linux CI | none: MF and the repositories on this machine hold none; a test on the case-sensitive side runs in CI alone |
| a leftover `.minions` beside `.factory/local` in a moved repository | the pick reads `.factory/local`; the leftover is ignored by the kept `.minions/` line and read by nothing |
| a second machine between its pull and its next run | a hand `git pull` brings `.factory/.gitignore`; until the run, hand-run skills read an empty `.factory/local`; the run reads `_move_wanted` before it makes anything and moves the folder first. A hand-run station that writes there before that run makes `.factory/local` non-empty: the step then skips, naming its first entry in the start line, and the state stays in `.minions` until the planner clears the new folder |
| between the fast-forward and the move the pick names a folder not yet there | accepted: the window is one fast-forward long; a second run started by hand then may make `.factory/local/runs`, the move fails with `ENOTEMPTY` and the branch goes back |
| a parallel, recut or halted version | each holds an open version branch, so the step skips and says so at every run until none is; a queued cut does not hold it |
| a secret in an old card or the `0000-U1.md` card | the step's scan finds it before the record and skips, naming it, with nothing written |
| a worker-written old file | an id that names no card file skips the step; a card's text reaches the commit only through the scan |
| a repository with `.minions` but no ignore line | its primary is dirty and every run refuses before the step; the step's tracked `.factory/.gitignore` covers the new folder in every clone |
| a tracked path under `.minions` | the step skips, naming it, since a move would take a tracked file with it |
| the cn fork's conductor reads `.minions` by its own code | the planner's dry run there shows it, and the person decides before any run |
| isekai's run directory links `~/Library/Caches/ms-playwright` | the planner moves isekai by hand with its line idle and re-points the link; a move across disks skips with `EXDEV`, never a copy |
| uv's cache moves with the folder | inferred, not run: an environment built under the old path may rebuild at the first sandboxed `uv run` after the move |
| a person amends or rebases the step's commit before the push | its sha and parent change, and the push halts on it as foreign, as for any commit on the default branch |
| a worktree holding both report names | the new one is read; a stale old report is never read |
| the gate makefile and `.betterleaks.toml` edits | the run needs the person's approval of the gate edit; the allowlist line is the one planned gate-integrity finding |

## Migration Plan

Each repository moves at its own first run after the pin, by the step. The planner runs `conduct.py upgrade --dry-run` in it first and shows the person.

MF moves at its first run after the re-pin. A repository with a version open skips the step run after run and reads its old cards through the fallback until the version closes.

The step and the fallback leave in a later version, when no repository is left on `.minions`.

## Verdict

Ready to build in the phases of [tasks](tasks.md): the pins, the seam, the step, the edges, the prose and the record. The step is the one hard phase.
