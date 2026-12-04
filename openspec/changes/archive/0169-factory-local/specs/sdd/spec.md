## ADDED Requirements

### Requirement: The run directory is picked by the factory ignore file

`skills/mflib/layout.py` SHALL name the run directory through one function, `run_parts(primary)`: the parts `.factory` and `local` when anything stands at `<primary>/.factory/.gitignore`, else the part `.minions`. A name stands when `lstat` finds it, a link, a file or a folder, and no link is followed. `run_dir(primary)` SHALL be the primary joined with those parts, `run_primary(run)` SHALL give the primary of a run directory `run_dir` gave, and `beneath` SHALL stop at the nearest `.minions` part, or at a `.factory` part followed by `local`. `.factory` and `local` SHALL be spelled in `skills/mflib/layout.py` alone, and every text that spells either folder SHALL be built from its names. Every site that opened `.minions` as a path part, and every rebuild of the primary from a run directory, SHALL go through these names; a repository with no `.factory/.gitignore` SHALL read and make `.minions` as before.

#### Scenario: A repository the bootstrap started
- **WHEN** a repository holds `.factory/.gitignore` and no run folder, and a run starts in it
- **THEN** the run makes `.factory/local/runs` and no `.minions`

#### Scenario: A repository not moved
- **WHEN** a repository holds no `.factory/.gitignore`
- **THEN** the run directory is `.minions`, whatever `.factory/local` holds

#### Scenario: A hand gate before the move
- **WHEN** a gate run in the primary wrote `.factory/local/test-report.xml` and `.factory/.gitignore` is missing
- **THEN** the pick reads `.minions`, and the report counts as the gate's report alone, read by the report's readers

### Requirement: A run folder that is no folder is refused part by part

The conductor's `_run_dir` SHALL check each part `run_parts` gave by `lstat`, no link followed, and halt naming the first part that is a link or no folder. A run's construction SHALL open `<run directory>/runs` part by part, make each part that is missing, and refuse a file or a link at any part as a stop with code 2 naming the part, never as a traceback. The halt and the refusals SHALL name the folder `run_parts` gave, joined by `/`.

#### Scenario: A link at the factory folder
- **WHEN** `.factory` is a link in a moved repository and the cutter's command runs
- **THEN** the command halts with `.factory is a link or no folder`, and the link's target is unchanged

#### Scenario: A file at the runs folder
- **WHEN** `.minions/runs` is a file and a run is constructed
- **THEN** the run stops with code 2 naming `.minions/runs`

### Requirement: A run's first start after the pin moves the run state

`conduct.py run` SHALL read, before it makes anything, whether a folder stands at `.minions` and `.factory/local` is absent or holds `test-report.xml` alone; where it does, the run SHALL take its claim in `.minions` whatever the pick says. `conduct.py run`, in the run that takes the claim and with no version branch open, SHALL then run an upgrade step that moves `.minions` to `.factory/local`. The step SHALL skip, never halt, and the run SHALL go on with `.minions`, when: a repo config key could name a program; origin's read is stopped; a version branch is open; a path under `.minions` is tracked; the tree is not clean, or `HEAD` is on another branch than the default; `HEAD` is not origin's default tip, or the kept base offline; the old debt file is unreadable, one of its ids does not match a card file name whole, or `.betterleaks.toml` names `.minions` in another form than the one literal the step knows. A queued cut SHALL NOT hold the step back: its reservation moves with the folder. A `.factory/local` that holds more than the gate's report SHALL skip the step, naming its first entry. Where `.factory/.gitignore` already stands and the move is wanted, the step SHALL move the folder alone first, before the config and origin checks. The step SHALL read origin first, as a run's start does, and hand the notes of that read to the run's log. Where `.factory/.gitignore` already stands, because a second machine pulled the step's commit or a step died after its fast-forward, the step SHALL move the folder alone, whatever version is open. The start line SHALL carry ` · upgrade moved .minions to .factory/local at <sha7>`, ` · upgrade renamed .minions to .factory/local` or ` · upgrade skipped — <why>`, and no part when nothing is to move.

The step SHALL build one commit off the branch, `chore(factory): move the run state to .factory/local`, its one parent `HEAD`, holding exactly: `.factory/.gitignore` with `/local/` when `HEAD` holds none; `.betterleaks.toml` with the new allowlist literal beside each old one; one card file under `.factory/debt/` for each card of the old debt file whose id no file at `HEAD` holds and the skip set does not name; and one card, `0000-U1.md`, listing the tracked files that still name `.minions`, when `HEAD` holds none. It SHALL write each card's text into the index as a blob and no file into the tree, scan the commit with the push's scan, write the record, fast-forward the default branch with `--no-overwrite-ignore`, then move `.minions` to `.factory/local` in one system call through descriptors that follow no link, then run `git worktree repair` on each folder under `.factory/local/replay/`. A move that fails SHALL put the branch back to the commit's parent and skip; a put-back that fails SHALL refuse the run with code 2. The step SHALL push nothing: the run's start push carries the commit.

#### Scenario: A repository with a version open
- **WHEN** a run starts in a repository with `0170-x` open
- **THEN** nothing moves, the run goes on with `.minions`, and the start line says `upgrade skipped — a version open: 0170-x`

#### Scenario: A default branch behind origin
- **WHEN** a run starts with the default branch behind origin's tip and nothing else to skip
- **THEN** the read fast-forwards it, its notes are logged, and the step moves at the tip

#### Scenario: A queued cut
- **WHEN** a cut is queued and no version branch is open
- **THEN** the step moves the folder, and the run cuts the version after the move

#### Scenario: A death between the fast-forward and the move
- **WHEN** a step died after its fast-forward, leaving `.factory/.gitignore` tracked and `.minions` standing
- **THEN** the next run's step moves the folder with no commit and no record, and its start line says `upgrade renamed .minions to .factory/local`

#### Scenario: A move across disks
- **WHEN** the move fails with `EXDEV`
- **THEN** the branch goes back to the commit's parent, the start line says `upgrade skipped — the rename failed: cross-device link`, and the run goes on with `.minions`

#### Scenario: An old card whose id names a folder
- **WHEN** the old debt file holds a card `0001·a/b`
- **THEN** the step skips, naming the id, and writes nothing

### Requirement: The upgrade step runs under the claim and the queue's lock

The step SHALL run after the run takes and marks its claim in the folder that holds the state, then under the queue's lock, blocking, and SHALL let the lock go and read the claim's path again through the pick before the run is built, so the run, its log and its close use the moved claim. The step SHALL have no lock file of its own. Where the move is wanted, the claim, the runs folder of `run --detach` and its detached log SHALL be in `.minions`. `run --detach` SHALL run no step, its child SHALL, and `_start_run` SHALL read the detached log through the pick each time it reads it. `conduct.py cut` SHALL keep reading the run directory inside the queue's lock, so a cut queued during the step waits and writes into the moved folder.

#### Scenario: Two runs at once
- **WHEN** a second run starts while a first holds its claim
- **THEN** the second is refused with `a run is live: …`

#### Scenario: A close that starts the next run
- **WHEN** `_close` holds the queue's lock while `_start_run` waits for its child's claim
- **THEN** the child takes its claim before the lock, the wait ends, `_close` lets the lock go and the child's step takes it

#### Scenario: A cut during the step
- **WHEN** `conduct.py cut` runs during the step
- **THEN** it waits on the lock and writes its reservation under `.factory/local/cuts/`

### Requirement: The step's commit is recorded and the push passes it

The step SHALL write a record in the home folder, `layout.moved_file(primary)`, by the kept module's replacing write: a line `commit <sha>`, a line `parent <sha>`, then a line `path <path>` for each path of the commit. `_foreign_commit` SHALL pass a first-parent commit of `base..tip` that is no release merge when the record names its sha, its one parent is the record's parent, and the paths of its diff are the record's paths; any other such commit SHALL halt as before. A read of a commit's second parent SHALL pass over a commit with one parent. The record SHALL be removed by the run's first read once origin's default holds the commit. A set with no path SHALL make no commit and no record.

#### Scenario: The next run's push carries the commit
- **WHEN** the step made its commit and the push has not run
- **THEN** the push passes the commit as recorded and carries it with its scan and refusals

#### Scenario: A person's commit with no record
- **WHEN** a person's commit on the default branch only adds `.factory/.gitignore` and no record names it
- **THEN** the push halts as for any foreign commit

### Requirement: The dry run writes nothing

`conduct.py upgrade` SHALL run from the primary, take the claim and the queue's lock as a run does, run the step once, print each line the start line would carry and what it did, and clear its claim; a live run SHALL refuse it. `conduct.py upgrade --dry-run` SHALL take no claim and no lock, fetch nothing, write nothing, read origin's tip by a plain `ls-remote` and the kept base when unreachable, and print `upgrade: would move .minions to .factory/local`, `upgrade: would skip — <why>` or `upgrade: nothing to move — <why>`. For a move it SHALL also print, in order: that a fast-forward comes first, when the branch is behind; one line for each path of the commit with `new` or `edited`; the `.factory/.gitignore` text; each `.betterleaks.toml` line before and after; each card's id and file name; the files the `0000-U1.md` card lists; each replay folder `git worktree repair` would read; and that the run's start push carries the commit. It SHALL exit 0 for a move or nothing to move, 1 for a skip and 2 when it cannot run.

#### Scenario: A dry run in a repository with a version open
- **WHEN** `conduct.py upgrade --dry-run` runs in a repository with `0170-x` open
- **THEN** it prints `upgrade: would skip — a version open: 0170-x`, writes nothing and exits 1

#### Scenario: A dry run before a move
- **WHEN** it runs in a repository the step would move
- **THEN** it prints each path of the commit, each card and each line it would print for a move, and exits 0

### Requirement: The gate's report is read under the new name first

`layout.test_reports(tree)` SHALL give the two names of the gate's junit report in a checkout: `.factory/local/test-report.xml`, then `.minions/test-report.xml`. Converge's evidence and `scripts/metrics/codebase.py` SHALL read the first that stands; converge SHALL read an empty text and the metric SHALL exit `no readable test-report.xml` when neither does. The repository's `Makefile` SHALL write the new name, and its stacked build's base SHALL be read from `.factory/local/changes/<branch>/stacked-on` when that file stands, else from `.minions/changes/<branch>/stacked-on`. The repository's `.gitignore` SHALL name `.factory/local/` beside `.minions/`, and its `.betterleaks.toml` SHALL allowlist `.factory/local/` beside `.minions/`, in the same commit.

#### Scenario: A target whose Makefile writes the old name
- **WHEN** a moved target's own gate writes `.minions/test-report.xml`
- **THEN** its test cost is read from that file

#### Scenario: A worktree's gate writes the new name
- **WHEN** a gate runs in a worktree of this repository
- **THEN** it writes `.factory/local/test-report.xml`, ignored, and converge reads it

## MODIFIED Requirements

### Requirement: The bootstrap writes the target layout

`skills/mf-bootstrap/assets/` SHALL hold a template for every entry of the target layout that D18 in
`docs/decisions.md` draws: for a directory, a template under it; for a file, the file. `.factory/local/` SHALL be a line,
`/local/`, of the `.factory/.gitignore` template, not a template under it, and the `.gitignore` template SHALL name no
`.minions`. The templates SHALL also hold `CHANGELOG.md`, `README.md`,
`CODING_STANDARDS.md`, `CONTRIBUTING.md`, `THREAT_MODEL.md`, `docs/decisions.md` and `.betterleaks.toml`. A template's
target path SHALL be its path under `assets/` without the `.tmpl` suffix. The `Makefile` template's `gate` recipe SHALL run
`openspec validate --all --strict --no-interactive` and `betterleaks dir . --no-banner --redact`, and its `check` recipe the
same lines but the scan. The `.betterleaks.toml` template SHALL allowlist each path the `.gitignore` template names and
`.factory/local/`, so the scan reads what git can track.

#### Scenario: Every entry of D18's tree has a template
- **WHEN** D18's tree is read from `docs/decisions.md` and the templates are listed
- **THEN** each directory entry other than `.factory/local/` has a template under it
- **AND** each file entry has a template, `.factory/.gitignore` among them
- **AND** the `.factory/.gitignore` template holds the line `/local/`
- **AND** `CHANGELOG.md`, `README.md`, `CODING_STANDARDS.md`, `CONTRIBUTING.md`, `THREAT_MODEL.md`,
  `docs/decisions.md` and `.betterleaks.toml` have templates

#### Scenario: The gate template validates the specs
- **WHEN** the `Makefile` template is read
- **THEN** it names `openspec validate --all --strict --no-interactive` and `betterleaks dir . --no-banner --redact`
- **AND** it holds a `check` target

#### Scenario: The gate's scan skips what git ignores
- **WHEN** a key sits in each path the `.gitignore` template names, in `.factory/local/`, and in a file git would track
- **THEN** the scan, under the `.betterleaks.toml` template, reports the tracked file alone

### Requirement: Each release records its codebase

`metrics/catalogue.toml` SHALL declare the code metrics, each `scripts/metrics/codebase.py <kind>`, read from the tree over
`skills/`, `scripts/` and `tests/`: the largest module's lines, the modules over 1,000 lines, the functions over McCabe 10 by Ruff's
`C901`, inline suppressions (`noqa`, `type: ignore`, `pragma: no cover`) as comments, test lines per code line, Python lines, and
the runtime and development dependencies. MF's gate SHALL write a junit report, `.factory/local/test-report.xml`, from its pytest step;
the test metrics SHALL read the first of that and `.minions/test-report.xml` that stands — the suite's seconds, the slowest test, the tests' summed seconds, the tests over 5 s — and
`total-coverage` the gate's `coverage.xml`, under the same report's check. A report that is missing, unreadable, or whose test count differs from the tree's
collected tests SHALL be a gap, never a zero.

#### Scenario: The codebase measured
- **WHEN** the collector runs the code metrics on a tree with a module over 1,000 lines and one function over complexity 10
- **THEN** `modules-over-1000-lines` and `complex-functions` each read 1

#### Scenario: A stale test report
- **WHEN** the worktree's junit report counts fewer tests than the tree collects
- **THEN** every test metric and `total-coverage` is a gap
