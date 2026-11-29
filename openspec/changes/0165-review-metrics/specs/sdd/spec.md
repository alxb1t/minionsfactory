## ADDED Requirements

### Requirement: The review-metrics station reads each state file through its module

`skills/mf-review-metrics/scripts/review_metrics.py` SHALL read the record of repositories through `kept.repos`, a findings file through `findings.read`, `findings.front`, `findings.cards` and `findings.refuted`, a status log through `statuslog.read`, `statuslog.runs`, `statuslog.verdicts` and the clock and day function of `statuslog`, and the run logs through `runlog.logs`, `runlog.events` and `runlog.timed`. The forms of an old run SHALL be read through `skills/mflib/eras.py`: the old `verdicts` forms, the old `severity` bullets, the bracket category, the old names of a change's files and the `## Refused` heading. Each frontmatter value the script reads SHALL pass through `findings.unquoted`, and the script's own cleaning of control characters SHALL stand.

A **finding** SHALL be a card of `findings.cards` that carries a `Priority` field; its grade, verdict and status are the card's fields, its category one of the six category names read from the priority value, or the bracket form through `eras`, else none. The text outside the counted cards SHALL be the lines in no counted card, and the `inconclusive` count SHALL read it.

A findings file or a status log the module refuses, a link, a folder or an unreadable file, SHALL be a gap, as a missing one is. A run log the module refuses, and a run log whose name is no stamp, SHALL be passed by. A record of repositories the module refuses SHALL give one line on standard error saying it could not be read and why; the script SHALL go on with the repositories its config and its flags name, and its exit SHALL be unchanged.

A mark of a run log SHALL be dated by `runlog.timed`: a step back of the clock at all is a day on. A run's seconds and each round's window SHALL be read from the status log's clocks and days: a day on is a clock that steps back by more than twelve hours from the event before. The config file, the resolution log, the worker-log names and the `packet` and `workers` header fields SHALL stay the script's.

#### Scenario: A record the module refuses
- **WHEN** the record of repositories is a link, holds a line with a NUL byte or a byte that is not UTF-8, or is over its bound
- **THEN** the script writes one line to standard error and reads the repositories its config and flags name
- **AND** its exit is unchanged

#### Scenario: A finding needs a priority
- **WHEN** a findings file holds a titled card with a `Priority` field, one with none, and a quoted `model:` in its frontmatter
- **THEN** the first is a finding and the second is none, and the model is read without its quotes

#### Scenario: A file the module refuses
- **WHEN** a change's findings file or status log is a folder
- **THEN** the change's record holds the gaps a missing file gives, and the script raises nothing

#### Scenario: A run log that is no stamp
- **WHEN** `.minions/runs/notes.md` holds a spawn line for a change beside the stamped logs
- **THEN** its line is not counted

#### Scenario: A clock that steps back in the run log
- **WHEN** a stamped run log holds a mark at `10:00:00` and the next at `09:59:00`
- **THEN** the second mark is a day on

#### Scenario: A clock that steps back in the status log
- **WHEN** a run holds a freeze at `17:20:07` written above a fan-out at `17:20:17`
- **THEN** no day is added and the run's seconds are its clock span

### Requirement: The status log gives each run's date and each event's clock and day

`skills/mflib/statuslog.py` SHALL give, over a log's text, every run newest first: the date of its heading `## Run <n> — <YYYY-MM-DD> <HH:MM>`, none when the heading holds none, and each event of the run with its clock and the days it is on from the run's oldest event. The days SHALL be counted from the oldest event up, a day on being a clock that steps back by more than twelve hours from the event before it, and the oldest event SHALL be on the heading's date whatever the heading's time. A line above the first heading SHALL belong to no run. `Event`, `Run`, `Section` and each function a station calls SHALL keep their fields and their answers.

#### Scenario: Across midnight
- **WHEN** under `## Run 1 — 2026-10-07 18:52` an event at `00:03:10` is written after one at `23:58:00`
- **THEN** the first event is one day on

#### Scenario: A short step back
- **WHEN** an event at `17:20:07` is written after one at `17:20:17`
- **THEN** it is on the same day

#### Scenario: A heading with no date
- **WHEN** a run's heading is `## Run`
- **THEN** its date is none and its events keep their clocks and days

#### Scenario: A line above the first heading
- **WHEN** an event line stands above the first heading
- **THEN** it belongs to no run

### Requirement: A value's quotes come off through one function

`skills/mflib/findings.py` SHALL give `unquoted(value)`: one pair of matching quotes taken off the value's two ends and nothing else. `findings.front` SHALL keep the value as it is written, and the stations SHALL compare with it; only the metrics call `unquoted`.

#### Scenario: A pair of quotes
- **WHEN** a value is `"x"` or `'x'`
- **THEN** `unquoted` gives `x`

#### Scenario: Quotes that do not match
- **WHEN** a value is `"x'` or `""x""`
- **THEN** `unquoted` gives `"x'` and `"x"`

## MODIFIED Requirements

### Requirement: One module reads the formats an old run left

`skills/mflib/eras.py` SHALL read the forms of old runs, and the spelling `## Refused` a checker still slips into, and write nothing: `blocking(event)` the count of a `verdicts` event whose detail starts with the role `review` or `security` and holds ` · open_blocking <n>`, or holds `open_blocking: <n>`; `refuted(text)` the entries of the refuted section under the heading `## Refused`; `verdicts(event)` the tokens of each role of a `verdicts` event of an old form, or none for a role, the one figure two roles share, and the line's executor, model and effort; `severities(text)` the grades of the old `severity` bullets of a findings text; `category(value)` the bracket form of a category in a priority value; `old_names(change, name)` the old paths of a change's file; and `old_change(file)` the change a file name of the old layout belongs to. The two functions over the old names SHALL read no disk. No conductor and no station SHALL load it; the metric scripts SHALL.

#### Scenario: An old role line
- **WHEN** an event named `verdicts` holds `review changes-requested · open_blocking 2 (R1, R2) · 7 commits`
- **THEN** `blocking` gives `2`

#### Scenario: A colon count
- **WHEN** a `verdicts` detail holds `review verdict: changes-requested; open_blocking: 2 (R1, R2)`
- **THEN** `blocking` gives `2`

#### Scenario: The old section's spelling
- **WHEN** a findings text holds a `## Refused` section with one top-level entry
- **THEN** `refuted` gives that entry, and `findings.refuted` of the same text gives none

#### Scenario: An old token form
- **WHEN** a `verdicts` detail holds `tokens review 45426, security 41346`, or `tokens 115k (review 63k, security 52k)`
- **THEN** `verdicts` gives each role its own figure, the second form in thousands

#### Scenario: A shared figure
- **WHEN** a `verdicts` detail names both roles and holds one `tokens` figure
- **THEN** `verdicts` gives that figure under the role `both`

#### Scenario: An old category and old bullets
- **WHEN** a priority value holds `medium · security (integrity)`, and a findings text holds a `- severity: high` bullet
- **THEN** `category` gives `integrity` and `severities` gives `high`

#### Scenario: The old names of a file
- **WHEN** `old_names` is asked for `conformance.md` of a change, and `old_change` for `0001-x_review.md`
- **THEN** the first gives the old role file and the old findings path of that change, the second gives `0001-x`, and neither touches a disk

#### Scenario: No station loads it
- **WHEN** the scripts of the conductor and of each station are searched for `eras`
- **THEN** none loads the module
