## MODIFIED Requirements

### Requirement: A plan check holds the plan to the built tree

`skills/mf-converge/scripts/plan_check.py --change <id> --base <rev>` SHALL exit 1, printing one `plan: ` line per problem,
when: the command of a ticked sub-task's `Verify:`, run again as argv with no shell from the repository root, exits non-zero,
save a search whose `Verify:` says `prints nothing` or `` prints `0` ``, which passes on exit 1 printing nothing, or `0` alone
for `` prints `0` ``; that command exits 0 printing anything where its `Verify:` says it `prints nothing`, or printing other
than the number alone where it says it `` prints `<N>` `` or `` reports `<N>` ``; a
`- [ ] N.M` box stands unticked under a ticked `## Progress` phase; a name the diff from the merge base of `<rev>` and `HEAD`
removes — a Python `def` or `class` name, or an upper-case module-level name, that nothing outside `openspec/` names at
`HEAD`, or the base name of a file the diff deletes — is still named, as a word, on a line of `openspec/specs/` or of the
change directory outside `tasks.md`, `brief.md`, the planner's record of the brief, and `design.md`'s `## Tests` section, that line holding no word of removal and, in
`openspec/specs/<capability>/spec.md`, standing in no requirement the change's `specs/<capability>/spec.md` lists under
`## REMOVED Requirements`; a `def test_`
name under `tests/` at the merge base is gone at `HEAD` and `design.md`'s `## Tests` section does not name it; or a sub-task
marked `**CORPUS**` names a case `scripts/corpus.toml` does not hold. Without `--only` it SHALL NOT run again a `**HALT CHECK**`
sub-task's command; with or without it, it SHALL NOT run again a command of a `**HUMAN` phase, or a command one of whose words has
the file name `plan_check.py`, and SHALL run no command with a shell. It SHALL exit 0 printing `plan: clean` when none holds, and
2 when it cannot read `tasks.md`, the base or git, or when `--only` names a sub-task outside a `**HUMAN` phase whose `Verify:`
holds no command.

It SHALL read a `Verify:`'s spans as follows: a span whose word right before it is an output verb — `prints`, `exits` and the
like — is output, never a command, and so is each later span until a `then`, a `;`, the sentence's end or a `Verify:` label; a
`, and` or `, or` before a span that a verb follows opens a new command. No other word SHALL open output: a span with words
between an output verb and it, and no span between them, is a command. A command whose `Verify:` says it
`` exits `<N>` `` SHALL pass only on exit `<N>`, and on the output the `Verify:` says; the search that passes on exit 1 is the one
whose `Verify:` names no exit. It SHALL run each command without `VIRTUAL_ENV` in its environment, SHALL compare a command's stdout
alone with what the `Verify:` says, keeping its stderr apart, and SHALL show the first lines of both on a failure.
`skills/mf-cut-change/scripts/verify_check.py` SHALL read a `Verify:`'s commands through this script's parser, loaded
from it, and keep no parser of its own.

It SHALL judge in groups, and a group that fails SHALL print its lines and end the check before the next group starts, a group
whose only lines say `timed out` ending nothing, as such a line is no finding. The
**reads** group comes first: the unticked boxes, the removed names, the base's tests and the corpus cases, which run no command. The
**quick** group follows: every `Verify:` command that is no `pytest` run and no `make`, a `pytest` with `--collect-only` included, and the collection —
the command with `--collect-only -q` appended — of each `pytest` `Verify:` that says it exits 0 and no more, a collection that timed out printing
`timed out`, one that exits non-zero or finds no test printing `plan: <sub-task> — `<command>` collected no test`, and one that
exits 2 with its first lines of output. The **long** group is last: the `pytest` and `make`
commands, each a `pytest` the gate's green record vouches for left unrun. The commands of the quick group start before its
collections, and none of them waits behind a command of the long group. With `--only` the reads group is empty.

`--quick` SHALL judge the quick group alone, over the ticked sub-tasks as a plain check reads them, a `**HALT CHECK**` sub-task,
a `**HUMAN` phase and a command naming `plan_check.py` left out as there. It SHALL run no `pytest` test and no `make`, check no
box, name, test or corpus case, print `plan: clean` and exit 0 when no line is printed, and exit 2, naming both options, when
`--only` is given with it.

It SHALL run each distinct command once a check, whatever the number of sub-tasks that name it, and hold the one result to each
sub-task's own words. It SHALL run the commands of a group side by side, one slot for each core the machine has, and print the lines in
task order, then command order, whatever order they finish in: a `pytest` with `-n` takes every slot and runs alone, a `make`
runs one at a time, and every `pytest` starts with `-p no:cacheprovider` in its `PYTEST_ADDOPTS`. It SHALL start a command only
while the machine's 1-minute load is under its core count, and SHALL start one whatever the load when no command runs. A command
past its limit — the integer after `**Verify timeout:**` in the root `AGENTS.md`, in seconds and at most a day, else 600 — SHALL lose its whole
process group and print `plan: <sub-task> — `<command>` timed out`; ended by SIGTERM, the check SHALL end the
process group of each command then running. A `pytest` command — one whose argv starts `pytest`, `uv run pytest` or `python -m pytest` — whose `Verify:` says nothing of its
output beyond that it exits 0, and whose words after its pytest prefix are only quiet flags — `-q`, `-qq`, `-v`, `-vv`, `-x` or `-s` — `-n` or
`--numprocesses` with its value, `-k` with its value, and test paths and `::` nodes that exist, SHALL pass unrun when `gate_run.py` holds a
green record for the same tree and the same dry run of `make -n gate` and the command's own collection finds a test; one that says what it
prints, says it exits another code, names a `[` node or a path outside the repo's `testpaths`, or carries `-m`, `-c`, `--deselect` or any
other option still runs. On a settled tree the check SHALL keep each finished result — its exit, stdout and stderr — in
`.minions/plan-check/<tree>/`, named by the command, `HEAD` and every ref, and SHALL read it again on the same tree while
`HEAD` and every ref stand, whatever the command's words; a timed-out command SHALL be kept by no one, a result kept without its
stderr SHALL be read as none kept, and an unsettled tree
SHALL keep and read none. With
`--only <sub-task ids>` it SHALL run the `Verify:` commands of those sub-tasks alone, ticked or not, a `**HALT CHECK**` sub-task
it names included, with the other skips, print only their lines and check nothing else.

`conduct.py close` SHALL run it at the build's close, after the metrics and before `build.done`, its `--base` the sha `stacked-on` names while it stands and else the merge base of the default branch
and `HEAD`, and SHALL halt on any other exit than 0, writing no `build.done`. Converge's fixer SHALL run `--quick` in the foreground after
its check and before its commit, clearing each problem as a blocking card of the same pass, or setting it `wontfix` naming the
amend; converge's Step 7 SHALL run the whole check after `gate_check.py`, and on exit 1 SHALL send its lines to the fixer again before any
verify worker, counting no round, save a line that says a command timed out, which it SHALL send back to no one; a line the last fixer reported leaving, or one Step 7 already sent back, SHALL instead halt the
run `amend needed — plan check: <subjects>`, naming each line's sub-task, `path:line` or test name and never the
command it quotes. `skills/mf-rescue/SKILL.md` SHALL take that halt as a fix of the lines `plan_check.py` prints, in `tasks.md` and
`design.md`'s prose.

#### Scenario: A ticked check that no longer holds
- **WHEN** at the build's close a ticked sub-task's `Verify:` command exits 1
- **THEN** `plan_check.py` exits 1, naming the sub-task and the command, and the build halts with no `build.done`

#### Scenario: A ticked check that exits 0 with other output
- **WHEN** a ticked sub-task's `Verify:` says a search prints nothing and the search finds a match, or says `printf 1` prints
  `2`
- **THEN** `plan_check.py` exits 1, naming the sub-task and the command
- **AND WHEN** its `Verify:` says `printf 1` prints `1`, or says a `grep -c` that finds nothing prints `0`
- **THEN** that check halts nothing

#### Scenario: An exit the Verify: names
- **WHEN** a ticked `Verify:` says that `false` exits `1`
- **THEN** `plan_check.py` prints no line for it
- **AND WHEN** a ticked `Verify:` says that `true` exits `1`, or says that `false` exits nothing
- **THEN** `plan_check.py` exits 1, naming the sub-task and the command

#### Scenario: Spans after an output verb
- **WHEN** a ticked `Verify:` says that `printf 1` prints `1`, then `printf 2` prints `2`
- **THEN** both commands run
- **AND WHEN** it says that a search lists `a.py`, `b.py` and `c.py`
- **THEN** the search is the one command, and no file name is run

#### Scenario: Words between the verb and the span
- **WHEN** a ticked `Verify:` says that `printf 1` prints one integer, a space and `pyproject.toml`
- **THEN** `printf 1` and `pyproject.toml` are both commands, and `plan_check.py` reports the second
- **AND WHEN** it says that `printf 1` exits `0`, and `printf 2` prints `2`
- **THEN** both commands run
- **AND WHEN** it says that `printf 1` exits `0`, then the test that holds the guard, `printf 2`, exits `0`
- **THEN** both commands run

#### Scenario: A warning on stderr
- **WHEN** a ticked `Verify:` says a command prints `1`, and the command prints `1` on stdout and a warning on stderr
- **THEN** `plan_check.py` prints no line for it
- **AND WHEN** that command exits 1
- **THEN** the line shows its stdout and its stderr

#### Scenario: A command under a set VIRTUAL_ENV
- **WHEN** `VIRTUAL_ENV` is set in the environment of `plan_check.py`, and a ticked `Verify:` runs `printenv VIRTUAL_ENV`
- **THEN** the command prints nothing: it never saw the variable

#### Scenario: An unticked box under a finished phase
- **WHEN** `## Progress` ticks phase 2 and sub-task `2.3` stands unticked
- **THEN** `plan_check.py` exits 1, naming `2.3`

#### Scenario: A removed name still in the plan
- **WHEN** the diff removes `def _fence`, nothing outside `openspec/` names `_fence` at `HEAD`, and a `design.md` line names it
  with no word of removal
- **THEN** `plan_check.py` exits 1, naming that line
- **AND WHEN** the line says the change deletes `_fence`
- **THEN** that line halts nothing

#### Scenario: A removed name in a requirement the delta removes
- **WHEN** the diff removes `LIMIT`, and a line of `openspec/specs/cap/spec.md` names it with no word of removal
- **THEN** `plan_check.py` exits 1, naming that line
- **AND WHEN** the line stands in a requirement the change's `specs/cap/spec.md` lists under `## REMOVED Requirements`
- **THEN** that line halts nothing, and the same name in the next requirement, which the delta keeps, still exits 1

#### Scenario: A removed name in the brief's copy
- **WHEN** the diff removes `def _fence`, nothing outside `openspec/` names `_fence` at `HEAD`, and a line of the change's
  `brief.md` names it with no word of removal
- **THEN** `plan_check.py` prints no line for it
- **AND WHEN** a line of the change's `proposal.md` names it the same way
- **THEN** `plan_check.py` exits 1, naming that line

#### Scenario: A test the base had
- **WHEN** `def test_old` stands under `tests/` at the merge base and nowhere at `HEAD`
- **THEN** `plan_check.py` exits 1, naming `test_old`
- **AND WHEN** `design.md`'s `## Tests` section names `test_old`
- **THEN** it halts nothing

#### Scenario: A clean plan
- **WHEN** every ticked `Verify:` passes, every box under a ticked phase is ticked, and no removed name or base test is missing
- **THEN** `plan_check.py` exits 0 and prints `plan: clean`

#### Scenario: A fix that breaks a ticked check
- **WHEN** converge's fixer commits a fix and Step 7's `plan_check.py` exits 1
- **THEN** the conductor sends its lines to the fix station before any verify worker, and the round count stays
- **AND WHEN** the next Step 7's `plan_check.py` prints a line that fix pass was sent, naming sub-task `3.2`
- **THEN** converge halts `amend needed — plan check: 3.2`, and the rescue amends `tasks.md` or `design.md` to clear it

#### Scenario: A command named twice runs once
- **WHEN** sub-tasks `1.1` and `1.2` name the same command, `1.1` saying it prints `1` and `1.2` saying it prints nothing, and it prints `1`
- **THEN** the command runs once, and `plan_check.py` prints a line for `1.2` alone

#### Scenario: A bare pytest on a green gate
- **WHEN** a ticked `Verify:` says a `pytest` command exits 0, `gate_run.py` holds a green record for the same tree and the same dry run, and the command's collection finds a test
- **THEN** the command does not run, and `plan_check.py` prints no line for it
- **AND WHEN** the `Verify:` says the command prints `3`, or the tree or the dry run differs from the record's, or a test path lies outside the repo's `testpaths`
- **THEN** the command runs

#### Scenario: A collection that finds no test
- **WHEN** a ticked `Verify:` says a `pytest` command exits 0 and names a test file or node that does not exist, or selects no test with `-k`, whether or not a green record stands
- **THEN** its collection fails, `plan_check.py` prints `collected no test` for it, exits 1, and runs no `pytest`

#### Scenario: An option the green gate vouches
- **WHEN** a ticked `Verify:` says `uv run pytest tests/test_a.py tests/test_b.py -n auto -q -k test_one` exits 0, the record stands, and the collection finds a test
- **THEN** the command does not run, and `plan_check.py` prints no line for it
- **AND WHEN** the command carries `-m slow`, `-c other.ini`, `--deselect` or a `[` node
- **THEN** the command runs

#### Scenario: A cheap failure ends the check
- **WHEN** a ticked `git grep` `Verify:` exits 1 and a ticked `pytest` `Verify:` would run for minutes
- **THEN** `plan_check.py` prints the search's line, exits 1, and starts no `pytest`
- **AND WHEN** a box stands unticked under a ticked phase and a command also fails
- **THEN** only the box's line prints

#### Scenario: A quick check
- **WHEN** `plan_check.py --quick` runs over a ticked `git grep` that exits 1 and a ticked `pytest` `Verify:` that says it exits 0
- **THEN** it prints the search's line and exits 1, collects the `pytest` command and runs no test, and checks no box
- **AND WHEN** every command passes
- **THEN** it prints `plan: clean` and exits 0
- **AND WHEN** `--only` is given with `--quick`
- **THEN** it exits 2, naming both

#### Scenario: A result kept by tree
- **WHEN** `plan_check.py` runs a command on a settled tree and runs again on the same tree
- **THEN** the second check reads the kept result and does not run the command
- **AND WHEN** the tree is unsettled, or the command is another, or `HEAD` is another commit
- **THEN** the command runs
- **AND WHEN** another branch moves while `HEAD` and the tree stand, and the command reads it through a shell or a script it
  names, as `sh -c 'git diff --quiet other HEAD'` does
- **THEN** the command runs, and its new exit is judged

#### Scenario: Commands run side by side
- **WHEN** two commands each wait for a file the other writes, and a third fails after the first
- **THEN** both finish, and the failure lines print in task order, whatever order the commands finished in
- **AND** a `pytest` with `-n` starts only when no other command runs, and a `make` starts only when no other `make` runs

#### Scenario: A load over the cores
- **WHEN** the 1-minute load is over the core count and a command runs
- **THEN** the next command waits
- **AND WHEN** the load is over the core count and no command runs
- **THEN** the next command starts

#### Scenario: A limit the repository sets
- **WHEN** the root `AGENTS.md` holds `**Verify timeout:** 1800`
- **THEN** a command is ended at 1800 s
- **AND WHEN** no such line stands, or it holds `-30`
- **THEN** a command is ended at 600 s
- **AND WHEN** it holds `3000000`
- **THEN** a command is ended at a day

#### Scenario: A timed-out command's group
- **WHEN** a command starts a child, outlives its limit, and `plan_check.py` kills it
- **THEN** the child is gone too, and the line says the command timed out

#### Scenario: Only the named sub-tasks
- **WHEN** `plan_check.py --only 1.1 2.3` runs and `1.1` is unticked and `2.3` is a `**HALT CHECK**`
- **THEN** it runs the commands of `1.1` and of `2.3`, and prints a `plan: ` line for each only if it fails
- **AND WHEN** a plain check names `2.3` in no `--only`
- **THEN** the command of `2.3` does not run
- **AND WHEN** `--only 1.6` names a sub-task whose `Verify:` holds no backticked command
- **THEN** it exits 2, naming `1.6`

#### Scenario: A test file named for the script
- **WHEN** a ticked `Verify:` runs `pytest tests/test_plan_check.py`
- **THEN** the command runs, as only a command with a word of the file name `plan_check.py` is skipped

#### Scenario: A stacked close
- **WHEN** the build's close runs while `stacked-on` names a commit
- **THEN** the plan check's `--base` is that sha, and a test the dependency deleted is no test gone since the base

### Requirement: A settled brief is queued for a cut

`conduct.py cut <slug> <bump> brief=<path> [after=<id>[,<id>]] [beside=<id>[,<id>]] --executor claude|codex [--model <m>]
[--effort <e>]`, run
in the primary, SHALL take the next free change number under the repository's queue lock: one above every id under
`openspec/changes/` and `openspec/changes/archive/` on the default branch, every branch named by a change id and its committed
change directories, every reservation in `.minions/cuts/` and every queued cut. It SHALL write the reservation
`.minions/cuts/<id>` and keep the cut's bump, brief path, `after` ids, any `beside` ids, executor, model and effort in the
queue in the home folder, where no worker writes, with the package and constraint of each row of the brief's
`## Dependencies` whose item is `<slug>`, then hand the cut to the live run, or, with none live, start a run detached and
wait, under the lock, until that run holds its claim or has ended. Its line SHALL name the cap when `ship.toml` sets one. A brief with no `## Dependencies` approves no package. A
queue entry with no `beside` SHALL read as one naming none, and `after=none` or `beside=none`, the word a brief's head writes for none,
as the argument left out. A slug that is not lowercase words joined by `-`, a bump other
than `minor` or `patch`, a brief that is no file, a brief whose `## Dependencies` is neither `None.` nor a table of item,
package, constraint and why, an `after` id that names no open version or queued cut, a `beside` id that is no change id, or
an argument after the brief that is neither `after=` nor `beside=`, or names either twice, SHALL exit 2 and reserve nothing;
so SHALL a run that cannot start, its precondition named. Queuing a cut SHALL be the person's yes to cut,
run, merge and push that version, and to the packages its rows name. A run SHALL take the queue lock before it removes its
claim, and then start the next run when a rejoin request or a queued cut it never read stands, a cut that only waits for room
under the cap excepted.

#### Scenario: Two cuts at once with no run live
- **WHEN** two `conduct.py cut` calls run at once and no run is live
- **THEN** they reserve two different numbers, and exactly one run starts

#### Scenario: A cut while a run is live
- **WHEN** `conduct.py cut` runs while a run is live
- **THEN** it reserves the next number, starts no run, and prints that the live run takes it

#### Scenario: A cut as a run ends
- **WHEN** a cut is queued after a run's last poll and before it removes its claim
- **THEN** the run's close starts the next run, which takes it
- **AND WHEN** the run read every queued cut and no request stands
- **THEN** its close starts no run

#### Scenario: A brief that is no file
- **WHEN** `brief=` names no file
- **THEN** `conduct.py cut` exits 2, naming it, and reserves nothing

#### Scenario: A brief's packages
- **WHEN** the brief's `## Dependencies` holds rows for the queued slug and for another item
- **THEN** the queue entry holds the package and constraint of the slug's rows alone
- **AND WHEN** the section is prose, neither `None.` nor a table
- **THEN** `conduct.py cut` exits 2, naming the section, and reserves nothing

#### Scenario: A cut beside another
- **WHEN** `conduct.py cut <slug> minor brief=<path> beside=<id>` runs, `<id>` a change id
- **THEN** the queue entry holds `<id>` as its `beside` ids
- **AND WHEN** a `beside` id is no change id, or the argument after the brief opens neither `after=` nor `beside=`
- **THEN** `conduct.py cut` exits 2, naming it, and reserves nothing

#### Scenario: A cut after none
- **WHEN** `conduct.py cut <slug> minor brief=<path> after=none beside=none` runs
- **THEN** the queue entry holds no `after` id and no `beside` id, as if neither argument were given
- **AND WHEN** `after=none,<id>` or `beside=none,<id>` is given
- **THEN** `conduct.py cut` exits 2, naming the word `none`, and reserves nothing

### Requirement: A Verify: is one plain command and counts honestly

The input contract SHALL hold `I19`: a `Verify:` is one plain command — no `$(…)`, no shell variable, no loop, no `cd`, no
`make gate` — and an exact count only when the count is the point. The build's close runs the gate, and a gate takes longer than
the plan check's limit of a command. `skills/mf-cut-change/scripts/verify_check.py` SHALL exit 1 on a check that breaks
the shape, runs `make gate` as a command or as the word `gate` among the words of a `make` command, or passes a search an option outside its fixed list or a path outside the repository, 0 printing each search's matches
as `path:line`, and 2 on a
`Verify:` it cannot parse, a `git grep` git refuses, or a `grep` whose paths it cannot judge because `HEAD`'s tree holds a link out of
it, naming the sub-task. A `git grep`'s paths SHALL be judged without exporting the tree.

It SHALL also refuse, naming the sub-task, a count stated on any search but `grep -c` or `grep --count` over one file operand with
no `-r` or `-R`, `-L` and `--files-without-match` among the options, and, in a sub-task that is no `**HALT CHECK**`, a word
other than a search pattern shaped `<path>:<digits>` or `<path>:<digits>-<digits>`, a search pattern of three or more plain
words, and a range `<default>..HEAD` or `<default>...HEAD`, `origin/` allowed before the default branch and `HEAD` left out, a
search pattern being no range. The one absence form is a `git grep -c`
printing nothing.

It SHALL refuse too, naming the sub-task and the span, a `Verify:` in which two commands of the plan
check's parse stand in one clause with an output verb between them — no `then`, `;`, sentence end or `Verify:` label, and no
`, and` or `, or` before a span an output verb follows, between the earlier command and the later one; an `e.g.` or an `i.e.`
SHALL end no output. It SHALL read a `**HUMAN` phase's `Verify:` as any other's.

#### Scenario: A loop in a check
- **WHEN** a `Verify:` reads `for i in $(seq 20); do … done`
- **THEN** `verify_check.py` exits 1, naming the sub-task

#### Scenario: A check that runs the gate
- **WHEN** a `Verify:` runs `make gate`, or `make -j4 gate`, or `grep -n x a.md; make gate`
- **THEN** `verify_check.py` exits 1, naming the sub-task and `make gate`
- **AND WHEN** a `Verify:` runs `make "gate"`
- **THEN** `verify_check.py` exits 1, as for `make gate`
- **AND WHEN** a `Verify:` runs `make check`, or greps the word `gate`, or runs `make -n gate`, a dry run
- **THEN** it halts nothing for the gate

#### Scenario: A search with a stray match
- **WHEN** a `Verify:` greps a pattern a line the design never names already matches
- **THEN** `verify_check.py` prints that line as `path:line`, and the cut accounts for it before its commit

#### Scenario: A tree that tracks a link out of it
- **WHEN** the repository tracks `link -> /usr/share`, and one `Verify:` is a `git grep` with a path and another a `grep`
- **THEN** the `git grep` check exits 0 printing its match, and the `grep` check exits 2 naming its sub-task and the link

#### Scenario: A count off its one form
- **WHEN** a `Verify:` says `git grep -c x -- a.md` prints `1`, or `grep -c x a.md b.md` prints `1`, or `grep -n x a.md` prints `1`
- **THEN** `verify_check.py` exits 1, naming the sub-task
- **AND WHEN** a `Verify:` says `grep -c x a.md` or `grep --count x a.md` prints `1`, or `git grep -c x -- a.md` prints nothing
- **THEN** it halts nothing

#### Scenario: A command after an output verb
- **WHEN** a `Verify:` says that `printf 1` prints one integer, a space and `pyproject.toml`, or prints a line of `a.md`
- **THEN** `verify_check.py` exits 1, naming the sub-task and the span
- **AND WHEN** a `Verify:` says that `printf 1` exits `0`, and `printf 2` prints `2`, or that `printf 1` prints `1`, then
  `printf 2` exits `0`, or that `printf 1` and `printf 2` exit 0
- **THEN** it halts nothing

#### Scenario: An Oxford comma or an e.g. before a command
- **WHEN** a `Verify:` says that `printf 1` prints one integer, a space, and `pyproject.toml`, or prints one integer, e.g. `3`
- **THEN** `verify_check.py` exits 1, naming the sub-task and the span

#### Scenario: A search for a range's text
- **WHEN** a `Verify:` runs `git grep -n origin/main... -- docs/`
- **THEN** `verify_check.py` halts nothing for a range: the pattern is no range

#### Scenario: An option that hides the path
- **WHEN** a `Verify:` runs `grep -L x a.md` or `git grep --files-without-match x`
- **THEN** `verify_check.py` exits 1, naming the sub-task

#### Scenario: A form of a plain check
- **WHEN** a plain `Verify:` runs `git diff main..HEAD -- a.md`, or names `a.py:12-20`, or greps `three plain words`
- **THEN** `verify_check.py` exits 1, naming the sub-task
- **AND WHEN** the sub-task is a `**HALT CHECK**`
- **THEN** it halts nothing for these forms

### Requirement: Row V9 reads the token after exits

The cut's check, `cut_check.py`, SHALL halt in its row `V9` each sub-task whose `Verify:` holds the word `exits` outside a code span with anything but a code span of whole digits right after it, a `**HALT CHECK**` sub-task included, naming the sub-task. It SHALL read no `exits` outside a `Verify:` line.

#### Scenario: An unquoted exit
- **WHEN** a sub-task's `Verify:` reads `` `make check` exits 5 ``
- **THEN** `cut_check.py` prints the failed row `V9` naming the sub-task, and exits 1

#### Scenario: A quoted exit
- **WHEN** a sub-task's `Verify:` reads `` `make check` exits `5` ``
- **THEN** the row holds

#### Scenario: The word in a task's prose
- **WHEN** a sub-task's text before its `Verify:` holds the word `exits` and no code span after it
- **THEN** the row holds

### Requirement: The plan station writes the brief after every round

`mf-plan` SHALL require `brief=<path>` and SHALL write the brief there after every round, with the sections: a title
naming the version, its form, its depth (`light` or `hard`) and the date; one bold line; an `At <sha>, <YYYY-MM-DD>.` line naming
the commit the newest round read; `## Facts`, each with
`path:line` at a named commit; `## Decisions`, one row per settled question; in a hard brief, `## Dependencies`, `None.` or
one row per package the person approved, naming the `## For the cut` item's slug, the package, its version constraint and
why; `## Phases`, in a hard brief one line a phase, written `<n>`, two spaces, its title, ` · ` and its rating, as
`1  the plan check skips the brief · moderate`, which `mflib.brief.phases` reads and a one-space form does not; `## Not in this`;
`## Open`, the frontier still to ask; and `## For the cut`, filled when the frontier is empty. A hard brief's `## For the cut`
SHALL name, per change in cut order, its slug, bump, `after`, any `beside` ids, `debt:` ids, `decide: recommended` when the
person delegates a cut's doubts, its Acceptance as commands, and a model and effort for the build, converge, release and the
cut station, from the models the session offers. A hard brief SHALL end
on a settled table the person confirmed, with `## Open` removed. `from=<brief>` SHALL continue a brief. The station
SHALL NOT write the brief's path into the target.

#### Scenario: A thread ends mid-grilling
- **WHEN** a session ends after some rounds
- **THEN** the brief holds every settled decision and the open frontier
- **AND** a new session with `from=` continues from it

#### Scenario: No brief path
- **WHEN** `mf-plan` is started without `brief=`
- **THEN** it halts and asks for the path

#### Scenario: A hard brief's phase lines
- **WHEN** a hard brief's `## Phases` holds a line `1  the plan check skips the brief · moderate`
- **THEN** the scaffold reads it as phase 1 with its rating
- **AND WHEN** the line is `1 the plan check skips the brief · moderate`, one space after the number
- **THEN** the scaffold reads no phase from it, and the template in `skills/mf-plan/SKILL.md` shows the two-space form

#### Scenario: A hard close names the models
- **WHEN** a hard close fills `## For the cut`
- **THEN** each change's item names a model and effort for the build, converge, release and the cut station

#### Scenario: A hard brief names its packages
- **WHEN** the person approved a package in a round of a hard plan
- **THEN** the brief's `## Dependencies` holds its row: the item's slug, the package, its constraint and why
- **AND WHEN** the version adds no package
- **THEN** `## Dependencies` reads `None.`

