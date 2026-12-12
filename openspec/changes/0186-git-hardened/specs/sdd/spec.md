## MODIFIED Requirements

### Requirement: One module holds the git runner

`skills/mflib/git.py` SHALL hold `run`, `Unavailable`, `NO_HOOKS` and `RUN_OPTIONS`, and import the standard library and `skills/mflib/line.py` alone. `run(cwd, *args, env=None, timeout=..., input=None)` SHALL run `git` with `NO_HOOKS` before `args` in `cwd`, with `GIT_NO_LAZY_FETCH=1` and `GIT_NO_REPLACE_OBJECTS=1` over the environment it is given, else this process's, `input`, when given, as the text on its standard input, its output read as UTF-8 with a byte that is no UTF-8 replaced, and the timeout of `GIT_TIMEOUT` of `skills/mflib/line.py` unless a caller passes its own. It SHALL return the finished process whatever its exit, and SHALL raise `Unavailable` for a missing git, `git is missing`, and for a `cwd` that does not exist, `git <command>: ` and the error's words, and for a timeout, `git <command> timed out`, and no other error of the call. `NO_HOOKS` and `RUN_OPTIONS` SHALL stand once under `skills/`, in this module. The conductor's `_run` and integrate's `_run` SHALL call `run` and turn `Unavailable` into their own `Stop` with exit 2, each text as it was before. Every other script under `skills/` and `scripts/` that runs a local git command SHALL call `run`, and turn `Unavailable` into its own failure with the runner's words behind its lead, save the files the test lists. `tests/test_structure.py` SHALL fail a list literal whose first item is the string `git`, outside a comparison, in a script outside this module, unless the test lists the file and the function; a listed pair that no longer matches SHALL fail the test.

#### Scenario: A missing git
- **WHEN** `run` is called and no `git` stands on the path
- **THEN** it raises `Unavailable` with `git is missing`
- **AND** the conductor's `_run` stops with exit 2 and `conduct: cannot run — git is missing`, and integrate's with `integrate: cannot run — git is missing`

#### Scenario: A git that runs long
- **WHEN** a call outlives its timeout
- **THEN** `run` raises `Unavailable` with `git <command> timed out`, `<command>` the first argument that is no `-c` or `-C` option and its value
- **AND** the conductor's `_run` stops with exit 2 and `conduct: cannot run — git <command> timed out`

#### Scenario: A byte that is no UTF-8
- **WHEN** git prints a byte that is no UTF-8
- **THEN** the output holds U+FFFD in its place and no error is raised

#### Scenario: A hook a worker plants
- **WHEN** a `post-commit` hook stands in the repo and `run` makes a commit
- **THEN** the hook does not run

#### Scenario: A replace ref a worker plants
- **WHEN** a ref under `refs/replace` stands in the repo and `run` reads the object it replaces
- **THEN** it reads the original object, and its environment holds `GIT_NO_REPLACE_OBJECTS=1`

#### Scenario: Text on standard input
- **WHEN** `run` is called with `input` and `hash-object --stdin`
- **THEN** git reads that text on its standard input

#### Scenario: One copy of each constant
- **WHEN** the tree under `skills/` is searched for a line that sets `NO_HOOKS` or `RUN_OPTIONS`
- **THEN** only `skills/mflib/git.py` holds one

#### Scenario: A script that starts git itself
- **WHEN** a function of a script outside `skills/mflib/git.py` holds a list literal headed `git`, outside a comparison, and the test lists no such pair
- **THEN** `tests/test_structure.py` fails naming the file and the function

#### Scenario: A listed pair that is gone
- **WHEN** the test lists a file and a function that hold no such list literal
- **THEN** `tests/test_structure.py` fails naming the pair
