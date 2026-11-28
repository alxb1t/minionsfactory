# Mutate — design

How `mf-mutate` is built: its scripts, its skill, the copy-then-change of staged inputs, and a record. Verdict: ready to build, in the phases of [tasks](tasks.md).

## Context

`mf-ui` and `mf-review-metrics` are operator tools, each a skill folder with a `uv` script that no station calls. A refactoring tool joins them: it makes mutants of a region of a repository, runs each in a scratch copy against named tests, and says which survive.

Staged outside the tree, and copied by the build, never retyped ([D2](#d2)): a runner with tests that call its `main` and run a real child `pytest`; a prototype of the operators; and a corpus of saved mutants, each a statement before and after. The runner knows one repository by its own place; this version makes it general.

```
skills/mf-mutate/
  SKILL.md
  scripts/operators.py   pure: text in, mutants out        (phase 1)
  scripts/mutate.py      the command line, the copy, the runner, the results, the settings, the turns
tests/
  test_mutate_operators.py   tests/test_mutate.py   tests/data/mutate/corpus.json
skills/mflib/layout.py       gains mutate_file() and mutate_dir()   (phases 3, 4)
```

## Goals / Non-Goals

- **Goals:** a deterministic tool that lists the survivors of a region; the same list for the same text; a run that resumes and writes nothing in the target; settings that refuse what they cannot read; a benchmark whose floors only rise.
- **Non-Goals:** a model anywhere; a language but Python; a runner beyond `pytest` and `vitest`; a judgement of equivalence; a gate rule, a station's call or a `make` target ([D19](#d19)).

## Decisions

| id | decision | because | rejected |
|---|---|---|---|
| [D1](#d1) | `mf-mutate` is a skill with its own scripts, no model, an operator tool | it joins `mf-ui`; the tool runs on any repository with git and a test command | a root `tools/` folder · a station |
| [D2](#d2) | The staged inputs are copied with `cp` and then changed | working code and the measured corpus are cheaper and safer copied than typed | retyping the runner |
| [D3](#d3) | The command line keeps its forms and gains the flags the decision lists | a tool outside the target cannot find the target by its own place | a root fixed by the script's folder |
| [D4](#d4) | The operators are the prototype's set, as spans, sorted, whole-file, some off by default | the saved mutants are the benchmark | the runner's one-line rule |
| [D5](#d5) | A span is applied to decoded bytes; a mutant that does not parse is `invalid` | a span is an offset in the text as it is | translating a newline |
| [D6](#d6) | The tests run under the target's interpreter | the tool has its own environment and no `pytest` | the tool's own interpreter |
| [D7](#d7) | A canary run refuses tests that do not load the target from the copy | an interpreter may import the target from another checkout | trusting the load |
| [D8](#d8) | The copy is the tracked files, or a clone at a commit, one for each worker | an archive leaves out `export-ignore` files, often the tests | `git archive` |
| [D9](#d9) | Results are a folder, written by one writer, and a run resumes from it | a run takes hours | no state |
| [D10](#d10) | A line stops at its first survivor; `--full` runs the rest | fewer mutants run for the same lines found | running all by default |
| [D11](#d11) | A cap ends a run with its own exit | an exit of 0 would call part of a region clean | no cap |
| [D12](#d12) | The verdicts are `killed`, `survived`, `invalid`, `timeout`, `skipped` | a hang is neither a kill nor a survivor | counting a hang as a kill |
| [D13](#d13) | Settings are `mutate.toml`, read once through the bounded shared read | the viewer's reader has no bound and follows a link | `viewer.read_config` |
| [D14](#d14) | `layout` holds the settings file and the state folder's place | paths outside a repository come from `layout` alone | a path in the script |
| [D15](#d15) | `--turns` lists the tests a patch turns | a plan turns asserts, and the list is a script's | a model's list |
| [D16](#d16) | The benchmark holds floors, a checksum and the operators' imports | the share the operators reach must not fall | a floor set to the count reached |
| [D17](#d17) | The tests come over with the script, changed where the script is | the gate holds every changed line to a test | new tests only |
| [D18](#d18) | The record names the tool where the viewer is named and adds a decision | the facts: where the other operator tools are recorded | prose in one place |
| [D19](#d19) | Nothing in the gate or the line calls the tool | a run takes minutes to hours | a `make` target |
| [D20](#d20) | One word for each file: the edits file and `mutants.jsonl` | one word for two formats confused the review | the mutants file for both |

### D1

**The skill.** `skills/mf-mutate/SKILL.md`; `skills/mf-mutate/scripts/mutate.py`, the command line, the copy, the runner, the replay, the turns and the settings, which opens with the header the viewer's script has (Python 3.12, no dependency); `skills/mf-mutate/scripts/operators.py`, the operators, pure — no file, no process, no `mflib` — with no header, a module. `mutate.py` loads it with `runpy.run_path` on its sibling's path, as converge loads its siblings; a test loads each script by its path, since a bare import of a sibling finds nothing under a test. Both scripts are rows of layer `reader` in `docs/modules.md`. A new `mf-` folder is installed with no installer change. The tool needs a git repository and a test command and nothing else. No model works anywhere in it; a later version, `mutate-cases`, adds the model steps. Operators are for Python alone; the replay of an edits file takes any other language. The origin of the runner is isekai's runner; the record says so and names no path of isekai's.

### D2

**Staged, copied, not retyped.** The staged files stand in a folder named `mf-mutate-inputs` in the system's temporary root (`tmp`, at the root of the filesystem) for the build, and stay there until the release: `mutate.py` and `test_mutate.py` (the runner and its tests), `operators.py` (the prototype) and `corpus.json`. A phase that starts from one copies it with `cp`, then changes it. The corpus is copied and never changed, never formatted. No check names the staging folder: a check reads the copied file in the tree. Case: phase 1 begins by copying the staged `operators.py` to `skills/mf-mutate/scripts/operators.py`.

### D3

**The command line.** The forms stay, with their words: targets `<path>:<lo>[-<hi>]` with one of `--tests` and `--all`; `--edits <json>`; `--timeout`. Added: a target that is a path alone means the whole file; `--repo <dir>`, by default the top of the repository the working directory is in, and a refusal outside one; `--python <path>`; `--commit <ref>`; `--out <dir>`; `--workers <n>`; `--operators <names>` or `all`; `--full`; `--cap <n>`; `--no-canary`; `--turns <patch>`, a further form, with `--tests`. The exits: 0 no survivor, 1 a survivor, 2 a refusal, each one line `mutate: refused: <reason>` on stderr, and 3 a run that ended at its cap with no survivor ([D11](#d11)). An `OSError`, a git or npm call past `CALL_SECONDS` or a signal ends as a refusal in each form, never as a traceback (a test past its limit reads `timeout`, [D12](#d12)): an exit of 1 means a survivor and nothing else. The printed line of a mutant, the tally's words, the survivor and timeout lists and the keys of an edits-file entry stay as the runner has them; the operator's name in a printed line becomes the operator and its variant.

### D4

**The operators.** The prototype's set, under its names, in `operators.OPERATORS`: the runner's operators first, in their order, then the rest. A mutant is a span of the file's text and its new text, with the operator, its variant and the line its span starts on. `generate(text, only)` returns the list sorted by start, end, the operator's place in `operators.OPERATORS`, the variant and the new text; of two mutants with one span and one new text the first is kept; two calls on one text give the same list. `OFF_BY_DEFAULT` names the operators `stmt_delete`, `empty_value`, `not_add` and `stmt_swap`, and `DEFAULT_OPERATORS` is the set without them; `--operators` names a set or `all`. A text that `ast.parse` or `tokenize` rejects raises `ValueError`, which the runner refuses as a file that does not parse. The scope is the whole file: module level, class level and nodes over several lines are mutated; a docstring never, by any operator: `generate` passes over a mutant whose span overlaps a docstring, which puts right `stmt_swap`, which moves one today; a mutant that covers a whole `def` or class holding one is passed over with it, and the floors of [D16](#d16) hold what that costs. A target's lines choose the mutants whose span starts in the range. An operator is a rule on a syntax form: none holds a name, a string or a number taken from a target or from the corpus; the words of Python and of `re` a rule is about stay (`any` and `all`, `startswith`, `re.match`).

### D5

**Bytes and parse.** The file is read as bytes and decoded, the span applied to that text, the result written as bytes: no newline is translated. The runner parses a `.py` file after the edit and runs no test on one that fails: the verdict is `invalid`. `operators.py` leaves every mutant in its list, though a rare one does not parse.

### D6

**The interpreter and the command.** `<python> -m pytest -x -q -p no:cacheprovider`, then the settings' extra arguments, then the tests. `<python>` is `--python`, else the settings' `python`, else `.venv/bin/python` under the target; where none is a file the run refuses and names each place. `--all` gives the settings' `all`, by default `tests`. Every call of `subprocess.run` carries a `timeout=` from one constant, per the gate's rule. `vitest` stays as the runner has it: `npm run test --` in the settings' `vitest` folder, its modules linked for a vitest entry alone, a refusal where the modules or `npm` are missing; only the folder's name moves to the settings ([D13](#d13)).

### D7

**The canary.** Before the first mutant of a `.py` target in the lines form, the runner writes the target, in its first copy, with one raising line put first and runs the target's tests once; an exit of 0 refuses the run and names the target: the tests do not load that file from the copy. `--no-canary` leaves the check out. It covers each `.py` target of the lines form, once; it leaves out the replay and the turns, whose files a test may read without importing. Case: a target installed into the interpreter from another checkout, where every mutant would survive and the canary refuses first. Case for the flag: a target its tests read as text and never import.

### D8

**The copy.** With no `--commit`, the tracked files as they stand. With `--commit <ref>`, the ref is first resolved to a commit in the target, and one that names none refuses; then a clone of the target made with no checkout is set to that commit by its full id, detached. The settings' `linked` folders are linked into a copy, by default none. With `--workers <n>` there are n copies. A signal ends every test's process group and clears the copies away. A run writes nothing in the target: every tracked and untracked path under `--repo` is as before, save an `--out` the operator names inside it.

### D9

**Results and resume.** `--out <dir>`, by default a new folder named by the moment, under `mutate/<the target's folder name>/` in the state folder. It holds `run.json` — the commit or the words `working tree`, the interpreter, the tests, the limit, the operator set; `mutants.jsonl`, the list as generated, one object a line with an id; and `results.tsv`, one line for each ending of a mutant — id, verdict, seconds, the first failing test — each line appended whole and synced, by one writer under a lock. Where a mutant has two lines the newest wins, and a torn last line is passed by. The first line printed says what `run.json` says. A run given a folder that holds these runs only the ids with no line; where `mutants.jsonl` or a value of `run.json` differs from this run's, it refuses and names the folder; `--full`, `--workers` and `--cap` may differ. The tally and the exit count every line the folder holds, those of earlier invocations included. The lines printed for a mutant stay the runner's; a span over several lines prints its first line before and after, with a mark that it runs on. Under `--workers` the lines print as the mutants end; the tally and the lists at the end are sorted by id, and a survivor is named by its path, line, operator and variant. `--workers`, `--cap`, `--full`, `mutants.jsonl` and the resume belong to the lines form: the replay and the turns run in one copy, write `results.tsv` or `turns.tsv` only where `--out` is given, and refuse one of those flags.

### D10

**Thinning.** By default a line stops at its first survivor: the mutants left on that line of that file get the verdict `skipped` and run no test. `--full` runs every mutant, and on a folder already thinned it runs the `skipped` ones: a mutant's newest line is its verdict. A resume reads the lines its folder holds before it decides to skip. A group — one file's line — goes to one worker, whole and in order. The tally counts `skipped`, and with one or more the last line says that a line shows one survivor and `--full` shows all. It covers the lines form and leaves out the replay, where each entry is the operator's own. Case: three mutants on line 40, the second survives, the third is `skipped`.

### D11

**The cap.** `--cap <n>`, else the settings' `cap`, else 2,000: the count of mutants this invocation starts a test for. At the cap the run waits for the tests in flight, starts no more, and prints one line with the count left out and the first file and line not reached. Its exit is 1 with a survivor, else 3.

### D12

**The verdicts.** `killed`, `survived`, `invalid`, `timeout`, as the runner has them, and `skipped` ([D10](#d10)). A `timeout` is no kill and no survivor; it is counted in the tally and listed at the end. A hung test is killed with its process group at the limit.

### D13

**The settings.** `mutate.toml` under the config folder, by `layout.mutate_file()`; read once through `statefile.read_bytes` with a limit of `BOUND + 1` for a `BOUND` of 65,536 bytes. A missing file — `FileNotFoundError` alone — is the defaults. A link, a name that is no file, a result over the bound, bytes that are not UTF-8, text that is not TOML, a key the tool does not know, or a value of the wrong kind — a true or false where a number is asked included — refuses the run and names the file and the key. Rows `[[repo]]` with `path`, matched to the target's resolved path, and the keys `python`, `linked`, `all`, `pytest`, `vitest`, `workers`, `timeout`, `cap`; a row for another path is passed by. Defaults: no link, `all` of `tests`, no extra argument, `vitest` in `ui`, one worker, 300 seconds, a cap of 2,000. A flag wins over the row, the row over the default. Nothing goes in the target repository.

### D14

**The state folder's place.** `layout.mutate_file()` returns `mutate.toml` under `config_dir()`; `layout.mutate_dir()` returns `mutate` under `state_dir()`, and `state_dir()`'s docstring stops calling the folder the viewer's. Both get rows in `test_a_root_follows_its_variable`. A test of the default out folder sets the state folder's variable under its own temporary folder, since the tests' fixture does not set it and an environment that sets it would take the run's folder; an autouse fixture of `tests/test_mutate.py` does so for every test of that file, so that none writes the operator's state folder, and `tests/conftest.py` stays as it is, since the viewer's tests read the variable unset.

### D15

**The turns.** `--turns <patch> --tests <tests>`: the copy; the tests run once without `-x` and green, else a refusal; the patch applied with `git apply` in the copy, else a refusal; the tests run again without `-x`, with `--tb=line -rf`; one line printed for each test that fails now — its id, the file and line of its failure, the message — sorted by id, and the same in `turns.tsv` under `--out`. Exit 0 when it ran, 2 on a refusal. `pytest` only.

### D16

**The benchmark.** `tests/test_mutate_operators.py` reads the corpus once and counts the pairs for which some operator's mutant of the statement before is the statement after — an edit being the text before the span, the new text, the text after — for all pairs and for the survivors, with every operator and with the default set. The floors are constants in that test, with one comment line: a floor is raised, never lowered. The floors leave room for an operator put right in the port; where the operators reach fewer pairs, the operator is put right, never the floor. A second test holds the corpus file's SHA-256, `a78cb82432e06d3d8e600bd69f7e24c869eebf9ef9280382311b66e4a84cdefc`. A third parses `operators.py` and finds no import of `mflib`, `subprocess`, `os`, `pathlib` or `shutil` and no call of `open`.

### D17

**The tests.** The staged tests come over with the script and are changed where the script is: each script loaded by its path; the origin's own marker gone; `--python` given as the interpreter the test itself runs under, since the repository a test builds has no environment of its own; a commit made with the helpers of `tests/fake_worker.py`. A test over one second, run alone with one process and no coverage, carries `slow`. One test starts the script as a child, so its last line is covered. Each new behaviour has its tests in the phase that adds it, error paths included.

### D18

**The record.** `SKILL.md` in the operator tools' shape: a `name`, a one-line `description` ending `an operator tool, never part of a run`, the role line, `## Parameters`, `## Run`, `## Report`; `## Run` gives the exits; the report says which operators were off, and that a thinned run shows one survivor a line. A row in the README's skills table; the skill named in `AGENTS.md` and the docs' front page beside the viewer; a paragraph in the threat model: the tool runs on the operator's machine, outside the sandbox, as the viewer does; it runs the target's own tests and writes each mutant only in a scratch copy under the temporary folder; it writes results only in its out folder and nothing in the target; the edits file, the patch and the settings are the operator's own and a worker starts none of it. One decision, the next number after D90, in `docs/decisions.md`, where decisions in force live. The requirements are the delta of this change, folded by the release; the changelog is the build's.

### D19

**No rule in the gate, no step in the line.** Nothing in `make gate`, `make check` or any station calls the tool, and it has no `make` target.

### D20

**One word for each file.** The JSON file `--edits` replays is the edits file; the list a run generates is `mutants.jsonl`.

## Tests

The tests are placed by their cost: the lowest layer that can fail for the behaviour. Every test here is a unit test or a child run on a repository the test builds; the repository has no browser or engine layer, so the tests add no end-to-end run and no engine matrix. A test over one second carries `slow`.

| file | layer | holds | why this layer |
|---|---|---|---|
| `tests/test_mutate_operators.py` | unit | each operator's edits on a small text, the order, one mutant for one span and text, the default set, the whole-file scope, the docstring rule, the floors, the corpus checksum, the operators' imports | an operator is pure text in, text out |
| `tests/fake_worker.py` | helper | the commit helpers `tests/test_mutate.py` takes as they stand | a test that commits takes the helpers that carry an identity |
| `tests/test_mutate.py` | unit and child run | the runner's refusals, verdicts, copy, results, resume, thinning, cap, canary, settings and turns, on a small repository the test builds; a test starts the script as a child; an autouse fixture sets the state folder's variable | the runner runs a real `pytest` in a copy |
| `tests/test_layout.py` | unit | the rows of `mutate_file` and `mutate_dir` in `test_a_root_follows_its_variable` | each root of `layout` has a row there |
| `tests/data/mutate/corpus.json` | data | the saved mutants, copied and never changed | the benchmark |

Tests removed. The copy of the staged tests drops the tests of the runner's own edits and its rule of one line in a function body, which move to the operators' tests or are written afresh for the whole-file scope, and puts the tests the port turns red in new ones:

| removed from the copy | carried by |
|---|---|
| `test_each_operator_makes_its_one_edit` | `test_each_operator_makes_its_edits`, in `tests/test_mutate_operators.py` |
| `test_a_line_range_limits_the_sites` | `test_a_target_range_picks_the_mutants_its_spans_start_in`, in `tests/test_mutate.py` |
| `test_only_a_function_body_is_mutated` | `test_module_class_and_multiline_nodes_are_mutated`, in `tests/test_mutate_operators.py` |
| `test_a_statement_over_several_lines_is_left_alone` | `test_module_class_and_multiline_nodes_are_mutated`, in `tests/test_mutate_operators.py` |
| `test_the_copy_holds_the_tracked_files_and_links_the_ignored_ones` | `test_the_copy_holds_the_tracked_files_and_links_the_named_folders`, in `tests/test_mutate.py`: a copy links no folder unless the settings name it |
| `test_all_runs_the_suite_without_the_browser_tests` | `test_all_gives_the_settings_all_by_default_tests`, in `tests/test_mutate.py`: `--all` is the settings' `all`, with no `--ignore` of a folder of the origin |

## Dependencies

None.

## Risks / Trade-offs

Accepted at the plan:

- **Thinning hides what shares a line.** A line whose first survivor is an equivalent mutant shows no other mutant of that line; `--full` shows them, and the tally says so ([D10](#d10)).
- **Some operators are off.** A clean default run did not try them; the first line printed names the set ([D9](#d9)).
- **A `timeout` may be a hidden hole.** A mutant that makes a loop endless is a fair kill; one that hangs a test which would have failed is not. Both read `timeout` ([D12](#d12)).
- **`--commit` runs an old tree under today's packages.** The first line printed names the commit and the interpreter ([D9](#d9)).
- **The canary proves a load, not a use.** It refuses a target the tests only read as text, and it passes where the raising line fails for another reason ([D7](#d7)).
- **The floors are in-sample.** Some operator forms were shaped after the saved survivors were seen ([D16](#d16)).
- **A linked folder is the operator's own link.** A settings `linked` folder, and the modules a vitest entry links, are links into the target; a test that writes through one writes in the target, and the run does not guard it ([D8](#d8)).
- **A kill that cannot be caught leaves the copies.** A run ended by `SIGKILL` or a crash cannot clear its scratch copies from the temporary folder ([D8](#d8)).
- **The gate holds every changed line to a test.** The copied runner leaves some statements to a test written in the phase that changes it; a phase is not done while a changed line is bare.

## Verdict

Ready to build, in the phases of [tasks](tasks.md): the operators, the port, the runner, the settings with the turns, and the record.
