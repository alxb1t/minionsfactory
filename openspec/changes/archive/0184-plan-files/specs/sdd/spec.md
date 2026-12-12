## ADDED Requirements

### Requirement: One module reads and writes the plan's progress list

`skills/mflib/progress.py` SHALL hold the reading of `tasks.md`'s `## Progress` list and the writing of its scaffold line, and import no package. It SHALL read the lines of the `## Progress` section alone, to the next `## ` heading, a fenced block skipped. A phase line SHALL be `- [ ]` or `- [x]` at column 0, then `<n> — <title>` with a title of one character or more and an optional ` · hard` or ` · moderate`; a line with no rating SHALL read `hard`, and `- [X]` SHALL be no line. The module SHALL give the unticked phases, whether a phase is a person's (`**HUMAN`), the ticked and all sub-tasks of a phase, and the line the scaffold writes. `cut_check.py`, `plan_check.py`, `converge.py`, `integrate.py`, `conduct.py`, `viewer.py` and `skills/mf-build/scripts/metrics.py` SHALL read the list through it, `cut_context.py` SHALL write the scaffold's line through it, and `viewer.py` SHALL call neither `_progress` nor `_rating` of `conduct.py` for the list. `cut_check.py` SHALL still fail a phase line with no rating under `I4`: a check, not a read.

#### Scenario: A phase-shaped line outside the section
- **WHEN** a `tasks.md` holds `- [ ] 3 — Extra · hard` in a fenced block after the `## Progress` section
- **THEN** no reader counts it: converge, integrate, the conductor, the plan check, the cut check and the metrics read the same phases

#### Scenario: A line with no rating
- **WHEN** the section holds `- [ ] 1 — One`
- **THEN** the conductor reads its rating as `hard`, and `cut_check.py` fails `I4` naming phase 1

#### Scenario: A line the one reading refuses
- **WHEN** the section holds `  - [ ] 1 — One`, `- [ ] 1 — ` or `- [X] 1 — One`
- **THEN** no reader takes the line as a phase

#### Scenario: The module imports no package
- **WHEN** `skills/mflib/progress.py` is read
- **THEN** it holds no import of `markdown_it` or `yaml`, and no script header gains a dependency

### Requirement: One module reads and writes the proposal's frontmatter

`skills/mflib/proposal.py` SHALL hold the reading of a proposal's frontmatter and the writing of its scaffold block and its release rewrite, and import no package. The block SHALL open with `---` on line 1 and end at the first line that is `---` once stripped, or at the end of the text where none follows. A key SHALL split at its first colon, both sides stripped. A list SHALL be `[a, b]` or one bare value, each item stripped of spaces, backquotes and quotes; `[]`, an empty item and an absent key SHALL read empty. The cards a change pays SHALL be read from `debt`, from `backlog` where `debt` is absent. The module SHALL write the scaffold's block, `bump:` then the `after`, `beside` and `debt` lists with a key left out when empty, and the release's rewrite that writes `version:` below `bump:`. `cut_check.py`, `integrate.py`, `conduct.py`, `release.py`, `skills/mf-build/scripts/metrics.py` and `scripts/metrics/run.py` SHALL read a proposal through it, and `cut_context.py` and `release.py` SHALL write one through it. `findings.py` SHALL keep the findings file's frontmatter reader.

#### Scenario: A bare value and a bracketed list
- **WHEN** a proposal's block holds `after: 0047-x` and another's holds `after: [0047-x, 0048-y]`
- **THEN** each reader gives `0047-x` for the first and both ids for the second

#### Scenario: An empty list
- **WHEN** a block holds `debt: []` or `debt: [ ]`
- **THEN** the change pays no card

#### Scenario: A key outside the block
- **WHEN** `debt: [A]` stands in the proposal's body, after the closing `---`
- **THEN** no reader takes it

#### Scenario: Debt before backlog
- **WHEN** a block holds `debt: [A]` and `backlog: [B, C]`
- **THEN** the change pays `A` alone

#### Scenario: The module imports no package
- **WHEN** `skills/mflib/proposal.py` is read
- **THEN** it holds no import of `markdown_it` or `yaml`, and no script header gains a dependency

## MODIFIED Requirements

### Requirement: A plan holds no phase a person does

`cut_check.py`'s `I14` SHALL fail each phase line of `## Progress` in `tasks.md` that holds `**HUMAN`, saying a person's step comes after the release; a phase-shaped line outside the section SHALL count for no row; no other row SHALL exempt such a phase, and `verify_check.py` SHALL read its `Verify:` as any other's. `brief_check.py` SHALL exit 1, naming the line, when a line of the brief's `## Phases` holds `**HUMAN`. The `I14` row of `skills/mf-cut-change/SKILL.md` and `skills/mf-build/SKILL.md` SHALL state the refusal, and the ids of both tables SHALL stay equal and run unbroken. For a version cut before, `conduct.py` SHALL still halt it at a phase marked `**HUMAN` with no rescue, `plan_check.py` SHALL still skip such a phase's `Verify:`, and `skills/mf-build/SKILL.md` SHALL still halt on an unworked one with the person's checklist: one line per step, each command in an `sh` block, secrets by env-var name, the closing checks, and `Next: /mf-build`.

#### Scenario: The cut refuses a person's phase
- **WHEN** a `tasks.md` lists `- [ ] 2 — Tag the release **HUMAN` in `## Progress`
- **THEN** `cut_check.py` prints the failed row `I14` naming phase 2, with any other row the line fails, and exits 1

#### Scenario: A phase-shaped line outside the section
- **WHEN** a `tasks.md` holds `- [ ] 2 — Tag the release **HUMAN` in a fenced block after the `## Progress` section
- **THEN** `cut_check.py` does not fail `I14` for it

#### Scenario: A brief marks a person's phase
- **WHEN** a line of the brief's `## Phases` holds `**HUMAN`
- **THEN** `brief_check.py` exits 1, naming the line

#### Scenario: A version cut before is read as it was
- **WHEN** a version cut before holds a phase marked `**HUMAN`
- **THEN** the conductor halts it at that phase with no rescue, and the plan check skips its `Verify:`

#### Scenario: The build meets an unworked phase of a version cut before
- **WHEN** `mf-build` runs that phase's `Verify:` checks and one fails
- **THEN** it halts with the person's checklist: one line per step, each command in an `sh` block, secrets by env-var name, the closing checks, and `Next: /mf-build`
