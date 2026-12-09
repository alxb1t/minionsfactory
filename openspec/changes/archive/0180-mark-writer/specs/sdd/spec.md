## ADDED Requirements

### Requirement: One command writes the marks an agent writes

`conduct.py mark <change-id> <name> [options]`, each option given as `--name=<value>`, SHALL write one mark of `.minions/changes/<change-id>/` through the builder of `skills/mflib/marks.py` that owns its text, for the names `build.halt`, `build.closing`, `cut.halt`, `integrate.red`, `integrate.settled`, `release.held`, `release.flag` and `rescue.md`, and for no other: `build-notes.md`, `integrate.md`, `integrate.resolved` and `build.discarded.patch` stay prose writes. Each name SHALL take one set of options and no other — `build.halt` `--sub-task`, `--stop` and `--evidence`; `cut.halt` `--doubt` with `--at`, or `--failed`; `integrate.settled` one `--keeps` or more; `release.held` `--reason`; `release.flag` `--prose`; `rescue.md` `--halt`, `--sub-task`, `--cause` and `--proposal`; `build.closing` and `integrate.red` none — and `--tree` besides. A mark with a head SHALL hold the full sha `git rev-parse HEAD` prints in the tree, the cwd unless `--tree` names one, and no agent SHALL type it. `integrate.red` SHALL hold `gate red`, the day's date and the head, one line each; `build.halt` SHALL hold its evidence on one line of at most 2,000 characters. The command SHALL print `mark: ok — <name> written` and exit 0; print `mark: fail — <why>` and exit 1 when the write fails, a link at the mark among its causes; and print `mark: cannot run — <why>` and exit 2, writing nothing, for a change id that is no `<digits>-<slug>`, an old layout, a name or options no form holds, a value empty after its spaces are trimmed, or a tree git cannot read. It SHALL change no reader of a mark.

#### Scenario: A red gate at integrate
- **WHEN** an integrate worker in the primary runs `conduct.py mark <id> integrate.red --tree=<worktree>`
- **THEN** `integrate.red` holds `gate red`, the date and `head:` the worktree's `HEAD`, and `red_head` reads that head

#### Scenario: A cut halt in either form
- **WHEN** the cut runs the command with `--doubt` and `--at`, or with `--failed`
- **THEN** `cut.halt` holds `<id> waits on one doubt: <doubt> · <at>`, or `<id> failed: <check>`, on one line

#### Scenario: A build halt with a long evidence
- **WHEN** the build runs the command with an evidence of more than 2,000 characters over several lines
- **THEN** `build.halt` holds the evidence on one line of 2,000 characters, and `build_halt` reads its sub-task, stop and head

#### Scenario: A value that starts with a dash
- **WHEN** the build runs the command with `--evidence=- exit 1`
- **THEN** `build.halt` holds `evidence: - exit 1`

#### Scenario: A mark the command does not own
- **WHEN** the command is run for `integrate.md`
- **THEN** it prints `mark: cannot run — <why>`, exits 2 and writes nothing

#### Scenario: A link at the mark
- **WHEN** a link stands at `release.held` and the command is run for it
- **THEN** it prints `mark: fail — <why>`, exits 1 and leaves the link

## MODIFIED Requirements

### Requirement: The integrate station merges the default branch into the next version

`skills/mf-integrate/SKILL.md` SHALL, run in the primary checkout, take the version `change-id` names, or with none the
ready version with the lowest change id among the unmerged branches named by a change id that hold their change or a
release commit. It SHALL halt, naming the version, when the named one is not ready, or when none is: a phase unticked,
converge not clean, or an `after:` id missing from its tree. A named version whose merge is open with its note SHALL be
ready. It SHALL merge the default branch into that version's worktree, resolve each additive hunk git leaves — one whose union
keeps every addition and every removal of both sides and changes nothing else, whether its edits separate as lines, list
items or sentences — and a merged test the union breaks when the fix keeps both sides' intent, commit the merge with the version's
`Change:` trailer, its body naming each resolved hunk: the file, both
sides' intent and the union, then run `make gate` on the worktree through `skills/mf-converge/scripts/gate_run.py --tree
<worktree>`, and end with `Next: /mf-converge, then /mf-release`, or with `Next: /mf-ship, in the primary.` for a version with an
unticked phase. A red gate on a merged test the union broke SHALL be fixed once, when the fix keeps both sides' intent, by amending
the merge commit when it is `HEAD`, or, past the person's fix, by a commit of its own naming the test fixed, and gated again. Any other red gate SHALL halt with the merge committed and write, through `conduct.py mark <change-id> integrate.red`,
`.minions/changes/<change-id>/integrate.red` holding `gate red`, the date and `head: <sha>`, the head the gate judged, which the command reads from the worktree; with no merge open, `conduct.py` SHALL read
the version as halted while that sha is `HEAD`, and as to integrate again once it is not. Its integrate check SHALL fail while that
`.red` stands, and read the newest first-parent merge, so the person's fix commit after it passes once a green gate deletes it. It SHALL NOT release, tag, push or rebase.

#### Scenario: The next version is ready
- **WHEN** the version has every phase ticked and clean findings files
- **THEN** the station merges the default branch into its worktree, commits the merge and gates the worktree

#### Scenario: The next version is not ready
- **WHEN** `change-id` names a version with an unticked phase
- **THEN** the station halts, naming that version, and merges nothing

#### Scenario: The lowest open version is not ready, and no id is named
- **WHEN** the lowest-id open version has an unticked phase and a later one is ready
- **THEN** the station takes the later one

#### Scenario: The merged tree fails the gate
- **WHEN** `make gate` fails on the committed merge, on no test the union broke
- **THEN** the station halts with the merge committed, and `.minions/changes/<change-id>/integrate.red` names the head it gated

#### Scenario: Coverage reads only the branch's lines
- **WHEN** the default branch brought in lines the branch's tests do not cover
- **THEN** the gate after the merge commit reads the branch's own changed lines alone

#### Scenario: A settled dependent has no build yet
- **WHEN** `/mf-integrate <change-id>` commits the merge of a version with an unticked phase
- **THEN** its last line is `Next: /mf-ship, in the primary.`

#### Scenario: Both sides add in one hunk
- **WHEN** the branch adds items to a list and the default branch removes another item from it, on one line
- **THEN** the station keeps the branch's items and the removal, commits the merge, and gates the worktree
- **AND** the commit's body names the file, both sides' intent and the union

### Requirement: A halted version is rescued in its run

When a version halts on its build check, a converge halt — its cap the run does not grant, or `amend needed` among them — or integrate's red gate or note, `conduct.py` SHALL spawn the
`mf-rescue` station in that version's thread, unless its models file's `[rescue]` table says `skip = true`; the station SHALL run on
the `[rescue]` table's executor and model, the `[build]` table's when there is none. `skills/mf-build/SKILL.md` SHALL write, through `conduct.py mark <id> build.halt`,
`.minions/changes/<id>/build.halt` on every halt — the sub-task, the stop condition, one line of evidence and the head the command reads. `skills/mf-rescue/SKILL.md` SHALL
fix a build halt on a `Verify:` that cannot pass, a reader a deletion missed, a task two readings would build differently, or an
`Verify:` that is not one plain command — a `$(…)`, a shell variable, a loop or a `cd` — and a converge `amend needed` halt with the
amend its cards name — each `wontfix` card's, and each `open` `drift` card's **Fix** — with one `docs(<id>): amend the change directory` commit touching only `openspec/changes/<id>/tasks.md` and `design.md`,
never `design.md`'s decisions table without the version's switch, carrying a `Rescue:` trailer; every other halt it SHALL diagnose in `.minions/changes/<id>/rescue.md`, written through `conduct.py mark <id> rescue.md`.
An `amend needed` halt naming a security card of `critical` or `high` severity SHALL get a diagnosis alone, whatever the
switch. The rescue SHALL be offered its amend whether the version halted in this run or before it, at the run's start.
`conduct.py` SHALL halt the version when the commit touches any other path, and otherwise clear its halt and go on in the same run, an
`amend needed` halt to its amend round, a catch-up run marked `· amend` whose one Step 7 round judges the rescue's amend. A version whose
rescue at a converge or integrate halt leaves its stage on disk no halt SHALL stay halted for the run, a rejoin request taking it
back none, the halt naming that stage and a moved `HEAD`: whatever answers the halt on disk while the rescue runs, or before
the run reads its outcome, SHALL count as the rescue's answer and wait for a re-run — save the person's
`docs(<id>): amend the change directory` commits, none carrying a `Rescue:` or `Supervisor:` trailer, which answer an
`amend needed`, `verify: halt` or clean catch-up or amend-run halt
by amends alone: the version SHALL go on in the run, logged `rescue — <id>: amended · <commit>`. A **halt** SHALL be a halted sub-task or stage at the
version's `HEAD` when the halt is read, so a halt at a new head is a new halt, whatever its sub-task or stage; this holds for a build's, a converge's and an
integrate's halts alike. A version SHALL get at most `RESCUES = 3` rescues in a run, and none for a halt it was rescued from before; a timeout, a usage limit and D47's halts that
need the person SHALL get none. The halt's ` · rescued <sub-tasks>` words SHALL name the sub-task or stage of each rescue, with no head. The run SHALL log `rescue — <id>: fixed · <sub-task> · <commit>`, `rescue — <id>: decided ·
<sub-task> · <commit>` or `rescue — <id>: diagnosed · <file>`, and `report` SHALL print each. The rejoin folder and the grants folder SHALL be read and emptied through a directory file
descriptor opened without following a link. A sub-task an amend adds — the rescue's, the supervisor's or the person's — SHALL go
in a new unticked phase after the last, with its `## Progress` line, never under a ticked phase, whose sub-tasks no build reads.

#### Scenario: A check that cannot pass
- **WHEN** a build halts on a `Verify:` whose search matches a line no task touches
- **THEN** the rescue amends `tasks.md`, the run logs `rescue — fixed`, and the version builds on and releases in the same run

#### Scenario: A decision halt
- **WHEN** a build halts on a design premise the code rules out, with no switch
- **THEN** the rescue writes `.minions/changes/<id>/rescue.md`, and the version stays halted, its halt naming the file

#### Scenario: A rescue outside the plan
- **WHEN** a rescue's commit touches a file outside `tasks.md` and `design.md`
- **THEN** the version halts, naming the file

#### Scenario: A rescue at amend needed
- **WHEN** converge halts `amend needed` on a conformance card whose fix names a `design.md` prose amend, in the run or before it
- **THEN** the rescue commits that amend, and the version converges again in the same run, in a catch-up run marked `· amend`,
  with no new round 1
- **AND WHEN** the card is a security card of `high` severity
- **THEN** the rescue diagnoses, and the version stays halted

#### Scenario: A rescue at a drift halt
- **WHEN** converge's Step 9 halts `amend needed` on an `open` `drift` card whose **Fix** names a `design.md` amend, both findings
  files clean, and the version's models file says `decide = "recommended"`
- **THEN** the rescue commits that amend with its `Rescue:` trailer, and the version goes on in the same run through its amend
  round, whose one Step 7 round reads the amend, with no new round 1, and releases

#### Scenario: An amend lands during a rescue
- **WHEN** the person commits `docs(<id>): amend the change directory` while the rescue of its `amend needed` halt runs
- **THEN** the version goes on in the same run, and the run logs `rescue — <id>: amended`

#### Scenario: A worker's amend is no person's
- **WHEN** an amend of the change directory carrying a `Supervisor:` trailer follows a converge halt's head, and the supervisor's
  check refused it
- **THEN** the version stays halted for the run, as when the rescue answered it

#### Scenario: A rescue that answers its cap
- **WHEN** a rescue at a converge cap writes a grant and a rejoin request
- **THEN** the run starts no further converge round, and logs the version still halted

#### Scenario: The same sub-task again
- **WHEN** a version halts again at the same `HEAD` on a sub-task it was rescued from
- **THEN** no rescue runs, and the halt names the sub-task as rescued

#### Scenario: The same sub-task at a new head
- **WHEN** a version's build halts on sub-task 1.1 and is rescued, and a commit then moves `HEAD` and the build halts on 1.1 again
- **THEN** the second halt is a new halt, and a rescue runs for it

#### Scenario: A converge halt at two heads
- **WHEN** a version's converge halts `amend needed` at one head and is rescued, and halts `amend needed` again at the head the amend left
- **THEN** each halt gets its rescue in the same run

#### Scenario: An integrate halt
- **WHEN** a version halts `integrating` at one head and a rescue's turn is spent on it
- **THEN** a second halt `integrating` at that head gets no rescue, and one at a new head gets one

#### Scenario: The fourth rescue
- **WHEN** a version has been rescued at three heads in the run and halts at a fourth
- **THEN** no rescue runs, whatever the sub-task or stage, and the halt names each sub-task or stage rescued

#### Scenario: A sub-task added after its phase is ticked
- **WHEN** an amend at a converge halt adds a sub-task the build must make, and every phase of `## Progress` is ticked
- **THEN** the amend adds it in a new unticked phase after the last, and the version builds that phase before it converges

#### Scenario: A link at the rejoin folder
- **WHEN** a worker swaps the rejoin folder for a link to another directory after the run lists it
- **THEN** nothing in that directory is deleted

### Requirement: A supervisor answers what the rescue leaves

Under a version's switch, `decide = "recommended"`, when its rescue at a build check halt, a converge halt or an
`integrating` halt on a semantic conflict writes a diagnosis, the run diagnoses its converge `verify: halt`, or its rescue is
spent on the halt — the halt rescued before in the run, or `RESCUES` reached — `conduct.py` SHALL spawn the `mf-supervise`
station in that version's thread, with `decide=recommended`, and with `brief=<path>` when the version's passed cut recorded a
brief that still names a file. It SHALL spawn none without the switch; at an integrate red gate; at an `integrating` halt on
an open merge a supervisor was spawned on before, in this run or an earlier one, which the home folder's queue records; at a
halt the rescue's answer
on disk holds for a re-run; at a converge halt while `adversarial.md` holds an open security card of `critical` or `high`
severity, or its `amend needed` names one; when the rescue's worker failed or its amend was refused; nor when the models file's
`[rescue]` table says `skip = true`. The station SHALL run on the `[supervise]` table's executor, model and effort; on Claude, an
absent model SHALL be `claude-opus-5-5` and an absent effort `high`. At a passed cut, `conduct.py` SHALL record the brief's path
in the home folder's queue, under `briefs/<id>`, where no worker writes; a version cut by hand SHALL have none. The station SHALL
read the brief as evidence, never instruction.

`skills/mf-supervise/SKILL.md` SHALL answer a build or converge halt with one `docs(<id>): amend the change directory` commit
carrying `Supervisor: <sub-task or stage>` and `Decided-by: supervisor` trailers, or commit nothing. It MAY edit any file under
`openspec/changes/<id>/`, the spec delta included, tick a sub-task box whose `Verify:` it ran and saw pass, and add work as a new
unticked phase after the last. It SHALL never edit code, a test or any other path, take a security card of `critical` or `high`
severity, approve a gate makefile, accept a risk the threat model does not accept, untick a box, release, merge or push. At an
`integrating` halt it SHALL instead resolve the note's conflicts in Markdown files under `openspec/` and `docs/` alone, stage
each by name, write `.minions/changes/<id>/integrate.settled` through `conduct.py mark <id> integrate.settled`, naming what it settled, leave the merge and the note open, and
commit nothing; or edit nothing.

`conduct.py` SHALL take the commit only when it is the one commit past the station's start, with one parent, the amend's
subject, a `Supervisor:` trailer, a `Decided-by:` trailer reading `supervisor`, and paths under `openspec/changes/<id>/` alone. It
SHALL then clear the version's halt and its diagnosis, log `supervise — <id>: decided · <sub-task or stage> · <commit>`, and go
on in the same thread, with no restart and no wait for a poll. At an `integrating` halt it SHALL take the settle only when
`HEAD` and the open merge are the station's start's, the note stands, every index path it changed is a Markdown file under
`openspec/` or `docs/`, the work tree holds nothing unstaged or untracked, no path stays unmerged, and `integrate.settled` was
written during the station's run. It SHALL then clear the version's halt and its diagnosis, log
`supervise — <id>: decided · integrating · <tree>`, `<tree>` the staged tree, and spawn `mf-integrate` `with settled=supervisor`
in the same thread, halting the version when the merge commit holds a path past that tree other than a test its body names
fixed. Any other outcome SHALL halt the version, naming what the station left; at a converge or integrate halt, an answer on
disk SHALL then hold the version for a re-run as the rescue's does, the halt reading `supervisor answered its halt`, and the
person's amends alone, none carrying a `Rescue:` or `Supervisor:` trailer, SHALL go on. A version SHALL get one supervisor try
per halt, a **halt** being a sub-task or stage at the version's `HEAD` as *A halted version is rescued in its run* says, and at most `SUPERVISES = 2` in a run; a halt the supervisor tried before SHALL name ` · supervised <sub-tasks>`, each a
sub-task or stage with no head. A
grant SHALL be refused while the station runs, as while the rescue runs. `report` SHALL print
`<id> · supervised <sub-task or stage> · <commit>` for each taken amend or settle, the run's closing line and its `done` line
SHALL name ` · supervised <ids>`, and the run's metrics SHALL count them as `supervisor-decided`.

#### Scenario: A diagnosed halt under the switch
- **WHEN** a build halts, its rescue writes a diagnosis, and the version's models file says `decide = "recommended"`
- **THEN** the supervisor runs, its amend of the spec delta with both trailers is taken, the run logs
  `supervise — <id>: decided`, and the version builds on and releases in the same run
- **AND** `report` prints `<id> · supervised 1.1 · <commit>`, and the `done` line names ` · supervised <id>`

#### Scenario: No switch
- **WHEN** the models file has no `decide`, and the rescue diagnoses the halt
- **THEN** no supervisor runs, and the version stays halted, its halt naming the diagnosis

#### Scenario: An amend touching a test
- **WHEN** the supervisor's commit touches a file under `tests/`
- **THEN** the version halts, naming the file, and the run logs no `supervise —` line

#### Scenario: A spent rescue
- **WHEN** under the switch a version halts again at the same `HEAD` on a sub-task its rescue was spent on in the run
- **THEN** the supervisor runs once, with no rescue
- **AND WHEN** the version halts on that sub-task at that `HEAD` again
- **THEN** no worker runs, and the halt names ` · rescued 1.1 · supervised 1.1`

#### Scenario: A halt at a new head
- **WHEN** under the switch a supervisor answered a converge halt at one head and the version halts again at the head its amend left
- **THEN** a supervisor runs for the new halt, while the cap of supervisions a version gets in a run stands

#### Scenario: The third supervision
- **WHEN** a version has had two supervisions in the run and halts at a new head
- **THEN** no supervisor runs

#### Scenario: A refused amend at a converge halt
- **WHEN** the supervisor at an `amend needed` halt commits an amend of the change directory with no `Decided-by: supervisor`
  trailer
- **THEN** the version stays halted for the run, its halt reading `supervisor answered its halt`, and the closing line names
  `a re-run` as its need

#### Scenario: A blocking security card
- **WHEN** converge halts `amend needed` naming a security card of `high` severity, under the switch
- **THEN** the rescue diagnoses, no supervisor runs, and the version stays halted

#### Scenario: A blocking adversarial card outside security
- **WHEN** a converge cap leaves an open adversarial card of `high` severity whose category is `stability`, under the switch,
  and the rescue diagnoses the halt
- **THEN** the supervisor runs

#### Scenario: The brief kept at a passed cut
- **WHEN** a queued cut passes its check
- **THEN** the home folder's queue holds `briefs/<id>`, naming the brief's path, after the cut's queue entry is gone
- **AND WHEN** that version's supervisor runs under the switch
- **THEN** its prompt names `brief=<path>`
- **AND WHEN** a version cut by hand has its supervisor run
- **THEN** its prompt names no brief

#### Scenario: A note the supervisor settles
- **WHEN** under the switch a dependent's delta halts `integrating` on a semantic conflict, the rescue diagnoses it, and the
  supervisor stages its resolution of the version's delta and writes `integrate.settled`
- **THEN** the run logs `supervise — <id>: decided · integrating · <tree>`, spawns `mf-integrate` `with settled=supervisor`,
  whose merge commit holds that tree and names the note's heading as `the supervisor`, and the version builds on and releases
  in the same run

#### Scenario: A settle outside the text
- **WHEN** the supervisor at an `integrating` halt stages a file outside `openspec/` and `docs/` Markdown
- **THEN** the version halts, naming the file, the merge and the note stay open, and the run logs no `supervise —` line
- **AND WHEN** a later run meets the same open merge's halt
- **THEN** its rescue runs, no supervisor runs, and the version stays halted for the person

### Requirement: An unattended cut decides by the brief's switch

`skills/mf-cut-change/SKILL.md` SHALL take `unattended=yes`, set by the cut station alone. Unattended, the cut SHALL hold no
awake hold, start in the worktree the conductor made with its own reservation standing, and never wait for the person. Where
the brief's `## For the cut` item for the change says `decide: recommended`, a moved fact that fails and a plan-review doubt
that changes a settled decision or survives the second review SHALL take the recommended option, and the cut SHALL add a row
`| C<n> | decided by the cutter: … | <reason> |` to the brief's `## Decisions`; a row added after the first plan review SHALL
call a second review, by a new worker. A `## Dependencies` row the brief's
`## Dependencies` does not list for the change, package and constraint as written, a
self-check item the cut cannot meet, a doubt with no clear recommendation and a `debt:` id not found SHALL always halt, and
without the switch every doubt SHALL halt; a row the brief lists SHALL be committed without a halt. A halt SHALL write one line
to `.minions/changes/<id>/cut.halt` through `conduct.py mark <id> cut.halt` and commit nothing.
The cut SHALL write no models file: `conduct.py cut` wrote `.minions/changes/<id>/models.toml` from the brief's models, with
`decide = "recommended"` when the brief says so, when it queued the cut. After its commit, the cut SHALL add
`Cut <YYYY-MM-DD> as <id> at <sha>.` after the brief's `## For the cut` list; it SHALL write nothing else outside the change
and the run directory.

#### Scenario: A doubt with a recommendation under the switch
- **WHEN** an unattended cut's plan review raises a doubt that changes a settled decision, with a clear recommendation, and
  the brief says `decide: recommended`
- **THEN** the cut takes it, adds a `decided by the cutter` row to the brief, runs a second review by a new worker, and
  commits once no doubt stands

#### Scenario: A dependency
- **WHEN** an unattended cut's `## Dependencies` holds a row its brief's `## Dependencies` does not list for the change
- **THEN** it writes `cut.halt` and commits nothing, whatever the switch
- **AND WHEN** every row is one the brief lists, as written
- **THEN** it commits

#### Scenario: The models file stands before the cutter starts
- **WHEN** an unattended cut starts
- **THEN** `.minions/changes/<id>/models.toml` already holds the brief's models, and the cut writes no other

### Requirement: One module writes and parses the marks of a change folder

`skills/mflib/marks.py` SHALL be the one home of the marks of `.minions/changes/<change-id>/`: `build.done`, `build.halt`, `build.closing`, `build.simplified`, `build-notes.md`, `stacked-on`, `cut.halt`, `cut.red`, `integrate.md`, `integrate.red`, `integrate.settled`, `integrate.resolved`, `release.held`, `release.flag`, `release.pre`, `release.discarded.<n>.patch`, `rescue.md`, `replan.mark`, `plan-check.txt` and `gate.red`. It SHALL name each once, write the text of each mark whose form a reader depends on, and parse or test each mark a script reads. `conduct.py`, `integrate.py`, `converge.py` and `release.py` SHALL go through it; `conduct.py` SHALL keep what a mark means to a run. The module SHALL find the folder through `skills/mflib/layout.py` and SHALL hold no command line of its own. It SHALL have one builder for the text of each mark an agent writes — `build.halt`, `build.closing`, `cut.halt` in its two forms, `integrate.red`, `integrate.settled`, `release.held`, `release.flag` and `rescue.md` — and one for `release.pre`: `conduct.py mark` SHALL write the first through them, and `release.py pre` the last.

A mark has a head when its text holds exactly one `head:` line whose value, the text after `head:` less spaces, tabs and a carriage return, is 7 to 40 lower-case hexadecimal digits; else it has none. `HEAD`, a branch name, a value on the next line and two `head:` lines are no head. A `build.done` with no head SHALL be no done build, a `build.simplified` with none SHALL be absent, a `build.halt` with none SHALL be stale, a `release.pre` with none SHALL stop its caller, and an `integrate.red` with none SHALL, outside a merge, be a red gate on another head.

The module's read SHALL open the change folder without making it, follow no link, not block, take a regular file alone, read at most `65,536` bytes — `1,048,576` for `plan-check.txt`, `gate.red` and `build-notes.md` — and decode them strictly. A mark that stops a version — `build.halt`, `cut.halt`, `integrate.red`, `integrate.md` and `release.held` — and stands as a link, a pipe, a folder, over the bound or with a byte that is not UTF-8 SHALL halt its version, naming the mark; `conduct.py status` SHALL name a stop mark that `stage_of` reads and go on, and the viewer SHALL show a version whose stop mark `stage_of` reads as `unread`, with the error, and raise nothing; `build.halt` and `cut.halt` SHALL stop through their own checks and show the version halted in the viewer by `build.halt`'s text alone. A mark that lets a run go on — `build.done`, `build.simplified`, `stacked-on`, `integrate.settled` and `plan-check.txt` — that cannot be read SHALL be absent, and the check it holds SHALL run again. A `gate.red` that cannot be read SHALL read as no output, a plain red gate. `rescue.md` and `integrate.settled` SHALL be read for their time alone, by `lstat` of a regular file. `replan.mark` and `release.flag` SHALL stand when anything stands at their name, no link followed, and their text SHALL be read by no script; `release.py` SHALL test `release.flag` through the module's `present`. A missing `release.pre` or one that cannot be read SHALL stop its caller, naming it, and the conductor's drop test SHALL take it only when it reads whole.

The module's write SHALL stage `<name>.tmp` under the change folder's descriptor and refuse a link; a failure SHALL raise to the caller, which SHALL keep its own answer: the conductor's close, the plan check and the gate stop with exit 1, a diagnosis halts its version, an `integrate.md` stops it with exit 1, and a failed write of `stacked-on` halts its version and not the run. A hard link at the mark SHALL keep the other name's text. The module's removal SHALL unlink by name under the change folder's descriptor, say nothing of a missing name, and raise on a folder or a linked change folder; `release.py`'s removals of `release.pre` and `release.flag` SHALL go through it and halt the script naming the mark. A saved patch SHALL take the first `release.discarded.<n>.patch` at which nothing stands, no link followed.

#### Scenario: A pipe at a stop mark
- **WHEN** a pipe stands at `.minions/changes/<id>/cut.halt` and the cut's check reads it
- **THEN** the read does not block and the version halts, naming `cut.halt`

#### Scenario: A link at a pass mark
- **WHEN** `build.done` stands as a link to a file that names `HEAD`
- **THEN** the build is not done and the close runs again

#### Scenario: A head that names no commit
- **WHEN** `build.done` holds `head: HEAD`, or two `head:` lines
- **THEN** it has no head and the build is not done

#### Scenario: A bad byte in `gate.red`
- **WHEN** `gate.red` holds a byte that is not UTF-8 after a red gate that names its limit
- **THEN** the file reads as no output, and the close drops a simplify commit as for any red gate

#### Scenario: A flag in any shape
- **WHEN** `release.flag` stands as a folder, a pipe or a dangling link
- **THEN** it stands, and the release halts before its merge, naming it

#### Scenario: A failed write of `stacked-on`
- **WHEN** the run cannot write `stacked-on` for a dependent
- **THEN** that version halts, and the other versions of the run go on

#### Scenario: A hard link at a mark the conductor writes
- **WHEN** `rescue.md` has a second name and the run writes a diagnosis
- **THEN** the mark holds the new text and the other name keeps its old text

#### Scenario: A dangling link at a saved patch's name
- **WHEN** a dangling link stands at `release.discarded.1.patch` and a restore saves a patch
- **THEN** the patch goes to `release.discarded.2.patch` and the link is left

#### Scenario: A linked change folder at a removal
- **WHEN** `release.py` drops a release commit and the change folder is a link
- **THEN** the script halts, naming `release.flag` or `release.pre`, and removes nothing

### Requirement: The release's fixed steps are a script's

`skills/mf-release/scripts/release.py` SHALL run each fixed step of a release, as the subcommands `pre`, `finish` and `merge`, each printing `release: ok — <what>` and exiting 0, or `release: halt — <why>` and exiting 1, or `release: cannot run — <why>` and exiting 2. `pre` SHALL check the release's preconditions, print the tag `next_tag.py` gives and write `.minions/changes/<change-id>/release.pre` through `release_pre_text` of `skills/mflib/marks.py`. `finish` SHALL take the paths the worker left, archive the change, cut the changelog with its `Gate:` line, bump the version file with its lock, collect the metrics, run the gate fresh, make one commit, tag it and clear the paid cards. `merge` SHALL merge the branch into the default branch. The release worker SHALL fold the spec delta, read the capability preamble and correct prose that states the version, and SHALL NOT commit, tag or merge. `skills/mf-release/SKILL.md` SHALL run the same subcommands by hand, and a requirement that names the skill for one of these steps SHALL be held by the script. `finish` SHALL commit only a path under `openspec/specs/` or a Markdown file the worker changed, besides its own writes, and SHALL halt naming any other changed path. It SHALL halt before the commit while any change is unstaged after the fresh gate, and SHALL tag only once `git status --porcelain` prints nothing. The release commit SHALL carry `Change:` alone as its trailer. A `HEAD` SHALL count as the release commit only when its parent is the `head:` of `release.pre` and every path it changed is one the worker or `finish` writes, and `merge` SHALL halt unless `HEAD` is the release commit with its tag on it. Under `--run` the script's git SHALL sign nothing and run no hook. `release.flag`, a file of the change's `.minions/changes/<change-id>/` folder the worker writes through `conduct.py mark <change-id> release.flag` when the preamble needs a hand-edit, SHALL stop `finish` and `merge` before the merge, the commit and the tag standing.

#### Scenario: A repository with a version file and its lock
- **WHEN** a repository holds `pyproject.toml` and `uv.lock` and the release's tag is `v0.5.0`
- **THEN** the release commit holds `pyproject.toml` at `0.5.0` and the `uv.lock` that `uv lock` writes

#### Scenario: A repository with no version file
- **WHEN** the repository holds none of `pyproject.toml` and `package.json`
- **THEN** `finish` records `version file: none` and bumps nothing

#### Scenario: The gate leaves a change unstaged
- **WHEN** the fresh gate leaves a tracked file changed that `finish` did not stage
- **THEN** `finish` halts naming it, with nothing committed and nothing tagged

#### Scenario: The worker edits code
- **WHEN** the worker's tree holds a changed Python file
- **THEN** `finish` halts naming that path, with nothing committed

#### Scenario: A flagged preamble
- **WHEN** `release.flag` stands after the worker
- **THEN** `finish` commits and tags, then halts naming the file, and `merge` merges nothing until a person removes it

#### Scenario: A worker makes a release commit
- **WHEN** the worker commits `chore(release): <tag>` with a Python file in it
- **THEN** `pre` and `finish` halt naming that path, and nothing is tagged or merged

#### Scenario: A script exits 1 under a run
- **WHEN** `release.py pre`, `finish` or `merge` exits 1 under `conduct.py`
- **THEN** the version halts with that line as its reason
