## ADDED Requirements

### Requirement: One module spells the halt kinds' words

`skills/mflib/halts.py` SHALL hold, each once, the words of the halt kinds `cap reached`, `amend needed`, `verify: halt`, `usage limit`, `re-plan`, `semantic conflict`, `release: drop — `, `release: resume — ` and `cut_check: halt — `, a builder for each text a script writes, the lead of the `final` halt, the leads of the debt step and the pattern of a worker's halt. A script SHALL build a halt's text through the home. A consumer SHALL test a halt through the home's words and its predicate `holds`, for a word anywhere in the text, or `leads`, for a word at its start, in the mode it tested in before, so that no halt changes its route. The conductor's cause table SHALL build its rows for `usage limit`, `amend needed`, `cap reached`, `re-plan` and `verify: halt` from the home's words, and `findings.halt_ids` SHALL read the card ids after the home's `amend needed — `.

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

## MODIFIED Requirements

### Requirement: The gate holds the structure rules

`make gate` and `make check` SHALL run `tests/test_structure.py`, which holds the structure rules over every Python file under `skills/` and `scripts/`. A script SHALL name only a file of its own folder, a file of the shared home, or — the conductor alone — a station's script. No script SHALL take a name starting with `_` from a file it names. The files a script names SHALL make no cycle. `sandbox-exec`, `bwrap`, `caffeinate`, `sysctl` and `ps` SHALL be named only in the files the test lists and in the port, `skills/mflib/platform.py`. No string constant outside `skills/mflib/layout.py` SHALL equal `.minions` or start with `.minions/`, unless the test lists the file and the name. No string constant outside `skills/mflib/layout.py` SHALL contain `.mf-ship-origin` or equal `XDG_CONFIG_HOME`, `XDG_DATA_HOME` or `XDG_STATE_HOME`, and the test SHALL list no such site. No string constant outside `skills/mflib/` SHALL equal `status_log.md` or the name of a mark of `skills/mflib/marks.py`, contain `## Run`, contain `# Ship run`, contain the run log's clock, `\d\d:\d\d:\d\d` or `(\d\d):(\d\d):(\d\d)`, or contain `- **` or `- \*\*`, the head of a card, unless the test lists the file and the name; a string that only contains a mark's name, and a name the module builds, are not held. No literal tuple, set or list outside `skills/mflib/` SHALL hold two or more strings that are all values of one table of `skills/mflib/line.py`, unless the test lists the file and the items. No string constant outside `skills/mflib/` SHALL contain the head of a commit subject — `amend the change directory`, `land the change directory`, `chore(release): `, `chore(integrate): merge`, `chore(stack): merge`, `): simplify` or `file the debt cards` — or `trailers:key=`, unless the test lists the file and the head. No string constant outside `skills/mflib/` SHALL contain the words of a halt kind — `cap reached`, `amend needed`, `verify: halt`, `usage limit`, `re-plan: `, `semantic conflict`, `release: drop — `, `release: resume — ` or `cut_check: halt — ` —, unless the test lists the file and the words. A script that loads the shared home SHALL load it after the seed line its folder fixes: the same line in each script under `skills/`, and under `scripts/` the one that reaches `skills/` from the file's depth. Every Python file under `skills/` SHALL match a path glob of the threat model's `## Surfaces`. `docs/modules.md` SHALL hold one row for each of those files, with its layer and the files it names, and no row for a file that is gone. The rules for loads, names, cycles, OS commands, state paths, formats, lists, subjects and halts SHALL each carry a list of today's exceptions in the test, and a listed exception that no longer exists SHALL fail the test.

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

#### Scenario: A halt kind's words outside the home
- **WHEN** a script outside `skills/mflib/` holds a string constant, or the part of an f-string, that contains `cap reached` or `release: drop — `, and the file and the words are on no exception list
- **THEN** the halts rule fails naming the file and the words
- **AND WHEN** `skills/mflib/halts.py` holds them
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

### Requirement: The run log's lines carry a build's phase, the load and a halt's cause

`conduct.py` SHALL write a build worker's spawn line with its phase right after the station word — `spawn — build · phase <n> · model …`, `spawn — build · close · model …` and `spawn — build · repair · model …` — for the build station's three kinds of worker, and the spawn line of no other station SHALL carry a phase. Every spawn and finish line the conductor writes, the converge script's pair among them, SHALL end ` · load <n>`, the 1-minute load to one decimal, and SHALL leave the field out where the load cannot be read.

Every halt line of a version or of the run, the `final` halt and the line of a conductor crash among them, SHALL end ` · cause <word>`, `<word>` one of `plan-text`, `gate-red`, `check-red`, `worker`, `limit`, `probe`, `merge`, `cut`, `amend`, `cap`, `human`, `release` and `run`, or `other` for a halt that fits none. The run's closing summary line and the person's stop line SHALL carry no cause. A halt SHALL be classed by the start of its reason before its other words, so text a worker wrote after `check fail` is never read as a cause. A converge halt, whether written as a stage text or as `converge check fail — the status log halts: <text>`, SHALL be classed by the words of its text: `cap reached` by `cap`, `amend needed` by `amend`, a worker's exit or timeout by `worker`, `verify: halt` by `plan-text`, a red gate by `gate-red` and a usage limit by `limit`, and any other by `other`; a rescue's diagnosis, a missing worktree and a `waiting` stage SHALL be `other`. The words of `cap reached`, `amend needed`, `verify: halt`, `usage limit` and `re-plan` that classing reads SHALL be the home's, `skills/mflib/halts.py`.

#### Scenario: A phase, the close and the repair
- **WHEN** the conductor spawns a build worker for phase 3, for the close, and for the repair of a red gate
- **THEN** the spawn lines read `build · phase 3 · model …`, `build · close · model …` and `build · repair · model …`
- **AND** a release's spawn line holds no phase

#### Scenario: The load on a spawn and a finish
- **WHEN** a worker runs and the converge script runs
- **THEN** each spawn and finish line of both ends ` · load <n>`, one decimal
- **AND WHEN** the machine gives no load
- **THEN** the lines end as they did before

#### Scenario: A halt of each cause
- **WHEN** a version halts on a worker's exit, a red gate, a failed check, a usage limit, a plan text, a merge, a release, a human phase, a cap, an amend and a cut, and the probe and a crash halt the run
- **THEN** each halt line ends ` · cause <word>` of its row in the list
- **AND** a halt that fits none ends ` · cause other`

#### Scenario: A worker's text after a failed check
- **WHEN** a build check fails and its reason quotes a worker's text holding `usage limit`
- **THEN** the halt line ends ` · cause check-red`

#### Scenario: An integrate red gate and a probe's limit
- **WHEN** a version stops at `integrating — red gate`, and a probe halts on `codex limited until`
- **THEN** the first ends ` · cause gate-red` and the second ` · cause limit`

#### Scenario: The final halt, the closing line and the stop line
- **WHEN** a version ends on its first halt, the run closes, and a person stops a run
- **THEN** the `final — needs <action> · <reason>` line ends with the cause of that reason
- **AND** the closing `run · halt — halted … · released …` line and the `halt — stopped by the person` line carry no cause
