## ADDED Requirements

### Requirement: One module spells the commit subjects and trailers

`skills/mflib/commits.py` SHALL hold, each once, the subject of the amend of a change directory, the cut's land, the release, the integrate merge, the stacked merge, the debt commit, the simplify commit and the run-state move, the one pattern of the release subject, the trailer keys `Change`, `Rescue`, `Supervisor`, `Decided-by` and `Plan-text`, the `Decided-by` values `rescue` and `supervisor`, and the marker of a merge body's `test fixed` line. A script SHALL build a subject through the home and read one by equality against the home's builder; `release.py`, `conduct.py` and `integrate.py` SHALL read the release subject by its one pattern. `tests/test_contracts.py` SHALL fail when a skill's prose does not hold a subject or trailer of the home, written at `<change-id>`. `skills/mflib/marks.py` SHALL build a section of the integrate note, and the checker probe's seeded spec SHALL be a file of `skills/mf-ship/assets/` that `conduct.py` reads.

#### Scenario: One text for a subject
- **WHEN** converge, `gate_check.py` and `conduct.py` each read the amend of change `0001-todo`
- **THEN** each compares the commit's subject with `commits.amend("0001-todo")`, which is `docs(0001-todo): amend the change directory`

#### Scenario: A release subject with more after the tag
- **WHEN** a commit says `chore(release): v0.2.0 and more`, or `chore(release): next`
- **THEN** `release.py`, `conduct.py` and `integrate.py` each read no release commit

#### Scenario: A prose example and the home
- **WHEN** a skill's prose holds `docs(<change-id>): amend the change directory` and the home builds `docs(<change-id>): amend the change directory` at `<change-id>`
- **THEN** `tests/test_contracts.py` passes
- **AND WHEN** the home's text changes and the prose does not
- **THEN** the test fails naming the skill file and the subject

#### Scenario: The integrate note's section
- **WHEN** the default branch moved a requirement of the delta and `conduct.py` writes `integrate.md`
- **THEN** each section of the note is the text `marks.note_text` builds, the designs of the commits that moved it joined by `, `

#### Scenario: The probe's seeded spec
- **WHEN** the checker probe builds its fixture repository
- **THEN** the spec its change adds is the text of `skills/mf-ship/assets/probe-spec.md`

## MODIFIED Requirements

### Requirement: The release assigns the version

`skills/mf-release/SKILL.md` SHALL have `release.py pre` read `bump:` from the change's `proposal.md`, halting on anything but `minor` or
`patch`, and print `<tag>` from `skills/mf-release/scripts/next_tag.py`, which SHALL print the next tag after the
highest `vX.Y.Z` tag the default branch holds merged, a local tag on no branch read as none, or `v0.1.0` when there is none. `release.py finish` SHALL write `version:` into the proposal it archives, before
it collects metrics. `conduct.py` SHALL read a released version's tag from the branch tip's `chore(release): vX.Y.Z`, the one pattern of `skills/mflib/commits.py` that `release.py` and `integrate.py` read too, so that a subject with a tag not of the form `vX.Y.Z`, or with more after it, is no release commit. It
SHALL pass the release check only when that tag's commit is the tip and, with an `origin`, origin's tag is on that
tip, and SHALL hold no number before it.

#### Scenario: A minor after v0.40.0
- **WHEN** the highest tag is `v0.40.0` and the proposal says `bump: minor`
- **THEN** the release tags `v0.41.0` and the archived proposal holds `version: v0.41`

#### Scenario: A patch after v0.40.0
- **WHEN** the highest tag is `v0.40.0` and the proposal says `bump: patch`
- **THEN** the release tags `v0.40.1` and the archived proposal holds `version: v0.40.1`

#### Scenario: A repository with no version tag
- **WHEN** no tag has the form `vX.Y.Z`
- **THEN** `next_tag.py` prints `v0.1.0`

#### Scenario: A stray local tag
- **WHEN** the default branch holds `v0.9.0`, a local `v0.10.0` is on no branch, and the proposal says `bump: patch`
- **THEN** `next_tag.py` prints `v0.9.1`

#### Scenario: A draft page before the release
- **WHEN** the build draws its metrics page and `proposal.md` holds no `version:`
- **THEN** the page reads `unreleased`, and compares with the highest tracked release

#### Scenario: A tip that names no version
- **WHEN** a branch's tip says `chore(release): next`
- **THEN** `conduct.py` reads no tag from it

### Requirement: The gate holds the structure rules

`make gate` and `make check` SHALL run `tests/test_structure.py`, which holds the structure rules over every Python file under `skills/` and `scripts/`. A script SHALL name only a file of its own folder, a file of the shared home, or — the conductor alone — a station's script. No script SHALL take a name starting with `_` from a file it names. The files a script names SHALL make no cycle. `sandbox-exec`, `bwrap`, `caffeinate`, `sysctl` and `ps` SHALL be named only in the files the test lists and in the port, `skills/mflib/platform.py`. No string constant outside `skills/mflib/layout.py` SHALL equal `.minions` or start with `.minions/`, unless the test lists the file and the name. No string constant outside `skills/mflib/layout.py` SHALL contain `.mf-ship-origin` or equal `XDG_CONFIG_HOME`, `XDG_DATA_HOME` or `XDG_STATE_HOME`, and the test SHALL list no such site. No string constant outside `skills/mflib/` SHALL equal `status_log.md` or the name of a mark of `skills/mflib/marks.py`, contain `## Run`, contain `# Ship run`, contain the run log's clock, `\d\d:\d\d:\d\d` or `(\d\d):(\d\d):(\d\d)`, or contain `- **` or `- \*\*`, the head of a card, unless the test lists the file and the name; a string that only contains a mark's name, and a name the module builds, are not held. No literal tuple, set or list outside `skills/mflib/` SHALL hold two or more strings that are all values of one table of `skills/mflib/line.py`, unless the test lists the file and the items. No string constant outside `skills/mflib/` SHALL contain the head of a commit subject — `amend the change directory`, `land the change directory`, `chore(release): `, `chore(integrate): merge`, `chore(stack): merge`, `): simplify` or `file the debt cards` — or `trailers:key=`, unless the test lists the file and the head. A script that loads the shared home SHALL load it after the seed line its folder fixes: the same line in each script under `skills/`, and under `scripts/` the one that reaches `skills/` from the file's depth. Every Python file under `skills/` SHALL match a path glob of the threat model's `## Surfaces`. `docs/modules.md` SHALL hold one row for each of those files, with its layer and the files it names, and no row for a file that is gone. The rules for loads, names, cycles, OS commands, state paths, formats, lists and subjects SHALL each carry a list of today's exceptions in the test, and a listed exception that no longer exists SHALL fail the test.

#### Scenario: A load the map does not declare
- **WHEN** a script names a file of another station that its row in `docs/modules.md` does not list
- **THEN** `tests/test_structure.py` fails naming both files, and the gate is red

#### Scenario: A station loads a station
- **WHEN** a station's script names a script of another station and the pair is on no exception list
- **THEN** the loads rule fails naming the pair

#### Scenario: A private name crosses a file
- **WHEN** a script reads `_name` from a file it names and the pair is on no exception list
- **THEN** the names rule fails naming the file and the name

#### Scenario: A cycle
- **WHEN** two scripts name each other and the cycle is on no exception list
- **THEN** the cycles rule fails naming the files of the cycle

#### Scenario: An OS command outside its files
- **WHEN** a script outside the listed files and the port names `caffeinate` or `bwrap`
- **THEN** the OS-command rule fails naming the file and the command
- **AND WHEN** the port names it
- **THEN** the rule passes

#### Scenario: A state path joined outside the layout module
- **WHEN** a script outside `skills/mflib/layout.py` holds a string constant equal to `.minions`, or one that starts with `.minions/`, and the file is on no exception list
- **THEN** the state-path rule fails naming the file and the name
- **AND WHEN** `skills/mflib/layout.py` holds it
- **THEN** the rule passes

#### Scenario: The home folder's name outside the layout module
- **WHEN** a script outside `skills/mflib/layout.py` holds a string constant that contains `.mf-ship-origin`
- **THEN** the state-path rule fails naming the file and the name, whatever the test lists
- **AND WHEN** `skills/mflib/layout.py` holds it
- **THEN** the rule passes

#### Scenario: An XDG variable's name outside the layout module
- **WHEN** a script outside `skills/mflib/layout.py` holds a string constant equal to `XDG_CONFIG_HOME`, `XDG_DATA_HOME` or `XDG_STATE_HOME`
- **THEN** the state-path rule fails naming the file and the name, whatever the test lists
- **AND WHEN** `skills/mflib/layout.py` holds it
- **THEN** the rule passes

#### Scenario: A format name outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant equal to `status_log.md`, or one that contains `## Run`, and the file and the name are on no exception list
- **THEN** the format rule fails naming the file and the name
- **AND WHEN** a file of `skills/mflib/` holds it
- **THEN** the rule passes

#### Scenario: A card head outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant that contains `- **` or `- \*\*`, and the file and the name are on no exception list
- **THEN** the format rule fails naming the file and the name
- **AND WHEN** `skills/mflib/findings.py` holds it
- **THEN** the rule passes

#### Scenario: A run log's name outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant that contains `# Ship run`, or the run log's clock in either spelling, and the file and the name are on no exception list
- **THEN** the format rule fails naming the file and the name
- **AND WHEN** `skills/mflib/runlog.py` holds it
- **THEN** the rule passes

#### Scenario: A mark's name outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant equal to `build.done`, and the file and the name are on no exception list
- **THEN** the format rule fails naming the file and the name
- **AND WHEN** `skills/mflib/marks.py` holds it
- **THEN** the rule passes

#### Scenario: A message that contains a mark's name
- **WHEN** a script outside `skills/mflib/` holds a string constant that contains `build.done` among other words
- **THEN** the format rule passes

#### Scenario: A list of the line's words outside the home
- **WHEN** a script outside `skills/mflib/` holds a literal tuple, set or list of two or more strings that are all values of one table of `skills/mflib/line.py`, and the file and the items are on no exception list
- **THEN** the lists rule fails naming the file and the items
- **AND WHEN** the script binds its list to the table of the home instead
- **THEN** the rule passes

#### Scenario: A commit subject outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant, or the part of an f-string, that contains `amend the change directory` or `trailers:key=`, and the file and the head are on no exception list
- **THEN** the subjects rule fails naming the file and the head
- **AND WHEN** `skills/mflib/commits.py` holds it
- **THEN** the rule passes

#### Scenario: A load of the home with no seed
- **WHEN** a script under `skills/` imports `mflib` and the statement before that import is not the seed line
- **THEN** the seed rule fails naming the script

#### Scenario: A load of the home from scripts with no seed
- **WHEN** a script under `scripts/` imports `mflib` and no seed line of its depth stands before the import
- **THEN** the seed rule fails naming the script

#### Scenario: A file on no surface
- **WHEN** a Python file under `skills/` matches no glob of the threat model's surfaces
- **THEN** the surfaces rule fails naming the file

#### Scenario: A file with no row
- **WHEN** a Python file under `skills/` has no row in `docs/modules.md`
- **THEN** the map rule fails naming the file
- **AND WHEN** a row names a file that is gone
- **THEN** the map rule fails naming the row

#### Scenario: A stale exception
- **WHEN** a listed exception no longer exists in the tree
- **THEN** the rule that lists it fails naming the exception, so a list only shrinks
