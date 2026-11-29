## MODIFIED Requirements

### Requirement: Each mutant runs in a scratch copy and no file of the target is written

`mutate.py` SHALL try each mutant in a scratch copy under the temporary folder: the tracked files as they stand, or, under `--commit <ref>`, a clone of the target set to that commit by its full id, detached; a ref that names no commit SHALL refuse. The span SHALL be applied to the decoded bytes of the file and the result written as bytes, and a `.py` file that does not parse after the edit SHALL be `invalid` and run no test. The tests SHALL run as `<python> -m pytest -x -q -p no:cacheprovider`, `<python>` the `--python`, else the settings' `python`, else `.venv/bin/python` under the target; where none is a file the run SHALL refuse and name the three. The `PATH` of every test process SHALL open with the folder of `<python>`, the path made absolute and no link followed, and the caller's `PATH` SHALL follow in its order; the rest of the environment SHALL be the caller's, with `PYTHONDONTWRITEBYTECODE` set to `1`. A test process SHALL start with SIGINT at its default, also where the runner's caller ignores SIGINT. A signal SHALL end every test's process group and clear the copies, and a test past its limit SHALL be killed with its group and read `timeout`. The target's tracked and untracked paths SHALL be as before the run, save an `--out` the operator names inside it. A run of any form that meets an `OSError`, a git or npm call past its timeout or a signal SHALL end as one line `mutate: refused: <reason>` and exit 2, so that an exit of 1 means a survivor and nothing else.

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

#### Scenario: The interpreter's folder leads the tests' PATH
- **WHEN** a test of the target needs the first entry of its `PATH` to be the folder of `<python>`, and the caller's `PATH` does not name that folder
- **THEN** the baseline passes and each mutant has a verdict
- **AND** with `--python` a link, the folder is the link's, not the folder the link points into

#### Scenario: A test process starts with SIGINT at its default
- **WHEN** the runner starts with SIGINT ignored, on a repository whose test asserts SIGINT is not ignored
- **THEN** the baseline passes and each mutant has a verdict
