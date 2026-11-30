## ADDED Requirements

### Requirement: Converge keeps deferred work as cards under .factory/debt/

`skills/mf-converge/scripts/converge.py` SHALL write every non-blocking card it does not fix, whose **Still true?** check still
shows the defect, as one card file under `.factory/debt/` of the version's worktree, named by the card's qualified id, through `skills/mflib/debtfile.py` — save an amend card that halts, as *The
converge fixer leaves the plan to the person* says; an amend card whose id an answered `amend needed` halt logged
since the newest `round 1 · start` line named, or whose qualified id already stands in the pool, SHALL go on as every
other card. After both verdicts are
clean, and only while a round remains under the cap, it SHALL pick up this run's non-blocking cards whose fix is
sized `one line`, `a test` or `one line and a test`, and every `drift` card, and fix them. When round 1 of a run that is no
catch-up run leaves a blocking card open, its fix pass SHALL take those same cards with the blocking ones — the **round-1
pickup** — and round 2's verify round SHALL judge them all; pickup SHALL then not run again in that run. One fresh worker, the
**pickup check**, SHALL verify a pickup's fix at `medium` effort, given both findings files' open cards and the fix's own diff: on
adversarial's table when a picked card is adversarial's, else on conformance's. A pickup whose fixer commits nothing SHALL get
no pickup check. The pickup check SHALL be no round: it SHALL set both
findings files' `head:` and leave their
`round:` as it stands, and a blocking card it leaves open SHALL go to a fix and a verify round counted against the cap. It
SHALL NOT name a per-version debt file. It SHALL delete a card's file only when a verified repeat of
it was fixed and the card's **Still true?** check shows the defect gone. The pool SHALL be the cards of the worktree's folder and of the old `.minions/debt.md`, by id, the folder's card winning.

#### Scenario: Converge names the cards' folder and the pickup sizes
- **WHEN** both verdicts are clean, a round remains under the cap, pickup has not run in this run, the run is not a
  catch-up round, and open non-blocking cards are sized `one line`, `a test` or `one line and a test`, or are `drift`
- **THEN** converge fixes exactly those cards and checks the fix by one pickup check

#### Scenario: A pickup check
- **WHEN** round 2 reads both files clean, and pickup picks a conformance `drift` card and an adversarial `medium` card
- **THEN** one fresh worker, on adversarial's table at `medium` effort, judges both cards against the pickup's diff
- **AND** both files' `head:` is `HEAD`, their `round:` stays 2, and no round 3 runs
- **AND WHEN** the pickup check leaves a blocking card open
- **THEN** converge sends it to a fix, and verifies in round 3

#### Scenario: Converge writes the cards
- **WHEN** the loop ends clean with non-blocking cards still not `verified`
- **THEN** converge writes each one whose **Still true?** check still shows the defect, and whose id is not yet in
  the pool, as `.factory/debt/<id>.md`, and to no per-version file
- **AND** it names each moot card, whose check shows the defect gone, in its report
- **AND** it deletes an older card's file only when a verified repeat of it fixed the defect and its **Still true?**
  check shows the defect gone

#### Scenario: An amend card after its amend
- **WHEN** Step 9 finds an amend card whose **Still true?** check still shows the defect, and an answered `amend needed` halt
  logged since the newest `round 1 · start` line named its id, or its qualified id already stands in the pool
- **THEN** converge writes it unless its id is there already, and halts nothing
- **AND WHEN** a catch-up run's Step 9 finds an amend card still true that no answered halt logged since the newest
  `round 1 · start` line named and the pool does not hold
- **THEN** it halts `amend needed — <its id>`

#### Scenario: A round-1 pickup
- **WHEN** round 1 leaves one blocking card open and two non-blocking cards sized `one line`
- **THEN** one fix pass takes all three, and round 2's verify round judges all three
- **AND WHEN** round 2 reads both files clean
- **THEN** no pickup runs, and converge goes on to the cards

#### Scenario: A pickup that commits nothing
- **WHEN** the pickup's fixer sets every picked card `wontfix` and commits nothing
- **THEN** no pickup check runs, and converge goes on to the cards

### Requirement: One module reads and writes the debt cards

`skills/mflib/debtfile.py` SHALL be the one reader and writer of the debt cards: the folder's read, a card's id, extent and count, the pool of the folder and the old file, the writer's skip set, a card's one write and its delete, the copy of the old file's cards, the spoiled card's text, the patch's paths and the match of a card to them, the page of `debt-cards.md`. `converge.py`, `release.py`, `cut_context.py`, `conduct.py` and `debt_match.py` SHALL read and write the debt through it, `debt_match.py` a command over it. The module SHALL run no git and SHALL name no state path: its callers find the folder and the old file through `skills/mflib/layout.py`, and each writer runs the git and passes the ids it yields.

A debt card SHALL be a title line `- **<digits>·<id> — <title>**`, its number at any width, and the indented lines after it, a blank line not ending it, and a count SHALL be of the pool or of the cards of one change, a change's cards being those whose number, before the middle dot, is the change's number. The old file's cards SHALL be split as the module splits them, at each title line; the module SHALL read the old file as `.minions/debt.md`, else `.minions/backlog.md`, and both standing SHALL make a bad old file. A missing folder, or a missing old file, SHALL read as no card.

#### Scenario: A card with no qualified id
- **WHEN** the old file holds a line `- **R1 — a title**`
- **THEN** no reader counts it as a card

#### Scenario: A card runs through a blank line
- **WHEN** a debt card's **What it affects** follows a blank line after its title's field lines
- **THEN** every reader reads it as the card's own

#### Scenario: A card in both
- **WHEN** `0157·S2` stands in the folder and in the old file
- **THEN** the pool holds the folder's text

#### Scenario: A change's cards
- **WHEN** the pool holds `0162·S3`, `0162·R1` and `0157·S2`
- **THEN** the cards of change `0162` are the first two

### Requirement: A debt card is a committed file read by strict rules

A card SHALL be one file, `.factory/debt/<digits>-<id>.md`, the middle dot of its id read as a hyphen and `.md` after it (`0162·S3` is `0162-S3.md`), its text the card as it is written today, no new format. The folder SHALL be opened from the tree through one descriptor, with `.factory` and `debt` each refused as a link. An entry whose name starts with a dot SHALL be passed by. An entry with a card's name, `<digits>-<capital letters><digits>.md` matched case-exactly, SHALL be read through no link and one descriptor, a regular file of at most `kept.BOUND` bytes, strict UTF-8. Any other name, and a card that fails a rule, SHALL be a bad entry, named by its path under `.factory/debt/`. A script SHALL write a card once, LF and UTF-8, creating it only where no file stands, and afterwards only delete it, never rewrite it. A writer — converge, the release — SHALL halt naming the entry on any bad entry, and never publish or pay over a card it cannot read. A reader — the cut's context, `debt_match.py`, the metric scripts — SHALL name each bad entry in its output and go on. A folder or old file a reader cannot open SHALL be that reader's own refusal: the cut's context and `debt_match.py` exit 2, a metric gives a gap, and the conductor's report says it in its line. Every `OSError` and `ValueError` on the debt's path SHALL be a halt or a refusal naming the path.

#### Scenario: A dot name among cards
- **WHEN** `.factory/debt/` holds `.DS_Store` beside two cards
- **THEN** the entry is passed by and the pool holds the two cards

#### Scenario: A name of the wrong case
- **WHEN** `.factory/debt/` holds `0162-s3.md`
- **THEN** the entry is a bad entry, named by its path, and a writer halts naming it

#### Scenario: A link among cards
- **WHEN** one of three card files is a link
- **THEN** the cards page holds two cards and a line naming the link

#### Scenario: A bad byte in a card
- **WHEN** a card file holds a byte that is not UTF-8
- **THEN** the card is unreadable, with no replacement character, and a writer halts naming the file

#### Scenario: A NUL in the path
- **WHEN** the debt folder's path holds a NUL and `debt_match.py` runs
- **THEN** it exits 2 with its line and no traceback

### Requirement: Converge commits the cards once

In `finish`, after the last round, converge SHALL run its debt step in this order: delete the untracked card files whose ids it files or copies, left by an earlier try (its own qualified ids, its `·M` ids and the old file's ids outside the skip set); read the pool as a writer, any other untracked card being a bad entry; write its new cards and the copy, each once; delete a cleared card's file, a cleared id only the old file holds getting no file and being recorded as taken out; stamp the `debt` event; then commit the card paths alone, once, recorded by [the record](#requirement-the-scripts-record-their-debt-commits). It SHALL make no commit when nothing changed. The commit SHALL run git with the release's options — no hooks, no fsmonitor, no signer — take the repository's identity as the release commit does, and run `git commit --only -- <paths>`; an index holding any other path SHALL halt it. Immediately before its `git add`, converge SHALL call the guard its host gives: the conductor's host runs the git-config checks it runs before the release, and a converge by hand passes the same; a hand run's host with no guard SHALL be refused. A resume at the `debt` event SHALL run the write and the commit again, finding the cards `HEAD` holds and the record, so nothing is made twice. The **skip set** of the old file SHALL be the ids the branch's history ever added under the folder, the ids the default branch held and deleted, and the ids a record names as taken out by a commit that landed. The copy SHALL write the old file's cards whose ids are on no file of the tree and outside the skip set.

#### Scenario: A catch-up round that files nothing
- **WHEN** a catch-up round files no card, copies none and clears none
- **THEN** converge makes no commit

#### Scenario: A crash between the event and the commit
- **WHEN** converge dies after the `debt` event and before its commit
- **THEN** the resume commits the cards, with no round run over it

#### Scenario: A crash after the copy's writes
- **WHEN** converge dies after the copy's writes and before the `debt` event
- **THEN** the next try deletes the untracked copies and writes them again, with no halt

#### Scenario: A config key planted mid-run
- **WHEN** a fix worker plants a repository config key that names a program, and converge reaches its commit
- **THEN** the guard halts the commit before `git add`

#### Scenario: A card another branch paid
- **WHEN** integrate brings the default branch's deletion of `0152-S2.md` and the old file still holds `0152·S2`
- **THEN** the next copy does not bring the card back

### Requirement: The release commit pays the cards and the copy backs it

In `_cut`, after the archive, the release SHALL run the copy as a backstop that finds nothing missing after converge's commit. Then the files of the `debt:` cards the branch holds, and each card file the default branch held and has deleted, SHALL leave in the release commit, staged with the other paths before the fresh gate, each named in the report. A `debt:` id with no file SHALL be a `not found` line. `_restore`, which a dead release's next `pre` runs, SHALL also remove the untracked card files whose ids the old file holds, so the backstop's copies never leave `pre` dirty or `_workers` refusing them. The release commit SHALL be recorded, and `_released` SHALL take a release commit only when the scripts made it; an unrecorded one SHALL halt, its text saying a person resets it by hand. The merge step SHALL delete the old file once every card it holds is accounted for: a file on the default branch, a card the default branch held and deleted, or an id a record names as taken out; otherwise it SHALL name the ids that keep the file. `_workers` SHALL refuse an uncommitted path under `.factory/`.

#### Scenario: A paid card leaves in the release commit
- **WHEN** the change's `proposal.md` lists `0012·S1` under `debt:` and the branch holds `0012-S1.md`
- **THEN** the release commit deletes that file and the report names it

#### Scenario: A card the default branch deleted
- **WHEN** the branch holds a card file the default branch once held and has since deleted
- **THEN** the release commit deletes it and the report names it

#### Scenario: A worker's release commit
- **WHEN** a worker commits `chore(release): <tag>` on `release.pre`'s head
- **THEN** `_released` finds no record of it and the release halts, saying a person resets it by hand

#### Scenario: A release that died after the copy
- **WHEN** a release dies after the copy's writes and resumes through `pre`
- **THEN** `_restore` removes the untracked copies and the tree is clean

#### Scenario: An old file with cards unaccounted
- **WHEN** the merge step finds `0000·R1` in the old file, on no file of the default branch and in no record
- **THEN** it keeps the file and names `0000·R1`

### Requirement: The scripts record their debt commits

A script that commits cards — converge, the release — SHALL append to a mark of the change folder, `debt.record`, read through `skills/mflib/marks.py` by its rules and written one line per write: before the commit, the script's name, the commit's parent, the tree `git write-tree` gives once the commit's own paths are staged, and the card ids it writes and takes out; after the commit, the sha. A commit SHALL be the scripts' when a record names its sha, or names its parent and its tree. Converge SHALL also append a `cleared` line, script and ids and no commit, when it clears an id only the old file holds, after its commit step has finished, and such an id SHALL count as taken out from then on. Every change folder's record SHALL count, so a stacked version's base commits count. Merges and the cutter's, rescue's and supervisor's commits SHALL be recorded by no script. The record SHALL stop a confused worker, not a hostile one, which may write the run directory.

#### Scenario: A crash between the commit and its sha
- **WHEN** converge dies after `git commit` and before the sha line
- **THEN** the resume takes the commit as the scripts' by its parent and its tree

#### Scenario: A dropped release
- **WHEN** `pre` drops a release commit with `reset --hard HEAD~1`
- **THEN** its sha stays in the record and off the branch, and the next commit is recorded anew

### Requirement: One rule judges a head

`skills/mflib/judged.py` SHALL hold one judged-head rule, which runs no git: it gives the git arguments it needs and reads their output, which each site runs with its own git. A head SHALL be judged when it is the findings' `head:`, or when that head is its ancestor and every commit past it is no merge, is the scripts' by [the record](#requirement-the-scripts-record-their-debt-commits), and changes paths under `.factory/debt/` alone, compared case-exactly. A site SHALL resolve a short sha, a tag or a branch in `head:` to a full sha first, and two findings files at two heads SHALL stay unjudged. `release._converge`, `conduct._unjudged`, `conduct._answered`, `converge.unlocked`, `converge.answered` and `converge.behind` SHALL use it and no other compare of heads; `converge.frozen_of` and `release.pre`'s own head check SHALL not. `converge.select` SHALL pass over the scripts' card-only commits in a catch-up range and read the first-parent chain through them. At `_answered` and `answered`, which ask whether a commit answered a halt, the scripts' card-only commits past the halt's head SHALL neither answer it nor stop an answer.

#### Scenario: Converge's card commit on top
- **WHEN** the findings are at `a1`, converge's recorded card commit `b2` is on top, and the release runs at `b2`
- **THEN** the release passes its converge check

#### Scenario: A catch-up at converge's own card commit
- **WHEN** `behind` reads a head `a1` with converge's recorded card commit on top
- **THEN** it gives no catch-up round

#### Scenario: A card commit and an answer
- **WHEN** a version halted at head `h` and the scripts' card commit follows
- **THEN** the halt stays unanswered by that commit alone

#### Scenario: Release's own head check
- **WHEN** `HEAD` moved past `release.pre`'s head
- **THEN** `_mark` still halts

#### Scenario: A card commit and an integrate merge in a catch-up
- **WHEN** the findings are at `a1`, converge's recorded card commit `b2` follows, and an integrate merge follows it
- **THEN** the catch-up selection holds the merge alone, merges only, with no halt at the cap

### Requirement: A foreign commit to the debt halts the version

`skills/mflib/judged.py` SHALL hold a foreign-commit check that walks each commit of `<default>..HEAD`: a non-merge's paths against its parent, a merge's paths that differ from every parent. A path whose case-folded text is `.factory` or `.factory/debt`, or lies under either, in a commit that is not the scripts', SHALL halt the version, naming the commit and the path; the halt SHALL say a person drops the commit from the branch, or makes a merge again taking each card file whole from one parent, and that a revert does not answer it. The check SHALL read paths with `git diff-tree -r -z --no-renames --no-commit-id --name-only <parent> <commit>`, once per parent, a merge's paths being those every parent's call lists. Converge SHALL run the check at each freeze, and the release at `pre`. A merge's paths taken whole from one parent, as integrate brings another release's cards, SHALL pass. Only the scripts SHALL write card files, and a card file SHALL have three deleters: the release (the `debt:` list and the cards the default branch deleted) and converge (a still-true check that exits 1).

#### Scenario: A builder deletes a card
- **WHEN** a builder's commit deletes `0157-S2.md`
- **THEN** converge halts at its freeze, naming the commit and the path

#### Scenario: Integrate brings a card
- **WHEN** `chore(integrate): merge main` brings `0166-R1.md`
- **THEN** the check passes

### Requirement: No checker judges a card

Every diff and count converge makes of a range SHALL carry the pathspec `:(exclude).factory/debt/`: the freeze's `git diff`, the scoped `git show` patches and paths, and the counts. A card's text SHALL be judged only by the checker that wrote it, in its round.

#### Scenario: Integrate brings a card into a catch-up
- **WHEN** an integrate merge brings `0166-R1.md` and a catch-up round freezes its range
- **THEN** the patch holds no line of that card

### Requirement: The folder's name is spelled in the layout module alone

`.factory` SHALL be spelled in `skills/mflib/layout.py` alone: `layout.debt_dir(tree)` is the tree's `.factory/debt/`, one function gives a card's file name from its id and one gives the id from a name. `layout.debt_file` and `layout.backlog_file` SHALL stay as the old file's names, and the old lock's two paths SHALL stay as data of the old layout. `tests/test_structure.py` SHALL hold `.factory` as it holds `.minions`: no string constant outside the layout module SHALL contain `.factory`; `layout.debt_rel()` SHALL give the folder's relative path, and `layout.OLD_LOCKS` the old lock's two relative paths as data of the old layout. A halt that names the folder SHALL build its text from `layout`. A test of `tests/test_structure.py` SHALL hold that `.betterleaks.toml` and the bootstrap's template allowlist no path under `.factory/`, so the secret scan reads the cards.

#### Scenario: The folder's name outside the layout module
- **WHEN** a script outside `skills/mflib/layout.py` holds a string constant that contains `.factory`
- **THEN** the state-path rule fails naming the file and the name

#### Scenario: The allowlist
- **WHEN** `.betterleaks.toml` allowlists a path under `.factory/`
- **THEN** the structure test fails naming the path

### Requirement: A debt halt names its entry and a clean pool resumes it

A halt of converge's debt step SHALL name the card file or `.factory/debt/`, or the old file it read, and no hard-coded path; the status log SHALL read it through `statuslog.names_debt`, true for a halt of the debt step and for a halt naming the old lock's two paths, so a run halted on the lock under an earlier version goes on. A debt-step halt's detail SHALL open `debt step —`; one naming a bad entry or a bad old file SHALL open `debt step · unreadable —`, the resumable lead, and the conductor SHALL resume it through `unlocked` at Step 9 when the entry is gone and the pool reads clean as a writer reads it; while the entry stands, the version SHALL be `converge-halted`, naming it. A debt-step halt of any other kind — a failed git, a card write that failed, an index holding another path — SHALL open plain `debt step —`, carry no resumable lead and stay `converge-halted` for the person. An old lock halt SHALL read as the stage `converge`, resumed at Step 9.

#### Scenario: A bad card halts converge
- **WHEN** converge halts on a bad card and a person moves it out
- **THEN** the conductor resumes through `unlocked` at Step 9, and until then the version stays halted with the entry named

#### Scenario: A failed commit
- **WHEN** a `git commit` fails in the debt step
- **THEN** the version stays halted and the conductor does not run converge again

## MODIFIED Requirements

### Requirement: Converge keeps a status log

`skills/mf-converge/scripts/converge.py` SHALL write `.minions/changes/<change-id>/status_log.md`: one line
per event, in the form `HH:MM:SS · round N · <event> — <detail>`, each line and run heading written by
`skills/mflib/statuslog.py`, which takes the clock's time, and `skills/mf-converge/scripts/stamp.py` SHALL be the command over it, its arguments, output and exits unchanged. One `stamp.py` call MAY write several events, each its
own line, inserted so the last given is on top; the module SHALL write in one call the events it has with no command
between them. `stamp.py` SHALL exit 2, writing nothing, on a call that gives `done` or `halt` before another event, and on any
event for a run whose top line is `done`, or a `halt` that `statuslog.names_debt` does not read: an event after
one needs a new `## Run` heading. A `halt` of the debt step, or one naming the old `.minions/debt.lock` or `.minions/backlog.lock`, takes the events of the converge that resumes it. Each run SHALL open
with a `## Run N` heading placed above the previous run, and each event SHALL be inserted directly under the latest
heading, so the newest run and the newest line are on top. No line SHALL be edited or deleted. The events SHALL be
`start`, `freeze`, `fan-out`, `verdicts`, `shadow`, `fix`, `verify`, `pickup`, `catch-up`, `by rule`, `debt`, `halt` and
`done`, and a run SHALL end on `halt` or `done`. Each `verdicts` line SHALL name one role and end `executor <x> · model <m> ·
effort <e> · tokens <n>`: the executor, model and effort the checker's spawn names, `default` where none, and `tokens` its log's
figure or `unavailable`, then ` · fallback: codex usage limit` when the checker fell back. A
`shadow` line SHALL hold `overlap.py`'s line, or a shadow checker's failure. The writer SHALL hold one descriptor of the change's folder, opened with no link followed, across its read of the log, its create and its rename, for every
event and heading and for a new run's log; it SHALL refuse, exit 2 and write nothing, a log that is a link, no regular file, or holds a byte that is not UTF-8; and it SHALL write each run of line breaks in an event as one space. A reader of the log SHALL follow no link, SHALL replace a byte that is not UTF-8, and SHALL take a run as its heading to the next heading, blank lines skipped. The log SHALL NOT be a findings file: no station writes
it and no release reads it.

#### Scenario: Converge names the log, its order and its events
- **WHEN** `converge.py` dispatches, receives or decides
- **THEN** it inserts one line for that event under the latest `## Run N` heading, written by
  `skills/mflib/statuslog.py`, which takes the clock's time
- **AND** the newest run and the newest line are on top, and no earlier line changes

#### Scenario: Several events in one call
- **WHEN** `stamp.py` is given the events `round 1 · verdicts — conformance …` and `round 1 · verdicts — adversarial …`
- **THEN** the log holds both lines under the latest heading, adversarial's on top, each with the clock's time

#### Scenario: A round's verdicts
- **WHEN** a round's conformance and adversarial files are read, each written by its worker
- **THEN** the log holds one `verdicts` line for each role, each naming the executor, and the model and effort that role's
  worker was given

#### Scenario: A mailbox checker's verdicts
- **WHEN** conformance ran as a Codex checker the run started itself, no mailbox standing, `gpt-6.1-sol` at `high`
- **THEN** its `verdicts` line ends `executor codex · model gpt-6.1-sol · effort high` and its log's tokens

#### Scenario: A converge run stops
- **WHEN** the run halts or finishes
- **THEN** its last event is `halt`, with the reason, or `done`

#### Scenario: A debt and a done in one call
- **WHEN** `stamp.py` is given the events `round 1 · debt — …` and then `round 1 · done — …`
- **THEN** the log holds both lines under the latest heading, `done` on top

#### Scenario: A done given before another event
- **WHEN** `stamp.py` is given the events `round 1 · done — …` and then `round 1 · debt — …`
- **THEN** it exits 2 with `stamp: cannot stamp — done goes last in a call`, and the log is unchanged

#### Scenario: An event after a run's end
- **WHEN** the latest run's top line is a `done`, or a `halt` that is no debt halt, and `stamp.py` is given an event
- **THEN** it exits 2 with `stamp: cannot stamp — the run ends on <event>: open a ## Run for a new event`, and the log is unchanged

#### Scenario: An event under a lock halt
- **WHEN** the latest run's top line is a `halt` naming `.minions/debt.lock`, and `stamp.py` is given the event `round 2 · debt — …`
- **THEN** the log holds the line under the latest heading, above the `halt`

#### Scenario: An event under a debt halt
- **WHEN** the latest run's top line is a `halt` of the debt step, and `stamp.py` is given the event `round 2 · debt — …`
- **THEN** the log holds the line under the latest heading, above the `halt`

#### Scenario: A catch-up by rule
- **WHEN** every merge of a catch-up replays by the fixed rules
- **THEN** the log holds one `by rule` line, `clean` and each merge's paths, and no `fan-out` or `verdicts` line for the round

#### Scenario: A security head by rule
- **WHEN** a verify round follows a fix that touched no path of the threat model's `## Surfaces`
- **THEN** the round's `fan-out` names both checkers, and the log holds one `verdicts` line for each, and no `by rule` line

#### Scenario: A change folder swapped for a link
- **WHEN** a stamp has read the log and the change's folder is swapped for a link to another folder before it writes
- **THEN** the write lands in the folder the descriptor holds, and the other folder's files are untouched

#### Scenario: A log that is a link or not UTF-8
- **WHEN** the log is a link, or holds a byte that is not UTF-8, and `stamp.py` is given an event
- **THEN** it exits 2 naming the log, and the log is unchanged
- **AND WHEN** the conductor reads a log that is a link
- **THEN** that version halts naming the log, and the run goes on

#### Scenario: A detail with a line break
- **WHEN** a halt's detail holds git's stderr, with line breaks, and ends with its head
- **THEN** the log holds the event on one line, the breaks written as spaces, and the halt's re-run reads the head from its end

### Requirement: The plan station reads the target without moving it

`skills/mf-plan/SKILL.md` SHALL read the target repository only at a named commit of its default branch, through
`git show`, `git grep`, `git log`, `git ls-tree` and `git diff`, the debt cards among them: the pool is read by id from `.factory/debt/` at that commit with `git ls-tree` and `git show`, and from the working tree only the gitignored old `.minions/debt.md`, or an old `.minions/backlog.md` a run has not moved. It SHALL NOT switch, check out, stash, reset, commit, branch or edit in the target,
nor run its gate or a metric collection. A helper it dispatches for facts SHALL be held to the same rule, and SHALL
return conclusions citing `path:line` at that commit.

#### Scenario: A build runs in the same checkout
- **WHEN** `mf-plan` gathers facts while another session builds a change on its version branch in that checkout
- **THEN** the checkout's branch, index and working tree are as they were before
- **AND** every fact cites `path:line` at the named commit of the default branch

## ADDED Requirements

### Requirement: Every worktree resolves one run directory

Every station and bundled script SHALL resolve the run directory as `.minions/` beside the primary checkout's git
directory — `git rev-parse --path-format=absolute --git-common-dir`, its parent — from any worktree of the
repository, the parent taken by `primary_of` and the join by `run_dir` of the shared home, `skills/mflib/layout.py`. Each script SHALL keep its own git call, its guard and its error text. `conduct.py` alone SHALL halt on that answer outside the repo it names until a run has kept that repo's URLs: a worker
can write what steers it. No run SHALL take a lock for the debt, and none SHALL move an old `.minions/backlog.md`: the old file is read as a fallback by [the module](#requirement-one-module-reads-and-writes-the-debt-cards) and deleted by the release that carries the move. Everything about one change SHALL live in `.minions/changes/<change-id>/` — its conformance, adversarial and status
log files, its diff patch, its models file, the cutter's `cut.halt`, integrate's notes, build's marks, rescue's diagnosis, release's `held`, its gate-check
export and its worker logs — each script finding it through `change_dir(primary, id)` of the shared home; `grants/`, `runs/`, `gate/`,
`replay/`, `metrics/`, `awake/`, `cuts/` and `debt.md` stay generic, and the shared home SHALL name each of those a second script spells. A run SHALL move an old layout's files into it at its start, under its claim,
before any worker, idempotently, leaving every file it does not name; a link at `changes/`, `changes/<change-id>/` or an old file
SHALL halt, naming it, and so SHALL an old file beside its new one. The old layout SHALL be one table of the shared home, holding a change folder's old `review.md` and `security.md` and an old worker log among its entries. `integrate.py`, `gate_check.py`, `run.py`, `conduct.py grant`, and a
hand-run `mf-release`, `mf-integrate`, `mf-converge` or `mf-build`, finding a file of its change at one of the table's old paths, SHALL halt, naming `/mf-ship` to move it and the first of the change's old paths in sorted order, before writing a file at a new path;
`conduct.py status` and `report` SHALL name such a change `old layout`, reading no stage; `review_metrics.py` SHALL read both
layouts.

#### Scenario: A release in a linked worktree after a converge in another
- **WHEN** converge ran in one worktree of a change and the release runs in another worktree of the same repository
- **THEN** the release reads the same findings files, and does not read converge as skipped

#### Scenario: A worktree and the primary give one run directory
- **WHEN** a script that asks git for the common directory runs from a linked worktree and from the primary
- **THEN** both give the primary's `.minions/`, and the change folder is `.minions/changes/<change-id>/` under it

#### Scenario: A run starts beside an old backlog
- **WHEN** a run starts beside a `.minions/backlog.md`
- **THEN** it moves nothing and takes no lock, and the readers read the file as the old file

#### Scenario: A run moves an old layout
- **WHEN** a run starts beside `.minions/findings/<id>_review.md`, `models/<id>.toml`, `build/<id>.done` and a stray `findings/notes.txt`
- **THEN** each moves into `.minions/changes/<id>/`, the findings file as `conformance.md`, the stray stays, the version's stage
  reads as before, and a second start moves nothing

#### Scenario: A hand-run release on an old layout
- **WHEN** `mf-release` runs by hand for a change whose findings sit in `.minions/findings/`
- **THEN** it halts, naming `/mf-ship`, and releases nothing

#### Scenario: Every station halts on one table
- **WHEN** a change's old worker log or old `review.md` stands, and `gate_check.py`, `integrate.py`, converge or `run.py` runs by hand
- **THEN** each halts, naming the same file, the first of the change's old paths in sorted order, and `/mf-ship`

## MODIFIED Requirements

### Requirement: A halt stops only its version, and a re-run resumes

A failed check SHALL halt its version alone: that version SHALL start no new worker but its rescue and, under its switch, its
supervisor, and every other version SHALL go on
to its release. A version whose `after:` names a halted or blocked version SHALL be blocked, starting no worker, save one
stacked on it before the halt, which builds on and then blocks. A failed
probe, save one a usage limit stopped, and a conductor crash SHALL stop the run. A run with every open version at a halt stage
or `waiting` SHALL start
no worker, the probe included. A `**HUMAN` phase, a dependency waiting for approval,
converge's cap, an open integrate merge, a red gate, a release stopped before its merge, and a worker past its timeout
SHALL each halt their version.

Each halt SHALL be logged when it happens, and each block as `blocked — by <id>`. A run with a halt or a block SHALL
close on `run · halt — halted <ids> · blocked <ids> · released <tags>` and exit 1. `conduct.py report` SHALL print every
`halt` line, then the closing line, and SHALL end a blocked version's line with `blocked by <id>`. The run SHALL keep no state
outside git and the run directory, except the claim, `origin`'s URLs, the default branch's name, the offline base, the release ledger, a person's gate approval,
the live mark, the list of repos a run started in, the probe's mark, the pin's four files `source`, `pending`, `hold` and `checkout`, the queue's entries, its `briefs` and `supervised` records and the rejoin requests in the home folder: a re-run derives every stage again and continues. A halt SHALL need
the person only at a stage in `HALTS`, a `**HUMAN` phase, a merge with a note, a converge that halted on anything but
a debt-step halt naming a bad entry or a bad old file, which the run resumes once the pool reads clean, or a halt naming an old `.minions/debt.lock` or `.minions/backlog.lock`, a release whose
base moved, a release stopped on purpose or refused, a repo git config key or local `origin` the run refuses, a git config that
changed during the run, an `origin` that left the kept URLs, an `origin` it cannot read with no offline base, or a default-branch commit no ledger entry stands behind. A worker stopped by a usage limit SHALL be halted with its reset
time named, save a mailbox checker, which falls back.

#### Scenario: A HUMAN phase halts its version
- **WHEN** a version's first unticked phase is marked `**HUMAN`
- **THEN** that version halts, naming the phase, and every other version goes on

#### Scenario: A later version halts, and the earlier ships
- **WHEN** two versions run and the later one's build check fails
- **THEN** the earlier is released, merged and pushed
- **AND** the run closes naming the later as halted and the earlier's tag as released, and exits 1

#### Scenario: A later version ships past a halted one
- **WHEN** two versions run and the earlier one's build check fails
- **THEN** the later is released, merged and pushed
- **AND** the run closes naming the earlier as halted and the later's tag as released, and exits 1

#### Scenario: A halted dependency blocks a chain
- **WHEN** a version halts, a second has it in `after:`, and a third has the second in `after:`
- **THEN** neither starts a worker, each logs `blocked — by <id>`, and the closing line names both as blocked

#### Scenario: A dependency halts after its dependent stacked
- **WHEN** a dependent stacked on its dependency's built head, and the dependency then halts in converge
- **THEN** the dependent's build runs to its end, and the dependent then logs `blocked — by <id>`

#### Scenario: No open version can start
- **WHEN** one version sits at a `**HUMAN` phase, and every other is `waiting`
- **THEN** the run starts no worker, and closes naming the first as halted and the others as blocked

#### Scenario: A failed probe stops the run
- **WHEN** the probe's check fails
- **THEN** no version starts a worker, and the run closes naming `run` as halted

#### Scenario: The person re-runs after a halt
- **WHEN** the person handles the halt and runs `mf-ship` again
- **THEN** each version continues from its stage on disk, and the finished stations do not run again

#### Scenario: The person resolves a semantic conflict
- **WHEN** integrate halted on a semantic conflict, with the merge open and its note under `.minions/changes/<change-id>/`,
  and the run takes no supervisor settle — no switch, or a supervisor was spawned on that open merge before
- **THEN** a re-run of `mf-ship` halts again and integrates nothing, whatever the person staged
- **AND WHEN** the person settles it and `/mf-integrate <change-id>` commits the merge
- **THEN** a re-run of `mf-ship` runs the catch-up round, then the release

#### Scenario: The person fixes a red gate
- **WHEN** integrate halted on a red gate, with the merge committed and `.minions/changes/<change-id>/integrate.red` naming it
- **THEN** a re-run of `mf-ship` halts again and integrates nothing
- **AND WHEN** the person commits a fix past the merge
- **THEN** a re-run of `mf-ship` integrates again, gating the fix, then runs the catch-up round and the release

#### Scenario: Grant takes only the cap
- **WHEN** a person runs `/mf-ship grant <change-id>` on a version halted on anything but converge's cap
- **THEN** it exits 2, and records nothing

### Requirement: Converge continues an unfinished run

When the newest run of a status log ends on neither `halt` nor `done`, `conduct.py`'s stage SHALL be `converge`, whatever
the findings files say, and `skills/mf-converge/SKILL.md` SHALL continue that run from its latest event: no new `## Run`
heading, the round unchanged, and a pickup whose fix was never committed sent again. A run whose top line is a `halt` of the debt step that names a bad entry or a bad old file, once the entry is gone and the pool reads clean as a writer reads it, or one naming `.minions/debt.lock` or an older `.minions/backlog.lock`, SHALL be continued the same way, at Step 9, when both findings files are judged at `HEAD`.

#### Scenario: A usage limit stops converge mid-pickup
- **WHEN** a run's latest event is `pickup` and its findings files are clean at `HEAD`
- **THEN** a re-run of `mf-ship` spawns converge, not the release
- **AND** the same run sends the pickup, verifies, writes the cards and ends on `done`, repeating no judged round

#### Scenario: A converge halted on the backlog lock
- **WHEN** a run's top line is a `halt` naming `.minions/debt.lock`, and both findings files are clean at `HEAD`
- **THEN** a re-run of `mf-ship` spawns converge, which writes the cards and ends on `done` in the same run, with no new round
- **AND WHEN** either findings file is not clean at `HEAD`
- **THEN** converge halts, naming it

#### Scenario: A converge halted on a bad card
- **WHEN** a run's top line is a `halt` of the debt step naming a bad card, the person moved it out, and both findings files are judged at `HEAD`
- **THEN** a re-run of `mf-ship` spawns converge, which writes the cards and ends on `done` in the same run, with no new round
- **AND WHEN** either findings file is not judged at `HEAD`
- **THEN** converge halts, naming it

### Requirement: The release ships only a reviewed head

When converge ran, `skills/mf-release/SKILL.md` SHALL halt unless `HEAD` is judged for both findings files by the judged-head rule of `skills/mflib/judged.py`: equal to the `head:`, or past it by the scripts' own card commits alone.
`skills/mf-converge/SKILL.md` SHALL offer a **catch-up round**: when both findings files are clean and their `head:`
is an ancestor of `HEAD` but not `HEAD` and not judged, or after an answered halt, it runs one verify round over `head..HEAD`, with no pickup,
unless the selection is merges only, every merge replays by the fixed rules and no answered halt opened the run, when the round
is by rule and runs no worker.
**Merges and amends** are merges, and the person's, the rescue's or the supervisor's `docs(<id>): amend the change directory`
commits touching only `openspec/changes/<id>/`. When the selection is merges and amends only, or the run follows an answered
halt, the run SHALL count its own rounds: one judge round and at most one fix round, then a halt, with `round:` carrying on past
three. Any other selection SHALL count against the cap of three.
When that range holds a merge of the default branch, the round SHALL judge the merge by its
`git show --remerge-diff`, and the range's other commits by their own diff, not the changes the merge brought in.

#### Scenario: The release compares HEAD with the judged head, and converge names the catch-up round
- **WHEN** converge ran and `HEAD` is not judged for either findings file
- **THEN** `mf-release` halts, and names `/mf-converge` and its catch-up round as the next act

#### Scenario: Converge catches up
- **WHEN** both findings files are clean and their `head:` is an ancestor of `HEAD` but not `HEAD`
- **THEN** `mf-converge` runs one verify round over `head..HEAD`, with no pickup
- **AND WHEN** the selection is merges only, and every merge replays by the fixed rules
- **THEN** the round is by rule: no freeze, no worker, no verify round, and no pickup

#### Scenario: The catch-up round judges a merge-in by what the merge decided
- **WHEN** the range `head..HEAD` holds a merge of the default branch whose conflicts were resolved by hand
- **THEN** the round's patch holds that merge's remerge-diff, not the default branch's changes
- **AND** a merge with no conflicts adds nothing to read, and the gate judges the combined tree

#### Scenario: A catch-up over merges only has its own count
- **WHEN** the last judged round is 3 and the selection is the integrate merge alone
- **THEN** `mf-converge` judges it as round 4, with no halt at the cap
- **AND WHEN** a blocking finding is still open after its one fix round
- **THEN** it halts with `cap reached`, and the stage reads `converge-halted`

#### Scenario: A catch-up over a merge and the person's amend has its own count
- **WHEN** the last judged round is 3 and the selection is the integrate merge and the person's amend of the change directory
- **THEN** `mf-converge` judges it in one Step 7 round as round 4, with no halt at the cap and no round by rule

#### Scenario: A rescue's amend at round 3 has its own count
- **WHEN** the last judged round is 3, Step 9 halted `amend needed`, and the selection is the rescue's amend of the change
  directory, carrying its `Rescue:` trailer
- **THEN** `mf-converge` judges it in one Step 7 round as round 4, with no halt at the cap and no round by rule

#### Scenario: A supervisor's amend has its own count
- **WHEN** the last judged round is 3, Step 9 halted `amend needed`, and the selection is the supervisor's amend of the change
  directory, carrying its `Supervisor:` trailer
- **THEN** `mf-converge` judges it in one Step 7 round as round 4, with no halt at the cap and no round by rule

#### Scenario: A late commit at the cap halts
- **WHEN** the last judged round is 3, no answered halt opened the run, and the selection holds a commit that is neither a merge
  nor an amend
- **THEN** `mf-converge` halts, naming the revert and the re-converge from round 1

### Requirement: An answered converge halt gets one amend round

Every converge `halt` line SHALL end `· head <sha>`, the `HEAD` it halted at. A converge halt other than a debt step's, or one naming an old lock, SHALL be **answered** when `HEAD` is past its head, a descendant that is not it, and either both findings
files' `head:` is that head, or a commit past it is an **amend**: one parent, the subject `docs(<id>): amend the change
directory`, and paths under `openspec/changes/<id>/` alone — the person's, the rescue's or the supervisor's. The scripts' card commits past the halt's head, by the judged-head rule, SHALL neither answer a halt nor stop an answer. `conduct.py`'s stage
SHALL then be `converge`, with no grant, and its converge check SHALL not read the old halt. A **halt before round 1** — a halt
other than a `verify: halt` in a run with no `start` line, not marked `· grant` — SHALL be void when `HEAD` is past its head, by
any commit, and SHALL be re-run when `HEAD` is its head: `conduct.py`'s stage SHALL be `converge` in both, and it SHALL start no
rescue for it. A run SHALL re-run a version once at the same head: one that halts before round 1 again SHALL stay out for the
rest of that run, a rejoin logging it still halted. Any other halt, and one whose head is no ancestor of `HEAD`, SHALL stand.

`skills/mf-converge/SKILL.md`, finding an answered halt, SHALL open a catch-up run marked `· amend` and run its catch-up round over
`<judged head>..HEAD`, the judged head being both findings files' `head:`, whatever their verdicts: the amend, the build's code
for a phase it added, and converge's own unverified fix. It SHALL open no new round 1 for it. Before the run's `start` line it
SHALL run each `Verify:` line the range adds to `tasks.md`, a ticked task's included, through `plan_check.py --only` under the
sandbox, and halt `verify failed — <sub-task ids>` when one fails, or `plan check: <lines>` when the plan check cannot run to its end; the run SHALL skip what a plan check skips — a `**HALT
CHECK**` sub-task's command, a command of a `**HUMAN` phase and a command naming `plan_check.py` — and SHALL run the rest
through the plan check's own runner. The run SHALL count its own rounds: one judge round and at most one fix round, `round:`
carrying on past three;
a blocking finding open at its end SHALL halt `cap reached`. Conformance SHALL keep the full plan in its reading set, and its
stale-claim pass SHALL search the whole tree for each claim the amend changes. Finding a halt before round 1, it SHALL open a
plain new run, with no mark, as a fresh invocation does, save after a catch-up run, where a new run of the same mark runs the
catch-up round again. A run marked `· grant` that resumes SHALL stay a granted round.

#### Scenario: A gate red before round 1
- **WHEN** converge halts on a red gate before round 1 at head H, writing no `start` line, and the person asks a live run to take
  it back with no new commit
- **THEN** the run takes it back, and converge runs again in a plain new run
- **AND WHEN** it halts before round 1 again in that run
- **THEN** it stays out for the rest of the run, and a rejoin logs it still halted
- **AND WHEN** a commit past H follows
- **THEN** its stage is `converge`

#### Scenario: A two-line amend after a halt
- **WHEN** converge halted `amend needed`, and the person commits a two-line amend of the change directory
- **THEN** a run converges it in a catch-up run marked `· amend`, with no grant, judging `<judged head>..HEAD` in one round
- **AND** no run restarts at `round: 1`, and the version releases in the same run

#### Scenario: A fix after a cap halt
- **WHEN** a version halted at the cap, and the person commits a fix on its branch
- **THEN** a run converges it in a catch-up run marked `· amend` over `<judged head>..HEAD`, with no grant and no new round 1

#### Scenario: A cap halt with no fix
- **WHEN** a version halted at the cap, and `HEAD` is the findings files' `head:`
- **THEN** its stage stays `converge-halted`
- **AND WHEN** the person rewrote the history, so the halted head is no ancestor of `HEAD`
- **THEN** its stage stays `converge-halted`
- **AND WHEN** the cap is a granted round's, in a run with no `start` line, and `HEAD` is its head
- **THEN** its stage stays `converge-halted`, and it is no halt before round 1

#### Scenario: A halt past the judged head
- **WHEN** converge halts after its own fix commit, so its head is not the findings files' `head:`, and an amend follows
- **THEN** its stage is `converge`, and the amend round's range starts at the files' `head:`, the fix in it
- **AND WHEN** only a commit other than an amend follows
- **THEN** its stage stays `converge-halted`

#### Scenario: A card commit past a halt
- **WHEN** a version halted at head `h` and only the scripts' card commit follows
- **THEN** its stage stays `converge-halted`

#### Scenario: An amend adding a phase
- **WHEN** an amend answering a converge halt adds an unticked phase after the last
- **THEN** the version builds that phase, and the amend round's range holds the build's commits

#### Scenario: An amended Verify that fails
- **WHEN** the range adds a `Verify:` line to a ticked task, and the command fails
- **THEN** converge halts `verify failed — <sub-task id>` before its `start` line, and any commit past that head answers it

#### Scenario: An amended Verify the plan check skips
- **WHEN** the range adds a `Verify:` line to a `**HALT CHECK**` sub-task whose command would fail
- **THEN** the command does not run, and converge halts nothing for it

#### Scenario: A granted round resumes
- **WHEN** a granted round dies after its `fix` line, and a re-run resumes it
- **THEN** it verifies and ends with no pickup

### Requirement: Converge bundles the debt cards on the diff's files

At each freeze, after `bundle.py`, converge SHALL run `skills/mf-converge/scripts/debt_match.py`, a command over `skills/mflib/debtfile.py`, given `<debt-folder> <old-file> <diff.patch> <debt-cards.md>`, which writes
`.minions/changes/<change-id>/debt-cards.md` whole: a `# Debt cards on the diff's files` title, then each card of
the pool, in full, whose **What it affects** field names in backticks a path the frozen patch changes, a `:<line>`
suffix dropped; `None.` when no card matches, or no card stands. No worker SHALL read the debt folder or the old file; the repeat
rule SHALL match the cards `debt-cards.md` holds. `debt_match.py` SHALL read the debt as the module reads it, following no link and refusing a byte that is not UTF-8, SHALL name each bad entry in its output and go on with the rest, SHALL refuse to write through a link, and SHALL exit 2,
writing nothing, when the folder or the old file cannot be opened, or the patch cannot be read; a freeze that gets a non-zero exit from it SHALL halt, naming `debt_match.py`, and SHALL NOT write an empty `debt-cards.md`.

#### Scenario: A card on a file the diff touches
- **WHEN** the pool holds a card whose **What it affects** names `` `src/a.py:12` `` and another naming `` `src/b.py` ``, and the
  patch changes `src/a.py` alone
- **THEN** `debt-cards.md` holds the first card in full and not the second

#### Scenario: No debt file
- **WHEN** no card stands in `.factory/debt/` and no `.minions/debt.md` stands
- **THEN** `debt-cards.md` reads `None.` under its title

#### Scenario: A bundle that is a link
- **WHEN** `debt-cards.md`, the debt cards beside the bundle, is a link
- **THEN** `debt_match.py` exits 2 naming it, and the link's target is unchanged

#### Scenario: A debt that is a link
- **WHEN** `.minions/debt.md` is a link
- **THEN** `debt_match.py` exits 2 naming it, and the freeze halts naming `debt_match.py`, with no empty `debt-cards.md`

#### Scenario: A bad byte in the debt
- **WHEN** `.minions/debt.md` holds a byte that is not UTF-8
- **THEN** `debt_match.py` exits 2 naming it, with no replacement character, and the freeze halts naming `debt_match.py`

#### Scenario: A bad entry among cards
- **WHEN** one card file of three is a link
- **THEN** `debt_match.py` names the link, matches the other two and exits 0

### Requirement: The release does not read the debt

`skills/mf-release/SKILL.md` SHALL NOT hold a release on deferred work. It SHALL name no per-version debt file.
A paydown change lists the card ids it closes under the `debt:` key of its `proposal.md` frontmatter, an older proposal's `backlog:` read the same:
`skills/mf-cut-change/SKILL.md` SHALL write that key, and `mf-release` SHALL delete exactly the card files of those ids from
`.factory/debt/` in the release commit, as [the release commit](#requirement-the-release-commit-pays-the-cards-and-the-copy-backs-it) says.

#### Scenario: The release names no per-version debt, and the paydown key is shared
- **WHEN** `mf-release` runs while the pool holds open cards the change does not list
- **THEN** it releases without reading or holding on them

#### Scenario: A paydown change is released
- **WHEN** the change's `proposal.md` lists card ids under `debt:`, or an older one's `backlog:`
- **THEN** `mf-release` deletes exactly those cards' files in the release commit

### Requirement: The release reads the findings files' frontmatter and card lines

`skills/mf-release/SKILL.md` SHALL read, of each findings file, its frontmatter, to the closing `---`, and, by one `grep`,
its cards' title, **Priority** and **Status** lines and each line naming `inconclusive`; it SHALL read no other part of the
file. Its preconditions on the findings files — each file's `verdict`, every blocking card `verified` or `accepted`, and `head:`
judged at `HEAD` by the judged-head rule — SHALL be judged from those lines alone, and its report's `inconclusive` sections named from them.

#### Scenario: A clean converge
- **WHEN** both findings files say `verdict: clean` with `head:` at `HEAD`, and each blocking card's Status reads `verified`
- **THEN** the release passes those preconditions, having read each file's frontmatter and the `grep`'s lines alone

#### Scenario: A blocking card accepted
- **WHEN** both findings files say `verdict: clean` with `head:` at `HEAD`, and a blocking card's Status reads `accepted`
- **THEN** the release passes those preconditions, as converge does

#### Scenario: A blocking card not verified
- **WHEN** the adversarial file says `verdict: clean`, and a card whose Priority reads `high · adversarial · stability` has
  the Status `fixed`
- **THEN** the release halts, naming that card

## REMOVED Requirements

### Requirement: Every worktree shares the primary's run directory

**Reason:** The requirement held the debt lock, its break and the rename of an old `backlog.md`, which leave with the lock.
**Migration:** `Every worktree resolves one run directory` carries the run directory, the change folder and the old layout's move, and the lock has no successor.

### Requirement: Converge keeps deferred work in one repository debt file

**Reason:** The debt is no longer one file `.minions/debt.md` under a heading a change; it is one file a card under `.factory/debt/`.
**Migration:** `Converge keeps deferred work as cards under .factory/debt/` carries the rule, its scenarios and the pickup, written to the folder.

### Requirement: One module writes and parses the debt file

**Reason:** The module no longer holds a lock, a one-file filing or a clear of a heading; the file it parsed is the old fallback.
**Migration:** `One module reads and writes the debt cards` carries the card's shape and the readers, and `A debt card is a committed file read by strict rules` the reads; the lock has no successor.
