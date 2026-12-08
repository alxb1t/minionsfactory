## ADDED Requirements

### Requirement: The line's own words live once in the home

`skills/mflib/line.py` SHALL hold, each once, the stations and the subsets of them its readers take, the converge roles and each role's card-id prefix, the executors, the bump kinds, the phase ratings, the halt stages and the halt stages that need the person, the slug and change-id patterns, the git timeout and the ssh options of a remote call. A script SHALL bind each of these to the home's table, and SHALL hold no copy of its words, save a site the structure test lists. `skills/mf-ship/scripts/pin.py` SHALL load no conductor, and the scratch folder of a remote call SHALL be made by `skills/mflib/layout.py`. `skills/mf-converge/scripts/gate_check.py --change` SHALL refuse a value that is not a change id of the home's pattern, with exit 2.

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

## MODIFIED Requirements

### Requirement: The gate holds the structure rules

`make gate` and `make check` SHALL run `tests/test_structure.py`, which holds the structure rules over every Python file under `skills/` and `scripts/`. A script SHALL name only a file of its own folder, a file of the shared home, or — the conductor alone — a station's script. No script SHALL take a name starting with `_` from a file it names. The files a script names SHALL make no cycle. `sandbox-exec`, `bwrap`, `caffeinate`, `sysctl` and `ps` SHALL be named only in the files the test lists and in the port, `skills/mflib/platform.py`. No string constant outside `skills/mflib/layout.py` SHALL equal `.minions` or start with `.minions/`, unless the test lists the file and the name. No string constant outside `skills/mflib/layout.py` SHALL contain `.mf-ship-origin` or equal `XDG_CONFIG_HOME`, `XDG_DATA_HOME` or `XDG_STATE_HOME`, and the test SHALL list no such site. No string constant outside `skills/mflib/` SHALL equal `status_log.md` or the name of a mark of `skills/mflib/marks.py`, contain `## Run`, contain `# Ship run`, contain the run log's clock, `\d\d:\d\d:\d\d` or `(\d\d):(\d\d):(\d\d)`, or contain `- **` or `- \*\*`, the head of a card, unless the test lists the file and the name; a string that only contains a mark's name, and a name the module builds, are not held. No literal tuple, set or list outside `skills/mflib/` SHALL hold two or more strings that are all values of one table of `skills/mflib/line.py`, unless the test lists the file and the items. A script that loads the shared home SHALL load it after the seed line its folder fixes: the same line in each script under `skills/`, and under `scripts/` the one that reaches `skills/` from the file's depth. Every Python file under `skills/` SHALL match a path glob of the threat model's `## Surfaces`. `docs/modules.md` SHALL hold one row for each of those files, with its layer and the files it names, and no row for a file that is gone. The rules for loads, names, cycles, OS commands, state paths, formats and lists SHALL each carry a list of today's exceptions in the test, and a listed exception that no longer exists SHALL fail the test.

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
