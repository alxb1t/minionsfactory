## ADDED Requirements

### Requirement: Mutants come from fixed operators, the same list for the same text

`skills/mf-mutate/scripts/operators.py` SHALL make the mutants of a Python text by fixed rules on syntax forms and tokens, with no file, process or `mflib` module and no name, string or number taken from a target. A mutant SHALL be a span of the text, its new text, the operator, its variant and the line its span starts on. The list SHALL be sorted by start, end, the operator's place in `OPERATORS`, the variant and the new text; of two mutants with one span and one new text the first SHALL be kept; two calls on one text SHALL give the same list. The scope SHALL be the whole file: module level, class level and nodes over several lines are mutated, a docstring never. A mutant whose span overlaps a docstring SHALL not be made. A text that `ast.parse` or `tokenize` rejects SHALL be refused as one that does not parse. The default set SHALL leave out `stmt_delete`, `empty_value`, `not_add` and `stmt_swap`.

#### Scenario: The same text twice
- **WHEN** one text is given to `generate` twice
- **THEN** the two lists are equal and sorted by start, end, the operator's place, the variant and the new text

#### Scenario: A docstring
- **WHEN** a text holds a docstring and a statement after it, and every operator runs
- **THEN** no span overlaps the docstring

#### Scenario: The default set
- **WHEN** a run names no `--operators`
- **THEN** no mutant of `stmt_delete`, `empty_value`, `not_add` or `stmt_swap` is made, and `--operators all` makes them

### Requirement: Each mutant runs in a scratch copy and no file of the target is written

`mutate.py` SHALL try each mutant in a scratch copy under the temporary folder: the tracked files as they stand, or, under `--commit <ref>`, a clone of the target set to that commit by its full id, detached; a ref that names no commit SHALL refuse. The span SHALL be applied to the decoded bytes of the file and the result written as bytes, and a `.py` file that does not parse after the edit SHALL be `invalid` and run no test. The tests SHALL run as `<python> -m pytest -x -q -p no:cacheprovider`, `<python>` the `--python`, else the settings' `python`, else `.venv/bin/python` under the target; where none is a file the run SHALL refuse and name the three. A signal SHALL end every test's process group and clear the copies, and a test past its limit SHALL be killed with its group and read `timeout`. The target's tracked and untracked paths SHALL be as before the run, save an `--out` the operator names inside it. A run of any form that meets an `OSError`, a git or npm call past its timeout or a signal SHALL end as one line `mutate: refused: <reason>` and exit 2, so that an exit of 1 means a survivor and nothing else.

#### Scenario: A run with a survivor leaves the target alone
- **WHEN** a run ends with a survivor
- **THEN** it exits 1 and `git status --short` in the target prints nothing

#### Scenario: A commit
- **WHEN** `--commit` names a commit and then a ref that names none
- **THEN** the first runs in a clone at that commit, and the second refuses with `mutate: refused:` and exits 2

#### Scenario: A mutant that does not parse
- **WHEN** an edit leaves a `.py` file that does not parse
- **THEN** its verdict is `invalid` and no test runs for it

#### Scenario: A full disk
- **WHEN** the out folder cannot be written
- **THEN** one line `mutate: refused:` is printed and the exit is 2

#### Scenario: No interpreter
- **WHEN** no `--python`, no settings' `python` and no `.venv/bin/python` under the target name a file
- **THEN** the run refuses, names `--python`, the settings key and the `.venv` path, and exits 2

### Requirement: An edits file is replayed in one copy

`mutate.py --edits <json>` SHALL replay each text edit of the file in one copy, by `pytest` or, for an entry of runner `vitest`, by `npm run test --` in the settings' `vitest` folder with its modules linked for that entry alone, and SHALL refuse a vitest entry where the modules or `npm` are missing. An entry with `equivalent` SHALL be printed with its reason and not run. The replay SHALL refuse `--workers`, `--cap` and `--full`, and SHALL write `results.tsv` only where `--out` is given.

#### Scenario: A replay with a survivor
- **WHEN** an entry's edit leaves its tests green
- **THEN** the run prints a line starting `survived`, then the path and line, and exits 1

#### Scenario: A flag of the lines form
- **WHEN** `--edits` is given with `--cap`
- **THEN** the run refuses and exits 2

### Requirement: A run resumes from its folder and refuses a changed list

A run of the lines form SHALL write, under `--out` or a new folder by the moment in the state folder, `run.json` — the commit or the words `working tree`, the interpreter, the tests, the limit and the operator set — `mutants.jsonl`, the list as generated with an id each, and `results.tsv`, one line for each ending of a mutant appended whole and synced by one writer under a lock. A run given a folder that holds these SHALL run only the ids with no line, the newest line of an id winning and a torn last line passed by; where `mutants.jsonl` or a value of `run.json` differs from this run's it SHALL refuse and name the folder, while `--full`, `--workers` and `--cap` may differ. The tally and the exit SHALL count every line the folder holds, those of earlier invocations included. The first line printed SHALL say what `run.json` says. 
#### Scenario: A resume
- **WHEN** a folder holds the results of two of five mutants and the same run starts on it
- **THEN** three mutants run, and each is run once

#### Scenario: A changed run
- **WHEN** the same folder is given with other tests named
- **THEN** the run refuses, names the folder and exits 2

### Requirement: A line stops at its first survivor, and `--full` runs the rest

By default the mutants left on a line of a file after its first survivor SHALL get the verdict `skipped` and run no test; a group, one file's line, SHALL go to one worker, whole and in order. `--full` SHALL run every mutant, and on a folder already thinned SHALL run the `skipped` ones. The tally SHALL count `skipped`, and with one or more its last line SHALL say that a line shows one survivor and `--full` shows all. The replay of an edits file SHALL not be thinned.

#### Scenario: Three mutants on one line
- **WHEN** three mutants stand on line 40 and the second survives
- **THEN** the third is `skipped` and runs no test, and the last line of the tally says a line shows one survivor

#### Scenario: Full over a thinned folder
- **WHEN** `--full` runs on a folder that holds a `skipped` mutant
- **THEN** that mutant runs and its newest line is its verdict

### Requirement: A cap ends a run and has its own exit

A run SHALL start a test for no more mutants than `--cap <n>`, else the settings' `cap`, else 2,000. At the cap it SHALL wait for the tests in flight, start no more and print one line with the count left out and the first file and line not reached. Its exit SHALL be 1 with a survivor, else 3.

#### Scenario: A cap with no survivor
- **WHEN** a run with `--cap 2` has more mutants and none survives
- **THEN** it prints the count left out and the first file and line not reached, and exits 3

### Requirement: A canary refuses tests that do not load the target

Before the first mutant of a `.py` target of the lines form, the run SHALL write that target in its first copy with one raising line put first and run the target's tests once; an exit of 0 SHALL refuse the run and name the target. `--no-canary` SHALL leave the check out. The replay and the turns SHALL run no canary.

#### Scenario: Tests that load another checkout
- **WHEN** the tests import the target from another place than the copy
- **THEN** the canary run exits 0 and the run refuses, naming the target

#### Scenario: A target read as text
- **WHEN** the tests read the target as text and `--no-canary` is given
- **THEN** no canary runs and the mutants run

### Requirement: The settings refuse each bad file, and a missing file is the defaults

`mutate.py` SHALL read `mutate.toml` once, from the path `layout.mutate_file()` gives, through `statefile.read_bytes` with a limit of one byte over 65,536. A missing file, `FileNotFoundError` alone, SHALL be the defaults. A link, a name that is no file, a result over 65,536 bytes, bytes that are not UTF-8, text that is not TOML, a key the tool does not know, or a value of the wrong kind, a true or false where a number is asked included, SHALL refuse the run, name the file and the key and exit 2. Rows `[[repo]]` with `path` SHALL match the target's resolved path and set `python`, `linked`, `all`, `pytest`, `vitest`, `workers`, `timeout` and `cap`; a row for another path SHALL be passed by. A flag SHALL win over the row, and the row over the default. The state folder of a run SHALL be `layout.mutate_dir()`.

#### Scenario: A wrong kind
- **WHEN** a row holds `workers = "two"`
- **THEN** the run refuses, names the file and `workers`, and exits 2

#### Scenario: A row for another repository
- **WHEN** the file's one row names another path
- **THEN** the run uses the defaults

#### Scenario: A flag over a row
- **WHEN** a row sets `cap` and `--cap` is given
- **THEN** the flag's value is the cap

### Requirement: The turns list the tests a patch turns

`mutate.py --turns <patch> --tests <tests>` SHALL make the copy, run the tests once without `-x` and refuse unless they are green, apply the patch with `git apply` in the copy and refuse where it does not apply, run the tests again without `-x` and with `--tb=line -rf`, and print one line for each test that fails now — its id, the file and line of its failure, the message — sorted by id, and the same in `turns.tsv` where `--out` is given. It SHALL exit 0 when it ran and 2 on a refusal, and SHALL run `pytest` only.

#### Scenario: A patch that turns one test of two
- **WHEN** a patch makes one of two green tests fail
- **THEN** one line names that test, its failure's file and line and its message, and the exit is 0

#### Scenario: A red baseline
- **WHEN** a named test fails before the patch
- **THEN** the run refuses and exits 2

### Requirement: `mf-mutate` is an operator tool that no station calls

The skill `mf-mutate` SHALL be an operator tool: `SKILL.md` has a `name`, a one-line `description` ending `an operator tool, never part of a run`, a role line, `## Parameters`, `## Run` and `## Report`. It SHALL run on the operator's machine outside the sandbox and run the target's own tests, write each mutant only in a scratch copy under the temporary folder, write results only in its out folder and nothing in the target, and be started by no worker. Nothing in `make gate`, `make check` or any station SHALL call it, and it SHALL have no `make` target.

#### Scenario: The record
- **WHEN** the skills table, `AGENTS.md`, the docs' front page and the threat model are read
- **THEN** each names `mf-mutate`, the table's row ending `an operator tool`, and the threat model says the tool runs outside the sandbox and writes mutants only in a copy
