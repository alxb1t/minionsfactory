## ADDED Requirements

### Requirement: A cut reserves its number on origin

`conduct.py cut` SHALL, while the repository has an `origin` whose URLs a run kept, read origin's `refs/heads/mf/changes/*` with the numbers it already reads, and SHALL reserve the number it takes by pushing `refs/heads/mf/changes/<NNNN>`, at the commit `refs/remotes/origin/<default>` names, with `--force-with-lease=refs/heads/mf/changes/<NNNN>:`, under the queue lock, and SHALL hold the number only when that push creates the branch: origin refuses a branch that stands at another commit, and a branch that already stands at that commit, which the push reads as up to date, SHALL count as refused. A reservation refused while origin lists that branch SHALL take the next number, at most eight times. An `origin` that a run kept and that cannot be read, a push refused while origin lists no such branch, and a `refs/remotes/origin/<default>` that is missing SHALL stop `cut` with exit 2, reserve nothing and write no reservation or queue entry. A repository with no `origin`, or one no run kept, SHALL reserve nothing on origin. The run SHALL delete `mf/changes/<NNNN>`, when it stands, once any push of the run lands the change's release merge on origin, and a delete that fails SHALL be logged and halt nothing. `.github/workflows/ci.yml` SHALL start no run on a push to a branch under `mf/changes/`.

#### Scenario: Two lines cut at once
- **WHEN** two clones of one origin each queue a cut and both read the same highest number
- **THEN** one reservation push creates the branch, the other is refused or finds the branch already at its commit, and that cut takes the next number

#### Scenario: Another line's reservation stands at the same commit
- **WHEN** origin lists `mf/changes/<NNNN>` at the commit this clone's `refs/remotes/origin/<default>` names, and its cut reaches `<NNNN>`
- **THEN** the push changes nothing on origin, the reservation counts as refused, and the cut takes the next number

#### Scenario: Origin cannot be read
- **WHEN** `origin` is kept and its read fails during a cut
- **THEN** `cut` exits 2, and no `cuts/` entry, queue entry or origin branch is written

#### Scenario: A repository with no origin
- **WHEN** a cut is queued in a repository with no `origin`
- **THEN** the number is taken from local state alone and nothing is pushed

#### Scenario: The release is pushed
- **WHEN** the run pushes a change's release to origin
- **THEN** it deletes `mf/changes/<NNNN>` on origin, and a refused delete is logged and halts nothing

### Requirement: A release reads origin before its merge

Under the merge lock the conductor SHALL read origin's default branch before `release.py pre`: fetch it, fast-forward the local default branch when it is behind, and make the local tag of each release origin holds, none moved. A default branch that moved SHALL send the version to integrate and the catch-up round. The conductor SHALL read origin again after `release.py finish` and before `release.py merge`: an origin default branch that is no ancestor of the release tip SHALL delete the release's own local tag first, then fast-forward and make the tags, and the version SHALL go back through `release.py pre`, which drops the tip, and integrate. `_origin_holds` SHALL hold by commit: a tag of origin, or origin's default branch, on this release commit, and a tag of the same name on another commit SHALL not hold it. An `origin` that cannot be read at either read SHALL leave the run offline, as *A run goes on while origin cannot be reached* says, and no tag SHALL be made then.

#### Scenario: Origin moved before pre
- **WHEN** another line pushed a release to origin after a version converged and before its release began
- **THEN** the local default branch fast-forwards, the version goes to integrate and its catch-up round, and `release.py pre` runs after

#### Scenario: Origin moved during the gate
- **WHEN** another line pushed a release to origin while `release.py finish` ran the gate
- **THEN** `release.py merge` does not run, the tip is dropped with its tag, and the version goes back to integrate

#### Scenario: Another line's tag of the same name
- **WHEN** origin lists `v0.140.0` on another line's release commit and this version's tip also names `v0.140.0`
- **THEN** origin does not hold this tip, and `release.py pre` may drop it

### Requirement: A release that loses the race to origin recovers

A push of the default branch that origin refuses, origin being readable, SHALL recover with no person, only for the push of a release a version's thread makes, when origin's default branch is no ancestor of the local default branch and the local default branch is past origin's by exactly this run's one release merge, whose second parent is the tip the version's worktree holds, and the primary and that worktree are clean. The conductor SHALL then reset the local default branch to origin's, delete the release's local tag, make the local tag of each release origin holds, and send the version through `release.py pre`, which drops the tip, then through integrate, the catch-up round and a release under the next version. This is the one exception to *A re-run recovers what a dead station left*, where a rejected push halts the run. `release.py pre` SHALL also drop a tip whose local tag names a release the default branch holds, and SHALL leave that tag, an exception to that requirement's halt on a tag the default branch holds. Any other refused push SHALL halt the run, as before. A version that loses three races in a row SHALL halt, naming them, and the run SHALL go on.

#### Scenario: A line pushes first
- **WHEN** another line pushes its release to origin's default branch between this run's merge and its push, and the local default branch is past origin's by this run's one release merge
- **THEN** the default branch is reset to origin's, the tag is deleted, the tip is dropped, and the version integrates, converges and releases again under the next version

#### Scenario: More than one release is unpushed
- **WHEN** the push is refused and the local default branch is past origin's by a commit that is not this run's one release merge
- **THEN** nothing is reset and the run halts at its refused push

#### Scenario: A tip's tag names another line's release
- **WHEN** a release tip's local tag names a release commit the default branch holds, and origin holds no commit of the tip
- **THEN** `pre` drops the tip and leaves the tag, and the stage reads `integrate`

#### Scenario: The third lost race
- **WHEN** one version loses a third race in a row
- **THEN** that version halts naming the races, and the run's other versions go on

## MODIFIED Requirements

### Requirement: A cut reserves its id against every open version branch

`skills/mf-cut-change/SKILL.md` SHALL take a change id only when its number is no other change's: not a number of any id under
`openspec/changes/` and `openspec/changes/archive/` on the default branch and on every branch named by a change id and not merged
into it, and not a number of any reservation in `.minions/cuts/`, the change's own id apart; an unattended cut SHALL instead find its own reservation there. A cut
by hand of an id whose reservation stands SHALL halt first with
`<id> is queued for the cut station: answer it in the brief, then conduct.py rejoin <id>`. It
SHALL take `bump=minor|patch`, write `bump:` into `proposal.md`'s frontmatter, and assign no number.

#### Scenario: Two cuts while one change is open
- **WHEN** a version branch holding change `0040-x` is not yet merged, and a second cut is asked for id `0040-y`
- **THEN** the cut halts: the id is taken by an open branch

#### Scenario: A cut by hand beside a queued cut
- **WHEN** `.minions/cuts/0041-q` stands, and a cut by hand is asked for id `0041-y`
- **THEN** the cut halts: the id is reserved

#### Scenario: A cut by hand of a queued id
- **WHEN** `.minions/cuts/0041-q` stands, and a cut by hand is asked for id `0041-q`
- **THEN** the cut halts with `0041-q is queued for the cut station: answer it in the brief, then conduct.py rejoin 0041-q`,
  and writes nothing

#### Scenario: A lower number is free
- **WHEN** `.minions/cuts/0044-q` stands, and a cut is asked for id `0043-y` that no other change holds
- **THEN** the id's check passes

### Requirement: One module spells the halt kinds' words

`skills/mflib/halts.py` SHALL hold, each once, the words of the halt kinds `cap reached`, `amend needed`, `verify: halt`, `usage limit`, `re-plan`, `semantic conflict`, `release: drop — `, `release: resume — `, `cut_check: halt — ` and `lost the race`, a builder for each text a script writes, the lead of the `final` halt, the leads of the debt step and the pattern of a worker's halt. A script SHALL build a halt's text through the home. A consumer SHALL test a halt through the home's words and its predicate `holds`, for a word anywhere in the text, or `leads`, for a word at its start, in the mode it tested in before, so that no halt changes its route. The conductor's cause table SHALL build its rows for `usage limit`, `amend needed`, `cap reached`, `re-plan` and `verify: halt` from the home's words, and `findings.halt_ids` SHALL read the card ids after the home's `amend needed — `.

#### Scenario: One text for a kind
- **WHEN** converge halts a cap with `R1` open, `release.py` resumes a release at `v0.2.0`, and `cut_check.py` fails one row
- **THEN** each reason is the text of the home's builder: `cap reached, R1 open`, `release: resume — v0.2.0` and `cut_check: halt — <row> — <why>`

#### Scenario: A consumer keeps its match
- **WHEN** a halt holds `cap reached` after other words
- **THEN** converge's reader, which tests the start of the text, takes it for no cap
- **AND** the conductor's reader, which tests the whole text, takes it for a cap

#### Scenario: The cause table reads the home
- **WHEN** a converge halt reads `amend needed — S1 · head a`, `cap reached, R1 open · head a`, `re-plan: R1`, `verify: halt — 1.1 · head a` or `converge worker exit 1 · stopped by a usage limit`
- **THEN** `cause_of` gives `amend`, `cap`, `cap`, `plan-text` and `limit`

#### Scenario: The card ids of an amend halt
- **WHEN** `findings.halt_ids` reads `halt — amend needed — R1, S2 · head a`
- **THEN** it gives `R1` and `S2`

#### Scenario: A lost race's text
- **WHEN** a version loses a race to origin at `v0.2.0`
- **THEN** the log line is the home's `raced` text, `lost the race — v0.2.0 dropped, back to integrate`
