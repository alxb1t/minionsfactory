## ADDED Requirements

### Requirement: A brief names nothing outside the repository

`skills/mf-plan/scripts/brief_check.py <brief>` SHALL exit 1, printing one line per place, when a link or image target, a reference definition or an inline code span of the brief names a place outside the repository: a target that starts `~`, holds a `..` component, is an absolute path of two or more components, starts `file:`, or starts `<word>://` with a word other than `http` and `https`, schemes compared without case. A reference definition SHALL count where its line starts at the left margin. A `#` anchor, a relative path, an `http` or `https` URL, a lone `/word` such as a slash command, a span such as `/local/` and a span such as `decide: recommended` or `facts.py:24` SHALL stay in. The check SHALL read no fenced or indented code block, and SHALL not test that a relative path exists. `brief_check.py --outside <brief>` SHALL print those lines alone and exit 1 when it prints one.

#### Scenario: A link out of the tree
- **WHEN** a brief holds `[the vault](../notes/plan.md)` or a span naming a home path, an absolute path of three components
- **THEN** `brief_check.py` exits 1 with a line naming the text

#### Scenario: What stays in
- **WHEN** a brief holds `[a](docs/x.md)`, `<https://example.org>`, a span `` `/mf-plan` `` and a span `` `/local/` ``
- **THEN** the check adds no line for them

### Requirement: The line's plan is tracked and its roadmap names the next version

`.factory/refactoring/plan.md` SHALL hold the refactoring line's target, the rules each of its versions follows, and its versions; `.factory/refactoring/roadmap.md` SHALL hold the versions still to ship as a table `# · slug · bump · what · draft`, in order; a draft SHALL live in `.factory/refactoring/drafts/<slug>.md`. None of the three SHALL name a place outside the repository. `skills/mflib/layout.py` SHALL name the folder `REFACTORING` and give `layout.refactoring_dir(tree)` and `layout.refactoring_rel()`, and `.factory/refactoring` SHALL be spelled there alone. `skills/mf-plan/scripts/roadmap.py next [--ref <rev>]` SHALL read the roadmap and `openspec/changes/archive/` at `<rev>`, `HEAD` by default, and print `<slug> <bump> · <what>` of the first row for which no archive folder `<digits>-<slug>` stands, followed by ` · draft <path>` when the row names a draft, or `done` when every row stands archived; it SHALL exit 2, printing `roadmap: refused — <why>`, for a missing or malformed roadmap or a revision git does not know. The state of a row SHALL be written nowhere.

#### Scenario: The first row not archived
- **WHEN** the roadmap holds rows `brief` and `plan-files` and the archive holds `0182-brief`
- **THEN** `roadmap.py next` prints the line of `plan-files`

#### Scenario: A slug that is only a suffix
- **WHEN** the archive holds `0083-plan-queues` and a row has the slug `queues`
- **THEN** the row is not done

#### Scenario: Every row is archived
- **WHEN** the archive holds a folder for each row
- **THEN** `roadmap.py next` prints `done`

### Requirement: A mutation run stops at its wall-clock budget

`mutate.py --budget <seconds>`, a finite number over 0, SHALL end a run of the lines form at that wall clock from the start of the run: no mutant's test starts after it, the tests in flight end by their own limit, and the baseline and the canary, which come before the first mutant, are not bounded by it, and the run prints `mutate: the budget of <n> s is reached: <k> left out, first <path>:<line> not reached`, then the report of the survivors so far, and exits 3 with or without a survivor. A run that ends before the budget SHALL exit as before. The replay and the turns SHALL refuse `--budget`, and the settings file SHALL hold no `budget` key.

#### Scenario: The budget ends a run
- **WHEN** a run with a budget shorter than its mutants' time has mutants left
- **THEN** it prints the budget line and the survivors so far, and exits 3

#### Scenario: A survivor under a budget
- **WHEN** a run ends at its budget and a mutant has survived
- **THEN** it lists the survivor and exits 3

### Requirement: A planner under the switch decides by its recommendations

`skills/mf-plan/SKILL.md` SHALL take `decide=recommended`. Under it the planner SHALL answer each question of the frontier by its recommendation, the row of `## Decisions` reading `Mine, recommended`; confirm its own settled table; and queue the cut as `then=ship` does. With no `what` it SHALL take the slug, bump and what of `roadmap.py next`, and the row's draft as `from=`, and SHALL halt on `done`. With `mutate=<folder>`, the out folder of an operator's `mf-mutate` run, it SHALL list each survivor of the folder as a fact of `## Facts` with its line, and SHALL start no mutation run: no station calls `mf-mutate`. It SHALL stop, leaving the question under `## Open` and queuing nothing, on a package, a premise conflict, a `**HUMAN` phase, a question with no clear recommendation and a change to the surfaces of `THREAT_MODEL.md`. Without the switch each of these SHALL wait on the person as before.

#### Scenario: A question with a recommendation
- **WHEN** a plan under the switch meets a question it can recommend an answer to
- **THEN** it writes the row `Mine, recommended` and goes on

#### Scenario: A package
- **WHEN** a plan under the switch needs a package
- **THEN** it leaves the question under `## Open`, queues nothing and says why

#### Scenario: The roadmap is done
- **WHEN** `roadmap.py next` prints `done` and no `what` is given
- **THEN** the plan halts and names the roadmap

## MODIFIED Requirements

### Requirement: An unattended cut decides by the brief's switch

`skills/mf-cut-change/SKILL.md` SHALL take `unattended=yes`, set by the cut station alone. Unattended, the cut SHALL hold no
awake hold, start in the worktree the conductor made with its own reservation standing, and never wait for the person. Where
the brief's `## For the cut` item for the change says `decide: recommended`, a moved fact that fails and a plan-review doubt
that changes a settled decision or survives the second review SHALL take the recommended option, and the cut SHALL add a row
`| C<n> | decided by the cutter: … | <reason> |` to the `## Decisions` of `brief.md` in the change directory, before its commit, `<n>` one above that copy's last `C` row; a row added after the first plan review SHALL
call a second review, by a new worker. A `## Dependencies` row the brief's
`## Dependencies` does not list for the change, package and constraint as written, a
self-check item the cut cannot meet, a doubt with no clear recommendation and a `debt:` id not found SHALL always halt, and
without the switch every doubt SHALL halt; a row the brief lists SHALL be committed without a halt. A halt SHALL write one line
to `.minions/changes/<id>/cut.halt` through `conduct.py mark <id> cut.halt` and commit nothing.
The cut SHALL write no models file: `conduct.py cut` wrote `.minions/changes/<id>/models.toml` from the brief's models, with
`decide = "recommended"` when the brief says so, when it queued the cut. After its commit, the cut SHALL add
`Cut <YYYY-MM-DD> as <id> at <sha>.` after the `## For the cut` list of the brief it was given, a file outside the repository; it SHALL write nothing else outside the change
and the run directory.

#### Scenario: A doubt with a recommendation under the switch
- **WHEN** an unattended cut's plan review raises a doubt that changes a settled decision, with a clear recommendation, and
  the brief says `decide: recommended`
- **THEN** the cut takes it, adds a `decided by the cutter` row to the change's `brief.md`, runs a second review by a new worker, and
  commits once no doubt stands

#### Scenario: A dependency
- **WHEN** an unattended cut's `## Dependencies` holds a row its brief's `## Dependencies` does not list for the change
- **THEN** it writes `cut.halt` and commits nothing, whatever the switch
- **AND WHEN** every row is one the brief lists, as written
- **THEN** it commits

#### Scenario: The models file stands before the cutter starts
- **WHEN** an unattended cut starts
- **THEN** `.minions/changes/<id>/models.toml` already holds the brief's models, and the cut writes no other

### Requirement: A cut starts from a scaffold of what the brief says

`skills/mf-cut-change/scripts/cut_context.py <brief> <change-id> --scaffold` SHALL write four files in `openspec/changes/<change-id>/`. `proposal.md` SHALL hold `bump:` frontmatter from the brief's item for the change's slug, and `after:`, `beside:` and `debt:` lines when the item lists some, then the title, the brief's one line, and `## Not in this change` from the brief's `## Not in this` items. `design.md` SHALL hold the title, a `## Decisions` table with a row `D<n>` for each `Q` or `C` row of the brief's `## Decisions`, and `## Dependencies`, `None.` or the brief's rows for the slug. `tasks.md` SHALL hold the title, a `## Progress` line for each phase of the brief's `## Phases` ending ` · hard` or ` · moderate`, and a `## <n> — <title>` heading for each phase. `brief.md` SHALL hold the brief's text as read, and ships and archives with the change. It SHALL write none and exit 1 when one of the four files exists, a phase has no rating or `brief_check.py --outside` prints a line, and exit 2 when the brief cannot be read. No file it writes but `brief.md` SHALL name the brief's path. `skills/mf-cut-change/SKILL.md` SHALL have the cut run it before Step 6 and write the rest of each artifact into the files it wrote.

#### Scenario: A brief with a phase list
- **WHEN** the brief's `## Phases` holds a phase 1 line wrapped over two lines, ending `· hard`
- **THEN** `tasks.md` holds `- [ ] 1 — <the line, one space between words> · hard` and `## 1 — <the same title>`

#### Scenario: A decision table
- **WHEN** the brief's `## Decisions` holds rows `Q1` and `C1` and a row with `—` for an id
- **THEN** the design's table holds `D1` for `Q1` and `D2` for `C1`, a blank cell as `—`, and no row for the `—` row

#### Scenario: A brief with no dependency
- **WHEN** the brief's `## Dependencies` says `None.`
- **THEN** the design's `## Dependencies` says `None.`

#### Scenario: A file already there
- **WHEN** `proposal.md` or `brief.md` exists in the change directory
- **THEN** `cut_context.py --scaffold` writes no file, prints the path, and exits 1

#### Scenario: The brief is copied
- **WHEN** the scaffold runs on a brief
- **THEN** `brief.md` holds the brief's text, byte for byte

#### Scenario: A brief that names a place outside the repository
- **WHEN** the scaffold runs on a brief holding `[a](../x)`
- **THEN** it writes no file, prints the line of the check, and exits 1
