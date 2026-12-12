## ADDED Requirements

### Requirement: One module holds the git runner

`skills/mflib/git.py` SHALL hold `run`, `Unavailable`, `NO_HOOKS` and `RUN_OPTIONS`, and import the standard library and `skills/mflib/line.py` alone. `run(cwd, *args, env=None, timeout=...)` SHALL run `git` with `NO_HOOKS` before `args` in `cwd`, with `GIT_NO_LAZY_FETCH=1` over the environment it is given, else this process's, its output read as UTF-8 with a byte that is no UTF-8 replaced, and the timeout of `GIT_TIMEOUT` of `skills/mflib/line.py` unless a caller passes its own. It SHALL return the finished process whatever its exit, and SHALL raise `Unavailable` for a missing git, `git is missing`, and for a timeout, `git <command> timed out`, and no other error of the call. `NO_HOOKS` and `RUN_OPTIONS` SHALL stand once under `skills/`, in this module. The conductor's `_run` and integrate's `_run` SHALL call `run` and turn `Unavailable` into their own `Stop` with exit 2, each text as it was before.

#### Scenario: A missing git
- **WHEN** `run` is called and no `git` stands on the path
- **THEN** it raises `Unavailable` with `git is missing`
- **AND** the conductor's `_run` stops with exit 2 and `conduct: cannot run — git is missing`, and integrate's with `integrate: cannot run — git is missing`

#### Scenario: A git that runs long
- **WHEN** a call outlives its timeout
- **THEN** `run` raises `Unavailable` with `git <command> timed out`, `<command>` the first argument
- **AND** the conductor's `_run` stops with exit 2 and `conduct: cannot run — git <command> timed out`

#### Scenario: A byte that is no UTF-8
- **WHEN** git prints a byte that is no UTF-8
- **THEN** the output holds U+FFFD in its place and no error is raised

#### Scenario: A hook a worker plants
- **WHEN** a `post-commit` hook stands in the repo and `run` makes a commit
- **THEN** the hook does not run

#### Scenario: One copy of each constant
- **WHEN** the tree under `skills/` is searched for a line that sets `NO_HOOKS` or `RUN_OPTIONS`
- **THEN** only `skills/mflib/git.py` holds one

## MODIFIED Requirements

### Requirement: The ship station takes cut versions to the default branch

`skills/mf-ship/SKILL.md`, run in the primary checkout of a repo whose `AGENTS.md` declares `Worktrees:`, SHALL take
every open version to the default branch: build, then converge, for every open version at once; then, one version
at a time, in the order they are ready, integrate when its base moved, converge's catch-up round, and release with
`merge=yes`. Converge SHALL run for every version whose models file does not say `[converge] skip = true`. A version whose
models file says it SHALL go from its build to integrate, when its base moved, and to release, with no converge worker and no
catch-up round, and `conduct.py` SHALL log `converge skipped — plan` once for it. Each station SHALL run as a fresh agent process of the executor the models
file names for it, or of the executor running `mf-ship`, in the version's worktree — integrate in the primary — with the model `.minions/changes/<change-id>/models.toml`
names for it, or the executor's default. A worker SHALL run in an OS sandbox, Claude Code's or Codex's workspace-write, its writes reaching the primary and
each open worktree and nothing outside them, under `conduct.py`'s allowlist on Claude Code, extended by `AGENTS.md`'s `Ship
tools:` line, its prompt carrying the shell rules, and SHALL never run with permission prompts bypassed. A denial SHALL
not halt a version by itself: the station's check decides, and the report lists every denial. Starting `mf-ship` SHALL be the person's yes to every
merge and push of the run. `conduct.py` SHALL run its own git through the runner of the shared home, `skills/mflib/git.py`, with hooks and `core.fsmonitor` off, so a hook a worker
plants does not run at the conductor's rights. At a run's start, a version whose branch holds nothing past its cut commit,
and whose base the default branch has passed, SHALL get the default branch merged in, as a dependent does; a version with
more, an unticked phase, no merge open and no `stacked-on`, whose base the default branch passed changing a gate makefile, `AGENTS.md`,
`CODING_STANDARDS.md` or `CONTRIBUTING.md`, SHALL get the default branch merged in when the merge is clean or its conflicts
are all paths `integrate.py`'s `changelog`, `decisions` and `delta` rules settle, and SHALL else halt, naming the files and
`git -C <tree> merge <default>`, or, when the merge is clean and its `decisions` rule halts, that halt and
`git -C <tree> merge --no-ff --no-commit <default>`; one
with an unticked phase and a merge open with no note SHALL halt, naming `git -C <tree> commit`, unless it is a
dependent whose merge `conduct.py` finishes; any other version SHALL go on from its stage. After a release's check passes, `conduct.py` SHALL
remove the version's worktree, without `--force`, keeping its branch, only when its path is `AGENTS.md`'s `Worktrees:`
path joined with the change id, logging the ignored paths it held, listed by name; a listing that fails SHALL keep the
worktree, logged, and a refusal SHALL be logged, never forced.

#### Scenario: A worker plants a hook
- **WHEN** a `post-commit` hook stands in the repo and `conduct.py` commits a dependent's merge
- **THEN** the hook does not run on that commit

#### Scenario: Two cut versions ship
- **WHEN** two versions are cut, each in its own worktree, and `mf-ship` runs to the end
- **THEN** both are released, merged and pushed, the first ready first, the other integrated and judged by a
  catch-up round first, and only the primary is left

#### Scenario: A version whose plan skips converge
- **WHEN** a version's models file says `[converge] skip = true`, and its build is done
- **THEN** its stage is `integrate` while the default branch is not an ancestor of `HEAD`, else `release`, and no converge
  worker starts for it
- **AND** the run log holds `converge skipped — plan` for it once
- **AND WHEN** integrate's merge moves `HEAD`
- **THEN** the version goes on to release with no catch-up round

#### Scenario: A ready version ships past a slow one
- **WHEN** two versions run and the lower id is still building when the higher is ready
- **THEN** the higher is released first, and takes the lower number

#### Scenario: A worker runs a command off the list
- **WHEN** a build worker's command is denied by the allowlist and the build's check still passes
- **THEN** the run goes on, and the report lists the denial
- **AND WHEN** the build's check fails
- **THEN** the version halts, and its `halt` line names the denial

#### Scenario: No worktrees are declared
- **WHEN** `mf-ship` starts in a repo whose `AGENTS.md` declares no `Worktrees:`
- **THEN** it halts, naming the missing declaration, and starts no worker

#### Scenario: A version cut before main moved
- **WHEN** a version's branch holds only its cut commit, and the default branch has moved since
- **THEN** the run merges the default branch into it before its first worker, and builds on the merge
- **AND WHEN** the version's build has begun, and the default branch changed `Makefile` since its base
- **THEN** the run merges the default branch in when the merge is clean or conflicts only in `CHANGELOG.md`, and builds on
  the merge
- **AND WHEN** the merge conflicts in a path no rule settles
- **THEN** that version halts before its next worker, naming `Makefile` and the merge to run
- **AND WHEN** the merge is clean and its `decisions` rule halts
- **THEN** that version halts before its next worker, naming the rule's halt and
  `git -C <tree> merge --no-ff --no-commit <default>`
- **AND WHEN** every phase is ticked
- **THEN** the version goes on from its stage, and integrate merges the default branch in
- **AND WHEN** a phase is unticked and the merge is open in its worktree with no note
- **THEN** that version halts before its next worker, naming `git -C <tree> commit` to finish the merge
- **AND WHEN** the merge is open with its note
- **THEN** that version halts as `integrating`, naming the note
- **AND WHEN** the version's build has begun on its dependency's built head, `stacked-on` standing
- **THEN** the run merges nothing into it until its dependency releases

#### Scenario: A released worktree
- **WHEN** a release's check passes under `mf-ship`
- **THEN** the version's worktree is gone and its branch kept, and the run logs the ignored paths it held
- **AND WHEN** git's worktree entry names a path other than the `Worktrees:` path joined with the change id
- **THEN** nothing is removed, and the run logs it
- **AND WHEN** the worktree's ignored paths cannot be listed
- **THEN** nothing is removed, and the run logs it

### Requirement: A catch-up over a merge the fixed rules reproduce is clean by recomputation

`skills/mf-integrate/scripts/integrate.py replay <merge>` SHALL rebuild the merge from its parents in a scratch worktree, settle
a conflicted `CHANGELOG.md` with the `changelog` rule, run the `decisions` rule on every merge, conflicted or clean, run the
`delta` rule, and exit 0 when `delta` names no requirement and the rebuilt tree equals the merge's tree, else 1. Its line SHALL
name each path a rule settled: one git left unmerged, and `docs/decisions.md` when the `decisions` rule renumbered. Its git SHALL
run through the runner of the shared home, `skills/mflib/git.py`: no hook, and no missing object fetched.
It SHALL exit 2, rebuilding nothing, for a commit without two parents or whose second parent the default branch does not hold.
`skills/mf-converge/SKILL.md`'s catch-up round SHALL first run *Catch-up scope*'s ancestry and parent checks, halting when one
fails, then run `replay` for each merge in its selection; when every merge replays and the selection holds nothing else, it SHALL
write both findings files `head: HEAD` and `verdict: clean` with a `## By rule` section naming each merge's paths, log
`round N · by rule — clean, <paths>`, dispatch no worker, and count the round within the merges-and-amends count. A selection
holding an amend — the person's, the rescue's or the supervisor's — and a run after an answered halt SHALL take the catch-up round
as before.

#### Scenario: A changelog the rule settled
- **WHEN** the integrate merge conflicted in `CHANGELOG.md` alone, settled by `integrate.py changelog`
- **THEN** the catch-up replays it, writes both findings files clean with `## By rule`, dispatches no worker, and the release
  passes its preconditions

#### Scenario: A decision renumbered in a cleanly merged file
- **WHEN** git merged `docs/decisions.md` with no conflict, and the integrate merge's `decisions` rule renumbered the branch's id
- **THEN** replay prints `replay: by rule — docs/decisions.md` and exits 0

#### Scenario: A merge and the person's amend
- **WHEN** the selection is a merge that replays and the person's amend of the change directory, and Step 1 passes
- **THEN** the catch-up writes no `## By rule`, and one Step 7 round dispatches conformance and adversarial over the selection

#### Scenario: A merge and the rescue's amend
- **WHEN** the selection is a merge that replays and the rescue's amend of the change directory, carrying its `Rescue:` trailer
- **THEN** the catch-up writes no `## By rule`, and one Step 7 round dispatches conformance and adversarial over the selection

#### Scenario: A merge and the supervisor's amend
- **WHEN** the selection is a merge that replays and the supervisor's amend of the change directory, carrying its `Supervisor:`
  trailer
- **THEN** the catch-up writes no `## By rule`, and one Step 7 round dispatches conformance and adversarial over the selection

#### Scenario: A merge someone judged
- **WHEN** the merge holds a hunk the integrator resolved as a union, a person's resolution, a test edited, or a requirement
  the delta edits that the default branch changed, the delta changing or removing a line of the default branch's block
- **THEN** replay exits 1, and the catch-up round dispatches conformance and adversarial as before

#### Scenario: A merge of a commit the default branch does not hold
- **WHEN** the merge's second parent is not an ancestor of the default branch, though git merged it with no conflict
- **THEN** replay exits 2, and the catch-up halts, naming the merge, with no findings file written clean

### Requirement: Converge commits the cards once

In `finish`, after the last round, converge SHALL run its debt step in this order: delete the untracked card files whose ids it files or copies, left by an earlier try (its own qualified ids, its `·M` ids and the old file's ids outside the skip set); read the pool as a writer, any other untracked card being a bad entry; write its new cards and the copy, each once; delete a cleared card's file, a cleared id only the old file holds getting no file and being recorded as taken out; stamp the `debt` event; then commit the card paths alone, once, recorded by [the record](#requirement-the-scripts-record-their-debt-commits). It SHALL make no commit when nothing changed. The commit SHALL run git with `RUN_OPTIONS` of the shared home's `skills/mflib/git.py` — no hooks, no fsmonitor, no signer — take the repository's identity as the release commit does, and run `git commit --only -- <paths>`; an index holding any other path SHALL halt it. Immediately before its `git add`, converge SHALL call the guard its host gives: the conductor's host runs the git-config checks it runs before the release, and a converge by hand passes the same; a hand run's host with no guard SHALL be refused. A resume at the `debt` event SHALL run the write and the commit again, finding the cards `HEAD` holds and the record, so nothing is made twice. The **skip set** of the old file SHALL be the ids the branch's history ever added under the folder, the ids the default branch held and deleted, and the ids a record names as taken out by a commit that landed. The copy SHALL write the old file's cards whose ids are on no file of the tree and outside the skip set.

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

### Requirement: One rule judges a head

`skills/mflib/judged.py` SHALL hold one judged-head rule, which runs no git itself: it gives the git arguments it needs and reads their output, which each site runs, through the runner of `skills/mflib/git.py` or with its own git. A head SHALL be judged when it is the findings' `head:`, or when that head is its ancestor and every commit past it is no merge, is the scripts' by [the record](#requirement-the-scripts-record-their-debt-commits), and changes paths under `.factory/debt/` alone, compared case-exactly. A site SHALL resolve a short sha, a tag or a branch in `head:` to a full sha first, and two findings files at two heads SHALL stay unjudged. `release._converge`, `conduct._unjudged`, `conduct._answered`, `converge.unlocked`, `converge.answered` and `converge.behind` SHALL use it and no other compare of heads; `converge.frozen_of` and `release.pre`'s own head check SHALL not. `converge.select` SHALL pass over the scripts' card-only commits in a catch-up range and read the first-parent chain through them. At `_answered` and `answered`, which ask whether a commit answered a halt, the scripts' card-only commits past the halt's head SHALL neither answer it nor stop an answer.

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

### Requirement: The line's own words live once in the home

`skills/mflib/line.py` SHALL hold, each once, the stations and the subsets of them its readers take, the converge roles and each role's card-id prefix, the executors, the bump kinds, the phase ratings, the halt stages and the halt stages that need the person, the slug and change-id patterns, the git timeout, which the runner of `skills/mflib/git.py` takes as its default, and the ssh options of a remote call. A script SHALL bind each of these to the home's table, and SHALL hold no copy of its words, save a site the structure test lists. `skills/mf-ship/scripts/pin.py` SHALL load no conductor, and the scratch folder of a remote call SHALL be made by `skills/mflib/layout.py`. `skills/mf-converge/scripts/gate_check.py --change` SHALL refuse a value that is not a change id of the home's pattern, with exit 2.

#### Scenario: A reader's list is the home's subset
- **WHEN** the conductor, `brief_check.py` or `run.py` is loaded
- **THEN** its list of stations equals the subset of `skills/mflib/line.py` named for it, in the same order
- **AND** the stations of `review_metrics.py` are the home's stations followed by the home's mailbox checkers

#### Scenario: A role by its card prefix
- **WHEN** converge reads a pick that holds an `R` id and an `S` id
- **THEN** it reads the pick as adversarial, by the prefix map of the home

#### Scenario: The pin loads no conductor
- **WHEN** `skills/mf-ship/scripts/pin.py` makes a remote call
- **THEN** its scratch folder comes from `skills/mflib/layout.py`, its timeout and ssh options from `skills/mflib/line.py`, and it names no `conduct.py`

#### Scenario: A change id that is no change id
- **WHEN** `gate_check.py --change probe` runs
- **THEN** it exits 2 and prints `--change: not a change id: probe`

#### Scenario: One change-id pattern
- **WHEN** the queue, the conductor and each station read a change id
- **THEN** each reads the pattern of `skills/mflib/line.py`

#### Scenario: A foreign executor or bump
- **WHEN** `conduct.py` runs `run`, `cut`, `grant` or `agent` with an `--executor` the home does not list, or `cut` with a bump it does not list
- **THEN** it refuses the command
