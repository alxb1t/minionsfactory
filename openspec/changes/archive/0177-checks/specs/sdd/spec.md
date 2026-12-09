## MODIFIED Requirements

### Requirement: A cut's mechanical steps are scripts

`skills/mf-cut-change/SKILL.md` SHALL have the cut run `cut_pre.py` for each precondition of Step 1, by hand and unattended,
printing one line a check and exiting 1 on any that fails; a failed precondition SHALL halt the cut. It SHALL have the cut
place the brief's facts with `facts.py`, name the deleted or renamed symbols to `facts.py readers`, and run `cut_check.py` for
the self-check. `cut_check.py` SHALL decide `I2`, `I3`, `I4`, `I11`, `I12`, `I13`, `I14`, `I17`, `I18` and `I19`, the headings
`A1` and `A2`, `P9` and `P13`'s three-line task, folding in `openspec validate --strict`, the gate-edit check, the search script
and the corpus check of `plan_check.py`; it SHALL also decide the `Verify:` sequencing rows `V1` to `V8` — a needle an earlier
task already adds, a `-k` that selects tests a later task adds or deletes, a `git grep` of a file not committed before its
phase ends, a needle its task never names, a `pytest` command that names no test path, a needle a later task removes from the
searched file, in the fenced `diff` block whose header names that file, a command
whose first word is no program on `PATH`, no path of the tree and no path a task names, and a `-k` that selects no test of the files it
names at `HEAD` and none a task names — and the record's consistency rows `K1` to `K7` — the proposal's `## Impact` against
the tasks' files, the design's `## Tests` against the tasks' test files, the decision index against the decision headings, each
decision a task cites, each cited Step and constant, two tasks on one line, and a line of `design.md` outside `## Tests`, or of
`proposal.md`, that names a backticked identifier a task removes with no removal word. It SHALL print each row it leaves to
judgment — `I5` to `I10`, `I15`, `I16`, `P12` and `P13`'s paragraphs — and a summary line, and exit 1 on a mechanical failure,
which the cut SHALL fix and run again. The self-check SHALL write that summary line and the judgment rows only.
`cut_check.py` SHALL hold its rows as one ordered table of an id, a kind and a call, and derive its run, its failure order and
the counts of its summary line from that table; `cut_pre.py` SHALL hold its checks, `after` among them, as one table the same
way. A test SHALL hold the ids this requirement names, with those of each requirement titled `Row V<n>`, equal to the ids of
the table by kind, and the check names `SKILL.md` lists equal to the names of the other.
`gate_check.py --tasks` SHALL be called the gate-edit check in the cut's prose. `facts.py readers` SHALL also take
`--signature <name>`, printing the stand-ins and the monkeypatches of that name; `--file <path>`, printing the lines that name
the file by its quoted basename and the imports of its module; and `--string <text>`, printing each line holding the text as
written; each kind SHALL print `none` when it finds nothing. `mf-plan`'s re-measure of a continued brief SHALL run `facts.py`
and re-read only the facts it leaves unplaced.

#### Scenario: A precondition fails
- **WHEN** the tree is dirty, the id is taken, or `make -n gate` lists no command
- **THEN** `cut_pre.py` prints a line naming that check, exits 1, and the cut halts

#### Scenario: Every precondition holds
- **WHEN** each check holds
- **THEN** `cut_pre.py` prints one line per check and exits 0

#### Scenario: The readers of a deleted name
- **WHEN** a task deletes `_old_name`
- **THEN** `facts.py readers _old_name` prints each `git grep -nw` hit at `HEAD` with its `path:line`, or `none`, and the cut
  names each reader in a task

#### Scenario: The stand-ins of a changed signature
- **WHEN** a task changes the signature of `_run`, and a test holds `monkeypatch.setattr(mod, "_run", fake)`
- **THEN** `facts.py readers --signature _run` prints that line as a `monkeypatch of _run`, with its `path:line`, and the cut
  names that test in a task

#### Scenario: The readers of a changed file
- **WHEN** a task renames `scripts/tool.py`, a test loads it by `"tool.py"` and another holds `import tool`
- **THEN** `facts.py readers --file scripts/tool.py` prints the first as a `runpy reader` and the second as an `import reader`

#### Scenario: The readers of a changed string
- **WHEN** a task changes the text `Opus 5.5 · high`
- **THEN** `facts.py readers --string "Opus 5.5 · high"` prints each line holding it, `git grep -F` at `HEAD`

#### Scenario: A mechanical failure
- **WHEN** a sub-task of `tasks.md` has no `Verify:`, or the design has no `## Tests` section
- **THEN** `cut_check.py` prints the failed row, exits 1, and the cut fixes the file and runs it again

#### Scenario: A needle an earlier task adds
- **WHEN** a sub-task's `Verify:` greps a needle in a file that an earlier sub-task names and quotes the needle of
- **THEN** `cut_check.py` prints the failed row `V1` naming both sub-tasks, and exits 1

#### Scenario: A whole-suite pytest
- **WHEN** a sub-task's `Verify:` runs `pytest` with no test path, or with `-m "not slow"` alone
- **THEN** `cut_check.py` prints the failed row `V5` naming the sub-task and asking for the test files, and exits 1

#### Scenario: A needle a later task removes
- **WHEN** a sub-task's `Verify:` greps a needle in a file, and a later sub-task holds a fenced `diff` block with a header, a `--- ` line and a `+++ ` line, naming that file, and the needle is in a removed line of that file's section and in no added line of it
- **THEN** `cut_check.py` prints the failed row `V6` naming both sub-tasks, and exits 1

#### Scenario: A needle removed from another file
- **WHEN** a sub-task's `Verify:` greps a needle in one file, and a later sub-task's `diff` block removes the needle in a block whose header names another file
- **THEN** `V6` does not halt

#### Scenario: A block with no header
- **WHEN** a later sub-task's fenced `diff` block names no file by a header, and holds the needle in a removed line
- **THEN** the block takes no part, and `V6` does not halt

#### Scenario: A first word that names nothing
- **WHEN** a sub-task's `Verify:` runs `nosuchtool --check`, and no sub-task names a path `nosuchtool`
- **THEN** `cut_check.py` prints the failed row `V7` naming the sub-task, and exits 1
- **AND WHEN** the first word is `git`, a file of `HEAD`'s tree, or a path a sub-task names
- **THEN** the row holds

#### Scenario: A -k that selects nothing
- **WHEN** a sub-task's `Verify:` runs `pytest tests/test_a.py -k typo`, and neither `tests/test_a.py` at `HEAD` nor any sub-task names a test that `typo` selects
- **THEN** `cut_check.py` prints the failed row `V8` naming the sub-task, and exits 1
- **AND WHEN** the expression selects a test of that file at `HEAD`, or a `test_` name a sub-task names
- **THEN** the row holds

#### Scenario: A design line that names a removed name
- **WHEN** a sub-task says it deletes `_old_name`, and `design.md` outside `## Tests` has a line naming `_old_name` with no removal word
- **THEN** `cut_check.py` prints the failed row `K7` naming the line, and exits 1
- **AND WHEN** that line says the name is removed or renamed
- **THEN** the row holds

#### Scenario: A record that disagrees with itself
- **WHEN** a task links `design.md#d9` and `design.md` has no `### D9` heading
- **THEN** `cut_check.py` prints the failed row `K4` naming the task, and exits 1

#### Scenario: A clean change
- **WHEN** every mechanical row holds
- **THEN** `cut_check.py` exits 0, prints the rows to judge and its summary line, and the cut's self-check holds those alone

#### Scenario: A continued brief
- **WHEN** `mf-plan` continues a brief with `from=`
- **THEN** it runs `facts.py` and re-reads only the unplaced facts

#### Scenario: A row added to the table
- **WHEN** a row is added to the table of `cut_check.py` and nothing else of the script is edited
- **THEN** the row runs, its failure sorts by its place in the table, and the summary line counts it

#### Scenario: A list that names an id the table lacks
- **WHEN** `SKILL.md` or this requirement names a row id that the table does not hold, or the table holds one they do not name
- **THEN** the test that holds the lists to the table fails and names the id

### Requirement: Converge writes the evidence of each freeze

At every freeze — round 1, each re-freeze after a fix, a catch-up — after `debt-cards.md` and before any dispatch, converge
SHALL write `.minions/changes/<change-id>/evidence.md` whole, from tools alone, and hand its path to every worker it starts
through the placeholder `{evidence}` of each reference's `## Prompt`. The file SHALL hold four sections, in the order of the table `SECTIONS` of `evidence.py`, each a list of lines
or `None.`: **Gate integrity** — one line for each suppression, skip, removed test, removed assertion, edit to the gate's
configuration or swallowed error the frozen patch holds, by `skills/mf-converge/scripts/gate_integrity.py`; **Plan check** —
the whole output of `plan_check.py` for the freeze, a command past its limit shown as timed out, never as failed, or, when `.minions/changes/<change-id>/build.done` names the frozen head and the `base:` line of `plan-check.txt` names the freeze's base, the lines of `plan-check.txt` the close kept, with no `plan_check.py` run;
**Stale-claim candidates** — each name the patch renames or deletes with
its `git grep` mentions outside the patch; **Test cost** — each test the patch adds with its seconds from the gate's junit
report, each `slow` marker and end-to-end `run` boot it adds, and each test it removes against the design's `## Tests`
section. Each line SHALL name a file by its path as Git names it, unquoted, and SHALL time a test by its module, its class
and its name. Converge SHALL judge nothing in it, and SHALL run each command under the sandbox runner. A line that says a command
timed out SHALL raise no card by itself, from the fixer, a checker or Step 7. A test SHALL hold the section names the converge
references give, and the names and the count this requirement gives, equal to the table.

#### Scenario: Round 1 writes the evidence
- **WHEN** converge freezes a range in round 1
- **THEN** `evidence.md` stands beside `diff.patch`, `bundle.md` and `debt-cards.md`, before the first checker starts

#### Scenario: A fix is re-frozen
- **WHEN** a fix commit is re-frozen
- **THEN** `evidence.md` is rewritten for the new range, and each worker of the next round is given it

#### Scenario: A new suppression
- **WHEN** the frozen patch adds a line holding `# noqa`, `# type: ignore`, `# ty: ignore` or `# pragma: no cover`
- **THEN** the Gate integrity section holds a line naming its path and line

#### Scenario: A removed test the design names
- **WHEN** the patch removes `def test_a` and the design's `## Tests` section names `test_a`
- **THEN** the Test cost section says the removed test is named in it

#### Scenario: A path Git spaces or quotes
- **WHEN** the frozen patch changes `tests/a b/x.py`, or `café.py`, which Git quotes
- **THEN** each line names the file by that path, whichever file comes before it in the patch

#### Scenario: One test name in two classes
- **WHEN** the patch adds `TestFast.test_main`, 0.1 s in the report, and the report holds `TestSlow.test_main` of the same module at 9.0 s
- **THEN** the Test cost section gives the added test 0.10 s

#### Scenario: Nothing found
- **WHEN** a tool finds nothing for a section
- **THEN** the section reads `None.`

#### Scenario: A command past its limit at the freeze
- **WHEN** the freeze's plan check prints `plan: 1.2 — `<command>` timed out` and no other line
- **THEN** the Plan check section holds that line, Step 7 sends nothing back and raises no card, and the run goes on
- **AND WHEN** the plan check prints a timed-out line and a failed one
- **THEN** only the failed line is sent back

#### Scenario: A freeze at the head the build closed
- **WHEN** `build.done` names the frozen head and the close kept `plan-check.txt`
- **THEN** the Plan check section holds the file's lines and converge runs no `plan_check.py`
- **AND WHEN** `build.done` names another head
- **THEN** converge runs the plan check as before

#### Scenario: A section added to the table
- **WHEN** a section is added to the table of `evidence.py` and nothing else of the script is edited
- **THEN** `evidence.md` holds it after the sections before it, and the test that holds the names to the references fails until they name it

